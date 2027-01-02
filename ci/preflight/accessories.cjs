'use strict'
// Verify short queries for all three search forms. The broad Aho-Corasick experiment
// runs only in the development checkout. It cannot assign goods codes in the site.
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict')
const file=path.resolve(__dirname,'../../libipro/parts132.js')
const detect=vm.runInNewContext(fs.readFileSync(file,'utf8')+'\n;ItemIntent131.intent',{},{
 timeout:2000,contextCodeGeneration:{strings:false,wasm:false}})
const pairs=[
 ['пылесос','фильтр','ru'],['пылесос','мешок','ru'],['пылесос','насадка','ru'],['телевизор','пульт','ru'],
 ['ноутбук','аккумулятор','ru'],['смартфон','зарядное устройство','ru'],['принтер','картридж','ru'],
 ['ноутбук','клавиатура','ru'],['кофемашина','фильтр','ru'],['телефон','чехол','ru'],
 ['vacuum cleaner','filter','en'],['vacuum cleaner','hose','en'],['vacuum','brush','en'],['laptop','battery','en'],
 ['smartphone','charger','en'],['phone','case','en'],['notebook','keyboard','en'],['TV','remote','en'],
 ['printer','toner','en'],['coffee machine','filter','en'],['television','bracket','en'],['laptop','power adapter','en'],
 ['吸尘器','滤芯','cn'],['吸尘器','过滤器','cn'],['笔记本电脑','电池','cn'],['手机','充电器','cn'],['手机','充电线','cn'],
 ['电视机','遥控器','cn'],['掃除機','濾網','cn'],['手機','保護套','cn'],['打印机','硒鼓','cn'],['咖啡机','密封圈','cn'],
 ['扫地机器人','滚刷','cn'],['電視','遙控器','cn']
]
const labels={
 part:['吸尘器滤芯','Laptop battery','手机充电器','Пульт для телевизора','吸尘器 HEPA 过滤器',
  'Комплект фильтров для пылесоса','Replacement battery for laptop','Laptop replacement batteries','TV remote control',
  'зарядное устройство к телефону','АККУМУЛЯТОР ДЛЯ НОУТБУКА','кофемашина — уплотнитель',
  '手机-充电线','чехол • для смартфона','комплект из 3 насадок для пылесоса','мешки пылесоса',
  'блок питания для ноутбука','кабель USB-C для смартфона','телевизионный пульт','Фильтр НЕРА к роботу-пылесосу',
  'щётка для пылесоса','ПДУ для ТВ','充电器（适用于手机）','吸尘器 过滤器 3件套','Пульт для ТВ в комплекте с батарейками',
  'телефон / зарядное устройство','printer ink cartridge', 'remote control for tv','tv wall mount',
  'LAPTOP-BATTERY 55 Wh','笔记本电池','USB charging cord for smartphone','фильтр для пылесоса 8508110000',
  'АККУМУЛЯТОР\u200b для ноутбука','комплект зарядных устройств для телефонов'],
 set:['Пылесос с фильтром','Телевизор в комплекте с пультом','Ноутбук со встроенной батареей',
  'Лэптоп с аккумулятором','Ноутбук без аккумулятора','Ноутбук, батарея в комплекте',
  'Laptop with battery','laptop+charger','Phone case included','телевизор + пульт ДУ',
  'vacuum cleaner supplied with hepa filter','Smartphone bundled with case','手机含充电器','手机配充电线',
  '吸尘器带过滤器','笔记本电脑内置电池','телефон с чехлом','Ноутбук с адаптером питания'],
 '':['010121','0101.21.000.0','8508 11 000 0','телевизор','直流电动机','手机','ноутбук','Laptop',
  'фильтр','масляный фильтр','аккумулятор для автомобиля','картридж для воды','пульт для ворот',
  'vacuum packed food','Адаптер сети','HEADPHONE CASE','telephone case','filter coffee beans','television program',
  'battery tester','smartphone 12GB','пылесос моющий','пылесос 1400 Вт','battery-powered toy','battery laptopstand',
  'пример ноутбука','Аккумуляторный пылесос','коробка с телевизором','smartphonecase','座机充电器','手机 128GB']
}
const expand=()=>{
 const list=[]
 for(const [k,terms] of Object.entries(labels))for(const t of terms)list.push([t,k])
 for(const [a,b,l]of pairs){
  const plain=l==='cn'?a+b:l==='ru'?b+' для '+a:a+' '+b
  for(const q of [plain,plain.toUpperCase(),plain.replaceAll(' ','\u00a0'),'  '+plain+'  ','№ 12 • '+plain+' — SKU-082']){
   list.push([q,'part'])
  }
  for(const q of [a,b])list.push([q,''])
  for(const q of [a+' + '+b,a+(l==='cn'?'含':l==='ru'?' с ':' with ')+b])list.push([q,'set'])
 }
 const matrix=new Map()
 for(const [q,y]of list){
  if(matrix.has(q))assert.equal(matrix.get(q),y)
  matrix.set(q,y)
 }
 return matrix
}
function phrases(){
 const catalog=JSON.parse(fs.readFileSync(path.join(__dirname,'phrases.json'),'utf8'))
 const cards=new Map()
 for(const [type,group] of Object.entries(catalog)){
  assert.ok(['part','set','ask','control'].includes(type)&&Array.isArray(group)&&group.length)
  for(const text of group){
   assert.ok(typeof text==='string'&&text.length>1&&text.length<=240&&!cards.has(text))
   cards.set(text,type==='control'?'':type)
  }
 }
 assert.ok(cards.size>=320)
 let transformed=0
 for(const [text,tag] of cards){
  for(const q of new Set([text,'   '+text.trim()+'   ',text.toUpperCase(),text.replaceAll(' ','\u202f')])){
   assert.equal(detect(q),tag,'query: '+q)
   transformed++
  }
 }
 return {phrases:cards.size,variants:transformed}
}
function exercise(){
 const rows=expand(),counts={part:0,set:0,other:0}
 for(const [q,tag] of rows){
  assert.equal(detect(q),tag,q)
  counts[tag||'other']++
 }
 return counts
}
function compare(){
 const Aho=require('ahocorasick')
 const broad=new AhoCorasickSet()
 function AhoCorasickSet(){
  const ac=new Aho([...new Set(pairs.flatMap(([a,b])=>[a.toLowerCase(),b.toLowerCase()]))])
  this.test=q=>{
   const seen=new Set(ac.search(q.toLowerCase()).flatMap(r=>r[1]))
   return pairs.some(([a,b])=>seen.has(a.toLowerCase())&&seen.has(b.toLowerCase()))
  }
 }
 let missed=0,excess=0
 for(const [q,y] of expand()){
  if(broad.test(q))excess+=Number(y!=='part')
  else missed+=Number(y==='part')
 }
 return {missed,excess}
}
if(require.main===module){
 const checked=exercise(),extended=phrases()
 console.log(JSON.stringify({checked,extended,...(process.argv.includes('--compare')?{broadOnly:compare()}:{})}))
}
module.exports={exercise,compare,phrases}
