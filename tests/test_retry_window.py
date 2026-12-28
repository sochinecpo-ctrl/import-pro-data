"""Only simulated transports. A fresh request for the failed source cannot be early."""
from unittest.mock import patch
from unittest import TestCase
from types import SimpleNamespace
from itertools import combinations
from libipro import daily, sweep, standby, dailylog
from libipro.core import Refuse
from tests.test_cloud import Work,HEAD,DAY,receipt,sample

class Elapsed(TestCase):
    def setUp(self):
        self.log={k:dict(state='ok',reason='',seen=1)for k in dailylog.STEPS}
    def fail(self,k,*args):
        self.log[k]=dict(state='error',reason='network',seen=0)
        self.log[k].update(dict(args))
    def measure(self,t,clock):
        err=sweep.SourceHold(self.log,t)
        return daily.retry_interval(err,clock=lambda:clock)
    def test_full_gap_if_missing_stamp(self):
        self.fail('gov')
        self.assertEqual(self.measure({},305),3600)
    def test_gap_after_any_other_failure(self):
        self.fail('tariff')
        self.assertEqual(self.measure({'tariff':12},4012),3600)
    def test_mixed_outage(self):
        self.fail('documents')
        self.fail('practice')
        self.assertEqual(self.measure({'documents':23,'practice':45},700),3600)
    def test_after_partial_reply(self):
        self.fail('tax',('seen',1))
        self.assertEqual(self.measure({'tax':2},55),3600)
    def test_bad_data(self):
        self.fail('gov',('reason','format'))
        self.assertEqual(self.measure({'gov':2},55),3600)
    def test_no_wall_clock(self):
        self.fail('tax')
        self.assertEqual(self.measure({'tax':900},899),3600)
    def test_beyond_hour(self):
        self.fail('tax')
        self.assertEqual(self.measure({'tax':23},4829),0)
    def test_generic_exception(self):
        self.assertEqual(daily.retry_interval(Refuse('журнал'),clock=lambda:4000),3600)
    def test_final_response_waits_full_hour(self):
        self.fail('tax')
        self.assertEqual(self.measure({'tax':912.3},912.3),3600)
    def test_last_of_four_replies(self):
        for key in standby.PRIMARY:self.fail(key)
        self.assertEqual(self.measure(dict(zip(standby.PRIMARY,[7,22,44,66])),726),2940)
    def test_one_missing_tick(self):
        self.fail('tax')
        self.fail('documents')
        self.assertEqual(self.measure({'tax':27},950),3600)
    def test_non_numeric(self):
        self.fail('gov')
        for wrong in (False,None,'x',float('nan'),float('inf'),-1,[],{}):
            with self.subTest(wrong=wrong):self.assertEqual(self.measure({'gov':wrong},1800),3600)
    def test_no_early_start_in_any_combination(self):
        for size in range(1,5):
            for keys in combinations(standby.PRIMARY,size):
                self.setUp()
                for k in keys:self.fail(k)
                stamps={k:float(i*50)+.7 for i,k in enumerate(keys,1)}
                for delta in (0,.1,.999,182,1312.4,3599.95,3600,3731.01):
                    now=max(stamps.values())+delta
                    wait=self.measure(stamps,now)
                    self.assertGreaterEqual(wait,0)
                    self.assertLessEqual(wait,3600)
                    self.assertGreaterEqual(now+wait,max(stamps.values())+3600)
                    self.assertLess(wait,max(0,3600-delta)+1.001)

class SourceOrder(Work):
    def test_real_scan_budget_is_concurrent_with_other_readings(self):
        self.stamp()
        job=SimpleNamespace(client=SimpleNamespace(events=[],custom=True),issues={})
        j=dailylog.Journal(self.home,DAY,HEAD,1)
        seen=[]; end={}
        def step(k):
            def take():
                seen.append(k)
                if k in standby.PRIMARY:raise TimeoutError()
                if k=='trade':job.issues[k]='изменение'
                job.client.events.append(receipt(k))
                return 1,sample(k,DAY)
            return take
        with patch.object(sweep,'tick',side_effect=lambda:len(seen)*10):
            failed=sweep.process(j,job,{k:step(k)for k in dailylog.STEPS},elapsed=end)
        self.assertEqual(set(standby.PRIMARY),set(failed))
        self.assertEqual(seen[:4],list(standby.PRIMARY))
        self.assertEqual(seen[4:],[k for k in dailylog.STEPS if k not in standby.PRIMARY])
        self.assertEqual(len(set(seen)),15)
        self.assertEqual(j.body['steps']['trade']['state'],'review')
        self.assertEqual(end,dict(zip(standby.PRIMARY,[10,20,30,40])))
        hold=sweep.SourceHold(j.body['steps'],end)
        self.assertEqual(daily.retry_interval(hold,clock=lambda:1330),2310)
        self.assertEqual(j.seal('error',HEAD)['status'],'error')
    def test_incomplete_plan_does_not_start(self):
        with self.assertRaises(Refuse):sweep.process(None,None,{},elapsed={})

class Countdown(TestCase):
    """A wall clock jump must not make the underlying hour shorter."""
    def play(self,seconds,*,start='2026-12-28T11:59:53+00:00',n=2,total=4):
        import datetime as dt
        logs=[];spans=[]
        def clock():
            return (dt.datetime.fromisoformat(start)+dt.timedelta(seconds=sum(spans))).isoformat()
        with patch('builtins.print',side_effect=lambda row,**kw:logs.append((row,kw.get('flush')))):
            daily.wait_for_retry(seconds,n,total,sleeper=spans.append,clock=clock)
        self.assertTrue(all(flush for _,flush in logs))
        self.assertEqual(sum(spans),seconds)
        self.assertTrue(all(0<k<=600 for k in spans))
        return spans,[row for row,_ in logs]
    def test_full_hour(self):
        delay,logs=self.play(3600)
        self.assertEqual(delay,[600]*6)
        self.assertEqual(len(logs),7)
        self.assertIn('14:59:53 МСК',logs[0])
        self.assertIn('15:59:53 МСК',logs[0])
        self.assertTrue(all('2 из 4' in v for v in logs))
        self.assertIn('50 мин 0 с',logs[1])
        self.assertIn('10 мин 0 с',logs[-2])
        self.assertIn('Начинаем',logs[-1])
    def test_partial_wait(self):
        spans,logs=self.play(2311)
        self.assertEqual(spans,[600,600,600,511])
        self.assertIn('38 мин 31 с',logs[0])
        self.assertIn('8 мин 31 с',logs[-2])
    def test_no_extra_pause(self):
        delay,logs=self.play(0)
        self.assertEqual(delay,[])
        self.assertEqual(len(logs),1)
        self.assertIn('Начинаем',logs[0])
    def test_cross_year(self):
        spans,logs=self.play(1,start='2026-12-31T20:59:59+00:00',n=4)
        self.assertEqual(spans,[1])
        self.assertIn('01.01.2027 00:00:00 МСК',logs[0])
        self.assertIn('4 из 4',logs[-1])
    def test_no_external_payload_in_output(self):
        with self.assertRaises(Refuse):self.play(3600,n='::error::')
    def test_only_valid_durations(self):
        for t in (-1,0.5,True,3601):
            with self.subTest(t=t),self.assertRaises(Refuse):self.play(t)
    def test_worst_case_silence(self):
        for value in (1,25,598,599,600,601,1215,2004,3245,3599):
            with self.subTest(t=value):
                spans,logs=self.play(value,total=2)
                self.assertLessEqual(len(logs),7)
                self.assertTrue(all('2 из 2' in v for v in logs))
    def test_utc_clock_adjustment(self):
        from unittest.mock import Mock
        marks=['2026-12-28T11:59:00+00:00','2026-12-28T12:18:00+00:00',
               '2026-12-28T11:59:10+00:00','2026-12-28T12:29:00+00:00']
        spans=[]
        with patch('builtins.print'):
            daily.wait_for_retry(1800,3,4,sleeper=spans.append,clock=Mock(side_effect=marks))
        self.assertEqual(spans,[600,600,600])
    def test_only_standard_names(self):
        self.assertEqual(tuple(dailylog.TITLES),dailylog.STEPS)
        self.assertEqual(len(set(dailylog.TITLES.values())),15)
        self.assertTrue(all(isinstance(t,str)and '::'not in t and '\n' not in t for t in dailylog.TITLES.values()))

class HeldNotice(Work):
    def setUp(self):
        super().setUp()
        self.stamp()
        self.before={'head':HEAD,'date':'2026-12-21'}
    def show(self,failed,alert=()):
        self.run_checks(failed,alert,start={})
        return dailylog.hold_message(dailylog.last_report(self.home),self.before,dict(self.before))
    def test_one_missing_in_each_position(self):
        for k in dailylog.STEPS:
            with self.subTest(k=k):
                s=self.show([k])
                self.assertIn('14 из 15',s)
                self.assertIn('Расчётная дата не изменена',s)
                self.assertIn('21.12.2026',s)
                self.assertIn(dailylog.TITLES[k],s)
                self.assertIn('нет ответа',s)
                self.assertNotIn('private',s)
                self.assertNotIn('raw terms',s)
    def test_network_and_manual_review(self):
        s=self.show(standby.PRIMARY,['trade'])
        self.assertIn('10 из 15',s)
        self.assertIn('ФТС',s)
        self.assertIn('сверить изменения',s)
        self.assertNotIn('::',s)
    def test_changed_revision_must_not_claim_unchanged(self):
        self.show(['tax'])
        note=dailylog.last_report(self.home)
        for k,v in [('head','f'*64 if HEAD!='f'*64 else '0'*64),('date','2026-12-22')]:
            with self.subTest(k=k),self.assertRaises(Refuse):
                dailylog.hold_message(note,self.before,{**self.before,k:v})
    def test_no_remote_text(self):
        self.show(['tax'])
        note=dailylog.last_report(self.home)
        note['steps']['tax']['reason']='::warning::untrusted'
        with self.assertRaises(Refuse):dailylog.hold_message(note,self.before,self.before)
