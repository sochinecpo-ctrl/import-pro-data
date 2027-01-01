// A local dossier is separate from the ledger. Values always travel with a source.
const dossier127=(()=>{
 const roles={
  payment:'Платёжное поручение',bank:'Банковская выписка',control:'Ведомость банковского контроля',
  technical:'Технический паспорт',originCert:'Сертификат происхождения',catalog:'Каталог изготовителя',
  foreign:'Иностранная практика',invoice:'Инвойс',packing:'Упаковочный лист',contract:'Контракт',spec:'Спецификация',
  china:'Экспортная декларация КНР',carriage:'Коносамент или CMR',freight:'Счёт за перевозку',
  dt:'Проект ДТ',kdt:'Корректировка ДТ',dts:'ДТС-1',permit:'Документ соответствия',
  history:'Прошлая поставка',list:'Ассортимент',marks:'Коды маркировки',other:'Тип не определён'
 }
 const columns={
  sku:['Артикул','SKU','货号','артикул товара','article','article no','part no','item no','product id','арт','артикул производителя','商品货号','料号','sku code'],
  model:['Модель','Model','型号','модель товара','model no','规格型号','商品型号','产品型号'],
  title:['Описание','Description','品名','товар','наименование товара','наименование','название','product name','item description','name','goods description','商品名称','货物名称','描述'],
  brand:['Марка','Brand','品牌','торговая марка','товарный знак','бренд','trade mark','trademark'],
  code:['Код ТН ВЭД','HS code','商品编号','тн вэд','код тнвэд','код тн вэд еаэс','код тн вэд 10 цифр','hs','hs no','海关编码','商品编码','税号','hs编码'],
  quantity:['Количество','Quantity','数量','шт','кол-во','кол во','количество шт','кол-во шт','qty','qty pcs','quantity pcs','pcs','件数(个)','数量(台)','数量(件)','数量(个)','数量(套)'],
  unit:['Единица','Unit','单位','ед изм','единица измерения','ед','uom','units','计量单位'],
  net:['Нетто, кг','Net weight, kg','净重(千克)','вес нетто кг','нетто','масса нетто кг','вес нетто','масса нетто','net','net weight','net wt','net kg','nw','n w','n w kg','n w kgs','net weight kgs','净重','净重公斤','净重kg'],
  gross:['Брутто, кг','Gross weight, kg','毛重(千克)','вес брутто кг','брутто','масса брутто кг','вес брутто','масса брутто','gross','gross weight','gross wt','gross kg','gw','g w','g w kg','g w kgs','gross weight kgs','毛重','毛重公斤','毛重kg'],
  price:['Цена за единицу','Unit price','单价','цена за шт','цена','цена за ед','price','price per unit','цена за единицу товара'],
  amount:['Стоимость','Amount','总价','сумма','стоимость товара','сумма по строке','сумма по инвойсу','стоимость по инвойсу','line amount','total price','total value','line total','value','金额','货值','合价'],
  currency:['Валюта','Currency','币制','валюта инвойса','валюта контракта','currency code','币种','货币'],
  origin:['Происхождение','Country of origin','原产国','страна происхождения','origin','coo','原产国地区','产地'],
  terms:['Условия поставки','Incoterms','成交方式','базис','инкотермс','условия','условие поставки','базис поставки','delivery terms','terms of delivery','trade terms','price terms','贸易术语'],
  place:['Место поставки','Named place','交货地点','место','место доставки','пункт поставки','delivery place','destination city','destination port'],
  seller:['Поставщик','Supplier','供货商','продавец','seller','vendor','供应商','卖方'],
  buyer:['Покупатель','Buyer','买方','purchaser','买家'],
  sender:['Отправитель','Shipper','发货人','грузоотправитель','consignor','exporter','экспортёр','экспортер','境内发货人'],
  receiver:['Получатель','Consignee','收货人','грузополучатель','境外收货人'],
  departure:['Страна отправления','Country of dispatch','启运国','dispatch country','发运国'],
  cartons:['Грузовые места','Packages','件数','мест','количество мест','грузовых мест','количество грузовых мест','cartons','ctns','ctn','pkgs','no of packages','箱数'],
  container:['Контейнер','Container','集装箱号','номер контейнера','контейнер №','container number','container no','container id','集装箱号码','箱号'],
  seal:['Пломба','Seal','封志号','номер пломбы','seal number','seal no','封条号','铅封号'],
  gtin:['GTIN','GTIN','商品条码','gtin 14','ean','ean 13','штрихкод','штрих-код','barcode','条形码'],
  mark:['Код маркировки','Marking code','标识码','data matrix','datamatrix','км','код маркировки товара','gs1'],
  country:['Назначение','Country of destination','运抵国','страна назначения','destination country','目的国'],
  madeBy:['Изготовитель','Manufacturer','制造商','производитель','завод','producer','生产企业'],
  applicant:['Заявитель','Applicant','申请人'],
  agency:['Орган выдачи','Issuing body','签发机构','орган по сертификации','орган','орган сертификации','issuer','certification body'],
  permit:['Разрешительный документ','Certificate number','证书编号','сертификат','номер сертификата','декларация соответствия','декларация о соответствии','certificate no','registration number','регистрационный номер','номер декларации о соответствии'],
  reg:['Техрегламент','Technical regulation','技术法规','технический регламент','тр тс','тр еаэс'],
  from:['Дата выдачи','Issue date','签发日期','дата регистрации','действует с','date of issue','valid from'],
  until:['Действует до','Valid until','有效期至','срок действия до','дата окончания','дата окончания срока действия','expiry date','expiration date','valid to','expires'],
  power:['Мощность, Вт','Power, W','功率(W)','мощность вт','потребляемая мощность вт','input power w','rated power w','额定功率w','功率瓦'],
  volume:['Пылесборник, л','Dust capacity, L','集尘容量(L)','объем пылесборника л','емкость пылесборника л','dustbin l','bag capacity l'],
  paymentDate:['Дата списания','Booking date','付款日期','дата платежа','дата операции','дата проводки','payment date','transaction date','дата оплаты'],
  debit:['Списано','Debit','借方金额','дебет','оплачено','сумма списания','оплата','payment amount','сумма платежа'],
  credit:['Зачислено','Credit','贷方金额','кредит','поступление','сумма поступления'],
  purpose:['Назначение платежа','Payment details','付款用途','назначение','payment purpose','details'],
  po:['Заказ','Purchase order','订单号','заказ №','номер заказа','po','po no','po number','purchase order no','采购订单号','订单'],
  carton:['Коробка','Carton no','箱序号','box','место №','короб','короб №','box no','pallet id','поддон'],
  office:['Таможенный пост','Customs office','海关代码','код таможни','код поста','пост'],
  adjustment:['Корректировка, ₽','Adjustment RUB','调整金额RUB','корректировка руб','изменение платежей руб'],
  confirmation:['Подтверждение стоимости','Valuation evidence','估价证明','статус подтверждения','подтверждение'],
  payment:['Номер платежа','Payment reference','付款编号','платежное поручение','номер платежного поручения','payment id','transaction id','поручение','номер пп'],
  allocation:['Распределение','Allocation','分配','разбивка оплаты','payment allocation'],
  due:['Оплатить до','Due date','付款期限','срок оплаты','дата исполнения','исполнить до'],
  countrySystem:['Юрисдикция','Jurisdiction','管辖区','регион','территория'],
  system:['Номенклатура','Nomenclature','商品目录','редакция номенклатуры','classification edition'],
  decision:['Решение','Ruling','决定编号','номер решения','reference','bti reference','decision id'],
  invoice:['Номер инвойса','Invoice number','发票号','инвойс №','invoice no','invoice #','发票编号'],
  contract:['Номер контракта','Contract no','合同号','контракт №','contract number','合同协议号'],
  day:['Дата документа','Document date','单据日期','дата','дата инвойса','выставлен','invoice date','date','日期'],
  line:['Номер товара ДТ','Declaration item','报关商品序号','товар дт','товар № дт','номер товара','consignment item'],
  rate:['Курс валюты','Exchange rate','汇率','курс'],
  preference:['Преференции','Preferences','优惠代码','преференция','код преференции'],
  customs:['Таможенная стоимость','Customs value','完税价格'],
  customsRub:['Таможенная стоимость, ₽','Customs value RUB','完税价格RUB','таможенная стоимость руб','тс руб','тс ₽'],
  stat:['Статистическая стоимость','Statistical value','统计价值','статистическая стоимость usd'],
  freight:['Перевозка, ₽','Freight, RUB','运费(RUB)','транспортные расходы руб','фрахт руб','перевозка руб','расходы на перевозку руб','transport rub'],
  paid:['Платежи','Payments','税费','платежи руб','incurred payments'],
  total:['Сумма инвойса','Invoice total','发票总额','всего по инвойсу','общая стоимость','invoice value','total invoice amount','总金额']
 }
 const titles=Object.fromEntries(Object.entries(columns).map(([k,x])=>[k,x[0]]))
 const clean=s=>String(s??'').normalize('NFKC').trim().replace(/\s+/gu,' ')
 const key=s=>clean(s).toUpperCase().replaceAll('Ё','Е')
 const name=s=>key(s).replaceAll('₽','РУБ').replace(/[^\p{L}\d]+/gu,'')
 const ids=new Map()
 for(const [k,words] of Object.entries(columns))for(const word of words)ids.set(name(word),k)
 const numeric=new Set('debit credit quantity net gross price amount cartons power volume customs customsRub stat freight rate paid total line'.split(' '))
 const money=new Set(['amount','price','total','debit','credit'])
 const whole=new Set(['line','cartons'])
 const isoUnits={'ШТ':'PCE','ШТУК':'PCE','ШТУКА':'PCE','796':'PCE','PCS':'PCE','PC':'PCE','PIECE':'PCE','PIECES':'PCE','个':'PCE','件':'PCE','КГ':'KGM','KG':'KGM','166':'KGM','KGS':'KGM','千克':'KGM','Л':'LTR','L':'LTR','M':'MTR','М':'MTR','SET':'SET','КОМПЛ':'SET','套':'SET','ПАР':'PR','PAIR':'PR','台':'UNIT'}
 const countries={'КИТАЙ':'CN','КНР':'CN','CHINA':'CN','PEOPLESREPUBLICOFCHINA':'CN','CHN':'CN','中国':'CN','156':'CN','РОССИЯ':'RU','РОССИЙСКАЯФЕДЕРАЦИЯ':'RU','RUSSIA':'RU','RUSSIANFEDERATION':'RU','643':'RU','RUS':'RU','俄罗斯':'RU','КАЗАХСТАН':'KZ','KAZAKHSTAN':'KZ','БЕЛАРУСЬ':'BY','БЕЛОРУССИЯ':'BY','BELARUS':'BY'}
 const currencies={'643':'RUB','840':'USD','978':'EUR','156':'CNY','РУБ':'RUB','РУБЛЬ':'RUB','RMB':'CNY','人民币':'CNY','美元':'USD','欧元':'EUR','卢布':'RUB'}
 const places={'МОСКВА':'MOSCOW','莫斯科':'MOSCOW','ЦИНДАО':'QINGDAO','青岛':'QINGDAO','ШАНХАЙ':'SHANGHAI','上海':'SHANGHAI','ШЭНЬЧЖЭНЬ':'SHENZHEN','深圳':'SHENZHEN'}
 const flag=(o,k,d)=>Object.hasOwn(o,k)?o[k]:d
 const present=s=>!!clean(s)&&!/^(?:—|–|-|n\/a|nil|null|нет данных|无|неизвестно)$/iu.test(clean(s))
 function fail(msg){throw new RangeError(msg)}
 function head(s){
  const text=clean(s)
  const cur=/(?:\b|[\s,(/])(USD|CNY|EUR|RUB|GBP|JPY|HKD|KZT|BYN|AED|INR)\s*\)?$/i.exec(text)
  const k=ids.get(name(text))||cur&&ids.get(name(text.slice(0,cur.index)))
  if(!k||cur&&!money.has(k))return null
  const extra={}
  if(cur&&money.has(k))extra.currency=cur[1]
  if(k==='quantity'){
   const u=text.match(/шт\.?|pcs|(?:个|套|台|件)\s*\)?$/i)
   if(u)extra.unit=u[0].replace(/[.)]/g,'')
  }
  if((k==='net'||k==='gross')&&!/(?:КГ|KGS?|千克|公斤)$/u.test(name(text)))return {k,extra,unitMissing:true}
  return {k,extra}
 }
 function day(text){
  let s=clean(text).replace(/^(\d{1,2})[./-](\d{1,2})[./-](20\d\d|19\d\d)$/,'$3-$2-$1')
    .replace(/年|月|[./]/g,'-').replace(/日$/,'')
  const m=/^((?:19|20|21)\d\d)-(\d{1,2})-(\d{1,2})$/.exec(s)
  if(!m)return null
  s=m[1]+'-'+m[2].padStart(2,'0')+'-'+m[3].padStart(2,'0')
  return Number.isFinite(Date.parse(s))&&new Date(s).toISOString().slice(0,10)===s?s:null
 }
 function decimal(text,digits=6,exact=false){
  let s=clean(text)
  if(s.length>35||!s||/[^0-9., ]/.test(s))return null
  // Preserve ambiguous grouping as a question. No locale guesses in a supplier's text.
  if(s.includes(' ')){
   if(!/^\d{1,3}(?: \d{3})+(?:[.,]\d+)?$/.test(s))return null
   s=s.replaceAll(' ','')
  }
  if(s.includes(',')&&s.includes('.')){
   if(/^\d{1,3}(,\d{3})+\.\d+$/.test(s))s=s.replaceAll(',','')
   else if(/^\d{1,3}(\.\d{3})+,\d+$/.test(s))s=s.replaceAll('.','')
   else return null
  }else if(!exact&&/^[1-9]\d{0,2}[.,]\d{3}$/.test(s))return null
  const [,i,f='']=/^(\d{1,15})(?:[.,](\d+))?$/.exec(s)||[]
  if(!i||f.length>digits)return null
  const tail=f.replace(/0+$/,'')
  return String(BigInt(i))+(tail?'.'+tail:'')
 }
 // BigInt, used only for differences in submitted values and user-entered logistics scenarios.
 function integer(s,n=2){
  if(!/^\d+(?:\.\d+)?$/.test(String(s)))return null
  const [i,f='']=String(s).split('.')
  if(!/^\d{1,17}$/.test(i)||f.length>n||!/^\d*$/.test(f))return null
  return BigInt(i+f.padEnd(n,'0'))
 }
 function digits(n,places=2){
  const abs=String(n<0n?-n:n).padStart(places+1,'0')
  return (n<0n?'-':'')+(places?abs.slice(0,-places)+'.'+abs.slice(-places):abs)
 }
 function fmt(value){
  const m=/^([+-]?)(\d{1,36})(?:\.(\d+))?$/.exec(String(value))
  return m?m[1]+m[2].replace(/\B(?=(\d{3})+(?!\d))/g,'\u00a0')+(m[3]?','+m[3]:''):String(value)
 }
 function fromField(k,text,exact){
  let t=key(text)
  if(!present(t)||t.length>900||/[\u0000-\u0008\u000e-\u001f\u202a-\u202e\u2066-\u2069]/.test(t))return null
  if(numeric.has(k)){
   if(['net','gross'].includes(k))t=t.replace(/\s*(КГ|KGS?|千克|公斤)\.?$/u,'')
   if(k==='power')t=t.replace(/\s*(?:ВТ|W|瓦)$/u,'')
   if(k==='volume')t=t.replace(/\s*(?:Л|L|升)$/u,'')
   return decimal(t,whole.has(k)?0:8,exact)
  }
  if(k==='gtin')return /^(?:\d{8}|\d{12,14})$/.test(t)?t.padStart(14,'0'):null
  if(k==='code')return /^\d(?:[ \d]{3,18})$/.test(t)&&/^\d{4,10}$/.test(t.replaceAll(' ',''))?t.replaceAll(' ',''):null
  if(k==='currency')return flag(currencies,name(t),/^[A-Z]{3}$/.test(t)?t:null)
  if(k==='container')return t.replace(/[\s-]/g,'')
  if(k==='unit')return flag(isoUnits,t.replace(/\.$/u,''),t)
  if(['departure','origin','country'].includes(k))return flag(countries,name(t),t)
  if(['from','until','day','due','paymentDate'].includes(k))return day(t)
  if(k==='terms'){
   const m=/^(EXW|FCA|CPT|CIP|DAP|DPU|DDP|FAS|FOB|CFR|CIF|DAT)(?:[\s,/-]+(.+))?$/u.exec(t)
   return m?m[1]+(m[2]?' '+flag(places,m[2],m[2]):''):null
  }
  if(k==='place')return flag(places,t,t)
  // Serial numbers, GTIN and seal identifiers are case-sensitive.
  if(['mark','seal'].includes(k))return String(text).trim()
  return t
 }
 function source(kind='Строка',n=1,extra={}){
  return {kind,n,...extra}
 }
 const point=s=>[s.kind+' '+s.n,s.row?'строка '+s.row:'',s.col?'столбец '+s.col:'',s.path||'',s.ocr?'распознано с изображения':''].filter(Boolean).join(' · ')
 function row(src){return {src,fields:{}}}
 function put(r,k,raw,where=r.src,exact=false,unitMissing=false){
  if(!Object.hasOwn(columns,k)||!present(raw))return
  let text=clean(raw)
  if(k==='mark')text=String(raw).trim()
  if(k==='quantity'){
   const match=/^([\d., ]+?)\s*(pcs|шт\.?|件|个|套|台|kg|кг)$/iu.exec(text)
   if(match){text=match[1];put(r,'unit',match[2],where)}
  }
  if(money.has(k)){
   const m=/^(?:([A-Za-z]{3})\s*)?([\d,. ]+?)(?:\s*([A-Za-z]{3}))?$/.exec(text)
   if(m&&(m[1]||m[3])){
    text=m[2]
    if(m[1])put(r,'currency',m[1],where)
    if(m[3])put(r,'currency',m[3],where)
   }
  }
  const missing=unitMissing&&!/(?:КГ|KGS?|千克|公斤)\.?$/u.test(key(text))
  const v=missing?null:fromField(k,text,exact),prior=r.fields[k]
  if(prior){
   if(prior.v===v&&v!==null)return
   prior.v=null
   prior.reason='В одной строке несколько значений'
   if(!prior.more)prior.more=[]
   if(prior.more.length<5)prior.more.push({raw:text,src:where})
   return
  }
  r.fields[k]={raw:text,v,src:where,reason:v===null?'Уточните формат и единицы':''}
  if(missing){
   r.fields[k].unitMissing=true
   r.fields[k].reason='Не указана единица массы. Сверьте вес в кг.'
  }
 }
 const get=(r,k)=>r?.fields[k]?.v??null
 const display=(k,c)=>c?(c.v===null?c.raw+' (?)':numeric.has(k)?fmt(c.v):c.raw):'—'
 const id=r=>get(r,'sku')||get(r,'model')||get(r,'gtin')
 const item=r=>['sku','model','title','code','gtin','quantity','amount','net','gross','line','container','mark','payment','decision','invoice','debit','credit'].some(k=>r.fields[k])
 function detect(s){
  const t=key(s)
  return [
   ['payment',/ПЛАТЕЖНОЕ ПОРУЧЕНИЕ|PAYMENT ORDER|付款凭证/],['bank',/БАНКОВСКАЯ ВЫПИСКА|BANK STATEMENT|银行流水/],
   ['control',/ВЕДОМОСТЬ БАНКОВСКОГО КОНТРОЛЯ/],['technical',/ТЕХНИЧЕСКИЙ ПАСПОРТ|DATA SHEET|规格说明书|产品说明书/],
   ['originCert',/СЕРТИФИКАТ ПРОИСХОЖДЕНИЯ|CERTIFICATE OF ORIGIN|原产地证/],
   ['kdt',/КОРРЕКТИРОВК[АИ] ДЕКЛАРАЦИИ|(?:^|[^А-ЯЁ])КДТ(?:[^А-ЯЁ]|$)|GDCGOODSQUANTITY/],
   ['dts',/ДТС\s*[-_ ]?\s*1|ДЕКЛАРАЦИЯ ТАМОЖЕННОЙ СТОИМОСТИ|CUSTOMSVALUEDECLARATION/],
   ['packing',/УПАКОВОЧН|(?:^|[^A-Z0-9])PACKING[ _-]*(?:LIST|SLIP)(?![A-Z])|装箱单/],['freight',/СЧЕТ ЗА ПЕРЕВОЗКУ|FREIGHT INVOICE|运费发票/],
   ['carriage',/КОНОСАМЕНТ|BILL OF LADING|\bCMR\b|提单/],
   ['china',/ЭКСПОРТНАЯ ДЕКЛАРАЦИЯ|EXPORT DECLARATION|出口货物报关单/],
   ['spec',/СПЕЦИФИКАЦ|SPECIFICATION|规格书/],['contract',/КОНТРАКТ|(?:^|\s)CONTRACT\b|购销合同/],
   ['permit',/СЕРТИФИКАТ|ДЕКЛАРАЦИЯ О СООТВЕТСТВИИ|CERTIFICATE OF CONFORMITY|合格证/],
   ['dt',/ДЕКЛАРАЦИЯ НА ТОВАРЫ|ДЕКЛАРАЦИИ НА ТОВАРЫ|(?:^|[^А-ЯЁ])ДТ(?:[^А-ЯЁ]|$)|GOODSDECLARATION/],
   ['invoice',/ИНВОЙС|(?:^|[^A-Z0-9])INVOICE(?![A-Z])|发票/]
  ].find(([,pattern])=>pattern.test(t))?.[0]||'other'
 }
 function dossier(name,role,format,size=0){
  return {name,role,format,size,rows:[],warnings:[],pages:[],base:row(source('Документ',1))}
 }
 return Object.freeze({roles,columns,titles,numeric,money,clean,key,name,head,day,decimal,integer,digits,fmt,fromField,present,
     fail,source,point,row,put,get,display,id,item,detect,dossier})
})()
