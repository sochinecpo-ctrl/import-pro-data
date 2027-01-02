"""A bounded fast path and single-call reuse. Both transformations are individually reversible."""
from .core import P, require

p=P(__file__).with_name('share128.js')
require(not p.is_symlink() and p.is_file() and 1200<p.stat().st_size<6000,
        'Проверьте размер модуля распределения расходов')
FAST=p.read_bytes().decode()
require('</script' not in FAST.lower() and '\r' not in FAST,'Проверьте модуль распределения расходов')
CORE=(
    ('function split(total,weights,order){let w=weights,sum=',
     FAST+'function splitDecimal128(total,weights,order){let w=weights,sum='),
    ('function validate(s){','function validate(s,accept128=null){'),
    ("err(1,'goods.0.price','Слишком большая сумма. Проверьте числа.')}",
     "err(1,'goods.0.price','Слишком большая сумма. Проверьте числа.');if(!es.length&&typeof accept128==='function')accept128(r)}"),
)
DISPLAY=(
    ("   const bad8=validate(q)\n   let r=bad8.length?null:calc(q)",
     """   let r=null
   const bad8=validate(q,result128=>{r=result128})
   if(bad8.length)r=null
   else if(!r)throw Error('Проверка инвойса не вернула расчёт. Загрузите инвойс заново.')"""),
)

def search_part(name):
    file=P(__file__).with_name(name)
    require(file.is_file() and not file.is_symlink() and 500<file.stat().st_size<6000,
            'Проверьте файл поиска')
    part=file.read_bytes().decode()
    require('</script' not in part.lower() and '\r' not in part,'Проверьте код поиска')
    return part

PREFIX=search_part('bisect130.js')+search_part('prefix130.js')
CORE+=(
    ('function ordered9(keys){',PREFIX+'function ordered9(keys) {'),
    ("ordered9(Object.keys(tnvedLookup).sort().filter(c=>c.startsWith(q.replaceAll(' ','')))).slice(0,12)",
     "Prefix130.range(q.replaceAll(' ',''),true)"),
)
DISPLAY+=(
    (r"const tariffCodes58=Object.keys(tnvedLookup).filter(c=>/^\d{10}$/.test(c)).sort()",
     "let tariffCodes58=Prefix130.rebuild(Object.keys(tnvedLookup))"),
    ('tariffCodes58.filter(c=>c.startsWith(clean))','Prefix130.range(clean)'),
    ('for(const c of tariffCodes58){\n     if(!c.startsWith(p))continue',
     'for(const c of Prefix130.range(p)){'),
    ('tariffCodes58.filter(k=>k.startsWith(p)).map','Prefix130.range(p).map'),
    ('tariffCodes58.splice(0,tariffCodes58.length,...[...liveCodes].sort())',
     'tariffCodes58=Prefix130.rebuild(liveCodes)'),
    ('Object.keys(tnvedLookup).filter(c=>c.startsWith(cn)).sort()','Prefix130.range(cn)'),
    ('Object.keys(tnvedLookup).some(a=>a.startsWith(c))','Prefix130.range(c).length>0'),
)

PARTS=search_part('parts131.js')
CORE+=(
    ('function findMatches8(q){',PARTS+"function findMatches8(q) {\n if(ItemIntent131.intent(q)==='part')return []"),
    ("'<span>Совпадений нет. Проверьте код или сократите название.</span>'",
     '"<span>"+(ItemIntent131.intent(qread18("code"))==="part"?ItemIntent131.tip:"Совпадений нет. Проверьте код или сократите название.")+"</span>"'),
    ("v.length<2?'Введите хотя бы две буквы.':'Нет совпадения. Попробуйте другое название или проверьте цифры кода.'",
     "ItemIntent131.intent(v)==='part'?ItemIntent131.tip:v.length<2?'Введите хотя бы две буквы.':'Нет совпадений. Уточните название или проверьте код.'"),
)
DISPLAY+=(
    ("if(accessories&&!numbers.length)return {codes:[],reason:'part'}",
     """const kind131=ItemIntent131.intent(key)
    if(kind131==='ask')return {codes:[],reason:'ask'}
    if(kind131==='part'||(!kind131&&accessories&&!numbers.length))return {codes:[],reason:'part'}
    if(kind131==='set'&&numbers.length)return {codes:numbers,reason:'set'}"""),
    ("const result={codes,reason}\n    if(lookupCache58.size",
     "const result={codes,reason:kind131==='set'?'set':reason}\n    if(lookupCache58.size"),
    ("'Похоже, речь о принадлежности или запчасти. Код готового устройства для неё может не подойти. Ищите саму деталь по функции и материалу.'",
     'ItemIntent131.tip'),
    ("if(reason==='part')return note58(",
     "if(reason==='ask')return note58(ItemIntent131.ask,'caution')\n    if(reason==='set'&&!n)return note58('Проверьте состав комплекта. Уточните, как поставляются товары, и поищите их отдельно.','caution')\n    if(reason==='part') return note58("),
    ("reason==='related'?'Похожие товары':'Подходящие варианты'",
     "reason==='set'?'Позиции для сверки':reason==='related'?'Похожие товары':'Варианты для проверки'"),
    ("(reason==='kettle'?note58(",
     "(reason==='set'?note58('Проверьте состав комплекта. Код основного товара может не охватывать всю поставку.','caution'):reason==='kettle'?note58("),
)

# Earlier releases must be recoverable as-is. This separate, reversible step
# only replaces the lexical filter and the two "no suggestions" strings.
SEARCH_132=(
    (PARTS, search_part('parts132.js')),
    ("if(ItemIntent131.intent(q)==='part')return []", "if(ItemIntent131.prompt(q))return []"),
    ('ItemIntent131.intent(qread18("code"))==="part"?ItemIntent131.tip:',
     'ItemIntent131.prompt(qread18("code"))||'),
    ("ItemIntent131.intent(v)==='part'?ItemIntent131.tip:v.length<2?'Введите хотя бы две буквы.':'Нет совпадений. Уточните название или проверьте код.'",
     "ItemIntent131.prompt(v)||(v.length<2?'Введите хотя бы две буквы.':'Нет совпадений. Уточните название или проверьте код.')"),
)
