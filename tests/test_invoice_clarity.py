"""Run pricing invariants on the same JavaScript and decimal library as the page."""
from unittest import TestCase
import subprocess
from libipro import sitebadge as sb
from libipro.core import ROOT


class PhysicalInput(TestCase):
    @classmethod
    def setUpClass(cls):
        src = (ROOT/'docs/index.html').read_bytes()
        view = sb.display_units(src).decode()
        code = view[view.index('   function requiredMass42('):view.index('   function details264(')]
        cls.mass_script = code + """
const tariff=p=>p,parseDutyText=p=>({mode:'percent',specific:p.unit?{unit:p.unit}:null})
const DayRates34={guard:q=>q.paused},Editions27={block:()=>false},own={q:{}}
const tariffHold13=c=>c==='hold',b58=(k,t,cls,attrs)=>attrs+' '+t
const Price41={unit:t=>['machine','flask'].includes(t[4])}
"""
        html = sb.local_day(src).decode()
        body = html[html.rindex('<script>', 0, html.index('module.exports = Big;'))+8:]
        body = body[:body.index('</script>')]
        assert 'big.js' in body and 'module.exports = Big;' in body

        def extract(start):
            i = html.index('function '+start+'(')
            return html[i:html.index('\n}', i)+2]+'\n'

        cls.actual = "'use strict'\n"+body+'\nconst Big = module.exports\n'
        for k in ('positive39','required39','exactQuantity8','border17'):
            cls.actual += extract(k)
        cls.actual += """
const assert=require('node:assert/strict')
const dec=x=>new Big(x),mul=(...xs)=>xs.reduce((v,x)=>v.times(x),dec(1))
const seasonWarning9=(k,q)=>q.expired?'season':'',needsBorder17=p=>p.limit
const product={qty:1,price:10,code:'test',kg:10,gross8:13,l:1,m2:3,abv:20}
const reason=(p,u,s={})=>required39({...product,...p},s,{mode:'rate',specific:u?{unit:u}:null})
const min=[true,8000,1000,false],max=[false,1.8,1,true]
"""

    def js(self, body):
        task = subprocess.run(['node', '--no-warnings','-'], input=self.actual+body,
                              capture_output=True, timeout=12, text=True)
        self.assertEqual(task.returncode, 0, task.stderr[:750])

    def test_mass_volume_area_and_pure_spirit(self):
        self.js("""
for(const [field,unit] of [['kg','кг'],['kg','т'],['l','л'],['l','см3, мл'],
 ['l','л спирта'],['abv','л спирта'],['m2','м2'],['qty','шт'],['qty','1000 шт'],['qty','пар']]){
 for(const a of [0, -1, null, undefined, Infinity, NaN, 1e12+1,'1'])assert.ok(reason({[field]:a},unit))
 assert.equal(reason({},unit),'')
}
assert.ok(reason({abv:101},'л спирта'))
assert.ok(reason({kg:12,gross8:11},'кг'))
assert.ok(reason({},null,{expired:true}))
""")

    def test_allocation_and_ad_valorem(self):
        self.js("""
const a={kg:0,gross8:0}
assert.equal(reason(a,null,{allocation:'Стоимость'}),'')
assert.match(reason(a,null,{allocation:'Вес'}),/вес нетто/)
assert.ok(reason({price:0}))
assert.ok(reason({qty:0}))
assert.ok(required39(product,{},null))
assert.ok(required39(product,{},{mode:'unknown'}))
""")

    def test_weight_condition_is_distinct_from_duty_unit(self):
        self.js("""
const x={...product,limit:max,borderEUR17:23.4}
assert.equal(reason(x,'кг'),'')
assert.ok(reason({...x,kg:0},'кг'))
assert.match(reason({...x,gross8:0},'кг'),/брутто/)
assert.match(reason({...x,borderEUR17:0},'кг'),/стоимость/)
assert.equal(border17(x,23.4).good,true)
assert.equal(border17(x,23.400001).good,false)
assert.equal(border17(x,23.399999).good,true)
assert.equal(border17({...x,kg:5},23.4).good,true)
assert.ok(reason({...x,borderEUR17:25},'кг'))
""")

    def test_minimum_and_maximum_inclusive(self):
        self.js("""
for(const [limit,bound] of [[min,80],[max,23.4],[[false,2.2,1,true],28.6]]){
 const p={...product,limit,borderEUR17:bound}
 assert.equal(reason(p),'')
 for(const bad of [NaN, Infinity, 0, -1, '1', null, 1e13]){
  assert.ok(reason({...p,borderEUR17:bad}))
  assert.ok(reason({...p,[limit[3]?'gross8':'kg']:bad}))
 }
 assert.equal(border17(p,bound-0.000001).good,!limit[0])
 assert.equal(border17(p,bound+0.000001).good,limit[0])
}
""")

    def test_price_denominator_differs_from_duty(self):
        self.js(self.mass_script + """
const line=limit=>({p:{code:'x',limit,kg:0,gross8:0}})
for(const [limit,net,gross] of [
 [min,true,false],[max,false,true],[[true,30,100,false,'net100'],true,false],
 [[true,65,1,false,'machine'],false,false],[[false,224,1,false,'flask'],false,false],
 [null,false,false]]){
 const g=line(limit)
 assert.deepEqual(requiredMass42(g,{}),{net,gross})
 assert.equal(requiredMass42(g,{allocation:'Вес'}).net,true)
 g.p.kg=1
 assert.deepEqual(requiredMass42(g,{}),{net:false,gross})
 g.p.gross8=2
 assert.deepEqual(requiredMass42(g,{}),{net:false,gross:false})
}
""")

    def test_jump_to_real_question_without_skipping_holds(self):
        self.js(self.mass_script + """
const e1={key:'goods.0.checked8',action:'borderMass17'}
const e2={key:'goods.0.kg'}
const g={pos:1,p:{code:'x',limit:max,kg:0,gross8:0,row43:5,unit:'кг'},err:[e1,e2]}
const a={n:1,lines:[g],needs:[g]}
assert.ok(weight39(a).includes('нетто и брутто'))
assert.ok(weight39(a).includes('строку 5'))
assert.ok(massJump39(a).includes('data-mass="kg"'))
g.p.kg=5;g.err=[e1]
assert.ok(weight39(a).includes('Нужен вес брутто'))
assert.ok(massJump39(a).includes('data-mass="borderMass17"'))
g.p.code='hold';assert.equal(massJump39(a),'')
g.p.code='x';own.q.paused=true;assert.equal(massJump39(a),'')
assert.ok(weight39(a).includes('подтвердятся ставки'))
own.q.paused=false;g.err=[];assert.equal(massJump39(a),'')
""")

    def test_net_weight_required_even_for_percent_duty(self):
        self.js(self.mass_script + """
const g={pos:2,p:{code:'x',limit:min,kg:0,gross8:1,row43:8},err:[{action:'borderMass17'}]}
const a={n:1,lines:[g],needs:[g]}
assert.ok(weight39(a).includes('Нужен вес нетто'))
assert.ok(massJump39(a).includes('Указать вес нетто'))
assert.ok(massJump39(a).includes('data-line="2"'))
assert.ok(massJump39(a).includes('data-mass="borderMass17"'))
g.p.kg=1;assert.equal(weight39(a),'');assert.equal(massJump39(a),'')
""")
