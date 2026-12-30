"""The FX effective day is distinct from the requested day. Never infer it."""
import subprocess
import unittest
from libipro import sitebadge as sb
from libipro.core import ROOT


class ExportAndInvoice(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        page = (ROOT / 'docs/index.html').read_bytes()
        html = sb.display_units(sb.local_day(page)).decode()
        cls.html = html
        cls.script = r"""
'use strict'
const assert=require('node:assert/strict')
const d='2026-12-21', eff='2026-12-19', official={date:d}, today=()=> '2026-12-30'
const date18=v=>typeof v==='string' && /^\d{4}-\d\d-\d\d$/.test(v)
const dateLabel=x=>x.split('-').reverse().join('.')
const s={date:d,rateDate:d,rates:{CNY:{cb:12.3702,pay:14,buy:15}}}
let row={date:d,effective:eff,CNY:12.3702}, reason=''
const DayRates34={guard:()=>reason,bank:()=>row}
const num18=()=>null
""" + html[html.index('function bankDate45('):html.index('function paymentDates45(')] + \
            html[html.index('function invNumber18('):html.index('const invCol18=')]

    def js(self, case):
        run = subprocess.run(['node', '--no-warnings', '-'], input=self.script + case,
                             capture_output=True, text=True, timeout=12)
        self.assertEqual(run.returncode, 0, run.stderr)

    def test_both_rate_sheets_show_separate_days(self):
        self.assertEqual(self.html.count("'Дата ДТ','Курс ЦБ с'],Object.entries(S.rates)"), 1)
        self.assertEqual(self.html.count("'Использование','Курс ЦБ с']"), 1)
        self.assertNotIn("v.pay,S.rateDate||'Вручную'", self.html)
        self.js(r"""
assert.equal(bankDate45(s,'CNY'),eff)
assert.equal(bankDate45(s,'CNY',dateLabel),'19.12.2026')
assert.equal(s.date,'2026-12-21')
assert.equal(s.rates.CNY.pay,14)
row.effective=d
assert.equal(bankDate45(s,'CNY',dateLabel),'21.12.2026')
""")

    def test_invalid_or_stale_bank_day_is_not_invented(self):
        self.js(r"""
for(const patch of [{effective:'2026-12-22'},{effective:null},{date:eff},{CNY:12}]){
 const save=row
 row={...row,...patch}
 assert.equal(bankDate45(s,'CNY',dateLabel),'')
 row=save
}
assert.equal(bankDate45({...s,rateDate:eff},'CNY'),'')
assert.equal(bankDate45({...s,date:eff},'CNY'),'')
assert.equal(bankDate45(s,'RUB'),'')
assert.equal(bankDate45(s,'USD'),'')
reason='pending'
assert.equal(bankDate45(s,'CNY'),'')
reason=''
row=null
assert.equal(bankDate45(s,'CNY'),'')
""")

    def test_manual_or_empty_quote_has_no_official_date(self):
        self.js(r"""
for(const v of [0,null,'',undefined,'12.3702',14,NaN,Infinity]){
 s.rates.CNY.cb=v
 assert.equal(bankDate45(s,'CNY',dateLabel),'')
}
assert.equal(s.rates.CNY.buy,15)
""")

    def test_blank_cells_request_the_missing_value(self):
        self.js(r"""
for (const blank of [undefined,null,'',' \t','\u00a0']){
 for(const [column,n,label,help] of [
  ['D',0,'количество в штуках','целое количество штук'],
  ['E',8,'цена за единицу','цену за единицу'],
  ['F',2,'сумма строки','сумму за всю строку'],
  ['I',6,'нетто за строку, кг','вес всей строки в кг'],
  ['J',6,'брутто за строку, кг','вес всей строки в кг']]){
  const prefix='Строка 103, '+column+' ('+label+') —'
  assert.throws(()=>invNumber18(blank,n,prefix),
    e=>e.message.startsWith(prefix+' ячейка пустая.')&&e.message.includes(help))
 }
}
""")

    def test_blank_zero_and_bad_precision_stay_distinct(self):
        self.js(r"""
const label='(нетто за строку, кг)'
for(const v of ['0','0.0','0,000',0])assert.throws(()=>invNumber18(v,6,label),/больше нуля/)
assert.throws(()=>invNumber18('0,01234567',6,label),/Не более 6 знаков/)
assert.throws(()=>invNumber18('',6,label,true),/проверьте число/)
""")
