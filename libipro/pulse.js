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
  by('display').textContent='Показано '+count+' из '+rows.length+' · время по Москве'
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
let visibleDay=null,earlyClock=false
function early(now){
 return pins.edition>utcDay(now)||pins.day>utcDay(now)||Date.parse(pins.origin.start)>now+300000||
  !!(pins.day&&!(Date.parse(pins.at)<=now+300000))
}
// A schedule, an offline download, or a fresh error receipt must never
// extend the time allowed to refresh the actual financial edition.
function editionAge94(now){
 const today=utcDay(now)
 const age=(Date.parse(today+'T00:00:00+03:00')-Date.parse(pins.edition+'T00:00:00+03:00'))/86400000
 if(early(now)||!Number.isInteger(age)||age<0)return ['alarm','Проверьте дату и время устройства.']
 if(age===0)return ['muted','Дата этой редакции совпадает с сегодняшней.']
 const next=pins.edition.slice(0,4)<today.slice(0,4)&&pins.messages?.year
 if(age===1)return ['hold','Вчерашняя редакция. '+(next||'Нужна проверка на сегодня.')]
 const n=age%100
 const unit=n>=11&&n<=14?'дней':age%10===1?'день':age%10>=2&&age%10<=4?'дня':'дней'
 return ['alarm','Базе '+age+' '+unit+'. От начала дня этой редакции прошло не менее 48 ч. '+(next||'Для сегодняшнего расчёта нужна новая редакция.')]
}
function current112(now,verified){
 const day=utcDay(now),date=day.split('-').reverse().join('.')
 if(early(now))return ['error','Дата не подтверждена',pins.messages.clock]
 if(pins.day===day&&pins.edition===day&&pins.complete===true){
  if(verified)return ['ok','Разделы за '+date+' сверены','Проверьте дату декларации и курс в калькуляторе.']
  return ['attention','Выпуск на '+date+' не подтверждён','Перед расчётом сверьте файлы с сайтом.']
 }
 return ['closed','Итог на '+date+' закрыт',pins.messages[pins.day===day&&pins.edition===day?'missing':'other']]
}
// A local warning about this snapshot never claims that a cloud run was missed.
function lateScan(now){
 const start=Date.parse(pins.scan)
 return Boolean(pins.day)&&!early(now)&&Number.isFinite(start)&&
  start<=Date.parse(pins.at)&&utcDay(start)===pins.day&&now-start>=93600000
}
function paintAge94(){
 const tag=by('edition-age')
 if(!tag)return
 const now=Date.now(),[tone,caption]=editionAge94(now)
 const notice=by('scan-age')
 if(notice)notice.hidden=!lateScan(now)
 if(tag.textContent!==caption||tag.className!==tone)text('edition-age',caption,tone)
 tag.hidden=false
 const label=by('edition-title')
 const name=pins.edition<utcDay(now)?'Архивная база':'Редакция базы'
 if(label&&label.textContent!==name)label.textContent=name
 const head=by('daily96'),box=head?.closest('.update96')
 if(!box)return
 const [level,title,note]=current112(now,box.classList.contains('verified104'))
 if(level!=='ok')box.classList.remove('verified104')
 const tip=box.querySelector('.tip96')
 if(level!==box.dataset.signal96)box.dataset.signal96=level
 if(tip.textContent!==note)tip.textContent=note
 if(head.textContent!==title)head.textContent=title
}
const receipt104=ok=>{
 const tag=by('daily96')?.closest('.update96')
 if(tag)tag.classList.toggle('verified104',ok===true&&pins.complete===true)
 paintAge94()
}
const check=async()=>{
 const b=by('reread')
 if(b.disabled)return
 b.disabled=true
 visibleDay=null
 receipt104(false)
 text('verified','Сверяем файлы с сайтом…','info')
 try{
  await verify('./data/manifest.json',pins.manifest)
  // Do not mix releases or let a slow optional response hide a mismatch.
  const refs=[['reserve',pins.backup],['trois',pins.troisMeta],['eac',pins.eacMeta],
    ['ett-table',pins.printedMeta],['fts-guide',pins.guideMeta]].filter(([,pin])=>pin)
  if(refs.length){
   const results=await Promise.allSettled(refs.map(([name,pin])=>verify('./'+name+'.json',pin)))
   const failures=results.filter(x=>x.status==='rejected')
   if(failures.length)throw failures.find(x=>x.reason?.message==='site')?.reason||failures[0].reason
   await verify('./data/manifest.json',pins.manifest)
  }
  const now=Date.now(),today=utcDay(now)
  visibleDay=today
  earlyClock=early(now)
  if(earlyClock){
   text('verified','Время на устройстве раньше проверки. Проверьте часы и часовой пояс.','alarm')
  }else if(pins.complete!==true||!pins.day||pins.edition!==today||pins.day!==today){
   text('verified','Файлы совпали с сайтом. База на сегодня не подтверждена.','hold')
  }else{
   receipt104(true)
   text('verified','Файлы совпали с сайтом. Разделы сверены за сегодня.','info')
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
const resetDays=()=>{
 const panel=by('run-days')
 panel.hidden=true
 panel.open=false
 by('day-list').replaceChildren()
 by('day-info').textContent=''
 by('day-summary').textContent='Плановые запуски'
}
const showDays=(list,now,first,truncated)=>{
 const container=by('day-list')
 const day=86400000,msk06=Date.parse(utcDay(now)+'T03:00:00Z')
 const names={success:'Успешно с первой попытки',failure:'Не завершён успешно',rerun:'Успешно после перезапуска',
 waiting:'В очереди',running:'Идёт проверка',grace:'Ждём до 08:00',upcoming:'Ожидается в 06:00',
 unscheduled:'Создан до 06:00',partial:'История неполна',absent:'Запуск не найден'}
 const node=(name,line)=>{const e=document.createElement(name);e.textContent=line;return e}
 let counted=0,settled=0,today='',passing=0,finished=0
 for(let i=0;i<7;i++){
  const plan=msk06-day*i
  if(plan<first)break
  const key=utcDay(plan)
  const all=list.filter(r=>utcDay(r.made)===key)
  const active=all[0]
  const status=active?(active.made<plan?'unscheduled':active.pending?'waiting':!active.done?'running':
   active.x.conclusion!=='success'?'failure':active.x.run_attempt>1?'rerun':'success'):
   now<plan?'upcoming':now<plan+7200000?'grace':truncated&&list.length&&plan<list[list.length-1].made?'partial':'absent'
  if(i===0)today=status
  if(plan<=now&&['success','failure','rerun','absent','unscheduled'].includes(status))settled++
  if(active?.done&&active.age<93600000&&active.made>=plan)finished++
  if(status==='success'){
   counted++
   if(active.age<93600000)passing++
  }
  const row=document.createElement('li'),date=key.split('-').reverse().join('.')
  row.dataset.day=key
  row.dataset.state=status
  const dateLabel=node('time',date)
  dateLabel.dateTime=key
  const box=document.createElement('div')
  const label=node('strong',names[status])
  box.append(label)
  if(active){
   const {x,made}=active
   const spec=[]
   if(x.run_attempt>1)spec.push('Попытка № '+x.run_attempt)
   if(all.length>1)spec.push('Событий в ответе · '+all.length)
   if(pins.origin.event==='schedule'&&pins.origin.run===x.id&&pins.origin.attempt===x.run_attempt)spec.push('Эта публикация сайта')
   if(spec.length)box.append(node('small',spec.join(' · ')))
   const link=node('a','№ '+x.id+' ↗')
   link.href=office+'/actions/runs/'+x.id
   link.rel='noopener noreferrer'
   link.referrerPolicy='no-referrer'
   link.target='_blank'
   link.setAttribute('aria-label','Журнал GitHub за '+date+', событие '+x.id+', откроется в новой вкладке')
   row.append(dateLabel,box,link)
   const minute=new Date(made+10800000).toISOString().slice(11,16)
   dateLabel.append(node('small',minute+' МСК'))
  }else row.append(dateLabel,box)
  container.append(row)
 }
 if(!container.childElementCount)return {today}
 by('day-summary').textContent=settled?'Успешно с первой попытки · '+counted+' из '+settled:
  today==='upcoming'?'Ближайший запуск':'Календарь проверок'
 by('day-info').textContent=(finished?'За 26 часов завершено проверок в разные дни — '+finished+', из них успешных — '+passing+'. ':'')+
  'На каждую дату показан последний плановый запуск по Москве. Успех считаем с первой попытки. '+
  'Пропуск учитываем после 08:00. Ожидание, незавершённые проверки и дни без полной истории в счёт не входят. Дату базы проверьте отдельно.'+
  (truncated?' Доступны десять последних событий. Более ранние дни могут быть показаны не полностью.':'')
 by('run-days').hidden=false
 return {today}
}
const report=(w,raw,now)=>{
 const arr=raw?.workflow_runs
 const born=parse(w?.created_at)
 if(born>now||!id(w.id)||w.path!==target||![direct,office+'/blob/main/'+target].includes(w.html_url)||
    !['active','disabled_inactivity','disabled_manually','disabled_fork','deleted'].includes(w.state)||
    !Array.isArray(arr)||!Number.isSafeInteger(raw.total_count)||arr.length!==Math.min(raw.total_count,10))throw Error()
 const ids=new Set()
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
  return {made,x,age,pending,done}
 }).sort((a,b)=>b.made-a.made||b.x.id-a.x.id)
 const tail='Сверено '+fmt(now)+' МСК. '
 if(w.state!=='active')return ['alarm','Расписание отключено',tail+'Проверьте настройки GitHub Actions.','disabled']
 const t=Math.floor(born/86400000)*86400000+10800000
 const first=t>born?t:t+86400000
 const {today}=showDays(list,now,first,raw.total_count>list.length)
 const dayStart=Date.parse(utcDay(now)+'T03:00:00Z')
 validUntil=Math.min(now+600000,...[dayStart,dayStart+7200000,...list.map(x=>x.made+93600000)].filter(t=>t>now))
 if(!list.length){
  return now<first+7200000?['info','Первый запуск ещё не подтверждён',tail+'По плану '+fmt(first)+' МСК.','first']:
    ['alarm','Плановых запусков нет',tail+'Проверьте журнал GitHub.','missing']
 }
 const {made,x,age,pending,done}=list[0]
 const detail='№ '+x.id+' · '+fmt(made)+' МСК'+(x.run_attempt>1?' · повтор № '+x.run_attempt:'')+
 '. '+tail
 if(age>=93600000)return ['alarm','Нет нового планового запуска за 26 часов',detail,'late']
 if(today==='absent'&&!done)return ['alarm','Сегодня плановый запуск не найден',detail+'Предыдущая проверка ещё не завершена.','missing']
 if(pending)return ['hold','Плановое задание ожидает старта',detail,'waiting']
 if(!done)return ['info','Проверка по расписанию идёт',detail,'running']
 if(x.conclusion!=='success')return ['alarm','Плановая проверка не завершилась успешно',detail+'Откройте шаги последнего запуска.','failure']
 if(made<Date.parse(utcDay(made)+'T03:00:00Z'))return ['hold','Событие создано до планового времени',detail+'Сверьте журнал GitHub.','unscheduled']
 if(x.run_attempt!==1)return ['hold','Успешно после перезапуска',detail+'Успех первой попытки не подтверждён.','rerun']
 if(today==='absent')return ['alarm','Сегодня плановый запуск не найден',detail+'Проверьте журнал GitHub.','missing']
 if(today==='grace')return ['info','Ждём сегодняшнего запуска',detail+'Возможна задержка GitHub. Проверьте ещё раз после 08:00 МСК.','grace']
 if(today==='partial')return ['hold','Недостаточно событий для вывода',detail,'partial']
 return ['','Плановый запуск успешен',detail+'Отдельно проверьте дату базы.','success']
}
const json=async uri=>JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(await getBytes(uri,2000000,true)))
const tell=(tone,msg,note,state)=>{
 text('schedule',msg,'tag '+tone)
 by('schedule').dataset.state=state
 text('schedule-note',note)
}
let lastRead=null,requestId=0,validUntil=0
const probe=async()=>{
 const b=by('probe')
 if(b.disabled)return
 const call=++requestId
 b.disabled=true
 lastRead=null
 resetDays()
 tell('info','Читаем открытый журнал GitHub…','Запрашиваем только события по расписанию.','checking')
 try{
  const w=await json(api)
  if(call!==requestId)return
  const log=await json(runs)
  if(call!==requestId)return
  const now=Date.now()
  const result=report(w,log,now)
  lastRead=now
  tell(...result)
 }catch{
  if(call!==requestId)return
  resetDays()
  tell('alarm','Расписание не подтверждено','Ответ GitHub недоступен или не прошёл проверку. Повторите позже либо откройте журнал.','unknown')
 }finally{if(call===requestId)b.disabled=false}
}
by('probe').hidden=false
paintAge94()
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
 paintAge94()
 const now=Date.now()
 if(visibleDay&&(visibleDay!==utcDay(now)||earlyClock!==early(now)))receipt104(false)
 if(visibleDay&&visibleDay!==utcDay(now)){
  visibleDay=null
  text('verified','Дата изменилась. Сверьте сведения с сайтом повторно.','hold')
 }else if(visibleDay&&earlyClock!==early(now)){
  visibleDay=null
  text('verified',earlyClock?'Часы изменились. Сверьте сведения с сайтом повторно.':'Время на устройстве раньше проверки. Проверьте часы и часовой пояс.',earlyClock?'hold':'alarm')
 }
 if(lastRead&&(utcDay(now)!==utcDay(lastRead)||now<lastRead||now>=validUntil)){
  lastRead=null
  resetDays()
  tell('hold','Нужна новая проверка расписания','Предыдущий ответ GitHub мог устареть. Нажмите «Проверить расписание».','expired')
 }
}
// Expire the local display only. Never poll GitHub without a fresh click.
setInterval(stale,30000)
document.addEventListener('visibilitychange',stale)
window.addEventListener('focus',stale)
window.addEventListener('pageshow',e=>{
 paintAge94()
 if(!e.persisted)return
 requestId++
 by('probe').disabled=false
 lastRead=null
 resetDays()
 tell('hold','Проверьте расписание повторно','Вкладка была восстановлена из памяти браузера.','restored')
 if(!by('reread').hidden)check()
})
