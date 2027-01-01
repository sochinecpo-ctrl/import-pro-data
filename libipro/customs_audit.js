 // The XML reader is shared with the declaration checker. This view never
 // applies an edition, calculates a payment, saves an XML or uploads a file.
 function audit109({body,live,message}){
  const opener=line('label','picker97'),file=line('input')
  file.type='file';file.accept='.xml'
  opener.append(line('span','','Выбрать XML декларации'),file)
  const result=line('section','output97')
  result.id='auditFindings109'
  const diff=line('details','copy97'),out=line('div','output97')
  const ready=()=>live()&&dataReady()
  const ref=(s,href)=>{
   const a=line('a','auditRef109',s)
   a.href=href;a.rel='noopener noreferrer';a.target='_blank';a.referrerPolicy='no-referrer'
   return a
  }
  const list=(label,values)=>{
   const box=line('details','copy97')
   box.append(line('summary','',label+' · '+values.length))
   let count=0
   const more=button('Показать ещё',()=>paint())
   const paint=()=>{
    const block=line('p','note97',values.slice(count,count+50).join(', '))
    count+=50
    box.append(block)
    if(count<values.length)box.append(more)
    else more.remove()
    if(count>50){block.tabIndex=-1;block.focus()}
   }
   paint()
   return box
  }
  let version=0
  const clear=button('Очистить сверку',()=>{
   version++;file.value='';message('');result.replaceChildren()
   clear.hidden=true;file.focus()
  })
  clear.hidden=true
  function problem(t){
   const error=warn(t,'closed')
   error.setAttribute('role','alert')
   result.replaceChildren(error)
   message('')
  }
  function view(doc){
   if(doc.kind!=='ДТ'){
    problem('Открыта корректировка. Выберите исходный XML ДТ. Для КДТ используйте проверку документов.')
    return
   }
   const d=doc.co19.issueDate,day=today(),scope=model.coverage109(d,day)
   let match=null,why=''
   if(scope==='missing')why='В декларации нет однозначной даты. Проверьте дату в оригинале.'
   else if(scope==='future')why='Дата ДТ ещё не наступила. Проверьте документ.'
   else if(scope==='older')why='Дата выходит за три года, доступные в этом режиме. Проверьте выпуск вручную.'
   else if(!ready())why='Проверка файлов базы не завершена. Откройте сверку позже.'
   else{
    try{match=Editions27.inspect109(d,doc.co19.rows.map(r=>/^\d{10}$/.test(r.code)?r.code:null))}
    catch{why='Нет проверенного справочника за этот день. Сверьте коды с архивом ЕЭК.'}
   }
   const info=model.flags109(doc,match)
   const heading=info.special?'3912398500 · проверьте ставку':info.priority==='urgent'?'Есть вопросы к строкам ДТ':
    info.priority==='incomplete'?'Сверены поля и формулы XML':
    info.priority==='documents'?'Уточните документы о происхождении':'Перейдите к проверке документов'
   const head=line('h3','',heading)
   head.tabIndex=-1
   const nodes=[head,row('Дата ДТ',date18(d)?dateLabel(d):'Не прочитана'),
    row('Товаров',String(info.count)),row('Проверок в XML',String(info.checks))]
   if(why)nodes.push(warn(why+' Сверка с архивом недоступна.'))
   else nodes.push(row('Справочник кодов',dateLabel(d)))
   if(info.issues){
    nodes.push(warn('Расхождений в платежах — '+info.issues+'. Сопоставьте графы 47 и B с документами об уплате.'))
    if(info.payments.length)nodes.push(list('Товары для проверки платежей',info.payments))
    if(info.summary)nodes.push(note('Сверьте также итог по виду платежа в графе B.'))
   }else nodes.push(note('В проверенных формулах XML расхождений не найдено.'))
   if(info.missing.length)nodes.push(list('Уточните код в графе 33 у товаров',info.missing))
   if(info.absent.length)nodes.push(list('Кода нет в этой редакции. Проверьте товары',info.absent))
   if(info.held.length)nodes.push(list('Условия ставки требуют сверки у товаров',info.held))
   if(info.special)nodes.push(ref('3912398500 · решение ЕЭК № 13',Contract98.reason('tariff',d).href))
   if(info.trace.length)nodes.push(list('Сверьте графу 44 и происхождение у товаров',info.trace))
   const memo=line('details','copy97')
   memo.append(line('summary','','Что проверить перед корректировкой'),
    note('1. Сверьте описание, модель, код и страну с оригиналами. Проверьте разрешительные документы на дату ДТ.'),
    note('2. Сопоставьте таможенную стоимость, валюту и начисления с инвойсом и подтверждением оплаты.'),
    note('3. Подтвердите основания ставки и льгот. Выясните причину каждого расхождения до решения о КДТ.'))
   nodes.push(memo,note('Сверка не определяет правильность ставки и необходимость корректировки.'),
    ref('Открыть тариф ЕЭК',Contract98.url('tariff',d)),
    ref('Порядок внесения изменений в ДТ · решение № 289',Contract98.url('kdt',d)))
   result.replaceChildren(...nodes)
   head.focus();head.scrollIntoView({block:'nearest'})
  }
  file.addEventListener('change',async()=>{
   if(!live())return
   const f=file.files[0],n=++version
   file.value='';result.replaceChildren();message('')
   clear.hidden=!f
   if(!f)return
   if(!/\.xml$/i.test(f.name)||!f.size||f.size>15000000){
    problem('Не удалось открыть файл. Выберите полный XML ДТ до 15 МБ.');return
   }
   message('Сверяем строки на этом устройстве…')
   try{
    const buf=await f.arrayBuffer()
    if(!live()||n!==version)return
    if(buf.byteLength!==f.size)throw Error()
    const parsed=verifyXML18(decodeXML18(buf))
    if(!live()||n!==version)return
    message('');view(parsed)
   }catch{
    if(live()&&n===version)problem('Сверка не выполнена. Проверьте полноту XML и формат ИМ 40. Сложные начисления и льготы сверьте вручную.')
   }
  })
  diff.append(line('summary','','Сравнить две редакции кодов'))
  const days=[...new Set(Editions27.versions().filter(v=>!v.legacyTest&&!v.hold&&(!v.runtime||v.validated)&&model.coverage109(v.asOf,today())==='within').map(v=>v.asOf))].sort()
  if(days.length<2)diff.append(note('Для сравнения нужны два датированных выпуска. Проверьте наличие редакций позже.'))
  else{
   const picker=key=>{
    const select=line('select')
    for(const d of days)select.add(new Option(dateLabel(d),d))
    select.value=key
    select.addEventListener('change',()=>out.replaceChildren())
    return select
   }
   const a=picker(days.at(-2)),b=picker(days.at(-1))
   const run=button('Сравнить коды',()=>{
    if(!live())return
    out.replaceChildren()
    const left=a.value,right=b.value
    if(left>=right){out.append(warn('Выберите разные даты. Первая должна быть раньше второй.'));return}
    try{
     if(!ready()||[left,right].some(d=>model.coverage109(d,today())!=='within'))throw Error()
     const data=Editions27.compare109(left,right)
     const caption=line('strong','',dateLabel(left)+' → '+dateLabel(right))
     caption.tabIndex=-1
     out.append(caption,row('Было кодов',model.format(BigInt(data.from))),row('Стало кодов',model.format(BigInt(data.to))))
     if(!data.added.length&&!data.removed.length&&!data.edited.length)out.append(note('Строки кодов совпадают.'))
     if(data.added.length)out.append(list('Добавлены',data.added))
     if(data.removed.length)out.append(list('Исключены',data.removed))
     if(data.edited.length)out.append(list('Строка изменилась',data.edited))
     out.append(note('Сравниваются строки каталога, включая служебные отметки. Изменения ставок и применимость льгот сверяйте по первоисточнику.'),ref('Сверить с тарифом ЕЭК',Contract98.url('tariff',right)))
     caption.focus()
    }catch{out.append(warn('Не удалось подтвердить оба выпуска. Проверьте доступность справочников на выбранные даты.','closed'))}
   })
   out.setAttribute('aria-live','polite');out.id='changes109'
   const fields=line('div','inputs97')
   fields.append(label('Первая редакция',a),label('Вторая редакция',b),run,out)
   diff.append(fields)
  }
  body.append(note('ИМ 40 за последние три года. Сверим формулы XML и коды на дату ДТ. Без пересчёта и подачи.'),
    opener,note('Один XML до 15 МБ. Файл остаётся на устройстве.'),result,clear,diff)
 }
