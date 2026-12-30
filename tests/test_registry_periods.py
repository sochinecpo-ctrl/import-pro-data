"""Exercise the shipped date and reminder logic on artificial rows. No network, document IDs or storage."""
import subprocess, unittest
from libipro.core import ROOT

class RegistryPeriods(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root=ROOT/'libipro'
        check=next(s for s in (root/'trois_ui.js').read_text('utf-8').splitlines() if s.strip().startswith('const validDay='))
        cls.source="'use strict'\n"+check+"\nconst Marks23={validDay},today=()=> '2026-12-29',dateLabel=d=>d\n"
        cls.source+=''.join((root/f'documents_{s}.js').read_text('utf-8')+'\n' for s in ('data','watch'))
        cls.source+=r"""
const assert=require('node:assert/strict')
const entry=end=>({r:['','AM','05','01','2026-02-01',end,'2026-02-01','','','',0]})
const due=(end,until='')=>Watch24.due({until,informed:today(),rf:'unknown',log:[
  {via:'eu',country:'AM',kind:'05',state:'01',day:today(),end,since:'2026-02-01',to:''}
]})
"""
    def check_js(self, code):
        r=subprocess.run(['node','--no-warnings','-'],input=self.source+"\n;(async()=>{\n"+code+
                          "\n})().catch(e=>{console.error(e);process.exitCode=1})\n",text=True,
                          capture_output=True,encoding='utf-8',timeout=12)
        self.assertEqual(r.returncode,0,r.stderr[:560])

    def test_compact_period_boundaries(self):
        self.check_js(r"""
for(const d of ['1900-01-01','2079-06-04','2024-02-29','','2026-12-29'])assert.equal(Eac24.outside(d),false)
for(const d of ['1899-12-31','2079-06-05','2026-02-29','?','5051-12-23']){
 assert.equal(Eac24.outside(d),true)
 for(let j=0;j<4;j++){
  const dates=['','2079-06-04','2026-02-01','']
  dates[j]=d
  assert.equal(Eac24.checkPeriod(...dates),true)
 }
}
assert.equal(Eac24.checkPeriod('2026-01-01','2079-06-04','2026-02-01',''),false)
""")
    def test_unusual_value_must_not_confirm_itself(self):
        self.check_js(r"""
for(const d of ['5021-03-01','5051-12-23','1899-12-31']){
 const e=entry(d)
 assert.ok(Eac24.caution(e).some(v=>v.includes('диапазона')))
 assert.notEqual((await Eac24.compare(e,{to:d}))[0].state,'equal')
 assert.equal(e.r[5],d)
 assert.notEqual((await Eac24.compare(e,{to:today()}))[0].state,'equal')
}
assert.equal((await Eac24.compare(entry(today()),{to:today()}))[0].state,'equal')
assert.equal((await Eac24.compare(entry(''),{to:today()}))[0].state,'unknown')
""")
    def test_reminder_requires_a_usable_date(self):
        self.check_js(r"""
for(const d of ['5021-01-01','5051-12-23']){
 for(const [a,b] of [[d,''],['',d],[d,d]]){
  const v=due(a,b)
  assert.ok(v.notice&&v.reason.includes('диапазона'))
  assert.equal(v.days,null)
  assert.equal(v.date,'')
  assert.ok(!v.title.includes(d))
 }
 for(const [a,b] of [[today(),d],[d,today()]]){
  const v=due(a,b)
  assert.ok(v.notice&&v.reason.includes('диапазона'))
  assert.equal(v.days,0)
  assert.equal(v.date,today())
 }
}
for(const [offset,alarm] of [[-1,true],[0,true],[1,true],[30,true],[31,false]]){
 const v=due(Eac24.shifted(today(),offset))
 assert.equal(v.days,offset)
 assert.equal(v.notice,alarm)
}
""")

    def card_js(self,checks):
        self.check_js(r"""
Marks23.linkOut=(_,name)=>name
Marks23.nfmt=String
const ent=String
"""+(ROOT/'libipro'/'documents_view.js').read_text('utf8')+r"""
const received=Array.from({length:7},(_,i)=>({s:{stamp:Eac24.shifted(today(),-i),count:1}}))
const db={org:null,q:{target:today(),tried:{},orgStatus:'ok'},held:false,fail:[],total:7,complete:7,received}
const issue=(b='01',a='01')=>({org:['','','','',b,'',a],issues:[],s:{stamp:today()},linked:true})
const render=(authority,code='01',over={},source=db)=>{
 const hit={...entry('2027-01-01'),line:1,s:received[0].s}
 hit.r[3]=code
 hit.r[8]=hit.r[9]=[]
 const html=DocView24.result(source,[{...hit,...over}],null,authority)
 const title=html.match(/<h3>(.*?)<\/h3>/)[1].replace(/<[^>]+>/g,'')
 return {html,title,link:html.includes('data-doc24="showIssuer"')}
}
"""+checks)

    def test_affirmative_record_without_link_needs_an_issuer(self):
        self.card_js(r"""
for(const state of ['01','04','05']){
 for(const auth of [null,{unknown:true},{indirect:true},{missing:true},{conflict:true},
                    {other:true},{country:true},{reference:true},{several:true},
                    {...issue(),linked:false},{...issue(),s:{stamp:'2026-12-28'}}]){
  const {html,title,link}=render(auth,state)
  assert.equal(title,'Сверьте орган выдачи')
  assert.ok(link)
  assert.ok(html.includes('В файле ЕАЭС — '+Eac24.statuses[state].toLowerCase()))
  assert.ok(html.includes('Изменения за 2026-12-28'))
  assert.ok(html.includes('Статус в России отдельно не подтверждён'))
 }
}
""")
    def test_current_link_does_not_mean_authorisation(self):
        self.card_js(r"""
const {html,title,link}=render(issue())
assert.equal(title,'Изменения ЕАЭС · 2026-12-28')
assert.equal(link,false)
assert.match(html,/В файле ЕАЭС — действует/)
assert.match(html,/Статус в России отдельно не подтверждён/)
for(const orgStatus of ['unavailable','skipped','limited','review']){
 const source={...db,q:{...db.q,orgStatus}}
 assert.equal(render(issue(),'01',{},source).title,'Сверьте орган выдачи')
}
assert.equal(render({...issue(),issues:['Проверьте дату']}).link,true)
""")
    def test_excluded_or_suspended_body_visible_before_record(self):
        self.card_js(r"""
for(const [auth,expect]of [[issue('02'),'Орган исключён из реестра'],
 [issue('02','03'),'Орган исключён из реестра'],[issue('01','02'),'Сверьте ограничения аккредитации'],
 [issue('01','03'),'Сверьте ограничения аккредитации'],[issue('01','04'),'Сверьте ограничения аккредитации'],
 [{...issue(),difference:true},'Даты аккредитации различаются']]){
 const {title,html,link}=render(auth)
 assert.ok(link)
 assert.equal(title,expect)
 assert.ok(html.indexOf(title)<html.indexOf('В файле ЕАЭС — действует'))
 assert.ok(html.includes('Реестр органов на 2026-12-29'))
}
""")
    def test_negative_status_or_unreliable_dates_have_priority(self):
        self.card_js(r"""
for(const state of ['02','03','09']){
 const {title,link}=render(null,state)
 assert.ok(title.startsWith('В файле ЕАЭС — '+Eac24.statuses[state].toLowerCase()))
 assert.equal(link,false)
}
const many=render(issue('02'),'01',{ambiguous:true})
assert.match(many.title,/Несколько записей/)
assert.ok(!many.link)
for(const end of ['','2025-06-05','5051-12-23']){
 const hit=entry(end)
 hit.r[8]=hit.r[9]=[]
 const {title,html}=render(null,'01',hit)
 assert.match(title,/Сверьте даты/)
 assert.ok(!html.split('Статус из выпуска')[0].includes('действует'))
}
""")
