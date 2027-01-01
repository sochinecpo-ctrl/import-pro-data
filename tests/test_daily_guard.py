"""Offline examples of scheduled, delayed and missed work. Never create a workflow run."""
import copy
import datetime as dt
import unittest
from unittest.mock import patch
from libipro import daily_guard as dg, dailylog
from libipro.core import ROOT, digest, read, raw, sha
from tests.test_hosted import Case, DAY, V1

NOW=dt.datetime.fromisoformat(DAY+'T09:17:00+00:00')
TASK=dict(path=dg.PATH,id=5,state='active')


def event(n=123,at=None,kind='schedule',state='completed',result='failure',**kw):
    when=(at or NOW.replace(hour=3)).isoformat().replace('+00:00','Z')
    repo=dict(full_name=dg.REPO)
    return {**dict(id=n,created_at=when,run_started_at=when,run_attempt=1,event=kind,status=state,
                  conclusion=result,head_branch='main',head_sha='1'*40,workflow_id=5,
                  path=dg.PATH,head_repository=repo,repository=repo),**kw}


def plan(rows,now=NOW,scheduled=True,journal=None,log=None,manifest=None,get=None,task=TASK,count=None):
    page=dict(total_count=len(rows) if count is None else count,workflow_runs=rows)
    def unexpected(key):
        raise AssertionError('Unexpected request '+key)
    return dg.assess(task,page,journal or [],log,manifest,now,get or unexpected,scheduled=scheduled)


class Timer(unittest.TestCase):
    def test_failure_can_request_one_new_update(self):
        for state in ('failure','timed_out'):
            r=plan([event(result=state)])
            self.assertTrue(r.alert and r.recover)
            self.assertEqual(r.latest,123)

    def test_do_not_dispatch_from_manual_inspection(self):
        self.assertFalse(plan([event()],scheduled=False).recover)

    def test_missing_at_26_hours(self):
        for delta,expected in ((-1,False),(0,True),(1,True)):
            r=plan([event(at=NOW-dg.LIMIT-dt.timedelta(seconds=delta),result='success')])
            self.assertTrue(r.alert)
            self.assertEqual(r.recover,expected)

    def test_no_recent_work_if_timer_missing(self):
        r=plan([event(at=NOW-dt.timedelta(days=2),kind='workflow_dispatch')])
        self.assertTrue(r.alert and r.recover)
        self.assertFalse(plan([]).recover)

    def test_an_earlier_manual_run_or_a_retry_stops_duplicates(self):
        for row in (event(124,kind='workflow_dispatch',at=NOW.replace(hour=8)),
                    event(124,kind='workflow_dispatch',at=NOW.replace(hour=1)),
                    event(124,kind='workflow_dispatch',at=NOW.replace(hour=22)-dt.timedelta(days=1)),
                    event(124,run_attempt=2,at=NOW.replace(hour=5))):
            for seq in ([row,event()],[event(),row]):
                self.assertFalse(plan(seq).recover)
        old=event(119,at=NOW-dt.timedelta(days=2),run_attempt=2,
                  run_started_at=NOW.isoformat().replace('+00:00','Z'))
        self.assertFalse(plan([old,event()]).recover)

    def test_never_restart_cancelled_or_rejected_job(self):
        for state in ('cancelled','action_required','skipped','neutral','stale'):
            r=plan([event(result=state)])
            self.assertTrue(r.alert)
            self.assertFalse(r.recover)

    def test_different_timezones_and_midnight(self):
        for hour in range(24):
            when=NOW.replace(hour=hour)
            later=when.astimezone(dt.timezone(dt.timedelta(hours=10)))
            r=plan([event(at=when-dt.timedelta(minutes=8))],now=later)
            self.assertEqual(r.recover,6<=hour<13)

    def test_more_than_six_hours_and_fifteen_minutes(self):
        for delta,alarm in ((-1,False),(0,True),(1,True)):
            r=plan([event(at=NOW-dg.RUN_LIMIT-dt.timedelta(seconds=delta),state='in_progress',result=None)])
            self.assertEqual(r.alert,alarm)
            self.assertFalse(r.recover)

    def test_running_jobs_in_any_position(self):
        for state in ('queued','requested','waiting','pending','in_progress'):
            r=plan([event(),event(119,state=state,result=None,at=NOW-dt.timedelta(hours=4))])
            self.assertFalse(r.recover)

    def test_corrupt_history_cannot_release_a_job(self):
        for k,v in dict(id=True,workflow_id=80,path='wrong',head_branch='draft',event='pull_request',
                        head_repository={'full_name':'another/fork'},created_at='2026-12-27',
                        run_attempt=0,status='unknown',head_sha='not-revision',conclusion=None).items():
            with self.subTest(k=k),self.assertRaises(ValueError):
                plan([{**event(),k:v}])
        for rows,count in (([event()],100),([event(),event()],2),([event(at=NOW+dt.timedelta(minutes=1))],1)):
            with self.assertRaises(ValueError):plan(rows,count=count)
        with self.assertRaises(ValueError):plan([event()],task={**TASK,'state':'disabled_manually'})

    def test_no_implicit_post_or_cross_repo(self):
        with self.assertRaises(ValueError):dg.public('data/pending.json')
        src=(ROOT/'ci/daily-guard.yml.example').read_text()
        for item in ('workflow_run:', 'issues: write', 'pull_request:', 'contents: write','self-hosted','TELEGRAM','secrets.'):
            self.assertNotIn(item,src)
        for item in ("github.event_name == 'schedule'","needs.inspect.outputs.retry == 'yes'",
                     "github.event.repository.private == false","!github.event.repository.fork",
                     "github.ref == 'refs/heads/main'",'persist-credentials: false',' -S -m libipro.daily_guard',
                     "cron: '17 9 * * *'",'all(.workflow_runs[]; .status == "completed")',
                     'repos/'+dg.REPO+'/actions/workflows/daily.yml'):
            self.assertIn(item,src)
        self.assertEqual(src.count('actions: write'),1)
        self.assertEqual(src.count('POST'),1)
        self.assertEqual(src.count('{"ref":"main","inputs":{"action":"update"}}'),1)
        self.assertNotIn('checkout@',src.split('  recover:\n')[1])
        self.assertIn('/dispatches',src)


class Receipt(Case):
    def fixture(self,kind='published'):
        if kind=='published':self.prepare()
        else:self.prepare(old=V1,state=kind)
        entries=self.finish()
        self.record=entries[-1]
        self.meta=read(self.manifest)
        self.report=dailylog.last_report(self.home)
        self.files={x:(self.site/x).read_bytes()for x in ('SHA256SUMS.txt','data/manifest.json')}

    def observe(self,result='success',get=None):
        return plan([event(result=result)],journal=[self.record],log=self.report,manifest=self.meta,
                    get=get or self.files.__getitem__)

    def test_all_15_and_live_site(self):
        self.fixture()
        r=self.observe()
        self.assertFalse(r.alert or r.recover)

    def test_real_network_outage(self):
        self.fixture('error')
        r=self.observe('failure')
        self.assertTrue(r.alert and r.recover)

    def test_legal_review_is_not_a_retrieval_failure(self):
        self.fixture('review')
        self.assertFalse(self.observe('failure').recover)
        self.assertTrue(self.observe().alert)

    def test_no_repeat_of_parsing_failures(self):
        self.fixture('error')
        self.report['steps']['tariff']['reason']='format'
        self.record['cloud']['checked']['stamp']=digest(self.report)
        self.assertFalse(self.observe('failure').recover)

    def test_healthy_workflow_cannot_mask_stale_or_unbound_release(self):
        self.fixture()
        for k,v in (('run',555),('full',False),('operation','rollback'),('site','a'*64),
                    ('revision','2'*40),('event','workflow_dispatch'),('attempt',2)):
            with patch.dict(self.record['cloud'],{k:v}):
                r=self.observe()
                self.assertTrue(r.alert)
                self.assertFalse(r.recover)
        with patch.dict(self.meta,date='2026-12-26'):
            self.assertTrue(self.observe().alert)
        different=copy.deepcopy(self.report)
        different['steps']['fx']['count']+=1
        with patch.dict(self.report,different):
            self.assertTrue(self.observe().alert)
        for file in self.files:
            with patch.dict(self.files,{file:self.files[file]+b'\n'}):
                self.assertTrue(self.observe().alert)

    def test_replaced_during_download(self):
        self.fixture()
        calls=[]
        def get(key):
            calls.append(key)
            return self.files[key]+(b'X' if len(calls)>2 else b'')
        self.assertTrue(self.observe(get=get).alert)
        self.assertEqual(len(calls),3)

    def test_consistent_hashes_still_require_local_receipt(self):
        self.fixture()
        bad=raw({**self.meta,'date':'2026-12-25','sync':self.report})
        checks=(sha(bad)+'  data/manifest.json\n').encode()
        with patch.dict(self.record['cloud'],site=sha(checks)):
            self.assertTrue(self.observe(get={'SHA256SUMS.txt':checks,'data/manifest.json':bad}.__getitem__).alert)

    def test_recovery_is_not_misreported_as_the_scheduled_run(self):
        self.fixture()
        self.record['cloud']['event']='workflow_dispatch'
        r=plan([event(118),event(kind='workflow_dispatch',at=NOW.replace(hour=7),result='success')],
               journal=[self.record],log=self.report,manifest=self.meta,get=self.files.__getitem__)
        self.assertTrue(r.alert)
        self.assertFalse(r.recover)
        self.assertIn('Отдельный запуск',r.message)
