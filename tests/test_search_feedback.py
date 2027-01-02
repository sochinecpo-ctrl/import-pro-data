"""Screen readers must not encounter mock options or a stale product identifier."""
import subprocess
import unittest

from libipro import portable, search_feedback, sitebadge as sb
from libipro.core import ROOT, Refuse, sha


class Feedback(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        src=(ROOT/'docs/index.html').read_bytes()
        if sha(src)!='40806d96ccd8050f33d1302e197d87ac45751788dcae628225e43dce930ff29c':
            raise AssertionError('unexpected base')
        cls.old=sb.search_prompts(sb.price_proof(sb.fast_share(sb.restrict_calendar(
            sb.restrict_periods(sb.local_day(src))))))
        cls.page=sb.field_feedback(cls.old)

    def test_original_amount_and_search_layers_roundtrip(self):
        self.assertEqual(sb.field_feedback(self.page,True),self.old)
        self.assertEqual(self.page.count(b'if(!value.eq(total))stop('),1)
        self.assertEqual(self.page.count(b'id="finderHelp133"'),1)
        self.assertEqual(self.page.count(b'aria-describedby="finderHelp133"'),1)
        for pair in search_feedback.CORE:
            self.assertIn(pair,portable.edits(b'{}')[0][-1])
        broken=self.page.replace(b't.hidden=!has133',b't.hidden=false',1)
        self.assertNotEqual(self.page,broken)
        with self.assertRaises(Refuse):
            sb.field_feedback(broken,True)

    def test_real_handlers_prompts_are_announced_but_not_selectable(self):
        src=self.page.decode()
        def piece(start,end):
            i=src.index(start)
            return src[i:src.index(end,i)]
        handlers=piece('function syncFull24()', 'function hasIdentity45(')
        lookup=piece('function productSearch8(el){','function searchKey8(')
        model=(ROOT/'libipro/parts132.js').read_text()
        checks=r"""
const assert=require('node:assert/strict')
const attrs={},el={setAttribute(k,v){attrs[k]=v},removeAttribute(k){delete attrs[k]}}
const nodes={finder8:el,tnFull24:{},matches8:{},finderHelp133:{}},$=k=>nodes[k]
const idx8=0,S={goods:[{}]},record=x=>x==='0101210000',cleanTN40=x=>x,Tech23={group:x=>x}
let found8=[],selectIdx8=-1,chosen=[],opened=0
function preview8(){}
function chooseCode8(x){chosen.push(x)}
function showOptions21(){opened++}
function shortName8(){return 'Test'}
function e8(x){return x}
function findMatches8(q){return q==='0101'?['0101210000']:[]}
function select(q){
 el.value=q
 attrs['aria-activedescendant']='stale'
 productSearch8(el)
 assert.ok(!('aria-activedescendant'in attrs))
}
for(const [v,msg]of [['手机配件 充电线','деталь'],['电视机遥控器套装','состав'],
 ['x','две буквы'],['zzzz','Нет совпадений']]){
 select('0101')
 assert.equal(nodes.matches8.hidden,false)
 assert.match(nodes.matches8.innerHTML,/role="option"/)
 assert.equal(attrs['aria-expanded'],'true')
 assert.equal(nodes.finderHelp133.textContent,'')
 select(v)
 assert.equal(attrs['aria-expanded'],'false')
 assert.equal(nodes.matches8.hidden,true)
 assert.equal(nodes.matches8.innerHTML,'')
 assert.ok(nodes.finderHelp133.textContent.includes(msg))
 closeSearch8()
 assert.ok(nodes.finderHelp133.textContent.includes(msg))
 select('')
 assert.equal(nodes.finderHelp133.textContent,'')
}
assert.equal(opened,4)
assert.deepEqual(chosen,[])
el.value='0101210000'
productSearch8(el)
assert.deepEqual(chosen,['0101210000'])
"""
        subprocess.run(['node','-'],input=(model+'\n'+handlers+'\n'+lookup+'\n'+checks).encode(),
                       timeout=20,check=True)
