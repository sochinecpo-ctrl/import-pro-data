"""Names in the two-option comparison must not expose an unchecked amount."""
import subprocess
import unittest

from libipro.annex13_ui import DISPLAY


class ComparisonLabels(unittest.TestCase):
    def test_dates_in_both_positions_and_after_refresh(self):
        text, = [v for _, v in DISPLAY if 'function variantLabel76(' in v]
        head = text.split('function compareTables58(')[0]
        guard = text.split('function compareTables58(')[1]
        script = """
const assert=require('node:assert/strict')
const today=()=>'2026-12-30', dateLabel=v=>v.split('-').reverse().join('.')
const date18=v=>/^2026-12-\\d\\d$/.test(v), pastHold13=v=>v?.held?'Нужна проверка':''
const note58=t=>t, ent=t=>t
""" + head + 'function compare(' + guard + '\n return "permitted"}\n' + """
const a={base:'2026-12-21',asOf27:'2026-12-21',title:'21.12.2026 · тест'}
const b={base:'2026-12-20',asOf27:'2026-12-20',title:'Сумма 713543,66',held:true,history:{net:713543.66}}
assert.equal(variantLabel76(a,0),'1 · 21.12.2026 · тест')
assert.equal(variantLabel76(b,1),'2 · 20.12.2026 · Закрыт')
assert.match(compare(a,b),/^Вариант Б на 20\\.12\\.2026\\. Итог закрыт\\./)
assert.match(compare(b,a),/^Вариант А на 20\\.12\\.2026\\. Итог закрыт\\./)
assert.equal(compare(a,a),'permitted')
for(const change of [{asOf27:a.base},{base:null},{awaitingDate35:true},{base:'2026-12-31',asOf27:'2026-12-31'}]){
 const item={...b,...change}
 assert.equal(variantLabel76(item,0),'1 · Уточните дату · Закрыт')
 assert.doesNotMatch(compare(item,a),/2026|713543/)
}
"""
        subprocess.run(['node', '-e', script], check=True, timeout=15)

    def test_refresh_uses_identical_label_and_no_amount(self):
        replacements = [v for _, v in DISPLAY]
        self.assertEqual(1, sum('[x.id,variantLabel76(x,i)]' in v for v in replacements))
        self.assertEqual(1, sum('const text=variantLabel76(x,i)' in v for v in replacements))
