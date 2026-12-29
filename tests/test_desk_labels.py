"""Exercise the actual comparison code in the checked distribution."""
import subprocess
from unittest import TestCase
from libipro import sitebadge as sb
from libipro.core import ROOT


class Comparison(TestCase):
    @classmethod
    def setUpClass(cls):
        page = sb.display_units((ROOT / 'docs/index.html').read_bytes()).decode()
        start = page.index('   let variantPair58=')
        stop = page.index('    if((k===\'singleA\'', start)
        cls.script = r"""
'use strict'
const assert=require('node:assert/strict')
const db='2026-12-21',official={date:db}
let now='2026-12-30',valid=true,edition17='v1',integrity17='проверен',draftConflict27=''
const today=()=>now,events={},listen=(x,k,f)=>events[k]=f
const document={addEventListener:(k,f)=>listen(null,k,f)},window=document
const Feed27={on:f=>listen(null,'notify',f)}
const DayRates34={reason:d=>d===db?'':'hold',phrase:d=>'курс '+d,pick:d=>[valid,d]}
const Editions27={block:q=>valid&&q.date===db&&q.pin27==='v1'?'':'recall'}
let calls=0,shown=0,writes=0,emitted='',text=''
const tariffBase58=c=>{shown++;return 'sample'},tariffHold13=c=>c==='3912398500'?'conflict':''
const makeQuick18=s=>{calls++;return {complete:true,r:{tax:123}}}
const dialog={open:true,querySelector:()=>button}
const button={get textContent(){return text},set textContent(v){writes++;text=v}}
const f={pairDate:{value:now},pairDay:{dataset:{}},pairAnswer:{innerHTML:''},problem:{}}
const $d=k=>f[k],dateLabel=x=>x,note58=x=>x,ent=x=>x,b58=(k,t)=>t,focus58=()=>{}
const book58={code:'',origin:''},modal58=(k,t)=>{emitted=t}
const field58=(k,t,v)=>k==='pairDate'?('date='+v):'',select58=()=>'',fmt58=t=>t,tiny58=t=>t
const countries58=()=>[]
""" + page[start:stop] + '\n   }\n'

    def js(self, checks):
        res = subprocess.run(['node','--no-warnings','-'],input=self.script+'\n'+checks,
                             text=True, capture_output=True,timeout=10)
        self.assertEqual(res.returncode,0,res.stderr[:1100])

    def test_opening_resets_archived_day(self):
        self.js("""
variantPair58={a:{date:db,cv:'1'},b:{},stamp:'old'}
variants58()
assert.ok(emitted.includes('date='+now))
assert.equal(variantPair58,null)
assert.equal(f.pairDate.max,now)
""")

    def test_closed_date_has_no_price_and_no_rate(self):
        self.js("""
for(const d of ['','2026-12-20',now,'2099-12-31']){
 const a=quoteSide58('8513100000','Китай','1000000',d)
 assert.equal(a.ok,false)
 assert.equal(a.s.rate,'')
}
assert.equal(calls,0)
assert.equal(shown,0)
""")

    def test_conflicts_precede_quote(self):
        self.js("""
const run=(code='8513100000')=>quoteSide58(code,'Китай','1000000',db)
assert.equal(run('3912398500').no,'conflict')
valid=false;assert.equal(run().no,'recall')
valid=true;draftConflict27='versions';assert.equal(run().no,'versions')
draftConflict27='';edition17='other';assert.equal(run().no,'recall')
assert.equal(calls,0);assert.equal(shown,0)
edition17='v1';assert.equal(run().ok,true);assert.equal(calls,1)
""")

    def test_date_action_never_runs_quote(self):
        self.js("""
valid=false
assert.equal(variantsOp58('pairArchive'),true);assert.equal(f.pairDate.value,now)
valid=true;variantsOp58('pairArchive');assert.equal(f.pairDate.value,db)
assert.ok(f.pairDay.innerHTML.includes('Архив'))
assert.ok(text.includes(db))
variantsOp58('pairNow')
assert.equal(f.pairDate.value,now)
assert.equal(calls,0)
""")

    def test_keep_the_submit_text_node_on_blur(self):
        self.js("""
pairDay42()
for(let i=0;i<3;i++){events.input();events.change();events.notify()}
assert.equal(writes,1)
f.pairDate.value=db;events.input();events.change()
assert.equal(writes,2)
""")

    def test_new_day_or_invalid_receipt_clears_difference(self):
        self.js("""
f.pairDate.value=db
for (const [k,fn] of [['ipro:roll-day',()=>now='2026-12-31'],['notify',()=>valid=false],
  ['pageshow',()=>integrity17='искажён'],['ipro:edition',()=>edition17='v2'],
  ['visibilitychange',()=>f.pairValue={value:'2'}]]){
 variantPair58={stamp:pairStamp42()};f.pairAnswer.innerHTML='123 ₽'
 fn();events[k]()
 assert.equal(variantPair58,null)
 assert.ok(!f.pairAnswer.innerHTML.includes('123'))
}
""")
