"""The regional archive cannot supply a charge for a shipment."""
from unittest import TestCase
import subprocess
from libipro import sitebadge
from libipro.core import ROOT


class RegionalDay(TestCase):
    @classmethod
    def setUpClass(cls):
        src = sitebadge.display_units((ROOT/'docs/index.html').read_bytes()).decode()
        start = src.index('const sampleMarkets43=')
        stop = src.index('function formulaLines', start)
        cls.js = r"""
const assert = require('node:assert/strict')
let todayValue = '2026-12-30', verified = true, validBundle = true
let stamp = '2026-12-20', D = {stamp}, integrity17 = 'проверен'
let edition17 = '523969ddecf241e92df525be1167ff8d2e6f8043233acd07e7cea8713ddff28d'
let active = edition17, Editions27 = {current:()=>({id:active})}
const official = {
 date:'2026-12-21',
 publication61:{guide:stamp,tariff:'2026-12-21',source:'4878865168c1cd4f8e00596e580eeebc87711584d39920fd3e72e8b9c7f5e854'},
 fx8:{[stamp]:{effective:'2026-12-19',EUR:89.3788,USD:83.4458}}
}
let uk = false, limit = false, season = false, border = false
const tariffHold13 = c=>uk || c==='3912398500', limits = ()=>limit?[1]:[]
const seasonInfo38 = ()=>({manual:season}), needsBorder17 = ()=>border
const add = {}, document = {addEventListener:(k,h)=>{add[k]=h}}, window = document
const dlg={open:true}, log=[], nav=(...args)=>log.push(args)
const today=()=>todayValue, validBundle18=()=>validBundle, dateLabel=x=>x
const valid=c=>/^\d{10}$/.test(c), units={BY:'BYN',KZ:'₸',RU:'₽'}
const st={date:todayValue,code:'6201200000',market:'BY',flow:'in',cross:'outside',
 origin:'CN',tab:'region',calc:{selected:0}}
const impRU=()=>st.market==='RU'&&st.flow==='in'
const opt={name:'test',raw:'2.6 EUR',ref:'ett',f:{unit:'kg',fx:'EUR',rate:2.6}}
const scenarioOption=()=>opt
function openExample(){
 assert.equal(sampleIsOpen43(opt),false)
 const id=sampleId43(opt)
 assert.ok(id)
 st.calc.example43=id
 assert.equal(sampleIsOpen43(opt),true)
}
""" + src[start:stop]

    def run_js(self, checks):
        subprocess.run(['node', '-'], input=self.js+checks, check=True, text=True)

    def test_archive_requires_consent(self):
        self.run_js("""
openExample()
assert.equal(st.date,'2026-12-30')
assert.equal(stamp,'2026-12-20')
for(const k of ['date','code','flow','cross','market','origin']){
 const v=st[k]
 st[k]=k==='market'?'KZ':'other'
 assert.equal(sampleIsOpen43(opt),false)
 st[k]=v
}
st.calc.selected=1
assert.equal(sampleIsOpen43(opt),false)
st.calc.selected=0
opt.f.rate=0
assert.equal(sampleIsOpen43(opt),false)
""")

    def test_ineligible_cases(self):
        self.run_js("""
for(const change of [{code:'3912398500'},{code:'8703231100'},{code:'6201'},
 {cross:'inside'},{market:'RU'},{market:'__proto__'},{flow:'unknown'}]){
 const prior={...st}
 Object.assign(st,change)
 assert.equal(sampleId43(opt),'')
 Object.assign(st,prior)
}
assert.equal(sampleId43(null),'')
assert.equal(sampleId43({...opt,manual:true}),'')
for(const flip of [v=>uk=v,v=>limit=v,v=>season=v,v=>border=v]){
 flip(true)
 assert.equal(sampleId43(opt),'')
 flip(false)
}
openExample()
""")

    def test_mismatched_publication(self):
        self.run_js("""
openExample()
for(const k of ['guide','source','tariff']){
 const prev=official.publication61[k]
 official.publication61[k]='older'
 assert.equal(sampleId43(opt),'')
 official.publication61[k]=prev
}
for(const flip of [v=>verified=!v,v=>validBundle=!v,v=>integrity17=v?'ошибка':'проверен',
 v=>active=v?'new':edition17,v=>todayValue=v?'2026-12-20':'2026-12-30',
 v=>D.stamp=v?'2026-12-21':stamp,v=>official.date=v?'2026-12-20':'2026-12-21']){
 flip(true)
 assert.equal(sampleId43(opt),'')
 flip(false)
 assert.equal(sampleIsOpen43(opt),true)
}
active=edition17='different'
assert.equal(sampleId43(opt),'')
""")

    def test_bank_and_nominal(self):
        self.run_js("""
for(const [m,usd,eur,host] of [['BY','3.0421','3.2553','api.nbrb.by'],
 ['KZ','463.02','496.17','nationalbank.kz'],['RU','83.4458','89.3788','www.cbr.ru']]){
 for(const [fx,ref] of [['USD',usd],['EUR',eur]]){
  const q=sampleFx43({...opt.f,fx},m)
  assert.equal(q.rate,ref)
  assert.equal(new URL(q.link).hostname,host)
  assert.equal(new URL(q.link).protocol,'https:')
  assert.ok(q.label.includes(m==='RU'?'2026-12-19':'2026-12-20'))
 }
}
for(const fx of ['CNY','RUB','constructor','usd',null]){
 opt.f.fx=fx
 assert.equal(sampleId43(opt),'')
}
opt.f.fx='EUR'
st.market='RU'
st.flow='out'
openExample()
official.fx8[stamp].effective=stamp
assert.equal(sampleId43(opt),'')
official.fx8[stamp].effective='2026-12-19'
official.fx8[stamp].EUR=89.3787
assert.equal(sampleId43(opt),'')
delete official.fx8
assert.equal(sampleId43(opt),'')
""")

    def test_lifecycle(self):
        self.run_js("""
for(const kind of ['ipro:edition','ipro:roll-day','visibilitychange','pageshow']){
 openExample()
 st.calc.amount=1000000
 if(kind==='pageshow'||kind==='visibilitychange'){
  add[kind]()
  assert.equal(st.calc.amount,1000000)
  todayValue='2026-12-31'
 }
 add[kind]()
 assert.deepEqual(st.calc,{selected:0})
 assert.deepEqual(log.pop(),['region',false])
 todayValue='2026-12-30'
}
""")
