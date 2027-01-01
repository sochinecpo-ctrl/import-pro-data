// A shipment has an identity outside of the calculator's input. Nothing in
// saved history can authorise a rate, a concession, a document or a payment.
function createRecords99(api,entropy,now){
 const records=new WeakMap()
 const uuid=()=>Array.from(entropy(),x=>x.toString(16).padStart(2,'0')).join('')
 const valid=x=>typeof x==='string'&&/^[0-9a-f]{32}$/.test(x)
 const reference=x=>typeof x==='string'&&/^[a-f0-9]{64}$/.test(x)?x:null
 const date=x=>api.iso(x)?x:null
 const stamp=x=>typeof x==='string'&&x.length<=36&&api.iso(x.slice(0,10))&&Number.isFinite(Date.parse(x))&&
   /^20\d\d-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?(?:Z|[+-]\d\d:\d\d)$/.test(x)
 const receipt=x=>{
  const entry=typeof x==='string'?x.split('/'):[]
  return entry.length===2&&stamp(entry[0])&&reference(entry[1])?x:null
 }
 const expect=test=>{if(!test)throw Error('История поставки не прошла проверку. Откройте исходную копию.')}
 const fields=(o,keys)=>o&&Object.getPrototypeOf(o)===Object.prototype&&Object.keys(o).length===keys.length&&keys.every(k=>Object.hasOwn(o,k))
 const validIssues=ids=>Array.isArray(ids)&&ids.length<=40&&new Set(ids).size===ids.length&&
  ids.every(id=>typeof id==='string'&&api.reason(id).blockerId===id)
 const validScope=s=>Array.isArray(s)&&s.length===8&&s.slice(0,4).every(x=>x===null||api.iso(x))&&
  s[4]===reference(s[4])&&s[5]===reference(s[5])&&s[6]===receipt(s[6])&&validIssues(s[7])
 const validName=name=>typeof name==='string'&&Object.hasOwn(api.events,name)
 const positive=n=>Number.isSafeInteger(n)&&n>0&&n<=9999999
 function validate(data){
  expect(fields(data,['format','supplyId','documentId','lines','events','scopes']))
  expect(data.format==='ipro-lineage/1'&&valid(data.supplyId)&&valid(data.documentId)&&data.documentId!==data.supplyId)
  expect(Array.isArray(data.lines)&&data.lines.length<=500&&data.lines.every(positive)&&new Set(data.lines).size===data.lines.length)
  expect(Array.isArray(data.scopes)&&data.scopes.length>0&&data.scopes.length<=5000&&data.scopes.every(validScope))
  expect(Array.isArray(data.events)&&data.events.length>0&&data.events.length<=25000)
  for(const a of data.events){
   expect(Array.isArray(a)&&a.length===4&&stamp(a[0])&&validName(a[1])&&Number.isSafeInteger(a[2])&&
    a[2]>=0&&a[2]<data.scopes.length&&(a[3]===null||positive(a[3])))
  }
  return true
 }
 const init=()=>({format:'ipro-lineage/1',supplyId:uuid(),documentId:uuid(),lines:[],events:[],scopes:[]})
 const save=(owner,data)=>{
  const item={data,keys:new Map(data.scopes.map((v,i)=>[JSON.stringify(v),i]))}
  records.set(owner,item)
  return item
 }
 const get=owner=>records.get(owner)||save(owner,init())
 function restore(owner,saved){
  if(saved===undefined){records.delete(owner);return}
  validate(saved)
  // Never keep references to a JSON object supplied by a caller.
  save(owner,JSON.parse(JSON.stringify(saved)))
 }
 function scope(c){
  return [date(c.day),date(c.base),date(c.checked),date(c.bankDay),reference(c.revisionId),
   reference(c.editionId),receipt(c.checkId),c.blockers.map(v=>v.blockerId)]
 }
 function eventAt(data,n){
  const [at,name,idx,row]=data.events[n]
  const [day,base,checked,bankDay,revisionId,editionId,checkId,blockerIds]=data.scopes[idx]
  const blockerId=blockerIds[0]||null
  const sourceId=blockerId?api.reason(blockerId,day).sourceId:'tariff'
  const event=api.audit(data.supplyId,{day,revisionId,checkId,blockerId,sourceId},at,n+1,name)
  return {...event,base,checked,bankDay,editionId,blockerIds:[...blockerIds],documentId:data.documentId,
    lineId:row?data.supplyId+'-'+row:null}
 }
 function record(owner,c,name,line=null,paint=false){
  expect(validName(name)&&(line===null||positive(line)))
  const {data,keys}=get(owner)
  const current=scope(c),key=JSON.stringify(current),index=keys.get(key)??data.scopes.length
  const last=data.events.at(-1)
  if(paint&&last&&last[1]===name&&last[2]===index&&last[3]===line)return eventAt(data,data.events.length-1)
  expect(validScope(current)&&data.events.length<25000&&index<5000)
  const at=now()
  expect(stamp(at))
  if(!keys.has(key)){keys.set(key,index);data.scopes.push(current)}
  data.events.push([at,name,index,line])
  return eventAt(data,data.events.length-1)
 }
 function exportCopy(owner,rows){
  const {data}=get(owner)
  const result={...data,lines:[...rows]}
  validate(result)
  return JSON.parse(JSON.stringify(result))
 }
 function bind(a,b){if(a&&b&&a!==b)records.set(b,get(a))}
 function describe(owner,c,rows,limit=60){
  const {data}=get(owner)
  const {supplyId,documentId}=data
  const lines=rows.map(row=>({...row,lineId:supplyId+'-'+row.index,documents:[
    {documentId,status:'UNVERIFIED',measures:[]},...row.documents]}))
  const events=[]
  for(let n=Math.max(0,data.events.length-limit);n<data.events.length;n++)events.push(eventAt(data,n))
  const graph=api.graph(supplyId,c,lines,events)
  return {supplyId,documentId,checkId:c.checkId,sourceId:c.sourceId,blockerId:c.blockerId,revisionId:c.revisionId,
    auditId:events.at(-1)?.auditId||null,lines,context:c,events,count:data.events.length,graph}
 }
 function auditTrail(owner,n=20){
  const {data}=get(owner)
  return data.events.slice(-n).map((_,i,items)=>eventAt(data,data.events.length-items.length+i))
 }
 return Object.freeze({restore,record,bind,validate,exportCopy,describe,auditTrail})
}
if(typeof window==='undefined'&&typeof module==='object'&&module.exports)module.exports=createRecords99
