"""The active edition, bank day and requested day can all differ."""
import subprocess
from unittest import TestCase
from libipro import sitebadge as sb
from libipro.core import ROOT


class SectionDates(TestCase):
    @classmethod
    def setUpClass(cls):
        source=(ROOT/'docs/index.html').read_bytes()
        body=sb.local_day(source).decode()
        cls.view=sb.display_units(source).decode()
        begin=body.index('function selectedScope46(')
        end=body.index('})()',body.index('return {stamp,isCurrent,message,summary',begin))+4
        start=cls.view.index('   function basisLabels46()')
        cls.js_text=r"""
const assert=require('node:assert/strict')
const date18=t=>/^\d{4}-\d\d-\d\d$/.test(t)&&Number.isFinite(Date.parse(t))&&new Date(t).toISOString().slice(0,10)===t
let good=true,integrity17='проверен',changed=false,quick=true,requested='2026-12-21'
const $=k=>k==='start19'&&quick
const qread18=k=>k==='date'?requested:''
const watchChanged18=()=>changed
const integrityGood58=()=>good&&integrity17==='проверен'
const today=()=>'2026-12-30',S={date:'2026-12-30'}
const fmtDate8=d=>d.split('-').reverse().join('.'),dateLabel=fmtDate8
let bankOK=true
const DayRates34={bank:d=>bankOK?(official.fx8[d]||null):null}
function make(d,e){
 const rules=Object.fromEntries(Array.from({length:28},(_,i)=>['AD-'+(i+1),{active:i!==0}]))
 return {date:d,fx8:{[d]:{date:d,effective:e}},ru22:{asOf:d},publication61:{guide:'2026-12-20'},
  mark24:{observed:'2026-12-20'},eec20:{observed:d,rules,ended:Array(18)},
  eecProof20:{date:d,seen:d,matched:28,links:110,all:true,acts:true},sources:{ad:{ok:true,checked:d}}}
}
const base=()=>make('2026-12-21','2026-12-19'),official=base()
""" + body[begin:end] + '\n' + cls.view[start:cls.view.index('   function updatePanel27()',start)] + '\n'

    def js(self, test):
        r=subprocess.run(['node','-'],input=self.js_text+test,text=True,capture_output=True,timeout=20)
        self.assertEqual(r.returncode,0,r.stderr[:700])

    def test_effective_date_is_not_guessed_from_edition(self):
        self.js("""
assert.equal(basisLabels46().bank,'19.12.2026')
bankOK=false
assert.equal(basisLabels46().bank,'Не подтверждён')
bankOK=true
for(const x of ['2026-12-22','2026-11-31','',null,undefined]){
 official.fx8[official.date].effective=x
 assert.equal(basisLabels46().bank,'Не подтверждён')
}
delete official.fx8[official.date]
assert.equal(basisLabels46().bank,'Не подтверждён')
""")
        self.assertNotIn('effective||official.date',self.view)
        self.assertNotIn("noteLedger('Расчёт ввоза и курс'",self.view)

    def test_dates_follow_replacement_and_restore(self):
        self.js("""
const labels=basisLabels46()
assert.deepEqual(labels,{bank:'19.12.2026',cards:'21.12.2026',national:'21.12.2026',guide:'20.12.2026',marks:'20.12.2026'})
Object.assign(official,make('2026-12-30','2026-12-29'))
official.ru22.asOf='2026-12-24'
official.mark24.observed='2026-12-28'
assert.deepEqual(basisLabels46(),{bank:'29.12.2026',cards:'30.12.2026',national:'24.12.2026',guide:'20.12.2026',marks:'28.12.2026'})
assert.match(Registry22.message(S),/На 30.12.2026 сверены 28/)
Object.assign(official,base())
assert.deepEqual(basisLabels46(),labels)
""")

    def test_missing_dates_and_bad_integrity(self):
        self.js("""
delete official.mark24
official.ru22.asOf='2026-02-29'
official.publication61.guide='2026-12-31'
for(const k of ['guide','national','marks'])assert.equal(basisLabels46()[k],'Дата не подтверждена')
Object.assign(official,base())
good=false
assert.equal(basisLabels46().bank,'Не подтверждён')
for(const k of ['guide','national','marks','cards'])assert.equal(basisLabels46()[k],'Дата не подтверждена')
""")

    def test_quick_form_and_invoice_use_their_own_dates(self):
        self.js("""
const current=()=>Registry22.isCurrent(selectedScope46())
assert.equal(current(),true)
quick=false
assert.equal(current(),false)
quick=true
for(requested of ['', '2026-12-30','2026-12-24'])assert.equal(current(),false)
assert.equal(S.date,'2026-12-30')
requested='2026-12-21'
assert.equal(current(),true)
changed=true
assert.equal(current(),false)
""")

    def test_registry_without_matching_evidence_stays_unconfirmed(self):
        self.js("""
const changedRows=[
 d=>d.eec20.observed='2026-12-30',d=>d.eecProof20.seen='2026-12-22',
 d=>d.eecProof20.date='2026-12-20',d=>d.eecProof20.matched=27,
 d=>d.eecProof20.links=109,d=>d.eecProof20.all=false,d=>d.eecProof20.acts=false,
 d=>d.sources.ad.ok=false,d=>d.sources.ad.checked='2026-12-20',
 d=>d.eec20.ended=[],d=>delete d.eec20.rules['AD-1'],
 d=>d.eecProof20=null,d=>d.eec20=null,d=>d.sources=null
]
for(const action of changedRows){
 Object.assign(official,base())
 action(official)
 assert.equal(Registry22.stamp(),'')
 assert.equal(Registry22.isCurrent(selectedScope46()),false)
 assert.doesNotMatch(Registry22.message(selectedScope46()),/сверены 28|21.12.2026/)
 assert.equal(basisLabels46().cards,'Дата не подтверждена')
}
Object.assign(official,make('2026-12-31','2026-12-31'))
assert.equal(Registry22.stamp(),'')
Object.assign(official,base())
integrity17='искажён'
assert.equal(Registry22.stamp(),'')
""")

    def test_journal_preserves_position_focus_and_selection_after_retries(self):
        begin=self.view.index('    function refreshJournal46(panel){')
        end=self.view.index('    Feed27.on(()=>queueMicrotask(refreshBrief46))',begin)
        self.js(self.view[begin:end]+r"""
let pending=true, render=0, frame=null
const awaiting46=()=>pending,requestAnimationFrame=cb=>{frame=cb}
const journal46=()=>String(++render)
const innerHeight=570
const dialog={open:true,scrollTop:1430,getBoundingClientRect:()=>({top:0,bottom:550}),querySelector:()=>null}
const parentElement={scrollTop:0,scrollHeight:100,clientHeight:100}
const button={disabled:false}
function source(y){
 const details={open:true}
 const row={dataset:{source:'tax'},isConnected:true,
  getBoundingClientRect:()=>({top:y-dialog.scrollTop,bottom:y-dialog.scrollTop+210}),
  querySelector:s=>s==='details'?details:summary,
  querySelectorAll:()=>[summary],
  attach:n=>{y+=n}}
 const summary={closest:s=>s.includes('data-source')?row:null,focus:()=>{document.activeElement=summary}}
 details.parentElement=row
 return {row,summary,details}
}
let current=source(1656)
const document={activeElement:current.summary}
const panel={dataset:{busy46:'0'},parentElement,contains:t=>t===current.summary,
 querySelector:s=>s.includes('cloudRead')?button:null,
 querySelectorAll:s=>s.endsWith('details[open]')?[current.details]:[current.row],
 set innerHTML(t){current.row.isConnected=false;current=source(1434);current.details.open=false}}
refreshJournal46(panel)
assert.equal(panel.dataset.busy46,'1')
assert.equal(button.disabled,true)
assert.equal(render,0)
pending=false
refreshJournal46(panel)
assert.equal(render,1)
assert.equal(panel.dataset.busy46,'0')
assert.equal(current.details.open,true)
assert.equal(document.activeElement,current.summary)
assert.equal(current.row.getBoundingClientRect().top,226)
current.row.attach(64)
frame()
assert.equal(current.row.getBoundingClientRect().top,226)
refreshJournal46(panel)
assert.equal(render,1)
panel.dataset.busy46='1'
refreshJournal46(panel)
assert.equal(render,2)
current.row.attach(64)
dialog.scrollTop+=40
const userScroll=dialog.scrollTop
frame()
assert.equal(dialog.scrollTop,userScroll)
""")
