"""A new contact, a fresh currency series or a redeployment cannot renew a tariff."""
import datetime as dt
from pathlib import Path
import subprocess
import unittest
from libipro import core, hosted
from tests import test_policy as fixture


class EditionTime(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture.StatusPolicy.setUpClass()
        cls.base = fixture.StatusPolicy.program
        text = (Path(__file__).resolve().parents[1] / 'libipro' / 'pulse.js').read_text('utf-8')
        cls.pulse = text[text.index('function early(now)'):text.index('function paintAge94()')]

    def js(self, source):
        p = subprocess.run(['node','--no-warnings','-'], text=True, input=source,
                           capture_output=True, timeout=15)
        self.assertEqual(0,p.returncode,p.stderr[:750])

    def test_period_from_moscow_midnight(self):
        for year,month,day in [(2026,12,30),(2027,1,1),(2028,2,28),(2028,2,29),(2029,2,28)]:
            start = dt.datetime(year,month,day,tzinfo=core.MSK)
            for seconds,tone in [(-1,'error'),(0,'notice'),(86399,'notice'),
                                 (86400,'warning'),(172799,'warning'),(172800,'error'),(172801,'error')]:
                at = (start+dt.timedelta(seconds=seconds)).astimezone(dt.timezone.utc).isoformat()
                actual, message = hosted.edition_age(start.date().isoformat(),at)
                self.assertEqual(actual,tone)
                self.assertEqual('48' in message, seconds>=172800)
                self.assertEqual('закрыт' in message,seconds>=86400)

    def test_time_must_be_valid(self):
        for day,at in [('2026-02-29','2026-03-02T00:00:00+00:00'),
                       ('2026-03-01',''),('2026-03-01','2026-03-01T00:00:00')]:
            with self.assertRaises(core.Refuse):
                hosted.edition_age(day,at)

    def test_currency_does_not_extend_an_edition(self):
        self.js(self.base + """
assert.equal(Contract98.age(official.date,clock),0)
assert.equal(read().confirmed,true)
for(const [value,age] of [[y,1],['2026-12-27',2],['2026-02-30',null],['2026-12-30',-1]]){
 official.date=value
 assert.equal(Contract98.age(official.date,clock),age)
 assert.equal(read().confirmed,false)
 assert.equal(D.bank(d),null)
 assert.ok(D.guard({date:d,pin27:g}))
 assert.equal(Contract98.amounts(read(),{tax:3,cash:2,net:1}),null)
 if(age===2){
  strict('other')
  strict('expired',{date:value})
 }
 assert.equal(official.date,value)
}
""")

    def test_never_switch_to_a_new_date_on_midnight(self):
        self.js(self.base + """
assert.equal(D.guard({date:d,pin27:g}),'')
for(const [day,age] of [['2026-12-30',1],['2026-12-31',2],['2027-01-01',3]]){
 clock=day
 assert.equal(Contract98.age(official.date,clock),age)
 assert.equal(read({date:day}).confirmed,false)
 assert.ok(D.guard({date:day,pin27:g}))
 assert.equal(read().confirmed,age<2)
 if(age>=2){
  assert.ok(D.guard({date:d,pin27:g}))
  assert.equal(D.bank(d),null)
 }
 assert.equal(official.date,d)
}
""")

    def test_public_report_uses_the_edition_not_the_last_probe(self):
        self.js("""const assert=require('node:assert/strict')
const utcDay=t=>new Date(t+10800000).toISOString().slice(0,10)
const pins={edition:'2026-12-30',day:'2026-12-30',at:'2026-12-30T03:23:20Z',origin:{start:'2026-12-30T03:00:00Z'}}
""" + self.pulse + """
const start=Date.parse('2026-12-29T21:00:00Z')
for(const [n,tone] of [[-1,'alarm'],[20000000,'alarm'],[24000000,'muted'],[86400000,'hold'],[172799999,'hold'],[172800000,'alarm']]){
 const [label,why]=editionAge94(start+n)
 assert.equal(label,tone)
 assert.equal(/48 ч/.test(why),n>=172800000)
}
pins.day='2027-01-01';pins.at='2027-01-01T06:00:00Z'
const late=Date.parse(pins.at)
assert.match(editionAge94(late)[1],/2 дня/)
pins.edition='2026-12-21'
assert.match(editionAge94(late)[1],/11 дней/)
pins.edition='2026-12-11'
assert.match(editionAge94(late)[1],/21 день/)
pins.edition='2026-12-10'
assert.match(editionAge94(late)[1],/22 дня/)
""")

    def test_new_year_explanation_never_confirms_prior_data(self):
        self.js("""const assert=require('node:assert/strict')
const utcDay=t=>new Date(t+10800000).toISOString().slice(0,10)
const pins={edition:'2026-12-31',day:'2027-01-01',at:'2027-01-01T03:23:20Z',
            complete:false,origin:{start:'2027-01-01T03:00:00Z'},
            messages:{year:'новый год',other:'другая дата',missing:'источники'}}
""" + self.pulse + """
const now=Date.parse('2027-01-01T03:24:00Z')
for(const ok of [true,false]){
 const [level,t,action]=current112(now,ok)
 assert.equal(level,'closed')
 assert.equal(action,'другая дата')
 assert.match(editionAge94(now)[1],/новый год/)
 assert.match(editionAge94(now+86400000)[1],/новый год/)
}
pins.edition='2027-01-01'
assert.doesNotMatch(editionAge94(now)[1],/новый год/)
assert.equal(current112(now,false)[2],'источники')
""")

    def test_report_follows_today_even_when_yesterday_passed(self):
        self.js("""const assert=require('node:assert/strict')
const utcDay=t=>new Date(t+10800000).toISOString().slice(0,10)
const pins={edition:'2026-12-31',day:'2026-12-31',at:'2026-12-31T03:23:20Z',
            complete:true,origin:{start:'2026-12-31T03:00:00Z'}}
""" + self.pulse + """
pins.messages={other:"дождитесь обновления",clock:"проверьте часы",missing:"не все источники"}
const midnight=Date.parse('2026-12-31T21:00:00Z')
assert.equal(current112(midnight-1,true)[0],'ok')
assert.equal(current112(midnight-1,false)[0],'attention')
for(const ok of [true,false]){
 const [level,t,action]=current112(midnight,ok)
 assert.equal(level,'closed')
 assert.match(t,/01[.]01[.]2027 закрыт/)
 assert.ok(!t.includes('31.12'))
 assert.match(action,/обновления/)
}
assert.equal(pins.day,'2026-12-31')
assert.equal(pins.edition,'2026-12-31')
""")

    def test_report_never_renews_stale_data_with_fresh_contact(self):
        self.js("""const assert=require('node:assert/strict')
const utcDay=t=>new Date(t+10800000).toISOString().slice(0,10)
const pins={edition:'2026-12-21',day:'2026-12-30',at:'2026-12-30T03:23:20Z',
            complete:false,origin:{start:'2026-12-30T03:00:00Z'}}
""" + self.pulse + """
pins.messages={other:"дождитесь обновления",clock:"проверьте часы",missing:"не все источники"}
const end=Date.parse(pins.at)
for(const h of [0,86400000,172800000]){
 const [level,t,action]=current112(end+h,true)
 assert.equal(level,'closed')
 assert.ok(t.includes(utcDay(end+h).split('-').reverse().join('.')))
 assert.ok(!t.includes('21.12'))
}
pins.complete=true
assert.equal(current112(end,true)[0],'closed')
pins.edition=pins.day; pins.complete=false
assert.equal(current112(end,true)[0],'closed')
pins.complete=true
assert.equal(current112(end-300001,true)[0],'error')
""")

    def test_scan_age_runs_from_start_not_upload_or_repeated_request(self):
        self.js("""const assert=require('node:assert/strict')
const utcDay=t=>new Date(t+10800000).toISOString().slice(0,10)
const pins={edition:'2026-12-21',day:'2026-12-31',scan:'2026-12-31T03:50:59+00:00',
 at:'2026-12-31T06:00:00Z',origin:{start:'2027-01-01T03:11:00Z'}}
""" + self.pulse + """
const limit=Date.parse(pins.scan)+26*60*60*1000
assert.equal(lateScan(limit-1),false)
assert.equal(lateScan(limit),true)
assert.equal(lateScan(limit+1),true)
const old=JSON.stringify(pins)
for(const [k,v] of [['scan',null],['scan','x'],['scan','2026-12-30T00:00:00Z'],
 ['day',null],['at','2026-12-31T03:50:58Z'],['origin',{start:'2027-01-05T03:09:00Z'}]]){
 const tmp=pins[k]
 pins[k]=v
 assert.equal(lateScan(limit+2*86400000),false)
 pins[k]=tmp
}
assert.equal(JSON.stringify(pins),old)
""")
