"""Reversible changes to the invoice. Enforce physical quantities in the
underlying arithmetic as well as the guided forms and comparison tools.
"""
CORE = (
 ("function exactQuantity8(p,u){",
  """function positive39(n){return Number.isFinite(n)&&n>0&&n<=1e12}
function required39(p,s,t){
 if(!positive39(p.qty))return 'Проверьте количество товара.'
 if(!positive39(p.price))return 'Проверьте цену за единицу товара.'
 const when=seasonWarning9(p.code,s)
 if(when)return when
 if(!t||t.mode==='unknown')return 'Нет подтверждённой формулы пошлины.'
 if(s.allocation==='Вес'&&!positive39(p.kg))return 'Для распределения расходов нужен вес нетто по каждой строке.'
 const u=t.specific?.unit
 if((u==='кг'||u==='т')&&!positive39(p.kg))return 'Для расчёта пошлины нужен вес нетто в кг по всей строке.'
 if(p.gross8>0&&p.gross8<p.kg)return 'Вес брутто меньше нетто.'
 if(u==='м2'&&!positive39(p.m2))return 'Укажите площадь всей позиции в м².'
 if(['л','л спирта','см3, мл'].includes(u)&&!positive39(p.l))return 'Укажите объём всей позиции в литрах.'
 if(u==='л спирта'&&(!positive39(p.abv)||p.abv>100))return 'Проверьте крепость.'
 if(u&&!exactQuantity8(p,u).gt(0))return 'Для пошлины не хватает данных о количестве.'
 const border=border17(p)
 if(border&&!border.good)return border.why
 return ''
}
function exactQuantity8(p,u){"""),
 (" if(!(weight>0))return {field:'borderMass17'", " if(!positive39(weight))return {field:'borderMass17'"),
 (" if(!(amount>0))return {field:'borderEUR17',why:'Уточните стоимость товара на границе ЕАЭС в евро.'}",
  " if(!positive39(amount))return {field:'borderEUR17',why:mode?'Для этого кода нужна цена по документам.':'Уточните стоимость товара на границе ЕАЭС в евро.'}"),
 (" let path='goods.'+i+'.',a='№ '+(i+1)+' · ',bad=(k,m)=>err(1,path+k,a+m);",
  """ let path='goods.'+i+'.',a='№ '+(i+1)+' · ',bad=(k,m)=>err(1,path+k,a+m);
 const gate39=border17(p)
 if(gate39&&!gate39.good)bad(gate39.field==='borderMass17'?(needsBorder17(p)[3]?'gross8':'kg'):'borderEUR17',gate39.why)"""),
 (" const primary54=['sku43','code','brand43',",
  """ if(!rows.length)throw Error('Добавьте хотя бы одну позицию.')
 for(const [index,line] of rows.entries()){
  const t39=parseDutyText(tariff(line.p,s)),round39=Basis57.info(line.p,s,t39.specific)
  const why39=required39(line.p,s,t39)||(round39&&!round39.choice?Basis57.message:'')
  if(why39)throw Error('Позиция '+(index+1)+'. '+why39)
 }
 const primary54=['sku43','code','brand43',"""),
 ("'Для пошлины нужна величина в '+q.specific.unit)",
  """['кг','т'].includes(q.specific.unit)?'Нужен вес нетто в кг по всей строке.':'Для пошлины нужна величина в '+q.specific.unit)"""),
)
DISPLAY = (
 ("   function details264(a){",
  """   function whyDate39(d){
    if(d>today())return ' Выберите фактическую дату ДТ.'
    if(d<today())return ' Сверьте дату ДТ с архивом редакций.'
    if(!Feed27.live.web)return ' Откройте сайт для проверки обновлений.'
    const current=DayRates34.status36()
    const info=Feed27.live.cloud?.log
    const reason=info?.day===d&&/не ответил|не ответила|не ответили|изменения требуют|ставки требуют|нет ответа/i.test(current)&&
     !DayRates34.guard(own.q).includes(current)?' '+current+'.':''
    return reason+' Дождитесь обновления для сегодняшней ДТ.'
   }
   function requiredMass42(g,q){
    const p=g.p,rule=needsBorder17(p)
    // Price tests in units of pure alcohol, per flask or per machine do
    // not imply a weight. Check the actual comparison denominator.
    const pending=!!rule&&border17(p)?.field==='borderMass17'
    const net=!positive39(p.kg)&&(q.allocation==='Вес'||(pending&&!rule[3])||
     ['кг','т'].includes(parseDutyText(tariff(p,q)).specific?.unit))
    return {net,gross:pending&&!!rule[3]}
   }
   function massJump39(a){
    if(DayRates34.guard(own.q)||Editions27.block(own.q)||a.lines.some(g=>tariffHold13(g.p.code,own.q.date)))return ''
    for(const g of a.needs){
     const {net,gross}=requiredMass42(g,own.q)
     if(!net&&!gross)continue
     const border=g.err.some(t=>t.action==='borderMass17')
     const regular=net&&g.err.some(t=>!t.action&&t.key?.endsWith('.kg'))
     if(!regular&&!border)continue
     const key=regular?'kg':'borderMass17'
     const label=regular||!gross?'Указать вес нетто':'Указать вес брутто'
     return b58('supplyKg39',label,'text58','data-line="'+g.pos+'" data-mass="'+key+'"')
    }
    return ''
   }
   function weight39(a){
    if(!a.n)return ''
    const q=own.q
    if(DayRates34.guard(q)||Editions27.block(q))
      return a.lines.every(g=>positive39(g.p.kg)&&positive39(g.p.gross8))?'':'Проверим, нужен ли вес, когда подтвердятся ставки.'
    const byMass=a.lines.filter(g=>{
     const {net,gross}=requiredMass42(g,q)
     return net||gross
    })
    if(byMass.length){
     const {net,gross}=requiredMass42(byMass[0],q)
     const kind=net?(gross?'нетто и брутто':'нетто'):'брутто'
     const where=g=>Number.isSafeInteger(+g.p.row43)&&+g.p.row43>0?'строка '+g.p.row43+' в файле':'позиция '+g.pos
     return 'Нужен вес '+kind+' в кг за всю строку. Проверьте '+where(byMass[0]).replace(/^строка /,'строку ').replace(/^позиция /,'позицию ')+
      (byMass.length>1?' и ещё '+(byMass.length-1):'')+'.'
    }
    if(a.lines.every(g=>positive39(g.p.kg)))return ''
    if(!a.r||a.manual||a.r.guard||a.r.exc||q.allocation==='Вес')return ''
    if(a.lines.every(g=>['percent','zero'].includes(parseDutyText(tariff(g.p,q)).mode)))
      return 'Для пошлины по этим ставкам вес не нужен. Для распределения расходов по весу укажите нетто.'
    return ''
   }
   function details264(a){"""),
 ("if(items.some(x=>!Number.isFinite(x)||x<=0))return 'нет данных для всей партии'",
  """const count=items.filter(x=>Number.isFinite(x)&&x>0).length
     if(count!==items.length)return count?'заполнено строк '+count+' из '+items.length:'не указано'"""),
 ("const head=[new Set(sku).size+' арт.'+(blanks?' · '+blanks+' строк без артикула':''),'Нетто · '+addWeight('kg'),'Брутто · '+addWeight('gross8')]",
  """const head=[sku.length?'Артикулов · '+new Set(sku).size+(blanks?'. Строк без артикула · '+blanks:''):'Артикулы не указаны',
     a.lines.every(g=>!g.p.kg&&!g.p.gross8)?'Вес нетто и брутто не указан':'Нетто · '+addWeight('kg')+' · брутто · '+addWeight('gross8')]
    const kg39=weight39(a)"""),
 ("    if(k==='toIssue'){issueIndex=0;activeFilter58='#'+b.dataset.line;go('issues');return true}",
  """    if(k==='supplyKg39'){
     const key=b.dataset.mass
     if(!['kg','borderMass17'].includes(key))return true
     const from=activeFilter58
     activeFilter58='#'+b.dataset.line
     const pos=filter58().findIndex(x=>x.k===key&&String(x.g?.pos)===b.dataset.line)
     if(pos<0){activeFilter58=from;flash('Сведения изменились. Проверьте строку ещё раз.',true);return true}
     issueIndex=pos
     go('issues')
     if(issueOf58()?.k===key&&$d('reply')){
      $d('reply').focus({preventScroll:true})
      $d('reply').scrollIntoView({block:'center'})
     }
     return true
    }
    if(k==='toIssue'){issueIndex=0;activeFilter58='#'+b.dataset.line;go('issues');return true}"""),
 ("action.textContent=missing.length===1?'К обязательной отметке':'К обязательным отметкам'",
  """action.textContent=missing[0].id==='sheetCheck263'?'Проверить лист':'Сверить инвойс'"""),
 ("const note=blocked?'Для перехода к расходам осталось подтвердить '+missing.length+' из '+rows.length+'.':'Инвойс сверён. Теперь укажите расходы.'",
  """const note=blocked?(missing[0].id==='sheetCheck263'?'Проверьте выбранный лист и состав поставки.':'После сверки поставьте отметку, чтобы перейти к расходам.'):'Инвойс сверен. Теперь укажите расходы.'"""),
 ("    if(own.pageCheck263&&!own.pageOk263){error53(",
  """    const next39=root.querySelector('#sheetCheck263:not(:checked),#agree53:not(:checked)')
    if(next39){
     next39.focus({preventScroll:true})
     next39.closest('label').scrollIntoView({block:'center'})
     return
    }
    if(own.pageCheck263&&!own.pageOk263){error53("""),
 ("<span class=\"see58\">Как посчитано '+ic('caret',17)",
  """<span class="see58">'+(key==='seeTax'?'Почему такой сбор?':'Как посчитано')+' '+ic('caret',17)"""),
 ("const feeNote=fee?'Фиксированный сбор за радиоэлектронику применяется один раз за декларацию. Совпадений с перечнем · '+fee+'. Количество совпадений не умножает сбор.':'Использована шкала по таможенной стоимости всей декларации. Сбор начислен один раз.'",
  """const f39=a.feeRule,ids39=fee?f39.ids.slice(0,3).map(([i,c])=>'№ '+(i+1)+' · '+c).join(', '):''
    const feeNote=f39.manual?'Сбор указан вручную. Сверьте сумму и основание. '+f39.body:
     fee?'В перечне радиоэлектроники '+ids39+(fee>3?' и ещё '+(fee-3):'')+'. Для обычного выпуска сбор '+money(r.fee)+
      ' учитывается один раз за всю ДТ. Количество товаров его не увеличивает. Сверьте исключения из пункта 4.':
     'Размер сбора зависит от таможенной стоимости всей партии. '+f39.body"""),
 ("      edition:'Для этой редакции нет контрольной таблицы ставок.',",
  """      season39:'Сезонный код не подтверждён на дату расчёта. Уточните позицию и период в ЕТТ.',
      edition:'Для этой редакции нет контрольной таблицы ставок.',"""),
 ("      check(!patch[k]?.rate,'custom')",
  """      check(!seasonWarning9(k,{date:s.when}),'season39')
      check(!patch[k]?.rate,'custom')"""),
)

DISPLAY += (
 ("   function answerField58(e){",
  """   function borderHint39(p){
    const rule=needsBorder17(p)
    if(!rule)return 'Уточните описание в тарифе.'
    if(rule[4])return 'ЕТТ · '+borderLabel17(rule)+'. Сверьте описание и пояснения к коду.'
    return 'ЕТТ · '+borderLabel17(rule)+'. '+(rule[3]?
     'Учтите защитную упаковку и тару. Исключите то, что явно пригодно для повторного использования.':
     'Используйте массу товара без упаковки.')+' Сверьте вес с упаковочным листом.'
   }
   function answerField58(e){"""),
 ("    }else if(['kg','l','m2'].includes(k)&&!Number(p[k])){",
  """    }else if(k==='borderMass17'||k==='borderEUR17'){
     const rule=needsBorder17(p),gate=border17(p)
     if(!rule||!gate||gate.field!==k||gate.good)return ''
     const isMass=k==='borderMass17'
     input=field58('reply',isMass?(rule[3]?'Вес брутто, кг':'Вес нетто, кг'):rule[4]?Price41.field(rule):'Стоимость на границе, €','','inputmode="decimal" maxlength="23"',
      isMass?'Укажите вес всей строки по документам.':rule[4]?Price41.hint(p.code,rule):'Укажите цену всей строки на условиях франко-границы страны ввоза. Не переносите сюда автоматически цену инвойса. При восстановлении или смене даты сверьте цену заново.')+
      link(urlFor(p.code),'Условие в ЕТТ')
     confirm=isMass?'Сверил вид и величину массы по документам.':rule[4]?'Сверил цену, единицу и условия кода по документам.':'Сверил условия, сумму в евро и массу этой позиции.'
    }else if(['kg','l','m2'].includes(k)&&!Number(p[k])){"""),
 ("     }else if(['l','kg','m2'].includes(k)&&!p[k]){",
  """     }else if(k==='borderMass17'||k==='borderEUR17'){
      const rule=needsBorder17(p),gate=border17(p),v=num18(reply,6)
      if(!rule||!gate||gate.field!==k||gate.good)return failQ58('Повторно откройте вопрос для этой позиции.')
      if(!positive39(v))return failQ58('Укажите положительное число, до 6 знаков после запятой.')
      if(k==='borderMass17'){
       if(rule[3]?v<p.kg:p.gross8>0&&v>p.gross8)return failQ58('Брутто не может быть меньше нетто. Сверьте вес за всю строку.')
       p[rule[3]?'gross8':'kg']=v
       p.borderEUR17=0
       label=(rule[3]?'Брутто':'Нетто')+' · '+fmt(v,0,6)+' кг'
      }else{
       const z=border17(p,v)
       if(!z.good)return failQ58(z.why+' Условие ЕТТ · '+borderLabel17(rule)+'. Код не изменён.')
       p.borderEUR17=v
       label=(rule[4]?Price41.field(rule)+' · ':'На границе · ')+fmt(v,0,6)+(rule[4]?'':' €')
      }
     }else if(['l','kg','m2'].includes(k)&&!p[k]){"""),
 ("      p[k]=x;label=fmt(x,0,6)", "      if(['kg','l'].includes(k))p.borderEUR17=0\n      p[k]=x;label=fmt(x,0,6)"),
 ("   function paintDone(focus){",
  """   function revealHold39(){
    if(current!=='invoice'||stage!==1||!own||loading||ask||warning)return
    const card=root.querySelector('[data-day-hold35],[data-hold13]')
    if(!card)return
    const r=card.getBoundingClientRect()
    if(r.bottom>innerHeight-78||r.top<8){
     const pos=window.scrollY+r.top-Math.max(14,Math.min(138,(innerHeight-88-r.height)/2))
     window.scrollTo({top:Math.max(0,pos),behavior:'instant'})
    }
   }
   function paintDone(focus){"""),
 ("     if(loading)titleEl.focus({preventScroll:true})",
  """     if(!loading)revealHold39()
     if(loading)titleEl.focus({preventScroll:true})"""),
 ("     target?.focus({preventScroll:true})\n    }\n   }\n   function attach(){",
  """     target?.focus({preventScroll:true})
     revealHold39()
    }
   }
   function attach(){"""),
)

# Missing data must not be presented as a rounding or decimal separator problem.
CORE += (
 ("function invNumber18(t,n,context,allowZero=false){",
  r"""function invNumber18(t,n,context,allowZero=false){
 if(!allowZero&&(t==null||typeof t==='string'&&!t.trim())){
  const hint=/(нетто|брутто)/iu.test(context)?'Укажите вес всей строки в кг.':
   n===0?'Укажите целое количество штук.':n===8?'Укажите цену за единицу.':
   n===2?'Укажите сумму за всю строку.':'Внесите значение.'
  throw Error(context+' ячейка пустая. '+hint)
 }"""),
)
