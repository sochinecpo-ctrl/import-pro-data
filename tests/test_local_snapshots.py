"""Test the actual local lookup, without distributing or uploading document numbers."""
import subprocess
import unittest
from libipro.core import ROOT


class LocalSnapshots(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        src = (ROOT/'libipro/documents_local.js').read_text('utf-8')
        cls.setup = r"""
'use strict'
const assert = require('node:assert/strict')
const crypto = require('node:crypto').webcrypto
const today=()=>'2026-12-30',ent=String
const Marks23={validDay:s=>/^\d{4}-\d{2}-\d{2}$/.test(s)}
const Eac24={states:{},types:{},statuses:{'01':'Действует','02':'Приостановлен','03':'Прекращён','09':'Истёк'},
 shifted:(d,k)=>new Date(Date.parse(d)+k*86400000).toISOString().slice(0,10)}
const DocView24={date:String},Watch24={latest:record=>record.old||null}
""" + src[src.index('    const {states'):src.index('    function caption(')] + \
            src[src.index('    function warnings('):src.index('    function localRow(')] + \
            src[src.index('    function risk('):src.index('    function inspect(')] + r"""
async function mock(day, rows, extra={}){
 const item=new Uint8Array(width)
 item.set([1,5,2,0],32)
 const sum=await digest(item)
 const blockCount=Math.floor(rows/256)
 const h={format,source:expected,date:day,rows,indexed:rows,distinct:rows-1,width,
  blocks:Array.from({length:256},(_,i)=>[blockCount+(i<rows%256?1:0),sum]),...extra}
 const raw=new Uint8Array(header)
 raw.fill(32)
 raw.set(new TextEncoder().encode(JSON.stringify(h)))
 const sha=await digest(raw), file={name:'test.ip35',size:header+rows*44,
  slice(a,b){return {arrayBuffer:async()=>a===0&&b===header?raw.buffer:item.buffer}}}
 return {file,sha,raw,item}
}
async function run(){
"""

    def verify(self, script):
        code = self.setup + script + "\n}\nrun().catch(e=>{console.error(e);process.exitCode=1})"
        call = subprocess.run(['node','--no-warnings','-'],input=code,text=True,
                              capture_output=True,encoding='utf-8',timeout=12)
        self.assertEqual(call.returncode,0,call.stderr[:700])

    def test_offline_release_pairs(self):
        self.verify(r"""
assert.deepEqual(trusted.get('6321ca6386b2fb0c3c3a74e5a0373a6e8d1a9e32cd8cf1aed844e6c3fc37fce0'),['2026-12-29',9087450])
assert.deepEqual(trusted.get('fac24eaa2e6240dc192b3539ce0b91c90a489d2c9fa6acfe56d9b2dba7d577cf'),['2026-12-30',9097353])
""")

    def test_header_hash_count_stamp_and_shape_are_separate_checks(self):
        self.verify(r"""
const day=today(), rows=9097353
const {file,sha,raw}=await mock(day,rows)
await assert.rejects(open(file))
for(const stamp of [['2026-12-29',rows],[day,9087450],[day,rows-1]]){
 trusted.set(sha,stamp)
 await assert.rejects(open(file))
}
trusted.set(sha,[day,rows])
const valid=await open(file)
assert.equal(valid.offsets.length,256)
assert.equal(valid.offsets[0],header)
assert.equal(valid.complete,false)
for(const patch of [{size:file.size-1},{size:file.size+1},{name:'wrong.zip'}])
 await assert.rejects(open({...file,...patch}))
raw[header-1]=10
await assert.rejects(open(file))
for(const patch of [{indexed:rows-1},{width:40},{distinct:rows+1},{source:'https://invalid.example/'},{blocks:[]}]){
 const x=await mock(day,rows,patch)
 trusted.set(x.sha,[day,rows])
 await assert.rejects(open(x.file))
}
""")

    def test_damaged_block_is_never_a_negative_search(self):
        self.verify(r"""
const {file,item}=await mock(today(),9097353)
const h={blocks:[[1,await digest(item)]]}
const id='A'.repeat(43)
active={file,h,offsets:[header]}
const exact=await query(id)
assert.equal(exact.total,1)
assert.equal(exact.rows[0].status,'02')
item[34]=1
assert.deepEqual(await query(id),{error:true})
assert.equal(active,null)
assert.equal(await query(id),null)
""")

    def test_adverse_notice_not_cancelled_by_absent_snapshot_row(self):
        self.verify(r"""
for(const state of ['02','03','09']){
 const latest={r:['','RU','05',state],s:{stamp:today()}}
 const hit={h:{date:today()},rows:[],total:0}
 for(const card of [true,false]){
  const msg=risk({},hit,latest,card)
  assert.ok(msg.includes('2026-12-29')&&msg.includes(Eac24.statuses[state].toLowerCase()))
  assert.ok(risk({},hit,{...latest,ambiguous:true},card).includes('несколько'))
  assert.ok(risk({country:'BY'},hit,latest,card).includes('страна'))
 }
 assert.ok(risk({old:{day:today(),state}},hit,null).includes('истории'))
 assert.ok(risk({},hit,{...latest,s:{stamp:'2026-12-31'}}).includes('будущим'))
}
""")

    def test_duplicate_ids_and_out_of_range_dates(self):
        self.verify(r"""
const key=new Uint8Array(32), data=new Uint8Array(width*14)
for(let j=0;j<14;j++)data.set([1,5,1,16,0,0,255,255],j*44+32)
let out=searchBlock(data.buffer,key)
assert.equal(out.total,14)
assert.equal(out.rows.length,12)
assert.equal(out.rows[0].dates[1],'?')
assert.ok(warnings(out.rows[0],today()).join(' ').includes('Не все даты'))
key[31]=1
assert.deepEqual(searchBlock(data.buffer,key),{total:0,rows:[]})
""")
