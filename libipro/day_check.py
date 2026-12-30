"""Apply the settlement date and evidence checks also in the tariff lookup."""

DISPLAY = (
    (r"""   function dayDialog27(c='',o='',cv='',dt=official.date){""",
     r"""   function stopDay57(dt){
    if(!date18(dt)||!date18(today()))return 'Проверьте дату расчёта.'
    if(dt>today())return 'Дата '+dateLabel(dt)+' ещё не наступила. Расчёт закрыт.'
    if(dt!==official.date)return 'Для '+dateLabel(dt)+' нет выбранной базы ставок и курсов. Расчёт закрыт.'
    if(integrity17!=='проверен')return 'Сначала проверьте целостность базы.'
    const reason=DayRates34.reason(dt)||Editions27.block({date:dt})
    if(reason)return reason
    const bank=DayRates34.bank(dt)
    return bank&&date18(bank.effective)&&bank.effective<=dt?'':'Курс ЦБ на выбранную дату не подтверждён.'
   }
   function clearDay57(){
    const desk=$('dayDesk27')
    if(!desk||!dialog.open)return
    const field=$d('dayDate27')
    if(field)field.max=today()
    const old=docDisplay27
    if(!old||old.stamp57===stampDay57(old.dt))return
    docDisplay27=''
    $d('dayOut27').innerHTML=note58('Дата или проверка базы изменилась. Проверьте ставку ещё раз.','caution')
   }
   function stampDay57(dt){
    return JSON.stringify([today(),Feed27.active(),official.date,stopDay57(dt)])
   }
   document.addEventListener('ipro:roll-day',clearDay57)
   Feed27.on(()=>queueMicrotask(clearDay57))
   function sameDay57(a){
    return a.c===$d('dayCode27').value.replace(/\s+/g,'')&&a.dt===$d('dayDate27').value&&
     a.o===$d('dayPlace27').value&&a.raw===$d('dayMoney27').value.trim().replace(/[\u00a0\u202f ]/g,'').replace(',','.')
   }
   function showDay57(box){
    if(!box.isConnected)return
    box.scrollIntoView({block:'nearest',inline:'nearest'})
   }
   function dayDialog27(c='',o='',cv='',dt=today()){
    docDisplay27=''"""),
    (r"""      field58('dayDate27','Дата регистрации ДТ',dt,'type="date" min="2000-01-01" max="2099-12-31"')+""",
     r"""      field58('dayDate27','Дата регистрации ДТ',dt,'type="date" min="2000-01-01" max="'+today()+'"',' ')+"""),
    (r"""    listen($('dayDesk27'),'input',()=>{$d('dayOut27').replaceChildren();docDisplay27=''})""",
     r"""    const field=$d('dayDate27'),box=$d('dayOut27')
    const syncDate=()=>{
     const node=field.parentElement.querySelector('small')
     if(!node)return
     const d=field.value
     node.hidden=!date18(d)||Intl.DateTimeFormat().formatToParts(new Date(2026,11,21)).find(x=>x.type!=='literal')?.type==='day'
     node.textContent=node.hidden?'':new Date(d+'T12:00:00Z').toLocaleDateString('ru-RU',{day:'numeric',month:'long',year:'numeric',timeZone:'UTC'})
    }
    const clear=()=>{
     syncDate()
     if(docDisplay27&&sameDay57(docDisplay27))return
     box.replaceChildren();docDisplay27=''
    }
    syncDate()
    listen($('dayDesk27'),'input',clear)
    listen($('dayDesk27'),'change',clear)"""),
    (r"""    const found=d.items[c],p={...item(),origin:o,code:c},isNow=official.date===dt,isFuture=dt>today(),available=Feed27.dates().filter(x=>x.asOf===dt)""",
     r"""    const found=d.items[c],p={...item(),origin:o,code:c},available=Feed27.dates().filter(x=>x.asOf===dt)"""),
    (r"""    const effective=isNow?tariff({...p,duty:'',formula:''},{...base(),date:dt}):r?.value""",
     r"""    const closed57=stopDay57(dt)||(dt!==d.asOf?'На эту дату нет проверенной редакции.':'')
    if(closed57){
     const versions=dt<=today()&&dt!==official.date?available:[]
     const choose=versions.length===1?b58('useDay27','Выбрать базу на '+dateLabel(dt),'secondary58','data-id="'+versions[0].id+'"'):
       b58('data',versions.length>1?'Сравнить редакции':'Доступные редакции','secondary58')
     docDisplay27={c,o,raw,dt,key:Feed27.active(),stamp57:stampDay57(dt)}
     out.innerHTML=note58(ent(closed57),'caution')+
      '<div class="row58">'+choose+b58('history27','История ставки','text58','data-code="'+c+'"')+'</div>'
     showDay57(out)
     return
    }
    const effective=tariff({...p,duty:'',formula:''},{...base(),date:dt})
    if(!r||!effective)return fail58('Ставка на выбранную дату требует проверки. Расчёт закрыт.','dayCode27')"""),
    (r"""    if(!isNow)issues.push(available.length?'Выберите нужную редакцию. Пересчёт по датам другой редакции исключён.':'Не хватает полной редакции и проверенного курса на этот день. Общая сумма закрыта.')
    if(!effective)issues.push('Для этого дня ставка не проверена. Базовую колонку нельзя переносить на другую дату.')
    const status=isNow?(isFuture?'Запланированная дата':'На дату выбранной редакции'):isFuture?'Прогноз по опубликованным периодам':'История ставок'""",
     r"""    const status=(dt<today()?'Архив · ':'Ставка на ')+dateLabel(dt)"""),
    (r"""     layer=noteLedger('Только компонент ЕТТ',money(duty))+tiny58('Таможенная стоимость × '+ent(r.value)+'. Применимость иных мер и льгот не установлена.')""",
     r"""     layer=noteLedger('Пошлина по ЕТТ',money(duty))+tiny58('Таможенная стоимость × '+ent(r.value)+'. Другие меры и льготы проверьте отдельно.')"""),
    (r"""    const action=isNow&&!isFuture?b58('singleDay27','Рассчитать платежи','primary58'):
     available.length===1?b58('useDay27','Выбрать базу на '+dateLabel(dt),'secondary58','data-id="'+available[0].id+'"'):b58('data','Доступные редакции','secondary58')
    docDisplay27={c,o,raw,dt,key:Feed27.active()}""",
     r"""    const action=b58('singleDay27','Рассчитать платежи','primary58')
    docDisplay27={c,o,raw,dt,key:Feed27.active(),stamp57:stampDay57(dt)}"""),
    (r"""    out.innerHTML='<div class="subcard58"><b>'+ent(status)+'</b>'+noteLedger(fmt58(c)+' · '+o,effective||'Не проверено')+layer+""",
     r"""    out.innerHTML='<div class="subcard58"><b>'+ent(status)+'</b>'+noteLedger(fmt58(c)+' · '+o,effective||'Не проверено')+layer+tiny58('Курс ЦБ от '+dateLabel(DayRates34.bank(dt).effective)+'. Расчёт справочный, окончательное решение за декларантом.')+"""),
    (r"""      if(!a||a.key!==Feed27.active()||official.date!==a.dt||a.dt>today())throw Error('Выберите действующую редакцию и проверьте дату ещё раз.')""",
     r"""      if(!a||a.key!==Feed27.active()||a.stamp57!==stampDay57(a.dt)||stopDay57(a.dt)||!sameDay57(a))throw Error('Выберите действующую редакцию и проверьте дату ещё раз.')"""),
    (r"""   if(official.date>today())throw Error('Дата базы ещё не наступила. Для прогноза используйте «Расчёт на дату».')
""",
     r"""   if(official.date>today())throw Error('Дата базы ещё не наступила. Выберите сегодняшнюю или прошедшую дату.')
"""),
    (r"""    if(future){message.textContent='Дата базы ещё не наступила. Для прогноза используйте «Расчёт на дату». Текущая редакция сохранена.';btn.textContent=own?'Создать копию на дату':'Выбрать редакцию';return}
""",
     r"""    if(future){message.textContent='Дата базы ещё не наступила. Выберите сегодняшнюю или прошедшую дату. Текущая редакция сохранена.';btn.textContent=own?'Создать копию на дату':'Выбрать редакцию';return}
"""),
    (r"""    if(key&&selected.asOf>today())throw Error('Дата базы ещё не наступила. Для прогноза используйте «Расчёт на дату».')
""",
     r"""    if(key&&selected.asOf>today())throw Error('Дата базы ещё не наступила. Выберите сегодняшнюю или прошедшую дату.')
"""),
    (r"""     b58('data','Выбрать редакцию','text58')+'</div><div id="dayOut2758" class="stack58" aria-live="polite"></div></div>',digits?'dayMoney27':'dayCode27')""",
     r"""     '</div><div id="dayOut2758" class="stack58" aria-live="polite"></div></div>',digits?'dayMoney27':'dayCode27')"""),
    (r"""      '<div class="row58">'+action+b58('history27','История ставки','text58','data-code="'+c+'"')+'</div>'""",
     r"""      '<div class="row58">'+action+b58('history27','История ставки','text58','data-code="'+c+'"')+'</div>'
    showDay57(out)"""),
)
