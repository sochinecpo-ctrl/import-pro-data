"""Exercises the actual exit code and ordinary public URL contract. No messages sent."""
import datetime as dt
import io
from contextlib import redirect_stdout
from libipro import daily_guard as watch, edition_guard as g, source_status as api, dailylog as dl
from libipro.core import raw,decode,sha,MSK,ROOT,Refuse
from tests.test_cloud import Work, HEAD, DAY
from tests.test_sitebadge import WHO

START=dt.datetime.fromisoformat(DAY+'T00:00:00+03:00')
NOW=START+dt.timedelta(hours=14)
LAST=dict(site='',run=WHO['run'],attempt=WHO['attempt'],event=WHO['event'],operation=WHO['operation'])


class Website(Work):
    def setUp(self):
        super().setUp()
        self.stamp()
        self.env=dict(GITHUB_RUN_ID=str(WHO['run']),GITHUB_RUN_ATTEMPT='1',GITHUB_EVENT_NAME=WHO['event'],
                      REQUEST='update',GITHUB_STEP_SUMMARY=str(self.home/'summary.md'))

    def project(self,failed=(),review=(),date=DAY,who=WHO):
        self.run_checks(failed,alert=review,start={})
        m=raw(dict(date=date,release=1,codes=1,head=HEAD,sync=dl.last_report(self.home),
                   issuedAt=NOW.astimezone(dt.timezone.utc).isoformat()))
        self.payload={'data/manifest.json':m,'status.json':api.build(who,m)}
        self.seal()

    def seal(self):
        checks=''.join(sha(body)+'  '+name+'\n' for name,body in self.payload.items() if name!='SHA256SUMS.txt').encode()
        self.payload['SHA256SUMS.txt']=checks
        self.env['EXPECTED_SITE']=sha(checks)

    def result(self,when=NOW,get=None):
        out=io.StringIO()
        with redirect_stdout(out):
            code=g.main(self.env,get or self.payload.__getitem__,lambda:when)
        self.assertEqual('::error::' in out.getvalue(),code==1)
        self.assertIn(out.getvalue().split('::')[-1].strip(),(self.home/'summary.md').read_text())
        return code,out.getvalue()

    def test_same_day_all_sources_and_ordinary_url(self):
        self.project()
        self.assertEqual(self.result()[0],0)
        self.assertEqual(self.result(NOW.astimezone(dt.timezone.utc))[0],0)

    def test_threshold_to_the_second_in_moscow(self):
        self.project()
        for seconds in [-1,0,1]:
            at=START+dt.timedelta(hours=26,seconds=seconds)
            code,line=self.result(at.astimezone(dt.timezone.utc))
            self.assertEqual(code,1)  # previous date is never green
            self.assertEqual('больше 26' in line,seconds>0)
        self.assertEqual(g.elapsed(DAY,START+dt.timedelta(hours=1)).total_seconds(),3600)

    def test_later_status_or_issued_at_cannot_renew_a_past_edition(self):
        self.project(('tax',),date='2026-12-21')
        self.assertIn('больше 26',self.result()[1])

    def test_partial_success_is_not_permission(self):
        for failed,review in [(('tax',),()),((),('tariff',)),((),('trade',)),(('classification',),())]:
            self.project(failed,review)
            self.assertEqual(self.result()[0],1)

    def test_no_early_success_and_no_unzoned_clock(self):
        self.project()
        self.assertEqual(self.result(START)[0],1)
        for instant in [NOW.replace(tzinfo=None),START-dt.timedelta(seconds=1)]:
            self.assertRaises(Refuse,self.result,instant)

    def test_operation_attempt_event_and_run_are_bound(self):
        self.project()
        for k,v in dict(GITHUB_RUN_ID='44',GITHUB_RUN_ATTEMPT='2',GITHUB_EVENT_NAME='schedule',
                        REQUEST='redeploy',EXPECTED_SITE='0'*64).items():
            original=self.env[k]; self.env[k]=v
            self.assertRaises(Refuse,self.result)
            self.env[k]=original

    def test_each_file_checked_before_use(self):
        self.project()
        for k in self.payload:
            bad={**self.payload,k:self.payload[k]+b'\n'}
            self.assertRaises(Refuse,self.result,NOW,bad.__getitem__)

    def test_forged_status_rejected_even_if_repacked(self):
        self.project(('tax',))
        data=decode(self.payload['status.json'])
        data['check'].update(confirmedFor=DAY,pending=[])
        self.payload['status.json']=raw(data)
        self.seal()
        self.assertRaises(Refuse,self.result)

    def test_mid_read_change_rejected(self):
        self.project()
        seq=iter([self.payload['SHA256SUMS.txt'],b'other'])
        self.assertRaises(Refuse,self.result,NOW,lambda k:next(seq) if k=='SHA256SUMS.txt' else self.payload[k])

    def test_observer_never_initiates_recovery_on_html_alone(self):
        self.project(('tax',),date='2026-12-21')
        event=watch.Decision(False,False,'идёт',1)
        journal=[dict(exported=True,cloud={**LAST,'site':self.env['EXPECTED_SITE']})]
        for get in (self.payload.__getitem__,lambda k:b'404'):
            result=watch.monitor_site(event,journal,get,NOW)
            self.assertTrue(result.alert)
            self.assertFalse(result.recover)
        self.assertIn('26',watch.monitor_site(event,journal,self.payload.__getitem__,NOW).message)

    def test_observer_never_clears_a_missing_schedule(self):
        self.project()
        event=watch.Decision(True,True,'пропуск',1)
        journal=[dict(exported=True,cloud={**LAST,'site':self.env['EXPECTED_SITE']})]
        self.assertEqual(event,watch.monitor_site(event,journal,self.payload.__getitem__,NOW))

    def test_only_after_pages_no_write_access(self):
        src=(ROOT/'ci/daily-conditional.yml.example').read_text()
        self.assertLess(src.index('libipro.hosted readback'),src.index('  freshness:'))
        task=src.split('  freshness:')[1]
        self.assertIn('needs: [prepare, deploy]',task)
        self.assertIn('always() && !cancelled()',task)
        self.assertIn('needs.prepare.outputs.site_sha',task)
        self.assertIn('python3 -B -S -m libipro.edition_guard',task)
        for word in ('continue-on-error','write','secrets.','github.token'):
            self.assertNotIn(word,task)
