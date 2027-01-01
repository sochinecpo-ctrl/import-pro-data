// Local XML screening only. The independent arithmetic validator is the existing IM 40 reader.
// No entitlement, submission, replacement of a code, or use of document values as current rates.
const declaration127=(()=>{
 const {fail,clean,source,put,get,row,point,integer,digits,fmt,display,day,roles}=dossier127
 const common={sender:'2',receiver:'8',departure:'15',origin:'16',terms:'20',place:'20',total:'22',currency:'22',rate:'23'}
 const item={title:'31',brand:'31',model:'31',sku:'31',code:'33',origin:'34',gross:'35',preference:'36',net:'38',
    quantity:'41',unit:'41',amount:'42',permit:'44',customs:'45',stat:'46',paid:'47'}
 const at=(n,local)=>n?Array.from(n.children).filter(x=>x.localName===local):[]
 const descendants=(n,local)=>n?[...n.getElementsByTagNameNS('*',local)]:[]
 const one=(n,key)=>{const a=at(n,key);return a.length===1?a[0]:null}
 const val=n=>n&&!n.children.length?clean(n.textContent):''
 const v=(n,k)=>val(one(n,k))
 const attr=(n,k)=>n?.getAttribute(k)||''
 const sys='Структура XML не поддерживается. Нужен полный документ ДТ, КДТ или ДТС-1 ЕАЭС.'
 const rub=x=>attr(x,'currencyCode')==='643'
 function parse(doc,text,validate){
  if(!text||text.length>15000000||/<!doctype|<!entity|<\?(?!xml\s)|[\x00-\x08\x0b\x0c\x0e-\x1f\u202a-\u202e\u2066-\u2069]|<\s*(?:[\w.-]+:)?(?:include|import)\b/i.test(text))
    fail('Нужен XML без подключаемых файлов, управляющих символов и команд.')
  if(text.indexOf('<')<0||text.split('<',280001).length>=280001||validate(text)!==true)fail('XML обрезан, слишком велик или содержит ошибку разметки. Сохраните его заново.')
  const xml=new DOMParser().parseFromString(text,'application/xml'),root=xml.documentElement
  if(xml.doctype||xml.getElementsByTagNameNS('*','parsererror').length)fail(sys)
  const dts=root.localName==='CustomsValueDeclaration'
  if(!dts&&root.localName!=='GoodsDeclaration')fail(sys)
  const ns=root.namespaceURI||''
  const spec=dts?/^urn:EEC:R:038:CustomsValueDeclaration:v1\.(?:[0-6])\.[0-3]$/:/^urn:EEC:R:055:GoodsDeclaration:v1\.[012]\.0$/
  const kind=dts?'dts':at(root,'GDCGoodsQuantity').length?'kdt':'dt'
  const ship=dts?root:one(root,'GDGoodsShipmentDetails')
  if(!ship)fail(sys)
  const rows=at(ship,dts?'CVDGoodsItemDetails':'GDGoodsItemDetails')
  if(!rows.length||rows.length>1000)fail('Для сверки нужен один XML с 1–1 000 товарных позиций.')
  const nodes=[root,...root.getElementsByTagName('*')]
  if(nodes.length>140000)fail(sys)
  const locations=new Map(),lines=[]
  let foreign=false
  for(const n of nodes){
   const uri=n.namespaceURI||''
   if(uri!==ns&&!/^urn:EEC:M:(?:CA:)?(?:Simple|Complex)DataObjects:v\d{1,2}\.\d{1,2}\.\d{1,2}$/.test(uri))foreign=true
   const path=[n.localName]
   // Limit actual nesting independently of the abbreviated display path.
   let depth=1
   for(let q=n.parentElement;q&&q!==root;q=q.parentElement){
    if(++depth>32)fail(sys)
    if(path.length<=3)path.unshift(q.localName)
   }
   if(n.attributes.length>60||n.localName.length>150)fail(sys)
   const text=val(n)
   if(text.length>3000)fail('В XML есть слишком длинное поле. Сверьте его вручную.')
   if(text){
    lines.push(path.join(' / ')+' · '+text+['currencyCode','measurementUnitCode','unitCode'].map(k=>attr(n,k)?' ['+attr(n,k)+']':'').join(''))
    locations.set(n,source('Поле XML',lines.length))
   }
  }
  doc.pages.push({name:'Поля XML',lines,xml:true})
  const src=(n,path)=>({...locations.get(n)||source('XML',1),path:path||n?.localName})
  const info=doc.xml={kind,ns,known:spec.test(ns)&&!foreign,arithmetic:false,complete:false,dts,checks:[],errors:[],findings:[],pays:[],bundles:[]}
  doc.role=kind
  const bad=t=>{if(!info.errors.includes(t))info.errors.push(t)}
  if(!info.known)bad('Версия или пространство имён не подтверждены. Доступно только чтение полей.')
  const link=one(root,'CustomsDeclarationIdDetails')
  const ident=['CustomsOfficeCode','DocCreationDate','CustomsDocumentId'].map(k=>v(link,k))
  if(/^(?!0{8}$)\d{8}$/.test(ident[0])&&!!ident[1]&&day(ident[1])===ident[1]&&/^(?!0{7}$)\d{7}$/.test(ident[2]))info.token=JSON.stringify(ident)
  if(ident[0])put(doc.base,'office',ident[0],src(one(link,'CustomsOfficeCode')))
  info.day=day(ident[1])
  if(info.day)put(doc.base,'day',info.day,src(one(link,'DocCreationDate')))
  const read=(r,key,parent,tag,mode='')=>{
   const nodes=at(parent,tag)
   if(!nodes.length)return
   if(nodes.length!==1||!val(nodes[0])){bad('Повтор или неполное поле '+tag+'.');return}
   const n=nodes[0],text=val(n)
   put(r,key,text,src(n),true)
   const c=r.fields[key]
   if(!c)return
   const issue=reason=>{c.reason=reason;c.v=null}
   if(mode==='rub'&&!rub(n))issue('Не подтверждена валюта 643')
   if(mode==='usd'&&!['USD','840'].includes(attr(n,'currencyCode')))issue('Проверьте валюту статистической стоимости')
   if(mode==='ccy'){
    const code=attr(n,'currencyCode')
    if(code)put(r,'currency',code,src(n))
    else issue('Нет кода валюты')
   }
   if(mode==='kg'){
    const units=['measurementUnitCode','unitCode','measureUnitCode'].filter(k=>n.hasAttribute(k)).map(k=>attr(n,k))
    if(!units.length||units.some(u=>!['KGM','166'].includes(u)))issue('Масса в кг не подтверждена')
   }
   if((mode||key==='quantity'||key==='cartons')&&!/^\d+(?:\.\d+)?$/.test(text))issue('Неверный формат числа XML')
  }
  function terms(r,p){
   const n=one(p,'DeliveryTermsDetails')
   read(r,'terms',n,'DeliveryTermsCode')
   read(r,'place',n,'PlaceName')
  }
  function country(r,k,p,tag){
   const n=one(p,tag)
   read(r,k,n,one(n,'CACountryCode')?'CACountryCode':'UnifiedCountryCode')
  }
  terms(doc.base,ship)
  if(!dts){
   read(doc.base,'sender',one(ship,'ConsignorDetails'),'SubjectName')
   read(doc.base,'receiver',one(ship,'ConsigneeDetails'),'SubjectName')
   country(doc.base,'departure',ship,'DepartureCountryDetails')
   country(doc.base,'origin',ship,'OriginCountryDetails')
   read(doc.base,'total',ship,'CAValueAmount','ccy')
   read(doc.base,'rate',ship,'ExchangeRate','num')
   read(doc.base,'cartons',root,'CargoQuantity')
   if(v(root,'DeclarationKindCode')!=='ИМ'||v(root,'CustomsProcedureCode')!=='40')bad('Сверка начислений предусмотрена только для ИМ 40.')
   if(v(root,'GoodsQuantity')!==String(rows.length)||kind==='kdt'&&v(root,'GDCGoodsQuantity')!==String(rows.length))
    bad('Число позиций не совпало или предоставлена частичная КДТ. Разницы по платежам закрыты.')
  }else{
   read(doc.base,'seller',one(root,'SellerDetails'),'SubjectName')
   read(doc.base,'buyer',one(root,'BuyerDetails'),'SubjectName')
   if(!['1','01'].includes(v(root,'ValuationMethodCode')))bad('Сопоставление расходов предусмотрено только для первого метода.')
  }
  const seen=new Set()
  for(const [i,g] of rows.entries()){
   const r=row(source('Товар XML',i+1)),order=v(g,'ConsignmentItemOrdinal')
   const n=Number(order)
   const line='Товар '+(order||'без номера')+'. '
   if(!/^[1-9]\d{0,3}$/.test(order)||n>1000||seen.has(n)||!dts&&n>rows.length)bad('Есть пропуск или повтор номера товара. Нумерацию нужно сверить вручную.')
   seen.add(n)
   read(r,'line',g,'ConsignmentItemOrdinal')
   read(r,'code',g,'CommodityCode')
   read(r,'customs',g,'CustomsValueAmount','rub')
   if(!/^\d{10}$/.test(get(r,'code')||''))info.findings.push(line+'Нет однозначного десятизначного кода в графе 33.')
   if(dts){
    const method=one(g,'CVDMethod1CalculationDetails')
    if(!method)bad('Часть ДТС не содержит расчёта по методу 1. Проверьте расходы вручную.')
    read(r,'amount',one(method,'Method1BasisCalculationDetails'),'InvoicePriceAmount','ccy')
    read(r,'freight',one(method,'Method1AddCostsDetails'),'TransportValueAmount','rub')
    read(r,'rate',g,'ExchangeRate','num')
    doc.rows.push(r);continue
   }
   read(r,'gross',g,'UnifiedGrossMassMeasure','kg')
   read(r,'net',g,'UnifiedNetMassMeasure','kg')
   const descriptions=at(g,'GoodsDescriptionText')
   if(descriptions.length)put(r,'title',descriptions.map(val).join(' '),src(descriptions[0]))
   for(const [tag,k] of [['ProductModelName','model'],['ProductMarkName','brand'],['ProductId','sku'],['TradeMarkName','brand']]){
    for(const group of at(g,'GoodsItemGroupDetails')){
     for(const node of descendants(group,tag))put(r,k,val(node),src(node))
    }
   }
   country(r,'origin',g,'OriginCountryDetails')
   terms(r,g)
   const pref=one(g,'PreferenceDetails')
   const prefTags=['CustomsClearanceChargesPrefCode','CustomsDutyPrefCode','ExcisePrefCode','VATPrefCode']
   if(pref){
    const keys=prefTags.map(k=>v(pref,k))
    if(keys.some(Boolean))put(r,'preference',keys.map(x=>x||'—').join(' / '),src([...pref.children][0],'PreferenceDetails'))
   }
   const measure=one(g,'GoodsMeasureDetails')
   read(r,'quantity',measure,'GoodsMeasure')
   if(measure)put(r,'unit',attr(one(measure,'GoodsMeasure'),'measurementUnitCode')||v(measure,'MeasureUnitAbbreviationCode'),src(one(measure,'GoodsMeasure')))
   read(r,'amount',g,'CAValueAmount','ccy')
   read(r,'stat',g,'StatisticValueAmount','usd')
   const docs=at(g,'PresentedDocDetails')
   if(docs.length){
    const ids=docs.map(x=>[v(x,'DocKindCode'),v(x,'DocId'),v(x,'DocCreationDate')].filter(Boolean).join(' · '))
    r.documents=ids
    put(r,'permit',ids.join(' | '),src(one(docs[0],'DocId')||one(docs[0],'DocKindCode'),'PresentedDocDetails'))
   }
   for(const list of at(g,'ContainerListDetails'))for(const box of at(list,'ContainerDetails')){
    const token=one(box,'ContainerId')
    if(!val(token))continue
    const c=row(src(token))
    put(c,'container',val(token));read(c,'line',g,'ConsignmentItemOrdinal')
    info.bundles.push(c)
   }
   const details=at(g,'CustomsPaymentDetails'),raw=[]
   for(const p of details){
    const m=v(p,'CustomsTaxModeCode'),node=one(p,'CAPaymentNAmount'),amount=val(node)
    const normalized=/^\d{1,13}(?:\.\d{1,12})?$/.test(amount)?amount.replace(/(\.\d*?)0+$/,'$1').replace(/\.$/,''):''
    const minor=integer(normalized,2)
    if(!/^\d{4}$/.test(m)||!rub(node)||minor===null||v(p,'CustomsTaxPaymentFeatureCode')!=='ИУ'){
     bad('Не все начисления выражены в рублях с точностью до копейки и способом уплаты ИУ. Разницы не рассчитаны.');continue
    }
    raw.push(m+' · '+digits(minor))
    info.pays.push({line:order,mode:m,minor,src:src(node)})
   }
   if(raw.length)r.fields.paid={raw:raw.join(' / '),v:raw.slice().sort().join(' / '),src:src(one(details[0],'CAPaymentNAmount'))}
   doc.rows.push(r)
  }
  info.previous=new Map()
  if(kind==='kdt'){
   for(const line of at(ship,'GDFactPaymentDetails')){
    const mode=v(line,'CustomsTaxModeCode'),n=one(line,'PreviousCAPaymentNAmount')
    const normalized=/^\d{1,13}(?:\.\d{1,12})?$/.test(val(n))?val(n).replace(/(\.\d*?)0+$/,'$1').replace(/\.$/,''):''
    const amount=integer(normalized,2)
    if(!/^\d{4}$/.test(mode)||!rub(n)||amount===null||info.previous.has(mode))bad('Предыдущая сумма в графе B не подтверждена.')
    else info.previous.set(mode,amount)
   }
  }
  if(!dts&&info.known&&!info.errors.length){
   try{
    const result=verifyXML18(text)
    if(!Array.isArray(result.issues)||result.issues.length)bad('Арифметика XML расходится с указанными начислениями. Проверьте графы 47 и B.')
    else{info.arithmetic=true;info.checks.push('Формулы по введённым в XML ставкам и суммы графы B совпали.')}
   }catch{bad('Арифметика платежей не подтверждена. Проверьте структуру, валюту, льготы и способы уплаты.')}
  }
  if(!info.token)info.findings.push('Нет полного регистрационного номера. Автоматическая связь с другим XML недоступна.')
  info.complete=info.known&&info.errors.length===0&&!!info.token
  doc.warnings.push(...info.errors)
  if(!info.known)doc.warnings.push('Извлечённые поля исключены из автоматической сверки.')
  return doc
 }
 function audit(doc){
  const out=[]
  const check=(r,cols,scope)=>{
   for(const [k,box] of Object.entries(cols)){
    const c=r.fields[k]
    let note=c?.v==null?(c?.reason||'Поле не найдено. Уточните, нужно ли его заполнять.'):'Прочитано'
    if(k==='code'&&!/^\d{10}$/.test(c?.v||''))note='Нужен десятизначный код для сопоставления.'
    if(k==='paid'&&!doc.xml.arithmetic)note='Арифметика не проверена.'
    out.push({box,k,scope,c,doc,r,note})
   }
  }
  if(!doc.xml.dts)check(doc.base,common,'Поставка')
  for(const r of doc.rows)check(r,doc.xml.dts?{code:'33',amount:'42',customs:'45',freight:'ДТС-1'}:item,'Товар '+(get(r,'line')||'без номера'))
  return out
 }
 function differences(original,updated){
  const l=original?.xml,r=updated?.xml
  if(l?.kind!=='dt'||r?.kind!=='kdt'||!l.token||l.token!==r.token||!l.known||!r.known)
    fail('Для сравнения выберите ДТ и полную КДТ к ней. Должны совпадать таможенный орган, дата и регистрационный номер.')
  const after=new Map(updated.rows.map(x=>[get(x,'line'),x]))
  const before=new Set(original.rows.map(x=>get(x,'line')))
  if(after.size!==updated.rows.length||before.size!==original.rows.length||after.size!==before.size||before.has(null)||
     original.rows.some(x=>!after.has(get(x,'line'))))fail('Проверьте номера, повторы и комплектность товарных строк. Частичная КДТ не сопоставляется автоматически.')
  const changes=[],payments=[]
  const compare=(a,b,keys,n)=>{
   for(const [k,box] of Object.entries(keys)){
    const u=a.fields[k],v=b.fields[k]
    if(!u&&!v||u&&v&&u.v!==null&&u.v===v.v)continue
    changes.push({line:n,box,k,before:display(k,u),after:display(k,v),a:u,b:v})
   }
  }
  compare(original.base,updated.base,common,'Поставка')
  for(const x of original.rows){
   const n=get(x,'line'),y=after.get(n)
   compare(x,y,item,n)
   compare(x,y,{currency:'22',place:'20',terms:'20'},n)
  }
  let why=''
  if(!l.complete||!r.complete||!l.arithmetic||!r.arithmetic)why='Структура или арифметика не подтверждены. Показаны только изменения полей.'
  else{
   const key=p=>p.line+'/'+p.mode
   const a=new Map(l.pays.map(x=>[key(x),x])),b=new Map(r.pays.map(x=>[key(x),x]))
   if(!a.size||a.size!==l.pays.length||b.size!==r.pays.length||a.size!==b.size||[...a.keys()].some(k=>!b.has(k)))
    why='Состав платежей различается. Отсутствующее начисление нельзя считать нулевым.'
   else{
    const prior=new Map()
    for(const p of l.pays)prior.set(p.mode,(prior.get(p.mode)||0n)+p.minor)
    if(prior.size!==r.previous.size||[...prior].some(([k,x])=>r.previous.get(k)!==x))
     why='Суммы до корректировки в графе B отличаются от загруженной ДТ. Найдите предыдущую редакцию.'
   }
   if(!why)for(const [k,x] of a){
    const y=b.get(k)
    if(x.minor===y.minor)continue
    const delta=y.minor-x.minor
    payments.push({line:x.line,mode:x.mode,before:digits(x.minor),after:digits(y.minor),delta:digits(delta),
      why:delta>0n?'Увеличение по XML':'Уменьшение по XML',a:x.src,b:y.src})
   }
  }
  return {changes,payments,why}
 }
 function compareValue(dt,dts){
  const l=dt?.xml,r=dts?.xml
  if(l?.kind!=='dt'||r?.kind!=='dts'||!l.token||l.token!==r.token||!l.known||!r.known)
   fail('Связать ДТ и ДТС-1 не удалось. Сверьте номер, дату и код таможенного органа.')
  const terms=new Map(dts.rows.map(x=>[get(x,'line'),x]))
  const keys=new Set(dt.rows.map(x=>get(x,'line')))
  if(!r.complete||keys.size!==dt.rows.length||terms.size!==dts.rows.length||keys.size!==terms.size||keys.has(null)||[...keys].some(n=>!terms.has(n)))
   fail('Нужны все строки одной ДТ и соответствующая ДТС по первому методу. Сверьте номера и состав.')
  const rows=[]
  for(const x of dt.rows){
   const line=get(x,'line'),y=terms.get(line)
   for(const k of ['code','amount','currency','customs','freight']){
    const a=x.fields[k],b=y.fields[k]
    const note=k==='freight'?'Сверьте распределение с перевозочными документами.':
     a?.v==null||b?.v==null?'Поле не подтверждено в обоих документах.':
     k==='amount'&&(!get(x,'currency')||get(x,'currency')!==get(y,'currency'))?'Сверьте валюты.':
     a.v!==b.v?'Значения различаются. Проверьте поля.':'Значения совпали.'
    rows.push({line,k,note,before:display(k,a),after:display(k,b),a,b})
   }
  }
  return rows
 }
 return Object.freeze({parse,audit,differences,compareValue})
})()
