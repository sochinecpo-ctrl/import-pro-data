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
 function reason(d){
  if(!day(d))return 'Укажите дату регистрации ДТ.'
  if(d>today())return 'Эта дата ещё не наступила. Итог закрыт.'
  const z=pick(d)
  if(z.source==='conflict')return 'Курсы ЦБ расходятся. Итог закрыт.'
  if(d!==official.date)return z.row?'Ставки на '+fmtDate8(d)+' не подтверждены. Итог закрыт.':
    'На '+fmtDate8(d)+' нет полного комплекта ставок и курсов. Итог закрыт.'
  if(!z.row||!valid(official.fx8?.[d],d))return 'Нет подтверждённого курса ЦБ в этой редакции. Итог закрыт.'
  return ''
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
   b.replaceChildren(span,action)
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
 return Object.freeze({guard,valid,check,receipts,value,bank,pick,phrase,reason,linkTo,view,draw,roubles,panel,retry})
})()
