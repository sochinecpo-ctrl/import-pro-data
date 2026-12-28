"""Network errors must be actionable without exposing error text, URLs or private identifiers."""
from types import SimpleNamespace
from itertools import combinations
from unittest import TestCase
from unittest.mock import patch
import urllib.error
from libipro import availability as a, daily, dailylog as dl, nsi, standby, sweep, observer
from tests.test_cloud import Work, HEAD, DAY, receipt, sample

URL = nsi.endpoint('1999',DAY)
FAIL = {'url':URL,'error':'TimeoutError timed out','attempts':2}
SECRET = '::warning::EXAMPLE_DO_NOT_ECHO'


class Diagnosis(TestCase):
    def test_examples(self):
        for sample, target in [
                ('HTTP 403','HTTP 403'),('HTTP 429','HTTP 429'),('HTTP 523','HTTP 523'),
                ('URLError <urlopen error [Errno 60] Operation timed out>','время ожидания'),
                ('ConnectionResetError [Errno 54] Connection reset by peer','соединение сброшено'),
                ('TimeoutError timed out','время ожидания'),
                ('OSError TLS curl · код 60','сертификат'),
                ('OSError TLS curl · код 28','время ожидания'),
                ('URLError <urlopen error [Errno -3] Temporary failure in name resolution>','DNS'),
                ('URLError <urlopen error [Errno -2] Name or service not known>','DNS'),
                ('URLError <urlopen error [Errno 111] Connection refused>','отказ в соединении'),
                ('SSL: CERTIFICATE_VERIFY_FAILED','сертификат'),
                ('SSLError handshake','TLS'),
                ('RemoteDisconnected Remote end closed connection without response','соединение прервано'),
                ('IncompleteRead','неполный ответ'), ('HTTP 200','сбой загрузки')]:
            with self.subTest(sample=sample):
                self.assertEqual(a.category(sample),target)

    def test_opaque(self):
        for x in (SECRET,'HTTP 403'+SECRET,SECRET+'\nHTTP 503','HTTP 42','HTTP 200',
                  'HTTP 404\n',None,[],42,True):
            with self.subTest(x=x):
                self.assertEqual(a.category(x),'сбой загрузки')

    def test_text_only(self):
        q=[dict(FAIL,url=SECRET),dict(FAIL,error=SECRET),dict(FAIL,error='HTTP 403'),
           dict(FAIL,error='HTTP 403'),dict(sha='c'*64)]
        note=a.note(q)
        self.assertNotIn(SECRET,note)
        self.assertNotIn(URL,note)
        self.assertNotIn('::',note)
        self.assertIn('HTTP 403 × 2',note)
        self.assertIn('время ожидания',note)
        self.assertEqual(note,a.note(list(reversed(q))))
        self.assertNotIn('\n',note)

    def test_bounded_output(self):
        self.assertLessEqual(len(a.note([dict(FAIL,error='HTTP '+str(n)) for n in range(400,600)])),240)

    def test_no_claim_of_network_if_missing(self):
        self.assertIsNone(a.note([]))
        self.assertIsNone(a.note([{'status':200}]))

    def test_all_official(self):
        for n in nsi.ALL:
            self.assertTrue(a.unreachable([dict(FAIL,url=nsi.endpoint(n,DAY))],DAY))
        self.assertTrue(a.unreachable([FAIL,dict(FAIL,error='URLError <urlopen error [Errno 110] Connection timed out>')],DAY))

    def test_no_inference(self):
        for error in ('HTTP 429','HTTP 403',SECRET,'HTTP 503','OSError TLS curl · код 60', None):
            self.assertFalse(a.unreachable([dict(FAIL,error=error)],DAY))

    def test_bad_entry(self):
        for url in (URL+'#a', URL.replace('1999','2222'),URL.replace('https:','http:'),
                    URL.replace(DAY,'2025-01-01'), URL.replace('offset=0','offset=500'),SECRET):
            self.assertFalse(a.unreachable([dict(FAIL,url=url)],DAY))
        self.assertFalse(a.unreachable([],DAY))
        self.assertFalse(a.unreachable([FAIL,dict(FAIL,status=200)],DAY))
        self.assertFalse(a.unreachable([FAIL,dict(status=304,url=URL)],DAY))


class TimeWindow(TestCase):
    def test_does_not_shorten_gap(self):
        for size in range(5):
            for subset in combinations(standby.PRIMARY,size):
                keys=(*subset,'practice')
                steps={k:dict(state='error' if k in keys else 'ok',reason='network',seen=0) for k in dl.STEPS}
                failed={k:(i+1)*45.23 for i,k in enumerate(keys)}
                hold=sweep.SourceHold(steps,failed,nsi_outage=True)
                for clock in (310,999,1510.8,3556,7010):
                    delay=daily.retry_interval(hold,clock=lambda:clock)
                    self.assertGreaterEqual(clock+delay,max(failed.values())+3600)
                    self.assertLess(delay,max(0,3600+max(failed.values())-clock)+1.001)

    def test_whole_hour_without_proof(self):
        steps={k:dict(state='error' if k=='practice' else 'ok',reason='network',seen=0) for k in dl.STEPS}
        self.assertIsNone(sweep.SourceHold(steps,{'practice':1}).end)
        for proof in (1, 'yes', [], None):
            self.assertIsNone(sweep.SourceHold(steps,{'practice':1},nsi_outage=proof).end)
        for update in (dict(seen=1),dict(reason='missing'),dict(reason='clock'),dict(reason='format')):
            v=steps.copy()
            v['practice']=dict(v['practice'],**update)
            self.assertIsNone(sweep.SourceHold(v,{'practice':1},nsi_outage=True).end)
        steps['tariff']['state']='error'
        self.assertIsNone(sweep.SourceHold(steps,{'practice':1,'tariff':2},nsi_outage=True).end)


class Sources(Work):
    def collect(self, records):
        self.stamp()
        job=SimpleNamespace(client=SimpleNamespace(events=[],custom=True),issues={})
        j=dl.Journal(self.home,DAY,HEAD,1)
        order=[]; end={}
        def step(k):
            def take():
                order.append(k)
                if k=='practice':
                    job.client.events.extend(records)
                    raise TimeoutError()
                job.client.events.append(receipt(k))
                return 1,sample(k,DAY)
            return take
        with patch.object(sweep,'tick',side_effect=lambda:len(order)*10):
            failed=sweep.process(j,job,{k:step(k) for k in dl.STEPS},elapsed=end,early_nsi=True)
        self.assertEqual(set(failed),{'practice'})
        self.assertEqual(order[:5],[*standby.PRIMARY,'practice'])
        self.assertEqual(len(order),15)
        self.assertEqual(len(set(order)),15)
        self.assertEqual(end,{'practice':50})
        log=j.seal('error',HEAD)
        self.assertIsNone(observer.recheck(log,{},2))
        return job

    def test_recheck_all_after_registry_failure(self):
        self.assertTrue(self.collect([FAIL]).nsi_outage)

    def test_recheck_all_if_denied(self):
        self.assertFalse(self.collect([dict(FAIL,error='HTTP 403')]).nsi_outage)
