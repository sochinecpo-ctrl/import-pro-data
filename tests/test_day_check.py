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
const $=k=>k==='dayDesk27'?(fields.desk||true):k==='dayCode2758'?fields.dayCode27:null,$d=k=>fields[k],Display271={view:x=>x},valid=()=>true,item=()=>({})
let effective='10%'
const extra=[],candidates6=()=>extra,matchingHigh8=()=>[],feeHold39=()=>'',annexIssue13=()=>conflict
const Price41={warning:()=>''},note58=m=>m,b58=k=>k,ent=x=>x,tiny58=x=>x
const fail58=reason=>{out.innerHTML=reason},docRef27=()=>'',fmt58=x=>x,base=()=>({})
let reads=0
const tariff=()=>{reads++;return effective},parseDutyText=()=>({mode:'percent',percent:10})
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


    def test_conditional_rate_is_only_in_closed_source_details(self):
        self.run_js(r"""
const checkSource=(rate)=>{
 checkDay27()
 const h=out.innerHTML
 const match=h.match(/<details><summary>Ставка и источник<\/summary>(.*?)<\/details>/s)
 assert.ok(match)
 assert.ok(match[1].includes('По таблице ЕЭК'+rate))
 assert.match(match[1],/Условия применения не подтверждены/)
 assert.doesNotMatch(h.replace(match[0],''),/%|₽/)
 assert.match(h,/singleDay27/)
}
db.items[code].checks=['5']
checkSource('10%')
effective='0%'
Feed27.findRate=()=>({value:'0%'})
checkSource('0%')
delete db.items[code].checks
effective='10%'
checkSource('0%')
assert.match(out.innerHTML,/Ставка отличается/)
Feed27.findRate=()=>({value:'10%'})
extra.push(['582'])
checkSource('10%')
extra.length=0
db.measures={'measure':{kind:'trade-defense',applicable:true,codes:[code],origin:['Китай']}}
Feed27.match=Feed27.inside=()=>true
checkSource('10%')
delete db.measures.measure
checkDay27()
assert.match(out.innerHTML,/100000 ₽/)
assert.doesNotMatch(out.innerHTML,/Условия применения не подтверждены/)
""")

    def test_no_default_to_embedded_date_or_future_projection(self):
        self.assertIn("cv='',dt=today()", self.block)
        self.assertNotIn('Прогноз', self.block)
        self.assertNotIn("dt=official.date", self.block)
        self.assertLess(self.block.index('const closed57='), self.block.index('const duty='))

    def test_alert_stays_with_field_and_clears_on_edit(self):
        self.run_js(r"""
const desk=fields.desk={contains:obj=>obj===fields.dayCode27}, group={
 hasAttribute:()=>true,append:b=>assert.equal(b,fields.problem),
 scrollIntoView:o=>assert.equal(o.block,'center')
}
const input=fields.dayCode27,err=fields.problem
Object.assign(err,{id:'problem58',hidden:true,dataset:{}})
const aria={'aria-describedby':'old-help'}
Object.assign(input,{id:'dayCode2758',closest:()=>({parentElement:group}),
 getAttribute:k=>aria[k],setAttribute:(k,v)=>aria[k]=v,
 removeAttribute:k=>delete aria[k],focus:o=>assert.equal(o.preventScroll,true)})
assert.equal(showDayNotice62(err,input,'Проверьте код'),true)
assert.equal(aria['aria-describedby'],'old-help problem58')
assert.equal(err.hidden,false)
assert.equal(err.textContent,'Проверьте код')
clearDayNotice62()
assert.equal(err.hidden,true)
assert.equal(err.textContent,'')
assert.equal(aria['aria-describedby'],'old-help')
assert.equal(showDayNotice62(err,fields.dayPlace27,'Other'),false)
delete aria['aria-describedby']
assert.equal(showDayNotice62(err,input,'Проверьте код'),true)
clearDayNotice62()
assert.equal('aria-describedby' in aria,false)
""")

    def test_input_clears_the_notice_before_new_validation(self):
        self.assertIn("const clear=()=>{\n     clearDayNotice62()\n     syncDate()", self.block)
        self.assertIn("listen($('dayDesk27'),'input',clear)", self.block)
        self.assertIn("listen($('dayDesk27'),'change',clear)", self.block)
