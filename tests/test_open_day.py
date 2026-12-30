"""Run production visit handlers against controlled return, staleness and editing events."""
import subprocess
import unittest
from libipro.open_day import CORE, RETURN, REOPEN


class VisitDates(unittest.TestCase):
    def node(self, body, timeout=10):
        prelude = r"""
'use strict'
const assert=require('node:assert/strict')
let now=Date.parse('2026-12-30T07:13:00Z')
Date.now=()=>now
const dayMSK=v=>new Date(+v+10800000).toISOString().slice(0,10),today=()=>dayMSK(now)
const at='2026-12-30T06:53:06Z'
const receipt={at:'2026-12-29T08:07:35Z',format:'ipro-display/1',release:1,edition:'A',
 manifest:{bytes:2,sha256:'a'.repeat(64)}}
const log={day:today(),at,status:'error',head:'A'}, cloud={lastRead:now-16000,log,trace:{},failures:[]}
const live={web:true,cloud,online:true,remote:{sync:log,release:1,head:'A',event:'seed'}}
const input={},body={},desk={},root={dataset:{iprEdition:'mismatch'}}
const location={href:'https://local.invalid/import-pro-data/#invoice',replace:s=>moves.push(s)}
const document={body,activeElement:desk,documentElement:root,getElementById:k=>k==='flow53'?desk:
 k==='iproSourceReceipt'?{textContent:JSON.stringify(receipt)}:null,addEventListener(){}}
const window={scrollY:0},moves=[],calls=[]
let clean=true,gesture=0,transient=null,left52=false,leaving52=false,resumeProbe83=null,lastProbe83=-Infinity
let hash=async()=>receipt.manifest.sha256
const web=true,ident=/^[0-9a-f]{64}$/,mem=cloud,feedState27=live,empty=()=>clean
const check=async()=>calls.push('full')
let remote=async(key,n,signal)=>{calls.push(key);return [1,2]}
const Feed27={on(){},check,cloud:{dayMSK,
""" + CORE[0][1] + "\n}}\n" + RETURN + '\n' + REOPEN + r"""
async function run(){
"""
        code=prelude+body+"\n}\nrun().catch(e=>{console.error(e);process.exitCode=1})"
        r=subprocess.run(['node','--no-warnings','-'],input=code,text=True,
                         capture_output=True,encoding='utf-8',timeout=timeout)
        self.assertEqual(r.returncode,0,r.stderr[:840])

    def test_moscow_midnight_overrides_short_interval(self):
        self.node(r"""
now=Date.parse('2026-12-29T21:00:00Z')
cloud.lastRead=now-1
checkVisible27()
assert.deepEqual(calls,['full'])
cloud.lastRead=now
checkVisible27()
checkVisible27({type:'pageshow'})
assert.equal(calls.length,1)
cloud.lastRead=now-1800000
checkVisible27()
assert.equal(calls.length,2)
""")

    def test_short_resume_hash_and_fallback(self):
        self.node(r"""
const event={type:'pageshow',persisted:true}
const tick=()=>new Promise(resolve=>setImmediate(resolve))
checkVisible27(event)
checkVisible27({type:'visibilitychange'})
await tick()
checkVisible27(event);await tick()
assert.deepEqual(calls,['manifest.json'])
now+=4000
hash=async()=>'b'.repeat(64)
checkVisible27(event);await tick()
assert.deepEqual(calls.slice(1),['manifest.json','full'])
now+=4100
remote=async()=>{throw Error('lost')}
checkVisible27(event);await tick()
assert.deepEqual(calls.slice(3),['full'])
now+=4700
remote=async()=>{cloud.lastRead=now;return []}
checkVisible27(event);await tick()
assert.equal(calls.length,4)
""")

    def test_external_file_and_active_tab_are_preserved(self):
        self.node(r"""
live.pending={};transient={};cloud.lastRead=now-99999999
checkVisible27();renewPage83()
assert.deepEqual(calls,[]);assert.deepEqual(moves,[])
transient=null
checkVisible27();assert.deepEqual(calls,['full'])
for(const [obj,k,v] of [
 [document,'activeElement',input],[document,'hidden',true],[document,'prerendering',true],
 [root.dataset,'iprEdition','valid'],[cloud,'offline',true],[cloud,'reading',true],
 [cloud,'log',{...log}],[cloud,'trace',null],[cloud,'failures',['fx']],[live,'online',false],
 [live,'busy',true],[live,'blocked','blocked'],[live,'loading',true],[live,'fault','offline'],
 [window,'scrollY',1],[log,'status','rollback'],[live.remote,'event','rollback'],
 [log,'day','2026-12-29'],[log,'at','2026-12-30T20:00:00Z'],[log,'at','invalid'],
 [receipt,'at',at],[receipt,'release',2],[receipt,'edition','B'],
 [location,'href','https://local.invalid/import-pro-data/#product'],
 [location,'href','https://local.invalid/import-pro-data/?x=12'],
 [location,'href','https://local.invalid/import-pro-data/?ipro='+Date.parse(at)]
]){
 const prev=obj[k];obj[k]=v;renewPage83();assert.deepEqual(moves,[],k);obj[k]=prev
}
clean=false;renewPage83();clean=true
gesture=1;renewPage83();gesture=0
assert.deepEqual(moves,[])
renewPage83();renewPage83()
assert.deepEqual(moves,['https://local.invalid/import-pro-data/?ipro='+Date.parse(at)+'#invoice'])
assert.equal(root.dataset.iprEdition,'mismatch')
assert.equal(live.remote.sync.status,'error')
""")

    def test_navigation_aborted_before_late_manifest(self):
        self.node(r"""
remote=async()=>{resumeProbe83.abort();return []}
await Feed27.cloud.resume83(receipt.manifest,cloud.lastRead)
assert.deepEqual(calls,[]);assert.equal(resumeProbe83,null)
now+=4500
remote=async()=>{document.hidden=true;return []}
await Feed27.cloud.resume83(receipt.manifest,cloud.lastRead)
assert.deepEqual(calls,[]);assert.equal(resumeProbe83,null)
""")
