"""An independent EAEU reference remains useful when the primary FTS site is up."""
import gzip
import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from libipro import core as c, operator, registry_time as rt, registry_rows as rr, nsi
from tests.test_registry_rows import data
from tests.test_registry_time import sample, memo, body, rows, D


class Together(unittest.TestCase):
    def setUp(self):
        store = tempfile.TemporaryDirectory()
        self.addCleanup(store.cleanup)
        self.home = c.P(store.name).resolve()
        self.report = sample()
        self.report['steps']['classification'].update(state='ok', seen=4, count=3856)
        self.report['steps']['practice']['count'] = 6
        self.entries = rows()[:1]
        self.entries.append([nsi.endpoint('2021',D), 'd'*64, 200, rows()[0][-1]])
        for context in (patch.object(rt.dl,'read_layer',return_value=gzip.compress(b'{}')),
                        patch.object(rt.dl,'check_trace',return_value=dict(sources={'practice':self.entries})),
                        patch.object(rr,'inspect',return_value=data())):
            context.start()
            self.addCleanup(context.stop)

    def test_together(self):
        rt.remember(self.home,self.report,memo(),breakdown=True)
        view=rt.evidence(self.home,self.report)
        self.assertIsInstance(view,dict)
        self.assertEqual(view['countries'],data())
        self.assertEqual(self.report['steps']['classification']['count'],3856)
        self.assertEqual(self.report['steps']['practice']['count'],6)
        self.assertEqual(rr.cache_pins(self.home,self.report), {'c'*64,'d'*64})

    def test_awaiting_review(self):
        self.report['steps']['classification']['state']='review'
        rt.remember(self.home,self.report,memo(),breakdown=True)
        self.assertTrue(rt.evidence(self.home,self.report))

    def test_no_undated_shortcut(self):
        with self.assertRaises(c.Refuse):
            rt.check(body(),self.report)

    def test_no_practice_no_counts(self):
        self.report['steps']['practice']['state']='error'
        rt.remember(self.home,self.report,memo(),breakdown=True)
        self.assertIsNone(rt.evidence(self.home,self.report))

    def test_conflict(self):
        self.report['steps']['practice']['count']=0
        with self.assertRaises(c.Refuse):
            rt.remember(self.home,self.report,memo(),breakdown=True)

    def test_recheck(self):
        rt.remember(self.home,self.report,memo(),breakdown=True)
        changed=data()
        changed['RU']['codes']=2
        with patch.object(rr,'inspect',return_value=changed),self.assertRaises(c.Refuse):
            rt.evidence(self.home,self.report)

    def test_minimum_pins(self):
        self.entries.append([nsi.endpoint('2010',D), 'a'*64, 200, rows()[0][-1]])
        self.assertEqual(rr.cache_pins(self.home,self.report),{'c'*64,'d'*64})


class Budget(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.st=SimpleNamespace(home=c.P(temp.name).resolve())
        self.folder=self.st.home/'cache'
        self.ids=[]
        for i in range(4):
            u='https://eec.eaeunion.org/'+str(i)
            h=c.put(self.folder/'objects'/c.sha(bytes([i])*8),bytes([i])*8)
            m=self.folder/'urls'/(c.sha(u.encode())+'.json')
            c.put(m,dict(url=u,sha=h))
            os.utime(m,(1_700_000_000+i,)*2)
            self.ids.append(h)

    def test_keeps_old_pin(self):
        operator.cache_bound(self.st,16,protect={self.ids[0]})
        self.assertEqual({f.name for f in (self.folder/'objects').iterdir()},
                         {self.ids[0],self.ids[-1]})
        self.assertEqual(len(list((self.folder/'urls').glob('*.json'))),2)

    def test_no_silent_overflow(self):
        with self.assertRaises(c.Refuse):
            operator.cache_bound(self.st,15,protect=set(self.ids[:2]))
        self.assertEqual(len(list((self.folder/'objects').iterdir())),4)

    def test_no_missing_pin(self):
        with self.assertRaises(c.Refuse):
            operator.cache_bound(self.st,16,protect={'f'*64})

    def test_no_stale_pin(self):
        (self.folder/'objects'/self.ids[1]).write_bytes(b'bad')
        with self.assertRaises(c.Refuse):
            operator.cache_bound(self.st,16,protect={self.ids[1]})

    def test_no_arbitrary_path(self):
        with self.assertRaises(c.Refuse):
            operator.cache_bound(self.st,16,protect={'../urls'})
