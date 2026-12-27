from libipro.ledger import *
from libipro.pipeline import stage_candidate
from tests.light import tiny
import unittest,tempfile
class Differences(unittest.TestCase):
    def setUp(self):
        self.base=tiny();self.next=tiny('2026-12-22','6.5%')
        self.p=patch(self.base,self.next)
    def test_roundtrip(self):
        old=copy.deepcopy(self.base)
        self.assertEqual(self.next,apply(self.base,self.p));self.assertEqual(self.base,old)
    def test_change_reason(self):
        v=contrast(self.base,self.next)
        self.assertEqual(len(v),1);self.assertEqual((v[0]['before'],v[0]['after']),('5%','6.5%'))
        self.assertIn('eec.eaeunion.org',v[0]['url'])
    def test_zero_rate(self):
        zero=tiny('2026-12-22','0%')
        self.assertEqual(contrast(self.base,zero)[0]['after'],'0%')
    def test_empty(self):
        update=tiny('2026-12-22')
        self.assertEqual(contrast(self.base,update),[])
    def test_insert_delete(self):
        d=tiny();d['items']={}
        for left,right in ((self.next,d),(d,self.next)):
            self.assertEqual(apply(left,patch(left,right)),right)
            self.assertEqual(contrast(left,right)[0]['kind'],'code')
    def test_duplicate(self):
        x=self.p['maps']['items']
        x.extend(x)
        with self.assertRaises(Refuse):apply(self.base,self.p)
    def test_wrong_parent(self):
        with self.assertRaises(Refuse):apply(self.next,self.p)
    def test_wrong_target(self):
        self.p['to']='0'*64
        with self.assertRaises(Refuse):apply(self.base,self.p)
    def test_metadata(self):
        self.p['metadata']['items']={}
        with self.assertRaises(Refuse):apply(self.base,self.p)
    def test_date_back(self):
        with self.assertRaises(Refuse):meta_pack(self.base,self.next)
    def test_file_tamper(self):
        a,b,_=meta_pack(self.next,self.base)
        for k in ('full','delta','diff'):
            desc=a[k]
            for bad in (b[desc['path']][:-1],b[desc['path']]+b'0'):
                with self.assertRaises(Refuse):unpack(desc,bad)
    def test_deterministic(self):
        self.assertEqual(meta_pack(self.next,self.base),meta_pack(self.next,self.base))
    def test_big(self):
        with self.assertRaises(Refuse):wire(2**54)
        with self.assertRaises(Refuse):wire({'constructor':0})
        with self.assertRaises(Refuse):wire(float('nan'))
    def test_no_overwrites(self):
        with tempfile.TemporaryDirectory()as root:
            a=stage_candidate(root,self.next,self.base,channel='test')
            b=stage_candidate(root,self.next,self.base,channel='test')
            self.assertEqual(a,b);self.assertTrue(read(a/'manifest.json')['staging'])
            with self.assertRaises(Refuse):put(a/'manifest.json',b'{}',immutable=True)
    def test_pages(self):
        with tempfile.TemporaryDirectory()as tmp:
            with self.assertRaises(Refuse):safe_file(tmp,'../wrong.json')
            with self.assertRaises(Refuse):safe_file(tmp,'https://eec.eaeunion.org/x.html')
    def test_age(self):
        seq=[];prior=None;objects={}
        with tempfile.TemporaryDirectory() as tmp:
            for i in range(75):
                db=tiny(shift('2026-10-25',i),str(i%10)+'%')
                x,files,_=meta_pack(db,prior);seq.append(x)
                for name,b in files.items():put(P(tmp)/name,b,immutable=True)
                objects[x['id']]=db;prior=db
            hist=public_history(seq);m=manifest(hist)
            self.assertEqual(len(hist),60)
            self.assertEqual(m['head'],seq[-1]['id'])
            self.assertTrue('full' in hist[0])
            for i,e in enumerate(hist):
                self.assertEqual(reconstruct(tmp,m,e['id']),objects[e['id']])
                if i:self.assertTrue('delta'in e)
                if dt.date.fromisoformat(e['asOf']).weekday()==0:self.assertTrue('full'in e)
            with self.assertRaises(Refuse):reconstruct(tmp,m,seq[0]['id'])
            hist[-1]['changes']+=1
            with self.assertRaises(Refuse):reconstruct(tmp,m)
if __name__=='__main__':unittest.main()

