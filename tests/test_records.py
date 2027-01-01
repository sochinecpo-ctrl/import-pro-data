"""Local history may explain a decision. It cannot grant access to a result."""
import subprocess
import unittest
from libipro import evidence
from tests import test_policy


class CopyHistory(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        test_policy.StatusPolicy.setUpClass()
        cls.js = test_policy.StatusPolicy.program + "\n;{\n" + evidence.script('records.js') + """
let sequence=0
const rec=createRecords99(Contract98,()=>new Uint8Array(16).fill(++sequence),
 ()=>new Date('2026-12-21T09:35:05.512Z').toISOString())
const key1={},key2={},item=read(),held=read(code('3912398500'))
const first=rec.record(key1,item,'opened')
const valid=()=>rec.exportCopy(key1,[2,3,8])
const invalid=edit=>{
 const p=valid()
 edit(p)
 assert.throws(()=>rec.restore(key1,p))
 assert.equal(rec.auditTrail(key1)[0].supplyId,first.supplyId)
}
"""

    def run_js(self, test):
        p=subprocess.run(['node','--no-warnings','-'],input=self.js+test+'\n}\n',
                         text=True,capture_output=True,timeout=15)
        self.assertEqual(p.returncode,0,p.stderr[-1250:])

    def test_distinct_opaque_keys_for_separate_invoices(self):
        self.run_js("""
const other=rec.record(key2,item,'opened')
const next=rec.record(key1,item,'duty',3)
assert.notEqual(first.supplyId,other.supplyId)
assert.notEqual(first.documentId,first.supplyId)
assert.notEqual(first.documentId,other.documentId)
assert.notEqual(first.auditId,next.auditId)
assert.equal(next.supplyId,first.supplyId)
assert.equal(next.lineId,first.supplyId+'-3')
assert.equal(next.checkId,item.checkId)
assert.equal(next.sourceId,'tariff')
assert.equal(next.bankDay,item.bankDay)
assert.equal(next.revisionId,item.revisionId)
assert.equal(valid().scopes.length,1)
""")

    def test_archived_approval_is_never_authorisation(self):
        self.run_js("""
rec.record(key1,item,'result')
const p=valid()
rec.restore(key2,p)
const tree=rec.describe(key2,held,[{index:2,code:'3912398500',documents:[]}])
assert.equal(tree.context.confirmed,false)
assert.equal(tree.blockerId,'tariff')
assert.equal(tree.graph.nodes.find(n=>n.kind==='result').available,false)
assert.equal(tree.graph.nodes.find(n=>n.kind==='export').scope,'questions')
assert.ok(!tree.graph.nodes.some(n=>n.kind==='issuer'))
assert.equal(Contract98.amounts(held,{tax:0}),null)
assert.equal(Contract98.amounts({...item,confirmed:true},{tax:0}),null)
""")

    def test_restore_retains_identity_reference_and_event_boundaries(self):
        self.run_js("""
const blocked=rec.record(key1,held,'check',8)
const p=valid()
rec.restore(key2,p)
p.events[0][1]='consent'
p.scopes[0][0]=null
const restored=rec.record(key2,item,'restored')
const exported=rec.exportCopy(key2,[8,3,2])
assert.deepEqual(exported.lines,[8,3,2])
assert.equal(exported.events[0][1],'opened')
assert.equal(exported.scopes[0][0],item.day)
assert.equal(exported.scopes.length,2)
assert.equal(restored.documentId,blocked.documentId)
assert.equal(restored.supplyId,blocked.supplyId)
assert.notEqual(restored.auditId,blocked.auditId)
assert.equal(rec.auditTrail(key2).length,3)
assert.equal(rec.auditTrail(key1).length,2)
assert.deepEqual(rec.auditTrail(key2)[1],blocked)
assert.ok(blocked.blockerIds.includes('tariff'))
""")

    def test_actions_do_not_silently_deduplicate_independent_checks(self):
        self.run_js("""
rec.record(key1,item,'review',null,true)
rec.record(key1,item,'review',null,true)
assert.equal(valid().events.length,2)
rec.record(key1,item,'review')
rec.record(key1,held,'review',null,true)
assert.equal(valid().events.length,4)
assert.equal(valid().scopes.length,2)
rec.bind(key1,key2)
rec.record(key2,item,'check',8)
assert.deepEqual(rec.auditTrail(key1),rec.auditTrail(key2))
assert.equal(valid().events.length,5)
""")

    def test_rejects_invalid_dates_entries_and_unexpected_fields(self):
        self.run_js("""
for(const f of [x=>x.extra=1,x=>x.supplyId=x.documentId,x=>x.supplyId='1',
 x=>x.format='v2',x=>x.scopes=[],x=>x.events=[],x=>x.scopes[0][1]='2026-02-30',
 x=>x.scopes[0][3]='bad',x=>x.scopes[0][4]='bad',x=>x.scopes[0][5]='bad',
 x=>x.scopes[0][6]='2026-02-30T01:03:00Z/'+h,x=>x.scopes[0][7]=['fake'],
 x=>x.events[0][0]='2026-02-29T12:34:56Z',x=>x.events[0][1]='<script>',
 x=>x.events[0][2]=-1,x=>x.events[0][2]=x.scopes.length,x=>x.events[0][3]=0,
 x=>x.events[0].push(0),x=>x.scopes[0].push(0),x=>x.scopes[0][7]=['other','other']])invalid(f)
assert.throws(()=>rec.record(key1,item,'action',0))
assert.throws(()=>rec.record(key1,item,'anything'))
""")

    def test_rejects_oversized_ambiguous_and_noninteger_lines(self):
        self.run_js("""
for(const m of [[1,1],[0],[-2],[1.01],['3'],[null],[1e7],Array.from({length:501},(_,i)=>i+1)])
 invalid(x=>x.lines=m)
const p=rec.exportCopy(key1,[1,9999999])
assert.equal(rec.validate(p),true)
""")

    def test_no_unbounded_history_rendering_or_truncated_backup(self):
        self.run_js("""
for(let i=0;i<500;i++)rec.record(key1,item,'line',i+1)
assert.equal(rec.auditTrail(key1).length,20)
assert.equal(rec.describe(key1,item,[]).events.length,60)
assert.equal(rec.describe(key1,item,[]).count,501)
assert.equal(valid().events.length,501)
assert.equal(valid().scopes.length,1)
assert.equal(rec.auditTrail(key1).at(-1).lineId,first.supplyId+'-500')
""")

    def test_no_text_inputs_stored_in_audit(self):
        self.run_js("""
rec.record(key1,{...item,supplier:'Not public',owner:'example string',amount:'1234.55'},'input',2)
const copy=JSON.stringify(valid())
assert.ok(!copy.includes('Not public')&&!copy.includes('example string')&&!copy.includes('1234.55'))
assert.ok(!copy.includes('https:')&&!copy.includes('cash')&&!copy.includes('rate'))
""")
