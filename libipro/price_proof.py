"""Check full invoice rows and quarantine ambiguous text prices before import.

A numeric cell is already a number. Do not infer a supplier's locale from
the column heading or an unrelated row. A literal line amount must also
pass the existing exact quantity, rounding, currency and footer checks.
No reinterpretation or change to Decimal arithmetic takes place here.
"""
GUARD=r"""function groupedPrice129(v){
 if(typeof v!=='string')return false
 const m=/^([0-9]+)[,.][0-9]{3}$/.exec(v.trim())
 return !!(m&&/[1-9]/.test(m[1]))
}
function priceNote129(){
 return 'разделитель в цене можно понять по-разному. Сумма может отличаться в 1 000 раз. Запишите тысячи без разделителя (1000), а дробную цену числом в Excel или добавьте знак после запятой (1,1250).'
}
function textPrice129(raw,cell){
 if(!groupedPrice129(raw))return false
 const v=cell?.value
 // A formula (even with a cached result) or a calculated subtotal cannot
 // independently attest which meaning the supplier intended for the price.
 return !(typeof v==='number'&&Number.isFinite(v)||typeof v==='string'&&v.trim()&&!groupedPrice129(v))
}
"""
LINE="const qty=invNumber18(get('qty'),0,invCol18(map,'qty',j)),price=invNumber18(get('price'),8,invCol18(map,'price',j))"
# Keep the whole row together. Case, punctuation and compatibility
# characters are significant in technical specifications and SKUs.
# Exact counts keep duplicate positions separate on each sheet.
OLD_ROWS="const sig=z=>JSON.stringify([z.cur,z.sum,z.qty,z.rows.map(x=>[x.p.code,x.p.qty,+dec(x.p.price).round(8,1),x.value,x.p.origin,x.p.kg,x.p.gross8,x.p.l,x.p.m2,...['brand43','model43','sku43','maker17'].map(k=>normalize17(x.p[k]))]).sort((a,b)=>JSON.stringify(a).localeCompare(JSON.stringify(b)))])"
ROWS=r"""const token129=v=>v==null||v===''?'':String(v).normalize('NFC').trim().replace(/\s+/gu,' ')
 const key129=({p,value})=>JSON.stringify([
  p.code,p.qty,dec(p.price).round(8,1).toString(),value,p.origin,p.kg,p.gross8,p.l,p.m2,
  token129(p.name),token129(p.brand43),token129(p.model43),token129(p.sku43),token129(p.maker17)
 ])
 let selected129
 function matches129(z){
  if(z.cur!==a.cur||z.sum!==a.sum||z.qty!==a.qty||z.rows.length!==a.rows.length)return false
  if(!selected129){
   selected129=new Map()
   for(const x of a.rows){
    const k=key129(x)
    selected129.set(k,(selected129.get(k)||0)+1)
   }
  }
  // Each other sheet must account for every occurrence in the selected sheet.
  const remaining=new Map(selected129)
  for(const x of z.rows){
   const k=key129(x),n=remaining.get(k)
   if(!n)return false
   if(n===1)remaining.delete(k)
   else remaining.set(k,n-1)
  }
  return !remaining.size
 }"""
EDITS=(
    (OLD_ROWS,ROWS),
    ('else if(sig(a)===sig(ok))same++','else if(matches129(ok))same++'),
    # Stop at the parser, before either the simple or advanced import can
    # offer a visible version by default. Leave hidden lookup tables alone.
    ('if(unsafe)hiddenError++',
     """if(unsafe)hiddenError+=1
   if(sh.rowCount&&detectInv18(sh).kind==='goods')
    throw Error('В книге есть скрытый лист с товарами. Сравнить версии нельзя. Откройте скрытые листы или загрузите окончательный инвойс отдельно.')"""),
    ('sh=>sh.rowCount&&!/^(инструкция|instructions?)$/i.test(sh.name)',
     "sh=>sh.rowCount&&(!/^(инструкция|instructions?)$/i.test(sh.name)||detectInv18(sh).kind==='goods')"),
    ('return {same,different,unknown,broken,checked,mismatch,stop:!!(different||mismatch)}',
     'return {same,different,unknown,broken,checked,mismatch,stop:!!(different||mismatch||unknown||broken||doc.hiddenError)}'),
    ("if(chk.same)msg('Ещё на '+chk.same+' листе совпадают коды, количества, цены и суммы. Переносится одна копия.')",
     "if(chk.same&&!chk.stop)msg('Товары, цены и количества совпадают. Загрузим только выбранный лист.')"),
    ('Массы из отдельных упаковочных листов не переносим.',
     'Сравнить данные нельзя. Исправьте ошибки или загрузите проверенный товарный лист отдельно.'),
    ('Другой товарный лист не удалось сопоставить. Проверьте его назначение и версию инвойса вручную.',
     'Не удалось прочитать другой лист с товарами. Проверить совпадение нельзя. Исправьте лист или загрузите окончательный инвойс отдельно.'),
    ('На другом листе различаются состав, количество, цены или валюта. Уточните окончательный инвойс и загрузите его отдельно.',
     'На листах отличаются названия, характеристики товаров или данные о покупке. Можно выбрать неверную версию. Уточните окончательный инвойс и загрузите его отдельно.'),
    ('function invNumber18(t,n,context,allowZero=false){',
     GUARD+'function invNumber18(t,n,context,allowZero=false) {'),
    (LINE,"""const priceText129=get('price')
  if(textPrice129(priceText129,map.sum?r.getCell(map.sum):null))
   stop(invCol18(map,'price',j)+' '+priceNote129())
  const qty=invNumber18(get('qty'),0,invCol18(map,'qty',j)),price=invNumber18(priceText129,8,invCol18(map,'price',j))"""),
    # The separate legacy template has no independent line-total column.
    ("if(invoice){checkMerged44(ws,map,j,fail);normalizeRow17(values,row,config,zeroes,err);",
     """if(invoice){checkMerged44(ws,map,j,fail);
  if(map[3]>0&&groupedPrice129(row.getCell(map[3]).value))err('цена за единицу — '+priceNote129())
  normalizeRow17(values,row,config,zeroes,err);"""),
    ("if(row.length!==6||!date18(dt)||!",
     """if(groupedPrice129(cost))return bad(pos+'Цена — '+priceNote129())
   if(row.length!==6 || !date18(dt)||!"""),
)
