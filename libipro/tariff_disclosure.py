"""Put an archived tariff and taxes behind one disclosure in the product directory.

Only apply to the presentation overlay. The seal of the earlier calculator, including
its unaltered data and export rules, is checked by recovering it byte for byte.
"""
BASE = """    return '<div class="tar58'+(age.past?' past49':'')+'" data-basis49="'+ent(info.asOf)+'"><small>'+ent(age.label)+'</small>'+
     '<div class="rate58">'+ent(d.text)+'</div>'+hint+link(d.url+'#page='+d.page,'Страница тарифа')+notes+'</div>'"""
DISCLOSURE = """    const show=live&&!age.past&&g.corroborated
    return '<div class="tar58'+(age.past?' past49':'')+'" data-basis49="'+ent(info.asOf)+'">'+
     '<details class="guide49"'+(show?' open data-current':'')+(g.corroborated?'':' data-unverified')+'>'+
     '<summary>Ставки и сборы<small title="'+ent(age.label)+'">'+ent(age.stamp)+'</small></summary>'+
     '<p class="scope49">Только для сверки. На сегодня эти ставки не подтверждены.</p>'+
     '<div class="rate58"><span>Базовая пошлина ЕАЭС</span> '+ent(d.text)+'</div>'+hint+link(d.url+'#page='+d.page,'Страница тарифа')+notes+tags+'</details></div>'"""
LABEL = "    if(label.textContent!==a.label)label.textContent=a.label"
SYNC = """    if(label.textContent!==a.stamp)label.textContent=a.stamp
    if(label.title!==a.label)label.title=a.label
    const guide=view.querySelector('.guide49')
    if(guide?.matches?.('details.guide49')){
     const checked=!a.past&&!guide.hasAttribute('data-unverified')&&verifiedDay22()
     if(!checked&&guide.hasAttribute('data-current')&&guide.open){
      const focused=guide.contains(document.activeElement)
      guide.open=false
      if(focused)guide.querySelector('summary')?.focus({preventScroll:true})
     }
     guide.toggleAttribute('data-current',checked)
    }"""
LISTENER = "   document.addEventListener('ipro:roll-day',redrawRate49)"
DISPLAY = (
    ("b58('quoteCode','Рассчитать платежи '+ic(", "b58('quoteCode','Перейти к расчёту '+ic("),
    ("'Акциз · нет совпадений по коду'", "'Акциз · сверьте описание'"),
    ("    return {past,now,label:(past?'Архив · ':'')+",
     "    return {past,now,stamp:(past?'Архив · ':'Справка · ')+dateLabel(d),label:(past?'Архив · ':'')+"),
    ("    const alcohol=exc?.length?'Возможен акциз':",
     """    const fixed=info.fee?.fixed
    const badge=fixed?'<span>Сбор за декларацию · <b>'+ent(rub(fixed))+'</b></span>':''
    const alcohol=exc?.length?'Возможен акциз':"""),
    ("+ent(alcohol)+'</span></div>'+",
     "+ent(alcohol)+'</span>'+badge+'</div>'+"),
    ("'В перечне радиоэлектроники. По правилам этой базы один сбор за декларацию — '+rub(fee)+'. Проверьте исключения.'",
     "'Код в перечне радиоэлектроники на '+dateLabel(info.asOf)+'. Проверьте, действует ли перечень на дату декларации и есть ли исключения.'"),
    ("   function dutyBlock23(info){", "   function dutyBlock23(info,tags='',live=false){"),
    (BASE, DISCLOSURE),
    ("const rateBlock22=dutyBlock23(info23)",
     "const rateBlock22=dutyBlock23(info23,cardTags23(info23),verifiedDay22())"),
    ("(expert?'':rateBlock22+cardTags23(info23)+quote23)", "(expert?'':rateBlock22+quote23)"),
    ("(expert?rateBlock22+cardTags23(info23)+quote23:'')", "(expert?rateBlock22+quote23:'')"),
    (LABEL, SYNC),
    (LISTENER, LISTENER + "\n   document.addEventListener('ipro:edition',redrawRate49)"),
)
