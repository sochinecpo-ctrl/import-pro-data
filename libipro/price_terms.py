"""Additional value tests in EAEU headings, independent of the amount of duty.

The classification value is entered from the supporting documents in EUR.
Do not use the invoice total, duty rate or customs value as a substitute.
Rows in "other" buckets have no implicit numeric rule. Mixed lines need review.
"""
import json

# Explicit paths, including parent conditions. Group 20, pp. 25–46, group 22,
# p. 23, group 28, p. 6, group 58, p. 5 and group 84, p. 86. Four paths
# must satisfy *both* >18 and >30 per 100 kg, i.e. the strict >30 bound.
GROUPS = (
    ('net100', '<=', 30,
     '2009111100 2009119100 2009191100 2009199100 2009291100 2009299100 2009315101 '
     '2009315109 2009315901 2009315909 2009319101 2009319109 2009319901 2009319909 '
     '2009391100 2009395100 2009395500 2009395900 2009399100 2009399500 2009399900 '
     '2009491100 2009811100 2009893400 2009893500 2009902100 2009907100 2009907300 '
     '2009907900 2009909200 2009909400 2009909500 2009909600 2009909700 2009909800'),
    ('net100', '>', 30,
     '2009311100 2009311900 2009393101 2009393109 2009393901 2009393909 2009493000 '
     '2009499901 2009509002 2009509003 2009611003 2009611004 2009695101 2009712002 '
     '2009719901 2009791902 2009791903 2009793001 2009799802 2009813101 2009813103 '
     '2009813108 2009891902 2009891903 2009897101 2009897103 2009897108 2009897301 '
     '2009897303 2009897308 2009897901 2009897903 2009897908 2009901902 2009901903 '
     '2009904101 2009904102 2009904104 2009904107 2009904901 2009904903 2009904908 '
     '2009905101 2009905102 2009905104 2009905107 2009905901 2009905903 2009905908'),
    ('net100', '>', 18,
     '2009611002 2009611007 2009695109 2009695900 2009712001 2009793009 2009895000'),
    ('net100', '<=', 18,
     '2009619000 2009697100 2009697900 2009699000 2009903100'),
    ('net100', '<=', 22,
     '2009691100 2009791100 2009891100 2009901100'),
    ('ethanol', '>', 7.9,
     '2208403100'),
    ('ethanol', '>', 2,
     '2208409100'),
    ('flask', '<=', 224,
     '2805401000'),
    ('net', '>', 35,
     '5810101000'),
    ('net', '>', 17.5,
     '5810911000 5810921000 5810991000'),
    ('machine', '>', 65,
     '8452101100'),
)
DOUBLE = ('2009611003', '2009611004', '2009695101', '2009793001')
DEFINITIONS = json.dumps(GROUPS, separators=(',', ':'))
NESTED = json.dumps(DOUBLE, separators=(',', ':'))

JS = r"""
const Price41=(()=>{
 const table=new Map(),dual=new Set("""+NESTED+r""")
 for(const [kind,operator,limit,codes]of """+DEFINITIONS+r"""){
  const rule=Object.freeze([operator==='>',limit,kind==='net100'?100:1,false,kind])
  for(const c of codes.split(' ')){
   if(table.has(c)||!/^\d{10}$/.test(c))throw Error('Повтор или ошибка кода в ценовых условиях.')
   table.set(c,rule)
  }
 }
 if(table.size!==108)throw Error('Неполный перечень ценовых условий.')
 const unit=t=>t[4]==='machine'||t[4]==='flask'||t[4]==='ethanol'
 function label(t){
  const suffix={machine:'за одну машину без рамы, столика и тумбочки',flask:'за флягу 34,5 кг нетто на условиях FOB',
   ethanol:'за 1 л чистого спирта',net:'за 1 кг нетто',net100:'за 100 кг нетто'}
  return (t[0]?'Более ':'Не более ')+String(t[1]).replace('.',',')+' € '+suffix[t[4]]
 }
 function field(t){
  return ({machine:'Цена машины без принадлежностей, €',flask:'Цена FOB за одну флягу, €',
           ethanol:'Цена за 1 л чистого спирта, €'})[t[4]]||'Стоимость всей строки для сверки, €'
 }
 function hint(c,t){
  const note={machine:'Исключите стоимость рамы, столика или тумбочки. Сверьте характеристики и массу машины.',
    flask:'Проверьте, что каждая фляга имеет нетто-массу 34,5 кг. Укажите цену FOB за одну флягу.',
    ethanol:'Введите цену за литр чистого спирта по документам. Литр напитка и литр чистого спирта различаются.',
    net:'Для сравнения за килограмм используем вес без упаковки.',
    net100:'Сравниваем стоимость строки за 100 кг нетто. Сверьте также состав, число Брикса и упаковку.'}
  return note[t[4]]+(dual.has(c)?' В ЕТТ два порога. Необходимо превысить и 18, и 30 € за 100 кг.':'')+
   (unit(t)?' Разные цены разделите на строки.':' Укажите сумму в евро по документам, без усреднения разных товаров.')
 }
 function matches(code,title,t){
  const marks=title.match(/евро(?![а-яё])|€|\bEUR\b/giu)||[]
  if(!t)return !marks.length
  const n=String(t[1]).replace('.',',')
  if(!t[4]){
   const word=t[0]?'не менее ':'не превышающей '
   return marks.length===1&&title.includes('франко-границы страны ввоза')&&title.includes(word+n+' евро за '+t[2]+' кг '+(t[3]?'брутто':'нетто')+'-массы')
  }
  if(t[4]==='net100'){
   const texts=Array.from(title.matchAll(/стоимостью, (не )?превышающей (\d+) евро за 100 кг нетто-массы/g),m=>(m[1]?'<=':'>')+m[2])
   const wanted=(t[0]?'>':'<=')+n
   return marks.length===texts.length&&texts.join('|')===(dual.has(code)?'>18|':'')+wanted
  }
  const value={net:'ценой более '+(n==='17,5'?'17,50':n)+' евро/кг (нетто-масса)',
   machine:'швейные машины стоимостью (без рам, столиков или тумбочек) более 65 евро',
   flask:'во флягах нетто-массой 34,5 кг (стандартная масса), ценой на условиях FOB за каждую флягу не более 224 евро',
   ethanol:'стоимостью более '+n+' евро за 1 л чистого спирта'}
  return marks.length===1&&!!value[t[4]]&&title.endsWith(value[t[4]])
 }
 function warning(c,db){
  if(typeof c!=='string'||!/^\d{10}$/.test(c))return ''
  const basis=groupRules17({code:c}).limits?.[c]||table.get(c)
  const current=db||Feed27.currentDB()
  if(!current&&!Editions27.current().runtime)return ''
  const name=current?.items?.[c]?.name
  if(typeof name!=='string'&&!basis)return ''
  if(typeof name==='string'&&matches(c,name,basis))return ''
  return 'Ценовое условие кода '+c+' требует проверки по действующей редакции ЕТТ. Итог закрыт.'
 }
 function input(p,t){
  return gap8('<h3>Проверка цены для кода</h3>',hint8('<b>'+label(t)+'</b> · '+link(urlFor(p.code),'Условие в ЕТТ')),
   hint8(hint(p.code,t)),!unit(t)&&!positive39(p.kg)?b8('Указать вес нетто','go8(0)','out8'):'',
   number8(key8('borderEUR17'),field(t),'По подтверждающим документам',{blank:true}),
   '<div id="border17" aria-live="polite">'+borderMath17(p)+'</div>',
   hint8('Цена используется только для сверки кода. Она не заменяет сумму инвойса или таможенную стоимость.'))
 }
 return Object.freeze({get:c=>table.get(c),label,field,hint,unit,matches,warning,input})
})()
"""

CORE = (
 ("const needsBorder17=p=>groupRules17(p).limits?.[p.code]",
  "const needsBorder17=p=>groupRules17(p).limits?.[p.code]||Price41.get(p.code)"),
 ("function borderLabel17(t){",
  "function borderLabel17(t){\n if(t[4])return Price41.label(t)"),
 (" const [minimum,threshold,unit,gross]=t,weight=gross?p.gross8:p.kg",
  " const [minimum,threshold,unit,gross,mode]=t,weight=mode&&Price41.unit(t)?1:gross?p.gross8:p.kg"),
 ("b=mul(threshold,weight),good=minimum?!a.lt(b):!a.gt(b)",
  "b=mul(threshold,weight),good=minimum?(mode?a.gt(b):!a.lt(b)):!a.gt(b)"),
 ("return hint8('Для кода '+e8(p.code)+' проверьте цену на границе ЕАЭС. '+borderLabel17(t)+'.')",
  "return hint8('Для кода '+e8(p.code)+(t[4]?' сверьте цену по документам. ':' проверьте цену на границе ЕАЭС. ')+borderLabel17(t)+'.')"),
 (" const cmp=digits17(+j.n)+' € за '+digits17(j.unit)+' кг'",
  """ const basis41=needsBorder17(p)
 if(basis41[4]&&Price41.unit(basis41))return dot8(j.good?'Указанная цена соответствует порогу. Остальные признаки кода проверьте отдельно.':j.why,j.good?'':'problem8')
 const cmp=digits17(+j.n)+' € за '+digits17(j.unit)+' кг'"""),
 (" const g=t[3],cv=chargePreview17(x)",
  " if(t[4])return Price41.input(p,t)\n const g=t[3],cv=chargePreview17(x)"),
 ("if(needsBorder17(p))list.push('Уточнить цену на границе')",
  "if(needsBorder17(p))list.push(needsBorder17(p)[4]?'Проверить цену по условиям кода':'Уточнить цену на границе')"),
 ("if(needsBorder17(p))detail.push('Нужны цена всей партии товара на границе в евро и масса в единицах, указанных в примечании.')",
  "if(needsBorder17(p))detail.push('Цена для классификации · '+borderLabel17(needsBorder17(p))+'. Сверьте единицу и условия по документам.')"),
 ("Сверьте валюту, цену на границе и вид массы, указанный в примечании.",
  "Сверьте вид стоимости, валюту и единицу в описании кода. Проверьте документы на каждую позицию."),
 ("'Цена по ЕТТ','Стоимость на границе, €','Масса сравнения, кг'",
  "'Условие ЕТТ','Цена для сверки кода, €','Масса сравнения, кг'"),
 ("p.borderEUR17||'',needsBorder17(p)?p[needsBorder17(p)[3]?'gross8':'kg']:''",
  "needsBorder17(p)?p.borderEUR17||'':'',needsBorder17(p)&&!Price41.unit(needsBorder17(p))?p[needsBorder17(p)[3]?'gross8':'kg']:''"),
 ("borderEUR17:'Цена на границе'", "borderEUR17:'Цена для сверки кода'"),
 (" const exact=+j.n!==Number(j.n.toFixed(8))",
  " const exact=!j.n.eq(j.n.toFixed(8))"),
 (" const errors=validate(s)\n if(errors.length){\n  const first=errors[0][2]",
  """ const prior41=needsBorder17(p)
 if(prior41)return stop('Сверьте цену в полном расчёте. Для этого кода действует условие ЕТТ. '+borderLabel17(prior41)+'.')
 const errors=validate(s)
 if(errors.length){
  const first=errors[0][2]"""),
 ("function dateClear8(p){", "function dateClear8(p){\n p.borderEUR17=0"),
 ("if(i!=null){resetProduct8(next,false);next.row43='';", "if(i!=null){resetProduct8(next,false);next.borderEUR17=0;next.row43='';"),
 (r" if(/\.(price|qty|kg|gross8)$/.test(k))p.borderEUR17=0",
  r""" if(/\.(price|qty|kg|gross8|abv|l|cur|origin|name)$/.test(k)&&p.borderEUR17){
  p.borderEUR17=0
  const old41=$('w8-goods-'+idx8+'-borderEUR17')
  if(old41)old41.value=''
  if($('border17'))$('border17').innerHTML=borderMath17(p)
 }"""),
)

DISPLAY = (
 ("      p.code=c;label=fmt58(c);defaultHigh8(p,q)", "      p.code=c;p.borderEUR17=0;label=fmt58(c);defaultHigh8(p,q)"),
)
