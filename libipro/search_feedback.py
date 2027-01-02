"""Keep search feedback readable without impersonating a selectable tariff code."""

# The listbox is only exposed with real options. Empty, short or ambiguous
# searches get a separate status in the normal flow, before the origin field.
CORE=(
    ('aria-controls="matches8" aria-expanded="false"',
     'aria-controls="matches8" aria-describedby="finderHelp133" aria-expanded="false"'),
    ('</span></div><div id="selected8">',
     '</span></div><div role="status" aria-atomic="true" id="finderHelp133"></div><div id="selected8">'),
    (" if(!a||!b)return\n const c=cleanTN40(a.value)",
     """ if(!a||!b)return
 const answer133=$('finderHelp133'),c=cleanTN40(a.value)
 if(answer133&&(!a.value.trim()||/^\\d{10}$/.test(c)&&record(c)))answer133.textContent=''"""),
    (" t.hidden=false;t.scrollTop=0;el.setAttribute('aria-expanded','true');el.removeAttribute('aria-activedescendant')\n t.innerHTML=found8.length?found8.map(",
     """ const has133=found8.length>0,answer133=$('finderHelp133')
 t.hidden=!has133;t.scrollTop=0;el.setAttribute('aria-expanded',String(has133));el.removeAttribute('aria-activedescendant')
 if(answer133){
  const hint=has133?'':ItemIntent131.prompt(v)||(v.length<2?'Введите хотя бы две буквы.':'Нет совпадений. Уточните название или проверьте код.')
  if(answer133.textContent!==hint)answer133.textContent=hint
 }
 t.innerHTML=found8.map("""),
    (""".join(''):'<p>'+(ItemIntent131.prompt(v)||(v.length<2?'Введите хотя бы две буквы.':'Нет совпадений. Уточните название или проверьте код.'))+'</p>'
 showOptions21(el,t)""",
     """.join('')
 if(has133)showOptions21(el,t)"""),
    ('<div id="q18_name" class="hint8"></div>',
     '<div id="q18_name" class="hint8" role="status" aria-atomic="true"></div>'),
    ('<div id="q18_name"></div><div class="qgrid18">',
     '<div id="q18_name" role="status" aria-atomic="true"></div><div class="qgrid18">'),
)

# Normal flow and keyboard order agree even when the user refines the query.
# No action disappears when its order changes. Only example queries are hidden.
_BAR="""b58('compareCodes',ic('compare',19)+' Сравнить коды или страны','secondary58')+b58('ratesMine27',ic('star',18)+' Мои коды','text58')"""
_NOTICE="     if($d('ann'))$d('ann').textContent='Вариантов на экране · '+$d('directory').querySelectorAll('.match58').length"
DISPLAY=(
    ("if(reason==='ask')return note58(ItemIntent131.ask,'caution')",
     """if(reason==='ask')return '<div class="advice133">'+note58(ItemIntent131.ask,'caution')+'</div>'"""),
    # Keep the condition and message in their respective reversible edits.
    ("if(reason==='part') return note58(",
     """if(reason==='part') return '<div class="advice133">'+note58("""),
    ("ItemIntent131.tip,'caution')+", "ItemIntent131.tip,'caution')+'</div>'+"),
    ("""    return title58('Товар и код','Сравните товар с описанием в тарифе.',"""+_BAR+""")+
     '<div class="surface58 stack58"><div class="lookup58">'+field58('lookup',""",
     """    const result=panel58()
    const actions='<div id="lookupTools58" class="surface58 stack58 tools133"><div class="row58">'+"""+_BAR+"""+'</div>'+tools133()
    const list='<div id="directory58" class="surface58 stack58" tabindex="-1">'+result+'</div>'
    return title58('Товар и код')+
     '<div class="surface58 stack58 search133"><div class="lookup58">'+field58('lookup',"""),
    ("""b58('photo',ic('camera',18)+' По фото','secondary58')+'</div></div>'+
      '<small class="photoNote26">""",
     """b58('photo',ic('camera',18)+' По фото','secondary58')+'</div></div></div>'+
     (result.includes('class="advice133"')?list+actions:actions+list)+'<div id="ann58" role="status" aria-atomic="true" class="screenreader58"></div>'
   }
   function tools133(){
    return '<small class="photoNote26">"""),
    ("""b58('clearQuery','Очистить','text58')+'</div></div>'+
     '<div id="directory58" class="surface58 stack58" tabindex="-1">'+panel58()+'</div><div id="ann58" role="status" class="screenreader58"></div>'""",
     """b58('clearQuery','Очистить','text58')+'</div></div>'"""),
    ("    $d('directory').innerHTML=panel58()\n    if(move)focus58(",
     """    const directory133=$d('directory'),tools=$d('lookupTools')
    directory133.innerHTML=panel58()
    if(tools&&directory133.parentNode===tools.parentNode){
     if(directory133.querySelector('.advice133')){
      if(directory133.nextElementSibling!==tools)directory133.after(tools)
     }else if(tools.nextElementSibling!==directory133)directory133.before(tools)
    }
    if(move)focus58("""),
    (_NOTICE, """     if($d('ann')){
      const d=$d('directory'),notice=d.querySelector('.advice133')
      $d('ann').textContent='Вариантов на экране · '+d.querySelectorAll('.match58').length+(notice?'. '+notice.textContent.trim():'')
     }"""),
)
