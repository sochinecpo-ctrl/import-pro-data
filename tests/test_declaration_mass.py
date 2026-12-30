"""Behavioural checks for declaration/invoice differences. No file or network access in JS."""
import subprocess
import unittest
from libipro.declaration_mass import MASS


class DeclarationMass(unittest.TestCase):
    def js(self, case):
        # The extractor needs just direct children, localName, text and two attributes.
        # Work in integer millionths so the stub never rounds a valid test quantity.
        src = r"""
'use strict'
const assert=require('node:assert/strict')
const field18=(node,k)=>node.children.filter(x=>x.localName===k)
const stateKey=r=>'i'+r.n,num=String
function dec(x){
 const [a,b='']=String(x).split('.')
 const n=BigInt(a)*1000000n+BigInt(b.padEnd(6,'0'))
 const wrap=n=>({gt:y=>n>dec(y).n,n,minus:y=>wrap(n-dec(y).n),
  toFixed:()=>{const p=n<0n?-n:n;return (n<0n?'-':'')+(p/1000000n)+('.'+String(p%1000000n).padStart(6,'0')).replace(/0+$/,'').replace(/\.$/,'')}})
 return wrap(n)
}
const target='UnifiedNetMassMeasure'
const node=(v,more={},tag=target)=>({
 localName:tag,textContent:v,children:[],namespaceURI:'urn:EEC:M:SimpleDataObjects:v0.4.0',
 getAttribute:k=>({measurementUnitCode:'166',measurementUnitCodeListId:'2016',...more})[k]
})
const read=(...children)=>massFrom75({children},target)
function compareCell(e,label,a,b,address,mode){
 const missing=a===''||b===''
 assert.equal(mode,'number')
 e.items.push({label,address,missing,a,b,equal:!missing&&dec(a).n===dec(b).n})
}
const row=Object.freeze({n:2,p:Object.freeze({kg:2.000001,gross8:2.5,row43:5}),k:'8513100000'})
const run=(...children)=>{
 const record={items:[],paid2010:{a:'25',b:'25',equal:true}}
 const summary=compareMass75([row],new Map([[row.k,1]]),new Map([[1,{children}]]),new Map([['i2',record]]))
 assert.deepEqual(record.paid2010,{a:'25',b:'25',equal:true})
 return [summary,...record.items]
}
""" + MASS + case
        run = subprocess.run(['node', '--no-warnings', '-'], input=src,
                             capture_output=True, text=True, timeout=12)
        self.assertEqual(run.returncode, 0, run.stderr)

    def test_two_attributes_are_needed_for_kilograms(self):
        self.js(r"""
assert.equal(read(node('2.000001')).kg,'2.000001')
for(const attrs of [
 {measurementUnitCode:null}, {measurementUnitCode:'168'}, {measurementUnitCode:'kg'},
 {measurementUnitCodeListId:null}, {measurementUnitCodeListId:'foreign'}]){
 const result=read(node('2.000001',attrs))
 assert.match(result.why,/единица/)
 assert.equal(result.kg,undefined)
}
""")

    def test_missing_or_repeated_xml_is_not_zero(self):
        self.js(r"""
assert.match(read().why,/нет в XML/)
assert.match(read(node('1'),node('1')).why,/повтор/)
assert.match(read({...node('1'),namespaceURI:'urn:unrelated'}).why,/формат/)
assert.match(read({...node('1'),children:[node('2')]}).why,/число/)
for(const x of ['0','0.000000','-1','1.0000001','1e4','2,50','','NaN','Infinity']){
 assert.equal(read(node(x)).kg,undefined,x)
}
""")

    def test_net_and_gross_stay_on_their_original_item(self):
        self.js(r"""
const [message,n,g]=run(node('2.1'),node('2.54',{},'UnifiedGrossMassMeasure'))
assert.match(message,/различается · 1/)
assert.match(n.address,/строка 5 в Excel ↔ товар 1 в XML/)
assert.equal(n.massDelta75,'+0,099999 кг')
assert.equal(g.massDelta75,'+0,04 кг')
assert.equal(n.netFrom75,'2.000001');assert.equal(n.netTo75,'2.1')
assert.equal(n.massKg75,'0.099999')
assert.equal(n.a,'2,000001');assert.equal(g.b,'2,54')
""")

    def test_precision_and_sign_instead_of_float_rounding(self):
        self.js(r"""
for(const [kg,delta]of [['2.000002','+0,000001 кг'],['2','-0,000001 кг'],['1.999001','-0,001 кг']]){
 const [summary,n,g]=run(node(kg),node('2.500000',{},'UnifiedGrossMassMeasure'))
 assert.equal(n.massDelta75,delta);assert.equal(g.equal,true)
 assert.equal(g.massDelta75,undefined);assert.equal(n.missing,false)
}
""")

    def test_unusable_pair_does_not_get_credit(self):
        self.js(r"""
const [summary,n,g]=run(node('2.000001'),node('1.999999',{},'UnifiedGrossMassMeasure'))
assert.match(summary,/требует сверки/)
for(const v of [n,g]){
 assert(v.missing)
 assert.equal(v.massKg75,undefined)
 assert.match(v.address,/брутто меньше нетто/)
}
const [absent,a,b]=run()
assert.match(absent,/требует сверки/)
assert(a.missing&&b.missing)
""")

    def test_equal_quantities_with_different_decimal_formats(self):
        self.js(r"""
const [msg,n,g]=run(node(' 2.000001 '),node('2.500000',{},'UnifiedGrossMassMeasure'))
assert.match(msg,/совпал · 1/)
assert.equal(n.equal,true);assert.equal(g.equal,true)
assert.equal(n.massKg75,undefined);assert.equal(g.massKg75,undefined)
assert(!n.missing&&!g.missing)
""")
