// One read-only representation for the screen, a recheck and local exports.
// Input numbers remain owned by the original verified payment engine.
function createContract98(dictionary) {
 const freeze=value=>{
  if(value&&typeof value==='object'&&!Object.isFrozen(value)){
   Object.values(value).forEach(freeze)
   Object.freeze(value)
  }
  return value
 }
 const schema=freeze(dictionary)
 const iso=x=>typeof x==='string'&&/^(20\d{2})-\d\d-\d\d$/.test(x)&&Number.isFinite(Date.parse(x))&&new Date(x).toISOString().slice(0,10)===x
 const age=(a,b)=>iso(a)&&iso(b)?(Date.parse(b)-Date.parse(a))/86400000:null
 const status=key=>{
  const [label,tone]=Object.hasOwn(schema.statuses,key)?schema.statuses[key]:schema.statuses.UNVERIFIED
  return {label,tone}
 }
 function url(source,day){
  if(source==='kdt')return schema.issueHrefs.kdt
  if(source==='fx'&&iso(day))return schema.bank+day.split('-').reverse().join('/')
  const route=schema.linksBySource[source]
  if(route&&Object.hasOwn(schema.links,route)&&/^https:\/\//.test(schema.links[route]))return schema.links[route]
  const section=schema.sources.some(([key])=>key===source)?'source-'+source:'sources'
  return schema.home+'status.html#'+section
 }
 function reason(id,day){
  if(!Object.hasOwn(schema.blockers,id))id='input'
  const [state,sourceId,cause,next]=schema.blockers[id]
  return freeze({blockerId:id,status:state,severity:state==='ERROR'?'critical':'blocking',
    sourceId,cause,next,label:schema.labels[id==='tariff'?'tariffIssue':id]||schema.labels[sourceId]||schema.labels.package,
    href:schema.issueHrefs[id]||(['offline','network'].includes(id)?schema.home:url(sourceId,day))})
 }
 // A new log does not grant permission to use an older snapshot. A signed
 // bundle is checked separately by the existing edition and receipt validators.
 function deny(f){
  if(!iso(f.now)||!iso(f.base)||f.base>f.now||f.check&&(!iso(f.check)||f.check>f.now))return 'clock'
  if(!iso(f.day))return 'invalid'
  if(f.day>f.now)return 'future'
  if(f.invalid)return f.clockMismatch?'clock':'integrity'
  if(f.loading)return 'loading'
  if(!f.web)return 'offline'
  if(!f.online)return 'network'
  if(f.pending)return 'reload'
  if(!f.revisionId||f.installed!==f.revisionId||f.pin&&f.pin!==f.editionId)return 'edition'
  if(f.base!==f.day)return 'other'
  // Count whole calendar days in Moscow. Never extend a rule past its date.
  if(age(f.base,f.now)>=2)return 'expired'
  if(f.check!==f.base||!f.checkId||f.failed)return 'missing'
  if(f.review)return 'changed'
  if(f.conflict)return 'exchange'
  if(!f.verified||!iso(f.bankDay)||f.bankDay>f.day||age(f.bankDay,f.day)>15)return 'missing'
  return ''
 }
 const rowStatus=(r,d,current,eligible)=>{
  if(!r)return 'UNVERIFIED'
  if(r.state==='error')return 'ERROR'
  if(r.state==='review')return 'REVIEW'
  const when=Date.parse(r.checked)
  const match=Number.isFinite(when)&&Math.abs(when)<9e13&&new Date(when+10800000).toISOString().slice(0,10)===d
  return r.state==='ok'&&r.last&&r.checked===r.last&&!r.reason&&match&&eligible&&d===current?'OK':'UNVERIFIED'
 }
 function sources(f,steps,confirm){
  return schema.sources.map(([sourceId,label])=>{
   const r=steps?.[sourceId]
   return {sourceId,label,status:rowStatus(r,f.check,f.day,f.online&&f.web&&!f.pending&&!f.loading&&!f.invalid&&f.installed===f.revisionId&&age(f.day,f.now)>=0&&age(f.day,f.now)<2&&!!confirm?.(sourceId)),href:url(sourceId,f.day),
      checked:r?.checked||null,last:r?.last||null,revalidated:Number.isSafeInteger(r?.reused)&&r.reused>0?r.reused:0}
  })
 }
 const issued=new WeakSet()
 function context(f,extra=[]){
  const n=deny(f)
  const ids=[...new Set([...extra,n].filter(Boolean))]
  const blocks=ids.map(x=>reason(x,f.day))
  const main=blocks[0]
  const key=main?.status||'OK'
  const result=freeze({day:f.day||null,base:f.base||null,checked:f.check||null,
    revisionId:f.revisionId||null,editionId:f.editionId||null,checkId:f.checkId||null,confirmed:!main,
    status:main?'BLOCKED':'OK',state:key,blockers:blocks,blockerId:main?.blockerId||null,
    blockerCount:blocks.length,sourceId:main?.sourceId||'tariff',cause:main?.cause||'',
    next:main?.next||'',href:main?.href||url('tariff',f.day),
    bankDay:!main&&iso(f.bankDay)&&f.bankDay<=f.day?f.bankDay:null})
  issued.add(result)
  return result
 }
 const kinds=new Set(['supply','line','code','tariff','measure','document','issuer','check','blocker','result','export','history','source','revision','action'])
 function graph(supplyId,c,lines,events){
  const nodes=[],edges=[],seen=new Map()
  const add=(kind,key,data={})=>{
   if(!kinds.has(kind)||!key)throw Error('record')
   const id=kind+':'+key
   if(!seen.has(id)){seen.set(id,true);nodes.push({id,kind,...data})}
   return id
  }
  const touch=(from,to)=>edges.push([from,to])
  const root=add('supply',supplyId)
  const rev=add('revision',c.revisionId||'unverified',{day:c.base})
  const check=add('check',c.checkId||'unverified',{status:c.status,day:c.checked})
  touch(root,rev);touch(rev,check)
  const result=add('result',supplyId,{available:c.confirmed})
  const publish=add('export',supplyId,{scope:c.confirmed?'review':'questions'})
  const history=add('history',supplyId)
  touch(result,publish);touch(publish,history)
  if(c.blockers.length){
   for(const b of c.blockers){
    const hold=add('blocker',b.blockerId,{severity:b.severity,status:b.status})
    touch(check,hold);touch(hold,add('source',b.sourceId));touch(hold,result)
   }
  }else touch(check,result)
  for(const row of lines){
   const item=add('line',row.lineId,{index:row.index})
   touch(root,item)
   // Missing facts stay absent. Never invent a code, a certificate or issuer.
   let tariff
   if(row.code){
    const code=add('code',row.code)
    touch(item,code)
    tariff=add('tariff',row.code,{edition:c.revisionId,status:c.confirmed?'OK':'UNVERIFIED'})
    touch(code,tariff);touch(tariff,rev);touch(tariff,add('source','tariff'))
   }
   touch(item,check)
   for(const sourceId of row.measures||[]){
    const m=add('measure',row.lineId+'/'+sourceId)
    touch(tariff||item,m);touch(m,add('source',sourceId));touch(m,check)
   }
   for(const entry of row.documents||[]){
    const doc=add('document',entry.documentId,{status:entry.status})
    touch(item,doc)
    if(entry.sourceId){touch(doc,add('source',entry.sourceId));if(tariff&&entry.sourceId==='tariff')touch(tariff,doc)}
    for(const id of entry.measures||[])if(row.measures?.includes(id))
      touch(add('measure',row.lineId+'/'+id),doc)
    if(entry.issuerId){
     const org=add('issuer',entry.issuerId)
     touch(doc,org);touch(org,check)
    }
    touch(doc,check)
   }
  }
  for(const event of events){
   const step=add('action',event.auditId,{at:event.at,name:event.name,revisionId:event.revisionId,blockerId:event.blockerId})
   touch(history,step)
   if(event.lineId&&seen.has('line:'+event.lineId))touch(step,add('line',event.lineId))
   if(event.checkId)touch(step,add('check',event.checkId))
   if(event.revisionId)touch(step,add('revision',event.revisionId))
   if(event.sourceId)touch(step,add('source',event.sourceId))
   if(event.blockerId)touch(step,add('blocker',event.blockerId))
  }
  return freeze({nodes,edges})
 }
 // Audit evidence contains only identifiers and timestamps. It does not
 // duplicate invoice text, client names, documentary numbers or payments.
 function audit(supplyId,c,at,seq,name){
  if(!supplyId||!Number.isSafeInteger(seq)||seq<=0||typeof name!=='string'||!/^[A-Za-z][\w-]{0,62}$/.test(name))throw Error('audit')
  return freeze({supplyId,auditId:supplyId+'-'+seq,at,name,checkId:c.checkId,
    day:c.day,sourceId:c.sourceId,revisionId:c.revisionId,blockerId:c.blockerId})
 }
 function amounts(c,r,usage=null){
  if(!issued.has(c)||!c.confirmed||c.blockers.length||!c.revisionId||!c.checkId||!r)return null
  const ledger={}
  const fields=Object.keys(schema.descriptions).concat(Object.keys(schema.otherAmounts).filter(k=>Object.hasOwn(r,k)))
  for(const key of fields){
   const value=r[key]
   if(!Number.isFinite(value)||!Number.isSafeInteger(Math.round(value*100)))return null
   const [sourceId,formula]=schema.otherAmounts[key]||[schema.amounts[key],schema.descriptions[key]]
   if(!sourceId||!formula||!schema.amountLabels[key])return null
   const uses=usage===null||usage[key]?.length
   const currencies=usage&&uses?[...usage[key]]:[]
   ledger[key]={key,label:schema.amountLabels[key],value,day:c.day,base:c.base,checked:c.checked,
    bankDay:uses?c.bankDay:null,currencies,revisionId:c.revisionId,
    sourceId,checkId:c.checkId,formula,href:url(sourceId,c.day)}
  }
  return freeze(ledger)
 }
 // Wording follows the relevant input, not the existence of a CBR
 // table or an unrelated EUR duty in the same shipment.
 function rateLabel(q,kind){
  const fx=kind==='customPre'?q.include==='Добавить'&&q.freight&&q.fc!=='RUB':
   q.goods.some(item=>item.cur!=='RUB')
  return schema.rateLabels[kind][fx?1:0]
 }
 return freeze({rateLabel,status,deny,reason,context,iso,age,graph,audit,amounts,sources,terms:schema.terms,events:schema.events,commands:schema.commands,labels:schema.labels,
   home:schema.home,fx:schema.fx,url})
}
if(typeof window==='undefined'&&typeof module==='object'&&module.exports)module.exports=createContract98
