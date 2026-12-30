"""Use the actual browser reader, fake delivery, no site data or network."""
import subprocess
import unittest

from libipro.core import ROOT
from libipro.sitebadge import local_day


class PageReader(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        page=local_day((ROOT/'docs/index.html').read_bytes()).decode()
        def part(start,end):
            assert page.count(start)==1
            return page[page.index(start):page.index(end,page.index(start))]
        cls.source="""
'use strict'
const assert=require('node:assert/strict')
const must=(ok,msg)=>{if(!ok)throw new Error(msg||'invalid')}
const legal=must,canonical=JSON.stringify,conn={},notify=()=>{}
const report=(s,v)=>must(s.head===v.head),cloud272={report}
const checkTrace=async value=>value
const mem={failures:[],aux:{},trace:null,log:null}
const alert=name=>mem.failures.push(name)
const writes=[],calls=[]
let bad='',cancel='',controller=new AbortController()
const dataIO=async (key,list,revision)=>{
 if(list)writes.push({list,revision})
}
const remote=async path=>{
 calls.push(path)
 if(path===bad)throw Error('unavailable')
 if(path===cancel)controller.abort()
 return path
}
const decodeLayer=async(q,path)=>{must(path===q.path);return {path}}
const make=(at='2026-12-29T12:00:00+00:00',release=4,event='update')=>{
 const meta=kind=>({kind,path:kind+at,sha256:kind+at})
 return {release,event,head:'same',codes:13000,date:'2026-12-21',
  sync:{head:'same',at,trace:meta('checks'),layers:{sugar:meta('sugar'),acts:meta('acts')}}}
}
const m=make(),prev=make('2026-12-28T12:00:00+00:00')
"""+part(" async function receive(q,fromDisk,batch52){","\n  }")+"\n  }\n"+part(
            " async function refresh(m,fromDisk=false,signal=null){","  async function restore()")+part(
            " function order272(m,boundary){"," function restriction272(")+part(
            " function orderJournal52(m,previous){"," function dataIO(")

    def js(self,code):
        r=subprocess.run(['node','--no-warnings','-'],input=self.source+"\n;(async()=>{\n"+code+
                         "\n})().catch(e=>{console.error(e);process.exitCode=1})\n",
                         encoding='utf-8',capture_output=True,timeout=12)
        self.assertEqual(r.returncode,0,r.stderr[:590])

    def test_one_journal_transaction(self):
        self.js("""
await refresh(m,false,controller.signal)
assert.deepEqual(Object.keys(mem.aux).sort(),['acts','sugar'])
assert.deepEqual(mem.failures,[])
assert.equal(writes.length,1)
assert.equal(writes[0].revision,m)
assert.deepEqual(writes[0].list.map(x=>x[0]).sort(),['layer272:acts','layer272:checks','layer272:sugar','sync272'])
await refresh(m,true)
assert.equal(writes.length,1)
assert.equal(calls.length,3)
""")

    def test_missing_file_cannot_overwrite_complete_copy(self):
        self.js("""
await refresh(prev)
bad=m.sync.layers.sugar.path
await refresh(m)
assert.equal(writes.length,1)
assert.deepEqual(mem.failures,['sugar'])
assert.equal(mem.aux.sugar,undefined)
assert.equal(mem.aux.acts.meta,m.sync.layers.acts)
""")

    def test_aborted_read_changes_nothing(self):
        self.js("""
await refresh(prev)
cancel=m.sync.layers.sugar.path
await refresh(m,false,controller.signal)
assert.equal(writes.length,1)
assert.equal(mem.log,prev.sync)
assert.equal(mem.reading,false)
assert.deepEqual(mem.failures,[])
assert.equal(mem.aux.sugar.meta,prev.sync.layers.sugar)
""")

    def test_check_log_before_supplements(self):
        self.js("""
bad=m.sync.trace.path
await assert.rejects(refresh(m))
assert.deepEqual(calls,[bad])
assert.deepEqual(mem.failures,['checks'])
assert.equal(writes.length,0)
""")

    def test_slow_tab_cannot_overwrite_a_newer_tab(self):
        self.js("""
orderJournal52(m,m)
orderJournal52(m,prev)
assert.throws(()=>orderJournal52(prev,m))
assert.throws(()=>orderJournal52(make(undefined,3),m))
assert.throws(()=>orderJournal52({...m,sync:{...m.sync,attempt:4}},m))
assert.throws(()=>orderJournal52(make(prev.sync.at,4,'rollback'),m))
orderJournal52(make(prev.sync.at,5,'rollback'),m)
orderJournal52(m,{head:'bad',sync:{...prev.sync}})
""")
