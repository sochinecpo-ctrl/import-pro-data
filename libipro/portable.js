// Loaded only on a status page paired with a prebuilt public archive.
// No storage reads, cookies, external requests, invoice access or automatic downloads.
;(()=>{
const b=by('save-offline'),stop=by('stop-offline'),line=by('offline-state'),link=by('save-again')
const zip=pins.portable
if(!b||!line||!link||!stop||!zip||!pins.day||!crypto?.subtle||
   !Number.isSafeInteger(zip.bytes)||zip.bytes<1||zip.bytes>=48000000||!/^[a-f0-9]{64}$/.test(zip.sha256)||
   (location.protocol!=='https:'&&!(location.protocol==='http:'&&['localhost','127.0.0.1','[::1]'].includes(location.hostname))))return
let task=null,uri=null,timer
function drop(){
 clearTimeout(timer)
 link.hidden=true
 link.removeAttribute('href')
 if(uri){URL.revokeObjectURL(uri);uri=null}
}
const message=(s,c='muted')=>{line.textContent=s;line.className=c}
const fallback=()=>{drop();message('Для повторного сохранения скачайте архив заново.')}
function validate(q){
 const today=utcDay(Date.now())
 if(q!==task||q.signal.aborted)throw Error('cancel')
 if(pins.day>today||pins.edition>today||Date.parse(pins.origin.start)>Date.now()+300000)throw Error('clock')
}
async function pinned(q){
 validate(q)
 for(const [k,f]of [['manifest','data/manifest.json'],['backup','reserve.json'],['eacMeta','eac.json'],['troisMeta','trois.json'],['printedMeta','ett-table.json'],['guideMeta','fts-guide.json']]){
  if(pins[k])await verify('./'+f,pins[k])
  validate(q)
 }
}
async function receive(q){
 const expiry=setTimeout(()=>q.abort('late'),180000)
 try{
  const u='./import-pro.zip?v='+zip.sha256
  // Manual fetch forbids following even a same-origin redirect. Opaque replies are rejected.
  const r=await fetch(u,{cache:'no-store',credentials:'omit',redirect:'manual',mode:'same-origin',
      referrerPolicy:'no-referrer',signal:q.signal})
  if(r.status!==200||r.type!=='basic'||!r.body||r.redirected||r.url!==new URL(u,location.href).href)throw Error('network')
  const raw=new Uint8Array(zip.bytes),reader=r.body.getReader()
  let n=0,last=-1
  try{
   for(;;){
    const next=await reader.read()
    validate(q)
    if(next.done)break
    if(n+next.value.length>raw.length)throw Error('file')
    raw.set(next.value,n)
    n+=next.value.length
    const part=Math.floor(10*n/raw.length)
    if(part!==last){last=part;message('Загрузка архива · '+(10*part)+' %')}
   }
  }finally{await reader.cancel().catch(()=>{})}
  if(n!==zip.bytes)throw Error('file')
  message('Проверяем файл и выпуск…')
  const digest=new Uint8Array(await crypto.subtle.digest('SHA-256',raw))
  if([...digest].map(k=>k.toString(16).padStart(2,'0')).join('')!==zip.sha256)throw Error('file')
  return raw
 }finally{clearTimeout(expiry)}
}
function cancel(){
 if(task)task.abort('user')
 stop.disabled=true
 message('Останавливаем загрузку…')
}
stop.addEventListener('click',cancel)
b.addEventListener('click',async()=>{
 if(task)return
 const q=new AbortController()
 task=q
 drop()
 b.disabled=true;stop.disabled=false;stop.hidden=false
 message('Сверяем выпуск с сайтом…')
 try{
  await pinned(q)
  const data=await receive(q)
  await pinned(q)
  validate(q)
  uri=URL.createObjectURL(new Blob([data],{type:'application/zip'}))
  link.href=uri
  link.download='Import-PRO-'+pins.day+'.zip'
  link.hidden=false
  timer=setTimeout(fallback,180000)
  message('Файл проверен. Если загрузка не началась, нажмите «Сохранить ещё раз».')
  link.click()
 }catch(e){
  drop()
  if(q.signal.aborted&&q.signal.reason==='user')message('Загрузка отменена.')
  else if(e.message==='clock')message('Проверьте дату на устройстве. Файл не сохранён.','hold')
  else if(e.message==='file'||e.message==='site')message('Файл или выпуск изменился. Обновите страницу и повторите.','alarm')
  else message('Не удалось получить копию. Проверьте подключение и повторите.','hold')
 }finally{
  task=null;b.disabled=false
  if(document.activeElement===stop)b.focus({preventScroll:true})
  stop.hidden=true
 }
})
b.hidden=false
message('При скачивании проверим целостность файла.')
window.addEventListener('pagehide',()=>{if(task)cancel();if(uri)fallback()})
})();
