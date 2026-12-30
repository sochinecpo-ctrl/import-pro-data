"""Date gate for standalone, invoice and quick vehicle charges."""

CORE = (
    (" const activeSources=()=>!!official.car20&&official.vehicleProof20?.ok&&official.vehicleProof20?.date===official.date&&official.vehicleProof20.files.length>=5&&official.vehicleProof20.files.every(k=>official.checks17.files[k]?.status==='сверен'&&official.checks17.files[k].last===official.date)",
     r""" // No disposal fee can be quoted merely by selecting a year in a multi-year table.
 // Apply the same dated release to the standalone dialog, both import modes and exports.
 const vehicleDocs56=['pp1291','pp1255','pp1065','pp1713','pp89']
 function activeSources(){
  const proof=official.vehicleProof20,edition=official.car20?.edition
  return !!(m.dateOk(edition)&&edition<=official.date&&proof?.ok===true&&
   proof.edition===edition&&proof.date===official.date&&Array.isArray(proof.files)&&
   vehicleDocs56.every(k=>proof.files.includes(k))&&new Set(proof.files).size===proof.files.length&&
   proof.files.every(k=>official.checks17?.files?.[k]?.status==='сверен'&&official.checks17.files[k].last===official.date))
 }
 let archive56='',shown56=''
 function checkDay56(q,ctx){
  const d=q?.date,now=today()
  if(!m.dateOk(now))return 'Проверьте системную дату. Сумма закрыта.'
  if(!m.dateOk(d))return 'Укажите дату расчёта утильсбора.'
  if(d>now)return 'Дата '+fmtDate8(d)+' ещё не наступила. Сумма закрыта.'
  if(d!==official.date)return 'На '+fmtDate8(d)+' утильсбор не подтверждён. Сумма закрыта.'
  if(!activeSources()||integrity17!=='проверен')return 'Сначала проверьте таблицу утильсбора и её источники.'
  const hold=DayRates34.reason(d)
  if(hold)return hold
  if(!ctx&&d<now&&!(q===draft&&q.demo24===true)&&archive56!==d)return 'Выбрана прошедшая дата. Подтвердите расчёт по архиву.'
  return ''
 }
 function dateLine56(){
  const panel=$('carDay56')
  if(!panel)return
  const day=draft.date,archive=m.dateOk(day)&&day<today(),issue=checkDay56(draft,scope)
  shown56=today()+'|'+issue
  const caption=issue||(draft.demo24?'Учебный пример':archive?'Архивный расчёт':'Таблица на дату расчёта')+' · '+fmtDate8(day)
  const confirm=issue&&archive&&day===official.date&&!scope&&!draft.demo24&&archive56!==day&&
   activeSources()&&integrity17==='проверен'&&!DayRates34.reason(day)
  const line=esc(caption)+(confirm?' <button type="button" class="textAction22" data-action22="archive56">Архив на '+esc(fmtDate8(day))+'</button>':'')
  const tone=issue?'care22':archive||draft.demo24?'':'ready22'
  if(panel.dataset.view56!==tone+line){
   panel.dataset.view56=tone+line
   panel.className='carScore22 '+tone
   panel.innerHTML=line
  }
  const input=$('v22_date')
  if(input)input.setAttribute('aria-describedby','carDay56')
 }
 function leaveExample56(){
  if(!draft.demo24)return
  delete draft.demo24
  archive56=''
  draft.verified=false
  const tick=$('v22_verified')
  if(tick)tick.checked=false
  $('carNote22').textContent='Россия · ПП № 1291 · Только утильсбор'
 }
 function rollVehicle56(){
  if(!$('carD22')?.open)return
  if(!m.dateOk(draft.date)||draft.date>=today())archive56=''
  if(shown56!==today()+'|'+checkDay56(draft,scope))refresh()
 }"""),
    ("  if(!q)return fail('Заполните данные автомобиля для расчёта утильсбора.','cat')",
     r"""  if(!q)return fail('Заполните данные автомобиля для расчёта утильсбора.','cat')
  const dayIssue56=checkDay56(q,ctx)
  if(dayIssue56)return fail(dayIssue56,ctx?'proof':'date')"""),
    (r""" const editionText=()=>'Редакция от '+fmtDate8(official.car20.edition)+' · проверено '+fmtDate8(official.vehicleProof20.date)
 function horizon(q,r,file){
  if(!r.ok||r.approx||r.personal||q.diff!=='none'||q.quota===true||r.year>=2030)return ''
  const day=String(r.year+1)+'-01-01',after=m.calc({...q,date:day},official.car20)
  if(!after.ok||!Number.isSafeInteger(after.per))return ''
  const delta=(after.per-r.per)*r.count
  const gap=delta>0?'на '+num(delta)+' больше':delta<0?'на '+num(-delta)+' меньше':'сумма та же'
  const time=after.old!==r.old?' Машина перейдёт в группу старше трёх лет. Сверьте также код ТН ВЭД по возрасту.':' Возрастная группа сохранится.'
  const head='На 1 января '+(r.year+1)+' г. · '+num(after.per*r.count)
  const detail=line('Новый коэффициент',cur(after.coef/100))+line('На одно ТС',num(after.per))+line('За '+r.count+' шт.',gap)+
   tip('Справочно по опубликованной шкале при прочих равных.'+time+' Доплаты и новые решения проверяются на дату ввоза. Прогноз не включён в текущий расчёт.')
  return file?'<div class="carRows22"><b>'+head+'</b>'+detail+'</div>':'<details class="year24"><summary>'+head+'</summary>'+detail+'</details>'
 }""",
     " const editionText=()=>activeSources()?'Редакция от '+fmtDate8(official.car20.edition)+' · проверено '+fmtDate8(official.vehicleProof20.date):'Источник утильсбора не подтверждён'"),
    ("  const estimate=r.ok&&(r.approx||q.date>official.date)",
     "  const estimate=r.ok&&r.approx"),
    ("    '<h3>'+(r.ok?(estimate?'Ориентировочная сумма':'Расчёт утильсбора'):has?'Уточните условия':'Данные для расчёта')+'</h3>'+",
     "    '<h3>'+(r.ok?(estimate?'Ориентировочная сумма':q.demo24?'Учебный пример · '+fmtDate8(q.date):q.date<today()?'Архив · '+fmtDate8(q.date):'Расчёт утильсбора'):has?'Уточните условия':'Данные для расчёта')+'</h3>'+"),
    (" let text=message?'Для справки нужен полный расчёт. '+String(message):''",
     " let text=message?(note.id==='carWhy27'?'':'Для справки нужен полный расчёт. ')+String(message):''"),
    (r"""  whyDisabled27($('carSave22'),$('carWhy27'),r.ok?'':r.why)
  $('carJump22').textContent=r.ok?'Сумма · '+num(r.total):'К подсказке'""",
     r"""  const fixDay=!r.ok&&!scope&&r.key==='date'
  const confirm=fixDay&&$('carDay56')?.querySelector('[data-action22="archive56"]')
  const why=confirm?'Для справки подтвердите архивную дату.':
   fixDay?'Справка недоступна без сверки на выбранную дату.':
   !r.ok&&scope&&r.why===checkDay56(draft,scope)?'Проверьте дату в поставке.':r.why
  whyDisabled27($('carSave22'),$('carWhy27'),r.ok?'':why)
  $('carJump22').textContent=r.ok?(draft.demo24?'Пример':draft.date<today()?'Архив':'Сумма')+' · '+num(r.total):
   confirm?'К подтверждению':fixDay?'К дате расчёта':'К подсказке'"""),
    ("  if(act==='jump'){$('carRight22').scrollIntoView({block:'start'});$('carRight22').focus({preventScroll:true})}",
     r"""  if(act==='jump'){
   const r=assess(draft,scope)
   const target=!r.ok&&!scope&&r.key==='date'&&($('carDay56')?.querySelector('[data-action22="archive56"]')||$('v22_date'))
   const item=target||$('carRight22')
   item.scrollIntoView({block:target?'center':'start'})
   item.focus({preventScroll:true})
  }"""),
    ("   if(q.date>official.date)result+=tip('Прогноз по уже опубликованной шкале. Перед ввозом проверьте последующие изменения.')",
     "   // A published scale for a later year is not a second verified amount."),
    ("   result+=horizon(q,r,file)",
     "   if(q.date<today())result+=tip('Архив на '+fmtDate8(q.date)+'. Сумма только на эту дату.')"),
    (r""" function save(asPrint=false){
  let r=assess(draft,scope)
  if(!r.ok)return""",
     r""" function save(asPrint=false){
  let r=assess(draft,scope)
  if(!r.ok){refresh();return}"""),
    ("<footer>'+editionText()+'<p>ПП РФ",
     "<footer>'+editionText()+'<p>Расчёт справочный, окончательное решение за декларантом.</p><p>ПП РФ"),
    ("  $('carReport22').innerHTML=receipt(draft,r)",
     r"""  dateLine56()
  $('carReport22').innerHTML=receipt(draft,r)"""),
    ("  if(draft.demo24){delete draft.demo24;$('carNote22').textContent='Россия · ПП № 1291 · Только утильсбор'}",
     r"""  leaveExample56()
  if(k==='date')archive56=m.dateOk(v)&&v<today()&&v===official.date?v:''"""),
    (r"""   delete draft.demo24;clearDiff()
   draft.use=v;draft.count='1';draft.first=draft.register=draft.regime=false;draft.verified=false;draft.diff=''""",
     r"""   leaveExample56();clearDiff()
   draft.use=v;draft.count='1';draft.first=draft.register=draft.regime=false;draft.verified=false;draft.diff=''"""),
    (r"""   delete draft.demo24;clearDiff()
   draft.dating=draft.dating==='vin'?'exact':'vin';draft.verified=false""",
     r"""   leaveExample56();clearDiff()
   draft.dating=draft.dating==='vin'?'exact':'vin';draft.verified=false"""),
    (r"""   delete draft.demo24;clearDiff()
   draft.unit=draft.unit==='hp'?'kw':'hp';draft.power='';draft.verified=false;rebuild('v22_power')""",
     r"""   leaveExample56();clearDiff()
   draft.unit=draft.unit==='hp'?'kw':'hp';draft.power='';draft.verified=false;rebuild('v22_power')"""),
    ("  if(act==='demo'&&!scope){",
     r"""  if(act==='archive56'&&!scope&&draft.date===official.date&&draft.date<today()){
   archive56=draft.date
   refresh()
   $('v22_date')?.focus({preventScroll:true})
   return
  }
  if(act==='demo'&&!scope){"""),
    ("   draft={...empty(),built:'2024-06-15',demo24:true,date:'2026-12-20',cc:'1998',power:'110,3',diff:'none',verified:true}",
     r"""   archive56=''
   draft={...empty(),built:'2024-06-15',demo24:true,date:official.date,cc:'1998',power:'110,3',diff:'none',verified:true}"""),
    ("   draft=empty();rebuild('v22_cat');$('carScroll22').scrollTop=0",
     "   archive56='';draft=empty();rebuild('v22_cat');$('carScroll22').scrollTop=0"),
    ("<section id=\"carLeft22\"><div class=\"carSub22\">",
     "<section id=\"carLeft22\"><div id=\"carDay56\" role=\"status\" aria-atomic=\"true\"></div><div class=\"carSub22\">"),
    (r"""  dialog.addEventListener('keydown',e=>{if(e.key==='Escape'){e.preventDefault();e.stopPropagation();dismiss()}})
  document.body.append(dialog)
 }""",
     r"""  dialog.addEventListener('keydown',e=>{if(e.key==='Escape'){e.preventDefault();e.stopPropagation();dismiss()}})
  document.addEventListener('ipro:roll-day',rollVehicle56)
  Feed27.on(()=>queueMicrotask(rollVehicle56))
  document.body.append(dialog)
 }"""),
    ("  return {code:c,origin:scope?.origin||'',date:scope?.date||official.date,cat:m.category(c)||'M1',engine:m.sugge",
     "  return {code:c,origin:scope?.origin||'',date:scope?scope.date:today(),cat:m.category(c)||'M1',engine:m.sugge"),
    ("if(window.Lot43?.desk?.inDesk()&&paper){Lot43.desk.print58(paper);return}",
     "if(window.Lot43?.desk?.inDesk()&&paper&&!$('carD22')?.open){Lot43.desk.print58(paper);return}"),
)
