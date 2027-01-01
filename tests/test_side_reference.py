"""Proof isolation under concurrent public-source outages. No external connections."""
from contextlib import redirect_stdout
from io import StringIO
from threading import Event
from types import SimpleNamespace
from unittest.mock import patch
import time
from libipro import dailylog as dl, fetch, sweep, standby, registry_time, nsi, daily
from libipro.side_reference import RegistryRead
from libipro.core import Refuse, shift
from tests.test_cloud import Work, receipt, sample, HEAD, DAY, AT


URL = nsi.endpoint('1999', DAY)


class Independent(Work):
    def setUp(self):
        super().setUp()
        self.stamp()
        self.parent=fetch.Download(self.home/'cache',timeout=15,retries=1).one_run()
        self.enterContext(patch('urllib.request.getproxies', return_value={'https':'configured'}))
        self.enterContext(patch('urllib.request.OpenerDirector.open',side_effect=AssertionError('no network')))

    def run_plan(self, *, failed=(), changed=False, nsi_bad=False, old=False):
        report=dl.Journal(self.home,DAY,HEAD,1)
        order=[]
        ends={}
        job=SimpleNamespace(client=self.parent,issues={},stats={})
        reader=Event()
        other=Event()
        seen=[]
        def practice(child):
            seen.append(child)
            reader.set()
            if not other.wait(6):
                raise RuntimeError('the main scan stalled while the register was being read')
            if nsi_bad:
                child.events.append(dict(url=URL,error='TimeoutError timed out',checkedAt=AT,attempts=2))
                raise TimeoutError('missed')
            if old:
                mark=shift(DAY,-1)+AT[10:]
            else:
                mark=AT
            child.events.append(dict(receipt('practice',at=mark),url=URL))
            return 3,sample('practice',DAY)
        def step(k):
            def go():
                order.append(k)
                if k in ('tariff','register') and not reader.wait(6):
                    raise RuntimeError('the register did not start before tariffs')
                if k=='register':
                    other.set()
                if k in failed:
                    raise TimeoutError()
                self.parent.events.append(receipt(k))
                return 1,sample(k,DAY)
            return practice if k=='practice' else go
        def bracket(read,when,fetcher):
            val=read()
            if changed:
                raise Refuse('changed register')
            return val,{'checked':DAY}
        with patch.object(registry_time,'around',side_effect=bracket),redirect_stdout(StringIO()):
            with RegistryRead(self.parent,DAY) as independent:
                failures=sweep.process(report,job,{k:step(k) for k in dl.STEPS},
                              elapsed=ends,early_nsi=True,independent=independent)
                self.assertTrue(independent.joined)
                self.assertGreaterEqual(time.monotonic(),independent.finished)
                self.assertRaises(Refuse, independent.consume)
                self.assertRaises(Refuse, independent.start, practice)
        self.assertEqual(order[:4],list(standby.PRIMARY))
        self.assertEqual(order[4:6],['fx','tariff'])
        self.assertEqual(order[-2:],['trade','acts'])
        self.assertEqual(len(order),14)
        self.assertEqual(len(set(order)),14)
        self.assertTrue(reader.is_set() and other.is_set())
        child,=seen
        self.assertIsNot(child,self.parent)
        self.assertLessEqual(child.until,self.parent.until)
        self.assertEqual((child.delay,child.retries,child.timeout,child.max_fail,child.workers),
                (self.parent.delay,self.parent.retries,self.parent.timeout,self.parent.max_fail,1))
        self.assertEqual(set(report.body['steps']),set(dl.STEPS))
        return job,report,failures,ends

    def test_each_section_has_its_own_proof(self):
        job,j,failures,ends=self.run_plan()
        self.assertEqual(ends,{})
        self.assertEqual(failures,{})
        self.assertEqual(job.nsi_clock,{'checked':DAY})
        self.assertEqual(len(self.parent.events),15)
        for k in dl.STEPS:
            self.assertEqual(len(j.events[k]),1)
            self.assertEqual(j.events[k][0][0], URL if k=='practice' else receipt(k)['url'])
        self.assertEqual(j.seal('published',HEAD)['status'],'published')

    def test_other_sections_remain_complete_after_network_loss(self):
        for_failed=(*standby.PRIMARY,'tariff','trade','acts')
        job,j,failures,ends=self.run_plan(failed=for_failed,nsi_bad=True)
        self.assertTrue(job.nsi_outage)
        self.assertEqual(set(failures),{'practice',*for_failed})
        self.assertEqual(set(ends),set(failures))
        self.assertEqual(j.events['practice'],[])
        self.assertEqual(j.body['steps']['fx']['state'],'ok')
        self.assertEqual(len([e for e in self.parent.events if e.get('error')]),1)
        self.assertEqual(j.seal('error',HEAD)['status'],'error')
        before=max(ends.values())
        error=sweep.SourceHold(j.body['steps'],ends,nsi_outage=True,finished=before+1)
        self.assertEqual(daily.retry_interval(error,clock=lambda:before+100),3501)

    def test_incomplete_rf_does_not_mask_successful_references(self):
        job,j,failures,ends=self.run_plan(failed=standby.PRIMARY)
        self.assertEqual(set(failures),set(standby.PRIMARY))
        for k in ('practice','fx','tariff','register','trade','acts'):
            self.assertEqual(j.body['steps'][k]['state'],'ok')
        self.assertEqual(len(self.parent.events),11)
        self.assertEqual(j.seal('error',HEAD)['status'],'error')

    def test_marker_changed_holds_result_and_preserves_proof(self):
        job,j,failures,ends=self.run_plan(changed=True)
        self.assertEqual(set(failures),{'practice'})
        self.assertFalse(job.nsi_outage)
        self.assertEqual(j.body['steps']['practice']['state'],'error')
        self.assertEqual(j.body['steps']['practice']['seen'],1)
        self.assertEqual(j.seal('error',HEAD)['status'],'error')

    def test_receipt_from_another_day_is_not_accepted(self):
        _,j,failures,_=self.run_plan(old=True)
        self.assertIn('practice',failures)
        self.assertEqual(j.body['steps']['practice']['state'],'error')
        self.assertEqual(j.body['steps']['practice']['seen'],0)

    def test_other_host_is_rejected_before_open(self):
        with RegistryRead(self.parent,DAY) as read, patch.object(registry_time,'around',side_effect=lambda fn,*_:fn()):
            read.start(lambda c:c.get('https://www.cbr.ru/'))
            self.assertRaises(Refuse,read.consume)
        self.assertFalse(self.parent.events)

    def test_worker_cannot_mix_sources(self):
        with RegistryRead(self.parent,DAY) as read, patch.object(registry_time,'around',side_effect=lambda fn,*_:fn()):
            read.start(lambda c:c.events.append(receipt('fx')))
            self.assertRaises(Refuse,read.consume)
        self.assertFalse(self.parent.events)

    def test_thread_start_error_keeps_other_receipts(self):
        with RegistryRead(self.parent,DAY) as read, patch.object(read.pool,'submit',side_effect=OSError):
            read.start(lambda c:self.fail())
            self.assertRaises(OSError,read.consume)
        self.assertFalse(self.parent.events)

    def test_no_renewal_of_elapsed_deadline(self):
        self.parent.until=0
        with RegistryRead(self.parent,DAY) as read:
            read.start(lambda c:self.fail())
            self.assertRaises(TimeoutError,read.consume)
        self.assertFalse(self.parent.events)

    def test_only_real_isolated_scans(self):
        self.assertRaises(Refuse,RegistryRead,fetch.Download(self.home),DAY)
        self.assertRaises(Refuse,RegistryRead,fetch.Download(self.home,transport=lambda:None).one_run(),DAY)

    def test_spawn_only_in_live_scan_before_parallel_parsing(self):
        from libipro import collect
        with patch('concurrent.futures.ProcessPoolExecutor') as pool:
            collect._chapter_pool(self.parent,3)
            self.assertEqual(pool.call_args.args,(3,))
            self.assertEqual(pool.call_args.kwargs['mp_context'].get_start_method(),'spawn')
            for other in (fetch.Download(self.home),fetch.Replay({}),
                          fetch.Download(self.home,transport=lambda:None).one_run()):
                collect._chapter_pool(other,2)
                self.assertEqual(pool.call_args.kwargs,{})
                self.assertEqual(pool.call_args.args,(2,))
