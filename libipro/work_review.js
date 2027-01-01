 function fileCard(ctx,doc){
  const {state,button,guard,navigate}=ctx
  const labels=select(roleMenu,doc.role)
  labels.setAttribute('aria-label','Вид документа · '+doc.name)
  if(doc.xml||doc.bank)labels.disabled=true
  labels.onchange=guard(()=>{
   if(doc.xml||doc.bank||!Object.hasOwn(roles,labels.value))return
   doc.role=labels.value;invalidate(ctx);ctx.refresh()
   ctx.stage.querySelectorAll('.name127 select')[state.docs.indexOf(doc)]?.focus()
  })
  const kind=create('span','kind127 '+(doc.format==='pdf'?'pdf127':''),doc.format==='пример'?'Демо':doc.format.toUpperCase())
  const caption=[doc.name===roles[doc.role]?'':doc.name,doc.size?safeSize(doc.size):'',doc.rows.length?'Строк · '+doc.rows.length:'Без строк',doc.manual?'Уточнено вручную':''].filter(Boolean).join(' · ')
  const open=button('Смотреть',()=>showDocument(ctx,doc),'flat127','eye')
  open.setAttribute('aria-label','Смотреть · '+doc.name)
  const remove=button('Убрать',()=>{
   state.docs=state.docs.filter(x=>x!==doc)
   if(!state.docs.length){state.sample=0;state.example=false}
   invalidate(ctx);navigate('docs')
   ctx.tell('Убрали из сверки. Исходный файл сохранён на устройстве.')
  },'flat127 pale127','remove')
  remove.setAttribute('aria-label','Убрать из сверки · '+doc.name)
  const row=block('file127',kind,block('name127',labels,text(caption)),toolbar(open,remove))
  if(doc.role==='other')row.append(notice('Выберите вид документа, чтобы включить его в сверку.'))
  if(doc.warnings.length){
   const warnings=[...new Set(doc.warnings)]
   row.append(fold('Что уточнить в файле · '+warnings.length,...warnings.slice(0,10).map(x=>notice(x)),
    ...(warnings.length>10?[text('Остальные замечания откройте в документе.')]:[])))
  }
  return row
 }
 function poPanel(ctx,matching){
  const {button,inspect,sourceButton}=ctx
  const rows=[]
  for(const m of matching.reviews){
   const status={different:'Есть разница',equal:'Общие значения совпали',unique:'Один вариант',ambiguous:'Несколько вариантов',
    unknown:'Не хватает полей',limit:'Лимит перебора',none:'Не удалось распределить'}
   const details=()=>{
    const {box}=inspect('Заказы · '+m.sku)
    for(const [label,items] of [['Инвойс',m.invoice],['Упаковочный лист',m.packing]]){
     box.append(panel(label,mountTable(['Источник','Заказ','Коробка','Количество','Нетто, кг'],items.map(x=>()=>[
      sourceButton(x.doc,x.row.src),x.po,x.carton,display('quantity',x.row.fields.quantity),display('net',x.row.fields.net)]),20,label)))
    }
    if(m.why)box.append(notice(m.why))
    if(m.proposal)box.append(panel('Проверьте с поставщиком',mountTable(['Коробка','Возможный заказ'],m.proposal)))
   }
   rows.push(()=>[button(m.sku,details,'flat127'),status[m.status],...['q','w'].map(k=>{
    if(!m.breakdown.length)return '—'
    return stack(...m.breakdown.slice(0,8).map(p=>create('span',p[k].changed?'delta127':'',
     p.po+' · '+fmt(p[k].left)+' → '+fmt(p[k].right)+(p[k].changed?' ('+fmt(p[k].delta)+')':''))),
     m.breakdown.length>8?text('Ещё строк · '+(m.breakdown.length-8)):null)
   })])
  }
  return panel('Коробки и заказы',text('Слева инвойс, справа упаковочный лист. Разница равна значению справа минус значение слева. Откройте артикул для сверки строк.'),
   mountTable(['Артикул','Сверка','Количество','Нетто, кг'],rows,8,'Сверка заказов'),
   fold('Как проверить разбивку',text('Строку упаковочного листа учитываем целиком. Для одинакового артикула ищем распределение по известным заказам с одновременным совпадением количества и нетто в килограммах.'),
    text('Для поиска без номеров коробок достаточно не более 20 заказов и 40 строк на товар. При нескольких решениях или достижении лимита перебора привязку не выбираем. Даже один вариант требует проверки.')))
 }
 function resultDetail(ctx,result){
  const {box}=ctx.inspect(result.title+' · '+result.group)
  const details=result.entries.map(x=>()=>[roles[x.doc.role],compare127.value(x),
   x.c?.reason||x.c?.src?.manual&&'Уточнено вручную'||'—',ctx.sourceButton(x.doc,x.src,x.doc.name+' · '+point(x.src))])
  box.append(panel(compare127.statuses[result.state],text(result.reason),mountTable(['Документ','Значение','Пометка','Источник'],details)))
 }
 function comparisons(ctx,checks,subset){
  const {state,button}=ctx
  const flagged=checks.filter(compare127.isIssue)
  const showing=state.all?checks:flagged
  function toggle(v){
   const b=button(v?'Все поля':'Расхождения',()=>{
    state.all=v;ctx.refresh()
    ctx.stage.querySelector('.mode127 [aria-pressed="true"]')?.focus()
   },'flat127')
   b.setAttribute('aria-pressed',String(state.all===v))
   return b
  }
  const mode=block('mode127',toggle(false),toggle(true))
  mode.setAttribute('role','group');mode.setAttribute('aria-label','Показать строки')
  const head=create('h3','','Что уточнить')
  head.append(create('span','count127',String(flagged.length)))
  const results=panel('',block('row127',head,mode))
  if(!flagged.length)results.append(text('Явных расхождений в сопоставленных полях не найдено. Откройте все поля и проверьте пропуски.'))
  if(!showing.length)return results
  const docs=subset.filter(d=>!['payment','control','bank','kdt'].includes(d.role))
  const short=docs.length<=3&&docs.length>1&&new Set(docs.map(x=>x.role)).size===docs.length
  const headers=short?['Поле',...docs.map(x=>roles[x.role])]:['Поле','Значения в документах','Результат']
  const table=mountTable(headers,showing.map(result=>()=>{
   const title=result.title+(result.group==='Поставка'?'':' · '+result.group)
   const b=button(title,()=>resultDetail(ctx,result),'flat127',compare127.isIssue(result)?'warn':'')
   if(compare127.isIssue(result))b.classList.add('alert127')
   b.setAttribute('aria-label',title+' · '+compare127.statuses[result.state]+' · подробнее')
   const first=stack(b,short&&result.state!=='diff'?text(compare127.statuses[result.state]):null)
   const cells=entries=>{
    const nodes=entries.filter(x=>x.c).slice(0,4).map(x=>ctx.sourceButton(x.doc,x.src,
     (short?'':roles[x.doc.role]+' · ')+compare127.value(x)))
    for(const el of nodes)el.classList.add('value127')
    if(entries.length>4)nodes.push(button('Все строки',()=>resultDetail(ctx,result),'flat127'))
    return nodes.length?stack(...nodes):'—'
   }
   return short?[first,...docs.map(d=>cells(result.entries.filter(x=>x.doc===d)))]:
    [first,cells(result.entries),compare127.statuses[result.state]]
  }),16,'Сверка полей')
  results.append(table,text('Откройте поле, чтобы узнать причину. Нажмите на значение, чтобы увидеть оригинал. Прочерк означает, что поле не найдено.'))
  return results
 }
 function snapshot(ctx){
  const docs=taskDocs(ctx.state.docs),issues=compare127.run(docs),matching=match127.inspect(docs)
  const checks=[...matching.issues,...issues]
  const china=evidence127.china(docs)
  return {docs,checks,matching,china}
 }
 const sheetProtocol=(ctx,{checks,matching,china})=>{
  const {state,when}=ctx
  const rows=[['Товар','Поле','Результат','Что сделать','Значение','Источник']]
  for(const x of checks){
   if(rows.length+x.entries.length>80001)fail('Больше 80 000 исходных значений. Выгрузите поставку частями.')
   for(const c of x.entries)rows.push([x.group,x.title,compare127.statuses[x.state],x.reason,compare127.value(c),compare127.where(c)])
  }
  const info=[
   ['Протокол сверки',state.example?'Пример · условные данные':'Сопоставление загруженных полей'],
   ['Дата сверки документов',when()],['Примечание','Справочно. Решение за декларантом. Ставки и платежи по ДТ не рассчитываются.'],
   ['Проверить',checks.filter(compare127.isIssue).length],
   ['Нет пары значений',checks.filter(x=>x.state==='missing'||x.state==='partial').length],
   ...state.fileFailures.map(([file,why])=>['Исключён · '+file,why]),
   ...state.docs.map(d=>[d.name,roles[d.role]+' · '+d.rows.length+' строк'+(d.manual?' · есть ручные поля':'')+(d.xml&&!d.xml.known?' · не участвует':'')]),
   ...state.docs.flatMap(d=>[...new Set(d.warnings)].map(s=>[d.name,s]))
  ]
  const tabs=[['Комплект',info,[36,75]],['Сверка',rows,[24,28,22,62,25,48]],
   ['Обоснование стоимости',[['Документ','Наличие','Уточнить'],...evidence127.checklist(state.docs).map(x=>[x.label,x.state,x.why])],[32,23,70]]]
  if(matching.reviews.length)tabs.push(['Заказы',[['Артикул','Заказ','Количество','Упаковано','Разница','Нетто, кг','По упаковке, кг','Разница, кг','Уточнить'],
   ...matching.reviews.flatMap(x=>x.breakdown.length?x.breakdown.map(b=>[x.sku,b.po,b.q.left,b.q.right,b.q.delta,b.w.left,b.w.right,b.w.delta,x.why||'']):[[x.sku,'','','','','','','',x.why]])]])
  if(china.length)tabs.push(['Китай и Россия',[['Товар','Код КНР','Код ЕАЭС','Уточнить'],...china.map(x=>[x.title,x.a,x.b,x.why])],[27,20,20,80]])
  book(state.example?'Пример-сверки':'Сверка-поставки',tabs)
 }
 function fullEvidence(ctx,data){
  const {state,button,when}=ctx
  const show=()=>letters(ctx,'Пояснения для таможни',()=>evidence127.explanation(state.docs,data.checks,
   finance127.run(data.docs,when()),logistics127.priceRows(state.docs)),'Пояснения',false)
  const table=mountTable(['Документ','Что есть','Что проверить'],evidence127.checklist(state.docs).map(x=>[x.label,x.state,x.why]),20,'Документы о стоимости')
  return fold('Чем подтвердить стоимость',text('Подберите подтверждения с учётом договора. Список служит ориентиром, состав документов зависит от сделки.'),
   table,...evidence127.extras.map(text),button('Подготовить пояснения',show))
 }
 function samplesBook(role){
  const sheets={
   goods:['sku','model','title','quantity','unit','net','gross','amount','currency','origin','terms','po','carton','container','seal','cartons','power','gtin','brand','code'],
   history:['sku','day','seller','terms','origin','quantity','unit','amount','currency','price','net','customsRub','office','code','adjustment','confirmation'],
   bank:['contract','invoice','seller','currency','payment','paymentDate','debit','allocation'],
   invoice:['contract','invoice','seller','currency','amount','due','day','sku','code','quantity','unit','price','terms','origin'],
   permit:['permit','from','until','agency','madeBy','applicant','title','model','reg'],
   foreign:['code','title','countrySystem','system','day','decision']
  }
  const fields=sheets[role]||sheets.goods
  if(!fields.every(k=>titles[k]))fail('Поля шаблона не совпали со справочником. Обновите копию программы.')
  book('Шаблон-'+(roles[role]||'товары'),[['Данные',[fields.map(k=>titles[k])],fields.map(k=>Math.max(17,titles[k].length+4))]])
 }
 function reviewDocuments(ctx){
  const {stage,state,button,guard,fileButton}=ctx
  const docs=state.docs
  const header=block('row127',create('h3','',state.example?'Учебная поставка':docs.length?'Файлы поставки':'Комплект для сверки'))
  if(docs.length&&!state.example)header.append(pickDocs(ctx))
  const section=panel('',header)
  if(!docs.length){
   const drop=block('drop127',icon('doc'),strong('Добавьте документы одной поставки'),
     text('Начните с инвойса и упаковочного листа. Можно выбрать несколько файлов.'),
     pickDocs(ctx,'Выбрать файлы'),text(sources127.formats+' · до 15 МБ на файл'))
   drop.ondragover=e=>{e.preventDefault();e.dataTransfer.dropEffect='copy'}
   drop.ondrop=guard(e=>{e.preventDefault();return addFiles(ctx,[...e.dataTransfer.files])})
   section.append(drop,samples(ctx),fold('Какие поля добавить',
    text('Для сверки нужен одинаковый артикул, модель или GTIN. Запишите единицы и валюту. Для повторов укажите номер заказа и коробку. Столбцы можно назвать на русском, английском или китайском языке.'),
    text('Таблицы читаются по заголовкам, PDF — по текстовому слою. Пустые строки разделяют позиции. Проверьте чтение полей. Для сканов перенесите данные вручную.'),
    text('В шаблоне достаточно заполнить нужные столбцы. Оставьте код и GTIN текстом, чтобы сохранить первые нули.'),
    button('Скачать шаблон Excel',()=>samplesBook('goods'))))
  }else{
   if(state.example)section.append(samples(ctx))
   for(const doc of docs)section.append(fileCard(ctx,doc))
  }
  stage.append(section)
  if(state.fileFailures.length)stage.append(panel('Файлы вне сверки',...state.fileFailures.map(([f,why])=>notice(f+' · '+why,'fail')),
    button('Продолжить без этих файлов',()=>{state.fileFailures=[];ctx.refresh()})))
  if(docs.length){
   const data=snapshot(ctx),{checks,matching,china}=data
   if(matching.reviews.length)stage.append(poPanel(ctx,matching))
   if(checks.length)stage.append(comparisons(ctx,checks,data.docs))
   else stage.append(text('Для попарной сверки нужны два документа одной поставки с одинаковым артикулом, моделью или GTIN.'))
   if(china.length)stage.append(panel('Китай и Россия',
    mountTable(['Товар','Код КНР','Код ЕАЭС','Сверьте'],china.map(x=>()=>[ctx.sourceButton(x.doc,x.r.src,x.title),x.a,x.b,x.why]),12,'Сопоставление кодов')))
   const ask=button('Вопросы поставщику',()=>letters(ctx,'Вопросы поставщику',lang=>{
    const text=compare127.questions(checks,lang)
    const extra=[...new Set(china.map(x=>x.questions?.[langList.findIndex(y=>y[0]===lang)]).filter(Boolean))]
    return [text,...extra].filter(Boolean).join('\n\n')
   },'Вопросы'),'flat127')
   const report=button('Скачать протокол',()=>sheetProtocol(ctx,data),'solid127','save')
   stage.append(toolbar(report,ask),fullEvidence(ctx,data))
   if(!state.example)stage.append(fold('Как хранятся документы',
    text('Закрытие окна оставляет комплект в памяти этой вкладки. Перезагрузка страницы удаляет его. На диске останутся исходники и файлы, которые вы скачали.'),
    button('Очистить комплект',()=>{
     const {box,close}=ctx.inspect('Очистить комплект')
     box.append(panel('',text('Все добавленные здесь данные, уточнения и черновики исчезнут. Исходные файлы и расчёт сохранятся.'),
      toolbar(button('Очистить',ctx.reset,'solid127'),button('Отмена',()=>close()))))
    },'flat127','remove')))
  }
  stage.append(fold('О модулях проверки',text('Сверка выполняется здесь. Проверьте оригиналы перед подачей ДТ. Выбор кода и ответственность за сведения остаются за декларантом.'),
   button('Открыть лицензии',async()=>{
    const api=await ctx.busy('Открываю лицензии…',async()=>localKit127())
    const {box}=ctx.inspect('Лицензии библиотек')
    box.append(create('pre','legal127',api.licences))
   },'flat127')))
 }
