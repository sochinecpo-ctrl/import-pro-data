// Optional readers. They accept a verified result or copies of fields, never
// a mutable calculation form. Only the switches may be stored.
const studio97=(()=>{
 /*MODEL97*/
 const labels={
  desk:['Проверить поставку перед подачей ДТ','Сверить документы, коды, маркировку и перевозку на этом устройстве.'],
  watch:['Коды и меры','Сверять список «Мои коды» при открытии. Подготовить текст для Telegram.'],
  packing:['Сверка с упаковочным листом','Сравнить артикулы, количество и вес нетто из двух таблиц.'],
  case:['Что если','Сравнить бюджет с дополнительными расходами после выпуска.'],
  client:['Расчёт для клиента','Скачать сводку в PDF без названий, реквизитов и строк инвойса.'],
  json:['Справочник в JSON','Сохранить коды и описания ТН ВЭД в открытом формате.'],
  audit:['Сверка выпущенных ДТ','Сверить XML и сравнить архивные редакции кодов без изменения поставки.']
 }
 const all=Object.keys(labels),model=review97
 const key97='tools97'
 let temporary=null
 const flags=()=>model.preferences109(temporary??pref58('localStorage',key97))
 const allowed=k=>all.includes(k)&&flags()[k]
 const line=(tag,cls,t)=>{
  const e=document.createElement(tag)
  if(cls)e.className=cls
  if(t!=null)e.textContent=t
  return e
 }
 const note=s=>line('p','note97',s)
 const row=(a,b)=>{
  const r=line('div','ledger97')
  r.append(line('span','',a),line('b','',b))
  return r
 }
 function button(t,fn,em=false){
  const b=line('button','bt58 '+(em?'primary58':'secondary58'),t)
  b.type='button'
  b.addEventListener('click',fn)
  return b
 }
 const warn=(text,kind='attention')=>{
  const out=line('p','hint97',text)
  out.dataset.signal96=kind
  return out
 }
 function label(name,input){
  const f=line('label','field97')
  f.append(line('span','',name),input)
  return f
 }
 function tick(s,f,checked=false){
  const x=line('input')
  x.type='checkbox';x.checked=checked
  const field=line('label','tick97')
  const cap=line('span')
  cap.append(line('b','',s))
  if(f)cap.append(line('small','',f))
  field.append(x,cap)
  return {field,x}
 }
 function command(k,caption){
  const b=line('button','bt58 secondary58 action97',caption)
  b.type='button';b.dataset.w58='studio97';b.dataset.tool97=k
  b.setAttribute('aria-haspopup','dialog')
  return b
 }
 function open(k){
  if(k!=='settings'&&!allowed(k))return
  const title=k==='settings'?'Дополнительные функции':labels[k][0]
  modal58(title,'<div id="studio97" class="suite97"></div><div id="messages97" role="status" aria-live="polite" aria-atomic="true"></div>')
  const body=dialog.querySelector('#studio97'),state=dialog.querySelector('#messages97')
  body.dataset.view97=k
  const live=()=>body.isConnected&&dialog.open&&(k==='settings'||allowed(k))
  const message=(text,tone='attention')=>{
   if(!live())return
   state.replaceChildren()
   if(text)state.append(warn(text,tone))
  }
  const task={body,k,live,message}
  if(k==='settings'){settings(task);return}
  try{
   if(k==='desk')preflight127.open({...task,fileRows,dataReady,currentDay})
   if(k==='watch')watch(task)
   if(k==='packing')packing(task)
   if(k==='case'||k==='client')ledger(task)
   if(k==='json')catalogue(task)
   if(k==='audit')audit109(task)
  }catch{
   body.replaceChildren(warn('Открыть данные не удалось. Проверьте выбранную дату, версию справочника и состояние расчёта.','closed'))
  }
 }
 function settings({body,live,message}){
  const active=flags(),choices=new Map()
  body.append(note('Включите нужные инструменты в меню «Ещё». Сверки не меняют поставку. Браузер запомнит ваш выбор.'))
  for(const k of all){
   const {field,x}=tick(...labels[k],active[k])
   if(k==='desk')x.dataset.enable127=k
   else if(k==='audit')x.dataset.enable109=k
   else x.dataset.enable97=k
   choices.set(k,x)
   body.append(field)
  }
  const save=button('Сохранить выбор',()=>{
   if(!live())return
   const picked=Object.fromEntries(all.map(k=>[k,choices.get(k).checked]))
   if(!picked.audit)delete picked.audit
   if(!picked.desk)delete picked.desk
   const raw=JSON.stringify(picked)
   temporary=write58('localStorage',key97,raw)?null:raw
   refresh()
   const n=all.filter(k=>picked[k]).length
   message((n?'Включено функций — '+n+'.':'Все функции выключены.')+
    (temporary!==null?' Браузер не сохранил выбор. Он действует до перезагрузки.':' Настройки сохранены.'),temporary!==null?'attention':'ok')
  },true)
  const clear=button('Снять все отметки',()=>{
   for(const x of choices.values())x.checked=false
   message('Нажмите «Сохранить выбор», чтобы отключить все функции. Поставки и списки сохранятся.')
  })
  body.addEventListener('change',()=>message(''))
  body.append(save,clear)
 }
 function paintTools(box){
  const f=flags(),items=all.filter(k=>f[k])
  box.replaceChildren()
  if(!items.length){box.hidden=true;return}
  box.hidden=false
  for(const k of items)box.append(command(k,labels[k][0]))
 }
 function install(z){
  const root=z.querySelector('#toolGroups32')
  if(!root||root.querySelector('#optional97'))return
  const group=line('section','group32 optional97')
  group.id='optional97'
  const block=line('div','actions97');block.id='tools97'
  group.append(block,command('settings','Настроить дополнительные функции'))
  root.append(group)
  paintTools(block)
 }
 function result(){
  const container=root.querySelector('#details53')
  if(!container)return
  const prev=root.querySelector('#resultTools97')
  const f=flags()
  const keys=['case','client','packing'].filter(k=>f[k])
  if(prev?.dataset.tools97===keys.join(','))return
  prev?.remove()
  if(!keys.length||stage!==3||!active?.a?.r||!own?.q||ask||loading||warning)return
  const box=line('section','actions97')
  box.id='resultTools97';box.dataset.tools97=keys.join(',')
  box.setAttribute('aria-label','Дополнительные функции')
  for(const k of keys)box.append(command(k,labels[k][0]))
  container.before(box)
 }
 function refresh(){
  const panel=document.getElementById('tools97')
  if(panel)paintTools(panel)
  result()
  const active=dialog.querySelector('#studio97')?.dataset.view97
  if(active&&active!=='settings'&&!allowed(active))close58()
 }
 window.addEventListener('storage',event=>{
  if(event.key===null||event.key===prefix58+key97){temporary=null;refresh()}
 })
 function dataReady(){
  const s=Feed27.live
  return !!(integrityGood58()&&!pageChanged27()&&!s.loading&&!s.busy&&!s.pending&&!s.blocked&&!s.fault&&
    (!s.web||document.documentElement.dataset.iprEdition==='valid')&&Feed27.active()===Feed27.installed())
 }
 function currentDay(){
  if(!dataReady()||official.date!==today()||!verifiedDay22()||!DayRates34.status98({date:today(),goods:[]}).confirmed)return false
  const entry=Feed27.live.cloud.log
  return !!(entry&&entry.day===official.date&&['published','unchanged'].includes(entry.status)&&
   Object.keys(entry.steps).length===15&&Object.values(entry.steps).every(s=>s.state==='ok'))
 }
 function reviewWatch(){
  if(!dataReady())return null
  try{return model.changes(watchLoad58(),trace58,new Set(watchHits27.map(r=>r.code)))}
  catch{return null}
 }
 function watch({body,live,message}){
  const rows=reviewWatch()
  const date=dateLabel(official.date)
  if(!rows){
   body.append(warn('Список или справочник ещё не проверены. Дождитесь загрузки и откройте раздел снова.','closed'));return
  }
  const changed=rows.filter(r=>r.changed.length)
  body.append(note('При открытии программы сверяем ставки, примечания и меры по сохранённым кодам. Список остаётся на устройстве.'))
  if(!currentDay())body.append(warn('Использована редакция от '+date+'. Изменения за сегодня могут отсутствовать.'))
  else body.append(line('b','','Дата сверки · '+date))
  if(!rows.length)body.append(note('Пока нет сохранённых кодов. Откройте карточку товара и добавьте код в список.'))
  else if(!changed.length)body.append(note('В доступной редакции различий не найдено. Кодов в списке — '+rows.length+'.'))
  else{
   body.append(line('h3','','Требуют проверки · '+changed.length+' из '+rows.length))
   for(const {code,changed}of rows.filter(x=>x.changed.length)){
    body.append(row(code,changed.map(s=>s==='code'?'Код отсутствует в редакции':s==='publication'?'Есть публикация':snapLabel58[s]).join(' · ')))
   }
  }
  body.append(button(rows.length?'Открыть мои коды':'Найти товар',()=>{
   if(!live())return
   close58(false)
   if(rows.length)watchOp58('myStars');else go('product')
  }))
  const draft=changed.length?'В «Импорт PRO» есть изменения по сохранённым кодам. Проверьте меры и даты в разделе «Мои коды».':
   'Проверьте доступную редакцию и сохранённые коды в «Импорт PRO».'
  const field=line('textarea')
  field.readOnly=true;field.value=draft;field.rows=4;field.spellcheck=false
  const tip=line('details','copy97')
  tip.append(line('summary','','Подготовить сообщение для Telegram'),
   note('В тексте нет кодов, сумм и данных поставки. Автоотправка отключена. Получателя выбираете вы.'),
   label('Текст сообщения',field),
   button('Скопировать текст',async()=>{
    if(!live())return
    try{
     await navigator.clipboard.writeText(draft)
     message('Текст скопирован. Вставьте его в нужный чат самостоятельно.','ok')
    }catch{
     field.focus();field.select()
     message('Текст выделен. Скопируйте его с помощью меню устройства.')
    }
   }))
  body.append(tip)
 }
 /*SURVEY109*/
 function catalogue({body,live,message}){
  if(!dataReady()){body.append(warn('Проверка справочника не завершена. Откройте этот раздел после проверки.','closed'));return}
  const todayOK=currentDay(),day=official.date,mark=Feed27.active()
  body.append(note('Коды и полные описания ТН ВЭД. Поставки, история, цены, ставки и контакты в файл не входят.'))
  body.append(row('Редакция',dateLabel(day)))
  const acknowledge=tick('Скачать архив за '+dateLabel(day),'Актуальность на сегодня не подтверждена.')
  if(!todayOK)body.append(acknowledge.field)
  const save=button('Скачать JSON',()=>{
   if(!live())return
   if(!dataReady()||official.date!==day||mark!==Feed27.active()||todayOK!==currentDay()||!todayOK&&!acknowledge.x.checked){
    message('Состояние базы изменилось. Откройте справочник заново.','closed');return
   }
   try{
    const count=Object.values(official.groups).reduce((n,g)=>n+Object.keys(g.rows).length,0)
    const file=model.catalogue(tnvedLookup,{day,current:todayOK,count})
    dl('TN-VED-'+day+'.json',JSON.stringify(file),'application/json')
    message('Файл подготовлен. Кодов в справочнике — '+file.count.toLocaleString('ru-RU')+'.','ok')
   }catch{message('Не удалось проверить состав справочника. Обновите программу.','error')}
  },true)
  if(!todayOK){
   save.disabled=true
   acknowledge.x.addEventListener('change',()=>{save.disabled=!acknowledge.x.checked})
  }
  body.append(save)
 }

 function hard(msg){throw new RangeError(msg)}
 function table(text,extended=false){
  if(text.length>1000000||new TextEncoder().encode(text).length>1000000||!text.trim()||/[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f-\u009f\ufffd]/.test(text))hard('Нужна таблица в UTF-8 до 1 МБ с заголовками и строками товаров.')
  const clean=text.replace(/^\uFEFF/,'').replace(/\r\n?/g,'\n').replace(/\n$/,'')
  if(clean.split('\n').length>(extended?5001:501))hard(extended?'Доступна сверка до 5 000 позиций.':'Сравнивайте не более 500 строк за раз.')
  try{return delimitedRows27(clean)}catch{hard('Не удалось разделить таблицу на строки. Скопируйте столбцы из Excel вместе с заголовками.')}
 }
 async function fileRows(file,extended=false){
  const excel=/\.xlsx$/i.test(file.name)
  if(!excel&&!/\.(csv|tsv)$/i.test(file.name))hard('Выберите файл XLSX, CSV или TSV.')
  if(!file.size||file.size>(excel?12000000:1000000))hard('Выберите непустой файл. Лимит XLSX — 12 МБ, CSV и TSV — 1 МБ.')
  const data=await file.arrayBuffer()
  if(data.byteLength!==file.size)hard('Файл прочитан не полностью. Откройте копию заново.')
  if(!excel){
   let txt
   try{txt=new TextDecoder('utf-8',{fatal:true}).decode(data)}
   catch{hard('Не удалось прочитать текст. Сохраните копию в UTF-8.')}
   if(extended&&!/[\t,;|]/u.test(txt)){
    const lines=txt.replace(/^\uFEFF/,'').replace(/\r\n?/g,'\n').trimEnd().split('\n')
    if(!lines.length||lines.length>5001||lines.some(x=>x.length>1000||/[\0\ufffd]/.test(x)))hard('Проверьте строки списка и сохраните в UTF-8.')
    return lines.map(x=>[x])
   }
   return table(txt,extended)
  }
  let book
  try{book=await loadBook18(data,extended?'proof271':true)}catch{hard('Книга не прошла проверку. Скопируйте значения на один чистый лист.')}
  // The shared sparse reader only needs cell values. A matching label in
  // a linked cell is not sufficient evidence for a packing-list comparison.
  // Re-read only small relationship files from the already checked archive.
  const relations=zipIndex18(data).entries.filter(x=>/\.rels$/i.test(x.name))
  if(relations.length>64||relations.reduce((n,x)=>n+x.u,0)>1000000)
   hard('В книге много связей. Скопируйте таблицу на один чистый лист.')
  for(const entry of relations){
   const {start,z,u,mode}=entry
   let stream=new Blob([new Uint8Array(data,start,z)]).stream()
   if(mode)stream=stream.pipeThrough(new DecompressionStream('deflate-raw'))
   const bytes=await new Response(stream).arrayBuffer()
   if(bytes.byteLength!==u)hard('Часть книги не прочитана. Сохраните отдельный лист.')
   const xml=new TextDecoder('utf-8',{fatal:true}).decode(bytes)
   if(/<!DOCTYPE|<!ENTITY/i.test(xml))hard('Сохраните отдельный лист без внешних связей.')
   const doc=new DOMParser().parseFromString(xml,'application/xml')
   if(doc.documentElement.localName!=='Relationships'||doc.getElementsByTagName('parsererror').length)
    hard('Не удалось проверить связи. Сохраните таблицу без ссылок.')
   for(const r of doc.documentElement.children){
    const mode=(r.getAttribute('TargetMode')||'Internal').trim()
    if(r.localName!=='Relationship'||mode!=='Internal'||
       /(?:hyperlink|externalLink|oleObject|connection|vbaProject)/i.test(r.getAttribute('Type')||'')||
       /^(?:[a-z][\w.+-]*:|[\\/]{2})/i.test((r.getAttribute('Target')||'').trim()))
      hard('В книге есть ссылка или внешний объект. Оставьте на отдельном листе только значения.')
   }
  }
  const sheets=book.bk?.worksheets
  if(book.external||!sheets||sheets.length!==1||sheets[0].state==='hidden'||sheets[0].state==='veryHidden')
   hard('Нужен один видимый лист без внешних связей. Сохраните отдельную копию.')
  const sh=sheets[0],n=sh.columnCount,m=sh.rowCount
  if(extended&&(n>80||m>5001||n<1||m<2||n*m>65000||sh.hasMerges||sh.spans44?.length))
   hard('Нужен один лист без объединений. До 5 000 позиций, 80 столбцов и 65 000 ячеек.')
  if(!extended&&(n>80||m>501||n<2||m<2||sh.hasMerges||sh.spans44?.length))hard('Уберите объединения. Нужны заголовки в первой строке, до 80 столбцов и 500 товаров.')
  const dataRows=[]
  if(extended)Object.defineProperty(dataRows,'sheet127',{value:sh.name})
  for(let c=1;c<=n;c++)if(sh.getColumn(c).hidden)hard('Проверьте скрытые столбцы. Сделайте их видимыми или удалите в копии.')
  for(let j=1;j<=m;j++){
   const r=sh.getRow(j)
   if(r.hidden)hard('Строка '+j+' скрыта. Проверьте её содержимое и сделайте видимой в копии.')
   const arr=[]
   if(extended)Object.defineProperty(arr,'numbers127',{value:new Set()})
   for(let i=1;i<=n;i++){
    const field=r.getCell(i),v=field.value
    if(v==null){arr.push('');continue}
    if(typeof v==='number'&&Number.isFinite(v)){
     if(extended)arr.numbers127.add(i-1)
     if(!Number.isSafeInteger(v)&&Number.isInteger(v))hard('Строка '+j+'. Сохраните длинные артикулы текстом.')
     const digits=String(field.numFmt||'')
     if(field.issue67||field.money67||field.day61)hard('Строка '+j+'. Число требует проверки. Сохраните значения без расчётных и специальных форматов.')
     if(/^0{2,32}$/.test(digits)&&Number.isSafeInteger(v)&&v>=0)arr.push(String(v).padStart(digits.length,'0'))
     else if(digits&&!/^(?:General|0(?:[.,]0+)?|#,##0(?:\.0+)?)$/i.test(digits))
      hard('Строка '+j+'. Уберите специальный числовой формат. Артикулы лучше хранить текстом.')
     else arr.push(String(v))
     continue
    }
    if(typeof v!=='string'||v.length>1000)hard('Строка '+j+'. Скопируйте только значения без формул, ссылок и примечаний.')
    arr.push(v)
   }
   dataRows.push(arr)
  }
  return dataRows
 }
 function invoiceCopy(){
  if(!own?.c?.rows||ask||loading||warning)hard('Откройте инвойс ещё раз или загрузите файл в это окно.')
  const cols=['Артикул','Количество','Нетто, кг']
  const part=own.c.rows.map(({p})=>[p.sku43,String(p.qty),p.kg?String(p.kg):''])
  if(part.some(x=>!x[0]))hard('В открытом инвойсе есть строки без артикулов. Для сверки загрузите таблицу с артикулами отдельно.')
  return [cols,...part]
 }
 function packing({body,message,live}){
  const info=note('Сопоставим строки по артикулу с учётом регистра и начальных нулей. Порядок строк может различаться.')
  const spec=line('details','copy97')
  spec.append(line('summary','','Какие столбцы нужны'),
    note('Первая строка — заголовки «Артикул» и «Количество» в штуках. Необязательно — «Нетто, кг» для всей строки. Без повторов и итоговых строк. Остальные столбцы не сравниваются.'),
    note('Можно вставить таблицу из Excel или открыть один лист XLSX до 12 МБ, CSV или TSV до 1 МБ в UTF-8. Лимит — 500 товаров.'))
  body.append(info,spec)
  const out=line('div','output97')
  let rev=0
  const reset=()=>{rev++;out.replaceChildren();message('')}
  const source=(caption,id)=>{
   const group=line('fieldset','input97')
   group.append(line('legend','',caption))
   const text=line('textarea');text.id=id+'Text97';text.rows=3;text.spellcheck=false;text.maxLength=1000001
   text.autocomplete='off'
   text.placeholder='Артикул · Количество'
   const file=line('input');file.id=id+'File97';file.type='file';file.accept='.xlsx,.csv,.tsv'
   const use=tick('Взять открытый инвойс'+(own?.demo||own?.learn58?' из примера':''),'')
   const available=id==='invoice'&&own?.c?.rows?.length&&!warning&&!loading&&!ask
   const fields=line('div','inputs97')
   const upload=line('label','picker97')
   const selected=line('span','','Выбрать файл')
   upload.append(selected,file)
   const remove=button('Убрать файл',()=>{
    file.value='';file.dispatchEvent(new Event('change'));file.focus()
   })
   remove.hidden=true
   file.addEventListener('change',()=>{
    const f=file.files[0]
    remove.hidden=!f
    selected.textContent=f?'Заменить · '+f.name:'Выбрать файл'
   })
   fields.append(upload,remove,label('Или вставить таблицу с заголовками',text))
   if(available){
    group.append(use.field)
    use.x.addEventListener('change',()=>{fields.hidden=use.x.checked;reset()})
   }
   text.addEventListener('input',reset)
   file.addEventListener('change',reset)
   group.append(fields)
   body.append(group)
   return async()=>{
    try{
     if(available&&use.x.checked)return invoiceCopy()
     if(file.files.length&&text.value.trim())hard('Оставьте один вариант ввода — файл или текст.')
     if(!file.files.length&&!text.value.trim())hard('Выберите файл или вставьте таблицу.')
     const rows=file.files.length?await fileRows(file.files[0]):table(text.value)
     model.parseRows(rows)
     return rows
    }catch(e){
     hard(caption+'. '+(e instanceof RangeError&&/^[А-ЯЁ]/.test(e.message)?e.message:'Не удалось прочитать значения. Проверьте формат.'))
    }
   }
  }
  const a=source('Инвойс','invoice'),b=source('Упаковочный лист','pack')
  const compare=button('Сверить товары',async()=>{
   if(!live()||compare.disabled)return
   reset()
   const mark=rev,valid=()=>live()&&mark===rev
   compare.disabled=true
   message('Проверяем таблицы на устройстве.')
   try{
    const left=await a()
    if(!valid())return
    const right=await b()
    if(!valid())return
    const s=model.compare(left,right)
    message('')
    const changed=s.issues.length
    const heading=line('h3','',changed?'Расхождений — '+changed:'Артикулы и количество совпадают')
    heading.tabIndex=-1
    out.append(heading,row('Инвойс · строк',String(s.invoice)),row('Упаковочный лист · строк',String(s.packing)),row('Общих артикулов',String(s.common)))
    if(!s.common)out.append(warn('Одинаковых артикулов нет. Сверьте регистр букв и начальные нули.'))
    else if(s.common!==s.massCount)out.append(warn('Масса проверена у '+s.massCount+' из '+s.common+' общих артикулов. Чтобы проверить остальные, укажите «Нетто, кг» в обеих таблицах.'))
    else out.append(note('Масса нетто сверена для всех общих артикулов.'))
    if(changed){
     const list=line('ul','differences97')
     for(const [sku,key,l,r]of s.issues){
      const li=line('li')
      li.append(line('strong','',sku),line('span','',key))
      if(l!==undefined)li.append(row('Инвойс',l),row('Упаковочный лист',r))
      list.append(li)
     }
     out.append(note('Проверьте эти строки в исходных файлах. Суммы и документы не менялись.'),list)
    }
    focus58(heading,'center')
   }catch(e){if(valid())message(e instanceof RangeError?e.message:'Проверка не завершена. Сверьте заголовки и строки.','error')}
   finally{if(live())compare.disabled=false}
  },true)
  body.append(compare,out)
 }

 // Totals are copied only after the same checks that guard the existing
 // exports. Nothing from a blocked screen or an unsaved preview is accepted.
 function readResult(){
  if(!dataReady()||!own||stage!==3||!active?.a?.r)hard('Нет готового результата.')
  const original=verifyResult58()
  const {a,q}=original,r=a.r,day=q.date,trial=!!(own.demo||own.learn58)
  const proof=Chain99.requireProof(q,r)
  const stamp=paymentDates45(q,trial)
  if(!date18(day)||day!==official.date||day>today()||own.q.date!==day||
    day<today()&&own.dateOk264!==today()||day===today()&&!currentDay()||
    q.goods.some(p=>tariffHold13(p.code,day)||p.code==='3912398500'))hard('Проверьте дату и ставки.')
  const input=DayRates34.bank(day)
  if(!input||input.date!==day||!date18(input.effective)||input.effective>day)hard('Проверьте курс.')
  const amounts={}
  for(const k of ['cash','tax','net','duty','fee','vat','buy','exc','guard','recycle','pre','post','bank','fin']){
   if(!Number.isFinite(r[k])||proof.amounts[k]?.value!==r[k])hard('Неполный результат.')
   const n=model.scalar(String(r[k]),2)
   if(n===null||n>999999999999999n)hard('Сумма требует проверки.')
   amounts[k]=n
  }
  if(amounts.tax!==amounts.vat+amounts.exc+amounts.guard+amounts.duty+amounts.fee)hard('Состав платежей требует проверки.')
  if(amounts.cash!==amounts.buy+amounts.pre+amounts.post+amounts.bank+amounts.fin+amounts.tax+amounts.recycle||
     amounts.net!==amounts.cash-(q.deduct==='Полностью'?amounts.vat:0n))hard('Бюджет и расходы не совпадают.')
  return {original,day,fx:proof.rates.length?input.effective:null,trial,disclaimer:stamp.disclaimer,archive:day<today(),n:a.n,
   fullDeduction:q.deduct==='Полностью',tech:!!a.tech.length,amounts}
 }
 function sameResult(prev){
  try{
   const now=readResult()
   return now.original===prev.original&&['day','fx','trial','archive','n','fullDeduction','tech'].every(k=>now[k]===prev[k])&&
    Object.keys(prev.amounts).every(k=>now.amounts[k]===prev.amounts[k])
  }catch{return false}
 }
 const rub97=n=>model.format(n,2)+'\u00a0₽'
 function ledger({body,k,live,message}){
  let copy
  try{copy=readResult()}catch{
   body.append(warn('Нужен открытый итог по инвойсу. Вернитесь к поставке, проверьте дату ДТ и устраните причины блокировки.','closed'))
   body.append(button('Перейти к инвойсу',()=>{if(live()){close58(false);go('invoice')}}))
   return
  }
  const {amounts:t,trial,archive,day,fx}=copy
  const title=trial?'Учебный пример':archive?'Архивный расчёт':'Предварительный расчёт'
  body.append(line('strong','',title),row('Дата ДТ и база',dateLabel(day)),fx?row('Курс ЦБ действует с',dateLabel(fx)):row('Пересчёт в рубли','Не нужен'),
   row('Бюджет поставки',rub97(t.cash)),row('В том числе платежи по ДТ',rub97(t.tax)))
  const current=()=>live()&&sameResult(copy)
  let resetPreview=()=>{}
  const close=()=>{resetPreview();if(live()){
   body.replaceChildren(warn('Результат изменился. Вернитесь к инвойсу и повторите проверку.','closed'));message('')
  }}
  function check(){
   if(!body.isConnected||!dialog.open){cleanUp();return}
   if(!current()){close();cleanUp()}
  }
  const handle=setInterval(check,2500)
  function cleanUp(){
   resetPreview();clearInterval(handle)
   dialog.removeEventListener('close',cleanUp)
   window.removeEventListener('pagehide',pageHide)
  }
  const pageHide=()=>resetPreview()
  dialog.addEventListener('close',cleanUp,{once:true})
  window.addEventListener('pagehide',pageHide)
  if(k==='case'){
   body.append(note('Сравните варианты дополнительных расходов после выпуска, например на хранение. Ставки, налоги и таможенная стоимость остаются прежними.'))
   const select=line('select')
   select.add(new Option('Добавить к бюджету','plus'))
   select.add(new Option('Учесть экономию','minus'))
   const amount=line('input');amount.type='text';amount.inputMode='decimal';amount.autocomplete='off';amount.maxLength=24
   amount.placeholder='0,00'
   const caption=row('Разница','Бюджет варианта')
   caption.classList.add('legend97');caption.hidden=true
   const rows=line('ol','variants97')
   rows.setAttribute('aria-label','Сравнение вариантов')
   const list=line('details','copy97')
   const field=line('textarea')
   field.autocomplete='off';field.spellcheck=false;field.rows=4;field.maxLength=3201
   const group=line('div','inputs97')
   const add=button('Добавить список',()=>{
    if(!current()){close();return}
    try{
     const preview=model.variants110(t.cash,t.buy+t.tax+t.recycle,field.value,100-rows.children.length)
     if(!current()){close();return}
     for(const sum of preview)append(sum)
     field.value='';list.open=false
     caption.tabIndex=-1;caption.focus()
     message('Добавлено вариантов — '+preview.length+'. Все они рассчитаны от исходного бюджета.','ok')
    }catch(e){message(e instanceof RangeError?e.message:'Сверьте суммы в списке.','error')}
   })
   field.addEventListener('input',()=>message(''))
   group.append(note('Одна сумма в строке, до 100 вариантов. Для экономии поставьте минус, для нового расхода — плюс.'),
    label('Изменения расходов, ₽',field),add)
   list.append(line('summary','','Вставить несколько вариантов'),group)
   function append(sum){
    const item=line('li')
    item.append(row((sum>t.cash?'+':'')+rub97(sum-t.cash),rub97(sum)))
    caption.hidden=false
    rows.append(item)
   }
   const compare=button('Добавить вариант',()=>{
    if(!current()){close();return}
    if(rows.children.length>=100){message('В списке уже 100 вариантов. Очистите его перед новым сравнением.');return}
    try{
     const minus=select.value==='minus'
     const result=model.variant(t.cash,amount.value,minus)
     if(minus&&result<t.buy+t.tax+t.recycle)hard('Экономия затрагивает товар или обязательные платежи. Проверьте сумму.')
     append(result)
     message('Вариант '+rows.children.length+'. Бюджет с изменением — '+rub97(result)+'. Исходный расчёт сохранён.','ok')
    }catch(err){message(err instanceof RangeError?err.message:'Уточните сумму.','error')}
   },true)
   amount.addEventListener('keydown',ev=>{if(ev.key==='Enter'&&!ev.isComposing){ev.preventDefault();compare.click()}})
   body.append(label('Действие',select),label('Сумма, ₽',amount),compare,list,caption,rows,
    button('Очистить сравнение',()=>{rows.replaceChildren();caption.hidden=true;amount.value='';field.value='';list.open=false;message('');amount.focus()}),
    note('Варианты сравниваются с исходным бюджетом. Они исчезнут при закрытии окна.'))
  }else{
   body.append(row('Себестоимость',rub97(t.net)),note('В сводку войдут суммы и даты. В ней не будет названий товаров, номеров документов, маршрута и контактов.'))
   // Only dates, state and verified aggregate numbers cross this boundary.
   let prepared
   const summary=async()=>{
    if(!current())throw Error()
    const bytes=prepared||await clientPDF({amounts:t,title,day,fx,tech:copy.tech,fullDeduction:copy.fullDeduction,
     example:copy.trial,archive:copy.archive,disclaimer:copy.disclaimer})
    if(!current())throw Error()
    prepared=bytes;return bytes
   }
   const save=button('Скачать PDF',async()=>{
    if(!current()){close();return}
    if(save.disabled||link.disabled)return
    save.disabled=true
    message('Готовим файл на устройстве.')
    try{
     const bytes=await summary()
     if(!current()){close();return}
     const name=trial?'Пример':archive?'Архив':'Расчёт'
     dl(name+' · сводка '+day+'.pdf',bytes,'application/pdf')
     journal99.push('client');autosave58(true)
     message('Сводка подготовлена. Перед передачей проверьте суммы и дату.','ok')
    }catch{if(live())message('Не удалось создать PDF. Проверьте загрузку программы и попробуйте ещё раз.','error')}
    finally{if(live())save.disabled=false}
   },true)
   // An expiring link is local to this browser. It never uses a URL on
   // the public site or a query string that could transport a calculation.
   let url='', timer, stamp=0
   const view=line('div','output97')
   const link=button('Подготовить ссылку для просмотра',async()=>{
    if(!current()){close();return}
    if(link.disabled||save.disabled)return
    link.disabled=true
    message('Готовим сводку без реквизитов.')
    const seq=++stamp
    try{
     const bytes=await summary()
     if(seq!==stamp)return
     if(!current()){close();return}
     if(!(bytes instanceof Uint8Array)||String.fromCharCode(...bytes.subarray(0,5))!=='%PDF-')throw Error()
     const blob=new Blob([bytes],{type:'application/pdf'})
     url=URL.createObjectURL(blob)
     const a=line('a','auditRef109','Открыть сводку в PDF')
     a.target='_blank';a.rel='noopener noreferrer';a.referrerPolicy='no-referrer';a.href=url
     const expires=performance.now()+300000
     a.addEventListener('click',e=>{
      if(seq!==stamp||!current()||performance.now()>=expires){
       e.preventDefault();resetPreview()
       if(!current())close()
       else message('Создайте ссылку заново.')
      }
     })
     const stop=button('Отключить ссылку',()=>{resetPreview();link.focus();message('Ссылка отключена. Сохранённые файлы остаются на устройстве.','ok')})
     view.append(a,note('Ссылка действует до пяти минут и только в этом браузере. После закрытия окна она отключится. Для другого устройства сохраните PDF.'),stop)
     timer=setTimeout(()=>{
      const inside=view.contains(document.activeElement)
      resetPreview()
      if(live()){if(inside)link.focus();message('Срок действия ссылки истёк. Подготовьте новую.')}
     },300000)
     link.hidden=true
     message('');a.focus()
    }catch{
     if(live()){resetPreview();message('Не удалось открыть сводку для просмотра. Сохраните PDF на устройство.','error')}
    }finally{if(live())link.disabled=false}
   })
   resetPreview=()=>{
    stamp++;clearTimeout(timer)
    if(url)URL.revokeObjectURL(url)
    url='';link.hidden=false;view.replaceChildren()
   }
   body.append(save,link,view)
  }
 }
 async function clientPDF({amounts:t,title,day,fx,tech,fullDeduction,example,archive,disclaimer}){
  const fonts=await loadPrint58()
  const {PDFDocument,rgb}=window.PDFLib
  const pdf=await PDFDocument.create({updateMetadata:false})
  pdf.registerFontkit(window.fontkit)
  const plain=await pdf.embedFont(fonts.regular)
  const bold=await pdf.embedFont(fonts.bold)
  pdf.setTitle('Импорт PRO · '+title+' · '+dateLabel(day))
  pdf.setSubject('Импорт PRO · редакция '+Feed27.active())
  pdf.setCreator('Импорт PRO');pdf.setProducer('Импорт PRO');pdf.setLanguage('ru-RU')
  const page=pdf.addPage([595.28,841.89])
  const ink=rgb(.06,.18,.24),quiet=rgb(.24,.34,.40),accent=rgb(.01,.34,.29),tint=rgb(.93,.97,.96),rule=rgb(.8,.87,.88),white=rgb(1,1,1)
  function draw(value,y,size=11,font=plain,color=ink,x=40,max=515,right=false){
   const text=String(value).replace(/\s/g,' ')
   let width=font.widthOfTextAtSize(text,size)
   while(width>max&&size>9){size-=.25;width=font.widthOfTextAtSize(text,size)}
   if(width>max)throw Error('width')
   page.drawText(text,{x:right?x-width:x,y:842-y,size,font,color})
  }
  const rect=(x,y,w,h,color)=>page.drawRectangle({x,y:842-y-h,width:w,height:h,color})
  const pair=(label,amount,y,strong=false)=>{
   draw(label,y,11,strong?bold:plain,ink,40,295)
   draw(rub97(amount),y,strong?13:11,strong?bold:plain,ink,555,203,true)
  }
  draw('Импорт PRO',48,14,bold,accent)
  draw(title,48,11,bold,quiet,555,322,true)
  rect(40,63,515,1,rule)
  draw('Бюджет поставки',104,25,bold)
  draw('Дата ДТ и база · '+dateLabel(day)+(fx?'     Курс ЦБ действует с '+dateLabel(fx):'     Без пересчёта валют'),129,11,plain,quiet)
  rect(40,151,515,99,accent)
  draw('Общая сумма с НДС',179,11,bold,white,58)
  draw(rub97(t.cash),223,29,bold,white,58,475)
  pair('Покупка товаров',t.buy,285)
  pair('Расходы, включая банк и финансирование',t.pre+t.post+t.bank+t.fin,313)
  pair('Утилизационный сбор',t.recycle,341)
  pair('Платежи по декларации',t.tax,369,true)
  rect(40,391,515,1,rule)
  draw('Из чего состоят платежи по ДТ',422,15,bold)
  pair('Ввозная пошлина',t.duty,451)
  pair('Специальные и защитные платежи',t.guard,476)
  pair('Акциз',t.exc,501)
  pair('Таможенный сбор',t.fee,526)
  pair('Ввозной НДС',t.vat,551)
  rect(40,578,515,84,tint)
  draw('Себестоимость',605,12,bold,ink,58)
  draw(rub97(t.net),605,15,bold,accent,537,245,true)
  draw(fullDeduction?'В расчёте принят полный вычет ввозного НДС.':'Полный вычет ввозного НДС не применялся.',638,10,plain,quiet,58,473)
  draw(example?'Это учебный пример. Для своей поставки откройте собственный инвойс.':
    archive?'Архивный расчёт. Не переносите эти суммы на другую дату.':'Суммы относятся к указанной дате регистрации декларации.',699,11,bold)
  if(tech)draw('Технологический сбор в указанные суммы не входит.',723,10,plain,quiet)
  draw('Перед подачей декларации проверьте коды, происхождение, льготы и документы.',747,10,plain,quiet)
  rect(40,767,515,1,rule)
  draw(disclaimer,791,10,plain,quiet,40,465)
  draw('1 / 1',791,10,bold,quiet,555,37,true)
  return pdf.save()
 }
 return Object.freeze({install,result,open})
})()
