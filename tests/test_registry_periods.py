"""Exercise the shipped date and reminder logic on artificial rows. No network, document IDs or storage."""
import subprocess, unittest
from libipro.core import ROOT

class RegistryPeriods(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root=ROOT/'libipro'
        check=next(s for s in (root/'trois_ui.js').read_text('utf-8').splitlines() if s.strip().startswith('const validDay='))
        cls.source="'use strict'\n"+check+"\nconst Marks23={validDay},today=()=> '2026-12-29',dateLabel=d=>d\n"
        cls.source+=''.join((root/f'documents_{s}.js').read_text('utf-8')+'\n' for s in ('data','watch'))
        cls.source+=r"""
const assert=require('node:assert/strict')
const entry=end=>({r:['','AM','05','01','2026-02-01',end,'2026-02-01','','','',0]})
const due=(end,until='')=>Watch24.due({until,informed:today(),rf:'unknown',log:[
  {via:'eu',country:'AM',kind:'05',state:'01',day:today(),end,since:'2026-02-01',to:''}
]})
"""
    def check_js(self, code):
        r=subprocess.run(['node','--no-warnings','-'],input=self.source+"\n;(async()=>{\n"+code+
                          "\n})().catch(e=>{console.error(e);process.exitCode=1})\n",text=True,
                          capture_output=True,encoding='utf-8',timeout=12)
        self.assertEqual(r.returncode,0,r.stderr[:560])

    def test_compact_period_boundaries(self):
        self.check_js(r"""
for(const d of ['1900-01-01','2079-06-04','2024-02-29','','2026-12-29'])assert.equal(Eac24.outside(d),false)
for(const d of ['1899-12-31','2079-06-05','2026-02-29','?','5051-12-23']){
 assert.equal(Eac24.outside(d),true)
 for(let j=0;j<4;j++){
  const dates=['','2079-06-04','2026-02-01','']
  dates[j]=d
  assert.equal(Eac24.checkPeriod(...dates),true)
 }
}
assert.equal(Eac24.checkPeriod('2026-01-01','2079-06-04','2026-02-01',''),false)
""")
    def test_unusual_value_must_not_confirm_itself(self):
        self.check_js(r"""
for(const d of ['5021-03-01','5051-12-23','1899-12-31']){
 const e=entry(d)
 assert.ok(Eac24.caution(e).some(v=>v.includes('диапазона')))
 assert.notEqual((await Eac24.compare(e,{to:d}))[0].state,'equal')
 assert.equal(e.r[5],d)
 assert.notEqual((await Eac24.compare(e,{to:today()}))[0].state,'equal')
}
assert.equal((await Eac24.compare(entry(today()),{to:today()}))[0].state,'equal')
assert.equal((await Eac24.compare(entry(''),{to:today()}))[0].state,'unknown')
""")
    def test_reminder_requires_a_usable_date(self):
        self.check_js(r"""
for(const d of ['5021-01-01','5051-12-23']){
 for(const [a,b] of [[d,''],['',d],[d,d]]){
  const v=due(a,b)
  assert.ok(v.notice&&v.reason.includes('диапазона'))
  assert.equal(v.days,null)
  assert.equal(v.date,'')
  assert.ok(!v.title.includes(d))
 }
 for(const [a,b] of [[today(),d],[d,today()]]){
  const v=due(a,b)
  assert.ok(v.notice&&v.reason.includes('диапазона'))
  assert.equal(v.days,0)
  assert.equal(v.date,today())
 }
}
for(const [offset,alarm] of [[-1,true],[0,true],[1,true],[30,true],[31,false]]){
 const v=due(Eac24.shifted(today(),offset))
 assert.equal(v.days,offset)
 assert.equal(v.notice,alarm)
}
""")
