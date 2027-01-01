// Logistics comparisons and private scenarios never write freight into a declaration or calculator.
const logistics127=(()=>{
 const {key,clean,integer,decimal,digits,fmt,day,fail,get,id,roles}=dossier127
 function iso(value){
  const code=key(value).replace(/[\s-]/g,'')
  if(!/^[A-Z]{3}[UJZ]\d{7}$/.test(code))return {code,ok:false,why:'Нужны три латинские буквы, U, J или Z и семь цифр.'}
  const chars='0123456789A_BCDEFGHIJK_LMNOPQRSTU_VWXYZ'
  let sum=0
  for(let i=0;i<10;i++)sum+=chars.indexOf(code[i])*2**i
  const digit=sum%11%10,ok=Number(code[10])===digit
  return {code,ok,digit,why:ok?'Контрольная цифра совпала.':'Проверьте номер. Для первых 10 знаков контрольная цифра — '+digit+'.'}
 }
 function nonnegative(s,p,label,positive=false){
  const n=decimal(s,p,true)
  if(n===null||(positive&&n==='0'))fail(label+' — '+(positive?'нужно положительное число':'укажите число от нуля')+(p?' с точностью до '+p+' знаков.':' без дробной части.'))
  return integer(n,p)
 }
 function daily(start,end,free,price,count){
  const first=day(start),last=day(end)
  if(!first||!last||last<first)fail('Укажите обе даты. Проверьте, что конец периода следует за его началом.')
  const days=(Date.parse(last)-Date.parse(first))/86400000+1
  const off=nonnegative(free,0,'Бесплатные дни'),c=nonnegative(count,0,'Количество контейнеров',true)
  const tariff=nonnegative(price,2,'Цена за сутки')
  if(off>100000n||days>100000||c>5000n)fail('Проверьте число дней и количество контейнеров.')
  const bill=Math.max(0,days-Number(off))
  return {days,bill,total:digits(BigInt(bill)*c*tariff),tariff:digits(tariff),count:String(c)}
 }
 // Largest remainders. Stable tie break by original line number, no floating point amounts.
 function split(total,list,weights){
  if(!list.length||list.length!==weights.length||weights.some(n=>typeof n!=='bigint'||n<=0n)||total<0n)fail('Укажите положительную базу распределения для каждой строки.')
  const mass=weights.reduce((a,b)=>a+b,0n)
  const parts=list.map((item,i)=>({item,i,share:total*weights[i]/mass,rest:total*weights[i]%mass}))
  let rest=total-parts.reduce((s,x)=>s+x.share,0n)
  for(const x of parts.slice().sort((a,b)=>a.rest===b.rest?a.i-b.i:a.rest>b.rest?-1:1)){
   if(rest===0n)break
   x.share++;rest--
  }
  if(rest!==0n)fail('Сверьте базу распределения.')
  return parts
 }
 function allocation(price,lines,mode){
  if(!['weight','amount','containers','equal'].includes(mode))fail('Выберите способ распределения.')
  if(!lines.length||lines.length>5000)fail('Укажите от 1 до 5 000 позиций.')
  const total=nonnegative(price,2,'Сумма перевозки')
  const buckets=new Map()
  const containers=lines.some(x=>clean(x.container))
  if(mode==='containers'&&!containers)fail('Для этого способа нужен номер контейнера в каждой строке.')
  for(const [index,row] of lines.entries()){
   const code=iso(row.container)
   if(containers&&(!code.ok||code.code[3]!=='U'))fail('Строка '+(index+1)+'. Уточните номер грузового контейнера. '+code.why)
   if(!clean(row.title))fail('В строке '+(index+1)+' нет наименования или артикула.')
   const number=containers?code.code:'Вся партия'
   const item={title:clean(row.title),index,weight:mode==='equal'?1n:nonnegative(row.weight,6,'Строка '+(index+1),true)}
   if(!buckets.has(number))buckets.set(number,{number,items:[],mass:0n})
   const group=buckets.get(number)
   group.items.push(item);group.mass+=item.weight
  }
  if(mode==='amount'&&(new Set(lines.map(x=>key(x.cur))).size!==1||!lines.every(x=>/^[A-Z]{3}$/.test(key(x.cur)))))fail('Для распределения по стоимости нужна одна валюта с трёхбуквенным кодом.')
  const list=[...buckets.values()]
  const charges=split(total,list,list.map(g=>mode==='containers'?1n:g.mass))
  const groups=[],rows=[]
  for(const {item:g,share} of charges){
   groups.push([g.number,String(g.items.length),digits(share)])
   for(const {item,share:amt} of split(share,g.items,g.items.map(x=>x.weight)))rows.push({
    index:item.index,number:g.number,title:item.title,amount:digits(amt),source:lines[item.index].weight
   })
  }
  if(rows.reduce((n,r)=>n+integer(r.amount),0n)!==total)fail('Сумма строк не совпала с перевозкой.')
  rows.sort((a,b)=>a.index-b.index)
  return {total:digits(total),groups,rows}
 }
 function fleet(files){
  const all=new Map(),missing=[]
  const docs=files.filter(doc=>['dt','carriage','packing','china'].includes(doc.role))
  for(const doc of docs){
   const use=[...doc.rows.filter(x=>x.fields.container),...(doc.xml?.bundles||[])]
   if(doc.base.fields.container)use.push(doc.base)
   if(!use.length)missing.push(doc)
   for(const r of use){
    const label=r.fields.container
    const checked=iso(get(r,'container'))
    const code=checked.code||label.raw
    if(!all.has(code))all.set(code,[])
    all.get(code).push({doc,r,checked,code,seal:get(r,'seal'),cartons:get(r,'cartons'),src:label.src})
   }
  }
  const out=[]
  for(const [code,rows] of all){
   const why=[]
   if(!rows[0].checked.ok)why.push(rows[0].checked.why)
   else if(code[3]!=='U')why.push('Идентификатор оборудования. Уточните номер самого контейнера.')
   if(new Set(rows.map(x=>x.doc)).size<rows.length)why.push('Повтор номера в файле. Проверьте разбивку по товарам.')
   for(const role of ['carriage','dt'])if(!rows.some(x=>x.doc.role===role))why.push('Нет пары в документе «'+roles[role]+'».')
   for(const [k,t] of [['seal','пломбы'],['cartons','грузовые места']]){
    if(rows.some(x=>!x[k]))why.push('Не везде указаны '+t+'.')
    if(new Set(rows.map(x=>x[k]).filter(Boolean)).size>1)why.push('Различаются '+t+'.')
   }
   out.push({code,rows,why})
  }
  return {out,missing}
 }
 function priceRows(files){
  const invoices=files.filter(x=>x.role==='invoice'),past=files.filter(x=>x.role==='history')
  const index=new Map()
  function pick(row,doc){
   const fields=['sku','model','gtin','code','origin','currency','unit','terms','place','brand','seller'].map(k=>row.fields[k]?get(row,k):get(doc.base,k))
   const [sku,model,gtin,code,country,cur,unit,terms]=fields
   const price=get(row,'price'),when=get(row,'day')||get(doc.base,'day')
   if(!price||price==='0'||!country||!cur||!unit||!fields[10]||!(sku||model||gtin)||!terms||!code||code.length!==10||
      Object.values(doc.base.fields).some(x=>x.v===null||x.src.ocr)||
      Object.values(row.fields).some(x=>x.v===null||x.src.ocr))return null
   return {token:JSON.stringify(fields),sku:sku||model||gtin,when,price,cur,unit,row,doc}
  }
  let skipped=0
  for(const doc of past)for(const row of doc.rows){
   const x=pick(row,doc)
   if(!x||x.price==='0'||!x.when){skipped++;continue}
   if(!index.has(x.token))index.set(x.token,[])
   index.get(x.token).push(x)
  }
  const out=[]
  for(const doc of invoices)for(const r of doc.rows){
   const m=pick(r,doc),entry={row:r,doc,sku:id(r)||'Без артикула'}
   if(!m||!m.when){out.push({...entry,why:'Не хватает сопоставимых полей или даты.'});continue}
   const candidates=(index.get(m.token)||[]).filter(x=>x.when<m.when)
   if(!candidates.length){out.push({...m,why:'Нет прежних сопоставимых цен.'});continue}
   const recent=candidates.reduce((a,x)=>x.when>a?x.when:a,'')
   const list=candidates.filter(x=>x.when===recent)
   const ref=list[0]
   if(new Set(list.map(x=>x.price)).size>1){out.push({...m,why:'В последней поставке цены различаются.'});continue}
   const value=integer(m.price,8),base=integer(ref.price,8)
   const abs=value>=base?value-base:base-value
   const bp=(abs*10000n+base/2n)/base
   out.push({...m,ref,pct:(value<base?'-':value>base?'+':'')+digits(bp),direction:value===base?'Совпадает':value<base?'Ниже':'Выше'})
  }
  return {rows:out,skipped}
 }
 return Object.freeze({iso,daily,allocation,fleet,priceRows})
})()
