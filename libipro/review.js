// Independent comparisons only. This module owns no user data or tariff table.
const review97=(()=>{
 const keys=['watch','packing','case','client','json']
 function switches(raw){
  const empty=()=>Object.fromEntries(keys.map(id=>[id,false]))
  if(raw==null)return empty()
  try{
   const x=JSON.parse(raw)
   if(!x||Object.getPrototypeOf(x)!==Object.prototype||Object.keys(x).length!==keys.length||
    keys.some(k=>!Object.hasOwn(x,k)||typeof x[k]!=='boolean'))return empty()
   return Object.fromEntries(keys.map(k=>[k,x[k]]))
  }catch{return empty()}
 }
 // A sixth switch is optional so the five original flags survive an upgrade
 // and can still be read by older copies after audit mode is disabled.
 function preferences109(raw){
  const empty={...switches(null),audit:false}
  try{
   if(typeof raw!=='string'||raw.length>256)return empty
   const values=JSON.parse(raw)
   if(!values||Object.getPrototypeOf(values)!==Object.prototype)return empty
   const names=[...keys,...['audit','desk'].filter(k=>Object.hasOwn(values,k))]
   if(names.length!==Object.keys(values).length||names.some(k=>!Object.hasOwn(values,k)||typeof values[k]!=='boolean'))return empty
   return {...empty,...values}
  }catch{return empty}
 }
 function coverage109(d,asOf){
  const valid=s=>typeof s==='string'&&/^20\d\d-\d\d-\d\d$/.test(s)&&Number.isFinite(Date.parse(s))&&new Date(s).toISOString().slice(0,10)===s
  if(!valid(d)||!valid(asOf))return 'missing'
  if(d>asOf)return 'future'
  const y=Number(asOf.slice(0,4))-3,tail=asOf.slice(4)
  const first=y+(tail==='-02-29'?'-02-28':tail)
  return d<first?'older':'within'
 }
 // Keep row numbers and checks. Never copy an XML element, party details,
 // identifiers, amounts or a declaration number into the output.
 function flags109(review,known){
  if(review?.kind!=='ДТ'||!Number.isSafeInteger(review.items)||review.items<1||review.items>1000||
     !Array.isArray(review.co19?.rows)||review.co19.rows.length!==review.items||
     !Array.isArray(review.co19?.flags)||!Array.isArray(review.issues)||!Number.isSafeInteger(review.checks)||review.checks<1)
   no('Не хватает строк для сверки.')
  const within=(i)=>Number.isSafeInteger(i)&&i>=1&&i<=review.items
  const rows=review.co19.rows,missing=[],absent=[],held=[],trace=[],amounts=new Set()
  if(known!==null&&(!Array.isArray(known)||known.length!==rows.length))no('Неполный ответ архива.')
  let special=false
  for(const [pos,row]of rows.entries()){
   if(row?.idx!==pos+1)no('Проверьте номера товаров.')
   const {code,idx}=row
   if(typeof code!=='string'||!/^\d{10}$/.test(code)){missing.push(idx);continue}
   if(code==='3912398500')special=true
   const item=known?.[pos]
   if(known!==null&&(!item||typeof item.found!=='boolean'||typeof item.held!=='boolean'))no('Справочник требует сверки.')
   if(item&&!item.found)absent.push(idx)
   if(item?.held||code==='3912398500')held.push(idx)
  }
  for(const e of review.co19.flags){
   if(!within(e?.idx))no('Уточните строки с документами.')
   if(!trace.includes(e.idx))trace.push(e.idx)
  }
  let summary=false
  for(const x of review.issues){
   if(x?.idx===0)summary=true
   else if(within(x?.idx))amounts.add(x.idx)
   else no('Уточните строки платежей.')
  }
  const priority=(review.issues.length||held.length||absent.length||missing.length)?'urgent':known===null?'incomplete':trace.length?'documents':'manual'
  return {priority,count:rows.length,checks:review.checks,issues:review.issues.length,summary,missing,absent,held,
    special,trace:trace.sort((a,b)=>a-b),payments:[...amounts].sort((a,b)=>a-b)}
 }
 const no=reason=>{throw new RangeError(reason)}
 const columnLabels={
  sku:['артикул','артикул товара','код артикула','sku','part no','part number','item no','item code'],
  qty:['количество','количество шт','количество в штуках','кол во','кол во шт','шт','qty','quantity','pcs','quantity pcs','qty pcs','количество штук'],
  net:['вес нетто кг','нетто кг','масса нетто кг','масса нетто в кг','net weight kg','net kg','nw kg','n w kg']
 }
 const clean=s=>String(s??'').normalize('NFC').trim()
 const header=s=>clean(s).toLowerCase().replace(/[^\p{L}\p{N}]+/gu,' ').trim()
 const scalar=(v,n=0)=>{
  const raw=clean(v)
  if(!/^(?:[0-9]+|[0-9]{1,3}(?:[ \u00a0\u202f][0-9]{3})+)(?:[.,][0-9]+)?$/.test(raw))return null
  const [integer,fraction='']=raw.replace(/[ \u00a0\u202f]/g,'').split(/[.,]/)
  if(integer.length>13||fraction.length>n)return null
  return BigInt(integer+fraction.padEnd(n,'0'))
 }
 function format(x,n=0,minimum=n){
  if(typeof x!=='bigint')no('Проверьте число.')
  const digits=(x<0n?-x:x).toString().padStart(n+1,'0')
  let part=digits.slice(digits.length-n)
  while(part.length>minimum&&part.endsWith('0'))part=part.slice(0,-1)
  return (x<0n?'−':'')+digits.slice(0,digits.length-n).replace(/\B(?=(\d{3})+(?!\d))/g,'\u00a0')+(part?','+part:'')
 }
 function parseRows(rows){
  if(!Array.isArray(rows)||rows.length<2||rows.length>501)no('Нужны заголовки и от 1 до 500 строк товаров.')
  const labels=rows[0]
  if(!Array.isArray(labels)||labels.length<2||labels.length>80)no('Проверьте столбцы. В таблице должно быть от 2 до 80 столбцов.')
  const map=new Map()
  for(const [i,col]of labels.entries()){
   const name=header(col)
   const id=Object.keys(columnLabels).find(k=>columnLabels[k].includes(name))
   if(!id)continue
   if(map.has(id))no('Два одинаковых столбца. Оставьте по одному столбцу для каждого показателя.')
   map.set(id,i)
  }
  if(!map.has('sku')||!map.has('qty'))no('Не найдены «Артикул» и «Количество». Проверьте первую строку и единицы измерения.')
  const result=new Map()
  for(let i=1;i<rows.length;i++){
   const row=rows[i]
   const bad=msg=>no('Строка '+(i+1)+'. '+msg)
   if(!Array.isArray(row)||row.length!==labels.length)bad('Проверьте разделители и число столбцов.')
   const sku=clean(row[map.get('sku')])
   if(!sku||sku.length>160||/^[=+@]|[\u0000-\u001f\u007f-\u009f\u202a-\u202e\u2066-\u2069\u200b-\u200f]/.test(sku))bad('Укажите артикул текстом без формул и служебных символов.')
   if(result.has(sku))bad('Артикул также есть в строке '+result.get(sku).line+'. Сверьте повторяющиеся позиции отдельно.')
   const qty=scalar(row[map.get('qty')])
   if(qty===null||qty<1n)bad('Нужно целое положительное количество в штуках.')
   const v=map.has('net')?clean(row[map.get('net')]):''
   const kg=v?scalar(v,6):null
   if(v&&(kg===null||kg<=0n))bad('Проверьте массу нетто в кг. Допускается до шести знаков после запятой.')
   result.set(sku,{line:i+1,qty,kg})
  }
  return result
 }
 function compare(left,right){
  const a=parseRows(left),b=parseRows(right),issues=[]
  let common=0,massCount=0
  for(const [id,l] of a){
   const r=b.get(id)
   if(!r){issues.push([id,'Нет в упаковочном листе']);continue}
   common++
   if(l.qty!==r.qty)issues.push([id,'Количество, шт.',format(l.qty),format(r.qty)])
   if(l.kg!==null&&r.kg!==null){
    massCount++
    if(l.kg!==r.kg)issues.push([id,'Нетто, кг',format(l.kg,6,0),format(r.kg,6,0)])
   }
  }
  for(const id of b.keys())if(!a.has(id))issues.push([id,'Нет в инвойсе'])
  return {issues,common,massCount,invoice:a.size,packing:b.size}
 }
 // Hypothetical extra out-of-pocket spending is deliberately not allocated
 // to goods. It never changes the customs value or a tax in the ledger.
 function variant(budget,amount,minus=false){
  if(typeof budget!=='bigint'||budget<0n||typeof minus!=='boolean')no('Нет доступного расчёта.')
  const cents=scalar(amount,2)
  if(cents===null||cents<=0n)no('Введите положительную сумму в рублях с точностью до копейки.')
  if(minus&&cents>budget)no('Уменьшение больше бюджета. Уточните сумму.')
  return budget+(minus?-cents:cents)
 }
 function variants110(budget,minimum,text,slots){
  if(typeof budget!=='bigint'||typeof minimum!=='bigint'||minimum<0n||budget<minimum||typeof text!=='string'||text.length>3200||
    !Number.isInteger(slots)||slots<0||slots>100)no('Проверьте исходный бюджет и размер списка.')
  const rows=text.replace(/\r\n?/g,'\n').split('\n')
  while(rows.length&&!rows.at(-1).trim())rows.pop()
  if(!rows.length)no('Укажите хотя бы одну сумму.')
  if(rows.length>slots)no('В списке можно сравнить до 100 вариантов. Уберите лишние строки или очистите сравнение.')
  return rows.map((v,i)=>{
   const name='Строка '+(i+1)+'. '
   const match=/^([+−-]?)([0-9][0-9 .,\u00a0\u202f]*)$/.exec(v.trim())
   if(!match)no(name+'Укажите сумму в рублях. Для экономии поставьте минус перед числом.')
   let result
   try{result=variant(budget,match[2],['-','−'].includes(match[1]))}
   catch(e){no(name+(e instanceof RangeError?e.message:'Уточните сумму.'))}
   if(result<minimum)no(name+'Экономия затрагивает товар или обязательные платежи. Проверьте сумму.')
   return result
  })
 }
 function changes(saved,trace,alerted){
  return saved.map(row=>{
   const now=trace(row.code),then=row.history.at(-1)
   const units=['rate','foot','nt','ad','fee']
   const changed=!now?['code']:units.filter(k=>now[k]!==then[k])
   if(alerted.has(row.code)&&!changed.length)changed.push('publication')
   return {code:row.code,changed}
  })
 }
 // Only the public catalogue is accepted. No invoice text, client history,
 // browser settings, notes or user-specific subsets enter the exported object.
 function catalogue(db,info){
  const codes=Object.keys(db).filter(k=>/^\d{10}$/.test(k)).sort()
  if(!codes.length||codes.length!==info.count||!info.day||!/^\d{4}-\d{2}-\d{2}$/.test(info.day))
   no('Состав справочника не подтверждён. Обновите программу.')
  const entries=codes.map(code=>{
   const name=db[code]?.name
   if(typeof name!=='string'||!name.trim())no('Нет описания для одного из кодов. Обновите программу.')
   return {code,name}
  })
  // A downloaded file is always a dated snapshot. Offline copies cannot
  // prove that the server receipt still covers the current day.
  const spec=/*CATALOGUE99*/
  if(!Number.isFinite(Date.parse(info.day))||new Date(info.day).toISOString().slice(0,10)!==info.day)
   no('Не удалось проверить дату справочника.')
  return {...spec,date:info.day,count:entries.length,entries}
 }
 return Object.freeze({switches,preferences109,coverage109,flags109,parseRows,compare,format,scalar,variant,variants110,changes,catalogue})
})()
