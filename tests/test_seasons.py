from unittest import TestCase
from unittest.mock import patch
from types import SimpleNamespace
import inspect
from libipro import seasons as law,release
from libipro.collect import Collector,seed
from libipro.core import Refuse,sha,read,ROOT

class PriceGate(TestCase):
    def setUp(self):
        self.data=law.index()
        self.when=self.data['date']
        self.row=self.data['months'][self.when[:7]]
        self.lookup={self.row['link']:self.row['sha']}
        self.receipt=law.expected(self.when)
        self.db={'asOf':self.when,'sourceIndex':{'sources':{'sugar':self.receipt}}}

    def test_receipt_must_be_checked(self):
        self.assertIn('seasons.confirm(',inspect.getsource(release.certificate))

    def test_collect_called(self):
        self.assertIn('self.seasons',inspect.getsource(Collector.run))

    def test_december(self):
        self.assertEqual(self.when,'2026-12-21')
        self.assertEqual(self.receipt['reference'],'2026-10')
        self.assertEqual(self.receipt['cents'],44574)
        self.assertTrue(law.confirm(self.db,self.lookup))

    def test_next_month(self):
        r=law.expected('2027-01-01')
        self.assertEqual((r['reference'],r['cents']),('2026-11',40083))
        self.assertNotEqual(self.receipt,r)
        self.assertEqual(law.expected('2026-12-01'),law.expected('2026-12-31'))

    def test_date_boundaries(self):
        for d,e in (('2024-04-30','2024-02'),('2026-01-01','2025-11'),('2027-02-28','2026-12'),
                    ('2026-12-31','2026-10'),('2028-03-01','2028-01'),('2028-02-29','2027-12')):
            self.assertEqual(law.observed_month(d),e)
        for d in ['2026-02-29','2026-09-31','2026-1-01','2027-01-01T00:00:00Z',None]:
            self.assertRaises(Refuse,law.observed_month,d)

    def test_unknown_period_rejected(self):
        notices=[]
        x=law.inspect(None,lambda *a:notices.append(a),'2027-02-02')
        self.assertEqual(x,{'month':'2027-02','reference':'2026-12','changed':['missing']})
        self.assertEqual(len(notices),1)
        self.assertIn('2026-12',notices[0][2])
        self.assertRaises(Refuse,law.expected,'2027-02-02')
        self.assertRaises(Refuse,law.confirm,dict(self.db,asOf='2027-02-01'),self.lookup)

    def test_all_current_receipts(self):
        for month,meta in self.data['months'].items():
            f=month+'-01'
            r=law.expected(f)
            self.assertEqual(r['month'],month)
            self.assertTrue(law.confirm({'asOf':f,'sourceIndex':{'sources':{'sugar':r}}},
                                        {meta['link']:meta['sha']}))

    def test_all_fields_and_lookup(self):
        for k in self.receipt:
            for v in (None,False,'',0.0,[],{}):
                if v==self.receipt[k]:continue
                with self.subTest(field=k,value=v):
                    self.db['sourceIndex']['sources']['sugar']=dict(self.receipt,**{k:v})
                    self.assertRaises(Refuse,law.confirm,self.db,self.lookup)
        self.db['sourceIndex']['sources']['sugar']=self.receipt
        self.assertRaises(Refuse,law.confirm,self.db,{})
        self.assertRaises(Refuse,law.confirm,self.db,{self.row['link']:'a'*64})
        self.assertRaises(Refuse,law.confirm,dict(self.db,asOf='2026-11-30'),self.lookup)

    def test_integrity(self):
        for key in ('months','files','codes','date','monitor','outcomes','law'):
            x=dict(self.data)
            x.pop(key)
            with patch.object(law,'read',return_value=x):
                self.assertRaises(Refuse,law.index)

    def client(self,b,status=200,extra=None):
        def get(url):
            self.assertEqual(url,self.row['link'])
            x=dict(url=url,status=status,read=lambda:b,size=len(b),sha=sha(b))
            x.update(extra or {})
            return SimpleNamespace(**x)
        return SimpleNamespace(get=get)

    def test_changed_document(self):
        b=b'%PDF-1.6\nchanged on purpose, no legal meaning\n%%EOF'
        for status in (200,304):
            notices=[]
            report=law.inspect(self.client(b,status),lambda *a:notices.append(a),self.when)
            self.assertEqual(report['changed'],['2026-12'])
            self.assertEqual(len(notices),1)
            self.db['sourceIndex']['sources']['sugar']=report
            self.assertRaises(Refuse,law.confirm,self.db,self.lookup)

    def test_reject_faulty_source(self):
        b=b'%PDF-1.6\ninvalid\n%%EOF'
        for raw in (b'',b'<!DOCTYPE html>',b'%PDF-X\n',b'no bytes %%EOF'):
            self.assertRaises(Refuse,law.inspect,self.client(raw),self.fail,self.when)
        for bad in ({'url':self.row['link']+'1'},{'size':0},{'sha':'0'*64},{'status':503}):
            self.assertRaises(Refuse,law.inspect,self.client(b,extra=bad),self.fail,self.when)

    def test_collection_writes_alert(self):
        state=seed()
        c=Collector(SimpleNamespace(),state,state['asOf'])
        def trap(client,alert,when):
            self.assertEqual(when,state['asOf'])
            alert('sugar-'+when[:7],'test','re-check')
            return dict(law.expected(when),changed=[when[:7]])
        with patch.object(law,'inspect',trap):c.seasons()
        self.assertIn('sugar-'+state['asOf'][:7],c.issues)
        self.assertEqual(c.stats['sugar']['changed'],[state['asOf'][:7]])

