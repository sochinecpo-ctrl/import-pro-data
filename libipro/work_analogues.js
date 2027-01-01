// Nothing from the user is included in the accelerated practice index or the evaluation set.
const analogues127=(()=>{
 const rank=directory127.rank,cache=/*PAIRS127*/null,tests=/*TRIALS127*/null
 const {fail}=dossier127
 const keys=items=>items.map(r=>[r.i,r.token,r.code,r.description])
 const stamp=async input=>{
  const data=new TextEncoder().encode(JSON.stringify(input))
  const hash=await crypto.subtle.digest('SHA-256',data)
  return Array.from(new Uint8Array(hash),v=>v.toString(16).padStart(2,'0')).join('')
 }
 function valid(x,y){return x&&y&&x.code!==y.code&&x.description&&y.description}
 function slow(rows,op){
  const source='('+index127.toString()+')().pairs'
  const job='onmessage=async e=>{try{const x=await '+source+'(e.data,(done,total)=>postMessage({done,total}));postMessage({x})}catch(e){postMessage({failed:true})}}'
  const src=URL.createObjectURL(new Blob([job],{type:'text/javascript'}))
  return new Promise((resolve,reject)=>{
   let worker,timeout,settled=false
   const previous=op.cancel
   function stop(error,x){
    if(settled)return
    settled=true
    clearTimeout(timeout)
    worker?.terminate();URL.revokeObjectURL(src);op.cancel=previous
    if(error)reject(error)
    else resolve(x)
   }
   const bad=()=>stop(new RangeError('Не удалось завершить сравнение всех описаний. Используйте поиск по конкретному товару.'))
   try{
    worker=new Worker(src)
    timeout=setTimeout(bad,160000)
    op.cancel=()=>stop(new DOMException('Отменено','AbortError'))
    worker.onmessage=({data})=>{
     try{op.assert()}catch(e){stop(e);return}
     if(data.x)stop(null,data.x)
     else if(data.failed)bad()
     else op.status('Сравнение описаний · '+Math.floor(100*data.done/data.total)+' %')
    }
    worker.onerror=e=>{e.preventDefault();bad()}
    worker.postMessage(rows)
   }catch(e){bad()}
  })
 }
 async function pairs(slice,op){
  const current=slice.days[1],items=rank.items(slice,current)
  const lookup=new Map(items.map(r=>[r.i,r]))
  const fingerprint=await stamp(keys(items))
  op.assert()
  if(fingerprint!==cache.stamp)return {...await slow(items,op),current}
  const rows=cache.rows.map(([i,j,n])=>{
   const a=lookup.get(i),b=lookup.get(j)
   if(!valid(a,b)||!Number.isSafeInteger(n)||n<800000||n>1000000)fail('Индекс описаний не совпал со справочником. Обновите копию.')
   return {a,b,score:n/1000000}
  })
  return {...cache,rows,current}
 }
 async function samples(db,op){
  const {dates,unseen,ambiguous}=tests
  if(ambiguous||db.days[0]!==dates[0]||db.days[1]!==dates[1])return null
  const lists=dates.map(d=>rank.items(db,d))
  if(await stamp(lists.map(keys))!==tests.stamp)return null
  op.assert()
  const [past,after]=lists.map(rows=>new Map(rows.map(x=>[x.i,x])))
  const seen=new Set(lists[0].map(x=>x.description)),descriptions=new Set()
  const cases=tests.trials.map(([i,...picks])=>{
   const item=after.get(i)
   if(!item||seen.has(item.description))fail('Не совпали редакции контрольных описаний.')
   descriptions.add(item.description)
   const best=picks.map(p=>p.map(j=>past.get(j)))
   if(best.length!==3||best.some(p=>p.length>5||p.some(x=>!x)))fail('Не удалось проверить результаты поиска.')
   return {item,best}
  })
  if(cases.length!==unseen||descriptions.size!==unseen)fail('Изменилась контрольная выборка. Проверьте выпуск.')
  return cases
 }
 return Object.freeze({pairs,samples,metadata:{dates:tests.dates,unseen:tests.unseen,top:tests.top1_top5}})
})()
