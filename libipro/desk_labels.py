"""Input dates belong to each comparison. Revalidate before transferring a side."""

PAIR = r"""   let variantPair58=null
   function pairStop42(d){
    return draftConflict27||DayRates34.reason(d)||Editions27.block({date:d,pin27:edition17})||''
   }
   function pairStamp42(){
    const day=$d('pairDate')?.value
    if(!day)return ''
    return JSON.stringify([today(),day,edition17,integrity17,pairStop42(day),DayRates34.pick(day),
     ...['CodeA','CodeB','OriginA','OriginB','Value'].map(k=>$d('pair'+k)?.value)])
   }
   function pairDay42(){
    const panel=$d('pairDay'),date=$d('pairDate')
    if(!panel||!date)return
    const d=date.value,t=today(),db=official.date,hold=pairStop42(d)
    const archive=db<t&&!pairStop42(db)
    if(date.max!==t)date.max=t
    const submit=dialog.querySelector('[data-w58="checkPair"]')
    // A change on blur can arrive between pointerdown and click in WebKit.
    // Replacing even the same text node cancels that click.
    const label=hold?'Сверить данные':d<t?'Сравнить на '+dateLabel(d):'Сравнить'
    if(submit&&submit.textContent!==label)submit.textContent=label
    const note=hold?hold:((d<t?'Архив · ':'')+'Ставки на '+dateLabel(d)+' · '+DayRates34.phrase(d))
    const next=d===t&&archive?b58('pairArchive','Выбрать архив на '+dateLabel(db),'text58'):
     (d!==t?b58('pairNow','Вернуться к сегодняшней дате','text58'):'')
    const mark=JSON.stringify([note,next])
    if(panel.dataset.note===mark)return
    panel.dataset.note=mark
    panel.innerHTML=note58(ent(note)+(next?'<div>'+next+'</div>':''),hold?'caution':'hint')
   }
   function pairRefresh42(){
    if(!dialog.open||!$d('pairDay'))return
    if(variantPair58&&variantPair58.stamp!==pairStamp42()){
     resetPair58()
     $d('pairAnswer').innerHTML=note58('Данные изменились. Сравните варианты заново.','caution')
    }else pairDay42()
   }
   document.addEventListener('ipro:roll-day',pairRefresh42)
   document.addEventListener('ipro:edition',pairRefresh42)
   document.addEventListener('visibilitychange',pairRefresh42)
   window.addEventListener('pageshow',pairRefresh42)
   Feed27.on(pairRefresh42)"""

DISPLAY = (
 ("   let variantPair58=null", PAIR),
 ("b58('compareCodes',ic('compare',19)+' Сравнить','secondary58')",
  "b58('compareCodes',ic('compare',19)+' Сравнить коды или страны','secondary58')"),
 ("modal58('Сравнить два варианта',",
  "variantPair58=null\n    modal58('Сравнить коды или страны',"),
 ("b58('chooseDemoPair','Заполнить пример','text58')",
  "b58('chooseDemoPair','Пример на '+dateLabel(official.date),'text58')"),
 ("""field58('pairDate','Дата регистрации ДТ',keep?saved.a.date:official.date,'type="date" min="2000-01-01" max="2099-12-31"','Если дата только ожидается, уточните редакцию перед подачей.')+'</div>'+""",
  """field58('pairDate','Дата регистрации ДТ',today(),'type="date" min="2000-01-01" max="'+today()+'"')+'</div>'+
     '<div id="pairDay58" role="status"></div>'+"""),
 ("'pairCodeA','wideDialog58')","'pairCodeA','wideDialog58')\n    pairDay42()"),
 ("""const validDate=official.date===d
    const rate=tariffBase58(code)""",
  """const issue42=tariffHold13(code,d)||pairStop42(d),validDate=!issue42
    const rate=validDate?tariffBase58(code):''"""),
 ("let no=!validDate?'В этой редакции нет полного набора ставок на выбранную дату.':!o?",
  "let no=issue42?issue42:!o?"),
 ("    variantPair58={a:A.s,b:B.s}",
  "    variantPair58={a:A.s,b:B.s,stamp:pairStamp42()}"),
 ("if(d===official.date)html+=line('Разделы перечня',",
  "if(!pairStop42(d))html+=line('Разделы перечня',"),
 ("""    box.innerHTML=html;focus58(box,'start')
   }
   function resetPair58(){
    if($d('pairAnswer')){$d('pairAnswer').innerHTML='';$d('problem').hidden=true}""",
  """    const day42=pairStop42(d)?'Дата ДТ '+dateLabel(d)+' · итог закрыт':
     (d<today()?'Архив · ':'')+'Ставки на '+dateLabel(d)+' · '+DayRates34.phrase(d)
    box.innerHTML='<b>'+ent(day42)+'</b>'+html;focus58(box,'start')
   }
   function resetPair58(){
    if($d('pairAnswer')){
     variantPair58=null
     $d('pairAnswer').innerHTML='';$d('problem').hidden=true
     pairDay42()
    }"""),
 ("    if(k==='checkPair'){showPair58();return true}",
  """    if(k==='pairArchive'||k==='pairNow'){
     const d=official.date,now=today()
     if(k==='pairArchive'&&(!(d<now)||pairStop42(d))){resetPair58();return true}
     $d('pairDate').value=k==='pairArchive'?d:now
     resetPair58();focus58($d('pairDate'));return true
    }
    if(k==='checkPair'){pairRefresh42();showPair58();return true}"""),
 ("     const v=variantPair58[k==='singleA'?'a':'b']",
  """     if(variantPair58.stamp!==pairStamp42()){pairRefresh42();return true}
     const v=variantPair58[k==='singleA'?'a':'b']"""),
)
CORE = ()

# Only suppress a duplicate, routine archive strip. A recall, a failed check,
# a watched change or a pending edition must still be actionable on every tab.
DISPLAY += (
 ("     a.innerHTML=logo.innerHTML\n     logo.replaceChildren(a)",
  """     a.innerHTML=logo.innerHTML
     if(logo.closest('#start19')){
      a.classList.add('back42')
      a.setAttribute('aria-label','Импорт PRO · К инвойсу')
      const text=document.createElement('span')
      text.textContent='Импорт PRO'
      const back=document.createElement('small')
      back.textContent='← К инвойсу'
      text.append(back)
      a.replaceChildren(...Array.from(logo.querySelectorAll('svg')).slice(0,1).map(n=>n.cloneNode(true)),text)
     }
     logo.replaceChildren(a)"""),
 ("<h2>Расчёты · '+all.length+'</h2>","<h2>Расчёты'+(all.length?' · '+all.length:'')+'</h2>"),
 ("Четыре последних результата доступны в этой вкладке. Для постоянного хранения выберите «Сохранить».",
  "В этой вкладке останется до четырёх последних расчётов. Чтобы оставить расчёт после закрытия вкладки, нажмите «Сохранить»."),
 ("    patterns58().map(q=>", """    (patterns58().length?'':tiny58('Шаблонов пока нет. Нажмите «Создать шаблон», чтобы сохранить условия поставки.'))+
     patterns58().map(q=>"""),
 ("    criteriaPrices58().map(t=>",
  """    (criteriaPrices58().length?'':tiny58('Пример заполнения · 8517 13 000 0 · Китай · 500 CNY за штуку. Это условная цена. Если цена в инвойсе ниже вашего ориентира, на экране результата появится список таких строк.'))+
     criteriaPrices58().map(t=>"""),
 ("select58('valueMode','Что сверяем',[['one','Один товар'],['many','Список товаров']],'one')",
  "select58('valueMode','Один товар или список',[['one','Один товар'],['many','Список товаров']],'one')"),
)

DISPLAY += (
 ("""    const target=!code?'code':!origin?'origin':!cv?'cv':'code'
    focus58($('q18_'+target))""",
  """    const title42=document.querySelector('#start19 .top19 h1')
    if(!code&&title42&&window.matchMedia('(max-width: 739px), (pointer:coarse)').matches){
     title42.tabIndex=-1
     window.scrollTo({top:0,behavior:'instant'})
     title42.focus({preventScroll:true})
    }else{
     const target=!code?'code':!origin?'origin':!cv?'cv':'code'
     focus58($('q18_'+target))
    }"""),
)
