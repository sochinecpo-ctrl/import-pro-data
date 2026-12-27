from unittest import TestCase
from unittest.mock import patch
from types import SimpleNamespace
import copy
from libipro.register import *

class PublishedTable(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.locks=read(ROOT/'data/published-locks.json.gz')
        cls.sample=read(ROOT/'tests/fixtures/eec-register.json.gz')
        cls.measures=read(ROOT/'data/catalogue.json.gz')['measures']
        cls.when='2026-12-22'
    def setUp(self):
        self.snap=copy.deepcopy(self.sample)
        self.db={'asOf':self.when,'measures':copy.deepcopy(self.measures),'coverage':{'registry':'partial'},
                 'sourceIndex':{'sources':{'defense':{}},'alerts':{}}}
        self.group=self.db['sourceIndex']['sources']['defense']
    def parse(self):
        return summarize(self.snap,self.when)
    def attach(self):
        c=check(self.snap,self.db,self.locks)
        self.group['publicRegister']=c
        return c
    def test_all_pages(self):
        self.assertEqual(list(map(len,self.snap['pages'])),[10,10,10,10,6])
        self.assertEqual(len(self.parse()),46)
        self.assertEqual(self.attach()['mismatches'],{})
        self.assertTrue(validate(self.db))
    def test_diff_applied(self):
        a=self.attach();self.assertEqual(a['applied'],27)
        self.assertEqual(self.snap['active'],28)
        self.assertFalse(self.parse()['AD-38']['applied'])
        self.assertTrue(self.parse()['AD-41']['applied'])
    def test_country_and_range(self):
        self.assertEqual(self.parse()['AD-11']['countries'],['Китай','Малайзия'])
        self.assertEqual(self.parse()['SG-1']['countries'],['Все'])
        self.assertEqual(self.parse()['AD-1']['groups'],['7304','7305','7306'])
    def test_hidden_change(self):
        self.snap['pages'][0][0][6]='Лаос'
        self.assertEqual(self.attach()['mismatches'],{'AD-41':['countries']})
        self.assertRaisesRegex(Refuse,'Скрыто',validate,self.db)
        self.db['sourceIndex']['alerts']['registry']={'reason':'Требуется проверка'}
        self.assertTrue(validate(self.db))
    def test_suspension(self):
        self.snap['pages'][0][3][-1]='Применяется'
        self.assertEqual(self.attach()['mismatches'],{'AD-38':['applied']})
    def test_no_downgrade(self):
        self.snap['url']=self.snap['url'].replace('https:','http:')
        self.assertRaisesRegex(Refuse,'адреса',self.parse)
    def test_omitted_page(self):
        self.snap['pages'].pop(2)
        self.assertRaises(Refuse,self.parse)
    def test_duplicate(self):
        self.snap['pages'][0][1]=self.snap['pages'][0][0]
        self.assertRaisesRegex(Refuse,'дубль',self.parse)
    def test_counts(self):
        self.snap['closed']+=1
        self.assertRaisesRegex(Refuse,'счётчик',self.parse)
    def test_end(self):
        self.snap['pages'][0][0][5]='20.12.2026'
        self.assertRaisesRegex(Refuse,'вне указанного',self.parse)
    def test_new_status(self):
        self.snap['pages'][0][0][-1]='?'
        self.assertRaisesRegex(Refuse,'статус',self.parse)
    def test_empty(self):
        self.snap['pages']=[]
        self.assertRaises(Refuse,self.parse)
    def test_no_false_positive(self):
        self.attach()
        self.db['coverage']['registry']='full'
        self.assertRaisesRegex(Refuse,'применимость',validate,self.db)
    def test_no_proof(self):
        self.assertRaisesRegex(Refuse,'контрольной копии',validate,self.db)
    def test_wrong_day(self):
        self.assertRaisesRegex(Refuse,'в другой день',summarize,self.snap,'2026-12-21')
    def test_day_zone(self):
        self.snap['readAt']='2026-12-21T21:00:00+00:00'
        self.assertTrue(self.parse())
        self.snap['readAt']='2026-12-21T20:59:59+00:00'
        self.assertRaises(Refuse,self.parse)
    def test_wrong_digest(self):
        self.attach()['sha256']='1'*64
        self.assertRaisesRegex(Refuse,'изменён',validate,self.db)
    def test_unknown_id(self):
        self.snap['pages'][0][0][0]='AD-111'
        self.assertEqual(self.attach()['mismatches'],{'AD-111':['added'],'AD-41':['missing']})
    def test_incomplete_columns(self):
        self.snap['pages'][0][2].pop()
        self.assertRaisesRegex(Refuse,'восьми',self.parse)
    def test_reorder(self):
        d=self.attach()['sha256']
        self.snap['pages'][0].reverse()
        self.assertEqual(d,self.attach()['sha256'])
    def test_extra_group(self):
        self.snap['pages'][0][0][2]='8450, 8511'
        self.assertEqual(self.attach()['mismatches'],{'AD-41':['groups']})
    def test_duplicate_group(self):
        self.snap['pages'][0][0][2]='8511, 8511'
        self.assertRaisesRegex(Refuse,'Группа',self.parse)
    def test_secret_filter(self):
        with patch.dict(os.environ,{'TELEGRAM_BOT_TOKEN':'test','GITHUB_TOKEN':'test'}),patch('subprocess.run',return_value=SimpleNamespace(returncode=0,stdout=raw(self.sample)))as fn:
            self.assertEqual(capture(),self.sample)
            env=fn.call_args.kwargs['env']
            self.assertFalse(set(env)&{'TELEGRAM_BOT_TOKEN','GITHUB_TOKEN'})
    def test_failure(self):
        with patch('subprocess.run',return_value=SimpleNamespace(returncode=2,stdout=raw(self.sample))):
            with patch('time.sleep')as pause:
                self.assertRaises(Refuse,capture)
                pause.assert_called_once_with(2.5)
    def test_partial_retry(self):
        with patch('subprocess.run',side_effect=[SimpleNamespace(returncode=2,stdout=b''),SimpleNamespace(returncode=0,stdout=raw(self.sample))])as cmd,patch('time.sleep'):
            self.assertEqual(self.sample,capture())
            self.assertEqual(cmd.call_count,2)
    def test_chromium_setup(self):
        for error in [b"browserType.launch: Executable doesn't exist at /home/private/abc",
                      b"browserType.launch: Failed to launch: Error: spawn /User/abc ENOENT",
                      b"Error: Cannot find module 'playwright-core'"]:
            with patch('subprocess.run',return_value=SimpleNamespace(returncode=2,stdout=b'',stderr=error))as launch,patch('time.sleep'):
                with self.assertRaisesRegex(Refuse,'npm ci')as ctx:capture()
                self.assertNotIn('private',str(ctx.exception))
                self.assertNotIn('abc',str(ctx.exception));self.assertEqual(1,launch.call_count)
    def test_other_missing_output(self):
        with patch('subprocess.run',return_value=SimpleNamespace(returncode=0,stdout=b'',stderr=b'open /private/sample.txt'))as launch,patch('time.sleep'):
            with self.assertRaises(Refuse)as ctx:capture()
            self.assertNotIn('private',str(ctx.exception));self.assertEqual(2,launch.call_count)
    def test_executable_precedes_download(self):
        from libipro.collect import Collector,seed
        from libipro.fetch import Download
        with patch('libipro.register.capture',side_effect=Refuse('test-browser')):
            with patch.object(Download,'get',side_effect=AssertionError('premature fetch'))as get:
                trial=Collector(Download(ROOT/'cache'),seed(),self.when)
                self.assertRaisesRegex(Refuse,'test-browser',trial.run)
                get.assert_not_called()
