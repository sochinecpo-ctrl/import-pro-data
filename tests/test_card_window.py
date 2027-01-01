"""Exercise the EEC cards with a bounded main reader and isolated receipts."""
from contextlib import redirect_stdout
from io import StringIO
from threading import Event, Lock
from unittest.mock import patch
from types import SimpleNamespace
import time

from libipro import dailylog as dl, fetch, registry_time, sweep, nsi
from libipro.commission import TABLE
from libipro.core import Refuse, shift
from libipro.side_reference import CardRead, RegistryRead
from tests.test_cloud import Work, receipt, sample, HEAD, DAY, AT

CARD = 'https://docs.eaeunion.org/documents/463/10608/'


class CardWindow(Work):
    def setUp(self):
        super().setUp()
        self.stamp()
        self.main=fetch.Download(self.home/'cache',retries=0).one_run()
        self.enterContext(patch('urllib.request.OpenerDirector.open',side_effect=AssertionError('offline')))
        self.enterContext(patch('urllib.request.getproxies',return_value={'https':'configured'}))
        self.requests=[]
        def get(url,headers,limit):
            self.requests.append(url)
            return 200,{},url.encode()
        self.main.transport=get
        self.main._pause=lambda url:None

    def test_early_card_read_and_later_trade_are_separate_observations(self):
        with CardRead(self.main) as job:
            def read(net):
                net.get(TABLE)
                return net.batch((CARD,CARD))
            job.start(read)
            values=job.task.result(timeout=8)
            self.assertEqual(self.main.events,[])
            later=self.main.get(CARD)
            self.assertTrue(self.main.events[0]['sameRun'])
            self.assertEqual(later.sha,values[CARD].sha)
            self.assertEqual(job.consume(),values)
            self.assertEqual([e['url'] for e in self.main.events],[CARD,TABLE,CARD])
            self.assertEqual(self.requests,[TABLE,CARD])
            self.assertRaises(Refuse,job.consume)
            self.assertRaises(Refuse,job.start,read)

    def test_failed_reader_cannot_return_a_partial_result(self):
        with CardRead(self.main) as job:
            def read(net):
                net.get(TABLE)
                self.main.transport=lambda *a:(503,{},b'')
                net.get(CARD)
                return True
            job.start(read)
            self.assertRaises(Refuse,job.consume)
            self.assertEqual([e['url'] for e in self.main.events],[TABLE,CARD])
            self.assertIn('error',self.main.events[-1])
            self.assertFalse(CARD in self.main.seen)

    def test_unexpected_host_rejected_before_network(self):
        with CardRead(self.main) as job:
            self.assertRaises(Refuse,job.batch,[CARD, nsi.endpoint('1999',DAY)])
            self.assertRaises(Refuse,job.get,TABLE+'?q=1')
            self.assertFalse(self.requests)

    def test_no_bypass_of_deadline_or_circuit_breaker(self):
        with CardRead(self.main) as job:
            self.main.stopped.add('docs.eaeunion.org')
            self.assertRaises(fetch.HostPause,job.get,CARD)
            self.main.until=0
            self.assertRaises(TimeoutError,job.get,TABLE)
            self.assertFalse(self.requests)

    def test_later_truncation_cannot_be_reused(self):
        with CardRead(self.main) as job:
            row=self.main.get(CARD)
            row.path.write_bytes(b'broken')
            self.assertRaises(Refuse,job.get,CARD)
            self.assertFalse(job.events)

    def test_host_cap_across_batches(self):
        guard=Lock()
        active=high=0
        all_ready=Event()
        def get(url,*_):
            nonlocal active,high
            with guard:
                active+=1
                high=max(high,active)
                if active==self.main.workers:all_ready.set()
            try:
                self.assertTrue(all_ready.wait(6))
                time.sleep(.01)
                return 200,{},url.encode()
            finally:
                with guard:active-=1
        self.main.transport=get
        links=[CARD.replace('10608',str(11000+i))for i in range(9)]
        with CardRead(self.main) as job:
            job.start(lambda net:net.batch(links[:5]))
            self.assertEqual(len(self.main.batch(links[5:])),4)
            self.assertEqual(len(job.consume()),5)
        self.assertEqual(high,self.main.workers)
        self.assertCountEqual([e['url']for e in self.main.events],links)

    def test_thread_unavailable_is_not_success(self):
        with CardRead(self.main) as job:
            with patch.object(job.pool,'submit',side_effect=RuntimeError('busy')):
                job.start(lambda net:(0,None))
            self.assertRaises(RuntimeError,job.consume)
            self.assertRaises(Refuse,job.start,lambda net:True)

    def run_cards(self,old=False):
        journal=dl.Journal(self.home,DAY,HEAD,1)
        stamps={}
        other=nsi.endpoint('1999',DAY)
        started=Event()
        done=Event()
        def detached(net):
            net.events.append(dict(receipt('acts',at=shift(DAY,-1)+AT[10:] if old else AT),url=CARD))
            started.set()
            self.assertTrue(done.wait(8))
            return 1,sample('acts',DAY)
        def practice(net):
            net.events.append(dict(receipt('practice'),url=other))
            return 1,sample('practice',DAY)
        def fn(k):
            if k=='acts':return detached
            if k=='practice':return practice
            def run():
                if k=='tariff':self.assertTrue(started.wait(8))
                if k=='trade':done.set()
                self.main.events.append(receipt(k))
                return 1,sample(k,DAY)
            return run
        steps={k:fn(k)for k in dl.STEPS}
        with CardRead(self.main) as card, RegistryRead(self.main,DAY) as reg, redirect_stdout(StringIO()):
            with patch.object(registry_time,'around',side_effect=lambda read,*a:(read(),{})):
                bad=sweep.process(journal,SimpleNamespace(client=self.main,issues={},stats={}),steps,
                    elapsed=stamps,early_nsi=True,independent=reg,acts=card)
        self.assertEqual(len(self.main.events),15)
        self.assertTrue(all(x['seen']==1 for k,x in journal.body['steps'].items() if k!='acts'))
        return bad,journal

    def test_no_cross_section_contamination(self):
        bad,j=self.run_cards()
        self.assertFalse(bad)
        self.assertEqual(j.body['steps']['acts']['state'],'ok')
        self.assertEqual(j.events['acts'][0][0],CARD)

    def test_another_day_is_refused(self):
        bad,j=self.run_cards(old=True)
        self.assertEqual(set(bad),{'acts'})
        self.assertEqual(j.body['steps']['acts']['state'],'error')
        self.assertEqual(j.body['steps']['acts']['seen'],0)
