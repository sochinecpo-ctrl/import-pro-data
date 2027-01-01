 // Interpret only values supplied by the user. No exchange, rate, entitlement or payable is inferred here.
 const flatSum=n=>n==null||n===''?'—':fmt(n)
 const number127=(n,cur)=>n==null||n===''?'—':fmt(n)+(cur?' '+cur:'')
 const provenance=(doc,r)=>doc.name+' · '+point(r?.src||doc.base.src)
 const fieldLink=(ctx,doc,c,label)=>c?.src?ctx.sourceButton(doc,c.src,label):label||'—'
 function ledTitle(ctx,title,description){
  const {stage,state}=ctx
  stage.append(block('heading127',create('h3','',title),text(description)))
  if(state.example)stage.append(notice('Открыт пример. Закройте его в документах, чтобы добавить свои файлы.','info'))
  if(state.fileFailures.length)stage.append(notice('Часть файлов исключена. Проверьте комплект в разделе «Документы».'))
 }
 const exportName=(ctx,title)=>(ctx.state.example?'Пример-':'')+title
 function xmlReport(ctx,doc,items,related){
  const {xml}=doc,meta=[['Сверка XML',doc.name],['Файл',roles[doc.role]],['Дата в XML',xml.day||'Не указана'],
   ['Область проверки','Содержимое файлов. Нет вывода о применимости ставок или полноте по XSD.'],
   ['Статус',xml.arithmetic?'Арифметика по XML сверена':'Начисления не подтверждены'],
   ...[...new Set([...doc.warnings,...xml.findings])].map(x=>['Проверить',x])]
  const tabs=[['Сведения',meta,[26,80]],['Поля',[['Раздел','Графа','Поле','Как в файле','Проверка','Источник'],
   ...items.map(x=>[x.scope,x.box,titles[x.k],x.c?.raw||'',x.note,x.c?.src?point(x.c.src):''])],[21,12,29,38,44,45]]]
  if(related){
   const {peer,rows,payments,why}=related
   meta.push(['Второй файл',peer.name],['Сравнение',why||'Показаны только значения из файлов.'])
   tabs.push(['Сравнение',[['Позиция','Графа','Поле','ДТ',roles[peer.role],'Что проверить'],
    ...rows.map(x=>[x.line,x.box||'',titles[x.k],x.before,x.after,x.note||'Изменение поля'])],[18,14,27,33,33,54]])
   if(payments.length)tabs.push(['Разница XML',[['Позиция','Вид платежа','ДТ, ₽','КДТ, ₽','Изменение в XML, ₽','Пояснение'],
      ...payments.map(x=>[x.line,x.mode,x.before,x.after,x.delta,x.why])]])
  }
  return book('Сверка-XML',tabs)
 }
 function xmlComparison(ctx,dt,peer){
  if(peer.xml.kind==='dts')return {peer,rows:declaration127.compareValue(dt,peer),payments:[],why:''}
  const {changes:rows,payments,why}=declaration127.differences(dt,peer)
  return {peer,rows,payments,why}
 }
 function xmlPanel(ctx,doc,peer){
  const {button,sourceButton}=ctx
  const {xml}=doc,items=declaration127.audit(doc)
  const warnings=[...new Set([...doc.warnings,...xml.findings])],label=roles[doc.role]
  const out=stack(panel(label+' · '+doc.name,
    text('Дата в документе · '+date(xml.day)+'  /  Позиций · '+doc.rows.length),
    ...warnings.map(v=>notice(v)),...xml.checks.map(v=>notice(v,'info')),
    text('Указанные суммы взяты из файла. Применимость ставок и наличие расчётной редакции на эту дату нужно сверить отдельно.'),
    toolbar(button('Открыть поля XML',()=>showDocument(ctx,doc),'hollow127','eye'),
     actionLink(ctx,'calendar','Проверить коды'))))
  let comparison=null
  if(peer){
   try{
    comparison=xmlComparison(ctx,doc,peer)
    const {rows,payments,why}=comparison
    const isK=peer.xml.kind==='kdt'
    const part=panel((isK?'Изменения в КДТ':'Сверка с ДТС-1')+' · '+peer.name)
    if(why)part.append(notice(why))
    if(!rows.length)part.append(text('В прочитанных полях различий не найдено. Сверьте документы целиком.'))
    else part.append(mountTable(['Позиция','Поле','В ДТ',isK?'В КДТ':'В ДТС-1','Проверка'],rows.map(x=>()=>[
     x.line,(x.box?'Гр. '+x.box+' · ':'')+(titles[x.k]||x.k),fieldLink(ctx,doc,x.a,x.before),fieldLink(ctx,peer,x.b,x.after),
     x.note||'Поле изменилось. Сверьте основание.']),18,'Сравнение редакций XML'))
    if(payments.length)part.append(strong('Изменение начислений по файлам'),
     text('Из суммы в КДТ вычтена сумма в ДТ. Фактическая уплата и возврат не подтверждены.'),
     mountTable(['Позиция','Вид','ДТ, ₽','КДТ, ₽','Разница, ₽'],payments.map(x=>()=>[x.line,x.mode,
       sourceButton(doc,x.a,fmt(x.before)),sourceButton(peer,x.b,fmt(x.after)),fmt(x.delta)]),20,'Изменения платежей по полным XML'))
    out.append(part)
   }catch(e){out.append(notice(sources127.apiError(e)))}
  }
  const issue=items.filter(x=>x.note!=='Прочитано')
  const draw=ls=>mountTable(['Раздел','Графа','Поле','Значение','Статус'],ls.map(x=>()=>[
   x.scope,x.box,titles[x.k]||x.k,fieldLink(ctx,doc,x.c,display(x.k,x.c)),x.note]),20,'Графы документа')
  if(issue.length)out.append(fold('Проверить заполнение · '+issue.length,text('Пустое поле может быть необязательным. Уточните его применимость к поставке.'),draw(issue)))
  out.append(fold('Все проверяемые поля · '+items.length,draw(items)),
    toolbar(button('Скачать сверку XML в Excel',()=>xmlReport(ctx,doc,items,comparison),'solid127','download')))
  return out
 }
 function reviewDeclaration(ctx){
  const {stage,state,guard}=ctx
  ledTitle(ctx,'Декларация и корректировка','Загрузите ДТ в XML. Для сравнения добавьте полную КДТ или ДТС-1 с тем же регистрационным номером.')
  const files=state.docs.filter(d=>d.xml)
  if(!state.example)stage.append(toolbar(pickDocs(ctx,'Добавить XML',null,'.xml',files.length?'hollow127':'solid127'),actionLink(ctx,'docs')))
  stage.append(fold('Что проверяется',text('Читаем отдельные поля R.055 и R.038. В ДТ и КДТ для ИМ 40 сверяем арифметику начислений в рублях. Разницы доступны для совпадающих видов платежей при подтверждённых предыдущих суммах.'),
    text('Это предварительная сверка. Она не заменяет проверку по официальной схеме XSD, проверку подписи или сравнение с действовавшим тарифом. Файлы не исправляются и не подаются.')))
  if(!files.length)return
  const main=select(files.map((d,i)=>[String(i),roles[d.role]+' · '+d.name]),String(Math.max(0,files.findIndex(d=>d.role==='dt'))))
  const compare=select([]),view=block('stack127'),other=field('С чем сравнить',compare)
  function show(){
   view.replaceChildren()
   const peer=compare.value!==''?files[Number(compare.value)]:null
   view.append(xmlPanel(ctx,files[Number(main.value)],peer))
  }
  function choose(){
   const doc=files[Number(main.value)]
   compare.replaceChildren(new Option('Только этот файл',''))
   if(doc.role==='dt')for(const [i,d] of files.entries())if(d.role!=='dt')
    compare.add(new Option(roles[d.role]+' · '+d.name,String(i)))
   other.hidden=compare.options.length<2
   if(compare.options.length===2)compare.selectedIndex=1
   show()
  }
  main.onchange=guard(choose);compare.onchange=guard(show)
  stage.append(block('two127',field('Основной файл',main),other),view)
  choose()
 }
 function reviewPrices(ctx){
  const {stage,state,when,dayField,button,sourceButton}=ctx
  ledTitle(ctx,'Сверка стоимости','Сравнивайте цены только с собственными поставками. Отклонение само по себе не определяет таможенную стоимость.')
  if(!state.example)stage.append(toolbar(pickDocs(ctx,'Добавить историю','history','.csv,.tsv,.xlsx'),button('Скачать шаблон',()=>samplesBook('history'))))
  const prices=logistics127.priceRows(state.docs),archive=timeline127.stats(state.docs,when())
  if(prices.rows.length){
   const part=panel('Цена за единицу',
    text('Берём последнюю более раннюю дату с тем же товаром, кодом, происхождением, поставщиком, валютой, единицей и условиями поставки.'),
    mountTable(['Товар','В инвойсе','В истории','Сравнение'],prices.rows.map(x=>()=>[
     sourceButton(x.doc,x.row.src,x.sku),x.price?number127(x.price,x.cur)+' / '+x.unit:'—',
     x.ref?sourceButton(x.ref.doc,x.ref.row.src,number127(x.ref.price,x.cur)+' · '+date(x.ref.when)):'—',
     x.why||x.direction+' · '+fmt(x.pct)+' %']),20,'Сравнение цен'))
   if(prices.skipped)part.append(notice('В истории не хватает сопоставимых полей в строках · '+prices.skipped+'. Проверьте их в документах.'))
   stage.append(part)
  }else stage.append(library(ctx,'Добавьте инвойс для сравнения. Для архива подойдут прошлые поставки в таблице или XML деклараций.'))
  stage.append(fullEvidence(ctx,snapshot(ctx)))
  const {rows,cuts,skips}=archive
  const part=panel('История по вашим файлам',dayField(),text('Период с '+date(archive.since)+' по '+date(when())+'. По каждой позиции показана стоимость из файла в расчёте на единицу и килограмм.'))
  const headers=['Дата','Товар','Стоимость, ₽','₽ / кг','₽ за единицу']
  const groups=['Группа','Значение','Строк','С суммой','С изменением','Увеличение, ₽','Уменьшение, ₽']
  const values=x=>[x.split,x.label,x.lines,x.known,x.changes,x.positive,x.negative]
  if(rows.length){
   part.append(mountTable(headers,rows.map(x=>()=>[date(x.date),stack(sourceButton(x.doc,x.r.src,x.label),...x.why.map(text)),
    flatSum(x.customs),flatSum(x.perKg),x.perUnit?fmt(x.perUnit)+' / '+x.unit:'—']),20,'История стоимости'),
    fold('Изменения платежей по группам',text('Использованы только явные изменения в рублях со знаком из вашей таблицы. Одна строка входит в разные группы. Не складывайте их между собой.'),
      mountTable(groups,cuts.map(x=>[x.split,x.label,x.lines,x.known,x.changes,flatSum(x.positive),flatSum(x.negative)]),16,'Группы платежей')))
  }else part.append(text('За этот период нет подходящих строк.'))
  if(skips.length)part.append(fold('Вне истории · '+skips.length,mountTable(['Источник','Причина'],skips.map(x=>()=>[sourceButton(x.doc,x.r.src,x.doc.name),x.why]),18,'Исключённые строки')))
  stage.append(part)
  if(rows.length||prices.rows.length||skips.length)stage.append(toolbar(button('Скачать сверку стоимости',()=>book(exportName(ctx,'Стоимость'),[
   ['Цены',[['Товар','Дата счёта','Цена','Валюта','Единица','Дата сравнения','Предыдущая цена','Изменение, %','Причина','Источник','С чем сравнивали'],
    ...prices.rows.map(x=>[x.sku,x.when,x.price,x.cur,x.unit,x.ref?.when,x.ref?.price,x.pct,x.why||x.direction,provenance(x.doc,x.row),x.ref?provenance(x.ref.doc,x.ref.row):''])]],
   ['История',[[...headers,'Единица','Пост','Поставщик','Сверить','Источник'],...rows.map(x=>[
    x.date,x.label,x.customs,x.perKg,x.perUnit,x.unit,x.office,x.seller,x.why.join(' '),provenance(x.doc,x.r)])]],
   ['Платежи по группам',[groups,...cuts.map(values)]],
   ['Исключено',[['Источник','Причина'],...skips.map(x=>[provenance(x.doc,x.r),x.why])]]
  ]),'hollow127','download')))
 }
 function reviewPayments(ctx){
  const {stage,state,when,dayField,button,sourceButton}=ctx
  ledTitle(ctx,'Инвойсы и оплаты','Сопоставляются списания из выписки по договору, поставщику, инвойсу и валюте. Поручения и ведомости служат для сверки.')
  const table='.xlsx,.tsv,.csv,.txt'
  if(!state.example)stage.append(toolbar(pickDocs(ctx,'Добавить выписку','bank',table),pickDocs(ctx,'Добавить инвойс','invoice',table,'hollow127')))
  stage.append(fold('Как подготовить данные',text('Используйте отдельную строку для каждого списания. Для файлов 1С проверьте даты и номера после загрузки. Всё, что не удалось однозначно связать, остаётся вне распределения.'),
    text('Если один платёж относится к нескольким инвойсам, оставьте номер инвойса пустым. В разбивке запишите номера и суммы, например INV-01=100;INV-02=300. Сумма частей должна совпасть со списанием. Конвертации валют нет.'),
    toolbar(button('Шаблон выписки',()=>samplesBook('bank')),button('Шаблон инвойса',()=>samplesBook('invoice')),actionLink(ctx,'docs'))))
  const result=finance127.run(state.docs,when())
  const {balances,entries,alerts,unassigned,evidence}=result
  const issues=[...alerts,...unassigned.map(x=>({...x,amount:dossier127.digits(x.debit),cur:x.currency}))]
  const cols=['Инвойс','Сумма','Связано','Остаток','Срок','Пояснение']
  const part=panel('Оплаты по выписке',dayField(),text('Отрицательный остаток означает превышение суммы инвойса. Прочерк означает, что подтверждённой пары нет. Проверьте полноту выписки и возвраты.'))
  if(balances.length)part.append(mountTable(cols,balances.map(x=>()=>[
   stack(sourceButton(x.doc,x.doc.base.src,x.name),text(x.contract+' · '+x.seller)),number127(x.total,x.currency),
   flatSum(x.paid),flatSum(x.left),x.due?date(x.due):'—',x.why]),20,'Распределение списаний'))
  else part.append(text('Нет инвойсов с полными данными. Проверьте обязательные поля в шаблоне.'))
  stage.append(part)
  if(issues.length)stage.append(panel('Не распределено · '+issues.length,
   mountTable(['Источник','Сумма','Что сделать'],issues.map(x=>()=>[sourceButton(x.doc,x.r.src,x.doc.name+' · '+point(x.r.src)),number127(x.amount,x.cur),x.why]),18,'Проверить вручную')))
  if(entries.length)stage.append(fold('Связанные списания · '+entries.length,
   mountTable(['Инвойс','Номер','Дата','Сумма','Проверить'],entries.map(x=>()=>[x.invoice,sourceButton(x.doc,x.r.src,x.num),date(x.date),number127(x.amount,x.currency),
     x.advance?'Списано до даты инвойса. Сверьте аванс.':'Основание списания']),20,'Списания по инвойсам')))
  if(evidence.length)stage.append(fold('Другие подтверждения',mountTable(['Документ','Номер','Сумма','Проверка'],
    evidence.map(x=>()=>[sourceButton(x.doc,x.r.src,x.doc.name),x.num,number127(x.amount,x.currency),x.why]),20,'Поручения и ведомости')))
  if(balances.length||evidence.length||issues.length)stage.append(toolbar(button('Скачать сверку оплат',()=>book(exportName(ctx,'Оплаты'),[
    ['Инвойсы',[[...cols,'Договор','Поставщик','Валюта','На дату','Файл'],...balances.map(x=>[
     x.name,x.total,x.paid,x.left,x.due,x.why,x.contract,x.seller,x.currency,when(),x.doc.name])]],
    ['Списания',[['Инвойс','Номер','Дата','Сумма','Валюта','Договор','Раньше инвойса','Источник'],...entries.map(x=>[
     x.invoice,x.num,x.date,x.amount,x.currency,x.contract,x.advance?'Да':'Нет',provenance(x.doc,x.r)])]],
    ['Без распределения',[['Сумма','Валюта','Причина','Источник'],...issues.map(x=>[x.amount,x.cur,x.why,provenance(x.doc,x.r)])]],
    ['Другие документы',[['Инвойс','Номер','Сумма','Валюта','Что проверить','Источник'],...evidence.map(x=>[x.invoice,x.num,x.amount,x.currency,x.why,provenance(x.doc,x.r)])]]
   ]),'hollow127','download')))
 }
