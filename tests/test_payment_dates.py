"""Exercise the actual footer and exchange code without invoices or a network."""
import subprocess
from unittest import TestCase
from libipro import sitebadge as sb
from libipro.core import ROOT


class PaymentDates(TestCase):
    @classmethod
    def setUpClass(cls):
        source=(ROOT/'docs/index.html').read_bytes()
        body=sb.local_day(source).decode()
        begin=body.index('function paymentDates45(')
        cls.view=sb.display_units(source).decode()
        cls.script=body[begin:body.index('function preparePrint29()',begin)] + r"""
const assert=require('node:assert/strict')
const official={date:'2026-12-21'}
let clock='2026-12-30',eff='2026-12-19',failed=''
const today=()=>clock
function date18(d){return /^\d{4}-\d{2}-\d{2}$/.test(d)&&!isNaN(Date.parse(d))&&new Date(d).toISOString().slice(0,10)===d}
const fmtDate8=d=>d.split('-').reverse().join('.')
const DayRates34={bank:d=>d===official.date&&eff?{effective:eff}:null,guard:()=>failed}
const s={date:official.date}
const result=(q=s,example=false)=>paymentDates45(q,example)
const closed=q=>assert.throws(()=>result(q),/Выгрузка итогов недоступна/)
"""

    def js(self, code):
        subprocess.run(['node','-'],input=self.script+code,text=True,capture_output=True,check=True)

    def test_weekend_rate_has_own_date(self):
        self.js("""
const r=result()
assert.equal(r.rate,'Курс ЦБ с 19.12.2026')
assert.match(r.text,/Архивный расчёт/)
assert.match(r.full,/Расчёт справочный, окончательное решение за декларантом/)
assert.equal(r.dates,'Дата ДТ 21.12.2026 · База 21.12.2026 · Курс ЦБ с 19.12.2026')
assert.match(result(s,true).text,/Учебный пример по архивной базе/)
""")

    def test_archive_across_midnight(self):
        self.js("""
clock=s.date
assert.doesNotMatch(result().text,/архив|учебный/i)
assert.match(result(s,true).text,/Учебный пример/)
clock='2026-12-22'
assert.match(result().text,/Архивный/)
""")

    def test_invalid_base_and_day_are_rejected(self):
        self.js("""
for(const date of [null,0,'','2026-02-29','2026-12-20','2026-12-30','2027-01-01'])closed({date})
clock='2026-12-20';closed(s)
""")

    def test_bank_missing_or_conflict_is_rejected(self):
        self.js("""
for(eff of [null,'','2026-02-29','2026-12-22','x'])closed(s)
eff=s.date;assert.equal(result().rate,'Курс ЦБ с 21.12.2026')
failed='rate changed';closed(s)
""")

    def test_csv_xml_notice_and_no_new_field_in_rows(self):
        src=self.view
        self.assertIn("add(root,'notice',data.notice)",src)
        self.assertIn("'Да':'Нет',version,data.notice]",src)
        self.assertIn("const notice=usage+' '+stamp.dates+'. '+stamp.text",src)
        self.assertIn("const stamp=paymentDates45(q,attr.example==='true')",src)

    def test_links_follow_actual_font_metrics(self):
        text=self.view
        i=text.index('    const references45=')
        # The edition now lives in the document properties and the human-readable footer.
        stop=text.index('    if(brief)return await doc.save(',i)
        js=text[i:stop]
        self.assertNotIn("put('SHA-256 редакции",text)
        self.assertIn("doc.setSubject('Импорт PRO · редакция '+Feed27.active())",text)
        self.assertIn("if(Chain99.release())put(Chain99.release(),R,819",text)
        self.assertIn("put(stamp45.dates+",text)
        self.assertIn("stamp45.disclaimer:stamp45.text",text)
        self.js(r"""
function layout(widths){
 const L=35,R=560.28,strong={},seen=[]
 const measure=(s,n,f)=>{assert.equal(f,strong);assert.equal(n,9);return widths.shift()}
 const feeDoc23=()=>1,vatFNS23=2
 official.sources={ad:{url:3}};official.nt19={index:4}
 const linkAt=(url,text,x,y)=>{assert.equal(y,749);seen.push([url,x])}
""" + js + r"""
 return seen
}
for(const widths of [[106.533,47.781,66.366,83],[140,110,86,92]]){
 const r=layout([...widths])
 assert.deepEqual(r.map(v=>v[0]),[1,2,3,4])
 assert.equal(r[0][1],35)
 for(let i=1;i<4;i++)assert.ok(r[i][1]-r[i-1][1]-widths[i-1]>=12)
 assert.ok(Math.abs(r[3][1]+widths[3]-560.28)<0.01)
}
assert.throws(()=>layout([140,160,150,100]),/не помещаются/)
""")
