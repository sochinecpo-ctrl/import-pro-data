"""The independent duty lookup may not quote a sum outside its verified day."""
import subprocess
from unittest import TestCase

from libipro import sitebadge as sb
from libipro.core import ROOT


class DayCheck(TestCase):
    @classmethod
    def setUpClass(cls):
        body = sb.display_units((ROOT / 'docs/index.html').read_bytes()).decode()
        block = body[body.index('function stopDay57('):body.index('async function controlFeed27(')]
        cls.block = block
        cls.script = r"""
const assert=require('node:assert/strict'), D='2026-12-21'
const official={date:D},date18=x=>typeof x==='string'&&/^\d{4}-\d\d-\d\d$/.test(x)
let now='2026-12-30',integrity17='проверен',validBank='2026-12-19',hold='',conflict='',edit='',docDisplay27
const today=()=>now,dateLabel=x=>x,DayRates34={reason:()=>hold,bank:()=>validBank&&{effective:validBank}}
const Editions27={block:()=>edit},document={addEventListener:()=>{}},dialog={open:true}
const Feed27={on(){},active:()=>D,currentDB:()=>db,dates:()=>[],findRate:()=>({value:'10%'})}
const code='4408393002',db={asOf:D,items:{[code]:{}},documents:{},measures:{}}
const out={innerHTML:'',replaceChildren(){this.innerHTML=''}}
const fields={dayCode27:{value:code},dayPlace27:{value:'Китай'},dayDate27:{value:D},
 dayMoney27:{value:'1 000 000,00'},dayOut27:out,problem:{}}
const $=()=>true,$d=k=>fields[k],Display271={view:x=>x},valid=()=>true,item=()=>({})
const candidates6=()=>[],matchingHigh8=()=>[],feeHold39=()=>'',annexIssue13=()=>conflict
const Price41={warning:()=>''},note58=m=>m,b58=k=>k,ent=x=>x,tiny58=x=>x
const fail58=reason=>{out.innerHTML=reason},docRef27=()=>'',fmt58=x=>x,base=()=>({})
let reads=0
const tariff=()=>{reads++;return '10%'},parseDutyText=()=>({mode:'percent',percent:10})
const money=x=>x+' ₽',noteLedger=(x,y)=>x+y,M=x=>x,dec=x=>({mul:y=>({div:z=>Number(x)*y/z})})
function denied(){
 const n=reads
 checkDay27()
 assert.ok(out.innerHTML)
 assert.doesNotMatch(out.innerHTML,/₽|10%|singleDay27/)
 assert.equal(reads,n)
}
""" + block

    def run_js(self, case):
        subprocess.run(['node','-'], input=self.script + '\n' + case, check=True,
                       text=True, timeout=15)

    def test_history_period_cannot_be_used_as_a_verified_day(self):
        self.run_js("""
for(const date of ['2026-12-20','2026-12-30','2027-01-01','2027-09-30']){
 fields.dayDate27.value=date
 denied()
}
""")

    def test_blocked_or_inconsistent_releases(self):
        self.run_js("""
conflict='Ставка спорная';denied();conflict=''
hold='Нет курса';denied();hold=''
edit='Проверка не закончена';denied();edit=''
validBank=null;denied();validBank='2026-12-22';denied()
validBank='2026-12-19';integrity17='ошибка';denied();integrity17='проверен'
db.asOf='2026-12-20';denied();db.asOf=D
now='2026-12-20';denied()
""")

    def test_explicit_amount_is_dated_and_edits_must_match(self):
        self.run_js("""
checkDay27()
assert.match(out.innerHTML,/100000 ₽/)
assert.match(out.innerHTML,/Архив · 2026-12-21/)
assert.match(out.innerHTML,/Курс ЦБ от 2026-12-19/)
assert.ok(sameDay57(docDisplay27))
for(const k of ['dayPlace27','dayDate27','dayMoney27','dayCode27']){
 const orig=fields[k].value;fields[k].value+='0'
 assert.equal(sameDay57(docDisplay27),false)
 fields[k].value=orig
}
""")

    def test_rollover_and_source_failure_clear_previous_money(self):
        self.run_js("""
now=D
checkDay27();assert.match(out.innerHTML,/100000 ₽/)
now='2026-12-22';clearDay57()
assert.equal(docDisplay27,'')
assert.doesNotMatch(out.innerHTML,/₽|singleDay27/)
checkDay27();assert.match(out.innerHTML,/100000 ₽/)
edit='Недоступно';clearDay57()
assert.doesNotMatch(out.innerHTML,/₽|singleDay27/)
""")

    def test_no_default_to_embedded_date_or_future_projection(self):
        self.assertIn("cv='',dt=today()", self.block)
        self.assertNotIn('Прогноз', self.block)
        self.assertNotIn("dt=official.date", self.block)
        self.assertLess(self.block.index('const closed57='), self.block.index('const duty='))
