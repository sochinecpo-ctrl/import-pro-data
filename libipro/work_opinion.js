 const practiceURL='https://nsi.eaeunion.org/portal/1999/passport'
 const euWebsite='https://taxation-customs.ec.europa.eu/online-services/online-services-and-databases-customs/european-binding-tariff-information-ebti_en'
 const shortText=(s,max=148)=>clean(s).length>max?clean(s).slice(0,max).trimEnd()+'…':clean(s)
 function readPractice(ctx,db,row){
  const label=(db.aliases.find(x=>x[0]===row.country)||[])[1]||row.country
  const heading=strong(label+' · '+row.code)
  const method=db.texts[row.t][1]
  const el=stack(heading,text('Запись за '+date(db.days[1])+' · в справочнике с '+date(row.start)),
   create('p','',row.description),method?text('Основание в записи · '+method):null,
   text('Идентификатор · '+row.token),anchor(practiceURL,'Справочник ЕАЭС'))
  return el
 }
 function supplierPrompt(ctx,code,extra=[]){
  const messages=[...new Set([code,...extra])].map(c=>directory127.question(c))
  return ctx.button('Спросить поставщика',()=>letters(ctx,'Вопросы поставщику',lang=>{
   const i=langList.findIndex(x=>x[0]===lang)
   return [['Здравствуйте! Помогите уточнить характеристики товара.','Hello, please help us confirm the product specifications.','您好！请帮忙确认以下产品参数。'][i],'',
     ...new Set(messages.map(row=>row[i])), '',['Спасибо!','Thank you!','谢谢！'][i]].join('\n')
  },'Вопросы-'+[code,...extra].join('-')),'flat127')
 }
 function classificationCard(ctx,db,code,power,capacity){
  const {box}=ctx.inspect('Код '+code)
  const {entry,reason,url,evidence,fts,notes}=directory127.details(db,code,today())
  const info=panel('Признаки товара',text('Справочник ТН ВЭД · '+date(db.asOf)))
  if(entry){
   const steps=entry.name.split(/\s*›\s*/u).filter(Boolean)
   const path=create('ol','steps127')
   for(const s of steps)path.append(create('li','',s))
   info.append(path)
   const rules=directory127.limits(entry.name,power,capacity)
   for(const r of rules)info.append(notice(r.message,r.exceed||!r.known?'hold':'info'))
   if(rules.some(r=>r.exceed))info.append(notice('Параметр выше предела, указанного в описании. Сверьте паспорт и рассмотрите другие позиции.','fail'))
   else if(rules.length)info.append(text('Дополнительно проверьте назначение и конструкцию. Совпадения чисел недостаточно для выбора кода.'))
   if(notes.length)info.append(text('Проверьте примечания ЕТТ · '+notes.map(x=>x.n).join(', ')+'.'))
  }else info.append(notice('В этой редакции код отсутствует. Уточните дату и проверьте решение о замене.'))
  if(reason)info.prepend(notice(reason,'fail'))
  if(!ctx.currentDay())info.append(text('Ставки на сегодня не подтверждены. Эта карточка предназначена для сравнения описаний.'))
  const links=toolbar(supplierPrompt(ctx,code))
  if(url)links.append(anchor(url,'ЕТТ'+(entry.page?' · стр. '+entry.page:'')))
  if(evidence)links.append(anchor(evidence,'Решение ЕЭК'))
  info.append(links)
  box.append(info)
  if(fts.length){
   const content=mountTable(['Сборник','Товар и источник'],fts.map(row=>()=>{
    const [num,description,month]=row
    const src=db.classification.sources[month]
    return [month,stack(text(description),src?.url?anchor(src.url,'Сборник ФТС · '+num):null)]
   }),4,'Сборники ФТС')
   box.append(fold('Сборники ФТС · '+fts.length,text('Указан месяц сборника. Даты решений и актуальность каждого примера проверьте в первоисточнике.'),content))
  }else box.append(text('В доступных сборниках ФТС для этого кода нет примеров.'))
  const further=panel('Другие решения')
  const go=ctx.button('Открыть практику ЕАЭС и ЕЭК',async()=>{
   const data=await ctx.busy('Сверяю разделы…',async op=>{
    const [slice,commission]=await Promise.all([Feed27.reference(),Feed27.commission()])
    op.assert()
    const records=directory127.rank.items(slice,slice.days[1]).filter(x=>x.code===code)
    const acts=commission.list.slice(0,commission.n).filter(x=>x.prefixes.some(p=>code.startsWith(p)&&!commission.orphan.includes(p)))
    return {slice,commission,records,acts}
   })
   const {slice,commission,records,acts}=data
   const review=ctx.inspect('Практика · '+code)
   const list=records.map(item=>()=>[readPractice(ctx,slice,item)])
   const docs=acts.map(a=>()=>[
    '№ '+a.number+' · '+(a.dateIssue?'сверьте дату':date(a.date)),
    stack(text(a.caption),a.cancelled?notice('Есть отметка об отмене.'):null,
     a.condition?text(a.condition):null,a.end?text('Указан срок до '+date(a.end)):null,
     anchor(a.url,'Карточка акта'),a.documents?.[0]?.url?anchor(a.documents[0].url,'Документ'):null)])
   review.box.append(panel('Решения ЕЭК · '+acts.length,
    text('Совпадения по началу кода. Перечень проверяли '+date(commission.checked)+'. Уточните действие и условия акта.'),
    docs.length?mountTable(['Номер и дата','Предмет и источник'],docs,5):anchor(commission.source,'Список ЕЭК')),
    panel('Национальные решения · '+records.length,text('Срез ЕАЭС за '+date(slice.days[1])),
     list.length?mountTable(['Описание и основание'],list,4):text('В этом срезе нет совпадений.')))
  })
  further.append(go,text('Сходство текста служит ориентиром. Проверьте редакцию номенклатуры, характеристики и применимость решения.'))
  box.append(further)
 }
 function classificationTable(ctx,slice,results){
  if(!results.length)return text('По описанию в этом срезе совпадений нет. Уточните товар или код.')
  return mountTable(['Код','Страна','Описание'],results.map(({item})=>()=>[
   ctx.button(item.code,()=>ctx.inspect('Запись ЕАЭС').box.append(panel('',readPractice(ctx,slice,item),supplierPrompt(ctx,item.code))),'flat127'),
   item.country,shortText(item.description)]),5,'Примеры из практики')
 }
 async function similarPairs(ctx){
  const {slice,data}=await ctx.busy('Проверяю указатель похожих решений…',async op=>{
   directory127.current(op)
   const slice=await Feed27.reference()
   op.assert()
   return {slice,data:await analogues127.pairs(slice,op)}
  })
  const {box}=ctx.inspect('Похожие описания с разными кодами')
  const query=input('','Код или часть названия'),list=stack()
  function pair(row){
   const {a,b}=row
   const v=ctx.inspect(a.code+' и '+b.code)
   v.box.append(panel('Что уточнить',text(directory127.question(a.code)[0]),supplierPrompt(ctx,a.code,[b.code])),
    block('twocol127',panel('',readPractice(ctx,slice,a)),panel('',readPractice(ctx,slice,b))))
  }
  function paint(){
   const q=directory127.rank.normal(query.value)
   const rows=data.rows.filter(x=>!q||[x.a,x.b].some(r=>r.code.includes(q)||r.brief.includes(q)))
   const results=rows.map(x=>()=>{
    const caption=x.a.code+' / '+x.b.code
    const score=x.score>.99949?'Почти полное':(100*x.score).toFixed(1).replace('.',',')+' %'
    const b=ctx.button(caption,()=>pair(x),'flat127')
    return [b,score,shortText(x.a.description,122)]
   })
   list.replaceChildren(text('Показано пар · '+rows.length+' из '+data.count),mountTable(['Открыть пару','Сходство текста','Пример описания'],results,14,'Пары кодов'))
  }
  query.oninput=ctx.guard(paint);paint()
  box.append(panel('Практика ЕАЭС за '+date(data.current),
   text('Сравнено описаний · '+fmt(data.compared)+'. Откройте пару и проверьте, какие признаки могли повлиять на код.'),
   fold('Как считаем сходство',text('Сравниваем наборы трёхсимвольных фрагментов в первых 2 200 символах по коэффициенту Дайса. Исключаем короткие описания. Для каждой пары разных кодов показываем самое близкое совпадение от 80 %.'),
    text('Процент отражает только сходство текста. По нему нельзя судить о правильности классификации.')),
   field('Фильтр пар',query),list))
 }
 async function exercises(ctx){
  const {slice,samples}=await ctx.busy('Сверяю контрольные примеры…',async op=>{
   directory127.current(op)
   const slice=await Feed27.reference()
   return {slice,samples:await analogues127.samples(slice,op)}
  })
  const {box}=ctx.inspect('Как работает поиск')
  const {dates,unseen,top}=analogues127.metadata
  const modes=['По словам','По фрагментам','Вместе']
  const card=panel('Проверка на новых описаниях',text('Все '+unseen+' описания впервые встречаются в срезе за '+date(dates[1])+' при сравнении с '+date(dates[0])+'. Для поиска использованы только примеры из более раннего среза.'),
   mountTable(['Способ','Первое совпадение','В первых пяти строках'],[top.words,top.parts,top.combined].map(([a,b],i)=>[modes[i],a+' из '+unseen,b+' из '+unseen])),
   text('Считаем, сколько раз код из нового среза встретился в ответах поиска. Выбирать код по одному описанию нельзя.'))
  box.append(card)
  if(!samples){card.append(text('Сравнение сохранено для указанных дат. В открытой версии справочника уже другой состав записей.'));return}
  const view=stack(),m=select(modes.map((t,i)=>[i,t]),'2')
  function paint(){
   const label=+m.value
   const rows=samples.map(({item,best},i)=>()=>{
    const hits=best[label],ref=hits.map(x=>x.code)
    const open=ctx.button('Пример '+(i+1),()=>{
     const v=ctx.inspect('Как подобраны аналоги')
     v.box.append(panel('Исходное описание',text(item.description),text('Код в новой записи · '+item.code)),
      panel('Раньше нашлись',classificationTable(ctx,{...slice,days:[dates[0],dates[0]]},hits.map(x=>({item:x})))))
    },'flat127')
    return [open,shortText(item.description,94),item.code,ref.includes(item.code)?'Место '+(ref.indexOf(item.code)+1):'Нет в первой пятёрке']
   })
   view.replaceChildren(mountTable(['Открыть','Новый товар','Код','В результатах'],rows,12,'Контрольные примеры'))
  }
  m.onchange=ctx.guard(paint);paint()
  box.append(panel('Результаты по описаниям',field('Способ поиска',m),view))
 }
 function secondOpinion(ctx){
  const {state,button,busy,stage,guard,sourceButton}=ctx
  const term=input(state.query,'Код, модель или название'),power=input(state.power,'Вт'),volume=input(state.capacity,'Литры')
  term.maxLength=460;power.inputMode=volume.inputMode='decimal'
  power.maxLength=volume.maxLength=20
  const results=stack()
  const model=panel('Второе мнение по коду',text('Сопоставьте признаки и решения до подачи ДТ. Программа не изменит код товара.'))
  function update(){
   state.query=term.value;state.power=power.value;state.capacity=volume.value
   results.replaceChildren()
  }
  for(const x of [term,power,volume])x.addEventListener('input',update)
  const search=async()=>{
   update()
   const q=clean(term.value),p=clean(power.value),v=clean(volume.value)
   if(q.length<2)fail('Введите код или название товара.')
   if([p,v].some(x=>x&&(!dossier127.decimal(x,4,true)||Number(x.replace(',','.'))<=0)))fail('Введите мощность и объём положительными числами.')
   const guessed=directory127.features(q)
   const snapshot=await busy('Ищу в справочниках…',async op=>{
    const db=directory127.current(op),api=await localKit127()
    op.assert()
    const found=directory127.candidates(db,q,api),top=found.codes
    if(/^\d{10}$/.test(found.prefix||'')&&!top.includes(found.prefix))top.unshift(found.prefix)
    const slice=await Feed27.reference()
    op.assert()
    const rows=directory127.rank.items(slice,slice.days[1])
    const practice=directory127.rank.search(rows,found.practice,12)
    return {db,api,slice,practice,found}
   })
   if(q!==clean(term.value)||p!==clean(power.value)||v!==clean(volume.value))return
   const {db,api,slice,practice,found}=snapshot
   const intro=panel(found.mode,text('ТН ВЭД · '+date(db.asOf)+'. Отберите подходящее описание и проверьте документы.'))
   const w=p||guessed.power,cap=v||guessed.volume
   if(!p&&w||!v&&cap){
    intro.append(text('В тексте найдены признаки · '+[w?w+' Вт':'',cap?cap+' л':''].filter(Boolean).join(' · ')+'. Сверьте их с паспортом.'))
   }
   if(p&&guessed.power&&Number(guessed.power)!==Number(p.replace(',','.'))||v&&guessed.volume&&Number(guessed.volume)!==Number(v.replace(',','.')))
    intro.append(notice('Введённые характеристики отличаются от описания. Для сравнения использованы значения из полей. Сверьте паспорт.'))
   if(!found.codes.length)intro.append(text('Кандидатов в ТН ВЭД нет. Уточните назначение товара или введите начало кода.'))
   for(const code of found.codes){
    const r=directory127.details(db,code,today())
    const limits=directory127.limits(r.entry?.name||'',w,cap),exceeded=limits.filter(x=>x.exceed)
    const open=button(code,()=>classificationCard(ctx,db,code,w,cap),'flat127','right')
    const c=block('item127',open,text(r.entry?.name||'Отсутствует в выбранном справочнике.'))
    if(r.reason)c.append(notice(r.reason,'fail'))
    if(exceeded.length)c.append(notice('Сверьте код по паспорту. '+exceeded.map(x=>x.message).join('. ')+'.','fail'))
    else if(limits.some(x=>!x.known))c.append(text('Нужны характеристики · '+limits.filter(x=>!x.known).map(x=>x.message).join('. ')))
    intro.append(c)
   }
   if(found.size>found.codes.length)intro.append(text('Показаны первые 18 кодов. Для более точного поиска уточните первые знаки.'))
   if(found.codes.length)intro.append(supplierPrompt(ctx,found.codes[0]))
   const practiceBlock=panel('Аналоги в ЕАЭС',text('Срез за '+date(slice.days[1])+'. Код в старом решении может отличаться от действующего.'),
    classificationTable(ctx,slice,practice))
   results.replaceChildren(intro,practiceBlock)
   const foreign=[]
   for(const doc of state.docs.filter(d=>d.role==='foreign'))for(const row of doc.rows){
    if(get(row,'title')&&get(row,'code'))foreign.push({doc,row,description:get(row,'title'),code:get(row,'code')})
   }
   if(foreign.length){
    const items=new api.Fuse(foreign,{keys:['description'],ignoreLocation:true,threshold:.32}).search(q,{limit:20})
    const chosen=found.num?foreign.filter(x=>x.code.startsWith(found.prefix.slice(0,6))).slice(0,20):items.map(x=>x.item)
    results.append(panel('Материалы других стран',text('Проверьте номенклатуру, редакцию и отличия товара. Сравнивайте только первые шесть знаков при сопоставимой версии HS.'),
     mountTable(['Источник','Код','Описание','Редакция'],chosen.map(x=>()=>[
      sourceButton(x.doc,x.row.src,[get(x.row,'countrySystem'),get(x.row,'decision')].filter(Boolean).join(' · ')||'Уточнить источник'),
      x.code,shortText(x.description),get(x.row,'system')||'Уточните редакцию']))))
   }
   intro.tabIndex=-1;intro.focus()
  }
  term.onkeydown=guard(e=>{if(e.key==='Enter'&&!e.isComposing){e.preventDefault();return search()}})
  const options=fold('Мощность и объём пылесборника',block('twocol127',field('Потребляемая мощность, Вт',power),field('Пылесборник, л',volume)))
  options.open=!!(state.power||state.capacity)
  model.append(field('Товар',term),options,toolbar(button('Найти варианты',search,'solid127','search'),
   button('Очистить',()=>{term.value=volume.value=power.value='';update();term.focus()},'flat127')))
  const sourceRows=taskDocs(state.docs).flatMap(doc=>doc.rows.filter(r=>id(r)||get(r,'title')||get(r,'code')).map(r=>[doc,r]))
  if(sourceRows.length){
   const selectRow=select([['','Выберите позицию'],...sourceRows.slice(0,5000).map(([d,r],i)=>[i,roles[d.role]+' · '+(id(r)||shortText(get(r,'title'),50))+' · '+(get(r,'code')||'код не указан')])])
   selectRow.onchange=guard(()=>{
    if(selectRow.value==='')return
    const [,r]=sourceRows[+selectRow.value]
    term.value=get(r,'code')||get(r,'title')||id(r)||''
    power.value=get(r,'power')||'';volume.value=get(r,'volume')||''
    options.open=!!(power.value||volume.value);update();term.focus()
   })
   model.insertBefore(field('Из комплекта документов',selectRow),model.children[2])
  }
  if(state.example)stage.append(workingExample(ctx))
  stage.append(model,results,
   panel('Спорные пары',text('Сравните решения с похожими описаниями и разными кодами.'),
    toolbar(button('Сравнить пары',()=>similarPairs(ctx)),button('Как проверен поиск',()=>exercises(ctx),'flat127'))),
   fold('Зарубежные решения',text('Загрузите таблицу иностранных решений, затем повторите поиск. Для справки можно открыть публичный реестр Евросоюза. Текст вашего запроса в него не передаётся.'),
    toolbar(pickDocs(ctx,'Загрузить таблицу','foreign','.csv,.tsv,.xlsx','hollow127'),button('Скачать шаблон',()=>samplesBook('foreign'),'flat127')),
    anchor(euWebsite,'Официальный справочник EBTI')))
 }
