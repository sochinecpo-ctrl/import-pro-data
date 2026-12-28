// The publication check only reads its own pinned data. The two public
// GitHub requests require a separate button. No storage, forms or uploads.
const by=id=>document.getElementById(id)
const fields=['all','error','review','extra','ok']
const filters=document.querySelector('.filters')
if(filters){
 const buttons=[...filters.querySelectorAll('button')]
 const rows=[...by('items').children]
 const change=b=>{
  const key=b.dataset.view
  if(!fields.includes(key))return
  let count=0
  for(const row of rows){
   const show=key==='all'||(key==='extra'?row.dataset.extra==='1':key===row.dataset.state)
   row.hidden=!show
   if(show)count++
  }
  for(const x of buttons)x.setAttribute('aria-pressed',x===b?'true':'false')
  by('display').textContent='Показано '+count+' из '+rows.length+' · время последней попытки'
 }
 for(const b of buttons)b.addEventListener('click',()=>change(b))
 filters.hidden=false
 change(buttons[0])
}
const api='https://api.github.com/repos/sochinecpo-ctrl/import-pro-data/actions/workflows/daily.yml'
const office='https://github.com/sochinecpo-ctrl/import-pro-data'
const direct=office+'/actions/workflows/daily.yml'
const target='.github/workflows/daily.yml'
const runs=api+'/runs?branch=main&event=schedule&per_page=10'
const getBytes=async (path,max,external=false)=>{
 const ctrl=new AbortController()
 const timer=setTimeout(()=>ctrl.abort(),14000)
 try{
  const r=await fetch(path,{credentials:'omit',mode:external?'cors':'same-origin',cache:'no-store',redirect:'error',referrerPolicy:'no-referrer',signal:ctrl.signal})
  if(r.status!==200||!r.body||r.redirected||(external&&!/^application\/json\b/i.test(r.headers.get('content-type')||'')))throw Error()
  const reader=r.body.getReader()
  const buf=new Uint8Array(max)
  let n=0
  try{
   for(;;){
    const {done,value}=await reader.read()
    if(done)break
    if(n+value.length>max)throw Error()
    buf.set(value,n);n+=value.length
   }
  }finally{await reader.cancel().catch(()=>{})}
  if(!n)throw Error()
  return buf.slice(0,n)
 }finally{clearTimeout(timer)}
}
const verify=async(path,pin)=>{
 if(!pin||!Number.isSafeInteger(pin.bytes)||pin.bytes<1||pin.bytes>900000)throw Error()
 const a=await getBytes(path,pin.bytes+1)
 if(a.length!==pin.bytes)throw Error('site')
 const digest=new Uint8Array(await crypto.subtle.digest('SHA-256',a))
 if([...digest].map(k=>k.toString(16).padStart(2,'0')).join('')!==pin.sha256)throw Error('site')
}
const utcDay=t=>new Date(t+10800000).toISOString().slice(0,10)
const fmt=t=>new Intl.DateTimeFormat('ru-RU',{day:'2-digit',month:'2-digit',year:'numeric',hour:'2-digit',minute:'2-digit',timeZone:'Europe/Moscow'}).format(t)
const text=(id,msg,tone)=>{const e=by(id);e.textContent=msg;if(tone)e.className=tone}
let visibleDay=null
const check=async()=>{
 const b=by('reread')
 if(b.disabled)return
 b.disabled=true
 text('verified','Сверяем манифест с выпуском сайта…','info')
 try{
  await verify('./data/manifest.json',pins.manifest)
  if(pins.backup)await verify('./reserve.json',pins.backup)
  if(pins.troisMeta)await verify('./trois.json',pins.troisMeta)
  if(pins.eacMeta)await verify('./eac.json',pins.eacMeta)
  if(pins.backup||pins.troisMeta||pins.eacMeta)await verify('./data/manifest.json',pins.manifest)
  const today=utcDay(Date.now())
  visibleDay=today
  if(pins.edition>today||pins.day>today||Date.parse(pins.origin.start)>Date.now()+300000){
   text('verified','На устройстве более ранняя дата. Проверьте часы.','alarm')
  }else if(!pins.day||pins.edition!==today||pins.day!==today){
   text('verified','Файлы совпали с сайтом. База на сегодня не подтверждена.','hold')
  }else{
   text('verified','Файлы совпали с сайтом. Дата базы — сегодня. Сверьте состояние каждого раздела.','info')
  }
 }catch(e){
  text('verified',e.message==='site'?'На сайте другие данные. Обновите страницу. Ниже показан предыдущий снимок.':'Выпуск сайта не подтверждён. Ниже показана копия сведений на дату публикации.','alarm')
 }finally{b.disabled=false}
}
const parse=s=>{
 if(typeof s!=='string'||!/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{3})?Z$/.test(s))throw Error()
 const ms=Date.parse(s)
 if(!Number.isFinite(ms)||new Date(ms).toISOString()!==(s.length===20?s.slice(0,-1)+'.000Z':s))throw Error()
 return ms
}
const id=n=>Number.isSafeInteger(n)&&n>0
const checkRepo=v=>v?.id===1513589059&&v.full_name==='sochinecpo-ctrl/import-pro-data'
const report=(w,raw,now)=>{
 const arr=raw?.workflow_runs
 const born=parse(w?.created_at)
 if(born>now||!id(w.id)||w.path!==target||![direct,office+'/blob/main/'+target].includes(w.html_url)||
    !['active','disabled_inactivity','disabled_manually','disabled_fork','deleted'].includes(w.state)||
    !Array.isArray(arr)||!Number.isSafeInteger(raw.total_count)||arr.length!==Math.min(raw.total_count,10))throw Error()
 const ids=new Set()
 const days=new Set(),passing=new Set()
 const list=arr.map(x=>{
  if(!id(x?.id)||ids.has(x.id)||x.workflow_id!==w.id||!id(x.run_attempt)||x.event!=='schedule'||x.path!==target||
     x.head_branch!=='main'||typeof x.head_sha!=='string'||!/^[0-9a-f]{40}$/.test(x.head_sha)||!checkRepo(x.repository)||
     !checkRepo(x.head_repository)||x.html_url!==office+'/actions/runs/'+x.id)throw Error()
  ids.add(x.id)
  const made=parse(x.created_at),age=now-made
  const pending=['queued','waiting','pending','requested'].includes(x.status)
  const done=x.status==='completed'
  if(made<born||age<0||(!pending&&!done&&x.status!=='in_progress')||
    (done?!['success','failure','timed_out','cancelled','skipped','neutral','stale','action_required','startup_failure'].includes(x.conclusion):x.conclusion!==null))throw Error()
  if(!pending||x.run_started_at!=null){
   const start=parse(x.run_started_at)
   if(start<made||start>now)throw Error()
  }
  if(age<93600000&&!pending&&!['cancelled','skipped','stale','action_required'].includes(x.conclusion)){
   days.add(utcDay(made))
   if(x.conclusion==='success')passing.add(utcDay(made))
  }
  return {made,x,age,pending,done}
 }).sort((a,b)=>b.made-a.made||b.x.id-a.x.id)
 const tail='Сверено '+fmt(now)+' МСК. '
 if(w.state!=='active')return ['alarm','Расписание отключено',tail+'Проверьте настройки GitHub Actions.','disabled']
 if(!list.length){
  const t=Math.floor(born/86400000)*86400000+10800000
  const first=t>born?t:t+86400000
  return now<first+7200000?['info','Первый запуск ещё не подтверждён',tail+'По плану '+fmt(first)+' МСК.','first']:
    ['alarm','Плановых запусков нет',tail+'Проверьте журнал GitHub.','missing']
 }
 const {made,x,age,pending,done}=list[0]
 const detail='№ '+x.id+' · '+fmt(made)+' МСК'+(x.run_attempt>1?' · повтор № '+x.run_attempt:'')+
 '. За 26 часов запусков в разные дни — '+days.size+', из них успешных — '+passing.size+'. '+tail
 if(age>=93600000)return ['alarm','Нет нового планового запуска за 26 часов',detail,'late']
 if(pending)return ['hold','Плановое задание ожидает старта',detail,'waiting']
 if(!done)return ['info','Проверка по расписанию идёт',detail,'running']
 if(x.conclusion!=='success')return ['alarm','Плановая проверка не завершилась успешно',detail+'Откройте шаги последнего запуска.','failure']
 return ['','Плановый запуск успешен',detail+'Отдельно проверьте дату базы.','success']
}
const json=async uri=>JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(await getBytes(uri,2000000,true)))
const tell=(tone,msg,note,state)=>{
 text('schedule',msg,'tag '+tone)
 by('schedule').dataset.state=state
 text('schedule-note',note)
}
let lastRead=null
const probe=async()=>{
 const b=by('probe')
 if(b.disabled)return
 b.disabled=true
 tell('info','Читаем открытый журнал GitHub…','Запрашиваем только события по расписанию.','checking')
 try{
  const w=await json(api)
  const log=await json(runs)
  const now=Date.now()
  const result=report(w,log,now)
  lastRead=now
  tell(...result)
 }catch{
  tell('alarm','Расписание не подтверждено','Ответ GitHub недоступен или не прошёл проверку. Повторите позже либо откройте журнал.','unknown')
 }finally{b.disabled=false}
}
by('probe').hidden=false
by('probe').addEventListener('click',probe)
if(location.protocol==='https:'||location.protocol==='http:'){
 by('reread').hidden=false
 by('reread').addEventListener('click',check)
 check()
}else{
 text('verified','Локальная копия. Сведения зафиксированы при публикации.','hold')
}
function stale(){
 if(document.hidden)return
 const now=Date.now()
 if(visibleDay&&visibleDay!==utcDay(now)){
  visibleDay=null
  text('verified','Дата изменилась. Сверьте сведения с сайтом повторно.','hold')
 }
 if(lastRead&&(now<lastRead||now-lastRead>=600000)){
  lastRead=null
  tell('hold','Нужна новая проверка расписания','Предыдущий ответ GitHub мог устареть. Нажмите «Проверить расписание».','expired')
 }
}
document.addEventListener('visibilitychange',stale)
window.addEventListener('focus',stale)
window.addEventListener('pageshow',e=>{
 if(!e.persisted)return
 lastRead=null
 tell('hold','Проверьте расписание повторно','Вкладка была восстановлена из памяти браузера.','restored')
 if(!by('reread').hidden)check()
})
