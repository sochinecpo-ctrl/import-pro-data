 // User documents are never parameters of a server request. A reference can show a possible signal only.
 function changeText(ctx){
  const {button,state,busy,guard}=ctx
  const areaA=area('','Предыдущая редакция',4),areaB=area('','Новая редакция',4),out=block('stack127')
  const reset=()=>out.replaceChildren()
  const side=(title,el)=>{
   el.oninput=reset
   const list=state.docs.filter(d=>!d.bank&&['pdf','txt'].includes(d.format))
   const choose=select([['','Вставить текст'],...list.map((x,i)=>[String(i),x.name])])
   choose.setAttribute('aria-label',title+' · источник')
   choose.onchange=guard(()=>{
    reset()
    el.value=''
    const doc=list[Number(choose.value)]
    if(!choose.value)return
    if(doc.pages.some(x=>x.scan))fail('Есть страницы без текстового слоя. Скопируйте для сравнения проверенные фрагменты.')
    el.value=doc.pages.map(p=>p.lines.join('\n')).join('\n')
   })
   return stack(...(list.length?[choose]:[]),field(title,el))
  }
  const compare=button('Выделить изменения',async()=>{
   reset()
   const a=areaA.value,b=areaB.value
   if(!a.trim()||!b.trim()||Math.max(a.length,b.length)>60000)fail('Введите два непустых фрагмента до 60 000 знаков каждый.')
   const result=await busy('Сравниваю фрагменты…',async op=>{
    const api=await localKit127();op.assert()
    const opts={maxEditLength:2200,timeout:750}
    return api.diffWordsWithSpace(a,b,opts)||api.diffLines(a,b,opts)
   })
   if(a!==areaA.value||b!==areaB.value)return
   if(!result)fail('Различий слишком много. Сравните по одной статье или приложению.')
   const diff=create('div','diff127')
   for(const x of result)diff.append(create(x.added?'ins':x.removed?'del':'span','',x.value))
   const changed=result.filter(x=>x.added||x.removed)
   out.append(text(changed.length?'Зачёркнуто удалённое, подчёркнуто добавленное. Совпадение формулировок не подтверждает силу акта.':'Фрагменты совпали посимвольно.'),diff)
   if(changed.length)out.append(button('Сохранить различия',()=>plain('Изменения-текста',changed.map(x=>(x.added?'Добавлено · ':'Удалено · ')+x.value).join('\n'))))
  })
  return fold('Сравнить текст двух документов',text('Вставьте фрагменты или выберите загруженные документы с текстовым слоем. Сверьте переносы и порядок колонок с оригиналом.'),
     block('two127',side('Было',areaA),side('Стало',areaB)),compare,out)
 }
 function catalogueItems(state){
  const items=[]
  const chosen=state.docs.filter(d=>d.role==='list')
  for(const doc of chosen.length?chosen:state.docs.filter(d=>['invoice','dt'].includes(d.role)&&(!d.xml||d.xml.known))){
   for(const r of doc.rows){
    const code=get(r,'code')
    items.push({code:code||r.fields.code?.raw||'',title:id(r)||get(r,'title')||doc.name,doc,r,unverified:!code})
   }
  }
  return items
 }
 function reviewCalendar(ctx){
  const {button,state,stage,busy,guard,when,dayField,sourceButton}=ctx
  ledTitle(ctx,'Что меняется по вашим кодам','Сверьте до 5 000 позиций. Приоритет у файла ассортимента. Если его нет, используем инвойсы и ДТ из комплекта.')
  const items=catalogueItems(state),edit=area(state.personal,'Один десятизначный код в строке',3)
  const out=block('stack127')
  const clear=()=>out.replaceChildren()
  edit.maxLength=110000;edit.oninput=()=>{state.personal=edit.value;clear()}
  let history=[]
  try{if(ctx.dataReady())history=directory127.dates()}catch{}
  const choices=history.map(s=>[s,date(s)])
  const before=select(choices,history.at(-2)),after=select(choices,history.at(-1))
  before.onchange=after.onchange=clear
  const mode=select([['all','Файлы и введённые коды'],['input','Только введённые коды']])
  mode.onchange=clear
  const start=button('Проверить изменения',async()=>{
   clear()
   const manual=edit.value.split(/[\n;]+/).filter(t=>t.trim()).map(t=>({code:clean(t).replaceAll(' ',''),title:'Введено вручную'}))
   const full=mode.value==='all'?[...items,...manual]:manual
   const selected=when(),a=before.value,b=after.value,raw=edit.value,scope=mode.value
   const currentInput=()=>selected===when()&&raw===edit.value&&scope===mode.value&&a===before.value&&b===after.value
   if(!full.length||full.length>5000)fail('Нужно от 1 до 5 000 позиций. Добавьте коды вручную или проверьте файл частями.')
   if(history.length>1&&a>=b)fail('Выберите разные редакции в порядке от ранней к поздней.')
   if(full.some(x=>x.code.length>60))fail('Слишком длинная строка. Оставьте в ней только один код.')
   const {rows,stamp,current}=await busy('Сверяю сроки по ассортименту…',async op=>{
    const db=directory127.current(op),stamp=db.asOf
    const changes=history.length>1?directory127.compare([a,b]):null,rows=[]
    for(let i=0;i<full.length;i+=400){
     op.assert();op.status('Проверено позиций · '+i+' из '+full.length)
     const section=full.slice(i,i+400).map(x=>x.unverified?{...x,code:''}:x)
     for(const x of directory127.alerts(db,section,selected,changes)){
      const item=full[i+x.index]
      rows.push({...x,index:i+x.index+1,item})
     }
     await new Promise(done=>setTimeout(done,0))
    }
    return {rows,stamp,current:op.currentDay()&&selected===today()&&selected===stamp}
   },currentInput)
   if(!current)out.append(notice('Справочник от '+date(stamp)+'. На '+date(selected)+' полнота изменений не подтверждена. Для расчёта нужен проверенный выпуск.'))
   const hits=rows.filter(x=>x.lines.length)
   const table=group=>mountTable(['Товар','Код ТН ВЭД','Отметка','Что проверить'],group.map(x=>()=>[
    x.item.doc?sourceButton(x.item.doc,x.item.r.src,x.title):x.title,x.code||'Проверьте код',x.status,
    stack(...x.lines.map(text),...x.links.map((u,i)=>anchor(u,'Основание '+(i+1))))]),15,'Изменения по ассортименту')
   const other=rows.filter(x=>!x.lines.length)
   out.append(panel('Требуют внимания · '+hits.length+' из '+rows.length,
    text('Учитываются сроки на ближайшие 14 и 90 дней, прошедшие даты и известные замены. Уточните страну и применимость мер. Отсутствие сигнала не подтверждает ставку.'),
    ...(hits.length?[table(hits)]:[]),...(other.length?[fold('Без сигнала · '+other.length,table(other))]:[])))
   out.append(toolbar(button('Скачать список в Excel',()=>book(exportName(ctx,'Изменения-ассортимента'),[
    ['Проверка',[['Дата сверки',selected],['Справочник',stamp],['Сравнение строк',history.length>1?a+' → '+b:'Одна редакция'],
     ['Ограничение','Список сигналов не подтверждает размер ставки. Проверяйте применимость и более поздние решения.']]],
    ['Товары',[['№','Товар','Код','Отметка','Проверить','Источник','Основания'],...rows.map(x=>[
     x.index,x.title,x.code,x.status,x.lines.join('\n'),x.item.doc?provenance(x.item.doc,x.item.r):'Введено вручную',x.links.join('\n')])],[8,25,17,26,65,32,48]]
   ]),'hollow127','save')))
  },'solid127','search')
  const entry=panel('Ассортимент',text('Строк из комплекта · '+items.length),
   ...(state.example?[]:[toolbar(pickDocs(ctx,'Загрузить ассортимент','list','.xlsx,.csv,.tsv','hollow127'),button('Шаблон',()=>samplesBook('goods')))]),
   field('Дополнительные коды',edit),block('two127',dayField(),field('Какие строки проверить',mode)))
  if(history.length>1)entry.append(block('two127',field('Первая редакция',before),field('Вторая редакция',after)),
   text('Сравниваются строки двух доступных редакций. Изменение строки может относиться только к описанию.'))
  else entry.append(text('Для сравнения двух редакций нужны два проверенных выпуска. Сейчас доступны сигналы из справочника.'))
  entry.append(toolbar(start,actionLink(ctx,'docs')))
  stage.append(entry,out,changeText(ctx))
 }
 function reviewPermits(ctx){
  const {stage,button,sourceButton,state,busy,guard,when,dayField}=ctx
  ledTitle(ctx,'Разрешения и товарные знаки','Сопоставьте номер, изготовителя, модель, орган и даты. Подходит ли документ к конкретному товару, решает специалист.')
  const list=evidence127.permits(state.docs,when())
  const permits=panel('Сертификаты и декларации',dayField())
  if(!state.example)permits.append(toolbar(pickDocs(ctx,'Добавить документ','permit'),button('Скачать шаблон',()=>samplesBook('permit'))))
  const show=async x=>{
   const selected=when()
   const data=await busy('Ищу номер в доступных изменениях ЕАЭС…',()=>evidence127.permitCheck(x,selected),
     ()=>selected===when()&&(x.doc||clean(n.value)===x.number))
   const {box}=ctx.inspect('Изменения ЕАЭС · '+x.number)
   box.append(text('Поиск только по загруженным выпускам. Отсутствие номера не доказывает, что документ недействителен.'))
   if(data.found)box.append(strong('Дата выпуска · '+date(data.stamp)))
   for(const item of data.why)box.append(notice(item))
   if(data.comparisons.length)box.append(mountTable(['Поле','Сравнение'],data.comparisons.map(x=>[x.label,
     ({different:'Различается',equal:'Совпало',unknown:'Нет сведений'})[x.state]||'Сверьте вручную']),20,'Сверка полей разрешения'))
   box.append(registers())
  }
  const registers=()=>fold('Проверить в официальных реестрах',
    text('Откроется сайт реестра. Введите номер самостоятельно. Номер и файлы не передаются.'),
    toolbar(anchor(Eac24.registry,'ЕАЭС'),anchor(Eac24.issuerURL,'Органы ЕАЭС'),
    anchor('https://pub.fsa.gov.ru/rss/certificate','Сертификаты РФ'),anchor('https://pub.fsa.gov.ru/rds/declaration','Декларации РФ'),
    anchor('https://pub.fsa.gov.ru/ral','Аккредитованные лица'),anchor('https://pub.fsa.gov.ru/reaec/conformityDoc','Ограничения в России')))
  if(list.length)permits.append(mountTable(['Документ','Период','Проверить','Сверка'],list.map(x=>()=>[
    stack(sourceButton(x.doc,x.r.src,x.number||x.doc.name),text(x.model||'Модель не указана')),
    (x.from?date(x.from):'—')+' — '+(x.until?date(x.until):'—'),x.why.join(' ')||'Даты по файлу. Сверьте статус в реестре.',
    x.number&&x.doc.role==='permit'?button('Сверить поля',()=>show(x),'flat127'):'Сверьте вручную']),14,'Сроки документов'))
  const n=input('','Номер из документа')
  permits.append(field('Проверить номер отдельно',n),
    toolbar(button('Найти в изменениях ЕАЭС',()=>show({number:clean(n.value),fields:{}})),actionLink(ctx,'docs')),registers())
  const brands=[...new Set(taskDocs(state.docs).flatMap(d=>d.rows.map(r=>get(r,'brand')).filter(Boolean)))]
  const q=input(brands[0]||'','Словесное обозначение'),out=block('stack127')
  q.oninput=()=>out.replaceChildren()
  const look=button('Проверить в ТРОИС',async()=>{
   const name=clean(q.value)
   out.replaceChildren()
   if(!name||name.length>120)fail('Введите название знака до 120 знаков.')
   const matches=await busy('Проверяю товарный знак…',async()=>Marks23.review127(name))
   if(clean(q.value)!==name)return
   out.append(text('Файл ФТС от '+date(matches.date)+' · совпадений по тексту '+matches.count+
    (matches.count>matches.matches.length?' · первые '+matches.matches.length:'')))
   if(matches.count)out.append(mountTable(['Охранный номер','Как найдено','Сведения'],matches.matches.map(x=>[
    x.number,x.exact?'Текст совпал':'Сходное написание',x.reason]),12,'Совпадения в ТРОИС'))
   out.append(notice('Сверьте изображение, товары, правообладателя и сроки в ТРОИС. Поиск по тексту не даёт разрешения на ввоз.'),
     anchor(matches.portal,'Открыть реестр ФТС'))
  },'solid127','search')
  const part=panel('Товарные знаки',field('Название',q),toolbar(look))
  if(brands.length>1){
   const selected=select(brands.slice(0,1000).map(b=>[b,b]))
   selected.onchange=guard(()=>{q.value=selected.value;out.replaceChildren()})
   part.append(field('Из комплекта',selected))
  }
  part.append(out)
  stage.append(permits,part)
 }
 function reviewMarks(ctx){
  const {stage,state,busy,button,fileButton,guard}=ctx
  ledTitle(ctx,'Маркировка','Сверьте контрольную цифру GTIN, серийные номера, повторы и количество по инвойсу. Проверка статуса в «Честном знаке» сюда не входит.')
  const editor=area(state.marks,'По одному коду на строку',5),out=block('stack127')
  const updated=()=>{out.replaceChildren();state.marks=editor.value}
  editor.maxLength=2600000
  editor.oninput=updated
  const add=rows=>{
   if(!rows.length)fail('Не нашёл строк с кодами. Проверьте файл или качество снимка.')
   const all=[editor.value.trim(),...rows].filter(Boolean).join('\n')
   if(all.length>2600000||all.split('\n').length>5000)fail('Слишком много строк. Загрузите коды частями, до 5 000 за раз.')
   editor.value=all;updated()
   ctx.tell('Добавлено строк · '+rows.length+'. Сверьте их с оригиналом.')
  }
  const load=async files=>{
   const data=await busy('Читаю коды…',async op=>{
    if(files.length>30||files.reduce((n,f)=>n+f.size,0)>50000000)fail('За один раз выберите до 30 файлов общим объёмом до 50 МБ.')
    const got=[]
    for(const file of files){
     op.assert()
     if(/\.txt$/i.test(file.name)){
      if(file.size>2600000)fail('Текст больше 2,6 МБ. Разделите коды на части.')
      const plain=new TextDecoder('utf-8',{fatal:true}).decode(await file.arrayBuffer())
      const rows=plain.split(/\r\n?|\n/).filter(x=>x.trim())
      if(!rows.length||rows.some(x=>x.length>512))fail('Нужен один код в строке, до 512 символов.')
      got.push(...rows)
     }else if(/\.(xlsx|csv|tsv)$/i.test(file.name)){
      const d=await sources127.read(file,op,'marks')
      const rows=d.rows.map(r=>r.fields.mark?.raw)
      if(!rows.length||rows.some(v=>!v||/[\r\n]/.test(v)))fail('Нужен столбец «Код маркировки» и один код в каждой строке.')
      got.push(...rows)
     }else{
      const pic=await sources127.image(file)
      try{
       const api=await localKit127();op.assert()
       const image=pic.getContext('2d').getImageData(0,0,pic.width,pic.height)
       const list=await api.scan(image)
       const codes=list.map(marking127.fromBar)
       if(!codes.length||codes.length>=128||codes.some(value=>/[\r\n]/.test(value)||!value||value.length>512))
        fail('Не удалось получить однозначные коды. Снимите этикетку ближе, без бликов.')
       got.push(...codes.map(s=>s.replace(/\u001d/g,'<GS>')))
      }finally{pic.width=pic.height=0}
     }
     if(got.length>5000)fail('Выберите не больше 5 000 кодов.')
    }
    return got
   })
   add(data)
  }
  const run=button('Сверить маркировку',async()=>{
   const src=editor.value
   out.replaceChildren()
   const inputs=src.split(/\r?\n/)
   while(inputs.length&&!inputs.at(-1).trim())inputs.pop()
   if(!inputs.length||inputs.length>5000)fail('Укажите от 1 до 5 000 маркировок.')
   const result=await busy('Сверяю синтаксис GS1 и повторы…',async op=>marking127.batch(inputs,state.docs,await localKit127(),op),()=>editor.value===src)
   if(editor.value!==src)return
   const {records,summary,unbound}=result
   const issues=records.filter(x=>x.error||x.first||x.repeated)
   const headers=['GTIN','В инвойсе, шт.','Уникальных пар','Повторов','Уточнить']
   const values=x=>[x.gtin,x.amount,String(x.count),String(x.repeat),x.reason]
   const draw=rows=>mountTable(['Строка','GTIN','Сверка'],rows.map(x=>[x.row,x.gtin,marking127.report(x)]),24,'Проверка маркировок')
   const resultBox=panel('Проверено строк · '+records.length)
   if(unbound)resultBox.append(notice('В инвойсе есть строки без корректного GTIN · '+unbound+'. Привязка товаров неполная.'))
   if(summary.length)resultBox.append(mountTable(headers,summary.map(values),18,'Сверка по GTIN'))
   if(issues.length)resultBox.append(strong('Уточнить строки · '+issues.length),draw(issues))
   else resultBox.append(text('Повторов не обнаружено. Сверьте состав поставки и статус кодов в системе маркировки.'))
   if(records.length>issues.length)resultBox.append(fold('Все строки',draw(records)))
   resultBox.append(toolbar(button('Скачать без серийных номеров',()=>book(exportName(ctx,'Маркировка'),[
    ['Сверка',[headers,...summary.map(values)]],
    ['Проверка',[['Строка','GTIN','Синтаксис и повторы, без проверки статуса'],...records.map(x=>[x.row,x.gtin,marking127.report(x)])],[13,23,65]]
   ]),'hollow127','save')))
   out.append(resultBox)
  },'solid127','qr')
  const picked=state.docs.filter(d=>d.role==='marks').flatMap(d=>d.rows.map(r=>r.fields.mark?.raw))
  const part=panel('Коды GS1',field('Список кодов',editor),
   text('Для группового разделителя можно ввести <GS>. Дубли определяются по паре GTIN и серийного номера. Снимок обрабатывается на устройстве.'),
   toolbar(run,fileButton('Добавить из файла',load,'.txt,.jpeg,.jpg,.png,.xlsx,.csv,.tsv',true,'hollow127'),
     fileButton('Снять этикетку',load,'image/jpeg,image/png',false,'hollow127',true),
     button('Очистить список',()=>{editor.value='';updated();editor.focus()},'flat127')))
  if(picked.length)part.append(button('Вставить из комплекта',()=>{
   if(!picked.every(t=>t&&!/[\r\n]/.test(t)))fail('Проверьте пропуски в столбце «Код маркировки».')
   add(picked)
  }))
  part.append(fold('Как получить сверку по количеству',text('В каждой строке инвойса укажите GTIN как текст, количество и единицу «шт». В таблице с маркировками используйте столбец «Код маркировки». Проверьте строку после каждого снимка.'),actionLink(ctx,'docs')))
  stage.append(part,out)
 }
 function lane(ctx){
  const {state,button,guard}=ctx
  const mode=select([['weight','По массе нетто'],['amount','По стоимости'],['containers','Поровну на контейнер, внутри по массе'],['equal','Поровну на строку']])
  const amount=input('','За всю партию'),currency=input('','Валюта перевозки')
  const edit=area('','Товар → контейнер → база распределения → валюта товара',4)
  const out=block('stack127')
  const reset=()=>out.replaceChildren()
  const change=()=>{reset();state.sites.lane={mode:mode.value,price:amount.value,cur:currency.value,rows:edit.value}}
  const saved=state.sites.lane
  if(saved){mode.value=saved.mode;amount.value=saved.price;currency.value=saved.cur;edit.value=saved.rows}
  mode.onchange=change;edit.oninput=amount.oninput=currency.oninput=change
  const fromFiles=()=>{
   const rows=[]
   for(const doc of state.docs.filter(x=>x.role==='invoice'))for(const r of doc.rows){
    const pick=k=>r.fields[k]?get(r,k):get(doc.base,k)
    rows.push([id(r)||pick('title'),pick('container'),mode.value==='amount'?pick('amount'):pick('net'),pick('currency')])
   }
   if(!rows.length)fail('Добавьте инвойс в разделе «Документы» или вставьте таблицу вручную.')
   if(rows.some(r=>r.some(x=>x&&/[;\t\n]/.test(x))))fail('Уточните строки с разделителями. Скопируйте нужные колонки вручную.')
   edit.value=rows.map(r=>r.join('\t')).join('\n');change()
  }
  const share=()=>{
   reset()
   const cur=key(currency.value)
   if(!/^[A-Z]{3}$/.test(cur))fail('Укажите трёхбуквенный код валюты расходов.')
   const data=edit.value.split(/\r?\n/).filter(x=>x.trim())
   if(data.length>5000)fail('Разделите партию. За один раз можно сверить до 5 000 строк.')
   const lines=data.map((v,n)=>{
    const fields=v.split(v.includes('\t')?'\t':';')
    if(fields.length>4||fields.some(x=>x.length>220))fail('Строка '+(n+1)+'. Проверьте разделители и длину полей.')
    const [title,container,weight,cur]=fields
    return {title,container,weight,cur}
   })
   const value=logistics127.allocation(amount.value,lines,mode.value)
   const title=mode.selectedOptions[0].textContent
   const heads=['Строка','Товар','Контейнер','Расходы, '+cur]
   const columns=['Контейнер','Позиций','Расходы, '+cur]
   const values=x=>[x.index+1,x.title,x.number,x.amount]
   out.append(strong('Распределено · '+number127(value.total,cur)),
      mountTable(columns,value.groups.map(([a,b,c])=>[a,b,fmt(c)]),16,'Фрахт по контейнерам'),
      fold('По товарам',mountTable(heads,value.rows.map(x=>[x.index+1,x.title,x.number,fmt(x.amount)]),20,'Фрахт по товарам')),
      toolbar(button('Скачать распределение',()=>book(exportName(ctx,'Фрахт'),[
       ['Условия',[['Метод',title],['Расходы',value.total],['Валюта',cur],['Применение','Сценарий. В расчёт платежей не перенесён.']]],
       ['Контейнеры',[columns,...value.groups]],
       ['Позиции',[[...heads,'База','Валюта товара'],...value.rows.map(x=>[...values(x),mode.value==='equal'?'':x.source,mode.value==='amount'?lines[x.index].cur:''])]]
      ]),'hollow127','save')))
  }
  return fold('Распределить перевозку',block('two127',field('Стоимость перевозки',amount),field('Валюта расходов',currency)),
    field('Как распределить',mode),text('Скопируйте из Excel только строки с товарами. Колонки по порядку — товар, контейнер, нетто в кг или стоимость, валюта товара. Используйте табуляцию или точку с запятой. Оставьте контейнер пустым во всех строках, если его нет.'),
    field('Позиции',edit),text('Сначала распределяем между контейнерами, потом между товарами. Остаточные сотые получают строки с наибольшими дробными остатками, при равенстве — первые в списке.'),
    toolbar(button('Распределить',share,'solid127'),button('Вставить из инвойса',fromFiles)),out)
 }
 function reviewRoute(ctx){
  const {stage,state,button,guard,sourceButton}=ctx
  ledTitle(ctx,'Логистика','Проверьте контейнеры и расходы. Сценарии используют ваши условия и не меняют поставку.')
  const box=input('','Номер по ISO 6346'),result=block('stack127')
  box.autocapitalize='characters'
  box.oninput=()=>result.replaceChildren()
  const check=()=>{
   const v=logistics127.iso(box.value)
   result.replaceChildren(notice((v.ok?v.code+' · ':'')+v.why+(v.ok&&v.code[3]!=='U'?' Это номер оборудования. Уточните грузовой контейнер.':''),v.ok?'info':'hold'))
  }
  box.onkeydown=guard(e=>{if(e.key==='Enter'){e.preventDefault();check()}})
  stage.append(panel('Номер контейнера',field('Контейнер или оборудование',box),toolbar(button('Проверить номер',check,'solid127')),result))
  const {out,missing}=logistics127.fleet(taskDocs(state.docs))
  if(out.length||missing.length){
   const ledger=panel('Сопоставление по документам')
   if(missing.length)ledger.append(notice('Не найден номер в файлах · '+missing.map(d=>d.name).join(', ')+'. Сверьте разбивку партии.'))
   if(out.length)ledger.append(mountTable(['Номер','Источник','Пломба','Мест','Проверка'],out.flatMap(x=>x.rows.map(r=>()=>[
     x.code,sourceButton(r.doc,r.src,r.doc.name),r.seal,r.cartons,x.why.join(' ')||'Прочитанные значения совпали'])),15,'Контейнеры и пломбы'))
   stage.append(ledger)
  }else stage.append(library(ctx,'Для сравнения добавьте перевозочный документ и ДТ с номером контейнера, количеством мест и пломбой.'))
  const kinds=[['storage','Хранение'],['demurrage','Демередж'],['detention','Детеншн']]
  const part=panel('Расходы по дням',text('Обе даты включены. Тариф один за весь выбранный период. Сверьте его, границы расчёта и бесплатные дни с договором.'))
  const type=select(kinds)
  const controls=[type,input('','','date'),input('','','date'),input('','По договору'),input('','За сутки'),input('','Количество'),input('','Код валюты')]
  const names=['Вид расходов','Первый день','Последний день','Бесплатные дни','За контейнер в сутки','Контейнеров','Валюта']
  const form=block('two127',...controls.map((x,i)=>field(names[i],x)))
  const payment=block('stack127')
  for(const [i,x] of controls.entries()){
   if(state.sites.days)x.value=state.sites.days[i]||''
   x.oninput=()=>{state.sites.days=controls.map(el=>el.value);payment.replaceChildren()}
  }
  part.append(form,toolbar(button('Посчитать расходы',()=>{
   payment.replaceChildren()
   const [kind,a,b,n,p,c,currency]=controls.map(x=>x.value)
   const cur=key(currency)
   if(!/^[A-Z]{3}$/.test(cur))fail('Укажите трёхбуквенный код валюты.')
   const result=logistics127.daily(a,b,n,p,c)
   payment.append(strong(type.selectedOptions[0].textContent+' · '+number127(result.total,cur)),
     text('Дней по календарю · '+result.days+'. К оплате по введённым условиям · '+result.bill+' дн. × '+result.count+' конт. × '+number127(result.tariff,cur)+'.'))
  })),payment)
  stage.append(part,lane(ctx))
 }
