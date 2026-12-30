"""A fully dated, local fixture. Do not contact a service or change any shipment."""
from pathlib import Path
import subprocess
import unittest


class CurrentDay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[1]
        index = (root/'docs/index.html').read_text('utf-8')
        lines = [index[index.index('function '+fn+'('):].split('\n',1)[0]
                 for fn in ('date18','bankUrl17')]
        cls.script = "'use strict'\n" + '\n'.join(lines) + '\n'
        cls.script += (root/'libipro/calendar_ui.js').read_text('utf-8')
        cls.script += r"""
const assert=require('node:assert/strict')
const d='2026-12-29',y='2026-12-28',at=d+'T09:10:19+00:00',h='a'.repeat(64),g='b'.repeat(64)
Date.now=()=>Date.parse(at)+1000
const row={date:d,effective:d,CNY:10,USD:80,EUR:90},fx={version:1,row,source:bankUrl17(d)}
const official={date:d,fx8:{[d]:structuredClone(row)}},today=()=>clock,fmtDate8=a=>a.split('-').reverse().join('.')
const names='tariff register trade preferences seasons monthly classification restrictions quota fx tax gov documents practice acts'.split(' ')
const aux='exchange sugar quotas acts practice'.split(' ')
const fxurls=[fx.source,...['R01235','R01239','R01375'].map(id=>
 'https://www.cbr.ru/scripts/XML_dynamic.asp?date_req1=08/12/2026&date_req2=29/12/2026&VAL_NM_RQ='+id)]
const Feed27={live:{},active:()=>active,installed:()=>installed}
const doc={dataset:{}},document={documentElement:doc,getElementById:k=>k==='iproSourceReceipt'?receipt:null}
let m,r,c,z,active,installed,receipt,stamp,clock
function setup(){
 clock=d;active=installed=h;doc.dataset.iprEdition='valid'
 const events={},steps={},layers={},data={}
 for(const k of names){
  events[k]=(k==='fx'?fxurls:['source']).map(url=>[url,h,200,at])
  steps[k]={state:'ok',last:at,checked:at,seen:events[k].length,count:k==='fx'?3:k==='tariff'?13294:1,reason:''}
 }
 for(const k of aux){
  layers[k]={asOf:d,sha256:h}
  data[k]={meta:{...layers[k]},data:k==='exchange'?structuredClone(fx):{}}
 }
 r={head:h,at,started:at,status:'published',day:d,steps,trace:{asOf:d,sha256:g},layers}
 m={event:'update',release:2,date:d,head:h,codes:13294,sync:r}
 c={failures:[],log:r,trace:{meta:{sha256:g},data:{day:d,sources:events}},aux:data}
 z=Feed27.live={web:true,online:true,cloud:c,remote:m}
 stamp={format:'ipro-display/1',at,day:d,date:d,edition:h,release:2,codes:13294,passed:15,outcome:r.status}
 receipt={textContent:JSON.stringify(stamp)}
}
function deny(fn){
 setup();fn()
 assert.equal(DayRates34.todayReady36(),false,String(fn))
 assert.notEqual(DayRates34.stop36(clock),'',String(fn))
}
setup()
const D=DayRates34
assert.equal(D.ready36(m,d),true)
assert.equal(D.todayReady36(),true)
assert.equal(D.guard({date:d}),'')
"""

    def run_js(self, body):
        res = subprocess.run(['node','--no-warnings','-'], input=self.script+'\n'+body,
                             text=True, capture_output=True, timeout=15)
        self.assertEqual(res.returncode, 0, res.stderr[:1000])

    def test_each_section_is_required(self):
        self.run_js("""
for(const k of names){
 for(const state of ['error','review','missing'])deny(()=>{r.steps[k].state=state})
 deny(()=>delete r.steps[k])
 deny(()=>r.steps[k].last=null)
 deny(()=>r.steps[k].last=r.steps[k].checked=y+'T09:10:19+00:00')
 deny(()=>r.steps[k].reason='network')
 deny(()=>r.steps[k].count=0)
 deny(()=>delete c.trace.data.sources[k])
 deny(()=>c.trace.data.sources[k].pop())
}
deny(()=>r.steps.tariff.count++)
deny(()=>r.steps.extra={})
deny(()=>c.trace.data.sources.extra=[])
""")

    def test_every_supplement_has_to_match(self):
        self.run_js("""
for(const k of aux){
 deny(()=>delete c.aux[k]);deny(()=>delete r.layers[k])
 deny(()=>r.layers[k].asOf=y);deny(()=>c.aux[k].meta.asOf=y)
 deny(()=>c.aux[k].meta.sha256=g);deny(()=>c.aux[k].data=null)
}
deny(()=>c.trace=null);deny(()=>c.trace.data.day=y)
deny(()=>c.trace.meta.sha256=h);deny(()=>r.trace.asOf=y)
deny(()=>c.failures.push('storage'))
""")

    def test_no_badge_no_release(self):
        self.run_js("""
for(const x of ['offline','clock','loading','mismatch',undefined])deny(()=>doc.dataset.iprEdition=x)
for(const k of Object.keys(stamp)){
 deny(()=>{delete stamp[k];receipt.textContent=JSON.stringify(stamp)})
}
deny(()=>receipt=null);deny(()=>receipt.textContent='{')
deny(()=>receipt.textContent=JSON.stringify({...stamp,passed:14}))
deny(()=>receipt.textContent=JSON.stringify({...stamp,at:y+'T09:10:19+00:00'}))
setup();assert.equal(D.todayReady36(),true)
""")

    def test_wrong_date_wrong_version_or_incomplete_log(self):
        self.run_js("""
deny(()=>r.day=y);deny(()=>m.date=y);deny(()=>m.event='rollback')
deny(()=>active=g);deny(()=>installed=g);deny(()=>r.head=g)
deny(()=>c.log=structuredClone(r));deny(()=>z.remote=null)
deny(()=>clock='2026-12-30');deny(()=>clock=y)
for(const status of ['error','invalid','review','blocked','rollback']){
 deny(()=>{r.status=status;receipt.textContent=JSON.stringify({...stamp,outcome:status})})
}
setup();r.status='unchanged';receipt.textContent=JSON.stringify({...stamp,outcome:r.status})
assert.equal(D.todayReady36(),true)
""")

    def test_loading_offline_pending_and_failed_are_not_ready(self):
        self.run_js("""
for(const k of ['pending','busy','loading','blocked','fault'])deny(()=>z[k]=true)
for(const k of ['reading','offline'])deny(()=>c[k]=true)
deny(()=>z.web=false);deny(()=>z.online=false)
setup();z.busy=true;assert.ok(D.guard({date:d}));z.busy=false
assert.equal(D.guard({date:d}),'')
""")

    def test_money_mismatch_or_incomplete_bank_receipts(self):
        self.run_js("""
for(const k of ['CNY','USD','EUR']){
 deny(()=>c.aux.exchange.data.row[k]++)
 setup();assert.ok(D.guard({date:d,rateDate:d,rates:{[k]:{cb:row[k]+1}}}))
}
deny(()=>c.aux.exchange.data.row.date=y);deny(()=>c.aux.exchange.data.row.effective=y)
deny(()=>c.aux.exchange.data.source='other')
for(let i=0;i<4;i++)deny(()=>c.trace.data.sources.fx[i][0]='unrelated')
setup();assert.ok(D.guard({date:d,rateDate:y}));assert.ok(D.guard({date:y}))
assert.ok(D.guard({date:'2026-12-30'}));assert.ok(D.guard({date:'2026-02-30'}))
""")

    def test_independent_rate_cannot_validate_tariff(self):
        self.run_js("""
const source=r.steps.classification
source.state='error';source.reason='network';r.status='error'
assert.ok(D.guard({date:d}));assert.equal(D.bank(d).USD,row.USD)
assert.match(D.status36(),/ФТС/)
r.steps.tax.state='error';r.steps.tax.reason='network'
assert.match(D.status36(),/портал/)
setup();clock='2026-12-30'
assert.match(D.status36(),/30[.]12[.]2026/)
assert.ok(D.stop36(clock));assert.equal(D.stop36(y),'')
""")
