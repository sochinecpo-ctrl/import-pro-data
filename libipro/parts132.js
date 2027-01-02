// Interpret a short product query only. Never assign a code or modify a row.
// A device and an accessory must come from a known pair. Brand names alone
// are ambiguous. A set connector must link the two, not just occur somewhere.
const ItemIntent131=(()=>{
 const pairs=[
  ['пылесос|vacuum|hoover|扫地机器人|吸尘器|掃除機|吸塵器','фильтр|мешок|мешк|щетк|насадк|насадок|шланг|пылесбор|ролик|трубк|filter|filters|bag|bags|brush|brushes|hose|nozzle|dustbin|extension tube|dust cup|滤芯|滤网|过滤器|濾芯|濾網|過濾器|尘袋|尘杯|塵杯|吸头|软管|滚刷'],
  ['ноутбук|лэптоп|laptop|laptops|notebook|notebooks|笔记本电脑|笔记本|筆記型電腦','аккумулятор|батаре|блок(?:ом|а|и|ов)? питани|бп|зу|вентилятор|кабел|адаптер|зарядк|зарядн|клавиатур|матриц|чехол|чехл|battery|batteries|charger|chargers|adapter|adaptor|keyboard|screen|touchpad|power supply|power adapter|charging cable|cooling fan|carrying bag|sleeve|case|电池|電池|充电器|适配器|適配器|充电线|充電線|鍵盤|键盘|保护套','laptop'],
  ['смартфон|телефон|iphone|phone|phones|smartphone|smartphones|手机|手機','зарядн|зарядк|кабел|аккумулятор|батаре|чехол|чехл|диспле|стекл|защитная пленка|шлейф|переходник|адаптер|ремеш|бампер|зу|charger|chargers|adapter|battery|batteries|case|cases|display|screen protector|charging cord|cable|cables|壳|殼|充电器|充電器|适配器|適配器|充电底座|钢化膜|鋼化膜|玻璃貼|充电线|充電線|数据线|保護套|保护套|电池|贴膜|屏幕','phone'],
  ['телевизор|телевизионн|тв|tv|tvs|television|televisions|电视机|电视|電視','панель управлени|пду|пульт|кронштейн|подставк|remote|remotes|power cord|mount|bracket|stand|遥控器|遙控器|支架','tv'],
  ['принтер|printer|printers|打印机|印表機','печатающ[а-я]+ головк|провод для питани|картридж|тонер|printhead|print head|cartridge|cartridges|toner|ink|墨盒|墨粉盒|硒鼓|打印头'],
  ['кофемашин|кофеварк|coffee machine|coffee maker|咖啡机|咖啡機','фильтр|уплотнител|filter|filters|gasket|replacement pot|滤网|滤芯|濾網|濾芯|密封圈']
 ]
 const build=s=>new RegExp('(?:'+s.split('|').map(w=>/[\u3400-\u9fff]/.test(w)?w:
  '(?:^|[^a-zа-я])'+w+(/[а-я]/.test(w)&&!['тв','зу','бп'].includes(w)?'[а-я]*':'(?![a-zа-я])')).join('|')+')','u')
 const tests=pairs.map(([item,part,display])=>({item:build(item),part:build(part),display}))
 const join=/(?:\+|(?:^| )(?:с|со|без|в комплекте|в комплект входит|комплектуется|укомплектован|включая|встроенн[а-я]*|with|without|incl|inc|including|includes|included|built in|bundled|supplied with)(?: |$)|[含带送帶附]|配(?!件|套)|内置|连同|套装)/u
 function intent(value){
  let q=String(value??'').slice(0,240).normalize('NFKC').slice(0,480)
  if(!/[a-zа-яё\u3400-\u9fff]/iu.test(q))return ''
  q=q.toLowerCase().replace(/\bw\s*\/\s*/gu,' with ').replace(/ё/g,'е').replace(/[\u00ad\u200b-\u200f\ufeff]/g,'')
      .replace(/[^\p{L}0-9+]+/gu,' ').trim().replace(/配 (?=[件套])/gu,'配')
  for(const {item,part,display} of tests){
   const a=item.exec(q)
   if(!a)continue
   let b=part.exec(q)
   if(b&&b[0].trim()==='screen'&&/\d+ (?:inch|inches)\b/.test(q))b=null
   if(!b){
    // A named display can just describe the diagonal. A replacement cue or a
    // relation from part to device is narrower than a dangling "for" elsewhere.
    const before=q.slice(0,a.index)
    if(display==='laptop'&&/(?:^| )питани[а-я]* (?:для|к)$/.test(before)&&/(?:^| )блок(?:и|а|ом)?(?: |$)/.test(q))return 'part'
    const panel=/(?:^| )(?:экран[а-я]*|корпус[а-я]*|матриц[а-я]*|screen|lcd panel)(?: |$)/
    if(display&&panel.test(q)&&
       (/(?:^| )(?:для|к|for)(?: [а-яa-z]{2,16})?$/.test(before)&&panel.test(before)||
       /(?:^| )(?:замен[а-я]{1,3}|сменн[а-я]*|запасн[а-я]*|replacement|spare)(?: |$)/.test(q)))
      return 'part'
    continue
   }
   const lead=a.index<b.index
   const mid=lead?q.slice(a.index+a[0].length,b.index+Number(/^[^a-zа-я\u3400-\u9fff]/u.test(b[0]))):''
   // "Filter kit for a vacuum" is still an accessory, unlike a vacuum with a filter.
   const ruWith=/(?:^| )c(?: |$)/.test(mid)&&/[а-я]/.test(b[0])&&!/(?:usb|type) c/.test(mid)
   const packed=(join.test(mid)||ruWith)&&!/(?:配件|配套|备件)/u.test(mid)
   const tail=q.slice(b.index+b[0].length)
   const duo=/^ и /.test(mid)&&(/(?:^| )комплект(?: |$)/.test(q)||tail.startsWith(' в одной упаковке'))
   if(lead&&(packed||duo||/^(?: included| supplied| in the box| built in|(?: устройств[а-я]*)? в комплекте(?! из )| встроенн[а-я]*)(?: |$)/.test(tail)))return 'set'
   if(lead&&/^ ?套[装裝]/.test(tail))return 'ask'
   return 'part'
  }
  return ''
 }
 const tip='Похоже, вы ищете деталь. Код устройства может не подойти. Уточните назначение детали или введите только код.'
 const ask='Что входит в комплект? Если устройства нет, ищите деталь отдельно. Сверьте состав поставки с инвойсом.'
 const prompt=q=>({part:tip,ask})[intent(q)]||''
 return Object.freeze({intent,tip,ask,prompt})
})()
