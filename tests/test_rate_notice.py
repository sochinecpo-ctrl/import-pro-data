"""Present held references as a warning even when the source columns agree."""
import subprocess
import unittest

from libipro import sitebadge
from libipro.core import ROOT


class Rates(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = (ROOT/'docs/index.html').read_bytes()
        cls.page = sitebadge.display_units(source).decode()
        begin = cls.page.index('   function dutyBlock23(info){')
        end = cls.page.index('\n   }\n', begin) + 6
        first = cls.page.index('    function heldRate47(s,r){')
        last = cls.page.index('    const labelHTML=', first)
        cls.prelude = cls.page[begin:end] + '\n' + cls.page[first:last] + r"""
const assert=require('node:assert/strict')
const ent=x=>String(x).replace(/</g,'&lt;').replace(/>/g,'&gt;')
const dateLabel=d=>d.split('-').reverse().join('.')
const link=(u,t)=>t+' '+u,note58=s=>s,tiny58=s=>s
const card={code:'3912398500',asOf:'2026-12-21',duty:{text:'5%',url:'group',page:16},
 rateGuide:{corroborated:true,notes:[],noteRate:{note:'108С',text:'0%'}}}
const held={...card,status:'hold',advisory:{reason:'Сверьте 108С. <test> Итог закрыт.'}}
const tariffHold13=(code,when)=>code===card.code&&when>='2026-03-08'?'Проверить':''
const external=(s,r)=>r.ext,isExamples=()=>false
const row={k:card.code,t:{x:1,linked:true,same:true},flags:{},dateRate:'5%'}
"""
    def js(self, case):
        r = subprocess.run(['node','-'], input=self.prelude+case, text=True, capture_output=True, timeout=15)
        self.assertEqual(r.returncode,0,r.stderr[:800])

    def test_fallback_before_receipt_and_in_print(self):
        self.js("""
const html=dutyBlock23(held)
assert.equal((html.match(/Итог закрыт/g)||[]).length,1)
for(const s of ['hold47','108С','5%','21.12.2026','&lt;test&gt;','group#page=16'])assert.ok(html.includes(s),s)
for(const s of ['0%','rate58','<test>','rateRU23'])assert.ok(!html.includes(s),s)
assert.equal(held.duty.text,'5%')
assert.notEqual(dutyBlock23(null).indexOf('Не удалось'),-1)
""")

    def test_no_warning_leak_between_codes(self):
        self.js("""
dutyBlock23(held)
const html=dutyBlock23({...card,code:'8517130000',rateGuide:{notes:[],corroborated:true}})
assert.match(html,/rate58/)
assert.doesNotMatch(html,/hold47|Итог закрыт|108С/)
assert.equal(held.status,'hold')
""")

    def test_label_uses_edition_day_even_if_other_columns_match(self):
        self.js("""
for(const when of ['2026-03-08','2026-12-21','2027-01-01']){
 for(const ext of [null,{diff:[{}]},{empty:true}])assert.deepEqual(label({when},{...row,ext}),['wait','Итог закрыт'])
 assert.equal(label({when},{...row,k:'8517130000'})[0],'same')
}
assert.equal(label({when:'2026-03-07'},row)[0],'same')
""")

    def test_do_not_print_behind_dialog(self):
        begin = self.page.index('   function print58(el){')
        end = self.page.index('    const ready=stage===3',begin)
        self.js(self.page[begin:end]+"""
 throw Error('background reached')
}
const el={innerHTML:'invoice',dataset:{source:'invoice'},replaceChildren(){this.innerHTML=''}}
let dialog={open:true},current='invoice',overlay=false,ref='reference'
const document={querySelector(selector){
 assert.equal(selector,'dialog[open]:not(#flow53.embedded58)')
 return overlay
}}
const printReference47=()=>{if(ref===null)throw Error('no card');return ref}
for(const [a,b] of [[true,false],[false,true],[true,true]]){
 dialog.open=a
 overlay=b
 el.innerHTML='INV-PRIVATE'
 el.dataset.source='invoice'
 print58(el)
 assert.equal(el.dataset.source,'incomplete')
 assert.doesNotMatch(el.innerHTML,/INV-PRIVATE/)
 assert.match(el.innerHTML,/закройте окно/)
}
overlay=false
dialog.open=false
current='product'
print58(el)
assert.equal(el.dataset.source,'code')
assert.match(el.innerHTML,/reference/)
for(const val of ['',null]){
 ref=val
 print58(el)
 assert.equal(el.dataset.source,'incomplete')
 assert.match(el.innerHTML,/Выберите код товара/)
 assert.doesNotMatch(el.innerHTML,/reference/)
}
""")

    def test_print_reference_checks_dates_and_identity(self):
        begin = self.page.index('   function printReference47(){')
        end = self.page.index('   function print58(el){',begin)
        self.js(self.page[begin:end]+r"""
const code='8517130000',asOf='2026-12-21',secret='CUSTOMER-PRIVATE'
const book58={code,text:secret},input={value:secret},title={textContent:code}
const $d=k=>k==='lookup'?input:title,scope39={old:'8544700000'},valid=k=>/^\d{10}$/.test(k)
const cleanTN40=s=>s.replace(/\D/g,'')
const Feed27={live:{},active:()=>17},official={date:asOf}
let ok=true,day='2026-12-30'
const integrityGood58=()=>ok,today=()=>day,date18=s=>/^\d{4}-\d\d-\d\d$/.test(s)
const data={code,edition:17,asOf,name:'<phone>',duty:{url:'https://eec.eaeunion.org/85.pdf',page:30,text:'5%'}}
const sourceCard23=()=>data
let html=printReference47()
for(const t of ['21.12.2026','30.12.2026 (МСК)','Архивная справка','&lt;phone&gt;','85.pdf#page=30'])assert.ok(html.includes(t),t)
assert.doesNotMatch(html,/CUSTOMER-PRIVATE|<phone>/)
for(const url of ['https://eec.eaeunion.org.example.org/', 'http://eec.eaeunion.org/','https://user@docs.eaeunion.org/','bad']){
 data.duty.url=url
 assert.doesNotMatch(printReference47(),/<a /)
}
data.status='hold'
html=printReference47()
assert.match(html,/Итог закрыт/)
assert.doesNotMatch(html,/5%/)
for(const [obj,key,value] of [[data,'edition',18],[data,'asOf','2026-12-22'],[data,'code','1234567890'],[title,'textContent','8517130001'],[input,'value','new'],...[ 'loading','busy','blocked'].map(k=>[Feed27.live,k,true])]){
 const prior=obj[key]
 obj[key]=value
 assert.equal(printReference47(),'',key)
 obj[key]=prior
}
day='2026-12-20'
assert.equal(printReference47(),'')
day=asOf
assert.doesNotMatch(printReference47(),/Архивная справка/)
ok=false
assert.equal(printReference47(),'')
""")
