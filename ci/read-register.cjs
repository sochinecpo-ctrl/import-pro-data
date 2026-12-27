'use strict'
// Read only the published table. The EEC's own public search form submits its query to /spd2/find.
const pw=require(process.env.IMPORT_PLAYWRIGHT_CORE || 'playwright-core')
const target='https://remedies.eaeunion.org/dimd/ru/security/actions?actual=true'
const origin=new URL(target).origin
const insist=(ok,s)=>{if(!ok)throw Error(s)}
function parseNumbers(s){
 const num=(rule)=>{
  const groups=Array.from(s.matchAll(rule))
  return groups.length===1 ? Number(groups[0][1]) : NaN
 }
 const listed=num(/ВСЕ МЕРЫ\s+(\d+)(?![\d.,])/giu)
 const total=num(/Всего записей\s*:\s*(\d+)(?![\d.,])/giu)
 const found=num(/Найдено\s*:\s*(\d+)(?![\d.,])/giu)
 const active=num(/ДЕЙСТВУЮЩИЕ МЕРЫ\s+(\d+)(?![\d.,])/giu)
 const closed=num(/МЕРЫ, ПРЕКРАТИВШИЕ ДЕЙСТВИЕ\s+(\d+)(?![\d.,])/giu)
 if(!(total===found&&total===listed&&total>0&&total<=1000&&total===active+closed))return null
 return {total,active,closed}
}
async function counters(page,timeout=24000){
 const deadline=Date.now()+timeout
 let previous
 do{
  const cur=parseNumbers(await page.locator('body').innerText({timeout}))
  if(cur&&previous&&cur.total===previous.total&&cur.active===previous.active)return cur
  previous=cur
  await page.waitForTimeout(240)
 }while(Date.now()<deadline)
 throw Error('Фильтр или неполный счётчик')
}
async function measure(page,budget=24000){
 const table=page.locator('table:visible').filter({hasText:'Номер меры'}).first()
 const rows=table.locator('tbody>tr:visible')
 const withID=rows.filter({hasText:/(?:AD|SG|CV|CVD)-[0-9]+/})
 await withID.first().waitFor({state:'visible',timeout:33000})
 const counts=await counters(page,budget)
 const result={url:target,readAt:new Date().toISOString(),...counts,pages:[]}
 const ids=new Set()
 let perpage
 for(let n=1;n<31;n++){
  const cells=await rows.evaluateAll(rr=>rr.map(r=>Array.from(r.cells,c=>c.innerText.trim().replace(/\s+/g,' ')).slice(1)))
  insist(cells.length>0&&cells.every(v=>v.length===8),'Столбцы ЕЭК изменились')
  if(!perpage)perpage=cells.length
  for(const [id]of cells){insist(!ids.has(id),'Повтор номера '+id);ids.add(id)}
  result.pages.push(cells)
  if(ids.size>=result.total)break
  insist(cells.length===perpage,'Оборванная страница')
  const old=cells[0][0]
  const link=page.getByRole('button',{name:String(n+1),exact:true}).first()
  await page.waitForTimeout(900)
  await link.waitFor({state:'visible',timeout:15000})
  insist(await link.isEnabled(),'Кнопка следующей страницы выключена')
  await link.focus({timeout:9000})
  await link.press('Enter',{timeout:9000})
  await table.getByText(old,{exact:true}).first().waitFor({state:'hidden',timeout:22000})
  await withID.first().waitFor({state:'visible',timeout:22000})
 }
 const check=parseNumbers(await page.locator('body').innerText())
 insist(check&&check.total===result.total&&check.active===result.active&&check.closed===result.closed,'Изменился состав в процессе сверки')
 insist(ids.size===result.total,'Число строк не совпало')
 return result
}
async function run(){
 const browser=await pw.chromium.launch({headless:true,executablePath:process.env.IMPORT_CHROME||undefined})
 try{
  const c=await browser.newContext({locale:'ru-RU',timezoneId:'Europe/Moscow',serviceWorkers:'block',acceptDownloads:false})
  await c.route('**/*',r=>{
   const req=r.request(),url=new URL(req.url())
   if(url.origin!==origin||url.username||url.password||['image','font','media'].includes(req.resourceType()))return r.abort()
   if(req.method()==='GET'||(req.method()==='POST'&&url.pathname==='/spd2/find'))return r.continue()
   return r.abort()
  })
  const p=await c.newPage()
  const response=await p.goto(target,{waitUntil:'domcontentloaded',timeout:46000})
  insist(response&&response.ok()&&p.url()===target,'Адрес реестра изменён')
  const data=await measure(p)
  process.stdout.write(JSON.stringify(data))
 }finally{await browser.close()}
}
module.exports={parseNumbers,measure}
if(require.main===module)run().catch(e=>{console.error(e.message.slice(0,320));process.exitCode=2})
