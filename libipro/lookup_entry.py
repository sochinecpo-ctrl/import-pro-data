"""Keep a search query distinct from an explicitly selected tariff line."""
HELPERS = r"""let choice80=''
function clearChoice80(){
 const t=$('toast')
 if(choice80&&t&&t.textContent===choice80)t.textContent=''
 choice80=''
}
for(const name of ['keydown','input','focusout','pointerdown'])document.addEventListener(name,clearChoice80,true)
function chooseHint80(list){
 const vacuum=Array.from(list.children).filter(b=>/мощностью/i.test(b.textContent)&&/пылесборник/i.test(b.textContent)).length>1
 choice80=(vacuum?'Уточните мощность и объём пылесборника.':'Уточните характеристики товара.')+' Выберите код из списка или стрелками и нажмите Enter.'
 msg(choice80)
}
function unconfirmed80(p,s,quick=false){
 if(!p?.code)return 'Сначала уточните код'
 if(!s?.date||s.date!==official.date||DayRates34.guard(s)||Editions27.block(s)||stale27(quick))
  return 'Ставка не подтверждена на выбранную дату'
 if(tariffHold13(p.code,s.date))return 'Ставка требует сверки'
 if(candidates6(p).length&&(!p.origin||odStop19(p,s)))return 'Сверьте происхождение и документ'
 return ''
}
function clearRate80(){
 const box=$('selected8')
 if(!box)return
 const tag=box.querySelector('[data-rate80]')
 if(tag){
  tag.setAttribute('data-pending80','')
  tag.textContent='Ставка не подтверждена на выбранную дату'
 }
 box.querySelector('[data-season80]')?.replaceChildren()
}
function validateRate80(event){
 if(!event||event.target?.id==='date8'||event.type.startsWith('ipro:')){
  const d=$('date8')
  if(!d||d.value!==S.date||unconfirmed80(S.goods[idx8],S))clearRate80()
 }
}
for(const e of ['input','change','ipro:roll-day','ipro:edition'])document.addEventListener(e,validateRate80,true)
"""
CORE = (
 ("autoCurrency8();paint8();if(was!==S.rateDate)msg(S.rateDate?'Курсы ЦБ выбраны по дате.':'Для новой даты проверьте курсы валют.')",
  "autoCurrency8();paint8();/* Date and source are shown in the quotation. */"),
 ("function currentHint8(p){",
  """function currentHint8(p){
 const why80=unconfirmed80(p,S)
 if(why80){
  const rr=record(p.code)
  return gap8('<h3>Ввозная пошлина</h3>',dot8(e8(why80)+'. Итог закрыт.','caution8'),
   rr?hint8(link(urlFor(p.code),'Тариф ЕЭК · стр. '+rr[1])):'',refs(p))
 }"""),
 ("function odRates19(p,s,quick=false){",
  """function odRates19(p,s,quick=false){
 if(unconfirmed80(p,s,quick))return ''"""),
 ("function selected8(p){", HELPERS+"function selected8(p){"),
 ("product=tnvedLookup[p.code]?.name||p.name,price=tariff(p,S)",
  "product=tnvedLookup[p.code]?.name||p.name,why80=unconfirmed80(p,S),known80=!why80,price=known80?tariff(p,S):''"),
 ("""<span class="caps8">'+e8(price?noteRice17(p)?""",
  """<span class="caps8" data-rate80 role="status"'+(why80||!price?' data-pending80':'')+'>'+e8(why80?why80:price?noteRice17(p)?"""),
 ("+hintSeason9(p.code)+fold8(",
  """+(known80?'<div data-season80>'+hintSeason9(p.code)+'</div>':'')+fold8("""),
 ("<span>'+c+' · '+e8(seasonWarning9(c)?'Проверить дату и условия':(tariff({...item(),code:c},S)||'Уточнить ставку'))+'</span>",
  "<span data-choice80>'+c+'</span>"),
 ("if(e.key==='Enter'){e.preventDefault();if(found8.length)chooseCode8(found8[Math.max(0,selectIdx8)]);return}",
  """if(e.key==='Enter'){
  e.preventDefault();e.stopPropagation()
  if(selectIdx8>=0&&found8[selectIdx8]&&$('res8-'+selectIdx8)?.getAttribute('aria-selected')==='true')chooseCode8(found8[selectIdx8])
  else if(found8.length)chooseHint80($('matches8'))
  return
 }"""),
 ("if(e.key==='Enter'){ops[Math.max(0,idx)]?.click();return}",
  "if(e.key==='Enter'){if(idx>=0)ops[idx].click();else if(ops.length)chooseHint80($('q18_list'));return}"),
)

# The tariff index is a separate surface from the invoice and quick quote.
# Keep its identifiers navigable even if today's edition cannot be used.
HITS = r"""   function matchAge80(){
    const age=cardAge49(official.date)
    if(!age)return 'Проверьте дату устройства'
    if(age.past)return 'Архив на '+dateLabel(official.date)+' · откройте код для сверки'
    if(DayRates34.reason(official.date)||Editions27.block({date:official.date}))return 'Ставки не подтверждены'
    return ''
   }
   function matchValue80(c){
    const blocked=matchAge80()
    if(blocked)return tariffHold13(c,today())?'Уточнить':record(c)?.[2]?.length?'Примечания':''
    return (tariffBase58(c)||'Уточнить')+(record(c)?.[2]?.length?' · прим.':'')
   }
   function refreshMatches80(){
    for(const n of document.querySelectorAll('#hub58 [data-rate-label80]'))
     n.textContent=matchAge80()||'Базовый тариф · '+dateLabel(official.date)
    for(const n of document.querySelectorAll('#hub58 [data-match80]'))
     n.textContent=matchValue80(n.dataset.match80)
   }
   for(const tag of ['ipro:roll-day','ipro:edition'])document.addEventListener(tag,refreshMatches80)
"""
DISPLAY = (
 ("   const codeButton58=", HITS+"   const codeButton58="),
 ("'<span class=\"tag58\">'+ent(tariffBase58(c)||'Уточнить')+'</span>'",
  """'<span class="tag58" data-match80="'+ent(c)+'">'+ent(matchValue80(c))+'</span>'"""),
 ("""tiny58((reason==='prefix'?'Кодов · '+n+'  /  ':'')+'Базовый тариф · '+dateLabel(official.date))""",
  """'<p class="small58">'+(reason==='prefix'?'Кодов · '+n+'  /  ':'')+'<span data-rate-label80>'+ent(matchAge80()||'Базовый тариф · '+dateLabel(official.date))+'</span></p>'"""),
)
