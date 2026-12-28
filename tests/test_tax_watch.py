"""All copies are synthetic. Neither channel can refresh a rate in these tests."""
from copy import deepcopy
from itertools import product
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from libipro import core as c, portal as p, federal, tax_watch as tw, crosscheck
from tests.test_portal import run,card,sample,event,BEGIN,DAY

class PublicComparison(TestCase):
    def setUp(self):
        self.log=sample()
        self.pins=deepcopy(tw.locked())
        self.keys=sorted(self.pins)
        self.table={k:[v[0],1] for k,v in self.pins.items()}
        self.section=dict(sample=self.keys)
        self.obs={k:v[:3] for k,v in self.pins.items()}
        self.tax={'index':{'start':'2026-07-01','newest':DAY,'tax':[
            [DAY,v[3],v[4],100+i] for i,v in enumerate(self.pins.values())]}}
        self.view=dict(taxCopies=self.obs,sections={'tax':self.section})

    def test_all_four_match(self):
        x=tw.summary(self.view,self.tax)
        self.assertEqual(x,{k:['same','same']for k in self.keys})
        self.assertEqual(len(tw.details(self.view,self.tax)),4)

    def test_prior_three_and_new_law(self):
        old=self.keys[:3]
        subset={'taxCopies':{k:self.obs[k] for k in old},'sections':{'tax':{'sample':old}}}
        self.assertEqual(tw.summary(subset,self.tax),{k:['same','same']for k in old})
        self.assertEqual(tw.PINS[self.keys[-1]][3],'449')
        self.assertEqual(tw.gazette(self.keys[-1],{'index':None}),'waiting')
        self.assertTrue(all('Без изменения ставки' in s for s in tw.details(self.view,self.tax)))

    def test_no_other_list(self):
        self.assertEqual(tw.summary({},self.tax),{})
        self.assertEqual(tw.details({},self.tax),[])
        self.assertFalse(tw.selected({'sample':['0001202612200002']}))

    def test_nonoverlap(self):
        from libipro import bulletin_watch
        self.assertFalse(self.pins.keys() & crosscheck.reference()['pdf'].keys())
        self.assertFalse(self.pins.keys() & bulletin_watch.locked().keys())
        self.assertFalse(self.pins.keys() & federal.ANCHORS.keys())

    def test_waits_for_dated_official_record(self):
        for idx in (None,dict(self.tax['index'],newest='2026-12-16'),dict(self.tax['index'],start='2027-01-01')):
            for k in self.keys:
                self.assertEqual(tw.gazette(k,dict(index=idx)),'waiting')

    def test_identity(self):
        for i,k in enumerate(self.pins):
            row=self.tax['index']['tax'][i]
            for n,value,expected in [(0,'2026-12-16','different'),(0,'2025-12-28','missing'),
                                     (1,'999','missing'),(2,'3'*64,'different'),(3,54545,'same')]:
                change=deepcopy(self.tax)
                change['index']['tax'][i][n]=value
                self.assertEqual(tw.gazette(k,change),expected)
            ambiguous=deepcopy(self.tax)
            ambiguous['index']['tax'].append(row)
            self.assertEqual(tw.gazette(k,ambiguous),'different')

    def test_bad_record(self):
        for key in self.keys:
            h,n,v=self.obs[key]
            for invalid in (None,'',{},[h],[h,n],['abc',n,v],[h,-1,v],[h,0,v],[h,1,None],
                    [h,True,v],[h,n+1,'1'*64],[h,n-1,v],[h,n,v,'extra'],['0'*64,n,v],
                    [h,False,None],[h,n,'Z'*64]):
                with self.subTest(key=key,case=str(invalid)[:8]),self.assertRaises(c.Refuse):
                    tw.compare(dict(self.obs,**{key:invalid}),self.section)
        for invalid in ({},[],None,dict(self.obs,extra=[])):
            with self.assertRaises(c.Refuse):tw.compare(invalid,self.section)

    def test_title_changed_does_not_request(self):
        for key in self.keys:
            calls=[]
            def reader(path,cap):
                calls.append(path)
                return b'x'
            table={key:['2'*64,1]}
            part=dict(sample=[key])
            z=tw.observe(table,part,reader)
            self.assertEqual(tw.compare(z,part,table),{key:'title'})
            self.assertFalse(calls)
            with self.assertRaises(c.Refuse):tw.compare(z,part,self.table)

    def test_offline_reader(self):
        for payload in (ValueError('bad'),b'',b'note','receipt',None):
            calls=[]
            def reader(u,size):
                calls.append((u,size))
                if isinstance(payload,Exception):raise payload
                return payload
            z=tw.observe(self.table,self.section,reader)
            self.assertEqual(calls,[(p.DOC+k,self.pins[k][1])for k in self.keys])
            self.assertEqual(set(tw.compare(z,self.section,self.table).values()),{'different'if payload==b'note'else 'unread'})

    def test_checksum_pins(self):
        with patch.dict(tw.PINS,extra=[]),self.assertRaises(c.Refuse):tw.locked()

    def test_old_observations(self):
        with TemporaryDirectory()as td:
            obj=run(td,keys=['tax'])
            self.assertNotIn('taxCopies',obj)
            self.assertEqual(p.evidence(td,sample()),obj)
            with self.assertRaises(c.Refuse):p.check(dict(obj,taxCopies=self.obs),sample())

    def test_response_shape(self):
        for key in self.keys:
            with TemporaryDirectory()as td:
                calls=[]
                def fetch(path,cap,end):
                    calls.append(path);return card('tax',key)
                obj=run(td,read=fetch,keys=['tax'])
                self.assertEqual(len(calls),2)
                self.assertEqual(tw.summary(obj,self.tax),{key:['title','same']})
                self.assertFalse(obj['authority'])
                self.assertEqual(p.evidence(td,sample()),obj)
                path=p.file(td,sample())
                doc=c.read(path)
                with self.assertRaises(c.Refuse):
                    p.reconcile(dict(doc,taxCopies={key:self.obs[key]}),sample(),crosscheck.reference(),p.read_locks())
                del doc['pairs']
                with self.assertRaises(c.Refuse):p.reconcile(doc,sample(),crosscheck.reference(),p.read_locks())

    def test_complete_comparison(self):
        key=self.keys[0]
        payload=b'archived copy; no legal force'
        matched=p.catalogue('tax',DAY,lambda *args:card('tax',key))
        pins=deepcopy(self.pins)
        pins[key][:3]=[matched['titles'][key][0],len(payload),c.sha(payload)]
        for result,status in [(payload,'same'),(b'other','different'),(TimeoutError(),'unread')]:
            calls=[]
            def reader(path,cap,end):
                calls.append(path)
                if path.startswith(p.DOC):
                    self.assertEqual(path,p.DOC+key)
                    self.assertEqual(cap,len(payload))
                    if isinstance(result,Exception):raise result
                    return result
                return card('tax',key)
            with TemporaryDirectory()as td,patch.object(tw,'PINS',pins),patch.object(tw,'LOCK',c.digest(pins)):
                d=run(td,read=reader,keys=['tax'])
                self.assertEqual(len(calls),3)
                self.assertFalse(d['authority'])
                self.assertEqual(d['method'],'http')
                self.assertEqual(tw.summary(d,self.tax),{key:[status,'same']})
                self.assertEqual(p.evidence(td,sample()),d)

    def test_no_result_from_absent_ids(self):
        other={'tax':None}
        for sec in ({},other,dict(tax={'sample':[]})):
            with self.assertRaises(c.Refuse):p.check({'taxCopies':self.obs,'sections':sec},sample())

    def test_limited_requests(self):
        with patch('urllib.request.build_opener')as client:
            for k,target in self.pins.items():
                for problem,cap in ((k+'0',target[1]),(k,target[1]+1),(k,target[1]-1),('abc',3)):
                    with self.assertRaises(c.Refuse):p.get(p.DOC+problem,cap,2e10)
            client.assert_not_called()
