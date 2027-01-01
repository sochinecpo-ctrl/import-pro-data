// This adapter only *narrows* eligibility. Each request reads the live
// validator again. A saved date, an archived amount, a fresh exchange file,
// restored settings or a new page by itself cannot authorise a payment.
 // The ledger counts HTTP 304 replies that the source returned in this
 // run, not offline reserve files. Check their receipts before labelling a
 // section, and never promote a cache hit alone to a new edition.
 function witness98(key,d){
  const z=Feed27.live,m=z.remote,c=z.cloud,r=c?.log,t=c?.trace,s=r?.steps?.[key]
  if(!s||s.state!=='ok'||s.checked!==s.last||s.reason||s.count<=0||
     !r?.trace?.sha256||r.trace.asOf!==d||!t?.data||t.meta?.sha256!==r.trace.sha256||
     t.data.day!==d||r.day!==d||!m||r!==m.sync||r.head!==m.head||m.head!==Feed27.active()||
     !sameDay36(r.at,d)||!sameDay36(r.started,d)||!sameDay36(s.checked,d)||
     s.checked<r.started||s.checked>r.at)return false
  const list=t.data.sources?.[key]
  if(!Array.isArray(list)||!list.length||list.length!==s.seen)return false
  let checked=0
  for(const event of list){
   if(!Array.isArray(event)||event.length!==4||!event[0]||!event[1]||
      typeof event[3]!=='string'||event[3]<r.started||event[3]>s.checked)return false
   if(event[2]===304)checked++
   else if(event[2]!==200)return false
  }
  return checked===(s.reused===undefined?0:s.reused)
 }
 function facts98(d,pin){
  const z=Feed27.live,m=z.remote,c=z.cloud,r=c?.log,now=today()
  const stamp=document.documentElement.dataset.iprEdition
  const current=official.date,revisionId=Feed27.active(),installed=Feed27.installed()
  const loading=!!(z.loading||z.busy||c?.reading||z.web&&stamp==='loading')
  const log=!!(r&&m&&m.sync===r&&r.head===revisionId&&m.head===revisionId)
  const failed=!!(!log||!r.steps||groups36.some(k=>!r.steps[k]||r.steps[k].state==='error'))
  const review=!!(log&&r.steps&&groups36.some(k=>r.steps[k]?.state==='review'))
  const online=!!(z.online&&navigator.onLine!==false&&!c?.offline&&!z.fault&&stamp==='valid')
  const invalid=!!(z.blocked||stamp==='mismatch'||stamp==='clock'||m?.event==='rollback')
  let verified=false,bankDay=null,conflict=false
  try{
   // The exact page, release, fifteen reports, original event lists,
   // underlying files and CBR receipts must all agree on the requested date.
   if(day(d)&&d<=now&&d===current&&!failed&&!review&&online&&!invalid&&!loading&&
      !z.pending&&log&&z.web&&Contract98.age(d,now)<2&&verifiedAt98(d)&&groups36.every(k=>witness98(k,d))){
    const a=official.fx8?.[d]
    conflict=!valid(a,d)||!same(a,checked(d))
    verified=!conflict
    if(verified)bankDay=a.effective
   }
  }catch{verified=false}
  // A form pins its edition ID. The shipped edition has a distinct feed
  // snapshot ID. Compare within each namespace, never across the two.
  return {day:d,now,base:current,check:r?.day,revisionId,editionId:Editions27.current()?.id,installed,pin,loading,invalid,clockMismatch:stamp==='clock',
   pending:!!z.pending,web:z.web,online,failed,review,verified,conflict,bankDay,
   checkId:log&&r.at&&r.trace?.sha256?r.at+'/'+r.trace.sha256:null}
 }
 function block98(d,pin){
  const id=Contract98.deny(facts98(d,pin))
  if(!id)return ''
  const why=Contract98.reason(id,d)
  return why.cause+' Итог закрыт. '+why.next
 }
 function code98(k,d){
  k=typeof k==='string'?k.replace(/\s+/g,''):''
  if(!/^\d{10}$/.test(k))return ''
  if(k==='3912398500')return 'tariff'
  if(!day(d)||!tariffHold13(k,d))return ''
  return k==='3215110000'?'ink':k===scope39.old?'cable':scope39.new.includes(k)?'split':'notes'
 }
 function status98(q,more=[]){
  const d=q?.date
  const f=facts98(d,q?.pin27)
  const codes=[]
  for(const p of q?.goods||[]){
   const issue=code98(p?.code,d)
   if(issue)codes.push(issue)
  }
  if(f.verified&&!Contract98.deny(f)){
   if(guard(q))codes.push('exchange')
   else if(Feed27.guard(q)||Editions27.block(q))codes.push('edition')
  }
  return Contract98.context(f,[...codes,...more])
 }
 // A rate read for information is not authorisation to copy it into a draft.
 function reference98(d){
  if(!day(d)||d>today()||Contract98.age(d,today())>=2)return null
  const z=Feed27.live,c=z.cloud,r=c?.log,s=r?.steps?.fx
  if(!z.web||!z.online||navigator.onLine===false||z.busy||z.loading||z.pending||z.blocked||z.fault||
     !r||!s||c.offline||c.reading||r.day!==d||r.head!==Feed27.active()||
     r.head!==Feed27.installed()||z.remote?.sync!==r||s.state!=='ok'||s.reason||
     s.checked!==s.last||!sameDay36(s.checked,d)||!sameDay36(r.at,d)||
     document.documentElement.dataset.iprEdition!=='valid')return null
  try{
   if(!witness98('fx',d)||z.remote.event==='rollback'||!r.layers?.exchange?.sha256)return null
   const row=checked(d),stored=official.fx8?.[d]
   return valid(row,d)&&(!stored||same(row,stored))?row:null
  }catch{return null}
 }
 function sections98(d){
  return Contract98.sources(facts98(d),Feed27.live.cloud?.log?.steps,k=>witness98(k,d))
 }
