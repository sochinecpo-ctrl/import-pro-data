/* Office components on Pages. The local HTML still contains both original scripts. */
const Office128=(()=>{
 'use strict'
 const spec=/*OFFICE-FILES*/
 const ready=new Set(),queue=new Map()
 const bad='Не удалось проверить модуль таблиц. Проверьте соединение и повторите действие или откройте автономную копию.'
 let panel=null
 function check(v){if(!v)throw Error(bad)}
 async function bounded(stream,limit,hash){
  const bytes=new Uint8Array(limit),reader=stream.getReader()
  let pos=0
  try{
   for(;;){
    const {done,value}=await reader.read()
    if(done)break
    check(value instanceof Uint8Array&&pos+value.length<=limit)
    bytes.set(value,pos);pos+=value.length
   }
  }finally{
   if(pos!==limit)await reader.cancel().catch(()=>{})
   reader.releaseLock()
  }
  check(pos===limit)
  const digest=new Uint8Array(await crypto.subtle.digest('SHA-256',bytes))
  check([...digest].map(x=>x.toString(16).padStart(2,'0')).join('')===hash)
  return bytes
 }
 function valid(id){
  return id===0?typeof globalThis.ExcelJS?.Workbook==='function':typeof globalThis.office31==='function'&&typeof globalThis.makeFormats31==='function'
 }
 async function read(id,controller){
  const [size,hash,plain,fingerprint]=spec[id]
  const url=new URL('./assets/'+hash+'.bin',location.href)
  check(url.origin===location.origin&&(url.protocol==='https:'||
   url.protocol==='http:'&&['localhost','127.0.0.1','[::1]'].includes(url.hostname)))
  const r=await fetch(url,{mode:'same-origin',credentials:'omit',redirect:'error',referrerPolicy:'no-referrer',signal:controller.signal})
  check(r.status===200&&!r.redirected&&r.body)
  const pack=await bounded(r.body,size,hash)
  const stream=new Blob([pack]).stream().pipeThrough(new DecompressionStream('gzip'))
  const bytes=await bounded(stream,plain,fingerprint)
  check(!controller.signal.aborted&&!valid(id))
  const script=document.createElement('script')
  script.textContent=new TextDecoder('utf-8',{fatal:true}).decode(bytes)
  try{document.head.append(script)}finally{script.remove()}
  check(valid(id));ready.add(id)
 }
 function notice(){
  const dialog=document.createElement('dialog'),text=document.createElement('p'),action=document.createElement('button')
  dialog.setAttribute('aria-labelledby','module-title128')
  dialog.style.cssText='border:1px solid #bed3d4;background:#fff;color:#153345;border-radius:16px;width:min(360px,94vw);padding:20px;box-sizing:border-box;box-shadow:0 12px 35px #102a4230'
  text.id='module-title128';text.setAttribute('role','status')
  text.textContent='Проверяю модуль для работы с таблицами…'
  text.style.cssText='margin:0 0 16px;font:500 16px/1.45 system-ui,sans-serif'
  action.type='button';action.textContent='Отменить загрузку'
  action.style.cssText='font:600 16px/1.35 system-ui,sans-serif;min-height:46px;border:0;border-radius:10px;color:white;background:#006651;padding:10px 14px;width:100%;cursor:pointer'
  dialog.append(text,action)
  let failed=false
  function dismiss(){
   for(const task of queue.values())task.ctrl.abort()
   clearTimeout(start)
   if(dialog.open)dialog.close()
   dialog.remove()
   if(panel?.dialog===dialog)panel=null
  }
  action.onclick=dismiss
  dialog.oncancel=e=>{e.preventDefault();dismiss()}
  const show=()=>{
   if(!dialog.isConnected)document.body.append(dialog)
   if(!dialog.open)dialog.showModal()
  }
  const start=setTimeout(show,220)
  return {dialog,finish(){if(!failed&&!queue.size)dismiss()},problem(){
   if(failed)return
   failed=true;show()
   text.textContent=bad;action.textContent='Закрыть'
   action.focus()
  }}
 }
 async function load(id){
  if(ready.has(id)){check(valid(id));return}
  if(queue.has(id))return queue.get(id).task
  const ctrl=new AbortController()
  const ui=panel||(panel=notice())
  let timedOut=false
  const timer=setTimeout(()=>{timedOut=true;ctrl.abort()},22000)
  const task=read(id,ctrl).catch(()=>{
   if(!ctrl.signal.aborted||timedOut)ui.problem()
   throw Error(bad)
  }).finally(()=>{
   clearTimeout(timer)
   queue.delete(id);ui.finish()
  })
  queue.set(id,{task,ctrl})
  return task
 }
 // Enter the original handler only after the component is usable. Its own
 // validation and freshness guards must run at the time of the download.
 let busy=false
 function later(job){
  if(busy)return true
  busy=true
  const before=location.href,trigger=document.activeElement,host=trigger?.closest('dialog')
  load(1).then(()=>{
   if(location.href!==before||host&&!host.open||trigger&&!trigger.isConnected)return
   return job()
  },()=>{}).catch(()=>alert('Не удалось подготовить файл. Проверьте выбранные данные и попробуйте снова.'))
   .finally(()=>{busy=false})
  return true
 }
 return Object.freeze({load,later,spreadsheet:()=>ready.has(1)&&valid(1)})
})()
