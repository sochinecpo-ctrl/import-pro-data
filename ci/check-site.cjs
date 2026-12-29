'use strict'
// Run inside a clean Chromium context, serving verified files from the candidate only.
// Never read a user's invoice. Do not forward any request to the network.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto')
const demo=require('./expected-demo.json')
const sha=b=>crypto.createHash('sha256').update(b).digest('hex')
const origin='https://candidate.invalid/import-pro-data/'
const dir=path.resolve('site')
const check=b=>{if(!b)throw Error('check')}
let stage='files'
const widths=[375,1280]
const amount=value=>value.replace(/[\s₽]/gu,'').replace(',','.')
async function test(){
 const pin=process.argv[2]
 const inventory=fs.readFileSync(path.join(dir,'SHA256SUMS.txt'))
 check(sha(inventory)===pin)
 const files=new Map()
 for(const line of inventory.toString('utf8').trimEnd().split('\n')){
  const sum=line.slice(0,64),key=line.slice(66)
  check(line.slice(64,66)==='  '&&/^[a-f0-9]{64}$/.test(sum)&&/^[a-zA-Z0-9._/-]{1,220}$/.test(key)&&
        !key.split('/').some(s=>s===''||s==='.'||s==='..')&&!files.has(key))
  files.set(key,sum)
 }
 const pack='import-pro.zip',file=process.argv[3],has=files.has(pack)
 check(has===!!file)
 const required=['index.html','status.html','data/manifest.json']
 check(required.every(k=>files.has(k)))
 stage='browser'
 const pw=require('./node_modules/playwright-core')
 check(require('./node_modules/playwright-core/package.json').version===require('./package.json').dependencies['playwright-core'])
 const browser=await pw.chromium.launch({headless:true,timeout:24000})
 let totals=[],complete=0,bad=0
 try{
  for(const width of widths){
   stage='load'
   const ctx=await browser.newContext({viewport:{width,height:width===375?812:920},locale:'ru-RU',timezoneId:'Europe/Moscow',
    serviceWorkers:'block',acceptDownloads:has})
   const seen=new Set()
   const issued=demo.date.split('-').reverse().join('.')
   const warning='Это оценка на '+issued+'. Для другой даты проверьте актуальные ставки и курс. Продолжить на указанную дату?'
   let shown=0
   ctx.on('page',p=>{
    p.on('pageerror',()=>bad++)
    p.on('dialog',d=>{
     if(stage==='expenses'&&d.type()==='confirm'&&d.message()===warning&&shown<2){
      // This isolated browser contains only the built-in demonstration.
      if(++shown===2)return d.accept().catch(()=>bad++)
     }else bad++
     return d.dismiss().catch(()=>bad++)
    })
   })
   await ctx.routeWebSocket('**/*',async ws=>{bad++;await ws.close()})
   await ctx.route('**/*',async route=>{
    try{
     const req=route.request(),url=req.url()
     const key=has&&url===origin+pack+'?v='+files.get(pack)?pack:url.slice(origin.length)||'index.html'
     check(key!==pack||stage==='download')
     check(url.startsWith(origin)&&files.has(key)&&req.method()==='GET'&&!req.postData()&&!req.headers().authorization&&!req.headers().cookie)
     const file=path.resolve(dir,key)
     check(fs.realpathSync(file)===file&&file.startsWith(dir+path.sep))
     const body=fs.readFileSync(file)
     check(sha(body)===files.get(key))
     seen.add(key)
     const type=key.endsWith('.html')?'text/html; charset=utf-8':key.endsWith('.json')?'application/json':'application/octet-stream'
     await route.fulfill({status:200,contentType:type,body})
    }catch{bad++;await route.abort().catch(()=>{})}
   })
   const page=await ctx.newPage()
   page.setDefaultTimeout(19000)
   const fits=()=>page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1)
   const action=k=>page.locator('[data-f53="'+k+'"]:visible').first().click()
   await page.goto(origin,{waitUntil:'domcontentloaded',timeout:30000})
   await page.waitForFunction(()=>document.documentElement.dataset.startup58==='ok'&&document.documentElement.dataset.iprEdition==='valid')
   check(!bad&&await fits())
   stage='invoice'
   await action('demo')
   await page.locator('[data-f53=costs]:visible').first().waitFor()
   const txt=(await page.locator('#flow53').innerText()).replace(/\s+/g,' ')
   check(txt.includes(demo.goods+' товаров')&&await fits())
   stage='expenses'
   await action('costs')
   if(shown){
    check(await page.locator('[data-f53=costs]:visible').first().isVisible()&&await page.locator('#tax53').count()===0)
    await action('costs')
    check(shown===2)
   }else check(new Date(Date.now()+10800000).toISOString().slice(0,10)===demo.date)
   await page.locator('[data-f53=calculate]:visible').first().waitFor()
   check(await fits())
   stage='totals'
   await action('calculate')
   await page.locator('#tax53').waitFor()
   const values=(await page.evaluate(()=>['tax53','cash53','net53'].map(id=>document.getElementById(id).innerText))).map(amount)
   check(values.every((x,j)=>/^[0-9]+\.[0-9]{2}$/.test(x)&&x===demo.totals[j])&&values.length===3&&await fits())
   totals=values
   stage='status'
   await page.goto(origin+'status.html',{waitUntil:'domcontentloaded',timeout:30000})
   await page.waitForFunction(()=>document.getElementById('verified')?.textContent.startsWith('Файлы совпали с сайтом.'))
   check(await fits()&&required.every(k=>seen.has(k))&&await page.locator('#probe').isVisible())
   check((await page.locator('#save-offline').count())===Number(has)&&!seen.has(pack))
   if(has&&width===1280){
    stage='download'
    const [result]=await Promise.all([page.waitForEvent('download'),page.locator('#save-offline').click()])
    const parts=await result.createReadStream(),digest=crypto.createHash('sha256')
    let count=0
    for await(const chunk of parts){count+=chunk.length;check(count<48000000);digest.update(chunk)}
    check(seen.has(pack)&&count>0&&digest.digest('hex')===files.get(pack))
    await result.delete()
    check(await fits())
   }
   await ctx.close()
   check(!bad)
   complete++
  }
  if(has){
   stage='offline'
   check(fs.realpathSync(file)===file&&path.basename(file)==='Import-PRO.html')
   const ctx=await browser.newContext({viewport:{width:375,height:812},locale:'ru-RU',timezoneId:'Europe/Moscow',
      serviceWorkers:'block',acceptDownloads:false,offline:true})
   const trusted=require('node:url').pathToFileURL(file).href
   ctx.on('request',r=>{if(r.url()!==trusted&&!r.url().startsWith('blob:')&&!r.url().startsWith('data:'))bad++})
   await ctx.route(/^https?:/,r=>r.abort())
   await ctx.routeWebSocket('**/*',async ws=>{bad++;await ws.close()})
   const page=await ctx.newPage()
   page.setDefaultTimeout(20000)
   page.on('pageerror',()=>bad++)
   const issue=demo.date.split('-').reverse().join('.')
   page.on('dialog',async d=>{
    if(d.type()==='confirm'&&d.message()==='Это оценка на '+issue+'. Для другой даты проверьте актуальные ставки и курс. Продолжить на указанную дату?')await d.accept()
    else{bad++;await d.dismiss()}
   })
   await page.goto(trusted,{waitUntil:'domcontentloaded',timeout:35000})
   await page.waitForFunction(()=>document.documentElement.dataset.startup58==='ok'&&!Feed27.live.loading&&!Feed27.live.cloud.reading)
   const frozen=await page.evaluate(()=>{
    const s=Feed27.live,h=s.cloud,r=JSON.parse(document.getElementById('iproSourceReceipt').textContent)
    return !s.web&&!s.fault&&!s.blocked&&h.offline&&h.failures.length===0&&!!h.trace&&h.log?.day===r.day&&
       r.format==='ipro-frozen/1'&&r.edition===Feed27.active()&&r.date===official.date&&document.documentElement.dataset.iprLocalJournal==='matched'
   })
   check(frozen&&!bad)
   for(const action of ['demo','costs','calculate'])await page.locator('[data-f53="'+action+'"]:visible').first().click()
   await page.locator('#tax53').waitFor()
   const offline=(await page.evaluate(()=>['tax53','cash53','net53'].map(id=>document.getElementById(id).innerText))).map(amount)
   check(offline.every((v,i)=>v===totals[i])&&offline.length===3&&!bad)
   await ctx.close()
   check(!bad)
  }
  process.stdout.write(JSON.stringify({pin,widths,goods:demo.goods,totals,complete,bad}))
 }finally{await browser.close()}
}
test().catch(()=>{console.error(stage);process.exitCode=1})
