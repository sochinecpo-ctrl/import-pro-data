"""Search actions should stay at the same position until a click completes."""
import subprocess
from unittest import TestCase
from libipro import sitebadge
from libipro.core import ROOT


class Search(TestCase):
    @classmethod
    def setUpClass(cls):
        src=sitebadge.display_units((ROOT/'docs/index.html').read_bytes()).decode()
        start=src.index('   let catalogDelay58=')
        stop=src.index("   on('input',e=>{if(e.target.id==='lookup58'",start)
        cls.js=r"""
const assert=require('node:assert/strict')
const headCode58=code=>String(code??'').replace(/[\s\u200b]/g,'').trim()
const regs={},on=(n,h)=>{regs[n]=h},window={},listen=(_,n,h)=>on(n,h)
const i={value:'',isConnected:true}, book58={text:'start'}, $d=k=>k==='lookup'?i:null
const log=[],changeQuery58=s=>{book58.text=s;log.push(s)}
const button={isPrimary:true,pointerId:17,button:0,target:{closest:()=>true}}
let seq=0,delay=new Map()
const setTimeout=f=>{delay.set(++seq,f);return seq},clearTimeout=k=>delay.delete(k)
function type(v){i.value=v;updateLookup58(i)}
function flush(){const q=[...delay.values()];delay.clear();for(const f of q)f()}
"""+src[start:stop]

    def node(self,tail):
        subprocess.run(['node','-'],input=self.js+tail,text=True,check=True,capture_output=True)

    def test_immediate_code(self):
        self.node(r"""
for(const s of ['8517130000','8517 13 000 0','8517.13.000.0','01\u200b01 21 000 0']){
 type(s)
 assert.equal(book58.text,s)
 assert.equal(exactKey43(s).length,10)
 assert.equal(delay.size,0)
}
""")
    def test_text_reorder(self):
        self.node("""
type('abc')
type('def')
regs.pointerdown(button)
flush()
assert.equal(log.length,0)
regs.pointerup({pointerId:3})
assert.equal(delay.size,0)
regs.pointerup(button)
assert.equal(delay.size,1)
updateLookup58(i,true)
flush()
assert.deepEqual(log,['def'])
""")
    def test_drag_or_cancel(self):
        self.node("""
for(const e of ['blur','pointercancel','pointerup']){
 type(e)
 regs.pointerdown(button)
 flush()
 assert.notEqual(book58.text,e)
 regs[e](button);flush()
 assert.equal(book58.text,e)
}
""")
    def test_stale_refresh_after_transfer(self):
        self.node("""
type('previous')
i.isConnected=false
flush()
assert.deepEqual(log,[])
i.isConnected=true
type('abc');regs.pointerdown(button);type('8513100000')
regs.pointerup(button);flush()
assert.deepEqual(log,['8513100000'])
""")
