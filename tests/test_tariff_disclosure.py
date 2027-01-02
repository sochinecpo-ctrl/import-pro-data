"""Render the shipped overlay. An old reference is never an automatic selection."""
import subprocess
import unittest

from libipro import sitebadge
from libipro.core import ROOT


class Disclosure(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        original = (ROOT / 'docs/index.html').read_bytes()
        page = sitebadge.display_units(original)
        assert sitebadge.display_units(page, True) == original
        cls.page = page.decode()
        start = cls.page.index('   function cardAge49(')
        end = cls.page.index("   document.addEventListener('ipro:roll-day',redrawRate49)", start)
        cls.script = cls.page[start:end]

    def js(self, body):
        setup = r"""
const assert = require('node:assert/strict')
let current='2026-12-21', confirmed=false
const today=()=>current, date18=s=>/^\d{4}-\d\d-\d\d$/.test(s)
const ent=String,dateLabel=s=>s.split('-').reverse().join('.'),tiny58=String,note58=String,link=()=>'<a>Источник</a>'
const verifiedDay22=()=>confirmed
const item={code:'8517130000',asOf:current,duty:{page:8,text:'TEST_VALUE',url:'sample'},
 rateGuide:{corroborated:true,notes:[],noteRate:null}}
"""
        run = subprocess.run(['node','-'], input=setup+self.script+body, text=True,
                             capture_output=True, timeout=12)
        self.assertEqual(run.returncode, 0, run.stderr[:800])

    def test_every_reference_value_is_inside_the_same_disclosure(self):
        self.js(r"""
for(const d of ['2026-12-21','2026-12-22','2027-01-01']){
 current=d
 for(const live of [false,true]){
  const before=JSON.stringify(item)
  const result=dutyBlock23(item,'TEST_VAT',live)
  const part=result.split('</summary>')
  assert.equal(part.length,2)
  assert.equal(part[0].includes(' open data-current'),live&&current===item.asOf)
  assert.match(part[0],/21\.12\.2026/)
  assert.equal(part[0].includes('Архив'),current!==item.asOf)
  assert.doesNotMatch(part[0],/TEST_/)
  assert.match(part[1],/TEST_VALUE.+TEST_VAT<\/details>/)
  assert.equal(JSON.stringify(item),before)
 }
}
current='2026-12-20'
assert.doesNotMatch(dutyBlock23(item,'TEST_VAT',true),/TEST_|<details/)
assert.doesNotMatch(dutyBlock23(null,'TEST_VAT',true),/TEST_|<details/)
current=item.asOf
const pending=dutyBlock23({...item, rateGuide:{...item.rateGuide,corroborated:false}},'TEST_VAT',true)
assert.doesNotMatch(pending,/ open|data-current/)
assert.match(pending,/data-unverified/)
""")

    def test_hold_is_immediate_and_tax_is_not_promoted(self):
        self.js(r"""
const hold={...item,status:'hold',advisory:{reason:'Сверьте примечание. Итог закрыт.'}}
for(const live of [false,true]){
 const result=dutyBlock23(hold,'TEST_VAT',live)
 assert.match(result,/Итог закрыт/)
 assert.match(result,/Сверьте примечание/)
 assert.doesNotMatch(result,/TEST_VAT|class="rate58"|data-current/)
}
""")

    def test_loss_of_confirmation_closes_current_but_keeps_manual_reference(self):
        self.js(r"""
let checked=true,focused=0,inside=true
const label={textContent:''}
const guide={open:true,matches:()=>true,hasAttribute:key=>key==='data-current'&&checked,
 toggleAttribute:(k,v)=>{checked=v},contains:()=>inside,querySelector:()=>({focus(){focused++}})}
const view={dataset:{basis49:item.asOf},querySelector:x=>x==='small'?label:guide,classList:{toggle(){}}}
const document={querySelector:()=>view,activeElement:{}}
confirmed=true
redrawRate49()
assert.ok(checked&&guide.open)
confirmed=false
redrawRate49()
assert.ok(!checked&&!guide.open&&focused===1)
guide.open=true
redrawRate49()
assert.ok(!checked&&guide.open)
confirmed=true
redrawRate49()
current='2026-12-22'
inside=false
redrawRate49()
assert.ok(!checked&&!guide.open&&focused===1)
assert.match(label.textContent,/Архив/)
assert.equal(view.dataset.basis49,'2026-12-21')
""")

    def test_both_modes_get_the_exact_same_gate(self):
        self.assertEqual(self.page.count('const rateBlock22=dutyBlock23(info23,cardTags23(info23),verifiedDay22())'), 1)
        self.assertEqual(self.page.count('rateBlock22+quote23'), 2)
        self.assertNotIn('rateBlock22+cardTags23', self.page)
        self.assertEqual(self.page.count("document.addEventListener('ipro:edition',redrawRate49)"), 1)
        self.assertFalse(any(x in self.script for x in ('fetch(', 'sendBeacon(', 'localStorage', 'indexedDB')))

    def test_dated_fee_stays_with_rates_not_generic_links(self):
        start = self.page.index('   function cardTags23(')
        snippet = self.page[start:self.page.index('   function copyCard23(', start)]
        self.js(snippet + r"""
const rub=v=>String(v)+' ₽'
const vatFNS23='vat',excFNS23='excise',feeDoc23=()=>'',feeRev23=()=>''
const info={...item,vat:{general:'vat-rate',source:'file'},excise:{possibleCategories:[]},fee:{fixed:12345}}
current='2027-01-01'
const details=cardTags23(info)
const rolled=dutyBlock23(info,details,false)
const source=supportCard23(info)
assert.match(details,/Сбор за декларацию · <b>12345 ₽<\/b>/)
assert.match(details,/Акциз · сверьте описание/)
assert.match(source,/21\.12\.2026/)
assert.doesNotMatch(source,/12345|vat-rate/)
assert.doesNotMatch(rolled.split('</summary>')[0],/12345|vat-rate/)
assert.match(rolled.split('</summary>')[1],/12345/)
assert.doesNotMatch(cardTags23({...info,fee:null}),/Сбор за декларацию/)
""")
