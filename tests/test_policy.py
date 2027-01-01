"""Exercise the installed policy with the existing isolated 15-section fixture.

No mock is included in a page or issued as proof of a release.
"""
import subprocess
import unittest
from libipro import evidence
from tests import test_current_day as original


class StatusPolicy(unittest.TestCase):
    def test_public_origin_registry_matches_the_build_inputs(self):
        from libipro.core import ROOT, read
        self.assertEqual(evidence.register()['links'], read(ROOT/'data/origins.json'))

    @classmethod
    def setUpClass(cls):
        original.CurrentDay.setUpClass()
        code = original.CurrentDay.script
        for before, after in evidence.CORE:
            if before in code:
                assert code.count(before) == 1
                code = code.replace(before, after, 1)
        assert evidence.LIB in code and evidence.CLOCK in code
        cls.program = "const Editions27={current:()=>({id:g}),block:()=>''}\n" + code + r"""
Feed27.guard=()=>''
const read=(q={})=>D.status98({date:d,goods:[],pin27:g,...q})
const code=(s)=>({goods:[{code:s}]})
const scope39={old:'8544700000',new:['8544700001','8544700009']}
function tariffHold13(k){return ['3215110000',scope39.old,...scope39.new].includes(k)}
const strict=(id,q={})=>{
 const c=read(q)
 assert.ok(Object.isFrozen(c)&&Object.isFrozen(c.blockers))
 assert.equal(c.blockerId,id)
 assert.ok(!c.confirmed&&c.blockerCount>=1&&c.cause&&c.next&&c.href.startsWith('https://'))
 assert.equal(Contract98.amounts(c,{tax:0,cash:0,net:0}),null)
 assert.ok(c.blockers.every(x=>x.label&&x.severity&&x.href.startsWith('https://')))
}
"""

    def check(self, body):
        done = subprocess.run(['node','--no-warnings','-'], input=self.program + body,
                              text=True,capture_output=True,timeout=14)
        self.assertEqual(done.returncode,0,done.stderr[-1050:])

    def test_captions_do_not_claim_unused_exchange(self):
        self.check("""
for(const cur of ['RUB','CNY','USD','EUR']) for(const fc of ['EUR','RUB'])
 for(const include of ['Добавить','Включено'])for(const freight of [0,2]){
  const r={goods:[{cur:'RUB'},{cur}],fc,include,freight}
  const before=JSON.stringify(r)
  const freightFx=fc!=='RUB'&&freight>0&&include==='Добавить'
  assert.equal(Contract98.rateLabel(r,'buy').includes('пересчётом'),cur!=='RUB')
  assert.equal(Contract98.rateLabel(r,'ref').includes('курсу ЦБ'),cur!=='RUB')
  assert.equal(Contract98.rateLabel(r,'customPre').includes('курсу ЦБ'),freightFx)
  assert.equal(JSON.stringify(r),before)
 }
""")

    def test_real_day_cannot_be_substituted_by_any_other_date(self):
        self.check("""
assert.equal(read().confirmed,true)
assert.equal(read().blockerCount,0)
assert.equal(read().revisionId,h)
assert.equal(read().editionId,g)
strict('other',{date:y})
strict('future',{date:'2026-12-30'})
strict('invalid',{date:''})
assert.equal(D.bank(y),null)
assert.equal(D.bank('2026-12-30'),null)
assert.equal(Contract98.iso('2025-02-29'),false)
assert.equal(Contract98.iso('2024-02-29'),true)
""")

    def test_second_midnight_closes_saved_draft_quick_and_exports(self):
        self.check("""
clock='2026-12-30'
assert.equal(read().confirmed,true)
clock='2026-12-31'
strict('expired')
assert.ok(D.guard({date:d,pin27:g}))
assert.equal(D.bank(d),null)
assert.equal(D.reference98(d),null)
clock='2027-01-01'
strict('expired')
""")

    def test_all_fifteen_needed_even_if_exchange_is_available(self):
        self.check("""
for(const k of names)for(const state of ['error','review','skipped','',null]){
 setup()
 if(state===null)delete r.steps[k];else r.steps[k].state=state
 strict(state==='review'?'changed':'missing')
 assert.equal(D.bank(d),null)
 assert.ok(D.guard({date:d}))
 if(k==='fx')assert.equal(D.reference98(d),null)
 else assert.equal(D.reference98(d).USD,row.USD)
}
""")

    def test_no_working_amount_for_unauthenticated_or_missing_receipts(self):
        self.check("""
for(const k of aux){
 setup()
 delete c.aux[k]
 strict('missing')
 assert.equal(D.bank(d),null)
}
for(const k of names){
 setup();c.trace.data.sources[k].pop()
 strict('missing')
 assert.ok(D.guard({date:d}))
}
setup()
r.day=y
strict('missing')
assert.equal(D.reference98(d),null)
setup()
r.at='2026-12-29T20:10:19+00:00';strict('missing')
setup()
doc.dataset.iprEdition='mismatch';strict('integrity')
setup()
delete r.trace;strict('missing')
""")

    def test_receipt_clock_is_not_file_corruption(self):
        self.check("""
for(const [stamp,id,cause] of [['clock','clock',/Дата устройства/],
                               ['mismatch','integrity',/Файлы выпуска/]]) {
 setup()
 doc.dataset.iprEdition=stamp
 strict(id)
 assert.match(D.block98(d,g),cause)
 assert.ok(D.guard({date:d}))
 assert.equal(D.bank(d),null)
 assert.equal(D.reference98(d),null)
 assert.equal(D.sections98(d).some(t=>t.status==='OK'),false)
 strict('tariff',code('3912398500'))
 assert.equal(read(code('3912398500')).blockers.some(t=>t.blockerId===id),true)
}
setup()
assert.equal(read().confirmed,true)
""")

    def test_rate_data_cannot_beat_a_changed_shipment_or_pin(self):
        self.check("""
strict('exchange',{rateDate:y})
for(const currency of ['USD','EUR','CNY']){
 strict('exchange',{rates:{[currency]:{cb:row[currency]+1}}})
}
strict('edition',{pin27:h})
assert.ok(D.guard({date:d,pin27:h}))
assert.equal(read({pin27:g}).confirmed,true)
installed='overwritten'
strict('edition')
setup();z.pending=m
strict('reload')
""")

    def test_unavailable_offline_and_rollback_each_block(self):
        self.check("""
z.web=false;strict('offline')
setup();z.online=false;strict('network')
setup();z.fault='unavailable';strict('network')
setup();c.offline=true;strict('network')
setup();z.busy=true;strict('loading')
setup();m.event='rollback';strict('integrity')
setup();clock=y;strict('clock')
""")

    def test_conflict_and_replaced_codes_take_precedence(self):
        self.check("""
strict('tariff',code('3912398500'))
strict('tariff',code('3912 39 850 0'))
strict('ink',code('3215110000'))
strict('cable',code(scope39.old))
for(const k of scope39.new)strict('split',code(k))
z.web=false
strict('tariff',code('3912398500'))
const mixed=read({goods:[{code:'3912398500'},{code:'3912398500'},{code:'3215110000'}]})
assert.equal(mixed.blockerCount,3)
assert.ok(mixed.href.endsWith('/10520/'))
assert.equal(mixed.bankDay,null)
""")

    def test_status_never_hides_unverified_sections(self):
        self.check("""
const rows=D.sections98(d)
assert.equal(rows.length,15)
assert.equal(rows.filter(k=>k.status==='OK').length,15)
assert.equal(D.sections98(y).filter(k=>k.status==='OK').length,0)
r.steps.documents.state='error'
r.steps.tax.state='review'
delete r.steps.classification
for(const [key,want]of [['tax','REVIEW'],['documents','ERROR'],['classification','UNVERIFIED']]){
 assert.equal(D.sections98(d).find(k=>k.sourceId===key).status,want)
}
""")

    def test_ledger_and_every_export_share_immutable_source_evidence(self):
        self.check("""
const a=read(),bill={tax:3,net:7,cash:10,fee:0,duty:0,guard:0,vat:3,recycle:0,exc:0}
const proof=Contract98.amounts(a,bill)
assert.ok(Object.isFrozen(proof)&&!Object.isFrozen(bill))
for(const [k,v]of Object.entries(proof)){
 assert.equal(v.value,bill[k])
 assert.ok(v.sourceId&&v.formula&&v.href&&v.day===d&&v.bankDay===d&&v.revisionId===h&&v.checkId===a.checkId)
}
assert.equal(Contract98.amounts(a,{...bill,vat:null}),null)
assert.equal(Contract98.amounts(a,{...bill,vat:NaN}),null)
assert.equal(Contract98.amounts(read(code('3912398500')),bill),null)
""")

    def test_graph_conserves_ids_and_never_invents_a_document(self):
        self.check("""
const a=read(code('3912398500'))
const e=Contract98.audit('a',a,at,1,'view')
const x=Contract98.graph('a',a,[{lineId:'z',index:1,code:'3912398500',documents:[{documentId:'d',issuerId:'i',measures:['trade']}],measures:['trade']}],[e])
assert.equal(x.nodes.length,new Set(x.nodes.map(y=>y.id)).size)
assert.ok(x.edges.flat().every(id=>x.nodes.some(y=>y.id===id)))
assert.equal(x.nodes.filter(x=>x.kind==='document').length,1)
assert.equal(x.nodes.find(x=>x.kind==='result').available,false)
assert.equal(Contract98.graph('b',a,[{lineId:'line',index:2}],[]).nodes.some(y=>['code','issuer','document'].includes(y.kind)),false)
assert.throws(()=>Contract98.audit('id',a,at,1,'personal text'))
""")

    def test_reference_card_uses_the_same_code_hold_as_the_shipment(self):
        self.check("""
for(const [code,reason] of [['3912398500','tariff'],['3912 39 850 0','tariff'],
     ['3215110000','ink'],['8544700000','cable'],['8544700001','split'],['8544700009','split']]){
 const id=D.code98(code,d),context=read({goods:[{code}]})
 assert.equal(id,reason)
 assert.equal(id,context.blockerId)
 const reference=Contract98.reason(id,d)
 for(const k of ['href','cause','next','sourceId'])assert.equal(context[k],reference[k])
 assert.ok(new URL(reference.href).protocol==='https:')
 assert.equal(context.bankDay,null)
 assert.equal(Contract98.amounts(context,{tax:0}),null)
}
assert.equal(D.code98('',d),'')
assert.equal(D.code98(null,d),'')
assert.equal(D.code98('3912398500',''),'tariff')
""")

    def test_reference_conflict_cannot_be_hidden_by_a_fresh_journal(self):
        self.check("""
for(const day of [d,y,'','2027-01-01']){
 const a=read({date:day,goods:[{code:'3912398500'},{code:scope39.old},{code:'3912398500'}]})
 assert.equal(a.blockers.filter(x=>x.blockerId==='tariff').length,1)
 assert.equal(a.blockerId,'tariff')
 assert.ok(a.blockerCount===a.blockers.length&&!a.confirmed)
}
""")

    def test_independent_descriptors_are_bracketed_and_a_timeout_retries_only_once(self):
        from libipro.core import ROOT
        src=(ROOT/'libipro/sitebadge.js').read_text(encoding='utf8')
        script=src[src.index(' async function check(quiet='):src.index(" document.addEventListener('ipro:poll'")]
        subprocess.run(['node','-'],input=r"""
const assert=require('node:assert/strict')
let busy=false, checked=0, state='', fail='', active=0, max=0
let calls=[], events=[], later=[], expire=false, delayed=0
const document={hidden:false},draw=()=>{},clockStatus=()=>events.push(state)
const setTimeout=(f,t)=>{if(t===1200)later.push(f);else{assert.equal(t,16000);if(expire)queueMicrotask(f)}return f}
const clearTimeout=()=>{}
const receipt={manifest:'data/manifest.json',backup:'reserve.json',troisMeta:'trois.json',
 eacMeta:'eac.json',printedMeta:'ett-table.json',guideMeta:'fts-guide.json'}
const manifest=receipt.manifest
async function validate(path,pin,signal){
 calls.push(path)
 assert.equal(pin,path)
 if(signal.aborted){++delayed;throw Error('time')}
 if(path===manifest)assert.equal(active,0)
 ++active; max=Math.max(max,active)
 await Promise.resolve()
 --active
 if(path==='trois.json'&&fail&&fail!=='final')throw Error(fail)
 if(path===manifest&&calls.length===7&&fail==='final')throw Error('different')
}
""" + script + r"""
;(async()=>{
 await check()
 assert.equal(max,5)
 assert.deepEqual(events,['valid'])
 assert.deepEqual(calls,[...Object.values(receipt),manifest])
 const good=checked
 calls=[];fail='final';await check(true);assert.equal(events.at(-1),'mismatch')
 for(const [kind,want] of [['offline','offline'],['different','mismatch']]){
  calls=[];fail=kind;await check(true)
  assert.equal(events.at(-1),want)
  assert.equal(calls.length,6)
  assert.equal(checked,good)
  assert.equal(later.length,0)
 }
 expire=true
 calls=[];fail='';events=[]
 await check()
 assert.deepEqual(events,['offline'])
 assert.equal(later.length,1)
 later.shift()()
 await new Promise(r=>setImmediate(r))
 assert.deepEqual(events,['offline','offline'])
 assert.equal(later.length,0)
 await check()
 assert.equal(later.length,1)
 assert.ok(delayed>0)
 expire=false
 calls=[]
 later.shift()()
 await new Promise(r=>setImmediate(r))
 assert.equal(events.at(-1),'valid')
 assert.deepEqual(calls,[...Object.values(receipt),manifest])
 expire=true;await check()
 assert.equal(later.length,1)
 expire=false;fail='different';await check()
 calls=[];later.shift()()
 await new Promise(r=>setImmediate(r))
 assert.equal(events.at(-1),'mismatch')
 assert.deepEqual(calls,[])
})().catch(e=>{console.error(e);process.exitCode=1})
""",text=True,check=True,timeout=10)

    def test_revalidated_does_not_mean_an_offline_cached_rate(self):
        self.check("""
for(const k of names){
 setup()
 const step=r.steps[k],events=c.trace.data.sources[k]
 step.reused=1
 strict('missing')
 const section=()=>D.sections98(d).find(t=>t.sourceId===k)
 assert.equal(section().status,'UNVERIFIED')
 if(k==='fx')assert.equal(D.reference98(d),null)
 events[0][2]=304
 assert.equal(read().confirmed,true)
 assert.equal(section().status,'OK')
 assert.equal(section().revalidated,1)
 events[0][2]=503
 strict('missing')
 if(k==='fx')assert.equal(D.reference98(d),null)
}
for(const change of [
 ()=>{delete r.trace},()=>{delete r.layers},()=>{delete c.trace},()=>{r.steps.fx.reused=true},
 ()=>{r.steps.fx.reused=null},()=>{r.started=at.replace('09:10','09:12')},
 ()=>{c.trace.data.sources.fx[0][3]=y},()=>{c.trace.data.sources.fx[0]=null},
 ()=>{m.event='rollback'},()=>{doc.dataset.iprEdition='offline'}
]){
 setup();change()
 assert.equal(read().confirmed,false)
 assert.equal(D.reference98(d),null)
 assert.equal(D.bank(d),null)
}
setup();doc.dataset.iprEdition='offline'
strict('network')
assert.equal(D.sections98(d).some(t=>t.status==='OK'),false)
""")

    def test_source_links_use_published_ids_or_the_reviewed_directory(self):
        from libipro import pulse
        from libipro.dailylog import TITLES
        self.check("""
const seen=D.sections98(d)
for(const key of ['trade','preferences','tax','documents','gov','monthly','practice','seasons']){
 const link=seen.find(row=>row.sourceId===key).href
 assert.ok(link.endsWith('status.html#source-'+key))
}
assert.ok(seen.every(e=>e.href.startsWith('https://')))
assert.equal(new URL(seen.find(e=>e.sourceId==='classification').href).hostname,'customs.gov.ru')
assert.equal(new URL(seen.find(e=>e.sourceId==='register').href).hostname,'remedies.eaeunion.org')
""")
        for key in TITLES:
            row={'state':'ok','checked':'2026-12-29T09:10:19+00:00','last':'2026-12-29T09:10:19+00:00',
                 'count':1,'seen':1,'reused':0,'reason':'','evidence':'b'*64}
            self.assertEqual(pulse.row_html(key,row,None).count('<summary id="source-'+key+'">'),1)
