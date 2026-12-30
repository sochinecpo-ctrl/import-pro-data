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
    DayRates34.spell(date)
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

# Source rows must stay distinct from accepted rates.
DISPLAY += (
    ("Feed27.active()===x.id?' · сейчас'",
     "Feed27.active()===x.id?' · выбрана'"),
    ("Сейчас выбрана текущая редакция. Для пересчёта выберите другую дату или номер.",
     "Выберите другую дату для пересчёта. Если даты совпадают, сверьте номер редакции."),
    ("    function label(s,r){\n     const ext=external(s,r)",
     "    function heldRate47(s,r){\n     // Keep the source columns available for reading without suggesting an amount is payable.\n     return typeof r.k==='string'&&r.k.length===10&&!!tariffHold13(r.k,s.when)\n    }\n    function label(s,r){\n     if(heldRate47(s,r))return ['wait','Итог закрыт']\n     const ext=external(s,r)"),
    ("     const left=r.g&&s.computed?r.calc:r.t.raw,right=r.t.proof?.[1]",
     "     const hold=heldRate47(s,r)\n     const left=!hold&&r.g&&s.computed?r.calc:r.t.raw,right=r.t.proof?.[1]"),
    ("class=\"v271row'+(isOpen?' is-open':'')+'\" data-key=\"",
     "class=\"v271row'+(isOpen?' is-open':'')+(hold?' hold47':'')+'\" data-key=\""),
    ("class=\"v271rate\"><small>'+(r.g&&s.computed?'В расчёте':'В базе')+'</small>",
     "class=\"v271rate\"><small>'+(hold?'Для справки':r.g&&s.computed?'В расчёте':'В базе')+'</small>"),
    ("'Сверка <span class=\"long272\">файлов </span>ЕЭК '",
     "'Сверка PDF<span class=\"long272\"> ЕЭК</span> '"),
)

DISPLAY += (
    ("   function print58(el){\n    const ready=stage===3&&current==='invoice'",
     "   // Browser print must reflect only the frontmost view. Never copy free text or a shipment from behind a dialog.\n   function printReference47(){\n    const code=book58.code,input=$d('lookup'),card=$d('codeTitle')\n    if(!input||!card||!valid(code)||cleanTN40(card.textContent)!==code||\n       (input.value!==book58.text&&cleanTN40(input.value)!==code)||\n       Feed27.live.loading||Feed27.live.busy||Feed27.live.blocked||!integrityGood58())return ''\n    const info=sourceCard23(code)\n    if(!info||info.edition!==Feed27.active()||info.asOf!==official.date||info.code!==code)return ''\n    const ref=info.duty\n    const cite=(url,label)=>{\n     try{\n      const to=new URL(url)\n      if(!['https://docs.eaeunion.org','https://eec.eaeunion.org'].includes(to.origin)||\n         to.username||to.password||to.href!==url)return ''\n      return '<li><a href=\"'+ent(url)+'\" rel=\"noopener noreferrer\" target=\"_blank\">'+ent(label)+'</a></li>'\n     }catch{return ''}\n    }\n    const now=today()\n    if(!date18(now)||!date18(info.asOf)||info.asOf>now)return ''\n    let text='<h1>Код ТН ВЭД '+ent(code)+'</h1><p class=\"name47\">'+ent(info.name)+'</p>'+\n      '<p class=\"dates47\">База на '+ent(dateLabel(info.asOf))+' &nbsp; · &nbsp; Дата печати '+ent(dateLabel(now))+' (МСК)</p>'+\n      (info.asOf!==now?'<p class=\"arch47\">Архивная справка. На дату печати ставки и условия не подтверждены.</p>':'')+\n      '<h2>Ввоз в Россию</h2>'\n    const issue=tariffHold13(code,info.asOf)||info.advisory?.reason\n    let docs=''\n    if(issue&&code==='3912398500'){\n     text+='<section class=\"warning47\"><h3>'+ent(proof13.brief)+'</h3><p>'+ent(proof13.details)+'</p></section>'+\n       '<p>'+ent(proof13.letter)+'. Условия и исключения требуют отдельной проверки.</p>'\n     docs=cite(proof13.law,proof13.number)+cite(proof13.app,proof13.caption)+cite(proof13.tariff,proof13.group)\n    }else if(code===scope39.old&&feeHold39(code,now)){\n     text+='<section class=\"warning47\"><h3>Проверьте код на дату ввоза</h3><p>'+ent(feeHold39(code,now))+'</p></section>'\n     docs=cite(scope39.decision,'Решение ЕЭК № 150')\n     if(ref)docs+=cite(ref.url+'#page='+ref.page,'Архивный тариф ЕЭК · стр. '+ref.page)\n    }else{\n     if(issue||!ref||info.status==='hold'){\n      text+='<p><b>Итог закрыт</b></p><p>'+ent((issue||'Ставка не подтверждена.').replace(/ Итог закрыт\\.$/,''))+'</p>'\n     }else{\n      text+='<p>Базовый тариф по таблице ЕЭК на '+ent(dateLabel(info.asOf))+' · <b>'+ent(ref.text)+'</b>.</p>'+\n       '<p>Для сверки по справочнику. Проверьте дату ввоза, страну происхождения, условия ставки и примечания.</p>'\n     }\n     if(ref)docs=cite(ref.url+'#page='+ref.page,'Тариф ЕЭК · стр. '+ref.page)\n    }\n    return text+(docs?'<h2>Документы для сверки</h2><ol>'+docs+'</ol>':'')+\n     '<div class=\"end47\"><b>Как использовать справку</b><p>Перед ввозом сверьте описание товара, код и условия на дату декларации. Суммы и льготы не рассчитаны.</p>'+\n     '<p>Расчёт справочный, окончательное решение за декларантом.</p></div>'\n   }\n   function print58(el){\n    el.replaceChildren()\n    el.dataset.source='incomplete'\n    if(dialog.open||document.querySelector('dialog[open]:not(#flow53.embedded58)')){\n     el.innerHTML='<h1>Открыто дополнительное окно</h1><p>Чтобы напечатать справку или расчёт, закройте окно и проверьте выбранные данные.</p>'\n     return\n    }\n    if(current==='product'){\n     const brand='<div class=\"pBrand29\"><b>Импорт PRO</b><span>Справка о товаре</span></div>'\n     try{\n      const view=printReference47()\n      if(view){el.innerHTML=brand+view;el.dataset.source='code';return}\n     }catch{}\n     el.innerHTML=brand+'<h1>Выберите код товара</h1><p>Дождитесь загрузки данных и откройте карточку одного кода. Затем повторите печать.</p>'\n     return\n    }\n    const ready=stage===3&&current==='invoice'"),
)

# Expand the verified names on demand. Do not infer the commodity code or
# supplementary unit from text, and never calculate with this presentation.
PAIR_FEATURES = r"""   function compareFeatures79(first,second,day){
    if(first===second||pairStop42(day))return ''
    const codes=[first,second]
    const names=codes.map(c=>String(tnvedLookup[c]?.name||'').split(/[🠺→›]/u).map(x=>x.trim()).filter(Boolean))
    if(names.some(a=>!a.length))return ''
    let k=0
    while(k<names[0].length&&names[0][k]===names[1][k])k++
    const list=(rows,from)=>'<ul>'+rows.map((text,i)=>'<li>'+(i===from?'<strong>'+ent(text)+'</strong>':ent(text))+'</li>').join('')+'</ul>'
    const sides=names.map((a,i)=>{
     const label=(i?'Б':'А')+' · '+fmt58(codes[i])
     return '<div><b>'+ent(label)+'</b>'+list(a.slice(k),0)+link(urlFor(codes[i]),i?'Страница ЕТТ · Б':'Страница ЕТТ · А')+'</div>'
    })
    const same=k?'<div><b>Общее в описаниях</b>'+list(names[0].slice(0,k),-1)+'</div>':''
    return '<details class="pairFeatures79"><summary>Сверить признаки по ЕТТ</summary>'+
     '<p>Сравните материал, назначение и характеристики со спецификацией. «Прочие» читается вместе с предыдущими строками.</p>'+
     same+'<div class="grid58">'+sides.join('')+'</div></details>'
   }
   function quantityBasis79(rate){
    const s=String(rate||''),end=s.lastIndexOf(' за ')
    if(end>=0)return s.slice(end+4)
    return /^\d+(?:,\d+)?%$/.test(s)?'От стоимости':'Уточнить'
   }
"""
DISPLAY += (
 ("   function showPair58(){", PAIR_FEATURES+"   function showPair58(){"),
 ("     line('Базовый тариф',A.normalized,B.normalized)",
  """     compareFeatures79(code1,code2,d)+line('Базовый тариф',A.normalized,B.normalized)
    if(A.s.rate&&B.s.rate&&[A,B].some(x=>x.s.rate.includes(' за ')))
     html+=line('Единица в ставке',quantityBasis79(A.s.rate),quantityBasis79(B.s.rate))"""),
)
