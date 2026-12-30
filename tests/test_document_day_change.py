"""Exercise the shipped document panels and the date boundary with synthetic data only."""
import subprocess
import unittest
from libipro.core import ROOT


class DocumentDayChange(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        src = ROOT / 'libipro'
        valid = next(line for line in (src / 'trois_ui.js').read_text('utf-8').splitlines()
                     if line.strip().startswith('const validDay='))
        code = (src / 'documents_ui.js').read_text('utf-8')
        day_hook = code[code.index('    const rollover55='):code.index('    function redraw55(')]
        cls.setup = "'use strict'\n" + valid + r"""
let now='2026-12-30'
const today=()=>now,ent=String,dateLabel=d=>d,nfmt=String
const Marks23={validDay,nfmt,linkOut:(url,label)=>url+" "+label,conflict:()=>false}
const assert=require('node:assert/strict')
const dialog={open:true}
""" + day_hook + '\n'.join((src / ('documents_'+file+'.js')).read_text('utf-8')
                          for file in ('data', 'watch', 'view')) + r"""
const entry=()=>({until:'2027-01-01',informed:'2026-12-30',issued:'2026-12-01',rf:'unknown',rfDay:'',log:[]})
const db={q:{target:now},received:Array.from({length:7},(_,i)=>({s:{stamp:Eac24.shifted(now,-i),count:i+1}})),
          fail:[],held:false,total:7,complete:7}
"""

    def verify(self, script):
        run = subprocess.run(['node','--no-warnings','-'], input=self.setup + '\n' + script,
                             text=True, capture_output=True, encoding='utf-8', timeout=12)
        self.assertEqual(run.returncode, 0, run.stderr[:740])

    def test_open_panel_once_per_day_and_never_after_close(self):
        self.verify(r"""
const el={isConnected:true},seen=[]
const roll=()=>rollover55.get(el)()
onDay55(el,day=>seen.push(day))
roll()
now='2026-12-31';roll();roll()
now='2027-01-01';roll()
now='2026-12-30';roll()
el.isConnected=false;now='2027-01-02';roll()
el.isConnected=true;dialog.open=false;roll()
assert.deepEqual(seen,['2026-12-31','2027-01-01','2026-12-30'])
""")

    def test_reminder_and_history_change_together_without_an_edit(self):
        self.verify(r"""
const data=entry(),before=JSON.stringify(data)
for(const [day,left,s]of [['2026-12-01',31,'Срок до 2027-01-01'],['2026-12-02',30,'До окончания 30 дн.'],
 ['2026-12-30',2,'До окончания 2 дн.'],['2026-12-31',1,'Срок истекает завтра'],
 ['2027-01-01',0,'Срок истекает сегодня'],['2027-01-02',-1,'Срок прошёл']]){
 now=day
 const due=Watch24.due(data)
 assert.equal(due.days,left)
 assert.equal(due.notice,left<=30)
 assert.equal(due.title,s)
 assert.ok(DocView24.memory(data).includes(s))
 assert.equal(JSON.stringify(data),before)
}
""")

    def test_cannot_use_future_publication_or_future_manual_note(self):
        self.verify(r"""
const d=entry()
d.issued='2026-12-31'
d.rf='paused'
d.rfDay='2026-12-31'
d.log.push({via:'eu',day:'2026-12-31',state:'02',since:'',to:'',end:'2026-12-31'})
const a=Watch24.due(d)
assert.equal(a.date,'2027-01-01')
assert.ok(a.reason.includes('будущим')&&a.reason.includes('дату и результат')&&a.reason.includes('выдачи'))
assert.ok(!a.reason.includes('приостановлен'))
now='2026-12-31'
const b=Watch24.due(d)
assert.equal(b.date,'2026-12-31')
assert.ok(!b.reason.includes('будущим')&&b.reason.includes('приостановлен')&&b.reason.includes('различаются'))
""")

    def test_coverage_does_not_advance_a_publication_overnight(self):
        self.verify(r"""
const first=DocView24.coverage(db)
assert.ok(!first.includes('Последние данные за'))
now='2026-12-31'
assert.ok(DocView24.coverage(db).includes('Последние данные за 2026-12-29'))
now='2026-12-29'
assert.ok(DocView24.coverage(db).includes('позже сегодняшней'))
assert.equal(db.q.target,'2026-12-30')
""")

    def test_manual_rf_path_does_not_depend_on_a_number_or_a_live_feed(self):
        self.verify(r"""
const url='https://pub.fsa.gov.ru/reaec/conformityDoc'
for(const type of [null,'05','10','15','20']){
 const links=DocView24.links(type)
 assert.equal(links.split(url).length,2)
 assert.ok(links.includes('Ограничения в РФ'))
 if(type)assert.equal(links.includes('Сертификаты РФ'),['05','15'].includes(type))
 if(type)assert.equal(links.includes('Декларации РФ'),['10','20'].includes(type))
}
const offline=DocView24.result(null,[])
assert.ok(offline.includes(url)&&offline.includes('Не проверено'))
""")
