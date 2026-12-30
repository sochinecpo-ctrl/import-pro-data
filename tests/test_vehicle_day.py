"""Regression tests for the dated disposal fee in the rendered calculator."""
import json
import subprocess
from unittest import TestCase

from libipro import sitebadge as sb
from libipro.core import ROOT


class VehicleDay(TestCase):
    @classmethod
    def setUpClass(cls):
        site = sb.local_day((ROOT / 'docs/index.html').read_bytes()).decode()
        start = site.index('const Motor22=(()=>{')
        end = site.index('/* Национальные ограничения.', start)
        data = json.JSONDecoder().raw_decode(site.split('/*ETT_START*/', 1)[1])[0]
        keys = ('car20', 'date', 'vehicleProof20')
        actual = {name: data[name] for name in keys}
        files = data['checks17']['files']
        actual['checks17'] = {'files': {key: files[key] for key in data['vehicleProof20']['files']}}
        actual['groups'] = {'87': {'catalog9': data['groups']['87']['catalog9']}}
        cls.script = "const official=" + json.dumps(actual, ensure_ascii=False) + '\n' + site[start:end]
        cls.script += r"""
const assert=require('node:assert/strict')
const issued=official.date
let todayValue='2026-12-30',integrity17='проверен',hold=''
const today=()=>todayValue,fmtDate8=d=>String(d).split('-').reverse().join('.')
const DayRates34={reason:d=>hold},edition17='unit-test'
const code='8703231981',origin='Китай',cv='C1000000'
const car={code,origin,cv,date:issued,cat:'M1',built:'2024-06-15',dating:'exact',
 use:'normal',edition:edition17,kind:'plain',count:'1',unit:'kw',power:'110,3',
 cc:'1998',engine:'ice',excHp:'150',diff:'none',verified:true}
const state={date:issued,custom:1000000}
const item=()=>({code,origin,qty:1,vehicle22:JSON.stringify(car),power:150,excise:0,
                   kind:'auto',category:'exc',l:1.998})
// Isolate the fee gate. Excise eligibility and the tariff amount are tested separately.
official.excise9={2026:true}
const year9=s=>s.date.slice(0,4),excTypes=['','exc'],lawOK9=()=>true,types=['auto']
const flag8=()=>false,mark8=()=>{},parseDutyText=()=>({}),tariff=()=>''
function allClosed(q=car){
 const raw=JSON.stringify(q),s={...state,date:q.date}
 const current={...item(),vehicle22:raw}
 for(const r of [Vehicle22.assess(q,null),Vehicle22.status(current,s),Vehicle22.quick(current,s,current)]){
   assert.equal(r.ok,false)
   assert.equal(r.total,undefined)
   assert.equal(r.each,undefined)
   assert.ok(r.why)
 }
}
"""

    def check_js(self, script):
        subprocess.run(
            ['node', '-'], check=True, text=True,
            input=self.script + '\n' + script, timeout=20
        )

    def test_verified_vehicle_row(self):
        self.check_js("""
todayValue=issued
for(const r of [Vehicle22.assess(car,null),Vehicle22.quick(item(),state,item()),Vehicle22.status(item(),state)]){
 assert.equal(r.ok,true,r.why)
 assert.equal(r.total,800800)
}
""")

    def test_invalid_unverified_future_dates(self):
        self.check_js("""
for(const date of [undefined,null,20261221,'','2026-02-29','2026-12-20','2026-12-21 ',
                  '2026-12-22','2026-12-30','2026-12-31','2027-01-01','2030-12-31']){
 allClosed({...car,date})
}
todayValue='2026-12-20'
allClosed()
todayValue='invalid'
allClosed()
""")

    def test_archive_consent_not_inherited_from_input(self):
        self.check_js("""
assert.equal(Vehicle22.assess(car,null).ok,false)
assert.equal(Vehicle22.assess({...car,demo24:true},null).ok,false)
assert.equal(Vehicle22.status(item(),state).ok,true)
assert.equal(Vehicle22.quick(item(),state,item()).ok,true)
""")

    def test_corrupt_and_stale_proof(self):
        self.check_js("""
todayValue=issued
const orig=official.vehicleProof20
for(const change of [{date:'2026-12-20'},{edition:'2025-02-06'},{ok:false},{files:null},
                     {files:[...orig.files,orig.files[0]]},{files:['other']}]){
 official.vehicleProof20={...orig,...change}
 allClosed()
}
official.vehicleProof20=orig
for(const key of [...orig.files]){
 const f=official.checks17.files[key],last=f.last,was=f.status
 orig.files=orig.files.filter(n=>n!==key);allClosed();orig.files.push(key)
 f.last='2026-12-20';allClosed();f.last=last
 f.status='ошибка';allClosed();f.status=was
}
integrity17='ошибка';allClosed()
""")

    def test_no_promotion_on_clock_or_bank_failure(self):
        self.check_js("""
todayValue=issued
hold='Нет подтверждённого курса ЦБ'
allClosed()
hold='Запуск не подтверждён'
allClosed()
hold=''
assert.equal(Vehicle22.assess(car,null).ok,true)
todayValue='2026-12-22'
assert.equal(Vehicle22.assess(car,null).ok,false)
""")

    def test_mismatched_shipment_never_takes_previous_amount(self):
        self.check_js("""
todayValue=issued
for(const changed of [{date:'2026-12-20'},{custom:999999}]){
 const s={...state,...changed}
 assert.equal(Vehicle22.status(item(),s).ok,false)
 assert.equal(Vehicle22.quick(item(),s,item()).ok,false)
}
assert.equal(Vehicle22.status({...item(),qty:2},state).ok,false)
for(const v of [{verified:false},{edition:'other'},{origin:'Другая страна'}]){
 const p={...item(),vehicle22:JSON.stringify({...car,...v})}
 assert.equal(Vehicle22.status(p,state).ok,false)
 assert.equal(Vehicle22.quick(p,state,p).ok,false)
}
""")
