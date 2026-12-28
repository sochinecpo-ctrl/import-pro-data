'use strict'
// Read only the public, already rendered edition. Public dates, article numbers and titles only.
// No user profile, invoice, cookies from a desktop browser or persisted copy is involved.
const pw=require(process.env.IMPORT_PLAYWRIGHT_CORE||'playwright-core')
const target='https://www.szrf.ru/'
const root=new URL(target).origin
const check=z=>{if(!z)throw Error('unexpected table')}
const column='Раздел IV Постановления и распоряжения Правительства РФ'
function head(s){
 const lines=s.replace(/\u00a0/g,' ').split('\n').map(v=>v.trim())
 const start=lines.indexOf('Последние выпуски:'),end=lines.indexOf('Другие выпуски:',start+1)
 check(start>=0&&end>start&&end-start<26&&lines.slice(0,start).includes('СОБРАНИЕ ЗАКОНОДАТЕЛЬСТВА РОССИЙСКОЙ ФЕДЕРАЦИИ'))
 const labels=lines.slice(start+1,end).filter(Boolean)
 const issue=/^№ (\d+) от (\d+ [а-яё]+ 20\d\d г\.)(?: \(Част[ьи] [IVX—–-]+\))?$/u
 check(labels.length&&labels.every(x=>issue.test(x)))
 const [_,num,stamp]=labels[0].match(issue)
 const list=labels.filter(x=>x.match(issue)[1]===num&&x.match(issue)[2]===stamp)
 check(new Set(list).size===list.length&&list.length<=6)
 return list
}
async function scan(b){
 const c=await b.newContext({locale:'ru-RU',serviceWorkers:'block',acceptDownloads:false})
 try{
  await c.route('**/*',r=>{
   const req=r.request()
   const u=new URL(req.url())
   if(u.origin===root&&!u.username&&!u.password&&['GET','POST'].includes(req.method())&&
       ['document','script','stylesheet','xhr','fetch'].includes(req.resourceType())&&!req.redirectedFrom())return r.continue()
   return r.abort()
  })
  const p=await c.newPage()
  p.setDefaultTimeout(13000)
  const text=()=>p.locator('body').innerText()
  const visit=async()=>{
    await p.goto(target,{waitUntil:'domcontentloaded',timeout:16000})
    await p.getByText(/^№ \d+ от .+? 20\d\d г\./).first().waitFor({state:'visible'})
    await p.waitForLoadState('networkidle',{timeout:5000}).catch(()=>{})
    return head(await text())
  }
  const labels=await visit(),out=[]
  const found=/Найдено:\s*([1-9]\d*)\s+документ/
  for(const [index,title]of labels.entries()){
    if(index)check(JSON.stringify(await visit())===JSON.stringify(labels))
    await p.waitForTimeout(900)
    await p.getByText(title,{exact:true}).first().click()
    const link=p.getByText(column,{exact:true}).first()
    await link.waitFor({state:'visible'})
    const section=await text()
    const row=section.split('\n').find(s=>s.startsWith(column))
    check(row&&/^\d{0,3}$/.test(row.slice(column.length))&&section.replace(/\s+/g,' ').includes('РОССИЙСКОЙ ФЕДЕРАЦИИ '+title))
    const n=Number(row.slice(column.length)||0),pages=[]
    if(n){
      await p.waitForTimeout(920)
      await link.click()
      await p.getByText(found).first().waitFor({state:'visible'})
      let previous=0
      for(let start=0;start<n;start+=50){
        const m=Math.min(n-start,50)
        await p.waitForFunction(({title,m,previous})=>{
          const raw=document.body?.innerText||''
          const art=[...raw.matchAll(/^\(статья (\d+)\)/gm)].map(t=>Number(t[1]))
          return art.length===m&&art[0]!==previous&&raw.replace(/\s+/g,' ').includes('РОССИЙСКОЙ ФЕДЕРАЦИИ '+title)
        },{title,m,previous})
        const page=await text()
        check(page.length<160000&&Number(page.match(found)?.[1])===n)
        const rows=[...page.matchAll(/^([А-Я][А-Яа-яё]+) Правительства Российской Федерации от ([\d.]{10}) № (\S+)\s*([\s\S]*?)\(статья (\d+)\)/gm)]
            .map(([,kind,date,num,caption,no])=>[kind,date,num,caption.trim(),Number(no)])
        check(rows.length===m)
        previous=rows[0][4]
        pages.push(rows)
        if(start+m<n){
          await p.waitForTimeout(1100)
          await p.getByTitle('Следующая страница',{exact:true}).first().click()
          await p.getByText('(статья '+previous+')',{exact:true}).first().waitFor({state:'hidden'})
          await p.getByText(found).first().waitFor({state:'visible'})
        }
      }
    }
    out.push({title,n,pages})
  }
  check(JSON.stringify(await visit())===JSON.stringify(labels))
  return out
 }finally{await c.close()}
}
async function main(){
 const b=await pw.chromium.launch({headless:true,executablePath:process.env.IMPORT_CHROME||undefined})
 try{const data=await scan(b);process.stdout.write(JSON.stringify(data))}finally{await b.close()}
}
if(require.main===module)main().catch(()=>{process.stderr.write('Не удалось прочитать выпуск целиком\n');process.exitCode=1})
module.exports={head}
