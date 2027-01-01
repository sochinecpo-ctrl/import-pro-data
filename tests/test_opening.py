"""Independent live-reader queues, tested without any connection or release."""
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import patch, Mock
from types import SimpleNamespace
from libipro import core, crosscheck, observer, opening, sources, sweep, dailylog
from libipro.fetch import Download
from tests.test_cloud import DAY, AT, HEAD, receipt, sample, stub_asset


class FirstWave(unittest.TestCase):
    def setUp(self):
        self.home=Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.docs={str(i):{'verification':'file','evidence':crosscheck.FILES+str(1000000000000000+i)} for i in range(34)}
        self.urls=observer.primary_urls(DAY,self.docs)
        self.owner=threading.get_ident()
        self.calls=[]
        self.applied=[]
        self.failed=set()
        self.barrier=None
        self.enterContext(patch('urllib.request.OpenerDirector.open',side_effect=AssertionError('no external traffic')))
        self.enterContext(patch('libipro.fetch.now',return_value=AT))
        self.enterContext(patch('libipro.dailylog.now',return_value=AT))
        def get(net,url,headers,limit):
            key=next(k for k,v in self.urls.items() if v==url)
            self.calls.append(key)
            if self.barrier:self.barrier.wait(8)
            if key in self.failed:raise TimeoutError('timed out')
            return 200,{},key.encode()
        self.enterContext(patch.object(Download,'_open',new=get))
        def begin(net,*,asof,earliest):
            self.assertEqual((asof,earliest),(DAY,'2026-11'))
            net.get(self.urls['classification'])
            return dict(part='classification'),{}
        def titles(net,start,day,key):
            self.assertEqual(day,DAY)
            net.get(self.urls[key])
            return {'v':key}
        self.enterContext(patch.object(sources,'refs_fts',side_effect=begin))
        self.enterContext(patch.object(sources,'steady_publications',side_effect=titles))
        self.net=Download(self.home/'cache',retries=0).one_run()
        self.net.delay=0
        def accepted(a,b):
            self.assertEqual(threading.get_ident(),self.owner)
            self.job.stats['fts']={'cases':7}
            self.applied.append(a['part'])
        def compare(items):
            self.assertEqual(threading.get_ident(),self.owner)
            self.applied.append(next(iter(items)))
        def files(items):
            self.assertEqual(threading.get_ident(),self.owner)
            self.applied.append('documents')
            self.file_indices=set(items)
            # Anchor is reused with its original receipt, not re-downloaded.
            self.net.get(self.urls['documents'])
            self.job.stats['domestic']={'documents':34}
        self.job=SimpleNamespace(date=DAY,docs=self.docs,client=self.net,
            prior={'classification':{'sources':{'2026-11':{}}}}, stats={},issues={},
            accept_fts=accepted,domestic_titles=compare,domestic_files=files)

    def test_overlapping_reads_with_isolated_receipts_and_ordered_delivery(self):
        self.barrier=threading.Barrier(4)
        with opening.Opening(self.job) as group:
            self.assertEqual(list(group.tasks),list(opening.PRIMARY))
            for fut in group.tasks.values():fut.result()
            self.assertFalse(self.net.events or self.applied)
            for key,child in group.clients.items():
                self.assertIsNot(child.events,self.net.events)
                self.assertIs(child.transport.__self__,child)
                self.assertIs(child.lock,self.net.lock)
                for name in ('timing','stopped','seen','slots','gates','misses'):
                    self.assertIs(getattr(child,name),getattr(self.net,name))
                self.assertEqual(child.only_host,observer.FAILURE_TYPES[key])
                self.assertLessEqual(child.until,self.net.until)
                self.assertLessEqual(child.until,time.monotonic()+opening.LIMIT[key])
                self.assertEqual([v['url'] for v in child.events],[self.urls[key]])
            with self.assertRaises(core.Refuse):group.consume('documents')
            for key in opening.PRIMARY:
                before=len(self.net.events)
                group.consume(key)
                self.assertTrue(all(e['url']==self.urls[key]for e in self.net.events[before:]))
                with self.assertRaises(core.Refuse):group.consume(key)
            self.assertEqual(self.applied,list(opening.PRIMARY))
            self.assertEqual(self.file_indices,{'tax','gov'})
            self.assertEqual(sorted(self.calls),sorted(opening.PRIMARY))
            self.assertTrue(self.net.events[-1]['sameRun'])
        with self.assertRaises(core.Refuse):group.consume('tax')
        with self.assertRaises(core.Refuse):opening.Opening(self.job)

    def test_mixed_results_have_no_shared_documents_or_invented_times(self):
        self.failed={'classification','tax'}
        with opening.Opening(self.job) as group:
            for key in opening.PRIMARY:
                i=len(self.net.events)
                if key in self.failed:
                    with self.assertRaises(core.Refuse):group.consume(key)
                    self.assertEqual(len(self.net.events[i:]),1)
                    self.assertEqual(group.failed_at(key,self.net.events[i:],float('inf')),group.finished[key])
                    self.assertEqual(group.failed_at(key,self.net.events[i:]*2,1e20),1e20)
                else:
                    group.consume(key)
                    self.assertEqual(group.failed_at(key,self.net.events[i:],1e20),1e20)
        self.assertEqual(self.file_indices,{'gov'})
        self.assertEqual(self.applied,['gov','documents'])

    def test_one_new_day_or_another_collector_cannot_consume(self):
        with self.assertRaisesRegex(core.Refuse,'разделить'):
            with opening.Opening(self.job) as group:
                self.job.date=core.shift(DAY,1)
                group.consume('gov')

    def test_reject_mixed_proof(self):
        with self.assertRaisesRegex(core.Refuse,'разделить'):
            with opening.Opening(self.job) as group:
                group.tasks['gov'].result()
                group.clients['gov'].events[0]['url']=self.urls['tax']
                group.consume('gov')

    def test_expired_worker_will_not_issue_a_receipt(self):
        self.net.until=time.monotonic()-1
        with opening.Opening(self.job) as group:
            for key in opening.PRIMARY:
                with self.assertRaises(TimeoutError):group.consume(key)
        self.assertFalse(self.net.events or self.applied or self.calls)

    def test_requires_fresh_production_reader_and_all_four_steps(self):
        for client in (Download(self.home),Download(self.home,transport=lambda *a:None).one_run()):
            with self.assertRaises(core.Refuse):opening.Opening(SimpleNamespace(client=client))
        with self.assertRaises(core.Refuse):
            with opening.Opening(self.job):pass

    def test_other_eleven_are_not_held_back_or_relabeled(self):
        self.failed=set(opening.PRIMARY)
        self.barrier=threading.Barrier(5)
        self.enterContext(patch('libipro.supplement.add_resource',new=stub_asset))
        report=dailylog.Journal(self.home,DAY,HEAD,1)
        order=[]
        def step(k):
            def go():
                if k=='fx':self.barrier.wait(8)
                order.append(k)
                self.net.events.append(receipt(k))
                return 1,sample(k,DAY)
            return go
        nsi=SimpleNamespace(finished=None,start=Mock(),consume=lambda:(step('practice')(),None))
        cards=SimpleNamespace(start=Mock(),consume=step('acts'))
        ends={}
        with opening.Opening(self.job) as group:
            fails=sweep.process(report,self.job,{k:step(k) for k in dailylog.STEPS},
                elapsed=ends,early_nsi=True,independent=nsi,acts=cards,opening=group)
            self.assertEqual(ends,group.finished)
        self.assertEqual(order[:2],['fx','tariff'])
        self.assertEqual(set(fails),self.failed)
        self.assertEqual(len(order),11)
        nsi.start.assert_called_once()
        cards.start.assert_called_once()
        for k,value in report.body['steps'].items():
            self.assertEqual(value['state'],'error' if k in self.failed else 'ok')
        self.assertEqual(report.seal('error',HEAD)['status'],'error')

    def test_retry_keeps_per_host_spacing_without_serial_timeouts(self):
        barrier=threading.Barrier(4)
        delays=[]
        def task(k,u):
            self.assertEqual(u,self.urls[k])
            barrier.wait(8)
            return 'response' if k=='tax' else 'timeout'
        got=observer.timed_probes(self.urls,task,delays.append)
        self.assertEqual(tuple(got),opening.PRIMARY)
        self.assertEqual(delays,[.8,.8])
        self.assertEqual(got['tax'],'response')
        self.assertEqual(got['documents'],'timeout')
        for entries in ({},{'other':self.urls['tax']},{'tax':self.urls['classification']},
                        {'tax':self.urls['tax'],'gov':self.urls['tax']}):
            with self.assertRaises(core.Refuse):observer.timed_probes(entries,task,delays.append)
