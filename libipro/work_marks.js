// GS1 syntax and item counts only. Local scan data is never used as a URL or sent to a registry.
const marking127=(()=>{
 const {get,clean,decimal,integer,fail,fmt,id}=dossier127
 function gtin(value){
  const s=clean(value)
  if(!/^(?:\d{8}|\d{12,14})$/.test(s)||/^0+$/.test(s))return null
  const n=s.padStart(14,'0')
  return [...n].reduce((sum,d,i)=>sum+(i%2?1:3)*Number(d),0)%10?null:n
 }
 const fromBar=r=>{
  if(!r||typeof r.raw!=='string')return ''
  const t=r.raw.trim()
  // The reader reports the symbology separately. Preserve FNC1 and variable-field boundaries.
  return [']d2',']C1',']Q3'].includes(r.sym)&&!t.startsWith(']')&&!t.startsWith('(')?r.sym+t:t
 }
 function serial(ai){
  const match=/(?:^|[^\\])\(21\)((?:\\[()]|[^()])*)/.exec(ai)
  return match?.[1]?.replace(/\\([()])/g,'$1')||''
 }
 async function mark(input,reader){
  let text=String(input).trim().replace(/<GS>|\\x1d|\\u001d/gi,'\u001d')
  if(text.length>512||/[\u0000-\u001c\u001e\u001f\u007f-\uffff]/u.test(text)||!text)return {error:'Нужна одна строка с кодом GS1.'}
  if(/^(?:\d{8}|\d{12,14})$/.test(text)){
   const g=gtin(text)
   return g?{gtin:g,error:'Только GTIN. Для поштучной сверки нужен серийный номер.'}:{error:'Проверьте длину и контрольную цифру GTIN.'}
  }
  if(!/^(?:\(01\)|01|\](?:d2|C1|Q3)01)/.test(text))return {error:'Для этой сверки нужен код GS1, начинающийся с 01 и GTIN.'}
  try{
   const ai=await reader.mark(text)
   const g=gtin(/^\(01\)(\d{14})(?:\(|$)/.exec(ai)?.[1]||'')
   if(!g)return {error:'Не удалось подтвердить GTIN в поле 01.'}
   const sn=serial(ai)
   if(!sn||sn.length>20)return {gtin:g,error:'Нет однозначного серийного номера 21. Проверьте разделитель групп.'}
   return {gtin:g,sn}
  }catch{
   return {error:'Синтаксис GS1 не подтверждён. Проверьте контрольную цифру, длину и разделители.'}
  }
 }
 async function batch(inputs,docs,api,op){
  if(!inputs.length||inputs.length>5000)fail('Загрузите от 1 до 5 000 кодов по одному на строку.')
  const records=[],series=new Map(),totals=new Map()
  const bucket=g=>{
   if(!totals.has(g))totals.set(g,{gtin:g,ids:[],count:0,missing:0,repeat:0,amount:0n,invalid:false})
   return totals.get(g)
  }
  let unbound=0
  for(const doc of docs.filter(x=>x.role==='invoice'))for(const r of doc.rows){
   const g=gtin(get(r,'gtin'))
   if(!g){unbound++;continue}
   const b=bucket(g),q=get(r,'quantity')
   b.ids.push(id(r))
   if(get(r,'unit')!=='PCE'||!q||!/^\d+$/.test(q)||q==='0'||r.src.ocr)b.invalid=true
   else b.amount+=BigInt(q)
  }
  for(const [i,s] of inputs.entries()){
   if(!(i%64)){
    op?.assert()
    if(i)await new Promise(res=>setTimeout(res,0))
   }
   const item={...(await mark(s,api)),row:i+1}
   records.push(item)
   if(!item.gtin)continue
   const b=bucket(item.gtin)
   if(!item.sn){b.missing++;continue}
   const key=item.gtin+'\u001d'+item.sn
   if(series.has(key)){
    item.first=series.get(key)
    records[item.first-1].repeated=true
    b.repeat++
   }else{series.set(key,item.row);b.count++}
  }
  const summary=Array.from(totals.values()).map(b=>({
    gtin:b.gtin,count:b.count,repeat:b.repeat,missing:b.missing,amount:b.ids.length&&!b.invalid?String(b.amount):'',
    reason:!b.ids.length?'Нет соответствия в инвойсе':b.invalid?'Проверьте количество и единицу «шт»':
     b.repeat||b.missing?'Сверьте повторы и коды без номера':BigInt(b.count)===b.amount?'Количество уникальных пар совпало':'Количество расходится'
  }))
  return {summary,records,unbound}
 }
 const report=x=>x.error|| (x.first?'Повтор строки '+x.first:x.repeated?'Есть повтор':'Синтаксис GS1 разобран')
 return Object.freeze({gtin,mark,fromBar,batch,report})
})()
