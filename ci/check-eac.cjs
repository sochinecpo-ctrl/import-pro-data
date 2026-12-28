'use strict'
// Public site availability only. No customer input. Select exactly one row.
// A loaded search page, an export, a delta archive and a decision are different observations.
const pw=require(process.env.IMPORT_PLAYWRIGHT_CORE||'playwright-core')
const target='https://tech.eaeunion.org/tech/registers/35-1'
async function attempt(){
 const browser=await pw.chromium.launch({headless:true,executablePath:process.env.IMPORT_CHROME||undefined})
 try{
  const ctx=await browser.newContext({locale:'ru-RU',timezoneId:'Europe/Moscow',serviceWorkers:'block',acceptDownloads:true})
  await ctx.route('**/*',r=>{
   const req=r.request(),u=new URL(req.url())
   if(u.protocol==='blob:'&&u.origin==='https://tech.eaeunion.org')return r.continue()
   if(u.origin!=='https://tech.eaeunion.org'||u.username||u.password||['image','font','media'].includes(req.resourceType()))return r.abort()
   if(req.method()==='GET'||(req.method()==='POST'&&['/spd2/find','/platformsvc/nonauthorizedplatform/executewithjson'].includes(u.pathname)))return r.continue()
   return r.abort()
  })
  const p=await ctx.newPage(),start=Date.now()
  p.setDefaultTimeout(14000)
  const response=await p.goto(target,{waitUntil:'domcontentloaded',timeout:32000})
  if(!response?.ok())throw Error()
  await p.waitForFunction(()=>/Найдено:\s*[1-9]/.test(document.body.innerText),null,{timeout:24000})
  const read=async()=>p.locator('body').innerText()
  const number=(s,k)=>Number(s.match(new RegExp(k+'\\s*:\\s*(\\d+)(?!\\d)'))?.[1])
  const text=await read(),count=number(text,'Всего записей')
  if(!Number.isSafeInteger(count)||count<=0||number(text,'Найдено')!==count||number(text,'Выбрано')!==0)throw Error()
  const out={count,tableMs:Date.now()-start,csv:'unverified'}
  try{
   const first=p.locator('tr').nth(1)
   if(!/сертификат соответствия|декларация о соответствии/iu.test(await first.innerText()))return out
   await first.locator('p-checkbox').click()
   if(number(await read(),'Выбрано')!==1)return out
   const when=Date.now()
   const result=Promise.race([
    p.waitForEvent('download',{timeout:22000}).catch(()=>null),
    p.getByText(/Ошибка экспорта данных/i).first().waitFor({state:'visible',timeout:22000}).then(()=>'failed').catch(()=>null)
   ])
   await p.getByText('CSV',{exact:true}).first().click()
   const r=await result
   out.exportMs=Date.now()-when
   if(!r)out.csv='timeout'
   else if(r==='failed')out.csv='error'
   else{
    const stream=await r.createReadStream()
    let b=Buffer.alloc(0)
    try{
     for await(const part of stream){
      if(b.length+part.length>1500000)throw Error()
      b=Buffer.concat([b,part])
     }
     const body=new TextDecoder('utf8',{fatal:true}).decode(b)
     if(/регистрационный номер|docId/iu.test(body)&&/статус|docStatus/iu.test(body)&&
        !/<!doctype|<html/iu.test(body)&&body.trim().split(/\r?\n/u).length>1){
      out.csv='sample';out.bytes=b.length
     }
    }finally{await r.delete().catch(()=>{})}
   }
  }catch{}
  return out
 }finally{await browser.close()}
}
if(require.main===module)attempt().then(data=>process.stdout.write(JSON.stringify(data))).catch(()=>process.exitCode=1)
