"""A native picker may use US order even when the page is in Russian."""
import os
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class WrittenDay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        text = (ROOT / 'docs/index.html').read_text('utf-8')
        cls.script = "'use strict'\nconst a=require('node:assert/strict')\n"
        cls.script += text[text.index('function date18('):].split('\n',1)[0] + '\n'
        cls.script += (ROOT / 'libipro/calendar_ui.js').read_text('utf-8') + '\n'
        cls.script += r"""
const fmt=DayRates34.words, show=DayRates34.spell
let created=0
const document={createElement:tag=>{
 a.equal(tag,'span')
 created++
 return {setAttribute(k,s){a.equal(k,'data-date-words');a.equal(s,'')}}
}}
let badge
const title={append:child=>{badge=child}}
const label={querySelector:k=>k==='[data-date-words]'?badge:title}
const face={classList:{contains:k=>k==='shown70'},textContent:''}
const field={labels:[label],validity:{badInput:false},nextElementSibling:face}
function write(day,words,printed){
 field.value=day
 show(field)
 a.equal(field.value,day)
 a.equal(badge?.textContent?.trim()||'',words)
 a.equal(face.textContent,printed)
 if(badge)a.equal(badge.hidden,!words)
}
"""

    def run_node(self, case, zone='Europe/Moscow'):
        subprocess.run(['node','-'], input=self.script+case, check=True, text=True,
                       env=dict(os.environ,TZ=zone), timeout=10)

    def test_west_and_east_do_not_shift_the_date(self):
        for zone in ['Pacific/Honolulu','Europe/Moscow','Asia/Shanghai','Pacific/Kiritimati']:
            with self.subTest(zone=zone):
                self.run_node(r"""
write('2026-03-04','4 марта 2026','04.03.2026')
write('2026-04-03','3 апреля 2026','03.04.2026')
write('2024-02-29','29 февраля 2024','29.02.2024')
write('2027-01-01','1 января 2027','01.01.2027')
a.equal(created,1)
""", zone)

    def test_invalid_date_clears_both_representations(self):
        self.run_node(r"""
write('2026-01-31','31 января 2026','31.01.2026')
for(const d of ['','2026-02-29','2026-04-31','3/4/26','2026-05','null',null,4,{},'<x>'])write(d,'','')
field.validity.badInput=true
write('2026-01-01','','')
field.validity.badInput=false
write('2026-12-21','21 декабря 2026','21.12.2026')
a.equal(created,1)
""")

    def test_label_does_not_depend_on_browser_language(self):
        self.run_node(r"""
a.equal(fmt('2000-01-01'),'1 января 2000')
a.equal(fmt('2099-12-31'),'31 декабря 2099')
a.equal(fmt('2026-12-21T23:00:00Z'),'')
for(const d of ['2026-04-03','2026-03-04']){
 const date=new Date(d+'T00:00:00Z')
 a.equal(fmt(d),new Intl.DateTimeFormat('ru-RU',{year:'numeric',month:'long',day:'numeric',timeZone:'UTC'}).format(date).replace(/\s*г\.$/,''))
}
""")

    def test_native_input_and_accessibility_are_preserved(self):
        self.run_node(r"""
const node='<input type="date" id="example" aria-describedby="explanation">'
const out=DayRates34.control(node)
a.equal(out.split(node).length,2)
a.equal(out.split('aria-hidden="true"').length,2)
a(out.indexOf('aria-hidden=')>out.indexOf(node))
show({value:'2026-01-01',labels:[]})
a.equal(created,0)
""")

    def test_repeated_input_does_not_rewrite_the_picker(self):
        self.run_node(r"""
write('2026-03-04','4 марта 2026','04.03.2026')
Object.freeze(face)
Object.defineProperty(badge,'textContent',{writable:false})
Object.freeze(field)
show(field)
show(field)
a.equal(created,1)
""")

    def test_high_contrast_and_no_focus_keep_a_native_fallback(self):
        s=(ROOT / 'libipro/calendar.css').read_text('utf-8')
        self.assertIn('@media screen and (forced-colors:none)',s)
        root='.frame70:not(:focus-within):has(>.shown70:not(:empty))'
        self.assertIn(root+'>input{',s)
        self.assertIn(root+'>.shown70{',s)
        self.assertNotIn('input:focus{color:transparent',s)
