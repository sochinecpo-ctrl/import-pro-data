"""Text is not an Excel number. Exercise the actual fixed, extra guard in isolation."""
import subprocess
import unittest

from libipro import price_proof, portable, sitebadge as sb
from libipro.core import ROOT, Refuse, sha


class PriceInterpretation(unittest.TestCase):
    def test_prices_are_not_inferred_from_locale(self):
        code = price_proof.GUARD + r"""
const assert=require('node:assert/strict')
for(const v of ['1,000','1.000','2,001','0001,000','10.110','123.456','2356,100',' 1.234 ']){
 for(const sum of [null, {}, {value:' '}, {value:'2,000'}, {value:'2.000'},
       {value:{formula:'B3*C3',result:2}}, {value:{sharedFormula:'D2',result:2}},
       {value:NaN},{value:Infinity},{value:true},{value:new Date()}])
  assert.equal(textPrice129(v,sum),true)
 for(const sum of [2,'2','2.00','2,00',2000,'2 000'])
  assert.equal(textPrice129(v,{value:sum}),false)
}
for(const v of [1,1.001,1.125,0.125,'0,125','0.125','1','1000','1 000','1\u00a0000','1\u202f000',
                '1 000,125','1.0000','1,01','0.00000001'])
 assert.equal(textPrice129(v,null),false)
assert.match(priceNote129(),/разделитель/)
"""
        subprocess.run(['node', '-'], input=code.encode(), check=True, timeout=20)

    def test_multisheet_rows_keep_the_product_and_its_price_together(self):
        src = (ROOT/'docs/index.html').read_text()
        code = src[src.index('function invoiceBooks18('):src.index('/* Из листов произвольного инвойса')]
        for before, after in price_proof.EDITS:
            if before in code:
                code = code.replace(before, after)
        code += r"""
const assert=require('node:assert/strict')
// Prices here have already passed the invoice parser and are whole numbers.
const dec=x=>({round:()=>x})
function row(name,price=20,other={}){
 return {p:{name,price,qty:2,code:'8508110000',...other},value:price*2}
}
function compare(first,second,change=true){
 const sheet=rows=>({cur:'USD',sum:rows.reduce((s,x)=>s+x.value,0),qty:rows.length*2,rows})
 const doc={list:[{ok:sheet(first)},{ok:sheet(second)}],packing:[]}
 for(const [ix,{ok}] of doc.list.entries()){
  const r=compareInv18(doc,ok,ix)
  assert.equal(r.stop,change)
  assert.equal(r.same,+!change)
  assert.equal(r.different,+change)
 }
}
for(const [a,b] of [['Пылесос 1 400 Вт','Пылесос 1 600 Вт'],['Диск 32 ГБ','Диск 64 ГБ'],
 ['32 GB','64 GB'],['5 MW','5 mW'],['N2','N²'],['123-A','123A'],['吸尘器 1400 瓦','吸尘器 1600 瓦']]){
 compare([row(a)],[row(b)])
 compare([row(a,2),row(b,3)],[row(b,2),row(a,3)])
 compare([row(a),row(a),row(b)],[row(a),row(b),row(b)])
 compare([row(a),row(a),row(b)],[row(a),row(b),row(a)],false)
 const rows=Array.from({length:499},(_,i)=>row('Item '+i,i+1))
 compare([...rows,row(a)],[row(b),...rows])
 compare([...rows,row(a)],[row(a),...rows.slice().reverse()],false)
}
for(const key of ['model43','brand43','maker17','sku43','kg','origin','code','gross8','l','m2']){
 compare([row('One',2,{[key]:'A-2'})],[row('One',2,{[key]:'A2'})])
}
compare([row('  32\u00a0  GB')],[row('32 GB')],false)
compare([row('Café')],[row('Cafe\u0301')],false)
// A rejected sheet must not consume any rows from a later comparison.
// Exact product names also include JS object member names and separators.
const duplicate=row('__proto__'), unique=row('a;["b"]')
const mult=(...items)=>({ok:{cur:'USD',sum:120,qty:6,rows:items}})
const sameRows=mult(duplicate,duplicate,unique)
const alt=mult(unique,unique,duplicate)
const many={list:[sameRows,alt,mult(duplicate,unique,duplicate),mult(unique,duplicate,duplicate)],packing:[]}
for(const i of [0,1,2,3]){
 const r=compareInv18(many,many.list[i].ok,i)
 assert.equal(r.same,i===1?0:2)
 assert.equal(r.different,i===1?3:1)
 assert.equal(r.stop,true)
}
many.list.splice(1,1)
assert.equal(compareInv18(many,sameRows.ok,0).stop,false)
for(const field of ['sum','qty','cur']){
 const copy=structuredClone(sameRows)
 copy.ok[field]=field==='cur'?'CNY':1
 assert.equal(compareInv18({list:[copy,sameRows],packing:[]},copy.ok,0).stop,true)
}
const detectInv18=x=>({kind:x.kind}),parseInv18=x=>x.value
const sheet={value:{cur:'USD',sum:12,qty:2,rows:[row('A',6)]},rowCount:1,kind:'goods'}
for(const state of ['hidden','veryHidden']){
 for(const kind of ['goods','other']){
  const load=()=>invoiceBooks18({worksheets:[sheet,{state,kind,rowCount:1,getRow:()=>({})}]})
  if(kind==='goods'){assert.throws(load,/скрытый лист с товарами/);continue}
  const book=load()
  assert.equal(compareInv18(book,sheet.value,0).stop,false)
  assert.equal(book.list.length,1)
 }
}
for(const extra of [{packing:[{error:true}]},{hiddenError:1}])
 assert.equal(compareInv18({list:[{ok:sheet.value}],packing:[],...extra},sheet.value,0).stop,true)
assert.equal(compareInv18({list:[{ok:sheet.value},{}],packing:[]},sheet.value,0).stop,true)
"""
        subprocess.run(['node', '-'], input=code.encode(), check=True, timeout=20)

    def test_exact_before_after_accepted_on_web_and_disk(self):
        fixed = (ROOT/'docs/index.html').read_bytes()
        page = sb.restrict_calendar(sb.restrict_periods(sb.local_day(fixed)))
        if hasattr(sb,'fast_share'):
            page = sb.fast_share(page)
        safe = sb.price_proof(page)
        self.assertEqual(sb.price_proof(safe, True), page)
        self.assertEqual(sha(page),sha(sb.price_proof(safe, True)))
        edits = portable.edits(b'{}')[0][-1]
        for original, changed in price_proof.EDITS:
            self.assertIn((original,changed), edits)
            self.assertEqual(safe.count(changed.encode()),1)
            self.assertNotIn(original.encode(),safe)
            with self.assertRaises(Refuse):
                sb.price_proof(safe.replace(changed.encode(),original.encode(),1), True)
        self.assertEqual(safe.count(b'if(!value.eq(total))stop('),1)
        with self.assertRaises(Refuse):
            sb.price_proof(safe)
        with self.assertRaises(Refuse):
            sb.price_proof(page.replace(b'if(!value.eq(total))stop(',b'if(false)stop(',1))
