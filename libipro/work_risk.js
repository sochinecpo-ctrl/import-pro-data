// A checklist of available evidence, not a conclusion on customs value or admissibility.
const evidence127=(()=>{
 const {key,clean,get,id,day,point,roles,integer,fmt,digits,decimal,fail}=dossier127
 const notices={invoice:'Сверьте номера, валюту, количество и цену по каждой строке.',
  spec:'Сверьте заказ, модель, комплектацию и цену с контрактом.',contract:'Проверьте условия оплаты, поставки и договорные скидки.',
  packing:'Проверьте фасовку, места, нетто и брутто.',carriage:'Сверьте маршрут, номера контейнеров, пломбы и места.',
  china:'Сверьте производителя, первые шесть знаков при одинаковой версии HS и описание товара.',
  bank:'Подтвердите списания выпиской и проверьте авансы, доплаты и возвраты.',
  payment:'Сопоставьте назначения и фактические списания. Поручение само по себе не доказывает оплату.',
  control:'Проверьте исполнение обязательств по договору, если ведётся банковский контроль.',
  freight:'Разделите расходы до и после места ввоза. Исключите повторное включение фрахта.',
  dt:'Сверьте графы 20, 22, 23, 31, 33, 34, 35, 38, 41, 42, 44, 45, 46 и 47.',
  dts:'Проверьте метод, добавления, вычеты и распределение расходов.',
  technical:'Сопоставьте модель, назначение, состав и паспорт с описанием в ДТ.',
  permit:'Сверьте заявителя, изготовителя, срок, орган и применимость к конкретной модели.',
  originCert:'Уточните страну происхождения и основание, если заявлена льгота.'}
 const extras=['Прайс-лист изготовителя на дату заказа, коммерческое предложение и переписка об условиях цены.',
  'Подтверждение скидок, объёма заказа и взаимосвязи сторон, если она есть.',
  'Отдельные счета за перевозку, страхование, упаковку, услуги и лицензионные платежи, если они относятся к поставке.',
  'Документы об оплате или согласованной отсрочке и объяснение расхождений с предыдущими поставками.']
 function checklist(files){
  return Object.entries(notices).map(([role,why])=>{
   const docs=files.filter(d=>d.role===role)
   return {role,why,names:docs.map(d=>d.name),label:roles[role],state:!docs.length?'Не добавлен':
    docs.some(d=>!d.rows.length||d.warnings.length||d.xml&&!d.xml.known)?'Сверьте поля':'Файл добавлен'}
  })
 }
 function explanation(files,checks,reconciliation,prices){
  if(!files.length)fail('Сначала добавьте документы по этой поставке.')
  const availability=checklist(files)
  const out=['Проект пояснений о таможенной стоимости','Для внутренней проверки. Заполните скобки и подтвердите каждое утверждение до передачи.',
   '', 'В [таможенный орган]','От [декларант]','По запросу [номер и дата], ДТ [номер]','',
   'По поставке [товар и условия] цена согласована на основании [договор и спецификация]. Условия формирования цены и подтверждение оплаты — [описать со ссылками на документы].',
   'Включение расходов на перевозку, страхование и иные составляющие стоимости — [указать по документам].',
   '', 'Документы в рабочем комплекте']
  for(const x of availability.filter(v=>v.names.length))out.push('• '+x.label+' · '+x.names.join(', ')+' · '+x.state)
  out.push('','Проверить перед отправкой')
  for(const x of checks.filter(compare127.isIssue))out.push('• '+x.group+' · '+x.title+' — [пояснение и подтверждение].')
  for(const x of reconciliation.balances)out.push('• '+x.name+' · '+x.why+'. [Сверить назначение, сумму и дату.]')
  for(const x of prices.rows.filter(v=>v.direction==='Ниже'))out.push('• '+x.sku+' · цена ниже предыдущей сопоставимой. [Указать причину и основание.]')
  for(const x of availability.filter(v=>!v.names.length))out.push('• '+x.label+' — [приложить, если применимо, или объяснить отсутствие].')
  out.push(...extras.map(s=>'• '+s),'','[ФИО, полномочия, подпись и дата]','Комплект не направлялся в таможенный орган.')
  return out.join('\n')
 }
 function permits(files,when){
  const out=[]
  for(const d of files.filter(x=>['permit','originCert'].includes(x.role)))for(const r of d.rows){
   const read=k=>r.fields[k]?get(r,k):get(d.base,k)
   const a=read('from'),b=read('until'),why=[]
   if(a&&b&&a>b)why.push('Окончание раньше начала. Проверьте даты.')
   if(!a||!b)why.push('Срок по файлу неполный.')
   if(a&&a>when)why.push('Дата начала ещё не наступила.')
   if(b&&b<when)why.push('Указанный срок истёк.')
   if(b&&b>=when&&Date.parse(b)-Date.parse(when)<=30*86400000)why.push('До окончания не более 30 дней.')
   if(!read('agency'))why.push('Орган не определён. Статус не подтверждён.')
   if(!read('model')||!read('madeBy'))why.push('Проверьте модель и изготовителя в приложениях.')
   const fields={code:read('code')||'',rule:read('reg')||'',from:a||'',to:b||'',app:read('applicant')||'',
     maker:read('madeBy')||'',item:read('title')||'',body:read('agency')||'',model:read('model')||''}
   out.push({doc:d,r,number:read('permit'),from:a,until:b,model:read('model'),why,fields})
  }
  return out
 }
 async function permitCheck(data,when){
  if(!data.number)fail('В документе не найден номер. Откройте карточку и укажите его.')
  const db=await Eac24.load(),token=await Eac24.number(data.number)
  const rows=Eac24.lookup(db,token).sort((a,b)=>b.s.stamp.localeCompare(a.s.stamp))
  if(!rows.length)return {found:false,why:['Номер не найден в доступных изменениях ЕАЭС. Сверьте его в полном реестре.'],comparisons:[]}
  const first=rows.find(x=>x.s.stamp<=when)
  if(!first)return {found:false,why:['В журнале есть только более поздние записи. Для даты сверки нужен архив.'],comparisons:[]}
  if(first.ambiguous)return {found:false,why:['Номер повторяется в одном выпуске. Найдите нужную запись в реестре по заявителю и органу.'],comparisons:[]}
  const out=await Eac24.compare(first,data.fields)
  const evidence=await Eac24.issuer(db,first).catch(()=>null)
  const why=[...Eac24.caution(first,when)]
  if(!db.complete||first.s.stamp!==when)why.push('Срез не подтверждает состояние на выбранную дату.')
  if(!evidence?.linked||evidence.ambiguous||evidence.issues?.length)why.push('Связь с органом требует отдельной проверки.')
  if(out.some(x=>x.state==='different'))why.push('Есть несовпадения с полями в изменениях ЕАЭС.')
  why.push('Проверьте ограничения в России и применимость документа в официальном реестре.')
  return {found:true,stamp:first.s.stamp,why,comparisons:out}
 }
 function authority(row,when){
  const code=get(row,'code')
  if(!code||!/^\d{10}$/.test(code))return 'Уточните десятизначный код.'
  return tariffHold13(code,when)||''
 }
 function china(files){
  const left=files.filter(d=>d.role==='china'),right=files.filter(d=>d.role==='dt'&&(!d.xml||d.xml.known))
  const out=[]
  const links=new Map()
  for(const doc of right)for(const r of doc.rows)for(const field of ['sku','model','gtin']){
   if(!get(r,field))continue
   const token=field+':'+get(r,field)
   if(!links.has(token))links.set(token,[])
   links.get(token).push({r,doc})
  }
  for(const doc of left)for(const r of doc.rows){
   const hit=new Map()
   for(const field of ['sku','model','gtin'])for(const x of links.get(field+':'+get(r,field))||[])hit.set(x.r,x)
   const title=id(r)||'Нет идентификатора'
   if(hit.size!==1){out.push({title,doc,r,why:'Нет однозначной пары по модели, артикулу или GTIN.'});continue}
   const target=[...hit.values()][0],a=get(r,'code'),b=get(target.r,'code')
   const edition=get(r,'system')||get(doc.base,'system'),other=get(target.r,'system')||get(target.doc.base,'system')
   const signals=[]
   if(!a||a.length<6||!b||b.length!==10)signals.push('Недостаточно знаков для сверки.')
   else{
    signals.push(a.slice(0,6)===b.slice(0,6)?'Первые шесть знаков совпадают.':'Первые шесть знаков различаются.')
    if(!edition||edition!==other)signals.push('Сверьте редакцию HS в обеих странах.')
    if(a.slice(6)!==b.slice(6))signals.push('Национальные знаки сверяйте отдельно.')
   }
   for(const k of ['sku','model','brand','madeBy','power','quantity','unit','net','gross','origin']){
    const x=get(r,k),y=get(target.r,k)
    if(x&&y&&x!==y)signals.push(dossier127.titles[k]+' · '+x+' ≠ '+y+'.')
   }
   out.push({title,a,b,doc,r,target,why:signals.join(' '),questions:directory127.question(b||a||'')})
  }
  return out
 }
 return Object.freeze({checklist,explanation,extras,permits,permitCheck,authority,china})
})()
