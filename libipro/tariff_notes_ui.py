"""Cross-check links even when a future snapshot is loaded from local browser storage."""
NOTE_JS = r"""// Validate every period, not only the one that won the priority comparison.
function noteReason91(db,k){
 const item=db?.items?.[k]
 if(!item)return ''
 const bad='Ставка и примечание ЕТТ расходятся. Расчёт закрыт для кода '+k
 const marks=item.notes,rows=item.rates,base=rows?.[0],group='gr'+k.slice(0,2)
 const equal=(a,b)=>Array.isArray(a)&&a.length===b.length&&b.every((v,i)=>a[i]===v)
 const verified=d=>{
  const doc=typeof d==='string'&&db.documents?.[d]
  return doc?.verification==='file'&&typeof doc.sha256==='string'&&/^[a-f0-9]{64}$/.test(doc.sha256)
 }
 const owner=r=>r?.kind==='duty'&&equal(r.codes,[k])&&equal(r.origin,['*'])
 if(!Array.isArray(marks)||!Array.isArray(rows)||!owner(base)||Object.hasOwn(base,'note')||
    base.scope!=='observation'||base.start!==null||base.end!==null||base.priority!==0)return bad
 if(!marks.length)return rows.length===1?'':bad
 if(!verified(group)||!equal(base.docs,[group])||!Number.isInteger(base.page)||base.page<1||item.page!==base.page||new Set(marks).size!==marks.length)return bad
 let at=1
 for(const id of marks){
  if(typeof id!=='string'||!/^[0-9]+$/.test(id))return bad
  const n=db.notes?.[id],docs=n?.docs,periods=n?.periods
  if(!n||!['time','split','ru'].includes(n.type)||!Number.isInteger(n.page)||n.page<1||
     !Array.isArray(docs)||docs[0]!=='ett'||new Set(docs).size!==docs.length||
     !docs.every(d=>d!==group&&verified(d))||
     !Array.isArray(periods)||!periods.length)return bad
  let prev=null
  for(const [i,p]of periods.entries()){
   if(!Array.isArray(p)||p.length!==3)return bad
   const [start,end,rate]=p,x=rows[at++]
   if(n.type==='ru'){
    if(start!==null||end!==null||periods.length!==1)return bad
   }else if(!date18(start)||(!(n.type==='split'&&end===null)&&(!date18(end)||end<start))||i&&(!prev||start<=prev))return bad
   prev=end
   if(!owner(x)||typeof rate!=='string'||!rate.trim()||x.note!==id||x.condition!=='Ввоз в РФ · примечание '+id+' к ЕТТ'||x.page!==n.page||!equal(x.docs,[...docs,group])||
      x.priority!==(n.type==='time'?2:1)||x.scope!==(start?'explicit':'observation')||
      x.start!==start||x.end!==end||x.value!==rate)return bad
  }
 }
 return at===rows.length?'':bad
}"""

CORE = (
    (r"""   const t=d.items[k]
   must(digits.test(k)""",
     r"""   const t=d.items[k]
   const issue91=noteReason91(d,k)
   must(!issue91,issue91)
   must(digits.test(k)"""),
)
