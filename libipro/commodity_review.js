 // Read-only references for dated acts. A code alone never determines a rate or quota.
 const dossierRefs=[
  ['1813',2,'0201100001 0201202001 0201203001 0201205001 0201209001 0201300004','Свежая или охлаждённая говядина'],
  ['1813',2,'0202100001 0202201001 0202203001 0202205001 0202209001 0202301004 0202305004 0202309004','Замороженная говядина'],
  ['1760',5,'0701100000','Картофель семенной'],
  ['1760',6,'1001110000 1001911000 1001912000 1001919000','Пшеница на посев'],
  ['1760',6,'1002100000','Рожь на посев'],
  ['1760',6,'1003100000','Ячмень. Уточните, пивоваренный ли сорт'],
  ['1760',6,'1005101300 1005101500 1005101801 1005101809 1005109000','Кукуруза. Уточните, восковидная ли она'],
  ['1760',6,'1201100000','Соевые бобы на посев'],
  ['1760',6,'1205101000 1205900001','Семена рапса. Уточните, яровой ли это гибрид'],
  ['1760',7,'1206001000','Подсолнечник. Отдельно проверьте высокоолеиновые гибриды'],
  ['1760',7,'1209100000','Сахарная свёкла. Уточните, гибрид ли это'],
  ['1760',7,'0713101000','Горох на посев'],
  ['1773',1,'2503001000 2503009000','Сера'],
  ['1786',2,'2306300000','Подсолнечный шрот'],
  ['1786',3,'1001190000 1001990000','Пшеница'],
  ['1786',3,'1003900000','Ячмень'],
  ['1786',4,'1005900000','Кукуруза'],
  ['1782',2,'4415202000 4415209000','Деревянные поддоны']
 ]
 /*DECEMBER-PAGES*/
 const readingSource=/*PUBLIC-READING-ROWS*/
 const refIndex=new Map(),refNames=new Map(),refStates=new Map()
 {
  const byNumber=new Map(readingSource.map(x=>[x[1],x[0]]))
  const watch=receipt.reserve?.readingWatch
  if(watch)readingSource.map(x=>x[0]).sort().slice(0,watch.results.length).forEach((id,i)=>refStates.set(id,watch.results[i]))
  for(const [no,page,codes,name]of dossierRefs){
   const id=byNumber.get(no)
   if(!id)continue
   refNames.set(no,(refNames.get(no)||'')+' '+name)
   for(const code of codes.split(' '))refIndex.set(code,{no,id,page,name,code})
  }
 }
 function pointerMessage(r){
  /*DECEMBER-NOTES*/
  if(r.no==='1813')return 'Тарифная квота на 2027 год. Сверьте описание мяса, страну, период, выделенный объём и лицензию. Совпадения кода недостаточно. Ставка не меняется.'
  if(r.no==='1760')return 'Ввоз в 2027 году. Сверьте вид, сорт, страну регистрации оригинатора, цель и выделенный объём. Сопоставьте код и описание.'
  if(r.no==='1782')return 'В документе указана часть группы 4415 20. Уточните, как используется тара и распространяется ли на неё исключение.'
  return 'Акт касается вывоза из России. Для этой позиции проверьте продукт, направление, дату и исключения. Сумма ввоза по этой подсказке не меняется.'
 }
 function pointerState(r){
  const state=refStates.get(r.id)
  return state&&state!=='S'?'Повторная сверка PDF не подтвердила совпадение. Откройте актуальную публикацию.':''
 }
 function watchEdition(){
  return receipt.reserve&&receipt.day>='2026-12-28'&&receipt.edition==='fef676dc71964c50967f68896fe6edca2b0bc19eec2be9f3eb6eb51d4f8161ab'
 }
 function pointerBox(code){
  const r=refIndex.get(code)
  const box=el('section',null,'iprChoice')
  box.dataset.iproRoute=code
  box.dataset.iproPointer=r.id
  box.setAttribute('aria-label','Что проверить для кода '+code)
  box.append(el('strong',r.name,'iprh'),el('p',pointerMessage(r),'iprt'))
  const copied=r.no==='1807'?'02.01.2027':(r.id.startsWith('000120261228')?'29':'28')+'.12.2026'
  box.append(el('p','Копия по HTTP от '+copied+'. '+(pointerState(r)||'Сверьте оригинал.'),'iprt'))
  const doc=outdoor('https://publication.pravo.gov.ru/file/pdf?eoNumber='+r.id+'#page='+r.page,'№ '+r.no+' · PDF, стр. '+r.page)
  doc.setAttribute('aria-label','Постановление '+doc.textContent+' в новой вкладке')
  const links=el('div',null,'iprLinks')
  links.append(doc)
  box.append(links)
  return box
 }
