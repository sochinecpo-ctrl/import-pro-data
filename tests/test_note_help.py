"""Reference summaries must match the active document and the precise code."""

import gzip
import json
import subprocess
from unittest import TestCase

from libipro import note_help
from libipro.core import ROOT


class NoteHelp(TestCase):
    @classmethod
    def setUpClass(cls):
        data = json.loads(gzip.decompress((ROOT / "data/embedded.json.gz").read_bytes()))
        cls.notes = {
            "documents": {"tn": data["documents"]["tn"]},
            "items": {k: {"checks": v["checks"]} for k, v in data["items"].items() if v["checks"]},
        }

    def run_js(self, assertions):
        pre = "const assert=require('node:assert/strict'), db=" + json.dumps(self.notes) + "\n"
        subprocess.run(
            ["node", "-"], input=pre + note_help._CORE + "\n" + assertions,
            check=True, text=True, stdout=subprocess.PIPE, timeout=12,
        )

    def test_all_known_pages(self):
        self.run_js("""
const seen=new Set()
for(const [code,{checks}] of Object.entries(db.items)){
 const a=evidenceNote63(code,checks,db)
 assert(a)
 const i=Number(checks[0])
 assert.equal(a.n,checks[0])
 assert(a.label.startsWith('Сноска '+i+' к коду. '))
 const page=[1,1,1,1,1,1,1,1,3,3,3,3,4,4][i-1]
 assert.equal(a.page,page)
 assert.equal(a.url,db.documents.tn.url+'#page='+page)
 seen.add(i)
}
assert.equal(seen.size,14)
assert.equal(Object.keys(db.items).length,817)
""")

    def test_mismatches_no_summary(self):
        self.run_js("""
const k='3906909003'
for(const x of [null,[],['1'],[5,1],[''],['00'],['5','5'],['__proto__']]){
 assert.equal(evidenceNote63(k,x,db),null)
}
for(const item of [{},null,{items:{},documents:db.documents},{items:db.items},
 {items:db.items,documents:{tn:{...db.documents.tn,sha256:'0'.repeat(64)}}},
 {items:db.items,documents:{tn:{...db.documents.tn,url:'https://example.org/other'}}}]){
 assert.equal(evidenceNote63(k,['5'],item),null)
}
assert.equal(evidenceNote63('8517130000',['5'],db),null)
assert.equal(evidenceNote63(k,['5'],db).n,'5')
""")

    def test_invalid_field_types_cannot_identify_a_document(self):
        self.run_js("""
const k='3906909003'
for(const key of [Number(k),[k],null,{code:k}])assert.equal(evidenceNote63(key,['5'],db),null)
for(const val of [5,null,['5'],{},true]){
 const broken={documents:db.documents,items:{[k]:{checks:[val]}}}
 assert.equal(evidenceNote63(k,[val],db),null)
 assert.equal(evidenceNote63(k,['5'],broken),null)
 assert.equal(evidenceNote63(k,[val],broken),null)
}
""")

    def test_quick_link_requires_current_scenario(self):
        self.run_js("""
const k='3906909003',p={code:k},s={date:'2026-12-21'},official={date:s.date}
const titleNotes8=()=>['5'], Feed27={currentDB:()=>db}
const rendered=[]
function link(url,label){
 rendered.push({url,label})
 return '<a href="'+url+'">'+label+'</a>'
}
let ack=false,old=false
const flag8=()=>ack,stale27=()=>old
const z={p,s,complete:true}
const before=JSON.stringify(z)
assert.match(promptNote63(p),/уполномоченный орган в сфере промышленности/)
const first=quickNote63(z)
const label='Сноска 5 к ТН ВЭД · стр. 1',url=db.documents.tn.url+'#page=1'
assert.equal(first,'<div class="note63"><a href="'+url+'">'+label+'</a></div>')
assert.deepEqual(rendered,[{url,label}])
assert.equal(quickNote63({...z,complete:false}),'')
assert.equal(quickNote63({...z,s:{date:'2026-12-22'}}),'')
ack=true
assert.equal(quickNote63(z),'')
ack=false;old=true
assert.equal(quickNote63(z),'')
assert.deepEqual(rendered,[{url,label}])
assert.equal(JSON.stringify(z),before)
""")
