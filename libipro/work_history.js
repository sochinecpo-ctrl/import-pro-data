// One source line is the unit of observation. Do not add mixed currencies, missing values or repeated declarations.
const timeline127=(()=>{
 const {get,id,day,digits,decimal,integer,fail,key}=dossier127
 function ratio(minor,base){
  if(minor===null||!base)return ''
  return digits((minor*100000000n+base/2n)/base)
 }
 function adjustment(text){
  const v=String(text??'').replace(/^−/,'-')
  if(!v)return null
  const u=decimal(v.replace(/^[+-]/,''),2)
  if(u==null)return null
  const n=integer(u)
  return v.startsWith('-')?-n:n
 }
 function fromDay(end){
  const t=new Date(end+'T00:00:00Z')
  t.setUTCFullYear(t.getUTCFullYear()-5)
  return t.toISOString().slice(0,10)
 }
 function stats(files,when){
  if(!day(when))fail('Укажите дату для отбора архива.')
  const since=fromDay(when)
  const rows=[],skips=[],groups=new Map(),seen=new Map()
  const skip=(doc,r,why)=>skips.push({doc,r,why})
  for(const doc of files)if(doc.role==='history'||doc.role==='dt'&&doc.xml){
   const xml=doc.xml
   if(xml&&(!xml.known||!xml.token)){skip(doc,doc.base,'Версия или регистрационный номер требуют проверки.');continue}
   for(const r of doc.rows){
    const value=k=>r.fields[k]?get(r,k):get(doc.base,k)
    const date=value('day'),label=id(r)||value('code')||value('title')||'Без описания'
    if(!date||date>when||date<since){skip(doc,r,'Нет даты в выбранном пятилетнем периоде.');continue}
    const customs=xml?get(r,'customs'):get(r,'customsRub')
    const rub=customs!==null?integer(customs):null
    const kg=integer(get(r,'net'),8),units=get(r,'unit')?integer(get(r,'quantity'),8):null
    const change=adjustment(get(r,'adjustment')),why=[]
    if(change===null&&r.fields.adjustment)why.push('Уточните изменение платежей в рублях.')
    if(rub===null)why.push('Для расчёта нужна стоимость в рублях с точностью до копейки.')
    if(!kg)why.push('Нет положительного нетто в кг.')
    if(!units)why.push('Нужно количество с единицей.')
    const office=value('office')||'',seller=value('seller')||'',status=get(r,'confirmation')||''
    const record={label,date,office,seller,change,status,customs:rub===null?'':digits(rub),
       unit:get(r,'unit')||'',perKg:ratio(rub,kg),perUnit:ratio(rub,units),doc,r,why}
    const key=xml?JSON.stringify(['dt',xml.token,get(r,'line')]):JSON.stringify(['row',date,seller,office,
      ...Object.keys(r.fields).sort().map(k=>[k,r.fields[k].raw])])
    if(!seen.has(key))seen.set(key,[])
    seen.get(key).push(record)
   }
  }
  function add(record,split,label){
   const token=JSON.stringify([split,label])
   const g=groups.get(token)||{split,label,lines:0,known:0,positive:0n,negative:0n,changes:0}
   g.lines++
   if(record.change!==null){
    g.known++
    if(record.change!==0n)g.changes++
    if(record.change>0n)g.positive+=record.change
    else g.negative+=record.change
   }
   groups.set(token,g)
  }
  for(const set of seen.values()){
   if(set.length!==1){
    for(const x of set)skip(x.doc,x.r,'Одинаковые строки или повтор загрузки. Уточните номер позиции и комплект.')
    continue
   }
   const item=set[0]
   rows.push(item)
   add(item,'Год',item.date.slice(0,4))
   add(item,'Таможенный пост',item.office||'Не указан')
   add(item,'Поставщик',item.seller||'Не указан')
   add(item,'Подтверждение',item.status||'Нет сведений')
  }
  rows.sort((a,b)=>a.date.localeCompare(b.date))
  const cuts=[...groups.values()].map(g=>({...g,positive:g.known?digits(g.positive):'',negative:g.known?digits(g.negative):''}))
  return {since,when,rows,skips,cuts}
 }
 return Object.freeze({stats,fromDay,ratio,adjustment})
})()
