// The optional reader is pinned by the parent script and verified again after unpacking.
// Byte limits are exact. Never run scripts from a document or resolve its links.
const localKit127=(()=>{
 const pin=/*READER_PIN*/null
 let pending
 function stop(){throw new RangeError('Модуль сверки не прошёл проверку. Откройте свежую копию программы и повторите.')}
 const bytes=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0))
 async function check(buffer,size,hash){
  if(buffer.length!==size||!globalThis.crypto?.subtle)stop()
  const sig=new Uint8Array(await crypto.subtle.digest('SHA-256',buffer))
  if(Array.from(sig,n=>n.toString(16).padStart(2,'0')).join('')!==hash)stop()
 }
 function install(text){
  const el=document.createElement('script')
  el.textContent=text
  document.head.append(el)
  el.remove()
 }
 async function prepare(){
  const local=document.getElementById('kit127')
  if(local&&location.protocol!=='file:'||!local&&location.protocol==='file:')stop()
  const data=await Feed27.webAsset272(local?local.textContent:'web272:'+pin.archive+':'+pin.bytes,pin.bytes)
  if(data?.length!==Math.ceil(pin.bytes/3)*4)stop()
  const zip=bytes(data)
  await check(zip,pin.bytes,pin.archive)
  const reader=new Blob([zip]).stream().pipeThrough(new DecompressionStream('gzip')).getReader()
  const plain=new Uint8Array(pin.expanded)
  let n=0
  for(;;){
   const {value,done}=await reader.read()
   if(done)break
   if(n+value.byteLength>pin.expanded){await reader.cancel();stop()}
   plain.set(value,n);n+=value.length
  }
  if(n!==pin.expanded)stop()
  await check(plain,pin.expanded,pin.sha256)
  const kit=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(plain))
  install(kit.reader)
  const api=window.IPROReader127
  if(!api?.features?.validate)stop()
  delete kit.reader
  const gs=bytes(kit.gs),zx=bytes(kit.zx)
  return Object.freeze({
   ...api.features,licences:kit.licences,
   mark:text=>api.validateMark(text,gs),
   scan:image=>api.scan(image,zx),
   async pdf(input,onCancel){
    if(kit.pdf){install(kit.pdf);delete kit.pdf}
    const src=URL.createObjectURL(new Blob([kit.worker],{type:'text/javascript'}))
    let worker,timer,abort=()=>{},closed=false
    function close(){
     if(closed)return
     closed=true
     clearTimeout(timer)
     worker?.terminate()
     URL.revokeObjectURL(src)
    }
    try{
     worker=new Worker(src,{type:'module'})
     const stopTask=new Promise((_,reject)=>{
      const cancel=()=>{
       reject(new RangeError('PDF не прочитан целиком. Разделите документ на части или сохраните его без защиты.'))
       Promise.resolve().then(abort).catch(()=>{})
       close()
      }
      onCancel(cancel)
      worker.onerror=event=>{event.preventDefault();cancel()}
      timer=setTimeout(cancel,45000)
     })
     const task=await Promise.race([window.IPROPDF127.pdf(input,worker,fn=>{abort=fn}),stopTask])
     clearTimeout(timer)
     return {doc:task.doc,wait:op=>Promise.race([op,stopTask]),async close(){
      try{if(!closed)await Promise.race([task.close(),stopTask])}
      finally{close()}
     }}
    }catch(e){close();throw e}
   }
  })
 }
 return ()=>pending??(pending=prepare().catch(()=>{pending=null;stop()}))
})()
