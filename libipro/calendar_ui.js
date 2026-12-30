/* One clock for the active edition, saved copies, quick quotes and CBR reference data.
 * An observed currency quote cannot activate a tariff, change an edition or a date. */
const DayRates34=(()=>{
 const keys=['USD','EUR','CNY']
 const ids={CNY:'R01375',USD:'R01235',EUR:'R01239'}
 const real=v=>typeof v==='number'&&Number.isFinite(v)&&v>0&&v<100000
 const day=v=>typeof v==='string'&&date18(v)
 const valid=(r,d)=>day(d)&&r?.date===d&&day(r.effective)&&r.effective<=d&&
   Date.parse(d)-Date.parse(r.effective)<=15*86400000&&keys.every(k=>real(r[k]))
 const same=(a,b)=>!!a&&!!b&&a.date===b.date&&a.effective===b.effective&&keys.every(k=>a[k]===b[k])
 const minus=(d,n)=>new Date(Date.parse(d)-86400000*n).toISOString().slice(0,10)
 function check(x,d){
  if(x?.version!==1||!valid(x.row,d)||x.source!==bankUrl17(d))return false
  if(!Object.hasOwn(x,'calendar'))return true
  const a=x.calendar
  if(!a||a.first!==minus(d,399)||a.start!==minus(d,415)||
     !Array.isArray(a.currencies)||JSON.stringify(a.currencies)!==JSON.stringify(keys)||
     !Array.isArray(a.rows)||!a.rows.length||a.rows.length>416)return false
  let prev
  for(const v of a.rows){
   if(!Array.isArray(v)||v.length!==4||!day(v[0])||v[0]<a.start||v[0]>d||!v.slice(1).every(real)||
      (prev&&(prev>=v[0]||Date.parse(v[0])-Date.parse(prev)>16*86400000)))return false
   prev=v[0]
  }
  return a.rows[0][0]<=a.first&&prev===x.row.effective&&keys.every((k,i)=>x.row[k]===a.rows.at(-1)[i+1])
 }
 function receipts(x,log,events){
  if(!x||!log||!events||log.steps?.fx?.state!=='ok')return false
  const d=log.day,step=log.steps.fx
  if(!check(x,d)||step.last!==step.checked||step.count!==3||step.seen!==4||
     !Array.isArray(events)||events.length!==4)return false
  const start=x.calendar?.start||minus(d,21)
  const scope=new Set(events.map(t=>t[0]))
  const format=t=>t.split('-').reverse().join('/')
  const url=k=>'https://www.cbr.ru/scripts/XML_dynamic.asp?date_req1='+format(start)+'&date_req2='+format(d)+'&VAL_NM_RQ='+ids[k]
  return scope.size===4&&scope.has(bankUrl17(d))&&keys.every(k=>scope.has(url(k)))
 }
 function value(x,d){
  if(!day(d)||!x||d>x.row.date)return null
  if(x.row.date===d)return valid(x.row,d)?x.row:null
  const a=x.calendar
  if(!a||d<a.first)return null
  const r=a.rows.findLast(t=>t[0]<=d)
  if(!r)return null
  const b={date:d,effective:r[0],USD:r[1],EUR:r[2],CNY:r[3]}
  return valid(b,d)?b:null
 }
 function checked(d){
  const cloud=Feed27.live.cloud, layer=cloud?.aux?.exchange,log=cloud?.log
  if(!log||!layer||log.status==='rollback'||!cloud.trace||log.trace.sha256!==cloud.trace.meta?.sha256||
    layer.meta?.sha256!==log.layers.exchange?.sha256||layer.meta?.asOf!==log.day||
    log.day>today()||!receipts(layer.data,log,cloud.trace.data?.sources?.fx))return null
  return value(layer.data,d)
 }
 function pick(d){
  if(!day(d)||d>today())return {row:null,source:'none'}
  const a=official.fx8?.[d],b=checked(d)
  if(a&&(!valid(a,d)||(b&&!same(a,b))))return {row:null,source:'conflict'}
  return {row:b||a||null,source:b?(Feed27.live.cloud.log.day===d?'daily':'series'):a?'edition':'none'}
 }
 function bank(d){return pick(d).row}
 // A release can be certified only by this run's dated journal, the 15 sets
 // of receipts and all five auxiliary files already checked by Feed27. A
 // stored edition or a current exchange rate is never sufficient on its own.
 const groups36=['tariff','register','trade','preferences','seasons','monthly','classification',
   'restrictions','quota','fx','tax','gov','documents','practice','acts']
 const aux36=['exchange','sugar','quotas','acts','practice']
 function sameDay36(at,t){
  const n=Date.parse(at)
  return Number.isFinite(n)&&n<=Date.now()+300000&&new Date(n+10800000).toISOString().slice(0,10)===t
 }
 function ready36(m,t){
  const z=Feed27.live,c=z.cloud,r=m?.sync
  if(!r||!day(t)||r!==c?.log||m!==z.remote||!z.web||!z.online||z.fault||z.blocked||c.offline||
     c.reading||c.failures.length||m.date!==t||r.day!==t||!sameDay36(r.started,t)||!sameDay36(r.at,t)||m.head!==r.head||m.event==='rollback'||
     !['published','unchanged'].includes(r.status)||r.steps?.tariff?.count!==m.codes||
     !r.trace?.sha256||r.trace.asOf!==t||c.trace?.meta?.sha256!==r.trace.sha256||c.trace?.data?.day!==t)return false
  const steps=r.steps,events=c.trace.data.sources
  if(!steps||Object.keys(steps).length!==groups36.length||!events||Object.keys(events).length!==groups36.length)return false
  if(!groups36.every(k=>{
   const row=steps[k]
   return row?.state==='ok'&&row.reason===''&&row.last===row.checked&&sameDay36(row.checked,t)&&
    row.checked>=r.started&&row.checked<=r.at&&row.count>0&&row.seen>0&&
    Array.isArray(events[k])&&row.seen===events[k].length
  }))return false
  if(!aux36.every(k=>r.layers?.[k]?.asOf===t&&r.layers[k].sha256&&
       c.aux?.[k]?.meta?.asOf===t&&c.aux[k].meta.sha256===r.layers[k].sha256&&c.aux[k].data))return false
  return receipts(c.aux.exchange.data,r,events.fx)
 }
 // The site badge is validated separately from the data client. Require
 // the rendered page to refer to the same run as the active edition.
 let receiptSource36='',stamp36=null
 function todayReady36(){
  const z=Feed27.live,m=z.remote,t=today()
  if(!z.web||z.pending||z.loading||z.busy||t!==official.date||!m||m.head!==Feed27.installed()||
     m.head!==Feed27.active()||document.documentElement.dataset.iprEdition!=='valid'||!ready36(m,t))return false
  const raw=document.getElementById('iproSourceReceipt')?.textContent
  if(!raw)return false
  if(receiptSource36!==raw){
   receiptSource36=raw;stamp36=null
   try{stamp36=JSON.parse(raw)}catch{return false}
  }
  const a=stamp36
  return a?.format==='ipro-display/1'&&a.day===t&&a.date===t&&a.edition===m.head&&
   a.release===m.release&&a.codes===m.codes&&a.passed===15&&a.at===m.sync.at&&a.outcome===m.sync.status&&
   same(official.fx8?.[t],z.cloud.aux.exchange.data.row)
 }
 function status36(){
  const z=Feed27.live,c=z.cloud,r=c?.log,stamp=document.documentElement.dataset.iprEdition
  if(official.date>today())return 'Проверьте дату устройства'
  if(!z.web)return 'Локальная копия · обновление вручную'
  if(stamp==='mismatch')return 'Обновите страницу'
  if(stamp==='clock'||Date.parse(r?.at)>Date.now()+300000)return 'Проверьте дату и время устройства'
  if(z.blocked)return 'База не прошла проверку'
  if(z.loading||z.busy||c?.reading)return 'Проверяем источники…'
  if(z.fault||z.online===false||c?.offline||stamp==='offline')return 'Нет свежего подтверждения'
  if(!r||r.day!==today())return 'Нет проверки за '+fmtDate8(today())
  if(c.failures.length||!c.trace)return 'Сверьте файлы в журнале'
  if(z.pending)return z.pending.event==='rollback'?'Проверьте отзыв базы':'Есть новая редакция'
  const missing=k=>r.steps[k]?.state==='error'&&r.steps[k].reason==='network'
  const portal=['gov','tax','documents'].some(missing)
  if(missing('classification'))return portal?'ФТС и правовой портал не ответили':'ФТС не ответила'
  if(portal)return 'Правовой портал не ответил'
  if(missing('fx'))return 'Нет ответа Банка России'
  if(Object.values(r.steps).some(k=>k.state==='error'))return 'В журнале есть ошибки'
  if(r.steps.tariff?.state==='review')return 'Ставки требуют сверки'
  if(r.status==='review')return 'Изменения требуют сверки'
  if(r.status==='rollback')return 'Действует откат базы'
  return 'Нет подтверждения на сегодня'
 }
 function stop36(d){
  if(d!==today()||todayReady36())return ''
  const live=Feed27.live
  if(!live.web)return 'Для расчёта на сегодня откройте сайт и проверьте обновление.'
  return status36().replace(/…$/,'')+'. Итог на '+fmtDate8(d)+' закрыт.'
 }
 function reason(d){
  if(!day(d))return 'Укажите дату регистрации ДТ.'
  if(d>today())return 'Эта дата ещё не наступила. Итог закрыт.'
  const z=pick(d)
  if(z.source==='conflict')return 'Курсы ЦБ расходятся. Итог закрыт.'
  if(d!==official.date)return z.row?'Ставки на '+fmtDate8(d)+' не подтверждены. Итог закрыт.':
    'На '+fmtDate8(d)+' нет полного комплекта ставок и курсов. Итог закрыт.'
  if(!z.row||!valid(official.fx8?.[d],d))return 'Нет подтверждённого курса ЦБ в этой редакции. Итог закрыт.'
  return stop36(d)
 }
 function guard(s){
  const d=s?.date
  const problem=reason(d)
  if(problem)return problem
  const a=official.fx8[d]
  if((s.rateDate&&s.rateDate!==d)||keys.some(k=>{
   const v=s.rates?.[k]?.cb
   return v!==''&&v!==undefined&&v!==a[k]
  }))return 'Курсы ЦБ в поставке отличаются от курсов на '+fmtDate8(d)+'. Нажмите «Обновить» в разделе доставки.'
  return ''
 }
 const roubles=x=>x.toLocaleString('ru-RU',{minimumFractionDigits:4,maximumFractionDigits:8})+' ₽'
 const label=(r,d)=>r?'Курс ЦБ '+(r.effective===d?'на '+fmtDate8(d):'с '+fmtDate8(r.effective)):'Курс ЦБ не подтверждён'
 // A native date picker can use the OS month/day order even on a ru-RU page.
 // Format the ISO calendar day in UTC without moving the value or replacing the control.
 const dayWords=new Intl.DateTimeFormat('ru-RU',{day:'numeric',month:'long',year:'numeric',timeZone:'UTC'})
 function words(d){
  return day(d)?dayWords.format(new Date(d+'T00:00:00Z')).replace(/\s*г\.$/,''):''
 }
 // Keep the native calendar, keyboard editing and screen-reader value intact.
 // Only the resting state uses the same printed date as the rest of this page.
 function control(input){
  return '<span class="frame70">'+input+'<span class="shown70" aria-hidden="true"></span></span>'
 }
 function spell(field){
  const label=field.labels?.[0]
  if(!label)return
  const full=field.validity?.badInput?'':words(field.value)
  const face=field.nextElementSibling
  if(face?.classList.contains('shown70')){
   const value=full?field.value.split('-').reverse().join('.'):''
   if(face.textContent!==value)face.textContent=value
  }
  let node=label.querySelector('[data-date-words]')
  if(!node){
   if(!full)return
   node=document.createElement('span')
   node.setAttribute('data-date-words','')
   const title=label.querySelector('span')||label
   title.append(node)
  }
  const named=full?' '+full:''
  if(node.textContent!==named)node.textContent=named
  node.hidden=!full
 }
 function phrase(d){
  const {row,source}=pick(d)
  if(!row)return source==='conflict'?'Курсы ЦБ расходятся. Итог закрыт.':d>today()?'На будущую дату курсов ещё нет.':'На эту дату курс не подтверждён.'
  return label(row,d)+(source==='series'?' · по рядам валют':source==='daily'?' · сверен с рядами валют':'')
 }
 function linkTo(d){
  return 'https://www.cbr.ru/currency_base/daily/?UniDbQuery.Posted=True&UniDbQuery.To='+fmtDate8(d)
 }
 function quick(){return $('q18_date')?.value??today()}
 function view(d){
  if(!day(d))return hint8('Сначала укажите дату ДТ.')
  const row=bank(d)
  return gap8('<b>Дата ДТ · '+fmtDate8(d)+'</b>',hint8(e8(phrase(d))),
    row?summ8(...keys.map(k=>['1 '+k,roubles(row[k])])):'',
    d<=today()?link(linkTo(d),'Открыть таблицу Банка России'):'',
    hint8(e8(reason(d)||'Дата ставок и курса совпадает с датой ДТ. Проверьте условия ввоза.')),
    hint8('Расчётная редакция · '+fmtDate8(official.date)+'. Для архива укажите дату регистрации ДТ в форме.'))
 }
 function draw(){
  if(!$('stage8')&&!$('start19'))return
  for(const b of document.querySelectorAll('[data-date-line34]')){
   const instant=b.dataset.dateLine34==='quick'
   const d=instant?quick():S.date
   const r=bank(d),m=reason(d),now=today()
   if(instant&&$('q18_date')&&$('q18_date').max!==now)$('q18_date').max=now
   const archive=d===official.date&&d<now&&!m
   const pending=archive&&!!stale27(instant)
   const f=draftConflict27||m||(pending?'Проверьте дату. Выбран архив за '+fmtDate8(d)+'.':
    archive?'Архив на '+fmtDate8(d)+'.':'')
   b.hidden=!f
   if(!f){b.replaceChildren();delete b.dataset.rendered;continue}
   const text=f+(m&&r?' Курс ЦБ есть.':'')
   const key=[text,d,official.date,!!r,pending,instant].join('/')
   if(b.dataset.rendered===key)continue
   b.dataset.rendered=key
   const span=document.createElement('span')
   span.textContent=text
   const action=document.createElement('button')
   action.type='button';action.className='out8'
   if(pending&&!draftConflict27){
    action.classList.add('past27')
    action.textContent='Подтвердить дату'
    action.onclick=()=>{if((instant?quick():S.date)===d&&d===official.date)confirmOld27(instant);draw()}
   }else{
    action.textContent='Ставки и курс'
    action.addEventListener('click',()=>{datePane=instant?'quick':'full';dialog8('day34')})
   }
   const controls=[span]
   const date=instant?$('q18_date'):null
   if(date){
    const choose=document.createElement('button')
    choose.type='button';choose.className='out8 chooseDay42'
    choose.textContent='Выбрать дату ДТ'
    choose.setAttribute('aria-controls','q18_date')
    choose.addEventListener('click',()=>{
     if(!date.isConnected)return
     date.scrollIntoView({block:'center',behavior:'instant'})
     date.focus({preventScroll:true})
     // The native field remains available for keyboard input on older browsers.
     try{date.showPicker?.()}catch{}
    })
    controls.push(choose)
   }
   b.replaceChildren(...controls,action)
  }
 }
 let datePane='full'
 const dateOfPanel=()=>datePane==='quick'?quick():S.date
 function panel(){
  return ['Ставки и курс',gap8('<div id="dayPane34">'+view(dateOfPanel())+'</div>',
    Feed27.live.web?b8('Проверить обновления','DayRates34.retry(this)','out8 wide8'):
     hint8('Это сохранённая копия. Для ежедневной проверки откройте сайт программы.'),
    '<div role="status" id="dayFeedback34"></div>')]
 }
 async function retry(b){
  if(!b.isConnected||b.disabled||!Feed27.live.web)return
  b.disabled=true;b.textContent='Проверяем…'
  let t=''
  try{
   await Feed27.check()
   const z=Feed27.live
   t=z.pending?'Найдена редакция. Откройте «О данных» и проверьте дату.':z.fault||z.online===false?'Нет ответа. Сохранённая редакция не изменена.':
    reason(dateOfPanel())?'Проверка завершена. Итог остаётся закрытым.':'Проверка завершена.'
  }catch{t='Не удалось проверить обновления. Данные сохранены.'}
  if(b.isConnected){
   b.disabled=false;b.textContent='Проверить обновления'
   if($('dayPane34'))$('dayPane34').innerHTML=view(dateOfPanel())
   if($('dayFeedback34'))$('dayFeedback34').textContent=t
  }
  draw()
 }
 return Object.freeze({guard,ready36,todayReady36,status36,stop36,valid,check,receipts,value,bank,pick,words,spell,control,phrase,reason,linkTo,view,draw,roubles,panel,retry})
})()
