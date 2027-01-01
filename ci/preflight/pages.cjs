'use strict'
// Run in the isolated candidate context of check-site.cjs, with all requests intercepted.
// This second tab uses synthetic data only. It cannot submit, publish or edit an invoice.
const ok = require('node:assert/strict').ok
const csv = (name,qty,item) => ({name:name+'.csv',mimeType:'text/csv',
 buffer:Buffer.from('\ufeffSKU;Description;Qty;Unit;Net;Gross\nTEST-127;'+item+';'+qty+';PCS;14;16\nИтого;;'+qty+';;14;16')})

// Minimal arithmetic fixture. The numbers describe test files, never a rate lookup.
function testXML127(label,corrected=false,change=s=>s){
 const amount=corrected?'11.00':'10.00'
 const tag=(k,x)=>'<'+k+'>'+x+'</'+k+'>'
 const money=(k,x)=>'<'+k+' currencyCode="643">'+x+'</'+k+'>'
 const type=tag('CustomsTaxModeCode','2010')
 const value=money('CAPaymentNAmount',amount)
 const id=tag('CustomsDeclarationIdDetails',tag('CustomsOfficeCode','99000001')+
  tag('DocCreationDate','2026-12-21')+tag('CustomsDocumentId','9900001'))
 const rate=tag('EffectiveCustomsRateDetails',tag('DutyTaxFeeRateValue','10')+tag('DutyTaxFeeRateKindCode','%'))
 const item=tag('GDGoodsItemDetails',tag('ConsignmentItemOrdinal','1')+tag('CommodityCode','0101210000')+
  '<UnifiedNetMassMeasure measurementUnitCode="KGM">2.00</UnifiedNetMassMeasure>'+
  tag('CustomsPaymentDetails',type+tag('CustomsTaxPaymentFeatureCode','ИУ')+tag('UnifiedCurrencyN3Code','643')+
    money('TaxBaseMeasure',corrected?'110.00':'100.00')+value+rate))
 const fact=tag('GDFactPaymentDetails',type+value+(corrected?
   money('PreviousCAPaymentNAmount','10.00')+money('DifferenceCAPaymentNAmount','1.00'):''))
 const xml='<?xml version="1.0" encoding="UTF-8"?>\n<GoodsDeclaration xmlns="urn:EEC:R:055:GoodsDeclaration:v1.1.0">'+
   tag('DeclarationKindCode','ИМ')+tag('CustomsProcedureCode','40')+id+tag('GoodsQuantity','1')+
   (corrected?tag('GDCGoodsQuantity','1'):'')+tag('GDGoodsShipmentDetails',item+fact)+'</GoodsDeclaration>'
 return {name:'TEST-127-'+label+'.xml',mimeType:'application/xml',buffer:Buffer.from(change(xml))}
}

async function checkXML(box) {
 const select=box.locator('.mobile127')
 if(await select.isVisible())await select.selectOption('declaration')
 else await box.locator('.nav127 [data-view="declaration"]').click()
 const file=box.locator('input[type=file][aria-label="Добавить XML"]')
 await file.setInputFiles([testXML127('dt'),testXML127('kdt',true)])
 const change=box.getByText('Изменение начислений по файлам',{exact:true})
 await change.waitFor()
 ok(/10,00\s+11,00\s+1,00/.test(await box.innerText()))
 const altered=(name,sub)=>testXML127(name,true,sub)
 await file.setInputFiles([
  altered('another',s=>s.replace('9900001</CustomsDocumentId>','9900002</CustomsDocumentId>')),
  altered('blank',s=>s.replace('9900001</CustomsDocumentId>','0000000</CustomsDocumentId>')),
  altered('earlier',s=>s.replace('>10.00</Previous','>10.01</Previous').replace('>1.00</Difference','>0.99</Difference')),
  altered('currency',s=>s.replace('currencyCode="643">11.00','currencyCode="156">11.00')),
  altered('schema',s=>s.replace('v1.1.0','v2.8.1'))
 ])
 const other=box.getByLabel('С чем сравнить',{exact:true})
 await other.locator('option').nth(6).waitFor({state:'attached'})
 for(const [index,reason]of [[2,/регистрацион/],[3,/регистрацион/],[4,/Суммы до корректировки/],
                              [5,/арифметика/],[6,/регистрацион/]]){
  await other.selectOption({index})
  ok(!await change.count()&&reason.test(await box.innerText()))
 }
 await other.selectOption({index:1})
 await change.waitFor()
 const deep=testXML127('depth',false,s=>s.replace('</GoodsDeclaration>','<q>'.repeat(36)+'</q>'.repeat(36)+'</GoodsDeclaration>'))
 await file.setInputFiles([deep])
 await box.getByText(/Структура XML не поддерживается/).first().waitFor({state:'attached'})
 ok(!await box.locator('option').filter({hasText:'TEST-127-depth'}).count())
}

async function checkDocuments(context,url,width) {
 ok(url==='https://candidate.invalid/import-pro-data/')
 const page=await context.newPage()
 page.setDefaultTimeout(13000)
 const choose=async tool=>{
  const btn=page.locator('button[data-tool97="'+tool+'"]:visible').first()
  if(!await btn.isVisible())await page.locator('button[data-w58="gotomore"]:visible').first().click()
  await btn.click()
  await page.locator('#studio97[data-view97="'+tool+'"]').waitFor()
 }
 const settings=async value=>{
  await choose('settings')
  const toggle=page.locator('[data-enable127]')
  ok(await toggle.isChecked()===!value)
  await toggle.setChecked(value)
  await page.locator('#studio97 .primary58').click()
  await page.keyboard.press('Escape')
  await page.locator('#window58[open]').waitFor({state:'hidden'})
 }
 try {
  await page.setViewportSize({width,height:width===320?568:900})
  await page.goto(url,{waitUntil:'domcontentloaded'})
  await page.waitForFunction(()=>document.documentElement.dataset.startup58==='ok'&&
    document.documentElement.dataset.iprEdition==='valid'&&!Feed27.live.loading&&!Feed27.live.busy&&Feed27.live.cloud.log)
  const before=await page.evaluate(()=>Feed27.active())
  ok(!await page.locator('[data-tool97="desk"]').count())
  await settings(true)
  await choose('desk')
  const box=page.locator('#studio97.workspace127')
  await box.locator('input[type=file][aria-label="Выбрать файлы"]').setInputFiles([
    csv('invoice',2,'Motor 100 W'),csv('packing',3,'Motor 120 W')])
  await box.getByRole('button',{name:'Количество · TEST-127 · Расхождение · подробнее',exact:true}).first().waitFor()
  ok(await box.getByRole('button',{name:'Описание · TEST-127 · Расхождение · подробнее',exact:true}).first().isVisible())
  ok(await box.locator('.file127').count()===2)
  ok(await box.getByLabel('Вид документа · packing.csv').inputValue()==='packing')
  const extra=box.locator('.file127 .fold127 summary').first()
  await extra.click()
  ok(await extra.evaluate(el=>el.clientWidth>=Math.min(196,innerWidth*0.6)))
  const add=box.locator('.row127 button.solid127')
  await add.hover()
  ok(await add.evaluate(async el=>{
   await Promise.all(el.getAnimations().map(a=>a.finished.catch(()=>{})))
   const st=getComputedStyle(el)
   function luminance(css){
    const c=css.match(/[\d.]+/g).map(Number)
    if(c.length!==3)return NaN
    return c.reduce((s,v,i)=>s+[.2126,.7152,.0722][i]*(v<=10?v/3294.6:((v/255+.055)/1.055)**2.4),.05)
   }
   const x=luminance(st.color),y=luminance(st.backgroundColor)
   return Math.max(x/y,y/x)>=4.5&&el.offsetHeight>=44&&el.offsetWidth>=44
  }))
  ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1))
  if(width===320)await checkXML(box)
  await page.locator('#window58 .brand127 button').click()
  await page.locator('#window58[open]').waitFor({state:'hidden'})
  await settings(false)
  ok(await page.evaluate(d=>d===Feed27.active()&&!JSON.stringify(localStorage).includes('TEST-127')&&
    !JSON.stringify(sessionStorage).includes('TEST-127'),before))
 } finally {
  await page.close()
 }
}

module.exports={checkDocuments}
