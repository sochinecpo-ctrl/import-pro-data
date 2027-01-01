// All lookups use the installed and integrity-checked GitHub release.
// The search screen does not read or edit a declaration in the calculator.
const directory127=(()=>{
 const {clean,get,key,id,day,fail,point,roles}=dossier127
 const rank=index127()
 const names=[
  ['8508','пылесос','робот пылесос','робот-пылесос','vacuum cleaner','robot vacuum cleaner','roborock s8','xiaomi vacuum','扫地机器人','吸尘器','deerma vacuum'],
  ['854470','оптический кабель','волоконно-оптический кабель','оптоволокно','optical fibre cable','fiber optic cable','光缆'],
  ['8507','аккумулятор','батарея аккумуляторная','rechargeable battery','蓄电池'],
  ['8428','конвейер','ленточный конвейер','belt conveyor','带式输送机'],
  ['8418','холодильник','refrigerator','冰箱'],
  ['8504','трансформатор','transformer','变压器'],
  ['8525','видеорегистратор','dash camera','dashcam','行车记录仪'],
  ['8471','ноутбук','laptop','notebook computer','笔记本电脑'],
  ['8517','смартфон','smartphone','智能手机'],
  ['8541','светодиод','light emitting diode','发光二极管']
 ]
 const directory=names.flatMap(([code,base,...words])=>[base,...words].map(token=>({code,base,token:rank.normal(token)})))
 const questionMap=[
  [/^8508/,['Укажите потребляемую мощность в ваттах и объём пылесборника в литрах. Пришлите паспорт и фото шильдика.',
    'Please confirm the input power in watts and dust collector capacity in litres. Send the data sheet and a nameplate photo.',
    '请确认输入功率（瓦）和集尘容积（升），并提供技术规格书和铭牌照片。']],
  [/^8525/,['Есть запись сигнала от внешнего источника или только со встроенной камеры? Пришлите инструкцию.',
    'Can it record an external video signal or only the built-in camera? Please send the manual.',
    '能否录制外部视频信号，还是只能使用内置摄像头？请提供使用说明书。']],
  [/^854470/,['Встроен ли оптический кабель в грозозащитный трос или фазный провод? Пришлите чертёж сечения.',
    'Is the optical cable incorporated into a ground wire or phase conductor? Please send a cross section.',
    '光缆是否内置于架空地线或相导线中？请提供截面图。']],
  [/^8504/,['Уточните назначение, тип преобразования и номинальную полную мощность. Пришлите паспорт.',
    'Please confirm function, type of conversion and rated apparent power. Send the technical data sheet.',
    '请确认用途、变换方式和额定视在功率，并提供技术资料。']],
  [/^8428/,['Как перемещается груз? Уточните тип ленты или другого механизма и пришлите схему.',
    'How is the load moved? Please specify the belt or other mechanism and send a diagram.',
    '货物如何输送？请说明输送带或其他机构的类型，并提供示意图。']],
  [/^8418/,['Уточните назначение, температурный диапазон и конструкцию холодильной установки.',
    'Please specify the intended use, temperature range and design of the refrigeration unit.',
    '请说明制冷设备的用途、温度范围和结构。']],
  [/^8507/,['Пришлите марку, состав электролита, назначение и массу аккумулятора.',
    'Please confirm the battery model, electrolyte, intended use and weight.',
    '请提供蓄电池的型号、电解液成分、用途和重量。']]
 ]
 const question=code=>questionMap.find(([p])=>p.test(code))?.[1]||[
  'Уточните назначение, состав и отличительные характеристики товара. Пришлите техническое описание.',
  'Please confirm the intended use, composition and distinguishing features. Send the technical description.',
  '请确认产品的用途、成分和主要特征，并提供技术说明。']
 function current(op){
  if(!op.dataReady())fail('Справочник ещё не проверен. Повторите поиск после загрузки базы.')
  const db=Feed27.currentDB()
  if(!db?.items||!day(db.asOf)||db.asOf!==official.date)fail('Справочник кодов недоступен. Сверьте состояние базы.')
  return db
 }
 function limits(label,power,volume){
  const rule=/мощностью не более (\d+) Вт.*?объемом не более (\d+) л/iu.exec(label)
  if(!rule)return []
  return [[power,rule[1],'Мощность','Вт'],[volume,rule[2],'Пылесборник','л']].map(([value,max,title,unit])=>{
   const n=dossier127.decimal(value,4,true)
   const known=n!==null&&Number(n)>0
   const exceed=known&&Number(n)>Number(max)
   return {exceed,known,message:title+' · '+(known?dossier127.fmt(n):'уточнить')+' '+unit+' · в описании не более '+dossier127.fmt(max)+' '+unit}
  })
 }
 function features(text){
  const s=clean(text)
  const units=(r,mul)=>{const m=r.exec(s);if(!m)return ''
   const d=dossier127.decimal(m[1],4,true)
   return d?String(Number(d)*mul):''
  }
  return {power:units(/(\d+(?:[.,]\d+)?)\s*(?:кВт|kW|千瓦)(?!\p{L})/iu,1000)||units(/(\d+(?:[.,]\d+)?)\s*(?:Вт|W|瓦)(?!\p{L})/iu,1),
   volume:units(/(?:пылесборник[а-я]*|dust (?:bin|collector|container)|集尘\p{L}{0,4})[^\d]{0,23}(\d+(?:[,.]\d+)?)\s*(?:л|L|升)(?!\p{L})/iu,1)}
 }
 function candidates(db,q,api){
  const t=rank.normal(q)
  if(t.length<2||t.length>470)fail('Введите название, модель или от 2 до 10 цифр кода.')
  const digits=t.replaceAll(' ','')
  const numeric=/^\d{2,10}$/.test(digits)
  const first=numeric?null:directory.find(x=>x.token===t)||directory.find(x=>t.includes(x.token)&&x.token.length>3)
  const best=first||(!numeric&&new api.Fuse(directory,{keys:['token'],threshold:.27,ignoreLocation:true}).search(t,{limit:1})[0]?.item)
  const prefix=numeric?digits:best?.code
  const pool=Object.keys(db.items).filter(k=>/^\d{10}$/.test(k))
  const list=prefix?pool.filter(c=>c.startsWith(prefix)):
   new api.Fuse(pool.map(code=>({code,name:db.items[code].name})),{keys:['name'],ignoreLocation:true,threshold:.29,ignoreFieldNorm:true,minMatchCharLength:3})
    .search(t,{limit:18}).map(x=>x.item.code)
  return {codes:list.slice(0,18),size:list.length,mode:numeric?'Код или его начало':best?'Ориентир по словарю · '+best.base:'Поиск по описанию',
   prefix,practice:best?.base||t,num:numeric}
 }
 function details(db,code,at){
  const entry=db.items[code]
  const reason=tariffHold13(code,at)
  let evidence
  if(code===scope39.old||scope39.new.includes(code))evidence=scope39.decision
  if(code==='3912398500')evidence=proof13.law
  if(code==='3215110000')evidence=/*INK127*/null
  const file=db.documents['gr'+code.slice(0,2)]?.evidence
  const url=entry&&file?file.split('#')[0]+(entry.page?'#page='+entry.page:''):''
  const fts=db.classification.rows.filter(r=>r[0]===code)
  const notes=(entry?.notes||[]).map(n=>({n,text:db.notes[n]?.description||''}))
  return {code,entry,reason,evidence,url,fts,notes}
 }
 function dates(){
  return [...new Set(Editions27.versions().filter(v=>!v.legacyTest&&!v.hold&&(!v.runtime||v.validated)&&day(v.asOf)&&v.asOf<=today()).map(v=>v.asOf))].sort()
 }
 function compare(dates){
  const [a,b]=dates||[]
  if(!a||!b||a>=b)return null
  const result=Editions27.compare109(a,b)
  return new Map([...[...result.added].map(c=>[c,'Добавлен']),...[...result.removed].map(c=>[c,'Исключён']),...[...result.edited].map(c=>[c,'Строка изменилась'])])
 }
 function alerts(db,items,when,changes=null){
  if(!day(when))fail('Проверьте дату сопоставления.')
  const cache=new Map()
  if(!items.length||items.length>5000)fail('Нужно от 1 до 5 000 позиций.')
  return items.map(({code,title},index)=>{
   if(!/^\d{10}$/.test(code||''))return {code,title,index,status:'Сверьте код',lines:['Нет десятизначного кода. Проверьте исходную строку.'],links:[]}
   if(!cache.has(code)){
    const product=db.items[code],lines=[],links=[]
    const hold=tariffHold13(code,when)
    if(hold)lines.push(hold)
    if(code===scope39.old||scope39.new.includes(code)){
     links.push(scope39.decision)
     if(code===scope39.old&&when>=scope39.since)lines.push('Варианты по решению № 150 · '+scope39.new.join(' или ')+'. Выбор по конструкции, без автозамены.')
    }else if(code==='3912398500')links.push(proof13.law)
    if(!product)lines.push('В справочнике на '+dateLabel(db.asOf)+' код не найден.')
    if(changes?.has(code))lines.push('Между редакциями · '+changes.get(code)+'.')
    const event=(end,label,docs,prefix='')=>{
     if(!day(end))return
     const days=(Date.parse(end)-Date.parse(when))/86400000
     if(days>90)return
     lines.push((days<0?'Истёк срок':days===0?'Срок сегодня':days<=14?'В ближайшие 14 дней':'В ближайшие 90 дней')+
       ' · '+label+' · '+dateLabel(end)+(prefix?' · '+prefix:'')+'. Проверьте последующие решения.')
     for(const k of docs||[]){
      const url=db.documents[k]?.evidence
      if(url&&links.length<8&&!links.includes(url))links.push(url)
     }
    }
    for(const rate of product?.rates||[])if(rate.kind==='duty')event(rate.end,'условие ЕТТ'+(rate.note?' · примечание '+rate.note:''),rate.docs)
    for(const [token,v] of Object.entries(db.measures||{})){
     if(!v.codes?.some(k=>code.startsWith(k)))continue
     event(v.end,'мера '+token,v.docs,(v.origin||[]).join(', '))
    }
    cache.set(code,{lines,links,status:hold?'Итог закрыт':lines.length?'Сверить':'Нет сигнала в срезе'})
   }
   return {code,title,index,...cache.get(code)}
  })
 }
 return Object.freeze({current,candidates,details,question,rank,alerts,limits,features,dates,compare})
})()
