from unittest import TestCase
from tests.light import *
from libipro.release import Store, announce, all_files, cli, TEST, safe_file, stage_candidate, contrast, reconstruct
from unittest.mock import patch
from contextlib import redirect_stdout
import io,tempfile,shutil,concurrent.futures as cf

class Publication(TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.root=P(temp.name);self.store=Store(self.root,testing=True)
        self.x=tiny()
        self.initial=self.store.initialize(self.x)
        self.y=tiny('2026-12-22','6%')
    def key(self,y=None):
        return stage_candidate(self.root,y or self.y,self.store.active(),channel='test').name
    def publication(self,db=None):return self.store.publish(self.key(db))
    def high(self):return tiny('2026-12-22','11%')
    def test_normal(self):
        r=self.publication()
        self.assertEqual((r['state'],r['release']),('published',2))
        self.assertEqual(self.store.active(),self.y)
        self.assertIn('5% → 6%',announce(r))
    def test_same(self):
        r=self.publication(self.x)
        self.assertEqual(r['state'],'unchanged')
        self.assertEqual(self.store.current(),self.initial)
    def test_high(self):
        key=self.key(self.high());p=self.store.publish(key)
        self.assertIn('Ждёт подтверждения',announce(p));self.assertEqual(self.store.current(),self.initial)
        q=self.store.publish(key,approved=p['request'],by='reviewer')
        self.assertEqual(q['state'],'published');self.assertEqual(self.store.active(),self.high())
    def test_reject_approval(self):
        k=self.key(self.high());self.store.publish(k)
        self.assertRaises(Refuse,self.store.publish,k,approved='a'*64,by='reviewer')
        self.assertEqual(self.store.active(),self.x)
    def test_reject_empty(self):
        k=self.key(self.high());p=self.store.publish(k)
        self.assertRaises(Refuse,self.store.publish,k,approved=p['request'],by='')
    def test_invalid_is_not_reviewable(self):
        self.y['items']['1234567890']['rates'][0]['value']='999%'
        self.assertRaises(Refuse,self.publication)
        self.assertEqual(self.store.current(),self.initial)
    def test_alert_is_not_reviewable(self):
        self.y['sourceIndex']['alerts']={'a':{'reason':'акт','title':'метка','docs':[]}}
        self.y['coverage']['amountDates']=[]
        k=self.key();p=self.store.publish(k)
        self.assertEqual(p['state'],'blocked')
        p=self.store.publish(k,approved=p['request'],by='reviewer')
        self.assertEqual(p['state'],'blocked')
        self.assertEqual(self.store.active(),self.x)
    def test_rollback(self):
        self.publication();self.publication(tiny('2026-12-23','7%'))
        z=self.store.rollback('2026-12-21')
        self.assertEqual((z['release'],self.store.active()),(4,self.x))
        z=self.store.rollback(digest(self.y))
        self.assertEqual((z['release'],self.store.active()),(5,self.y))
    def test_rollback_ambiguous(self):
        k=self.key(tiny(value='4%'));q=self.store.publish(k)
        self.store.publish(k,by='expert',approved=q['request'])
        self.assertRaises(Refuse,self.store.rollback,'2026-12-21')
        self.assertRaises(Refuse,self.store.rollback,digest(self.x)[:4])
        self.store.rollback(digest(self.x)[:17])
        self.assertEqual(self.store.active(),self.x)
    def test_branch(self):
        self.publication()
        k=self.key(tiny('2026-12-23','19%'));p=self.store.publish(k)
        self.store.rollback(self.initial['head'])
        self.assertRaises(Refuse,self.store.publish,k,by='reviewer',approved=p['request'])
        z=self.key(tiny('2026-12-24','7%'));q=self.store.publish(z)
        self.assertIn('after-rollback',q['tags'])
        self.store.publish(z,by='expert',approved=q['request'])
        m=self.store.current()
        self.assertIn('full',m['versions'][-1]);self.assertNotIn('delta',m['versions'][-1])
        self.assertEqual(reconstruct(self.store.pub,m,digest(self.y)),self.y)
    def test_race(self):
        keys=[self.key(tiny('2026-12-22',s))for s in ('6%','7%')]
        with cf.ThreadPoolExecutor(2)as pool:
            result=[pool.submit(self.store.publish,k)for k in keys]
        self.assertEqual(sum(f.exception()is None for f in result),1)
        self.assertEqual(self.store.current()['release'],2)
    def test_failure_after_objects(self):
        k=self.key()
        with patch.object(self.store,'verify_feed',side_effect=OSError('место исчерпано')):
            self.assertRaises(OSError,self.store.publish,k)
        self.assertEqual(self.store.current(),self.initial)
        self.assertEqual(self.store.publish(k)['state'],'published')
    def test_bad_manifest(self):
        put(self.store.meta,{**self.initial,'release':56})
        self.assertRaises(Refuse,self.store.current)
    def test_path(self):
        for x in ('a','../candidates/',None,'foo'+'f'*70):
            self.assertRaises(Refuse,self.store.examine,x)
    def test_empty_export(self):
        self.publication();dst=self.root/'output'
        self.store.export(dst)
        self.assertEqual(reconstruct(dst,read(dst/'manifest.json')),self.y)
        self.assertRaises(Refuse,self.store.export,dst)
        self.assertTrue(read(dst/'manifest.json')['simulation'])
        self.assertFalse((dst/'checks').exists())
    def test_channel(self):
        self.assertRaises(Refuse,Store(self.root).initialize,self.x)
        self.assertRaises(Refuse,Store(self.root).publish,self.key())
    def test_retain(self):
        for i in range(1,63):self.publication(tiny(shift(self.x['asOf'],i),'5%'))
        m=self.store.current()
        self.assertEqual(len(m['versions']),60)
        self.assertEqual(m['versions'][0]['asOf'],shift(self.x['asOf'],3))
        self.assertIn('full',m['versions'][0])
        self.assertRaises(Refuse,self.store.rollback,self.x['asOf'])
        self.store.rollback(m['versions'][0]['id'])
        dest=self.root/'site'
        out=self.store.export(dest)
        self.assertEqual({str(f.relative_to(dest))for f in dest.rglob('*.gz')},all_files(out))
        for row in out['versions']:self.assertEqual(digest(reconstruct(dest,out,row['id'])),row['id'])
    def test_cancel_fault(self):
        k=self.key()
        for folder in ('diff','deltas','snapshots','checks'):
            p=next((self.store.folder(k)/folder).glob('*.gz'))
            src=p.read_bytes()
            put(p,b'\x1f\x8bxxx')
            with self.assertRaises((ValueError,EOFError,OSError)):self.store.publish(k)
            self.assertEqual(self.store.current(),self.initial)
            put(p,src)
    def test_wrong_description(self):
        k=self.key()
        put(self.store.folder(k)/'changelog.md','unrelated')
        self.assertRaises(Refuse,self.store.publish,k)
    def test_initial_has_no_network(self):
        with patch('urllib.request.urlopen',side_effect=AssertionError):
            self.store.initialize(self.x)
        self.assertEqual(self.store.current()['release'],1)
