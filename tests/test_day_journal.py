"""Exercise the same banner and journal selection as the generated page."""
import subprocess
import unittest
from libipro import sitebadge as sb
from libipro.core import ROOT


class JournalAndDate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        html = sb.display_units((ROOT / 'docs/index.html').read_bytes()).decode()
        left = html.index('   function verifiedDay22(){')
        right = html.index('   function watchTag22(', left)
        cls.script = r"""
'use strict'
const assert=require('node:assert/strict')
const day='2026-12-30', db='2026-12-21', official={date:db}
const today=()=>day,dateLabel=i=>i.split('-').reverse().join('.')
const ic=()=>'',ent=s=>s,saveLabel58=()=>'На устройстве'
let own=null,expert=false,current='invoice',warning=false,ask=false,loading=false,changed=false
let available=false,strip='',watchHits27=[],installed='same',active='same'
const pageChanged27=()=>changed
const DayRates34={todayReady36:()=>available}
const states=Array.from({length:15},(_,i)=>i<9?{state:'ok'}:i<13?
 {state:'error',reason:'network'}:{state:'review',reason:'change'})
const log={day,status:'error',steps:{...states}}
const cloud={log,failures:[],trace:true}
const feedState27={cloud,web:true,online:true},Feed27={active:()=>active,installed:()=>installed}
const CloudDesk272={notice:()=>true,strip:()=>strip,route:t=>t}
""" + html[left:right] + '\nstrip=sourceMeter22(log)\n'

    def js(self, case):
        run = subprocess.run(['node', '--no-warnings', '-'], input=self.script + case,
                             capture_output=True, text=True, timeout=12)
        self.assertEqual(run.returncode, 0, run.stderr)

    def test_current_partial_report_is_dated_and_counts_all_states(self):
        self.js(r"""
assert.equal(homeReport71(),true)
assert.equal(joinJournal22(),true)
const out=journalButton22()
assert.match(out,/Журнал 30\.12\.2026/)
assert.match(out,/Сверено 9 из 15/)
assert.match(out,/нет ответа — 4/)
assert.match(out,/изменения — 2/)
assert.doesNotMatch(out,/21\.12/)
""")

    def test_different_files_are_not_called_verified(self):
        self.js(r"""
changed=true
const out=journalButton22()
assert.match(out,/В отчёте 9 из 15/)
assert.doesNotMatch(out,/Сверено/)
own={q:{date:db}}
const note=calendarBand71()
assert.match(note,/Архив/)
assert.match(note,/21\.12\.2026/)
assert.match(note,/Сохраните расчёт/)
assert.doesNotMatch(note,/Обновите страницу/)
""")

    def test_only_the_exact_partial_notice_can_be_combined(self):
        self.js(r"""
for(const field of ['blocked','fault','pending']){
 feedState27[field]=true
 assert.equal(joinJournal22(),false,field)
 delete feedState27[field]
}
cloud.failures=['tax']
assert.equal(joinJournal22(),false)
cloud.failures=[]
watchHits27.push('item')
assert.equal(joinJournal22(),false)
watchHits27=[]
active='earlier'
assert.equal(joinJournal22(),false)
active=installed
for(const n of ['Часть справочников недоступна','Действует откат базы','Новая редакция','']){
 strip=n
 assert.equal(joinJournal22(),false)
}
""")

    def test_no_claim_with_incomplete_or_old_evidence(self):
        self.js(r"""
for(const [o,k,v] of [[cloud,'reading',true],[cloud,'trace',null],[cloud,'offline',true],
 [feedState27,'loading',true],[feedState27,'busy',true],[feedState27,'online',false],
 [feedState27,'web',false],[log,'status','rollback'],[log,'day',db]]){
 const original=o[k];o[k]=v
 assert.equal(!!homeReport71(),false,k)
 o[k]=original
}
delete log.steps[14]
strip=sourceMeter22(log)
assert.equal(!!homeReport71(),false)
""")

    def test_full_journal_for_expert_and_open_invoice(self):
        self.js(r"""
expert=true
assert.equal(joinJournal22(),false)
expert=false
own={q:{date:db}}
assert.equal(joinJournal22(),false)
assert.match(calendarBand71(),/Архив · расчёт только на 21\.12\.2026/)
own.q.date=day
assert.match(calendarBand71(),/30\.12\.2026 итог закрыт/)
own={demo:true,q:{date:db}}
assert.match(calendarBand71(),/Учебный пример/)
own=null
available=true
assert.match(calendarBand71(),/role="note" hidden/)
""")


class ArchiveScope(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        text = (ROOT / 'libipro/sitebadge.js').read_text(encoding='utf-8')
        body = text[text.index("    if(c){\n     const period=c.month"):text.index("    p('Архив от '+d(a.date)")]
        cls.script = r"""
'use strict'
const assert=require('node:assert/strict')
function status(state,equal,hasComparison=true,haveRu=false){
 const lines=[],links=[]
 const c=hasComparison?{equal,month:'2026-11',rows:15,codes:3,missingBasis:2}:null
 const r={day:'2026-12-30',issues:state?[{key:'classification',state}]:[]}
 const v=haveRu?{nsiTime:{updated:'2026-12-22',pages:27,ru:{oldest:'2026-12-22',newest:'2026-12-22',matched:15,codes:3,held:0}}}:{}
 const d=t=>t.split('-').reverse().join('.'),fmt=String,p=t=>lines.push(t)
 const outdoor=url=>({url,dataset:{}}),list={append:a=>links.push(a)}
""" + body + "\nreturn {text:lines.join(' '),links}}\n"

    def check(self, case):
        run = subprocess.run(['node','--no-warnings','-'],input=self.script+case,
                             capture_output=True,text=True,timeout=12)
        self.assertEqual(run.returncode,0,run.stderr)

    def test_archive_date_and_registry_day_are_separate(self):
        self.check(r"""
for(const ru of [true,false]){
 const v=status('error',true,true,ru)
 assert.match(v.text,/Архив ФТС за 11\.2026 и сборник ЕАЭС на 30\.12\.2026/)
 assert.match(v.text,/не подтверждает/)
 assert.match(v.text,/напрямую не проверен/)
 assert.equal(v.links.length,1)
 assert.equal(v.links[0].url,'https://nsi.eaeunion.org/portal/1999/passport')
}
""")

    def test_mismatch_or_missing_evidence_cannot_count_as_agreement(self):
        self.check(r"""
for(const state of ['review','error',null])for(const haveRu of [true,false]){
 for(const have of [true,false]){
  const v=status(state,false,have,haveRu)
  assert.doesNotMatch(v.text,/Совпало строк|реестре ЕАЭС сверены/)
  assert.equal(v.links.length,Number(!!state&&(have||haveRu)))
  if(have)assert.match(v.text,/Выявлены расхождения/)
  if(!have)assert.match(v.text,/не подтверждено/)
  if(state!=='error')assert.doesNotMatch(v.text,/напрямую не проверен/)
 }
}
""")

    def test_mode_specific_tip(self):
        data = sb.display_units((ROOT/'docs/index.html').read_bytes()).decode()
        self.assertEqual(data.count("get('amounts').insertAdjacentHTML('beforeend','<p class=\"small58\">До границы ЕАЭС"),1)
        self.assertNotIn("расходы после границы в полной поставке.",data)
        self.assertEqual(data.count("Если доставка в цене, сверьте расходы после границы ЕАЭС."),1)
