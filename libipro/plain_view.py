"""Visible labels and layout for the pinned 2.7.2 calculator.

Reversible on the exact sixth block only. This module and its style sheet
are not part of the tariff, the receipt, a saved invoice or an export.
"""
from pathlib import Path
from .open_day import RETURN as CHECK_ON_RETURN
from .core import require

def styles(name='plain.css'):
    p=Path(__file__).with_name(name)
    require(not p.is_symlink() and p.is_file() and 0<p.stat().st_size<(18000 if name=='plain.css' else 16000),'Не удалось сверить стили')
    css=p.read_text(encoding='utf-8')
    require(all(s not in css.lower() for s in ('url(','@import','<','\x60','\x24{','\\','\r')),'Проверьте стили')
    return css

def utility(name):
    p=Path(__file__).with_name(name)
    require(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<46000,'Проверьте справочный раздел')
    script=p.read_bytes()
    require(all(x not in script.lower() for x in (b'\r',b'</script',b'xmlhttprequest',b'sendbeacon',b'websocket',b'eval(')),'Проверьте справочный раздел')
    return script.decode()

# A plain landing strip is used only before an invoice exists, with storage
# available and no outstanding actions. All other states retain their own alerts.
JS="""
   const viewStyle22=document.createElement('style')
   viewStyle22.textContent=\x60"""+styles()+styles('trois.css')+styles('documents.css')+styles('choices.css')+"""\x60
   viewStyle22.textContent+=\x60"""+styles('tasks.css')+styles('calendar.css')+styles('invoice_day.css')+"""\x60
   document.head.append(viewStyle22)
"""+utility('choices.js')+"""   // A verified quote is useful even before the other independent sources
   // recover. Do not rewrite paid amounts, a pinned copy or an in-progress edit.
   ;(()=>{
    function dateLine34(){
     DayRates34.draw()
     const fx=document.getElementById('fx8')
     if(!fx||!enabled8||fx.contains(document.activeElement))return
     const rates=Object.values(S.rates)
     const missing=!S.rateDate&&rates.every(v=>v.cb==='')
     if(!missing||!DayRates34.bank(S.date)||!autoCurrency8())return
     fx.innerHTML=fxRow8()
    }
    Feed27.on(()=>queueMicrotask(dateLine34))
    document.addEventListener('ipro:roll-day',dateLine34)
    window.addEventListener('pageshow',dateLine34)
   })()
   // Recheck the public files without navigating, accepting a pending edition,
   // or mutating a user's invoice. Feed27 owns the network and storage checks.
   function pageChanged27(){
    return feedState27.web&&document.documentElement.dataset.iprEdition==='mismatch'
   }
   function pageAdvice27(){
    if(!feedState27.web)return ''
    return '<section class="mismatch27" role="note"'+(pageChanged27()?'':' hidden')+'><strong>Версии файлов различаются</strong>'+
     '<p>Сохраните расчёт. Откройте сайт в новой вкладке и проверьте дату базы. Здесь ваши данные останутся на месте.</p>'+
     '<a href="./" target="_blank" rel="noopener noreferrer" referrerpolicy="no-referrer">Открыть сайт в новой вкладке ↗</a></section>'
   }
   function rounds29(z){
    const msk=iso=>{
     const stamp=new Date(Date.parse(iso)+10800000).toISOString()
     return dateLabel(stamp.slice(0,10))+' в '+stamp.slice(11,16)
    }
    const end=Object.values(z.steps).map(v=>v.checked).sort().at(-1)
    const full='Общий обход № '+z.attempt+' · '+msk(end)+' МСК.'
    if(!feedState27.web||z.status!=='error'||pageChanged27()||
       document.documentElement.dataset.iprEdition!=='valid'||z.day>today())return full
    try{
     const q=JSON.parse(document.getElementById('iproSourceReceipt').textContent)
     const r=q?.reserve?.rounds
     if(q.format!=='ipro-display/1'||q.day!==z.day||q.at!==z.at||q.outcome!==z.status||
        !r||r.full!==z.attempt||r.finished!==end||typeof r.trace!=='string'||r.trace!==z.trace?.sha256||
        !Number.isInteger(r.last)||r.last<=r.full||r.last>4||typeof r.at!=='string'||
        r.at<end||r.at>z.at||!q.reserve.repeats.includes(r.at))return full
     return full+' Повтор только по недоступным разделам · '+msk(r.at)+' МСК. Попытка '+r.last+' из 4.'
    }catch{return full}
   }
   function editionNotice27(){
    const different=pageChanged27()
    const z=feedState27.cloud.log
    if(z)document.querySelectorAll('#window58 [data-check-time29]').forEach(row=>{
     const label=rounds29(z)
     if(label!==row.textContent)row.textContent=label
    })
    document.querySelectorAll('#window58 .mismatch27').forEach(e=>{
     if(!different&&e.contains(document.activeElement))dialog.querySelector('button')?.focus({preventScroll:true})
     e.hidden=!different
    })
    if(inDesk())sync27()
    else DayRates34.draw()
    redrawQuotes34()
   }
   let releaseRead27=0
   function receiptPoll27(){
    const r=feedState27.cloud.lastRead
    if(r&&r!==releaseRead27){
     const again=releaseRead27>0
     releaseRead27=r
     if(again)document.dispatchEvent(new Event('ipro:poll'))
    }
   }
"""+CHECK_ON_RETURN+"""
   function verifiedDay22(){return DayRates34.todayReady36()}
   function ribbon36(ok){
    const day=own?.q?.date,db=official.date,now=today()
    if(pageChanged27()){
     const scope=own?.demo||own?.learn58?'Учебный пример · '+dateLabel(db):day===db&&day<now?'Архив · '+dateLabel(db):'База '+dateLabel(db)
     return scope+'. Версии различаются. Сохраните расчёт.'
    }
    if(day>now||db>now)return 'Проверьте дату устройства'
    if(own?.demo||own?.learn58)return 'Учебный пример · '+dateLabel(db)
    if(day&&day===db&&day<now){
     return 'Архив · расчёт только на '+dateLabel(db)
    }
    if(day&&day!==db)return 'На '+dateLabel(day)+' итог закрыт'
    return ok?'Ставки и курс на '+dateLabel(db):'На '+dateLabel(now)+' итог закрыт'
   }
   function calendarBand71(){
    const checked=verifiedDay22()
    return '<div class="baseNote26" id="basis26" role="note"'+(checked?' hidden':'')+'>'+ic('warn',17)+'<span>'+ent(ribbon36(checked))+'</span></div>'
   }
   function sourceMeter22(r){
    const steps=Object.values(r.steps),ok=steps.filter(x=>x.state==='ok').length
    const net=steps.filter(x=>x.state==='error'&&x.reason==='network').length
    const changes=steps.filter(x=>x.state==='review'&&x.reason==='change').length
    const other=steps.length-net-changes-ok
    const parts=['Источники · сверено '+ok+' из '+steps.length]
    if(net)parts.push('нет ответа — '+net)
    if(changes)parts.push('изменения — '+changes)
    if(other)parts.push('проверить — '+other)
    return parts.join(' · ')
   }
   function daySwitch22(){
    const now=today()
    if(now===deskDay22||document.hidden)return
    deskDay22=now
    document.dispatchEvent(new Event('ipro:roll-day'))
    checkVisible27()
    if(inDesk()){
     sync27()
     const notice=document.querySelector('#cloudPanel272 .cloud-hero272 strong')
     if(notice&&feedState27.cloud.log?.day!==now)notice.textContent='Есть только предыдущая проверка'
    }
   }
   function plainHome22(){
    return !expert&&['invoice','mine','product','more'].includes(current)&&!own&&!warning&&!ask&&!loading&&saveLabel58()==='На устройстве'
   }
   // Fold only the exact source summary. Keep notices about a new edition,
   // invalid data or missing files separate from an ordinary partial check.
   function homeReport71(){
    const z=feedState27,s=z.cloud,r=s.log
    return !!(r&&z.web&&plainHome22()&&!z.pending&&!z.blocked&&!z.fault&&
     !watchHits27.length&&!z.loading&&!z.busy&&z.online!==false&&
     !s.offline&&!s.reading&&!s.failures.length&&s.trace&&
     (r.status==='error'||r.status==='review')&&r.day===today()&&
     Object.keys(r.steps).length===15&&Object.values(r.steps).some(v=>v.state!=='ok')&&
     (!Feed27.installed()||Feed27.active()===Feed27.installed())&&
     CloudDesk272.strip()===sourceMeter22(r))
   }
   function joinJournal22(){
    const z=feedState27
    return z.web&&!z.pending&&!z.blocked&&!z.fault&&!watchHits27.length&&
     (!Feed27.installed()||Feed27.active()===Feed27.installed())&&
     (!CloudDesk272.notice()||!z.cloud.failures.length&&(z.cloud.offline||z.cloud.log?.day<today())||CloudDesk272.strip().startsWith('Сверено ')||homeReport71())
   }
   function journalButton22(){
    const z=feedState27,s=z.cloud,r=s.log
    if(!r||s.reading){
     const name=s.reading||z.loading||z.busy?'Проверяем…':'Нет отчёта'
     return b58('data','Источники<small>'+name+'</small>','secondary58 cloud-route272')
    }
    const passed=Object.values(r.steps).filter(k=>k.state==='ok').length
    if(homeReport71()){
     const heading=pageChanged27()?'В отчёте ':'Сверено '
     const details=sourceMeter22(r).split(' · ').slice(2).join('. ')
     return CloudDesk272.route('<span class="date26">Журнал '+ent(dateLabel(r.day))+'</span><small>'+heading+passed+' из 15</small><span class="sr26">'+ent(details)+'</span>')
    }
    const shown=(s.offline?'Копия ':r.day===today()?'Проверка ':'Отчёт за ')+dateLabel(r.day)
    return CloudDesk272.route('<span class="sr26">Журнал. </span><span class="date26">'+ent(shown)+'</span><small>Источники · '+passed+' из 15</small>')
   }
   // The saved snapshot and later documentary signals are different. A
   // failed or stale read never asserts that the code stayed unchanged.
   function watchTag22(c,changed){
    const base=changed?'Сверьте изменения':'Сохранённая ставка'
    return '<span data-original22="'+base+'" data-saved22="'+c+'">'+flag(changed?'wait':'info',base)+'</span>'
   }
   document.addEventListener('ipro:check-saved',e=>{
    const t=e.target
    if(!t.matches?.('span[data-saved22]'))return
    const [kind,proof]=e.detail
    const code=t.dataset.saved22
    const view={
     cable:proof==='disputed'?'Проверьте решение № 150':
      (code.endsWith('0')?'Код разделён':'Новый код')+' с 27.12.2026'+(proof==='saved'?' · по копии':''),
     removed:'Код исключён из нового перечня',added:'Новый код в перечне',
     changed:'Строка тарифа изменилась',period:'Сверьте срок действия',reference:'Проверьте новый документ',
     offline:'Свежесть кода не подтверждена',checking:'Сверяем источники…'
    }[kind]
    if(view){
     if(t.textContent!==view)t.innerHTML=flag('wait',view)
    }else if(t.textContent!==t.dataset.original22){
     const first=t.dataset.original22
     if(!first)return
     t.innerHTML=flag(first==='Сохранённая ставка'?'info':'wait',first)
    }
   })
"""

LABELS=(
 ("   function status(){\n    if(!inDesk())return",JS+"   function status(){\n    if(!inDesk())return"),
 ("const warn=warning?'Проверить файл':n?'Вопросов · '+n:own?'Вопросов по сумме · 0':''",
  "const warn=warning?'Проверить файл':n?'Вопросов · '+n:own&&expert?'Вопросов по сумме · 0':''"),
 ("const barEl=$d('status'),shape=JSON.stringify([oldDate,basis,warn,!!n,!!warning,savedOK58()])",
  """const short22=plainHome22(),fold22=joinJournal22()
    const journal22=(fold22?journalButton22():'')+Docs24.mark()
    const barEl=$d('status'),shape=JSON.stringify([oldDate,basis,band36,warn,!!n,!!warning,savedOK58(),short22,journal22,feedState27.cloud.log?.at])
    if(barEl.dataset.day36!==band36)barEl.dataset.day36=band36
    barEl.classList.toggle('home22',short22)
    barEl.classList.toggle('joined22',fold22)"""),
 ("if(keeper&&barEl.dataset.shape===shape){","if((keeper||short22)&&barEl.dataset.shape===shape){"),
 ("if(keeper.textContent!==saveLabel58())keeper.textContent=saveLabel58()",
  "if(keeper&&keeper.textContent!==saveLabel58())keeper.textContent=saveLabel58()"),
 ("barEl.innerHTML=b58('data',ic(oldDate?'warn':'date',16)",
 """if(short22){
     const day='База '+dateLabel(official.date)
     const help=isNew22?'Сверены все 15 разделов источников':help22
     barEl.innerHTML=b58('data',ic(oldDate?'warn':'date',18)+'<span>'+ent(day)+'<small>'+ent(help)+'</small></span>',oldDate?'status58 accent58 stale58':'status58')+journal22
    }else barEl.innerHTML=b58('data',ic(oldDate?'warn':'date',16)"""),
 ("node.hidden=!open\n    if(open){",
  "const compact42=['product','mine','more'].includes(current)&&!CloudDesk272.notice()&&\n     !z.pending&&!z.blocked&&!z.fault&&!n&&!suspended&&!CloudDesk272.strip()&&\n     Feed27.installed()&&at!==Feed27.installed()&&official.date<today()&&!pageChanged27()\n    node.hidden=!open||joinJournal22()||!!compact42\n    if(open&&!node.hidden){"),
 ("<p>Excel (.xlsx) · до 12 МБ</p>'+",
  "<p>Excel (.xlsx) до 12 МБ · CSV и TSV до 1 МБ<br>До 500 товаров в расчёте</p>'+"),
 ("<span>Обработка на вашем устройстве</span></div><p class=\"drawCaption27\">До 500 товаров на расчёт. Большой инвойс можно разделить.</p><p class=\"notice272\" id=\"startLimit272\">Предварительный расчёт ввоза в Россию. Суммы к уплате уточните по декларации.</p></div>",
  "<span>Файл остаётся на устройстве</span></div></div>"),
 ("'text58 open271')+'</div></div>'+recent58()",
  """'text58 open271')+'</div><p class="notice272" id="startLimit272">Предварительный расчёт ввоза в Россию. Суммы к уплате уточните по декларации.</p></div>'+recent58()"""),
 ("details.id='distribution58';details.open=true",
  "details.id='distribution58';details.open=expert||!get('allocation')?.value||!get('deduct')?.value"),
 ("<summary>Распределение расходов и вычет НДС<small><span id=\"allocationLabel58\">",
  "<summary>Распределение и НДС<small><span id=\"allocationLabel58\">"),
 ("Указывайте суммы в рублях за всю партию. Добавляйте только расходы сверх инвойса.",
  "В рублях за всю партию. Не добавляйте то, что уже вошло в инвойс."),
 ("По стоимости — больше расходов у дорогих товаров. По весу — у тяжёлых. Поровну — одна доля на строку. Вычет меняет себестоимость. Сумма платежей на таможне остаётся той же.",
  "По стоимости больше расходов у дорогих товаров, по весу — у тяжёлых. Поровну — одна доля на строку. Частичный вычет можно сравнить в «Результат» → «Себестоимость». В файлах останется выбранный здесь вариант."),
 ("Это учебные данные. На следующем шаге уже указаны расходы из примера.","Это пример. Расходы уже заполнены."),
 ("Это ваши ориентиры за одну единицу инвойса для одного кода, страны и валюты. Сравнивайте сопоставимые единицы. Контроль не меняет таможенную стоимость. Таможенная статистика здесь не используется.",
  "Задайте цену за единицу. Сравнение работает для одного кода, страны и валюты. Проверьте единицы измерения. Ваш ориентир не меняет платёж."),
 ("Сигнал появится, если товар с такой же страной и валютой в вашем инвойсе дешевле указанной цены.",
  "Покажем, какие строки дешевле. Сравнивайте цены за одинаковую единицу товара."),
 ("Откройте карточку товара и нажмите «Следить за кодом». При запуске программа сравнит сохранённые ставки, разделы мер и правило сбора с открытой редакцией. Для переноса в другой браузер скачайте список и откройте его в новой версии.",
  "Нажмите «Найти код», откройте карточку товара и выберите «Следить за кодом». При открытии списка сверим коды с выбранной базой. Оповещения видны на этом устройстве."),
 ("flag(n?'wait':'info',n?'Проверить изменения':'Изменений не замечено')","watchTag22(c,n)"),
 ("if(states.length)body+='<h3>Сохранённые наблюдения</h3>'",
  "if(states.length)body+=watchTag22(c,changes.length)+'<h3>Сохранённые наблюдения</h3>'"),
 ("b58('rateLog','История ставки','text58','data-code=\"'+c+'\"')",
  "b58('rateLog','Мои наблюдения','text58','data-code=\"'+c+'\"')"),
 ("modal58('История ставки',body)","modal58('Мои наблюдения по коду',body)"),
 ("focus58($d('codeTitle'),'center')",
  """const name23=$d('codeTitle'),panel23=$d('directory')
    if(!name23||!panel23)return
    name23.focus({preventScroll:true})
    const align23=()=>{
     if(document.activeElement!==name23||!name23.isConnected)return
     const top=panel23.getBoundingClientRect().top
     if(top<0||top>44)panel23.scrollIntoView({block:'start',behavior:'instant'})
    }
    align23();requestAnimationFrame(align23)"""),
)
# One rate block. Its evidence stays adjacent. Keep a later notice directly
# below the heading. The second history belongs to local observations.
QUOTE="""select58('placeOf', 'Страна производства',countries58(),o)+
     b58('quoteCode','Рассчитать платежи '+ic('arrow',17),'primary58','data-code="'+c+'"')"""
RATE="""'<div class="tar58"><small>Базовый тариф ЕАЭС · '+ent(dateLabel(official.date))+'</small><div class="rate58">'+ent(rate||'Нужны условия')+'</div>'+
     (notes.length?tiny58('Проверьте примечания · '+notes.join(', ')):'')+link(urlFor(c),'Страница тарифа')+'</div>'"""
LABELS+=(
 ("const notes=record(c)[2]||[]\n    return '<div class=\"row58 push58\">'+b58('backList'",
  "const notes=record(c)[2]||[]\n    const info23=sourceCard23(c)\n    const quote23="+QUOTE+"\n    const rateBlock22=dutyBlock23(info23)\n    return '<div class=\"row58 push58\">'+b58('backList'"),
 ("ent(shortName8(c))+'</p></div>'+reference27(c,o)+",
  "ent(shortName8(c))+'</p></div>'+(expert?'':rateBlock22+cardTags23(info23)+quote23)+"),
 ("'<div class=\"grid58\"><div class=\"stack58\">"+RATE[1:]+"+",
  "'<div class=\"grid58 ar23\"><div class=\"stack58\">'+(expert?rateBlock22+cardTags23(info23)+quote23:'')+supportCard23(info23)+reference27(c,o)+noteLinks23(info23)+"),
)

LABELS+=(
 ("layout.append(termsBlock,right)\n    keyboardModes27()",
  """const prefs22=document.createElement('section')
    prefs22.className='stack58 terms58 secondary22'
    layout.append(termsBlock,right,prefs22)
    if(!body.querySelector('#basis26'))strip.insertAdjacentHTML('beforebegin',calendarBand71())
    keyboardModes27()"""),
 ("termsBlock.append(details)\n    termsBlock.insertAdjacentHTML('beforeend','<div class=\"row58\">'+b58('makeTemplate'",
  "prefs22.append(details)\n    prefs22.insertAdjacentHTML('beforeend','<div class=\"row58\">'+b58('makeTemplate'"),
 ("Распределение и вычет НДС можно изменить в условиях поставки.","Способ распределения и вычет можно изменить в блоке «Распределение и НДС»."),
 ("const text='Для ДТ '+dateLabel(iso)+' · '+fxDay61(iso).replace(/^К/,'к').replace(/^Н/,'н')",
  "const text='Дата ДТ · '+dateLabel(iso)+' · '+fxDay61(iso)"),
 ("return '<div id=\"meta264\" class=\"facts264\">'+head.map(t=>'<span>'+ent(t)+'</span>').join('')+'</div>'+",
  """const meta22='<div id="meta264" class="facts264">'+head.map(t=>'<span>'+ent(t)+'</span>').join('')+
      (kg39?'<span class="weight39" data-need="'+(kg39.startsWith('Нужен')?'yes':'no')+'">'+ent(kg39)+'</span>'+massJump39(a):'')+'</div>'
    const detail22=!expert&&!blanks&&a.r&&a.lines.every(g=>g.p.kg>0&&g.p.gross8>0)
    return (detail22?'':meta22)+"""),
 ("(a.n>3?'Первые три позиции':'Предпросмотр товаров')+'</summary><div>'+labels",
  "(a.n>3?'Первые три позиции':'Предпросмотр товаров')+(detail22?' и вес':'')+'</summary><div>'+(detail22?meta22:'')+labels"),
 ("'Сигналы по документам · '+checked.docs","'Проверить документы по строкам · '+checked.docs+' из '+a.n"),
 ("Сигналы по документам · '+checked.docs+'. Показать товары", "Проверить документы по строкам · '+checked.docs+' из '+a.n+'. Показать товары"),
 ("Расчёт предварительный. Проверка оснований частичная. Сверьте суммы с декларацией, подтвердите происхождение, льготы и разрешения.",
  "Коды, происхождение, льготы и разрешения проверьте отдельно. Расчёт справочный, окончательное решение за декларантом."),
 ("<summary>Нетарифные меры · '+(nt.length?'разделов для проверки '+nt.length:'не проверено')",
  "<summary>Ограничения ввоза · '+(nt.length?'разделов для проверки · '+nt.length+'':'не проверены')"),
 ("<summary>Примеры классификации ФТС · '+(rows.length||'нет данных')",
  "<summary>Примеры ФТС · '+(rows.length||'нет совпадений в базе')"),
 ("Сопоставьте свойства с оригиналом решения. Название или внешнее сходство не подтверждают классификацию.",
  "Сравните свойства товара с описанием в решении ФТС. Совпадения по названию недостаточно."),
)

# The journal counts network errors and documentary changes separately.
LABELS+=(
 ("return n?'Источники на '+dateLabel(log.day)+' · уточнить '+n+' из '+Object.keys(labels).length:status()",
  "return n?sourceMeter22(log):status()"),
 ("'Требуют внимания · '+b+' из '+Object.keys(labels).length+'. Проблемные источники показаны первыми.'",
  "sourceMeter22(z)+'. Сначала показаны разделы, требующие проверки.'"),
 ("   Feed27.on(sync27)\n   Editions27.listen", """   Feed27.on(sync27)
   Feed27.on(receiptPoll27)
   Feed27.on(()=>{
    const s=feedState27
    if(s.web&&s.cloud.lastRead&&!s.busy&&!s.loading&&Feed27.cloud.dayMSK(s.cloud.lastRead)!==today())
     queueMicrotask(()=>checkVisible27())
   })
   document.addEventListener('ipro:edition',editionNotice27)
   document.addEventListener('visibilitychange',checkVisible27)
   window.addEventListener('pageshow',checkVisible27)
   window.setInterval(checkVisible27,300000)
   let deskDay22=today()
   document.addEventListener('visibilitychange',daySwitch22)
   window.addEventListener('pageshow',daySwitch22)
   window.setInterval(daySwitch22,30000)
   Editions27.listen"""),
 ("const oldDate=today()!==official.date\n    const basis=(oldDate?'База '+dateLabel(official.date)+' · сверить дату':'Ставки на '+dateLabel(official.date))+' · '+Feed27.version()",
  """const isNew22=verifiedDay22(),future22=official.date>today()
    const oldDate=!isNew22
    const help22=isNew22?'Сверена на сегодня':pageChanged27()?'Данные не совпали. Что делать?':DayRates34.status36()
    const band36=ribbon36(isNew22)
    const basis='База '+dateLabel(official.date)+' — '+help22
    const warning26=document.getElementById('basis26')
    if(warning26){
     const s=warning26.querySelector('span'),t=band36
     if(s.textContent!==t)s.textContent=t
     warning26.hidden=isNew22
    }"""),
 ("""ent(basis.split(' · '+Feed27.version())[0])+'<span class="extra271"> · '+ent(Feed27.version())+'</span></span>'""",
  """ent(basis.split(' — ')[0])+'<small class="summaryDay26">'+ent(help22)+'</small></span><span class="aboutData29">О данных</span>'"""),
 ("note58(ent(z.fault||z.message)+(z.storage===",
  """note58(ent(z.fault||String(z.message||'').replace(/^Нового выпуска нет[.] В используемой редакции /,'Расчётная база не менялась. В ней '))+(z.storage===""") ,
 ("Ожидаемый вычет, ₽", "Ожидаемый вычет для сравнения, ₽"),
 ("Вставьте строки сюда • Ctrl + V или ⌘ + V", "Вставьте строки из Excel"),
 ("' Сверить с ЕТТ','secondary58'", "' Сверить ставку','secondary58'"),
)

def card():
    p=Path(__file__).with_name('product_card.js')
    require(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<18000,'Проверьте карточку товара')
    script=p.read_bytes()
    require(all(x not in script.lower() for x in (b'\r',b'</script',b'fetch(',b'xmlhttprequest',b'localstorage',b'http:')),'Неизвестный запрос в карточке')
    return script.decode()
LABELS+=(
 ("   function brief58(c){",card()+"   function brief58(c){"),
 ("Например, робот-пылесос или 8508","Пылесос или 8508"),
 ("Найдите варианты и сверьте характеристики.","Сравните товар с описанием в тарифе."),
 ("if(k==='quoteCode'){single58(c,book58.origin);return true}",
  "if(k==='showLink27'){showLink27(c);return true}\n    if(k==='codeInfo23'){copyCard23(c);return true}\n    if(k==='quoteCode'){single58(c,book58.origin);return true}"),
 ("note58((radio?'Для кода предусмотрен фиксированный сбор за декларацию. ':'Обычный сбор зависит от условий и стоимости всей декларации. ')+link(radio?official.fees17.web.radio:official.fees17.web.tariffs,radio?'Перечень':'Шкала'))+\n     "+QUOTE,
  "(info23?.duty?b58('codeInfo23','Скачать справку · JSON','text58','data-code=\"'+c+'\"'):'')+b58('showLink27','Ссылка на код','text58','data-code=\"'+c+'\"')"),
 ("link(official.sources.vat.url,'НДС')+link(official.fees17.web.tariffs,'Шкала сбора')",
  "link(vatFNS23,'НДС · ФНС')+link(feeDoc23(),'Шкала сбора')+link(feeRev23(),'Изменения № 1638')"),
 ("link(official.fees17.web.radio,'Фиксированный сбор')","link(feeDoc23(),'Радиоэлектроника · приложение № 1')"),
 ("link(official.sources.vat.url,'НДС · ФНС России'),link(a.feeRule.ids.length?official.fees17.web.radio:official.fees17.web.tariffs,'Сбор · № 1637')",
  "link(vatFNS23,'НДС · ФНС России'),link(feeDoc23(),'Сбор · № 1637'),link(feeRev23(),'Изменения № 1638')"),
 ("""    linkAt(a.feeRule.ids.length?official.fees17.web.radio:official.fees17.web.tariffs,'Постановление № 1637',L,749)
    linkAt(official.sources.vat.url,'НДС',176,749)
    linkAt(official.sources.ad.url,'Меры защиты',218,749)
    linkAt(official.nt19.index,'Единый перечень',311,749)""",
  """    const references45=[[feeDoc23(),'Постановление № 1637'],[vatFNS23,'НДС · ФНС'],
      [official.sources.ad.url,'Меры защиты'],[official.nt19.index,'Единый перечень']]
    const widths45=references45.map(([,t])=>measure(t,9,strong))
    const gap45=(R-L-widths45.reduce((a,b)=>a+b,0))/(references45.length-1)
    if(!(gap45>=12))throw Error('Ссылки не помещаются в PDF. Скачайте расчёт в Excel.')
    let x45=L
    for(const [i,[url,text]]of references45.entries()){
     linkAt(url,text,x45,749)
     x45+=widths45[i]+gap45
    }"""),
 ("link(official.fees17.web.tariffs,'Шкала сбора')+link(official.sources.vat.url,'НДС')",
  "link(feeDoc23(),'Сбор · № 1637')+link(feeRev23(),'Изменения № 1638')+link(vatFNS23,'НДС')"),
 ("tiny58(dateLabel(s.asOf)+' · '+s.rate)","tiny58('Сохранено на '+dateLabel(s.asOf)+' · '+s.rate)"),
 ("' В частых товарах':' Следить за кодом'","' В списке':' Следить за кодом'"),
)

# A customs book is not the decision date. Keep every example accessible.
LABELS+=(
 ("rows.slice(0,8).map(([k,desc,m,row,org,basis,h,amb])=>'<div class=\"subcard58\">'+ent(desc)+'…'+tiny58('Сборник '+m+' · строка '+row+(amb?' · есть неоднозначность':'')+(!basis?' · нет ссылки на основание':''))+'</div>').join('')+",
  "ftsViews23(rows,d)+"),
 ("'<h3>Решения по классификации</h3>'+acts.slice(0,5).map(({a})=>'<div>'+link(a[7]||a[8],'№ '+a[1]+' · '+a[4])+'</div>').join('')+",
  "'<h3>Решения о классификации · '+acts.length+'</h3>'+decisionsView23(acts)+"),
 ("const snapLabel58={rate:'Базовая ставка'", "const snapLabel58={rate:'Ставка с учётом примечаний'"),
)

LABELS+=(
 ("'status58 '+(n||warning?'accent58':'')):'')\n    if(focused)barEl",
  "'status58 '+(n||warning?'accent58':'')):'')+journal22\n    if(focused)barEl"),
)

LABELS+=(
 ("   function catalog58(){",utility('trois_ui.js')+utility('documents_data.js')+
        utility('documents_watch.js')+utility('documents_view.js')+utility('documents_history.js')+utility('documents_local.js')+utility('documents_ui.js')+utility('exchange.js')+"   function catalog58(){"),
 ("   function doCmd(k,b){","   function doCmd(k,b){\n    if(['marksSearch23','marksBatch23','marksRow23'].includes(k))return Marks23.open(k,b)\n    if(['docHub24','docList24','docRow24','docCode24'].includes(k))return Docs24.open(k,b)\n    if(k==='xml25'||k==='csv25')return Exchange25.save(k)\n    if(k==='seeTech26'){\n     const wrap=$('rulesGroup26'),tech=$('tech56')\n     if(wrap&&tech){wrap.open=true;tech.open=true;focus58(tech.querySelector('summary'),'center')}\n     return true\n    }"),
 ("b58('tree',ic('folder',17)+' Все группы','text58')+['Смартфон'",
  "b58('tree',ic('folder',17)+' Все группы','text58')+Docs24.action()+['Смартфон'"),
 ("    el.insertAdjacentHTML('afterend',details264(a))",
  """    el.insertAdjacentHTML('afterend',details264(a))
    if(!loading&&!ask&&!warning&&a.lines.length&&still58())el.insertAdjacentHTML('afterend','<div class="tradeCheck23">'+Docs24.action()+'</div>')"""),
 ("+b58('reference','Открыть справку по коду','secondary58'",
  """+b58('docRow24','Документы и марки','text58 checksStart24','data-n="'+g.pos+'"')+b58('reference','Открыть справку по коду','secondary58'"""),
)

LABELS+=(
 ("    ['values','compare','Сверка ДТ и ДТС-1',",
  """    ['docHub24','paper','Документы и марки','Сертификаты, декларации, сроки и проверка товарных знаков в ТРОИС'],
    ['values','compare','Сверка ДТ и ДТС-1',"""),
 ("      actionCard('v271docs','code','Сверить строки с ЕТТ',",
  """      actionCard('docHub24','paper','Документы и марки','Сверить номер документа, срок или обозначения из инвойса')+
      actionCard('v271docs','code','Сверить строки с ЕТТ',"""),
)

LABELS+=(
 ("actionCard('linesWithDocs','paper','Документы и маркировка','Строк с подсказками · '",
  "actionCard('linesWithDocs','paper','Товары с предупреждениями','Строк с подсказками о документах и маркировке · '"),
)

LABELS+=(
 ("""actionCard('askFor','q','Вопросы поставщику','Редактируемый текст без цен')+'<p id="fileStatus58" """,
  """actionCard('askFor','q','Вопросы поставщику','Редактируемый текст без цен')+Exchange25.controls()+'<p id="fileStatus58" """),
)

# Use complete neutral labels for variable counts. Keep 11–14 in the plural,
# including after a hundred. Don't change amounts, fields or saved JSON.
LABELS+=(
 ("const v='Цены и количество · '+a.n+' строк'",
  """const v='Цены и количество · '+a.n+' '+(a.n%10===1&&a.n%100!==11?'строка':a.n%10>=2&&a.n%10<=4&&(a.n%100<12||a.n%100>14)?'строки':'строк')"""),
 ("'С вопросами '+a.needs.length+' из '+a.n+' позиций. Итог появится после проверки.'",
  "'Строк с вопросами · '+a.needs.length+' из '+a.n+'. Итог появится после проверки.'"),
 ("'. Все '+source.goods.length+' позиций сохранены. Для просмотра списка очистите поиск.'",
  "'. Данные сохранены. Чтобы увидеть все позиции, очистите поиск.'"),
 ("dateLabel(x.base)+' · '+x.rows.length+' позиций'","dateLabel(x.base)+' · позиций '+x.rows.length"),
 ("'Ответ для '+rows.length+' позиций'", "'Общий ответ для строк · '+rows.length"),
 ("'Ещё '+Math.min(18,n-book58.cap)+' вариантов'","'Ещё варианты · '+Math.min(18,n-book58.cap)"),
 ("dateLabel(q.date)+' · '+a.n+' товарных позиций. Внешняя проверка оснований частичная.'",
  "dateLabel(q.date)+' · позиций '+a.n+'. Внешняя проверка оснований частичная.'"),
 ("'Готовлю PDF по '+rec.a.n+' строкам…'", "'Готовлю PDF. Строк в отчёте · '+rec.a.n"),
 ("dl('Импорт PRO · '+x.rows.length+' строк · '+x.base+'.json',file,",
  "dl('Импорт PRO · строк '+x.rows.length+' · '+x.base+'.json',file,"),
 ("'Проверены суммы по '+active.a.n+' позициям. Распределение · '",
  "'Проверены суммы. Позиций · '+active.a.n+'. Распределение · '"),
 ("const splitMsg27=a=>'В инвойсе '+a.rows.length+' позиций. В одном расчёте допускается не более 500 товарных строк. Можно подготовить '+Math.ceil(a.rows.length/500)+' '+(Math.ceil(a.rows.length/500)<5?'файла':'файлов')+' и сверить их с исходной таблицей.'",
  "const splitMsg27=a=>'Строк в инвойсе · '+a.rows.length+'. В одном расчёте допускается не более 500 товарных строк. Разделите список и сверьте с оригиналом. Минимум файлов · '+Math.ceil(a.rows.length/500)+'.'"),
 ("ic('code',20)+'<strong>'+num(n)+' кодов</strong><span> · '+num(uniq(s.rows.map(r=>r.k.slice(0,2))).length)+' групп</span></div>'",
  "ic('code',20)+'<strong>Кодов · '+num(n)+'</strong><span> · групп '+num(uniq(s.rows.map(r=>r.k.slice(0,2))).length)+'</span></div>'"),
)

# Distinguish counts of different codes and brands from checks on each item.
# An invoice line can raise several document signals. Each line counts once.
LABELS+=(
 ("fact('Кодов ТН ВЭД',String(own.a.nc))+fact('Марок',String(own.a.nb))",
  "fact('Разных кодов',String(own.a.nc))+(own.a.nb?fact('Разных марок',String(own.a.nb)):fact('Марки','не указаны'))"),
 ("<h2>Последние расчёты</h2>'+route('mine','Мои поставки ",
  "<h2>Недавние расчёты</h2>'+route('mine','Все поставки "),
 ("ic('plus',17)+' Шаблон поставщика','text58')+b58('termInfo','О терминах'",
  "ic('plus',17)+' Создать шаблон поставщика','text58')+b58('termInfo','Условия поставки простыми словами'"),
 ("'Один фиксированный сбор за ДТ включён · '+money(r.fee):'Один сбор за ДТ включён · '+money(r.fee)",
  "'Таможенный сбор за ДТ включён один раз · '+money(r.fee):'Таможенный сбор за ДТ включён · '+money(r.fee)"),
 ("a.tech.length?'С НДС, без техсбора':'Товары, расходы и платежи с НДС'",
  "'Товары, расходы и платежи с НДС'"),
 ("(deducted?'При полном вычете НДС':'Без вычета НДС')+(a.tech.length?' · без техсбора':'')",
  "deducted?'При полном вычете НДС':'Без вычета НДС'"),
 ("ic('compare',18)+' Сверить позиции','secondary58 open271')+b58('checks','Что проверить '",
  "ic('compare',18)+' Сверить строки инвойса','secondary58 open271')+b58('checks','Что проверить перед ввозом '"),
 ("'База '+dateLabel(official.date)+' · 2.7.2-rc'].map(z=>",
  "'База '+dateLabel(official.date)].map(z=>"),
 ("<small>Вопросов по сумме ДТ · 0</small><details id=\"tech56\">",
  "<details id=\"tech56\">"),
 ("Техсбор отдельно · позиций для проверки — ", "Технологический сбор · проверьте строки · "),
 ("Сбор не включён в платежи по декларации, бюджет и себестоимость. Сверьте условия.",
  "Если сбор применим, проверьте основание и сумму по каждой строке."),
 ("Вопросы по суммам ДТ закрыты. Технологический сбор проверяется отдельно.",
  "Проверьте применимость технологического сбора отдельно."),
 ("     terms27(q)+", """     terms27(q)+
     calendarBand71()+"""),
 ("     '<div class=\"statusline58\"><div>'+flag('yes','Арифметика сверена')+",
  """     (a.tech.length?'<div class="feeNote26">Технологический сбор не входит в эти три суммы. '+b58('seeTech26','Проверить сбор','text58')+'</div>':'')+
     '<div class="statusline58"><div>'+flag('yes','Суммы по строкам сверены')+"""),
 ("     summary264(a,q,r)+timing61(own)+extra+tech56(a,q)+budgetWithReserve264(a,r)+",
  """     extra+
     '<details class="fold264" id="dateGroup26"><summary>Даты расчёта и курс</summary><div>'+timing61(own)+summary264(a,q,r)+'</div></details>'+
     '<details class="fold264" id="rulesGroup26"><summary>Допущения расчёта</summary><div><p>'+
     (deducted?'Показана себестоимость с полным вычетом НДС. Право на вычет нужно подтвердить.':'НДС учтён в себестоимости без вычета.')+
     ' Таможенный сбор включён один раз за декларацию. Технологический сбор в три суммы не входит.</p>'+
      tech56(a,q)+budgetWithReserve264(a,r)+'</div></details>'+"""),
 ("b58('photo',ic('camera',20)+' По фото','secondary58')+'</div><div class=\"row58 quickList58\">'",
  """'<div class="findTools26">'+b58('findCode26',ic('search',18)+' Найти','primary58')+
      b58('photo',ic('camera',18)+' По фото','secondary58')+'</div></div>'+
      '<small class="photoNote26">По фото ищем текст этикетки. Код выберите по описанию товара.</small><div class="row58 quickList58">'"""),
 ("actionCard('regions','code','Ввоз и вывоз','Россия, Беларусь, Казахстан и перемещение внутри союза')",
  "actionCard('regions','code','Ограничения и запреты','Выберите товар и маршрут ввоза или вывоза в ЕАЭС')"),
 ("   function catalogOp58(k,b){",
  """   function catalogOp58(k,b){
    if(k==='findCode26'){
     const input=$d('lookup')
     if(!input)return true
     if(!input.value.trim()){focus58(input);$d('ann').textContent='Введите название или код товара';return true}
     updateLookup58(input,true)
     const first=$d('directory').querySelector('.match58')
     if(first&&first.dataset.code&&first.dataset.code===exactKey43(input.value))cardFor58(first.dataset.code)
     else focus58(first||$d('directory'),'center')
     return true
    }"""),
)

# The service reads approved public branches only. Keep the observation
# time, the accepted edition, and today's Moscow calendar date independent.
LABELS+=(
 ("     const why=z?'<p>Проверка источников · '+when(z.at)+' МСК. Попытка '+z.attempt+' из 4.</p>':''",
  """     const why=(z?'<p data-check-time29>'+ent(rounds29(z))+'</p>':'')+dailyInfo26(z)"""),
 ("    function extra(){\n     const s=h()","""    function dailyInfo26(z){
     if(!feedState27.web)return ''
     const day=msDay(),label=dateLabel(day),t=new Date(Date.now()+10800000).getUTCHours()
     const planned='<p class="schedule26">План GitHub · ежедневно в 06:00 МСК. Время запуска может сдвинуться.</p>'
     let note=''
     if(h().offline||feedState27.online===false)note='Сейчас доступна копия. Дождитесь подключения к сайту.'
     else if(!z||z.day<day)note=(t<6?'За '+label+' проверка запланирована на утро.':'За '+label+' нового отчёта пока нет. Проверьте ход запуска.')
     else if(z.day>day)note='Дата отчёта опережает часы устройства.'
     else if(z.status!=='published'&&z.status!=='unchanged')note='Ставки для расчёта остаются на '+dateLabel(official.date)+'. Справочники обновляются отдельно.'
     const s=h(),received=[]
     const names={exchange:'Курсы ЦБ',practice:'Решения ЕАЭС',acts:'Карточки актов ЕЭК',quotas:'Тарифные квоты',sugar:'Сведения по сахару'}
     for(const [key,title] of Object.entries(names)){
      const aux=s.aux?.[key],meta=aux?.meta,required=z?.layers?.[key]
      if(!required&&!meta)continue
      const valid=!!(required&&meta?.sha256===required.sha256&&meta?.asOf===z.day&&meta.asOf<=day&&!s.failures.includes(key))
      const copy=s.offline||feedState27.online===false||meta?.asOf!==day
      const state=valid?(copy?'Копия · ':'Получено · ')+dateLabel(meta.asOf):'Нужно сверить'
      received.push('<div><span>'+ent(title)+'</span><strong>'+ent(state)+'</strong></div>')
     }
     return '<div class="daily26">'+planned+(note?'<p role="note">'+ent(note)+'</p>':'')+
      (received.length?'<details><summary>Даты справочников</summary><div class="daily-list26">'+received.join('')+'</div><p>Откройте раздел «Для справки» ниже. Суммы в открытой поставке не меняются.</p></details>':'')+
      '<a href="./status.html" target="_blank" rel="noopener noreferrer" referrerpolicy="no-referrer">Проверить расписание и источники ↗</a></div>'
    }
    function extra(){
     const s=h()"""),
 ("Кнопка проверяет, появился ли на сайте новый выпуск. Инвойсы и ответы остаются на устройстве.",
  "Можно проверить новый выпуск на сайте. Инвойсы и ответы остаются на устройстве."),
)

LABELS+=(
 ("    go(Object.hasOwn(tabs58,tab)?tab:'invoice',false,false)",
  """    const shared27=linked27(tab)
    go(shared27?'product':Object.hasOwn(tabs58,tab)?tab:'invoice',false,false)"""),
 ("    if(tab==='quick'){\n     if(current)leave()",
  """    const jump27=linked27(tab)
    if(jump27){
     if(!document.querySelector('dialog:modal')&&!loading&&!ask&&!warning){
      if(current!=='product')go('product',false,false)
      ready.then(()=>openLink27(jump27)).catch(()=>{})
     }else{
      try{history.replaceState(history.state,'','#'+(current||'quick'))}catch{}
     }
     return
    }
    if(tab==='quick'){
     if(current)leave()"""),
 ("ready.then(()=>{if(inDesk()){bar();if(['mine','product'].includes(current))view58(false);",
  """ready.then(()=>{if(inDesk()){bar();if(['mine','product'].includes(current))view58(false);if(shared27)openLink27(shared27);"""),
)

LABELS+=(
 ("modal58('О данных',updatePanel27()+", "modal58('О данных',pageAdvice27()+updatePanel27()+"),
)

# Reuse the invoice wizard, local confirmation and calculation rules for text files.
LABELS+=(
 ("   if(!file&&!demo)return\n   if(own&&!confirm('Открыть другой инвойс?",
  "   if(!file&&!demo)return\n   if(!demo&&/\\.(?:csv|tsv)$/i.test(file.name)&&Desk58.inDesk())return Desk58.openDelimited27(file)\n   if(own&&!confirm('Открыть другой инвойс?"),
 ("""id="file53" aria-label="Выбрать инвойс XLSX" accept=".xlsx" """,
  """id="file53" aria-label="Выбрать инвойс XLSX, CSV или TSV" accept=".xlsx,.csv,.tsv" """),
 ("Перетащите один товарный инвойс XLSX.","Перетащите один инвойс в формате XLSX, CSV или TSV."),
 ("Загрузить инвойс из Excel","Загрузить инвойс из Excel, CSV или TSV"),
 ("   function pasteWindow58(text=''){",utility('invoice_text.js')+"   function pasteWindow58(text='',source27=''){"),
 ("    modal58('Вставить таблицу из Excel',\n     tiny58('Скопируйте заголовки",
  """    modal58(source27?'Проверить '+source27:'Вставить таблицу из Excel',
     (source27?tiny58('Сверьте названия и суммы с оригиналом. Если исправите таблицу, проверьте строки ещё раз.'):tiny58('Скопируйте заголовки"""),
 ("страны происхождения и коды ТН ВЭД.')+\n     '<label for=\"pasted58\"", "страны происхождения и коды ТН ВЭД.'))+\n     '<label for=\"pasted58\""),
 ("    const {rows}=office31().readList(new TextEncoder().encode(clean),'Данные.csv')","    const rows=delimitedRows27(clean)"),
 ("     $d('pasted').value=text\n     checkPaste58()",
  "     $d('pasted').value=text\n     foldRows27(source27)\n     checkPaste58()"),
 ("     const v=preview(doc,0,false,'Таблица из буфера обмена',external)",
  """     const from27=$d('pasted').dataset.source27
     const v=preview(doc,0,false,from27||'Таблица из буфера обмена',external)
     if(v.q.goods.length>500)throw Error('В одном расчёте до 500 товаров. Для разделения загрузите исходную книгу XLSX.')"""),
 ("v.notes.unshift('Скопированные значения. Сверьте видимые строки и итог с исходной книгой.')",
  "v.notes.unshift(from27?'Текстовая таблица. Сверьте строки и итог с оригиналом.':'Скопированные значения. Сверьте видимые строки и итог с исходной книгой.')"),
 ("Заменить текущий инвойс и расходы вставленной таблицей?","Заменить текущий инвойс и расходы проверенной таблицей?"),
 ("return {inDesk,recordRows58,print58,","return {inDesk,openDelimited27,recordRows58,print58,"),
)

LABELS+=(
 ("fail58(/^[А-ЯЁ]/.test(e.message)?e.message:'Таблицу не удалось прочитать. Проверьте разделители и строки.','pasted')",
  "textProblem27(e)"),
 ("""tiny58('До открытия инвойса текущая поставка остаётся без изменений. Если у файла есть скрытые строки или формулы, лучше загрузите исходный XLSX.'),'pasted')""",
  """tiny58(source27?'До открытия инвойса исходный расчёт не меняется.':'До открытия инвойса текущая поставка остаётся без изменений. Если у файла есть скрытые строки или формулы, лучше загрузите исходный XLSX.'),source27?'caption':'pasted')"""),
)

LABELS+=(
 ("title('Сверьте с инвойсом',own.file+' · лист «'+own.sheetName+'»')",
  """title('Сверьте с инвойсом',/^(?:CSV|TSV) · (?:UTF-8|Windows-1251)$/.test(own.file)||own.file==='Таблица из буфера обмена'?own.file:own.file+' · лист «'+own.sheetName+'»')"""),
)

# The text preview may split a validated list. This never replaces the open invoice.
LABELS+=(
 (r"""if(clean.length>1000000||clean.split('\n',515).length>513)throw Error('Объём текста слишком велик. Вставьте до 500 товаров или загрузите Excel.')""",
  r"""if(clean.length>1000000||clean.split('\n',5001).length>5000)throw Error('Сократите таблицу до 5 000 строк вместе с заголовком и итогом и до миллиона символов.')"""),
 ("""if(rows.length>502)throw Error('Допустимо не более 500 товаров.')""",
  """if(rows.length>5000)throw Error('Допустимо до 5 000 строк, включая заголовок и итог.')"""),
 ("""     if(!t?.ok)throw Error(t?.problem||'Не удалось найти инвойс. Проверьте столбцы и заголовки.')""",
  """     const large27=!t?.ok&&/500 товарных строк/u.test(t?.problem||'')&&rows.length>=502
     if(!t?.ok&&!large27)throw Error(t?.problem||'Не удалось найти инвойс. Проверьте столбцы и заголовки.')"""),
 ("""     const unknown=rows[0].filter((v,i)=>!Object.values(map).includes(i+1)&&rows.slice(1).some(row=>row[i]))
     if(unknown.length)throw Error('Не распознаны столбцы «'+unknown.join('», «').slice(0,128)+'». Загрузите файл Excel или используйте заголовки шаблона.')""",
  """     const unknown=rows[0].filter((v,i)=>!Object.values(map).includes(i+1)&&rows.slice(1).some(row=>row[i]))
     if(unknown.length)throw Error('Не распознаны столбцы «'+unknown.join('», «').slice(0,128)+'». Используйте заголовки шаблона или настройте столбцы в XLSX.')
     if(large27)return splitText27(bk,external,doc,rows,map,button,currentPaste)"""),
 ("""    if(!csv27||!warning||stampid!==csv27.stamp||current!=='invoice')return fail58('Повторно выберите файл инвойса.')""",
  """    if(k==='saveSplit27'&&textParts27.has($d('splitNote27'))){
     const saved=textParts27.get($d('splitNote27'))
     if(current!=='invoice'||stampid!==saved.stamp||loading||isRestoring58||ask)return fail58('Таблица изменилась. Проверьте её заново.')
     return splitSave27(saved)
    }
    if(!csv27||!warning||stampid!==csv27.stamp||current!=='invoice')return fail58('Повторно выберите файл инвойса.')"""),
 ("""      if(!note?.isConnected||csv27!==z||stampid!==z.stamp)return
      note.textContent=""",
  """      if(!note?.isConnected||!z||(csv27!==z&&textParts27.get(note)!==z)||stampid!==z.stamp)return
      note.textContent="""),
 ("""     if(!note?.isConnected||csv27!==z||stampid!==z.stamp)return
     dl('Импорт PRO · инвойс""",
  """     if(!note?.isConnected||!z||(csv27!==z&&textParts27.get(note)!==z)||stampid!==z.stamp)return
     dl('Импорт PRO · инвойс"""),
)

# A row number, a tariff code and a SKU are all valid searches.
LABELS+=(
 ('id="find53" maxlength="160" placeholder="Например, № 37, код или артикул"',
  'id="find53" maxlength="160" placeholder="№ или код" aria-label="Найти товар по номеру строки, коду или артикулу"'),
)

# Reuse the verified, in-browser EAEU collection. The direct product shortcut
# selects the most recent local *collection*, never an invoice or tariff date.
# Ordinary invoice and historical audit openings keep their own date selection.
PRACTICE_VIEW=(
 ("Срок действия решения уточните по оригиналу.",
  "Орган, дату и срок действия решения проверьте в оригинале. Пример не подтверждает ставку."),
 ("Решения приведены для сопоставления признаков. Срок и применимость проверьте по оригиналу.",
  "Примеры не подтверждают ставку. Даты в сборнике относятся к записи. Орган, дату, срок действия и применимость решения проверьте по оригиналу."),
 ("""link(official.nt19.index,'Единый перечень ЕЭК')+'</details>'+
     '<details class="roll58"><summary>Примеры """,
  """link(official.nt19.index,'Единый перечень ЕЭК')+'</details>'+
     (!saved&&d.items[c]?b58('v271practice29','Решения таможни ЕАЭС','secondary58','data-code="'+ent(c)+'" data-n="'+ent(c)+'"'):'')+
     '<details class="roll58"><summary>Примеры """),
 ("""     if(['v271all','v271code','v271invoice','v271line','v271docs','v271review'].includes(k))return start(k,b)""",
  """     if(k==='v271practice29'&&b.dataset.n===b.dataset.code&&valid(b.dataset.code))return start('v271code',b)
     if(['v271all','v271code','v271invoice','v271line','v271docs','v271review'].includes(k))return start(k,b)"""),
 ("""     clear();view=s;render(s,s.open?'card':innerWidth>=800?'search':'')""",
  """     clear();view=s;render(s,s.open?'card':innerWidth>=800?'search':'')
     if(k==='v271code'&&b.dataset.w58==='v271practice29'&&code&&current(s)&&guard(s)){
      if(rowAt(s,code)?.k!==code)return notice(s,'Не удалось открыть примеры. Сверьте код в справочнике ЕАЭС.')
      return Atlas272.act(s,'v271rulings',b)
     }"""),
 ("""      if(!d)return
      clearTimeout(d.timer)
      const pane=root();if(pane)pane.remove()""",
  """      if(!d)return
      if(returning&&d.card29)return close58()
      clearTimeout(d.timer)
      const pane=root();if(pane)pane.remove()"""),
 ("""action('resume',draw('back')+' К сверке','text58','id="a272Back"')""",
  """action('resume',draw('back')+(d.card29?' К товару':' К сверке'),'text58','id="a272Back"')"""),
 ("""      s.desk272=d
      const host=id('body')""",
  """      d.card29=mode==='cases'&&!s.invoice&&trigger?.dataset.w58==='v271practice29'&&r?.k===trigger.dataset.code
      s.desk272=d
      const host=id('body')"""),
 ("""       d.cases.date=d.edition;d.actsView.date=d.edition""",
  """       d.cases.date=d.card29?bank.days.at(-1):d.edition;d.actsView.date=d.edition"""),
 ("""action('resume','К сверке','text58','id="a272Back"')""","""action('resume',d.card29?'К товару':'К сверке','text58','id="a272Back"')"""),
 ("""action('resume','Вернуться к сверке','primary58','id="a272Back"')""","""action('resume',d.card29?'Вернуться к товару':'Вернуться к сверке','primary58','id="a272Back"')"""),
 ("""       s=['Фильтры',dateLabel(m.date),m.who?alt[m.who]:''""",
  """       s=['Выборка',dateLabel(m.date),m.who?alt[m.who]:''"""),
 ("""      let header=statusBar(d,title,filtered.length)""",
  """      const own29=d.card29&&d.row?.k===k&&bycode
      const again29=root().querySelector('#a272Form .a-choices')
      if(again29&&d.row){
       const idle31=m.filter==='all'&&!m.who
       again29.style.display=own29&&idle31?'none':''
       const all31=again29.querySelector('[data-w58="v271areset"]')
       if(all31)all31.style.display=idle31&&!m.q.trim()?'none':''
      }
      let header=filtered.length||!own29?statusBar(d,title,filtered.length):''
      if(k===former29)header+=cableHint29()"""),
 ("""      if(!held&&bycode&&k.length===10&&filtered.length&&d.s.db.items[k])header+=candidateInfo(d,k)""",
  """      if(!held&&!own29&&bycode&&k!==former29&&k.length===10&&filtered.length&&d.s.db.items[k])header+=candidateInfo(d,k)"""),
 ("""        (bycode&&k.length===10&&d.s.db.items[k]?targetButton(d,k):'')""",
  """        (!own29&&bycode&&k!==former29&&k.length===10&&d.s.db.items[k]?targetButton(d,k):'')"""),
 ("""     function caseResults(d){""",
  """     const former29='8544700000'
     const cableNote29='Прежний код 8544 70 000 0. Для ввоза с 27.12.2026 проверьте конструкцию кабеля и новый код.'
     const cableAct29='https://docs.eaeunion.org/documents/463/11033/'
     const cableHint29=()=>'<p class="a-flag a-warn" data-cable29>'+ent(cableNote29)+' '+anchor(cableAct29,'Решение ЕЭК № 150')+'</p>'
     function caseResults(d){"""),
 ("""       const warning=conflict.length?'<p class="a-flag a-warn">То же описание""",
  """       const caution29=code===former29&&k!==former29?cableHint29():''
       const warning=conflict.length?'<p class="a-flag a-warn">То же описание"""),
 ("""        '<details class="a-more"><summary><span>'+highlight(name,terms,true)+'</span><span class="a-indicate"><span>Подробнее</span>'+draw('down')+'</span></summary>'+""",
  """        caution29+'<details class="a-more a-case31"><summary><span class="a-short31">'+highlight(name,terms,true)+'</span><span class="a-indicate"><span class="a-short31">Подробнее</span><span class="a-less31">Свернуть описание</span>'+draw('down')+'</span></summary>'+"""),
 ("""        dataLinks('1999',raw,m.date,ref)+(k===code?'':targetButton(d,code))""",
  """        dataLinks('1999',raw,m.date,ref)+(k===code||code===former29?'':targetButton(d,code))"""),
 ("""       book.push([held?'Отложенные коды':'Решения ЕАЭС',rows,held?[24,27,34,46,16,50]:[19,23,84,54,30,44,17,23,21,21,47]])""",
  """       const cols29=held?[24,27,34,46,16,50]:[19,23,84,54,30,44,17,23,21,21,47]
       if(!held&&rows.some(row=>row[0]===former29)){
        guide.push(['Проверить код',cableNote29],['Решение ЕЭК № 150',cableAct29])
        rows[0].push('Что проверить')
        for(let i=1;i<rows.length;i++)rows[i].push(rows[i][0]===former29?cableNote29+' Решение ЕЭК № 150.':'')
        cols29.push(56)
       }
       book.push([held?'Отложенные коды':'Решения ЕАЭС',rows,cols29])
       if(short)book.push(['Полные описания',all31,[46,20,13,108,17]])"""),
 ("""select('At','Дата сборника',time,m.date)""","""select('At','Выборка на дату',time,m.date)"""),
 ("""<div class="a-hint">Здесь собраны предварительные решения таможни. Страна в сборнике и происхождение товара могут различаться.</div>""",
  """<div class="a-hint" id="collection29">'+collectionHint29(d,m.date)+'</div>"""),
 ("""     function caseForm(d){""",
  """     // A date requested in the API can differ from both the registry update and a legal act.
     function practiceStamp29(d,at){
      const src=feedState27.cloud,log=src.log
      if(!log||src.reading||d.db!==src.aux.practice?.data||log.day!==at||
         src.aux.practice?.meta?.asOf!==at||log.steps.practice?.state!=='ok'||
         src.trace?.meta?.sha256!==log.trace?.sha256||log.head!==d.s.at||
         src.failures.includes('practice')||at>today())return ''
      try{
       const meta=JSON.parse(document.getElementById('iproSourceReceipt').textContent)
       const updated=meta?.reserve?.nsiTime?.updated
       const route=feedState27.web?'ipro-display/1':'ipro-frozen/1'
       if(meta.format!==route||meta.day!==at||meta.edition!==log.head||meta.at!==log.at||
          meta.outcome!==log.status||document.documentElement.dataset.iprEdition!=='valid'||
          typeof updated!=='string'||!/^\\d{4}-\\d\\d-\\d\\d$/.test(updated)||updated>at)return ''
       return new Date(updated+'T00:00:00Z').toISOString().slice(0,10)===updated?updated:''
      }catch{return ''}
     }
     function collectionHint29(d,at){
      const updated=practiceStamp29(d,at)
      return (updated?'Общий сборник ЕАЭС обновлён '+dateLabel(updated)+'. ':'')+'Страна в сборнике и происхождение товара могут различаться.'
     }
     function caseForm(d){"""),
 ("""      const valid=source.records,trash=source.quarantine,k=compact(m.q)""",
  """      root().querySelector('#collection29').textContent=collectionHint29(d,m.date)
      const valid=source.records,trash=source.quarantine,k=compact(m.q)"""),
 ("""       const source=d.db.editions[at]
       guide.push(['Сборник ЕАЭС',portal('1999')]""",
  """       const source=d.db.editions[at]
       const stamp29=practiceStamp29(d,at)
       if(stamp29)guide.push(['Обновление сборника',dateLabel(stamp29)])
       guide.push(['Сборник ЕАЭС',portal('1999')]"""),
)
LABELS+=PRACTICE_VIEW

def practice_text():
    f=Path(__file__).with_name("practice_excel.js")
    require(not f.is_symlink() and f.is_file() and 1000<f.stat().st_size<23000,'Не удалось открыть модуль выгрузки')
    s=f.read_text('utf-8')
    require('</script' not in s.lower() and '\x00' not in s,'Повреждён модуль выгрузки')
    return s
PRACTICE_FULL=(
 ("""     function workbook(d){
      if(!d.flat.length||!live(d)||!guard(d.s))return""",
  practice_text()+"""     function workbook(d){
      if(!d.flat.length||!live(d)||!guard(d.s))return
      if(d.saving31?.btn===find('Xls')){d.saving31.cancel();return}"""),
 ("""      const bytes=office31().workbook(book,'xlsx')
      if(live(d)&&guard(s)){""",
  """      if(mode==='cases'&&book.some(x=>x[0]==='Полные описания')){
       const btn=find('Xls'),stamp=Feed27.live.cloud.log?.at,issued=today()
       if(!btn||!btn.isConnected)return
       const label=btn.innerHTML,caption=btn.title,q31=find('Find')?.value
       const chosen=()=>live(d)&&d.mode===mode&&d.flat===list&&d.cases.date===at&&btn.isConnected&&btn===find('Xls')
       const active=()=>chosen()&&q31===find('Find')?.value&&d.saving31===control&&inScope(s)&&stamp===Feed27.live.cloud.log?.at&&issued===today()
       function stop(){
        if(btn.isConnected){
         btn.innerHTML=label;btn.title=caption;btn.removeAttribute('aria-label')
        }
        if(d.saving31===control)d.saving31=null
       }
       let stage=0
       const control={btn,stop,cancel:()=>{stop();tell('Сохранение отменено.')}}
       d.saving31=control
       btn.textContent='Отменить';btn.title='Отменить создание Excel'
       btn.setAttribute('aria-label',btn.title)
       tell('Готовим Excel с полными описаниями…')
       return caseWorkbook31(book,active,v=>{
         if(active()&&v>=stage+25&&v<100){stage=25*Math.floor(v/25);tell('Готовим Excel с полными описаниями · '+stage+' %')}
        })
        .then(file=>{
         if(!active())throw Error('Выборка изменилась')
         dl(nm+' · '+list.length+' · '+at+'.xlsx',file,excelMime)
         tell('Excel · '+count(list.length)+'. Текст целиком на листе «Полные описания».')
        }).catch(()=>{
         if(d.saving31===control&&chosen())tell(active()?'Не удалось сохранить книгу. Уточните выборку и попробуйте ещё раз.':'Данные изменились. Проверьте выборку и повторите.')
        }).finally(()=>{if(d.saving31===control)stop()})
      }
      const bytes=office31().workbook(book,'xlsx')
      if(live(d)&&guard(s)){"""),
 ("""       if(short)guide.push(['Описание','Для большой выборки даны первые 250 знаков. Уточните отбор до 1 200 записей для полного описания в Excel.'])""",
  """       const all31=[['ID записи','Код ТН ВЭД','Часть','Описание товара','Формат']]
       if(short)guide.push(['Описание','Первые 250 знаков показаны в списке. На листе «Полные описания» найдите тот же ID записи и прочтите части по порядку. Их можно соединить без разделителя. Текст с пометкой JSON записан в двойных кавычках.'])"""),
 ("""        const name=short&&pair[0].length>250?Array.from(pair[0]).slice(0,250).join('')+'…':pair[0]""",
  """        let name=pair[0]
        if(short&&name.length>250){
          let idx=0
          for(let k=0;k<250&&idx<name.length;k++)idx+=name.codePointAt(idx)>65535?2:1
          if(idx<name.length)name=name.slice(0,idx)+'…'
        }
        if(short){
          const plain=pair[0],safe=office31().safeCell
          let start=0,part=0
          do{
            let end=Math.min(start+900,plain.length)
            if(end<plain.length){
              const pos=plain.lastIndexOf(' ',end)
              if(pos>start+650)end=pos
              if(plain.charCodeAt(end)>=0xdc00&&plain.charCodeAt(end)<=0xdfff)end--
            }
            const word=plain.slice(start,end),asJSON=safe(word)!==word.trim()
            const text=asJSON?JSON.stringify(word):word
            if(safe(text)!==text.trim()||text.length>2900||end<=start)throw Error('Не удалось сохранить полный текст. Уточните отбор.')
            all31.push([ref,code,++part,text,asJSON?'JSON':''])
            start=end
          }while(start<plain.length)
        }"""),
)
PRACTICE_VIEW+=PRACTICE_FULL
LABELS+=PRACTICE_FULL

PRACTICE_NUDGE=(
 ("""     function renderDesk(d,where=''){
      if(!live(d))return
      clearTimeout(d.timer)""",
  """     function renderDesk(d,where=''){
      if(!live(d))return
      if(d.saving31)d.saving31.stop()
      clearTimeout(d.timer)"""),
 ("""       '<div class="a-choices">'+(d.row?cmd('again',ent(fmt58(d.row.k))):chips('Попробуйте',['Смартфон','Пылесос','Подшипник']))+cmd('reset','Сбросить')+'</div>'""",
  """       '<div class="a-choices">'+(d.row?cmd('again','Вернуть код товара','title="Найти '+ent(fmt58(d.row.k))+'"'):chips('Попробуйте',['Смартфон','Пылесос','Подшипник']))+cmd('reset','Все записи')+'</div>'"""),
 ("""search(m.q,'Код или товар в решениях таможни','Пылесос, 8508 или 8508 11 000 0')""",
  """search(m.q,'Код или товар в решениях таможни','8508 или пылесос')"""),
 ("""search(m.q,'Код или название','2010, 06014, НДС или FCA')""",
  """search(m.q,'Код или название','2010, НДС или FCA')"""),
 ("""search(m.q,'Код, товар, номер решения или дата','Бикс, 7326 или № 130')""",
  """search(m.q,'Код, товар, номер решения или дата','7326 или № 130')"""),
 ("""search(d.map.q,'Для какого товара сравнить страны?','Например, смартфон или 8517 13 000 0')""",
  """search(d.map.q,'Для какого товара сравнить страны?','8517 или смартфон')"""),
 ("""search(m.q,'Страна происхождения','Например, Китай или CN')""",
  """search(m.q,'Страна происхождения','Китай или CN')"""),
 ("""'<div class="a-filters a-changes-form">'+
         search(m.q,'Код, товар или артикул','Например, 8508 или пылесос')""",
  """'<div class="a-filters a-changes-form">'+
         search(m.q,'Код, товар или артикул','8508 или пылесос')"""),
 ("""'<div class="a-filters a-survey-form">'+
        search(m.q,'Код, товар или артикул','Например, 8508 или пылесос')""",
  """'<div class="a-filters a-survey-form">'+
        search(m.q,'Код, товар или артикул','8508 или пылесос')"""),

 ("""select('Filter','Отбор по перечню',topics.map(([k,label])=>[k,label+' · '+num(items.filter(o=>o.tags[k]).length)]),m.filter)+select('At','Проверить даты на',""",
  """select('Filter','Показать',topics.map(([k,label])=>[k,(k==='all'?'Все':label)+' · '+num(items.filter(o=>o.tags[k]).length)]),m.filter)+select('At','На дату',"""),
 ("""(d.row?cmd('again',ent(fmt58(d.row.k))):chips('Попробуйте',['Бикс','Мясорубки','№ 159']))+cmd('reset','Сбросить')""",
  """(d.row?cmd('again','Вернуть код товара','title="Найти '+ent(fmt58(d.row.k))+'"'):chips('Попробуйте',['Бикс','Мясорубки','№ 159']))+cmd('reset','Все решения')"""),

 ("""       case 'clearfilters':d.expanded[d.mode]=false
       case 'reset':""",
  """       case 'clearfilters':
        d.expanded[d.mode]=false
        if(d.mode==='cases'||d.mode==='defs'||d.mode==='map'){
         const keep=model.q
         if(d.mode==='cases')d.cases={...initialCases(s,null),q:keep,date:model.date}
         else if(d.mode==='defs')d.defs={...initialDefs(),q:keep}
         else d.map={...initialMap(),q:keep}
         return show(d,'Find')
        }
       case 'reset':"""),
 ("""      const el=find('Options')?.querySelector('span')
      if(!el)return""",
  """      const el=find('Options')?.querySelector('span')
      if(!el)return
      const clear31=root().querySelector('#a272User .a-clear-filters')
      if(clear31){
       const x=d[d.mode]
       const used=d.mode==='defs'?x.source||x.scope!=='ru':d.mode==='cases'?x.who||x.filter!=='all':x.filter!=='all'
       clear31.style.display=used?'':'none'
      }"""),
 ("""       const v=d.actsView,query=parseQuery(v.q)""",
  """       const v=d.actsView,query=parseQuery(v.q)
       const again31=root().querySelector('.a-acts-home [data-w58="v271aagain"]')
       if(again31)again31.style.display=v.filter==='all'&&compact(v.q)===d.row?.k?'none':''
       const clear31=root().querySelector('.a-acts-home [data-w58="v271areset"]')
       if(clear31)clear31.style.display=v.filter==='all'&&!v.q.trim()?'none':''"""),
)
PRACTICE_VIEW+=PRACTICE_NUDGE
LABELS+=PRACTICE_NUDGE

# Keep the payment policy label together in a narrow result card.
BASIS_LABEL31=(("return '<div class=\"policy27\"><span><b>Расходы '+ent(who||'требуют проверки')+'</b> · '+\n      (q.deduct==='Полностью'?'НДС к вычету':'НДС в себестоимости')+'</span>'+\n      b58('editBasis27',ic('edit',16)+'<span class=\"v271hidemob\">Распределение и НДС</span>','text58','aria-label=\"Распределение и НДС. Изменить способ распределения расходов и вычет НДС\"')+'</div>'",
"return '<div class=\"policy27\"><span><b>Расходы '+ent(who||'требуют проверки')+'</b><span class=\"divider31\"> · </span><span class=\"vat31\">'+\n      (q.deduct==='Полностью'?'НДС к вычету':'НДС в себестоимости')+'</span></span>'+\n      b58('editBasis27',ic('edit',16)+'<span class=\"change31\">Изменить</span>','text58','aria-label=\"Изменить распределение расходов и вычет НДС\"')+'</div>'"),
("row[2]=(h?h+'. ':'')+fxDay61(own.q.date)+'. Ставки по дате ДТ. Одна декларация.'",
"const day31=today()\n    const valid31=official.date===day31&&own.q.date===day31&&Desk58.verifiedDay22()\n    const label31=official.date>day31?'Проверьте дату устройства.':\n      valid31?'Источники сверены на дату ДТ.':'На '+dateLabel(day31)+' не подтверждена.'\n    const stop=DayRates34.guard(source.q)||Editions27.block(source.q)\n    if(!source.a.r){\n     row[2]=(h?h+'. ':'')+fxDay61(source.q.date)+'. '+(stop||'Уточните условия ввоза.')+' Вопросы по инвойсу. Суммы платежей не рассчитаны.'\n     return\n    }\n    if(stop||stage!==3||!active||active!==source||source.q.date!==today()&&own.dateOk264!==today())throw Error('Подтвердите дату расчёта заново.')\n    row[2]='Ставки на '+dateLabel(official.date)+'. '+label31+' '+(h?h+'. ':'')+fxDay61(own.q.date)+'. Одна декларация. Расчёт справочный, окончательное решение за декларантом.'"),
("paintDone,entry,steps,bill:bill58,holdDisplay272,holdCard272,",
 "paintDone,entry,steps,bill:bill58,verifiedDay22,holdDisplay272,holdCard272,"),)
LABELS+=BASIS_LABEL31

# Reversible task finder and the manual path. Public versioned fields stay untouched.
TASKS32=(
 ("""     returnFull19()
     returnLink58()
     window.scrollTo(0,0)""",
  """     returnFull19()
     returnLink58()
     window.scrollTo(0,0)
     const formTitle=document.querySelector('#head8 h1')
     if(formTitle){
      formTitle.tabIndex=-1
      formTitle.focus({preventScroll:true})
     }"""),
 (r"""   function more58(){
    const part=(first,last,label)=>'<section class="stack58 moreArea58"><h2>'+label+'</h2><div class="moregrid58">'+extras58.slice(first,last).map(a=>actionCard(...a)).join('')+'</div></section>'
    return title58('Ещё','Инструменты для отдельных задач.',b58('commands',ic('search',18)+' Найти действие','secondary58'))+part(0,6,'Расчёты и файлы')+part(6,8,'Настройки')+part(8,11,'Как пользоваться')
   }
   function actions58(q=''){
    const main=Object.entries(tabs58).filter(([id])=>id!=='issues'||hasQuestions()).map(([id,t])=>['goto'+id,tabIcon[id],t,{invoice:'Загрузить инвойс Excel или продолжить',product:'Справочник ТН ВЭД',issues:'Уточнить данные',mine:'История, шаблоны, цены и расчёты',more:'Инструменты и помощь'}[id]])
    let arr=[...main,...extras58,['compareCodes','compare','Сравнить коды или страны','Разница в платежах по ДТ'],['photo','camera','По фото','Распознать текст с этикетки'],['myStars','star','Частые товары','Изменения ставок'],['tree','folder','Все группы','Дерево ТН ВЭД по разделам'],['myPresets','settings','Шаблоны поставщиков','Применить условия к инвойсу'],['myPrices','history','Минимальные цены','Свой ориентир по коду и стране']]
    const clean=t=>t.toLocaleLowerCase('ru').replace(/ё/g,'е')
    if(q.trim())arr=arr.filter(r=>clean(q.trim()).split(/\s+/).every(t=>clean(r.slice(2).join(' ')).includes(t)))
    return arr.map(([k,p,t,d])=>actionCard(k,p,t,d)).join('')||tiny58('Попробуйте «курсы», «авто» или «код».')
   }
   function commands58(){
    modal58('Поиск действий',field58('cmd','Какую задачу открыть?','','type="search" placeholder="Например, курсы" maxlength="60"')+
     tiny58('Стрелки ↑ ↓ выбирают действие. Enter открывает его. Esc очищает поиск, затем закрывает окно.')+'<div id="actions58" class="stack58">'+actions58()+'</div>','cmd')
   }
   listen(dialog,'input',e=>{if(e.target.id==='cmd58')$d('actions').innerHTML=actions58(e.target.value)})
   listen(dialog,'keydown',e=>{
    if(!$d('actions')||e.isComposing)return
    const list=[$d('cmd'),...$d('actions').querySelectorAll('button')]
    if(e.key==='Escape'&&list[0].value){e.preventDefault();e.stopPropagation();list[0].value='';$d('actions').innerHTML=actions58();focus58(list[0]);return}
    if(e.key==='Enter'&&e.target===list[0]){e.preventDefault();list[1]?.click()}
    if(['ArrowDown','ArrowUp'].includes(e.key)){
     e.preventDefault();const n=list.indexOf(e.target)
     focus58(list[Math.max(0,Math.min(list.length-1,n+(e.key==='ArrowDown'?1:-1)))])
    }
   })
""",utility('tasks.js')),
 ("""     '<div class="examples58">'+button('template',ic('download',18)+' Шаблон Excel','link')+'<i></i>'+button('demo',ic('play',19)+' Пример на 100 товаров','link')+'<i></i>'+b58('v271all',ic('compare',19)+' Сверить код ТН ВЭД',""","""     '<div class="examples58">'+button('template',ic('download',18)+' Шаблон Excel','link')+'<i></i>'+button('demo',ic('play',19)+' Пример на 100 товаров','link')+'<i></i>'+b58('alone32',ic('edit',18)+' Без файла','text58 alt32','aria-label="Расчёт без файла"')+'<i></i>'+b58('v271all',ic('compare',19)+' Сверить код ТН ВЭД',"""),
 ("""    if(k.startsWith('goto')){go(k.slice(4));return}""","""    if(k==='alone32'){tasks32.alternate();return}
    if(k==='lookup32'){
     const digits=b.dataset.digits||''
     if(!/^[0-9]{2,10}$/.test(digits))return
     go('product')
     changeQuery58(digits,true)
     return
    }
    if(k==='gotomine'&&b.closest('#actions58,#toolHits32'))mineTab58='history'
    if(k.startsWith('goto')){go(k.slice(4));return}"""),
)
LABELS+=TASKS32

# The split-cost explanation belongs to the amounts panel. The original
# switch handles both initial rendering and cancellation of edits.
LABELS+=(
 ("""    right.insertAdjacentHTML('beforeend','<p class="small58">До границы ЕАЭС — перевозка""",
  """    get('amounts').insertAdjacentHTML('beforeend','<p class="small58">До границы ЕАЭС — перевозка"""),
 ("""К цене товаров ничего не прибавим. Если доставка уже в инвойсе, проверьте, нужно ли выделить расходы после границы в полной поставке.""",
  """К цене ничего не добавим. Если доставка в цене, сверьте расходы после границы ЕАЭС."""),
)
