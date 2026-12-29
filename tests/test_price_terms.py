"""Check the verified page and the frozen heading texts against the ETT reading."""
from unittest import TestCase
from hashlib import sha256
import json
import subprocess
import re
from libipro import sitebadge as sb, price_terms as pt
from libipro.core import ROOT, read


class ValueTerms(TestCase):
    @classmethod
    def setUpClass(cls):
        html = sb.local_day((ROOT/'docs/index.html').read_bytes()).decode()
        start = html.rindex('<script>', 0, html.index('module.exports = Big;'))+8
        lib = html[start:html.index('</script>', start)]
        def fn(name):
            i = html.index('function '+name+'(')
            return html[i:html.index('\n}', i)+2]+'\n'
        actual = html[html.index('const Price41='):html.index('const needsBorder17=')]
        assert actual.startswith(pt.JS.strip())
        key = html.index('const needsBorder17=')
        titles = read(ROOT/'data/embedded.json.gz')['items']
        cls.labels = {k:v['name'] for k,v in titles.items()
                      if re.search(r'евро(?![а-яё])|€|\bEUR\b', v['name'], re.I)}
        # Read real headings, without using a live server or market data from the test runner.
        cls.script = ("'use strict'\n"+lib+"\nconst Big=module.exports\n"+
                      "const assert=require('node:assert/strict')\n"+
                      "const titles="+json.dumps(cls.labels, ensure_ascii=False)+"\n"+
                      "const dec=x=>new Big(x),mul=(a,b)=>dec(a).times(b)\n"+
                      "const groupRules17=()=>({})\n"+pt.JS+'\n'+
                      html[key:html.index('\n',key)]+'\n'+
                      fn('positive39')+fn('border17')+fn('borderLabel17'))

    def js(self, code):
        p = subprocess.run(['node','--no-warnings','-'], text=True,
                           capture_output=True, input=self.script+code, timeout=15)
        self.assertEqual(p.returncode, 0, p.stderr[-1000:])

    def test_frozen_ett_groups(self):
        # Independent aggregation of the 108 keyed commodity descriptions in
        # ETT groups 20, 22, 28, 58 and 84, including the strongest lower bound.
        rules = sorted((c,op,t,k) for k,op,t,cs in pt.GROUPS for c in cs.split())
        self.assertEqual(len({x[0] for x in rules}),108)
        self.assertEqual(sha256(json.dumps(rules,separators=(',',':')).encode()).hexdigest(),
                         '0da6eb673f0b7f1ba21de7f48337c3247c36dfa56457827f3f7d50960428e14f')
        self.assertEqual(len(self.labels),126)
        others = set(self.labels)-{x[0] for x in rules}
        self.assertEqual(len(others),18)
        self.assertEqual({k[:2] for k in others},{'02','84','94'})

    def test_no_unrecognised_unit_or_new_price_text(self):
        self.js("""
let count=0
for(const [c,name] of Object.entries(titles)){
 const rule=Price41.get(c)
 if(!rule)continue
 count++
 const flag=label=>Price41.warning(c,{items:{[c]:{name:label}}})
 assert.equal(flag(name),'',c)
 for(const other of ['',name.replace('евро','рублей'),name+' более 1 евро',name+' 60 EUR',
                    name+' более 1 €',name.replace(/(\\d+)(,\\d+)? евро/g,'94 евро')]){
  assert.match(flag(other),/закрыт/,c)
 }
}
assert.equal(count,108)
assert.ok(Price41.warning('0000000000',{items:{'0000000000':{name:'Цена не более 13 евро'}}}))
assert.equal(Price41.warning('0000000000',{items:{'0000000000':{name:'Европейский товар'}}}),'')
""")

    def test_two_levels_of_commodity_descriptions(self):
        self.js("""
for(const code of ['2009611003','2009611004','2009695101','2009793001']){
 const product={code,kg:100},rule=needsBorder17(product)
 assert.match(Price41.hint(code,rule),/18, и 30/)
 assert.equal(border17(product,25).good,false)
 assert.equal(border17(product,30).good,false)
 assert.equal(border17(product,30.000001).good,true)
 assert.equal(Price41.matches(code,titles[code].replace('18 евро','12 евро'),rule),false)
}
""")

    def test_strict_and_inclusive_comparison_use_exact_decimal_math(self):
        self.js("""
let n=0
for(const code of Object.keys(titles)){
 const t=Price41.get(code)
 if(!t)continue
 const [min,value,unit]=t
 const a={code,kg:unit,gross8:unit*2}
 for(const invalid of [null,undefined,NaN,'5',-1,0,Infinity,2e12]){
  assert.equal(border17(a,invalid).field,'borderEUR17')
  assert.ok(!border17(a,invalid).good)
 }
 for(const d of [-1,0,1]){
  const v=Number((value+d/1e6).toFixed(6))
  assert.equal(border17(a,v).good,min?d>0:d<=0,code)
 }
 if(!Price41.unit(t)){
  assert.equal(border17({...a,kg:0},value).field,'borderMass17')
  assert.equal(border17({...a,kg:unit/2},value/2).good,!min)
  assert.equal(border17({...a,kg:unit/2},value).good,min)
 }else{
  assert.equal(border17({...a,kg:0},value).good,!min)
  assert.equal(border17({...a,kg:300},value).good,!min)
 }
 n++
}
assert.equal(n,108)
""")

    def test_customer_units(self):
        self.js("""
for(const [code,part]of [['2805401000','FOB'],['2208403100','спирта'],
 ['8452101100','машин'],['5810101000','1 кг нетто'],['2009111100','100 кг нетто']]){
 const t=Price41.get(code)
 assert.ok(borderLabel17(t).includes(part))
 assert.ok(Price41.field(t).includes('€'))
 assert.ok(Price41.hint(code,t))
}
""")
