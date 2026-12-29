"""Exercise the actual date logic on made-up documents, without network or storage."""
import subprocess
import unittest
from libipro import sitebadge
from libipro.core import ROOT


class InvoiceDays(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        html = sitebadge.display_units(sitebadge.local_day((ROOT/'docs/index.html').read_bytes())).decode()

        def piece(start, end):
            a = html.index(start)
            return html[a:html.index(end, a)+len(end)]+'\n'

        cls.notice = piece("      const title=root.querySelector('.f-titleline'),card=root.querySelector('[data-hold13]')",
                           "       }else title.after(card)\n      }")
        cls.script = "'use strict'\n"
        cls.script += piece('function date18(v)', '\n')
        cls.script += piece(' function awaitingInvoice35(x)', '  return target\n }')
        cls.script += piece('  function prepared(goods,day=today()){', '   return q\n  }')
        cls.script += piece('   function markDates61(tabs,source){', '\n   }')
        cls.script += r"""
const assert=require('node:assert/strict')
const today=()=> '2026-12-29',pins={legacy:{}},edition17='a'.repeat(64),original={asOf:'2026-12-21'}
const exact=(id,at)=>{if(id!==edition17||at!==original.asOf)throw Error('unknown');return original}
const archived={type:'import-pro-invoice',v:1,demo:false,base:original.asOf,asOf27:original.asOf,edition27:edition17}
const pending={...archived,base:today(),awaitingDate35:true}
const currentDate=()=>original.asOf,official={date:original.asOf},copy=structuredClone,base=()=>({date:original.asOf})
const goods=[{p:{code:'test'}}],currency53=(q,recalc)=>{q.hasQuote=recalc&&q.date===original.asOf}
const defaultHigh8=p=>{p.defaulted=true}
const dateLabel=d=>d,header61=()=> 'file',fxDay61=d=>'quote '+d
let stage=3,stop='',block='',confirmed=false
const DayRates34={guard:()=>stop},Editions27={block:()=>block},Desk58={verifiedDay22:()=>confirmed}
const own={q:prepared(goods,original.asOf),a:{r:{}},dateOk264:today()},active=own
const row=['Дата',original.asOf,''],mark=(source=own)=>markDates61([['summary',[row]]],source)
"""

    def run_js(self, script):
        r = subprocess.run(['node', '--no-warnings', '-'], input=self.script+'\n'+script,
                           capture_output=True, text=True, timeout=12)
        self.assertEqual(r.returncode, 0, r.stderr[:700])

    def test_price_date_is_not_invoice_header_or_bundle_date(self):
        self.run_js("""
const fresh=prepared(goods)
assert.equal(fresh.date,today())
assert.equal(fresh.pin27,edition17)
assert.equal(fresh.hasQuote,false)
assert(!fresh.goods[0].defaulted)
assert(!goods[0].p.defaulted)
assert(own.q.goods[0].defaulted)
assert.equal(own.q.hasQuote,true)
for(const s of ['2026-12-30','2026-02-29','2025-11-31','',null,42,'2026-12-29T00:00:00'])assert.throws(()=>prepared(goods,s))
""")

    def test_unpriced_draft_cannot_carry_totals(self):
        self.run_js("""
assert.equal(pinInvoice(archived),original)
assert.equal(pinInvoice(pending),original)
assert.throws(()=>pinInvoice({...archived,base:today()}))
for(const a of [{history:null},{history:undefined},{history:{tax:1}},{demo:true},{v:2},{awaitingDate35:false},
  {type:'other'},{asOf27:today()},{base:original.asOf},{base:'2026-12-30'},{base:'2025-02-29'},
  {edition27:'a'},{edition27:'b'.repeat(64)},{edition27:undefined},{asOf27:'2026-12-20'}])
  assert.throws(()=>pinInvoice({...pending,...a}))
""")

    def test_archived_totals_require_explicit_opt_in(self):
        self.run_js("""
mark()
assert(row[2].includes(original.asOf)&&row[2].includes(today())&&row[2].includes('справочный'))
own.dateOk264=''
assert.throws(()=>mark())
own.dateOk264=today()
assert.throws(()=>mark({...own}))
stage=1
assert.throws(()=>mark())
stage=3
row[1]=today()
assert.throws(()=>mark())
""")

    def test_refusal_survives_export(self):
        self.run_js("""
stop='missing rates'
assert.throws(()=>mark())
stop=''
block='unverified'
assert.throws(()=>mark())
own.a.r=null
mark()
assert(row[2].includes(block)&&row[2].includes('не рассчитаны'))
""")

    def test_article_and_day_may_block_the_same_invoice(self):
        self.run_js("""
for (const denied of [true,false]) for (const editable of [true,false]) {
 const call=[], notes=[], moved=[], picker={id:'original control'}
 const card={dataset:{},firstElementChild:{append:x=>notes.push(x.textContent)},append:x=>moved.push(x)}
 const clocks={querySelector:s=>editable&&s.includes('chooseDay35')?picker:null}
 const title={after:(...nodes)=>call.push(...nodes)}
 const root={querySelector:s=>({'.f-titleline':title,'[data-hold13]':card,'#dates61':clocks}[s])}
 const document={createElement:n=>({tag:n})}
 stop=denied?'Дата не подтверждена. Итог закрыт.':''
 const saved=JSON.stringify(own)
 {
""" + self.notice + """
 }
 assert.equal(call[0],card)
 assert.equal(call.length,denied?2:1)
 if(denied)assert.equal(call[1],clocks)
 assert.equal(card.dataset.dayHold35,denied?'both':undefined)
 assert.deepEqual(notes,denied?['Дата не подтверждена.']:[])
 assert.equal(moved.length,denied&&editable?1:0)
 if(moved.length)assert.equal(moved[0],picker)
 assert.equal(JSON.stringify(own),saved)
}
""")
