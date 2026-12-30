"""Moscow-day rollover and skew on a device. No network or browser credentials."""
import subprocess
import unittest
from pathlib import Path
from tests import test_current_day as fixture


class ReceiptTime(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture.CurrentDay.setUpClass()
        cls.root = Path(__file__).resolve().parents[1] / 'libipro'

    def js(self, body):
        p = subprocess.run(['node', '--no-warnings', '-'], text=True,
                           capture_output=True, input=body, timeout=15)
        self.assertEqual(0, p.returncode, p.stderr[:900])

    def test_clock_after_receipt(self):
        self.js(fixture.CurrentDay.script + """
Date.now=()=>Date.parse(at)
assert.equal(D.todayReady36(),true)
Date.now=()=>Date.parse(at)+3600000
assert.equal(D.todayReady36(),true)
""")

    def test_skew_at_the_millisecond(self):
        self.js(fixture.CurrentDay.script + """
Date.now=()=>Date.parse(at)-300001
assert.equal(D.ready36(m,d),false)
assert.equal(D.todayReady36(),false)
assert.match(D.status36(),/время устройства/)
assert.ok(D.guard({date:d}))
Date.now=()=>Date.parse(at)-300000
assert.equal(D.ready36(m,d),true)
assert.equal(D.todayReady36(),true)
""")

    def test_same_day_badge_authority(self):
        self.js(fixture.CurrentDay.script + """
doc.dataset.iprEdition='clock'
assert.match(D.status36(),/Проверьте дату и время/)
assert.equal(D.todayReady36(),false)
assert.ok(D.guard({date:d}))
doc.dataset.iprEdition='mismatch'
assert.match(D.status36(),/Обновите страницу/)
""")

    def test_status_uses_end_not_just_workflow_start(self):
        s = (self.root/'pulse.js').read_text('utf-8')
        limits = s[s.index('function early(now)'):s.index('const check=async')]
        self.js("""const assert=require('node:assert/strict')
const utcDay=t=>new Date(t+10800000).toISOString().slice(0,10)
const pins={day:'2026-12-29',edition:'2026-12-21',at:'2026-12-29T08:07:35Z',
            origin:{start:'2026-12-29T04:57:12Z'}}
""" + limits + """
const end=Date.parse(pins.at)
assert.equal(early(end-300001),true)
assert.equal(early(end-300000),false)
assert.equal(early(end+86400000),false)
pins.at=null
assert.equal(early(end),true)
pins.day=null
assert.equal(early(end),false)
""")

    def test_clock_changes_during_pending_manifest_read(self):
        s = (self.root/'sitebadge.js').read_text('utf-8')
        block = s[s.index(' function checkClock(){'):s.index(' async function check(quiet')]
        self.js("""const assert=require('node:assert/strict')
let busy=true, state='valid', ticks=0, document={hidden:false}
const clockStatus=()=>ticks++
""" + block + """
checkClock();assert.equal(ticks,1)
document.hidden=true;checkClock();assert.equal(ticks,1)
document.hidden=false;state='mismatch';checkClock();assert.equal(ticks,1)
state='offline';checkClock();assert.equal(ticks,1)
state='valid';busy=false;checkClock();assert.equal(ticks,2)
""")

    def test_edition_guard_and_failure_precedence(self):
        s = (self.root/'sitebadge.js').read_text('utf-8')
        fragment = s[s.index(' function current(){'):s.index(' // Catalogue choices')]
        self.js("""const assert=require('node:assert/strict')
const receipt={day:'2026-12-29',date:'2026-12-21',at:'2026-12-29T08:07:35Z'}
const end=Date.parse(receipt.at)
let state='valid',t=end,day=receipt.day
Date.now=()=>t
const nowDay=()=>day
""" + fragment + """
assert.equal(current(),'valid')
t-=300001
assert.equal(current(),'clock')
for(state of ['offline','mismatch','loading'])assert.equal(current(),state)
state='valid';t++;assert.equal(current(),'valid')
day='2026-12-28';assert.equal(current(),'clock')
day='2026-12-29';receipt.at='broken';assert.equal(current(),'clock')
receipt.day=null;receipt.at=null;assert.equal(current(),'valid')
""")
