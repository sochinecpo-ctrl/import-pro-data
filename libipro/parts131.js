// Interpret a short product query only. Never assign a code or modify a row.
// A device and an accessory must come from a known pair. Brand names alone
// are ambiguous. A set connector must link the two, not just occur somewhere.
const ItemIntent131=(()=>{
 const pairs=[
  ['пылесос|vacuum|hoover|扫地机器人|吸尘器|掃除機|吸塵器','фильтр|мешок|мешк|щетк|насадк|насадок|шланг|пылесборник|filter|filters|bag|bags|brush|brushes|hose|nozzle|dustbin|extension tube|滤芯|滤网|过滤器|濾芯|濾網|過濾器|尘袋|吸头|软管|滚刷'],
  ['ноутбук|лэптоп|laptop|laptops|notebook|notebooks|笔记本电脑|笔记本|筆記型電腦','аккумулятор|батаре|блок питани|адаптер|зарядк|зарядн|клавиатур|матриц|чехол|чехл|battery|batteries|charger|chargers|adapter|adaptor|keyboard|screen|touchpad|power supply|power adapter|sleeve|case|电池|電池|充电器|适配器|鍵盤|键盘|保护套'],
  ['смартфон|телефон|iphone|phone|phones|smartphone|smartphones|手机|手機','зарядн|зарядк|кабел|аккумулятор|батаре|чехол|чехл|диспле|стекл|защитная пленка|шлейф|зарядно|charger|chargers|adapter|battery|batteries|case|cases|display|screen protector|charging cord|cable|cables|壳|殼|充电器|充電器|充电线|充電線|数据线|保護套|保护套|电池|贴膜|屏幕'],
  ['телевизор|телевизионн|тв|tv|television|televisions|电视机|电视|電視','пду|пульт|кронштейн|подставк|remote|remotes|mount|bracket|stand|遥控器|遙控器|支架'],
  ['принтер|printer|打印机','картридж|тонер|cartridge|cartridges|toner|ink|墨盒|硒鼓'],
  ['кофемашин|кофеварк|coffee machine|coffee maker|咖啡机','фильтр|уплотнител|filter|filters|gasket|滤网|滤芯|密封圈']
 ]
 const build=s=>new RegExp('(?:'+s.split('|').map(w=>/[\u3400-\u9fff]/.test(w)?w:
  '(?:^|[^a-zа-я])'+w+(/[а-я]/.test(w)&&w!=='тв'?'[а-я]*':'(?![a-zа-я])')).join('|')+')','u')
 const tests=pairs.map(entry=>entry.map(build))
 const join=/(?:\+|(?:^| )(?:с|со|без|в комплекте|укомплектован|включая|встроенн[а-я]*|with|without|including|includes|included|built in|bundled|supplied with)(?: |$)|[含带配送帶附]|内置|套装)/u
 function intent(value){
  let q=String(value??'').slice(0,240)
  if(!/[a-zа-яё\u3400-\u9fff]/iu.test(q))return ''
  q=q.normalize('NFKC').toLowerCase().replace(/ё/g,'е').replace(/[\u00ad\u200b-\u200f\ufeff]/g,'')
      .replace(/[^\p{L}0-9+]+/gu,' ').trim()
  for(const [item,part] of tests){
   const a=item.exec(q)
   if(!a)continue
   const b=part.exec(q)
   if(!b)continue
   const lead=a.index<b.index
   const mid=lead?q.slice(a.index+a[0].length,b.index+Number(/^[^a-zа-я\u3400-\u9fff]/u.test(b[0]))):''
   // "Filter kit for a vacuum" is still an accessory, unlike a vacuum with a filter.
   if(lead&&(join.test(mid)||/^(?: included| supplied| in the box| built in| в комплекте| встроенн[а-я]*)(?: |$)/.test(q.slice(b.index+b[0].length))))return 'set'
   return 'part'
  }
  return ''
 }
 return Object.freeze({intent,tip:'Похоже, вы ищете деталь. Код устройства может не подойти. Уточните назначение детали или введите только код.'})
})()
