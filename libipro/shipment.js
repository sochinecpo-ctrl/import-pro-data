// Read once for a screen or an export. No original input, rate or payment
// is written here. Old audit entries are presentation history only.
const Chain99=(()=>{
 const api=Contract98
 const memory=createRecords99(api,()=>crypto.getRandomValues(new Uint8Array(16)),()=>new Date().toISOString())
 const temporary={}
 const owners=new WeakMap()
 const choice=x=>x?.c&&typeof x.c==='object'?x.c:x
 const dates=(q,issues=[])=>DayRates34.status98(q,issues)
 const owner=o=>{
  const key=choice(o)
  if(!key||typeof key!=='object')throw Error('Нет данных поставки.')
  if(!owners.has(key))owners.set(key,{})
  return owners.get(key)
 }
 const identity=new WeakMap()
 const serials=new WeakMap()
 function resetIndexes(o,q,rows){
  if(!o||!q?.goods?.length||!rows)return
  if(rows.length!==q.goods.length)throw Error('В копии изменилось число строк.')
  const reg={next:Math.max(0,...rows)+1,seen:new Set(rows)}
  serials.set(owner(o),reg)
  q.goods.forEach((item,i)=>identity.set(item,rows[i]))
 }
 function numbered(o,q){
  const rows=q?.goods||[]
  if(!rows.length)return []
  const key=owner(o)
  let reg=serials.get(key)
  if(!reg){
   const first=indexes(q)
   resetIndexes(o,q,first)
   return first
  }
  const available=new Set()
  return rows.map(item=>{
   let num=identity.get(item)
   const original=Number(item.row43)
   if(!(num>0)&&Number.isSafeInteger(original)&&original>0&&original<=9999999)num=original
   if(!Number.isSafeInteger(num)||num<1||num>9999999||available.has(num)){
    if(reg.next>9999999)reg.next=1
    while(reg.seen.has(reg.next))reg.next++
    num=reg.next++
   }
   available.add(num);reg.seen.add(num)
   identity.set(item,num)
   return num
  })
 }
 const reserved=(p,q)=>p&&typeof p.checked8==='string'&&odGet19(p,q)==='unknown'
 function status(q,extra=[]){
  const reasons=[...extra]
  if(q?.goods?.some(p=>reserved(p,q)))reasons.push('origin')
  return dates(q,reasons)
 }
 function indexes(q){
  const values=q?.goods?.map(p=>typeof p?.row43==='string'&&/^[1-9]\d{0,6}$/.test(p.row43)?Number(p.row43):p?.row43)||[]
  const named=values.every(k=>Number.isSafeInteger(k)&&k>0&&k<=9999999)&&new Set(values).size===values.length
  return named?values:values.map((_,i)=>i+1)
 }
 function audit(o,q,name,row=null,paint=false,add=[]){
  if(!o||!q)return
  const context=status(q,add)
  return memory.record(owner(o),context,name,row,paint)
 }
 function keep(o,q,issues=[],single=false){
  if(single){
   if(q?.goods?.length!==1)throw Error('Быстрый расчёт рассчитан на одну позицию.')
   // Each keystroke builds a new, disposable item for the same line.
   resetIndexes(o,q,[1])
  }
  const key=owner(o)
  const context=status(q,issues)
  if(!memory.auditTrail(key,1).length)memory.record(key,context,'opened')
  return memory.exportCopy(key,numbered(o,q))
 }
 function check(snapshot,rows){
  if(snapshot===undefined)return true
  memory.validate(snapshot)
  if(rows&&JSON.stringify(snapshot.lines)!==JSON.stringify(rows))throw Error('Номера строк расходятся с сохранённой копией. Откройте исходный файл.')
  return true
 }
 function recover(o,snapshot,q){
  check(snapshot)
  resetIndexes(o,q,snapshot?.lines)
  memory.restore(owner(o),snapshot)
  audit(o,q,'restored')
 }
 function trace(o){return memory.auditTrail(owner(o))}
 function link(a,b){
  if(!a||!b)return
  const from=owner(a),to=owner(b)
  memory.bind(from,to)
  if(serials.has(from))serials.set(to,serials.get(from))
 }
 const moneyKeys=['buy','ref','customPre','pre','post','cv','bank','fin','tax','cash','net','fee','duty','guard','vat','exc','recycle','sale','gross','profit','delta']
 // customPre is one shipment total. Its line allocation is contained in adj.
 const lineKeys=moneyKeys.filter(k=>k!=='customPre').concat(['ad6','spec6','comp6','fixed6','dutyBase8','duty75','adj','unit'])
 // Re-use the original compute path. A restored total, or even a balanced
 // table that no longer matches its inputs, is never a source of money.
 function same(q,result,repeat=true){
  if(!result||!Array.isArray(q?.goods)||!q.goods.length||!matchPayments20(result,q))return false
  if(!repeat)return true
  if(validate(q).length||gateQuestions19(q))return false
  const fresh=calc(q)
  const equal=(a,b,k)=>typeof a[k]==='number'&&Number.isFinite(a[k])&&a[k]===b[k]
  return fresh.rows.length===result.rows.length&&moneyKeys.every(k=>equal(fresh,result,k))&&
    fresh.rows.every((v,i)=>lineKeys.every(k=>equal(v,result.rows[i],k))&&v.raw17===result.rows[i].raw17)
 }
 function currencies(q){
  const fx=DayRates34.bank(q.date)
  const input=new Set(),specific=new Set(),delivery=new Set()
  function add(set,code){
   if(code==='RUB')return
   if(!['CNY','EUR','USD'].includes(code)||!Number.isFinite(fx?.[code])||fx[code]<=0||q.rates?.[code]?.cb!==fx[code])
    throw Error('Курс на дату ДТ не подтверждён. Проверьте валюту и дату.')
   set.add(code)
  }
  for(const p of q.goods){
   add(input,p.cur)
   const rule=parseDutyText(tariff(p,q))
   if(rule?.specific)add(specific,rule.specific.currency)
   if(modes8.includes(p.pref)){
    const raw=fcase8(p,q)?.raw
    if(typeof raw==='string'&&!raw.startsWith('x')){
     const alt=parseDutyText(raw)
     if(alt?.specific)add(specific,alt.specific.currency)
    }
   }
  }
  if(q.include==='Добавить'&&q.freight)add(delivery,q.fc)
  // The total customs value can be entered directly. Its per-line
  // distribution still uses reference weights when there is more than one line.
  const customs=q.custom===''||q.goods.length>1?[...new Set([...input,...delivery])]:[]
  const duty=[...new Set([...customs,...specific])]
  const effects=[...new Set([...input,...delivery,...specific])]
  const tax=[...new Set([...duty,...customs])]
  const ledger={buy:[...input],ref:[...input],pre:[...delivery],customPre:[...delivery],bank:[...input],cv:q.custom===''?customs:[],
   duty,guard:customs,fee:q.fee===''&&q.custom===''&&!(q.date>='2026-01-01'&&q.goods.some(elec))?customs:[],vat:tax,tax,cash:effects,net:effects,sale:effects,gross:effects,profit:effects,delta:[...input]}
  const rates=effects.sort().map(currency=>({currency,value:fx[currency],effective:fx.effective,
   payment:input.has(currency)||delivery.has(currency)?q.rates[currency].pay||q.rates[currency].buy||fx[currency]:null,
   sourceId:'fx',href:api.url('fx',q.date)}))
  function purpose(k){
   const names=[]
   if(input.has(k))names.push('Товары')
   if(delivery.has(k))names.push('Доставка')
   if(specific.has(k))names.push('Пошлина')
   return names.length?names.join(', '):'Справочно'
  }
  return {ledger,rates,purpose}
 }
 // A confirmed CBR table does not mean the transaction used a conversion.
 // Null denotes an unfinished form, distinct from a complete RUB-only case.
 function release(){
  const id=Feed27.active()
  for(const f of [Feed27.live.installed,Feed27.live.remote]){
   if(f&&f.head===id&&f.date===official.date&&Number.isSafeInteger(f.release)&&f.release>0)
    return 'Выпуск № '+f.release
  }
  return ''
 }
 function usage(q){
  if(!q?.goods?.length||!status(q).confirmed)throw Error('Для выгрузки курсов требуется подтверждённая редакция.')
  return currencies(q).purpose
 }
 function applied(q){
  if(!q?.goods?.length||!status(q).confirmed)return null
  try{return currencies(q).rates.length!==0}catch{return null}
 }
 function project(q,r,repeat=true){
  const context=status(q)
  const no=c=>({context:c,amounts:null,rates:[]})
  if(!context.confirmed)return no(context)
  if(!r)return no(status(q,['pending']))
  try{
   if(!same(q,r,repeat))return no(status(q,['result']))
   const {rates,ledger}=currencies(q)
   const amounts=api.amounts(context,r,ledger)
   if(!amounts)return no(status(q,['result']))
   return {context,amounts,rates}
  }catch{return no(status(q,['result']))}
 }
 function requireProof(q,r){
  const result=project(q,r)
  if(!result.amounts)throw Error(result.context.cause+' Итог закрыт. '+result.context.next)
  return result
 }
 // Every measurement names the actual published source it came from.
 // A reference in a tariff or measure is not evidence of applicability.
 function facts(q,c,o){
  const index=numbered(o,q)
  const book=c.confirmed?Feed27.currentDB():null
  return (q.goods||[]).map((p,i)=>{
   const code=typeof p.code==='string'&&/^\d{10}$/.test(p.code)?p.code:''
   const entry=code&&book?.items?.[code]
   const measures=new Set(),docs=new Map()
   function attach(key,kind){
    if(typeof key!=='string'||!Object.hasOwn(book.documents,key))return
    const source=book.documents[key]
    if(!source?.sha256||!/^[a-f0-9]{64}$/.test(source.sha256))return
    const documentId=key+'-'+source.sha256
    if(!docs.has(documentId))docs.set(documentId,{documentId,status:'UNVERIFIED',sourceId:kind,measures:[]})
    const doc=docs.get(documentId)
    if(kind!=='tariff'&&!doc.measures.includes(kind))doc.measures.push(kind)
    if(source.checkedOn===c.day)doc.status='OK'
    if(/^gr\d{2}$/.test(key)&&/^Решение Совета ЕЭК № /.test(source.title))doc.issuerId='eec-council'
   }
   if(entry){
    for(const rule of entry.rates||[])for(const ref of rule.docs||[])attach(ref,'tariff')
    for(const ref of entry.checks||[]){
     const item=typeof ref==='string'&&book?.measures?.[ref]
     if(!item)continue
     measures.add('register')
     for(const key of item.docs||[])attach(key,'register')
    }
   }
   return {index:index[i],code,measures:[...measures],documents:[...docs.values()]}
  })
 }
 const describe=(o,q,c)=>memory.describe(owner(o),c,facts(q,c,o))
 function knownProjection(v){
  if(!v?.s||!v.r||!status(v.s).confirmed)return false
  try{
   if(validate(v.s).length||gateQuestions19(v.s))return false
   const original=calc(v.s)
   return Object.keys(all).every(k=>Number.isFinite(v.r[k])&&original[k]===v.r[k])
  }catch{return false}
 }
 // UI actions are identified by the existing control, never by copying
 // invoice text, document numbers or personal names into the audit trail.
 function form(q){
  let blocks=[]
  try{
   if(!q.goods.length||q.goods.some(p=>!p.code||!p.origin||!p.qty||!p.price))blocks=['input']
   else if(q.goods.some(p=>p?.vehicle22&&Vehicle22.status(p,q)?.ok===false))blocks=['recycle']
   else if(q.goods.some(p=>reserved(p,q)))blocks=['origin']
  }catch{blocks=['input']}
  const c=status(q,blocks),last=trace(q).at(-1)
  if(last&&(last.day!==c.day||last.checkId!==c.checkId||last.blockerId!==c.blockerId||
    last.revisionId!==c.revisionId||last.editionId!==c.editionId))
    audit(q,q,last.day!==c.day?'editDay':'warning',null,true,blocks)
  return keep(q,q,blocks)
 }
 function change(event){
  const e=event.target
  if(!e?.matches?.('input,select,textarea')||!e.closest('#stage8,#view8,#inside8')||
   e.closest('#start19,#hub58,#window58')||e.type==='file'||e.type==='password'||e.type==='hidden')return
  const path=e.dataset.k||e.id||''
  const match=path.match(/goods[.-](\d+)[.-]/)
  const kind=/od19/.test(path)?'origin':/date8/.test(path)?'editDay':
    /proof|document|maker|issue|doc/.test(path)?'document':'input'
  const lines=numbered(S,S)
  const line=match?lines[Number(match[1])]||null:null
  audit(S,S,kind,line)
 }
 // No event is allowed to submit a form or change its value.
 document.addEventListener('change',change)
 // A visible total is a short-lived projection. A clock tick, loss of the
 // connection, changed proof or revocation also invalidates an already open
 // result. Keep the input objects, selected date, codes and answers intact.
 let scheduled=false
 function changed(){
  if(scheduled)return
  scheduled=true
  queueMicrotask(()=>{
   scheduled=false
   if(document.readyState==='loading'||!S)return
   const quick=$('fast18')
   const instant=quick&&DayRates34.block98(qread18('date'))
   const stopped=DayRates34.block98(S.date,S.pin27)
   if(quick&&instant){
    const out=$('q18_result')
    if(out&&out.dataset.stop99!==instant){
     out.dataset.stop99=instant
     refreshQuick18()
    }
   }else $('q18_result')?.removeAttribute('data-stop99')
   if($('stage8')&&stopped&&(result||res8||$('stage8').dataset.valid99)){
    $('stage8').removeAttribute('data-valid99')
    result=null;res8=null
    if($('modal8')?.open&&!quick&&!$('dayPane34'))close8()
    if(enabled8){
     if(step8===3)paint8()
     else preview8()
    }else if(!$('start19')&&$('view')){
     if(tab===4||tab===5)draw()
     else refresh()
    }
    form(S)
   }
   if($('dayPane34'))$('dayPane34').innerHTML=DayRates34.view(DayRates34.dateOfPanel())
   DayRates34.draw()
   document.dispatchEvent(new Event('ipro:authority'))
  })
 }
 function listen(){
  Feed27.on(changed)
  for(const type of ['ipro:roll-day','ipro:edition','visibilitychange'])document.addEventListener(type,changed)
  for(const type of ['pageshow','offline','online'])window.addEventListener(type,changed)
  new MutationObserver(changed).observe(document.documentElement,{attributes:true,attributeFilter:['data-ipr-edition']})
 }
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',listen,{once:true})
 else queueMicrotask(listen)
 function scenario(row,name){
  const q=copy(row.s)
  recover(q,row.trace99,q)
  audit(q,q,name)
  return q
 }
 function startSave(q,r){
  const signed=requireProof(q,r)
  const id=form(q).supplyId
  const fingerprint=JSON.stringify([q,patch,edition17])
  const ref=JSON.stringify(signed.amounts)
  return ()=>{
   if(q!==S||form(q).supplyId!==id||fingerprint!==JSON.stringify([q,patch,edition17])||
      JSON.stringify(requireProof(q,r).amounts)!==ref)
    throw Error('Поставка или проверка изменилась. Повторите выгрузку.')
  }
 }
 return Object.freeze({form,scenario,startSave,status,project,release,usage,applied,requireProof,knownProjection,describe,keep,check,recover,audit,trace,link,indexes,numbered,temporary})
})()
