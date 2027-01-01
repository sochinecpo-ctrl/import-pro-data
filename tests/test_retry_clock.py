"""Synthetic run history only. No calls to GitHub or a registration service."""
from copy import deepcopy
import datetime as dt
from unittest.mock import patch
from libipro import daily_guard as dg, dailylog, retry_clock as rc
from libipro.core import digest, ROOT, read, put, Refuse
from tests.test_hosted import Case, DAY, V1
from tests.test_daily_guard import event, TASK, NOW


class ExternalRetry(Case):
    def series(self, n=1):
        if not hasattr(self,'sample'):
            self.prepare(old=V1, state='error')
            self.sample=deepcopy(self.finish()[-1]),read(self.home/'health.json')
        source,health=self.sample
        self.journal=[]
        self.events=[]
        for i in range(1,n+1):
            when=NOW.replace(hour=i+2,minute=0)
            start=when+dt.timedelta(minutes=4*i)
            stop=start+dt.timedelta(minutes=3)
            self.checked=deepcopy(health)
            self.checked.update(started=start.isoformat(),at=stop.isoformat(),attempt=i)
            for result in self.checked['steps'].values():
                result['checked']=stop.isoformat()
                if result['state']=='ok':
                    result['last']=result['checked']
                else:
                    result['reason']='network'
            dailylog.valid(self.checked,V1['head'])
            row=deepcopy(source)
            row.update(attempt=i,date=DAY,at=stop.isoformat())
            kind='schedule' if i==1 else 'workflow_dispatch'
            row['cloud'].update(run=123+i,event=kind)
            row['cloud']['checked'].update(attempt=i,stamp=digest(self.checked),started=start.isoformat(),at=stop.isoformat())
            self.journal.append(row)
            self.events.insert(0,event(123+i,at=when,kind=kind))
        self.expiry=stop+dt.timedelta(hours=1)
        put(self.home/'health.json',self.checked)
        put(self.log,self.journal)

    def due(self,now=None):
        return rc.scheduled(TASK,dict(workflow_runs=self.events,total_count=len(self.events)),self.journal,self.checked,V1,now or NOW)

    def test_interval(self):
        for count in [1,2,3]:
            self.series(count)
            self.assertIsNone(self.due(self.expiry-dt.timedelta(seconds=1)))
            reference=self.due(self.expiry)
            self.assertEqual(reference,'retry-%s-%s'%(123+count,count+1))
            self.assertEqual(rc.attempt(self.home,reference,'workflow_dispatch',NOW),count+1)
            self.assertRaises(Refuse,rc.attempt,self.home,reference,'schedule',NOW)
            self.assertRaises(Refuse,rc.attempt,self.home,reference,'workflow_dispatch',NOW+dt.timedelta(days=1))
            self.assertEqual(rc.attempt(self.home,'','schedule',NOW),1)
            # A manual intervention supersedes the stale retry.
            put(self.log,self.journal+[dict(action='rollback')])
            self.assertRaises(Refuse,rc.attempt,self.home,reference,'workflow_dispatch',NOW)
        self.series(4)
        self.assertIsNone(self.due())

    def test_no_retry_without_current_failed_delivery(self):
        self.series()
        first=deepcopy(self.events[0])
        for change in [dict(conclusion='success'),dict(conclusion='cancelled'),dict(conclusion='timed_out'),
                       dict(status='in_progress',conclusion=None),dict(head_sha='2'*40),dict(run_attempt=2)]:
            self.events[0]=dict(first,**change)
            self.assertIsNone(self.due())
        self.events[0]=first
        self.assertIsNone(self.due(NOW+dt.timedelta(days=1)))
        self.assertIsNone(self.due(NOW.replace(hour=15)))
        row=deepcopy(self.journal[0])
        for change in [dict(action='review'),dict(state='blocked'),dict(state='invalid'),dict(exported=False),
                       dict(state='review'),dict(state='unchanged'),dict(action='redeploy'),dict(attempt=4)]:
            self.journal[0]=dict(row,**change)
            self.assertIsNone(self.due())
        self.journal[0]=row
        self.events.insert(0,event(601,at=NOW-dt.timedelta(minutes=30),kind='workflow_dispatch'))
        self.assertIsNone(self.due())

    def test_corrupted_log_and_content_errors(self):
        self.series()
        self.journal[-1]['cloud']['checked']['stamp']='8'*64
        self.assertRaises(Refuse,self.due)
        for v in self.checked['steps'].values():
            if v['state']=='error':
                v['reason']='format'
        self.journal[-1]['cloud']['checked']['stamp']=digest(self.checked)
        self.assertIsNone(self.due())

    def test_tick_does_not_report_site_success_or_send_requests(self):
        self.series()
        put(self.base/'workflow.json',TASK)
        put(self.base/'runs.json',dict(total_count=1,workflow_runs=self.events))
        out=self.base/'output'
        class Fixed(dt.datetime):
            @classmethod
            def now(cls,tz):
                return NOW
        with patch.object(dg,'ROOT',self.base),patch.dict('os.environ',{'IMPORTPRO_SCHEDULE':rc.CRON}),\
             patch.object(dt,'datetime',Fixed),patch.object(dg,'public',side_effect=AssertionError):
            # Mock datetime type check separately to preserve real awareness and timezone.
            with patch.object(rc,'pending',return_value='retry-124-2'):
                dg.main(self.base,out,'schedule')
        fields=dict(x.split('=',1) for x in out.read_text().splitlines())
        self.assertEqual(fields,{'retry':'yes','alert':'no','last':'124','reference':'retry-124-2'})
        text=(ROOT/'ci/daily-guard.yml.example').read_text()
        self.assertIn(rc.CRON,text)
        self.assertIn('github.event.schedule',text)
        self.assertEqual(text.count('actions: write'),1)
        self.assertEqual(text.count('--method POST'),1)

    def test_old_reference_rejected(self):
        self.series(3)
        for bad in ['retry-124-3','retry-124-2','retry-126-1','retry-126-5','retry-126-4\n','-','retry-126-4 x']:
            self.assertRaises(Refuse,rc.attempt,self.home,bad,'workflow_dispatch',NOW)

    def test_four_sources_seven_outcomes(self):
        """7**4 combinations: never use a retry decision as an approval."""
        from itertools import product
        from libipro import sweep
        import socket, ssl
        from urllib.error import HTTPError
        self.series()
        assert len(sweep.PRIMARY)==4
        # The retry clock is only asked to verify the last *failed* report.
        # Other immutable checks may still be under review.
        steps=self.checked['steps']
        for v in steps.values():
            if v['state']=='error':
                v.update(state='review',reason='change',seen=0,reused=0,count=0)
        stamps={k:i+10 for i,k in enumerate(sweep.PRIMARY)}
        # Exercise the same classifier as dailylog.Journal.
        options=(None,socket.gaierror(),ConnectionRefusedError(),TimeoutError(),
                 HTTPError('https://example.invalid/',503,'synthetic',None,None),
                 ssl.SSLError(),ValueError('empty document'))
        data=[None]+[dailylog.reason([],e) for e in options[1:]]
        self.assertEqual(data,[None]+['network']*5+['format'])
        total=due=0
        for outcomes in product(range(7),repeat=4):
            total+=1
            for name,n in zip(sweep.PRIMARY,outcomes):
                entry=steps[name]
                entry.update(state='error' if n else 'ok',reason=data[n] or '',
                             seen=0 if n else 1,reused=0,count=0 if n else 1,
                             last=None if n else entry['checked'])
            fault=sweep.SourceHold(steps,stamps,finished=30)
            expect=any(1<=v<=5 for v in outcomes)
            all_network=expect and 6 not in outcomes
            self.assertEqual(fault.completed,30 if all_network else None,outcomes)
            self.assertEqual(fault.end,max((10+i for i,n in enumerate(outcomes) if n),default=None)
                             if all_network else None,outcomes)
            # A full rescan may repair part of a mixed failure. A malformed
            # reply alone must not generate another timed network request.
            self.journal[-1]['cloud']['checked']['stamp']=digest(self.checked)
            marker=rc.pending(self.journal,self.checked,V1,self.expiry)
            due+=bool(marker)
            self.assertEqual(marker,'retry-124-2' if expect else None,outcomes)
        self.assertEqual((total,due),(2401,2385))

    def test_deployment_cannot_take_the_place_of_a_missing_scan(self):
        from tests.test_daily_guard import plan
        self.prepare(op='redeploy',old=V1,state='unchanged')
        row=self.finish()[-1]
        manual=event(kind='workflow_dispatch',result='failure',at=NOW.replace(hour=3,minute=0))
        stale=event(99,at=NOW-dt.timedelta(hours=28))
        def permits(item=row,events=None,health=None):
            decision=plan(events or [manual,stale],journal=[item],manifest=V1,log=health)
            self.assertTrue(decision.alert)
            return decision.recover
        self.assertTrue(permits())
        self.assertTrue(permits(events=[dict(manual,conclusion='success'),stale]))
        self.assertFalse(permits(health={'day':DAY}))
        for property,value in [('operation','update'),('operation','rollback'),('revision','0'*40),
                               ('changed',True),('checked',{}),('run',999),('after',{}),('site','')]:
            self.assertFalse(permits(dict(row,cloud={**row['cloud'],property:value})))
        for seq in [[manual,dict(stale,conclusion='cancelled')],
                    [manual,event(124,kind='workflow_dispatch',at=NOW.replace(hour=2)),stale],
                    [dict(manual,conclusion='cancelled'),stale],[manual,event(124,at=NOW.replace(hour=2))]]:
            self.assertFalse(permits(events=seq))

    def test_one_scan_in_hosted_update(self):
        from libipro import daily
        from unittest.mock import Mock
        for n in (1,2,3,4):
            store=Mock(test=False,home=self.home)
            store.current.return_value=V1
            store.event.side_effect=lambda x:x
            for fails in (False,True):
                store.publish.reset_mock()
                store.publish.return_value={'state':'unchanged'}
                store.examine.return_value=[{'date':DAY}]
                with patch.object(daily,'today',return_value=DAY),\
                     patch.object(daily,'collect',return_value='key',side_effect=TimeoutError() if fails else None) as get,\
                     patch.object(daily,'wait_for_retry',side_effect=AssertionError),\
                     patch.object(dailylog,'last_report',return_value=None),patch.object(dailylog,'reflect'):
                    result=daily.job(store,retries=0,bot=Mock(),source_ordinal=n)
                    get.assert_called_once_with(store,DAY,attempt=n)
                    self.assertEqual(result['state'],'error' if fails else 'unchanged')
                    if fails:
                        self.assertEqual(result['attempt'],n)
                        store.publish.assert_not_called()
                    else:
                        store.publish.assert_called_once_with('key')
        for n in [True,-1,5,'1']:
            self.assertRaises(Refuse,daily.job,store,retries=0,source_ordinal=n)
        self.assertRaises(Refuse,daily.job,store,retries=3,source_ordinal=1)

    def test_operator_validates_runner_and_uses_reference(self):
        from libipro import operator,distribute
        from tests.test_hosted import ENV
        output=self.base/'dispatch-outputs'
        with patch.dict('os.environ',dict(ENV,REFERENCE='',GITHUB_OUTPUT=str(output)),clear=True),\
             patch.object(operator,'ROOT',self.base),patch.object(operator,'Store'),\
             patch.object(distribute,'program',return_value=('x','y')),\
             patch.object(operator,'runner',return_value=({'exported':True},True)) as run:
            self.assertEqual(operator.cli(),0)
            self.assertEqual(run.call_args.kwargs.get('source_ordinal'),1)
            self.assertIn('failed=yes',output.read_text())
            with patch.dict('os.environ',{'GITHUB_EVENT_NAME':'workflow_dispatch','REFERENCE':'retry-124-2'}),\
                 patch.object(rc,'attempt',return_value=2) as verify:
                self.assertEqual(operator.cli(),0)
                self.assertEqual(verify.call_args.args[:3],(self.home,'retry-124-2','workflow_dispatch'))
                self.assertEqual(run.call_args.kwargs.get('source_ordinal'),2)
            with patch.dict('os.environ',{'GITHUB_REF':'refs/heads/other'}):
                self.assertRaises(Refuse,operator.cli)
            self.assertEqual(run.call_count,2)
