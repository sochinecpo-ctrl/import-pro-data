"""Exercise the same recheck functions that are inserted into the site.

The price engine is a test double here. Browser tests separately use the real
engine with 100 and 1 item invoices. No network or saved customer data.
"""
import subprocess
import unittest
from libipro.annex13_ui import DISPLAY


class HistoryAmounts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        insert, = [b for _, b in DISPLAY if 'function repeatBill53(' in b]
        start = insert.index('const verifiedBills53=')
        mid = insert.index('const panels53=', start)
        guard = insert.index('function pastHold13(', mid)
        end = insert.index('function recorded58(', guard)
        cls.source = r"""
const assert=require('node:assert/strict')
const official={date:'2026-12-21'},edition17='one'
const Feed27={live:{loading:false}}
const Editions27={versions:()=>[{asOf:official.date,id:edition17}],block:()=>''}
const date18=d=>/^\d{4}-\d\d-\d\d$/.test(d)
const today=()=> '2026-12-30',DayRates34={reason:()=>''}
const cleanTN40=String,tariffHold13=c=>c==='3912398500'?'stop':''
const required39=()=>'',parseDutyText=String,tariff=()=>'5'
const fields58=['code','value'],keepKey58=['term','allocation','deduct']
const flags=['freight','ins'],num18=Number,item=()=>({}),sample={term:'FCA',place:'test'}
let calls=0, captured, hold=false
function prepared(rows,day){return {rows,date:day}}
function checked(q){
 calls++
 captured=q
 if(hold)return {r:null}
 const amount=q.rows[0].p.value,pre=q.freight+q.ins
 const fee=2, duty=amount/20,vat=(amount+duty+pre)/5
 const tax=fee+duty+vat,cash=amount+pre+tax
 return {r:{tax,cash,net:cash-vat,vat,fee,pre,post:0,duty,buy:amount,guard:0,exc:0}}
}
function fixture(){
 return {base:official.date,asOf27:official.date,edition27:edition17,method:'add',demo:true,
  rows:[['0000000001',100]],data:{term:'FCA',allocation:'Вес',deduct:'Полностью',
   freight:'8',ins:'2',fee:0,rate:0,excluded:true},history:{
   tax:30,cash:140,net:117,vat:23,fee:2,duty:5,goods:100,pre:10,post:0,
   exc:0,extra:0,recycle:0,bank:0,fin:0}}
}
""" + insert[start:mid] + insert[guard:end]

    def run_check(self, body):
        script = self.source + '\n;(async()=>{\n' + body + '\n})().catch(e=>{console.error(e);process.exitCode=1})\n'
        job = subprocess.run(['node', '--no-warnings', '-'],input=script,
                             capture_output=True,encoding='utf-8',timeout=10)
        self.assertEqual(job.returncode,0,job.stderr[:700])

    def test_rebuild_from_invoice_only(self):
        self.run_check("""
const x=fixture(),before=JSON.stringify(x)
assert.equal(pastHold13(x),'')
assert.equal(JSON.stringify(x),before)
assert.deepEqual(captured,{date:official.date,rows:[{p:{code:'0000000001',value:100}}],
 term:'FCA',allocation:'Вес',deduct:'Полностью',freight:8,ins:2,place:'test'})
assert.equal(calls,1)
assert.equal(pastHold13(x),'')
assert.equal(calls,1)
await Promise.resolve()
assert.equal(pastHold13(x),'')
assert.equal(calls,2)
""")

    def test_balanced_foreign_totals_and_changed_invoice(self):
        self.run_check("""
const x=fixture()
assert.equal(pastHold13(x),'')
for(const k of ['duty','tax','cash','net'])x.history[k]+=50000
assert.match(pastHold13(x),/заново/)
const y=fixture()
assert.equal(pastHold13(y),'')
y.rows[0][1]=300
assert.match(pastHold13(y),/заново/)
const z=fixture()
assert.equal(pastHold13(z),'')
z.data.freight='11'
assert.match(pastHold13(z),/заново/)
""")

    def test_every_amount_required_exactly(self):
        self.run_check("""
assert.equal(Object.keys(fixture().history).length,14)
for(const key of Object.keys(fixture().history)){
 const orig=fixture().history[key]
 for(const v of [undefined,null,NaN,Infinity,String(orig),orig+.01,orig-.01]){
  const x=fixture()
  x.history[key]=v
  assert.match(pastHold13(x),/заново/,key)
 }
}
const y=fixture()
for(const field of ['bank','fin','recycle']){
 const r=checked({rows:[{p:{value:100}}],freight:8,ins:2}).r
 assert(historyMatches53(y.history,r))
 r[field]=2
 assert(!historyMatches53(y.history,r))
}
""")

    def test_no_cached_permission_during_receipt_or_wrong_edition(self):
        self.run_check("""
const x=fixture()
assert.equal(pastHold13(x),'')
Feed27.live.loading=true
assert.match(pastHold13(x),/Сверяем базу/)
Feed27.live.loading=false
assert.equal(pastHold13(x),'')
x.edition27='unknown'
assert.match(pastHold13(x),/редакц/)
x.edition27=edition17
x.asOf27='2026-12-20'
assert.match(pastHold13(x),/Дата/)
x.rows[0][0]='3912398500'
assert.equal(pastHold13(x),'stop')
assert.equal(calls,1)
""")

    def test_failure_never_uses_saved_totals(self):
        self.run_check("""
for(const str of ['-1','n/a','Infinity',null]){
 const x=fixture();x.data.ins=str
 assert.match(pastHold13(x),/заново/)
}
const x=fixture()
assert.equal(pastHold13(x),'')
await Promise.resolve()
hold=true
assert.match(pastHold13(x),/заново/)
hold=false
assert.equal(pastHold13(x),'')
""")
