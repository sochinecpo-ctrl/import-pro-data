 // Dated cross-references only. The saved commodity, rate and assessment date are never changed here.
 const timeMap=/*PERIOD-INDEX*/
 const calendarCSS=el('style',null)
 calendarCSS.textContent=[
  '.iprBox.iprBox .iprBody .iprPortal a.iprPlan{width:100%;display:grid;grid-template-columns:minmax(0,1fr) 16px;gap:2px 8px;text-decoration:none;padding:10px 11px;margin:6px 0 8px;background:#f3f8f8;border:1px solid #d0e2e4;border-radius:10px;letter-spacing:normal}',
  '.iprBox.iprBox .iprBody .iprPortal a.iprPlan:focus-visible{outline:3px solid #005f82;outline-offset:-3px}',
  '.iprBox.iprBox .iprBody .iprPortal a.iprPlan span{grid-column:1;display:block;padding:0;margin:0;color:#075247;white-space:normal;font:650 14px/1.4 system-ui,sans-serif;text-align:left}',
  '.iprBox.iprBox .iprBody .iprPortal a.iprPlan span:first-child{font-size:13px;color:#345262;font-variant-numeric:tabular-nums}',
  '.iprBox.iprBox .iprBody .iprPortal a.iprPlan:after{content:"↗";grid-row:1/3;grid-column:2;align-self:center;font-size:17px;color:#075247}',
  '.iprBox.iprBox .iprBody .iprPortal a.iprPlan:hover{background:#e4f2f0;border-color:#6da99f}',
  '.iprBox.iprBox .iprBody .iprPortal .iprDates{display:block;margin:14px 0 2px;font-size:14px;color:#183d51;text-align:left}'
 ].join('\n')
 document.head.append(calendarCSS)
 function planRow(link,top,heading){
  link.classList.add('iprPlan')
  link.setAttribute('aria-label',top+' · '+heading+' · в новой вкладке')
  link.replaceChildren(el('span',top),el('span',heading))
  return link
 }
 const noteURL='https://eec.eaeunion.org/comission/department/catr/ett/ru.2022/%D0%9F%D1%80%D0%B8%D0%BC%D0%B5%D1%87%D0%B0%D0%BD%D0%B8%D1%8F%20%D0%BA%20%D0%95%D0%A2%D0%A2_01.11.2026.pdf'
 const audioCodes=['8518220001','8518220009']
 const isBar=k=>audioCodes.includes(k)||k==='851822000'||k==='soundbar'
 const rod='7002201000'
 const periodMap=new Map(),tyreCodes=new Set(['4011201000','4011209000','8708709909'])
 for(const entry of timeMap.notes)for(const k of entry[5])periodMap.set(k,entry)
 const expiresInDecember={
  '3906909003':'Суперабсорбенты для подгузников',
  '6302210000':'Постельное бельё с рисунком из хлопчатобумажной пряжи',
  '2830100000':'Сульфиды натрия',
  '3912398500':'Простые эфиры целлюлозы',
  '8408209904':'Двигатели для сборки отдельных грузовых автомобилей'
 }
 function timeLink(key,label='',node=''){
  const [path,number,signed]=timeMap.acts[key]
  const a=outdoor('https://docs.eaeunion.org/documents/'+path+'/',label||'Решение № '+number+' от '+d(signed))
  a.setAttribute('aria-label',a.textContent.replace(' ↗','')+' · ЕЭК, новая вкладка')
  if(node)a.dataset.iprNode=node
  return a
 }
 function periodBox(code){
  const box=el('section',null,'iprChoice')
  box.dataset.iproRoute=code
  box.dataset.iproPeriod=code
  box.setAttribute('aria-label','Сроки и условия для кода '+code)
  const line=t=>box.append(el('p',t,'iprt'))
  const title=t=>box.append(el('strong',t,'iprh'))
  const links=el('div',null,'iprLinks')
  if(code==='3912398500'){
   const x=proof13
   title(x.brief)
   line(x.details)
   line(x.letter+'. В копии письма указаны 5% с исключениями по Договору о ЕАЭС.')
   links.append(timeLink('10520',x.number),outdoor(x.app,x.caption),outdoor(x.tariff,x.group))
  }else if(code===rod){
   title('Прутки из оптического стекла')
   line('Для применения решения № 93 проверьте дату вступления в силу связанного решения Совета ЕЭК. Одной даты 16.08.2026 недостаточно.')
   line('В распоряжении № 111 приведён проект. В подборке на 28.12.2026 срок не подтверждён. До сверки нельзя полагаться ни на нулевую ставку, ни на базовую.')
   links.append(outdoor('https://docs.eaeunion.org/documents/463/10802/','Условие · решение № 93'),outdoor('https://docs.eaeunion.org/documents/464/10806/','Проект · распоряжение № 111'))
  }else if(isBar(code)){
   box.dataset.iprAudio=''
   if(code==='soundbar')box.setAttribute('aria-label','Состав комплекта «саундбар»')
   const [,,,,date]=timeMap.acts['11121']
   title('Саундбар · проверьте комплект')
   line('Решение № 164 опубликовано 18.12.2026. В карточке указано вступление в силу '+d(date)+'.')
   line('Сверьте розничный комплект для проводного или беспроводного подключения. В панели не менее двух динамиков в одном корпусе, сабвуфер в отдельном. В набор входят пульт, крепление на стену и цифровой оптический кабель.')
   line('В решении указаны 9 знаков — 8518 22 000. Для выбора 10-го уточните, предназначен ли товар для гражданских воздушных судов. Программа не меняет код и сумму.')
   links.append(timeLink('11121','Полные условия · № 164'))
  }else if(tyreCodes.has(code)){
   const wheels=code==='8708709909'
   title(wheels?'Колесо в сборе с шиной?':'Сверьте условия для грузовых шин')
   if(wheels){
    line('Если на колесе установлена грузовая шина из Китая, проверьте её описание в деле АД-18. Один код колеса не подтверждает применимость меры.')
   }else{
    line('Проверьте страну происхождения, производителя, посадочный диаметр, индексы нагрузки и скорости, назначение и исключения.')
    links.append(timeLink('11124','Таиланд и Вьетнам · № 167'))
   }
   line('Для даты с '+d(timeMap.acts['11125'][4])+' отдельно проверьте '+(wheels?'продление меры для Китая.':'решение по каждой стране. Это разные меры.'))
   links.append(timeLink('11125','Китай · № 168'))
   const ref=outdoor('https://docs.eaeunion.org/documents/292/1947/','Основание по Китаю · № 154')
   links.append(ref)
   line('Сведения ЕЭК от 28.12.2026. Сумма не меняется.')
  }else{
   const [n,page,start,end,acts]=periodMap.get(code)
   const expired=nowDay()>end
   title((expired?'Срок по примечанию истёк ':'Срок по примечанию до ')+d(end)+(expired?'':' включительно'))
   if(expiresInDecember[code])line(expiresInDecember[code]+'.')
   line('В примечании '+n+' к тарифу ЕАЭС указан период с '+d(start)+' по '+d(end)+'. Для другой даты заново сверьте редакцию и условия.')
   for(const key of acts){
    const [,number,,published,effective,hasNote]=timeMap.acts[key]
    line('Решение № '+number+' опубликовано '+d(published)+'. В карточке дата вступления в силу — '+d(effective)+'.'+
     (effective>start?' В документе отдельно указан более ранний период применения.':hasNote?' Прочитайте оговорку в карточке.':''))
    links.append(timeLink(key))
   }
   links.append(outdoor(noteURL+'#page='+page,'Примечание '+n+' · PDF, стр. '+page))
   line('По материалам от 28.12.2026. Условия для вашей поставки требуют проверки.')
  }
  box.append(links)
  return box
 }
 function january(body){
  const panel=el('details',null,'iprPortal iprJanuary')
  if(body.querySelector('.iprJanuary')?.open)panel.open=true
  const heading=el('summary','Перед поставкой в январе 2027 года')
  heading.dataset.iprNode='calendar-january'
  panel.append(heading)
  const p=t=>panel.append(el('p',t,'iprLine'))
  p(proof13.limits)
  for(const [code,name]of Object.entries(expiresInDecember)){
   if(code==='3912398500'){
    panel.append(planRow(timeLink('10520','','end-'+code),showCode(code)+' · № 13',proof13.flag))
    continue
   }
   const [, , , , [id]]=periodMap.get(code)
   panel.append(planRow(timeLink(id,'','end-'+code),showCode(code)+' · № '+timeMap.acts[id][1],name))
  }
  panel.append(el('strong','Другие даты для проверки','iprDates'))
  for(const [id,label] of [
   ['11058','СИТЕС · дикая фауна и флора · раздел 2.7'],
   ['11059','Интерфейсы пациента для лазерной системы'],
   ['11088','Изменения в списках I и II · раздел 2.12'],
   ['11089','Прессованная решётка'],
   ['11121','Саундбар в комплекте'],
   ['11124','Грузовые шины из Таиланда и Вьетнама'],
   ['11125','Грузовые шины из Китая']
  ]){
   const [,number,,,from]=timeMap.acts[id]
   panel.append(planRow(timeLink(id,'','jan-'+id),d(from)+' · № '+number,label))
  }
  p('Это выборка по документам на 28.12.2026. Введите десятизначный код в разделе «Товар и код», чтобы увидеть подсказку. Дата и расчёт останутся прежними.')
  return panel
 }

 // Static reading pointers, linked only by the document ID in this run's tax list.
 const taxRefs={
  '0001202612280022':['414','Статьи 146 и 165 НК РФ. Сверьте операцию и статус участника. Для статей 1–3 закона установлен отдельный срок.',17,47],
  '0001202612280030':['418','Статьи 284 и 427 НК РФ. Разделите дату вступления в силу и налоговые периоды по прибыли.',1,6],
  '0001202612280033':['421','Статья 149 НК РФ. Сверьте точный подпункт, период и характер операции. У поправок несколько сроков.',3,40],
  '0001202612280113':['449','Проверьте госпошлину при обращении в суд. Она не прибавляется к платежам за ввоз.',2,3]
 }
 function taxGuide(view,body,ids){
  const matches=ids.filter(k=>Object.hasOwn(taxRefs,k))
  if(!matches.length)return
  const group=el('details',null,'iprAmend iprTaxReading')
  if(body.querySelector('.iprTaxReading')?.open)group.open=true
  const head=el('summary','Где в законах искать сроки')
  head.dataset.iprNode='tax-pointers'
  group.append(head,el('p','Законы от 28.12.2026. Страницы взяты из архива правового портала (HTTP). Второе издание — «Парламентская газета». Проверьте сроки и условия. Новая ставка не подставлена.','iprLine'))
  for(const id of matches){
   const [no,text,article,date]=taxRefs[id]
   const block=el('section',null)
   const pair=receipt.reserve?.taxCopies?.[id]||[]
   const [first,paper,doc]=pair
   const problem={title:'Заголовок изменился.',different:'PDF на портале изменился.'}[first]||
    (paper==='different'?'Реквизиты в «Парламентской газете» отличаются.':doc==='different'?'PDF в «Парламентской газете» отличается от архива портала.':'')
   const unreliable=!!problem
   block.append(el('strong',(unreliable?'Архив · закон':'Закон')+' № '+no+'-ФЗ','iprDates'))
   if(pair.length){
    const extra={missing:'В подборке издания нет этой карточки.',waiting:'У издания пока нет подборки за эту дату.',
     same:doc==='unread'?'В издании совпали реквизиты. PDF не получен.':doc==='same'?'PDF издания совпал с архивом.':'В издании совпали дата, номер и название.'}
    const msg=problem?problem+' Сверьте полный текст.':
     first==='same'&&doc==='same'?'У портала и «Парламентской газеты» совпали дата, номер, название и PDF.':
     (first==='same'?'Указатель и файл совпали с архивом портала. ':'Повторно получить PDF с портала не удалось. ')+extra[paper]
    const note=el('p',msg,'iprLine')
    note.dataset.iprLaw=id
    block.append(note)
   }
   if(unreliable){
    const direct=outdoor('https://publication.pravo.gov.ru/document/'+id,'Открыть карточку закона')
    direct.dataset.iprNode='tax-card-'+id
    block.append(direct)
    group.append(block)
    continue
   }
   block.append(el('p',text,'iprLine'))
   for(const [page,title]of [[article,'Какие нормы изменены'],[date,'Когда применяются изменения']]){
    const link=outdoor('https://publication.pravo.gov.ru/file/pdf?eoNumber='+id+'#page='+page,'PDF')
    link.dataset.iprNode='tax-page-'+id+'-'+page
    block.append(planRow(link,no+'-ФЗ · PDF, стр. '+page,title))
   }
   group.append(block)
  }
  view.append(group)
 }
