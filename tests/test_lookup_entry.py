"""Selection is explicit. A suggestion has no authority to set a tariff."""
from unittest import TestCase
import subprocess
from libipro import lookup_entry as src, sitebadge as sb
from libipro.core import ROOT


class Search(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page=sb.local_day((ROOT/'docs/index.html').read_bytes()).decode()
        cls.web=sb.display_units((ROOT/'docs/index.html').read_bytes()).decode()

    def js(self,code):
        r=subprocess.run(['node','-'],input=r"""
'use strict'
const assert=require('node:assert/strict')
const events={},document={addEventListener:(k,f)=>events[k]=f,querySelectorAll:()=>[]}
const official={date:'2026-12-21'},now='2026-12-30',today=()=>now
let date=official.date,selectIdx8=-1,found8=['8508110000','8508190001'],q='',picked='',rate='',status='',past=''
const flag={},tag={setAttribute:(k,v)=>flag[k]=v},S={date,goods:[]},idx8=0
const attrs={setAttribute(){},getAttribute(){return this.selected?'true':'false'}}
function option(c){return {...attrs,textContent:'мощностью · пылесборник',click(){picked=c}}}
const list={hidden:false,children:found8.map(option)}
const input={id:'q18_code'},nodes={matches8:list,q18_list:list,'res8-0':list.children[0],'res8-1':list.children[1],
 selected8:{querySelector:k=>k==='[data-rate80]'?tag:null},date8:{value:date},toast:{textContent:''}}
const $=k=>nodes[k],msg=t=>nodes.toast.textContent=t,chooseCode8=c=>{picked=c}
const press={key:'Enter',target:input,preventDefault(){},stopPropagation(){}}
const cardAge49=d=>d>now?null:{past:d<now},dateLabel=d=>d
const tariffBase58=c=>{rate=c;return '5%'},record=c=>[1,2,[]]
const DayRates34={reason:()=>q,guard:()=>q},Editions27={block:()=>status}
const stale27=fast=>fast?'quick':past,tariffHold13=c=>c==='3912398500'?'hold':''
const candidates6=p=>p.code==='8507102003'?[1]:[],odStop19=p=>p.blocked?'hold':''
""" + src.HELPERS+src.HITS+self.keys+code,text=True,capture_output=True,timeout=12)
        self.assertEqual(r.returncode,0,r.stderr[:500])

    @property
    def keys(self):
        return ''.join(self.page[self.page.index('function '+fn+'('):].split('\n}',1)[0]+'\n}\n'
                       for fn in ('searchKey8','quickKeys18'))

    def test_explicit_navigation(self):
        self.js(r"""
for (const f of [quickKeys18,searchKey8]){
 picked=''
 list.children.forEach(b=>b.selected=false);selectIdx8=-1
 f(press);assert.equal(picked,'');assert.match(nodes.toast.textContent,/мощность/)
 selectIdx8=1
 f(press);assert.equal(picked,'')
 list.children[1].selected=true;f(press)
 assert.equal(picked,'8508190001')
 clearChoice80();assert.equal(nodes.toast.textContent,'')
 picked='';f({...press,isComposing:true});assert.equal(picked,'')
}
""")

    def test_confirmed_day_and_origin(self):
        self.js(r"""
const p={code:'8513100000'},d={code:'8507102003',origin:'Китай',blocked:true}
assert.equal(unconfirmed80(p,S),'')
for (const s of [{},null,{date:now}])assert.ok(unconfirmed80(p,s))
assert.ok(unconfirmed80(p,S,true))
for(const prop of ['date','hold','expired']){
 if(prop==='date')q='no rate'
 if(prop==='hold')status='hold'
 if(prop==='expired')past='archived'
 assert.ok(unconfirmed80(p,S));q=status=past=''
}
assert.ok(unconfirmed80({code:'3912398500'},S))
assert.match(unconfirmed80(d,S),/происхождение/)
assert.match(unconfirmed80({...d,origin:'',blocked:false},S),/происхождение/)
assert.equal(unconfirmed80({...d,blocked:false},S),'')
""")

    def test_edit_invalidates_before_blur(self):
        self.js(r"""
S.goods=[{code:'8513100000'}]
tag.textContent='5%'
nodes.date8.value=now
events.input({target:{id:'date8'},type:'input'})
assert.match(tag.textContent,/не подтверждена/)
assert.ok('data-pending80' in flag)
assert.equal(S.date,date)
assert.equal(S.goods[0].code,'8513100000')
""")

    def test_archive_search_does_not_quote(self):
        self.js(r"""
assert.equal(matchValue80('8513100000'),'')
assert.equal(matchValue80('3912398500'),'Уточнить')
assert.equal(rate,'')
official.date=now;q='unavailable'
assert.equal(matchValue80('8513100000'),'')
assert.equal(rate,'')
q=''
assert.equal(matchValue80('8513100000'),'5%')
assert.equal(rate,'8513100000')
""")

    def test_pins(self):
        for _,body in src.CORE:self.assertIn(body,self.page)
        for _,body in src.DISPLAY:self.assertIn(body,self.web)
        for exp in ('ops[Math.max(0,idx)]','found8[Math.max(0,selectIdx8)]'):
            self.assertNotIn(exp,self.page)
