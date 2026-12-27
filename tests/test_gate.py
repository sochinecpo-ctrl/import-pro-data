from unittest import TestCase
from tests.light import *
from copy import deepcopy
from libipro.collect import seed
from libipro.gate import validate,assess,rate_value,blocked,standard,TEST,REAL
class Fixture(TestCase):
    def setUp(self):
        self.base=tiny()
        self.n=tiny('2026-12-22')
        self.r=self.n['items']['1234567890']['rates'][0]
    def decision(self):return assess(self.n,self.base,policy=TEST)
    def test_base(self):self.assertEqual(self.decision()['state'],'green')
    def test_same_day(self):self.assertEqual(assess(self.base,self.base,policy=TEST)['state'],'unchanged')
    def test_conflict(self):
        a=tiny(value='4%')
        self.assertIn('same-day',assess(a,self.base,policy=TEST)['tags'])
    def test_missing_duty(self):
        self.r['value']=None
        self.assertRaises(Refuse,self.decision)
    def test_over(self):
        self.r['value']='10.001%'
        self.assertIn('rate>5',self.decision()['tags'])
    def test_edge(self):
        self.r['value']='10%'
        self.assertEqual(self.decision()['state'],'green')
    def test_down(self):
        self.base=tiny(value='11%')
        self.assertIn('rate>5',self.decision()['tags'])
    def test_change_unit(self):
        self.r['value']='0.02 EUR за 1 кг'
        self.assertIn('unit',self.decision()['tags'])
    def test_zero(self):
        self.r['value']='0%'
        self.assertEqual(self.decision()['state'],'green')
    def test_remove_all(self):
        self.n['items']={}
        self.assertRaises(Refuse,self.decision)
    def test_duplicate(self):
        item=self.n['items']['1234567890']
        item['rates']*=2
        self.assertRaises(Refuse,self.decision)
    def test_early(self):
        self.n['fx']['effective']='2026-12-23'
        self.assertRaises(Refuse,self.decision)
    def test_stale(self):
        self.n['fx']['effective']='2000-01-01'
        self.assertRaises(Refuse,self.decision)
    def test_dangling(self):
        self.r['docs']=['нет']
        self.assertRaises(Refuse,self.decision)
    def test_advertisement(self):
        self.n['documents']['test']['url']='https://example.com/'
        self.assertRaises(Refuse,self.decision)
    def test_fake_hash(self):
        self.n['documents']['test']['sha256']='ABC'
        self.assertRaises(Refuse,self.decision)
    def test_date(self):
        self.r.update(start='2027-01-01',end='2026-12-31')
        self.assertRaises(Refuse,self.decision)
    def test_foreign(self):
        self.r['codes']=['0000000000']
        self.assertRaises(Refuse,self.decision)
    def test_change_date(self):
        self.r['end']='2026-12-21'
        self.assertRaises(Refuse,self.decision)
    def test_unresolved(self):
        self.n['sourceIndex']['alerts']={'a':{'reason':'Нет нормы','title':'Акт','docs':[]}}
        self.n['coverage']['amountDates']=[]
        self.assertTrue(blocked(self.decision()))
    def test_empty_coverage(self):
        self.n['coverage']['amountDates']=[]
        self.assertRaises(Refuse,self.decision)
    def test_controlled(self):
        self.assertRaises(Refuse,validate,self.n,REAL)
    def test_count(self):
        for i in range(99):
            k=str(9012000000+i)
            for db in self.n,self.base:
                x=deepcopy(db['items']['1234567890']);x['rates'][0]['codes']=[k];db['items'][k]=x
        del self.n['items'][k]
        self.assertNotIn('deletions>1%',self.decision()['tags'])
        del self.n['items']['9012000000']
        self.assertIn('deletions>1%',self.decision()['tags'])
    def test_malformed(self):
        for v in ['','128%','-3%','6.5','None','1 EUR за 0 кг','-2 USD за 1 т','10000 EUR за 1 л','2% + 1 EUR за 1 кг','0002%','nan%','5,2%',' 5%','12%  €/x','0 EUR за 1 л']:
            with self.subTest(v):self.assertRaises(Refuse,rate_value,v)
    def test_valid(self):
        for v in ['0%','99.999%','100%','100 USD за 1 т','0.01 EUR за 1 кг','15% либо 12.5%, но не менее 0.6 EUR за 1 см3, мл','7% плюс 1.5 EUR за 1 шт']:
            with self.subTest(v):rate_value(v)
class Production(TestCase):
    @classmethod
    def setUpClass(cls):cls.db=seed()
    def test_seed(self):validate(self.db,REAL)
    def test_count_fall(self):
        x={**self.db,'items':dict(list(self.db['items'].items())[:9999])}
        self.assertRaises(Refuse,validate,x,REAL)
    def test_no_registry(self):
        x={**self.db,'measures':dict(self.db['measures'])}
        del x['measures']['AD-1']
        self.assertRaises(Refuse,validate,x,REAL)
    def test_missing_act(self):
        x={**self.db,'documents':dict(self.db['documents'])}
        del x['documents']['gr01']
        self.assertRaises(Refuse,validate,x,REAL)
    def test_ambiguous(self):
        x={**self.db,'items':dict(self.db['items'])}
        z=deepcopy(x['items']['7318290001']);x['items']['7318290001']=z
        z['rates'][1]['end']=z['rates'][2]['start']
        self.assertRaises(Refuse,validate,x,REAL)
    def test_no_double_masks(self):
        for m in self.db['measures'].values():
            self.assertEqual(len(m['codes']),len(set(map(text,m['codes']))))

    def test_incomplete_excise(self):
        exc=self.db['measures']['excise2029-39']
        self.assertIsNone(exc['value'])
        self.assertTrue(exc['hold'])
        self.assertEqual(exc['scope'],'reference')
    def test_spurious_rate(self):
        x={**self.db,'items':dict(self.db['items'])}
        item=deepcopy(x['items']['8517130000']);x['items']['8517130000']=item
        item['rates'][0]['value']='1%'
        q=assess(x,self.db)
        self.assertEqual(q['state'],'blocked')
    def test_lost_note(self):
        x={**self.db,'items':dict(self.db['items'])}
        item=deepcopy(x['items']['6102301000']);x['items']['6102301000']=item
        item['rates'].pop()
        self.assertRaises(Refuse,validate,x)
    def test_shifted_date(self):
        x={**self.db,'items':dict(self.db['items'])}
        item=deepcopy(x['items']['6102301000']);x['items']['6102301000']=item
        item['rates'][1]['start']='2026-10-31'
        self.assertRaises(Refuse,validate,x)
    def test_fee_duplicated(self):
        m=self.db['measures']
        x={**self.db,'measures':{**m,'fee2':next(v for v in m.values()if v['kind']=='fee')}}
        self.assertRaises(Refuse,validate,x)
