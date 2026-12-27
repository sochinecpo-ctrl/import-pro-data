from unittest import TestCase
from unittest.mock import patch
from types import SimpleNamespace
from libipro import preferences as law
from libipro.core import Refuse,read,sha,ROOT
from libipro.collect import Collector,seed
from libipro import release
from libipro.fetch import Download
import inspect
class PreferenceControl(TestCase):
    def setUp(self):
        self.items=law.index()
        self.db={'sourceIndex':{'sources':{'agreements':law.expected()}}}
        self.lookup={entry[4][0]:entry[1] for entry in self.items}
    def test_in_release(self):
        self.assertIn('preferences.confirm(',inspect.getsource(release.certificate))
    def test_collect_called(self):
        self.assertIn('self.preferences',inspect.getsource(Collector.run))
    def test_snapshot(self):
        self.assertTrue(law.confirm(self.db,self.lookup))
        self.assertEqual(len(self.lookup),20)
        self.assertEqual(sum(r[3] for r in self.items),1485)
    def test_each_paper_required(self):
        for k in self.lookup:
            q=dict(self.lookup);q.pop(k)
            with self.subTest(key=k):
                self.assertRaises(Refuse,law.confirm,self.db,q)
    def test_each_paper_checksum(self):
        for k in self.lookup:
            q=dict(self.lookup);q[k]='0'*64
            with self.subTest(key=k):self.assertRaises(Refuse,law.confirm,self.db,q)
    def test_reports(self):
        for v in [None,{},dict(law.expected(),files=19),dict(law.expected(),changed=['VN']),dict(law.expected(),digest='1'*64)]:
            self.db['sourceIndex']['sources']['agreements']=v
            self.assertRaises(Refuse,law.confirm,self.db,self.lookup)
    def test_wrong_config(self):
        self.items[0][3]+=1
        with patch.object(law,'read',return_value=self.items):
            self.assertRaises(Refuse,law.index)
    def test_truncated_pdf(self):
        for raw in [b'',b'<!DOCTYPE html>',b'%PDF-X\n']:
            _,h,n,pages,(url,),kind,k=self.items[0]
            x=SimpleNamespace(url=url,status=200,read=lambda:raw,size=len(raw),sha=sha(raw))
            with patch.object(law,'index',return_value=self.items[:1]):
                self.assertRaises(Refuse,law.inspect,SimpleNamespace(batch=lambda urls:{url:x}),self.fail)
    def test_initial_failed_fetch(self):
        self.assertRaises(Refuse,law.inspect,SimpleNamespace(batch=lambda urls:{}),self.fail)
    def test_bad_address_or_status(self):
        for status,url in [(403,self.items[0][4][0]),(200,'https://eec.eaeunion.org/bad.pdf')]:
            x=SimpleNamespace(url=url,status=status)
            self.assertRaises(Refuse,law.inspect,SimpleNamespace(batch=lambda urls:{u:x for u in urls}),self.fail)
    def test_complete_replacement_holds(self):
        raw=b'%PDF-1.6\nchanged on purpose, no legal meaning\n%%EOF'
        def make(url):
            return SimpleNamespace(url=url,status=200,read=lambda:raw,size=len(raw),sha=sha(raw))
        client=SimpleNamespace(batch=lambda urls:{u:make(u)for u in urls})
        notices=[]
        report=law.inspect(client,lambda *a:notices.append(a))
        self.assertEqual(len(report['changed']),20)
        self.assertEqual(len({n[0]for n in notices}),20)
        self.db['sourceIndex']['sources']['agreements']=report
        self.assertRaises(Refuse,law.confirm,self.db,self.lookup)
    def test_collection_writes_alert(self):
        state=seed()
        c=Collector(SimpleNamespace(),state,state['asOf'])
        def trap(client,alert):
            alert('agreement-MN','test','re-check')
            return dict(law.expected(),changed=['MN'])
        with patch.object(law,'inspect',trap):c.preferences()
        self.assertIn('agreement-MN',c.issues)
        self.assertEqual(c.stats['agreements']['changed'],['MN'])

