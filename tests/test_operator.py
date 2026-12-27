from unittest import TestCase
from tests.light import *
from libipro.operator import *
from libipro.pipeline import stage_candidate
from unittest.mock import patch
import tempfile
class Runner(TestCase):
    def setUp(self):
        z=tempfile.TemporaryDirectory();self.addCleanup(z.cleanup)
        self.root=P(z.name)
        self.st=Store(self.root/'state',testing=True)
        self.st.initialize(tiny())
    def test_quarantine_transfer(self):
        y=tiny('2026-12-22','15%')
        k=stage_candidate(self.st.home,y,self.st.active(),channel='test').name
        p=self.st.publish(k)
        safe_copy(self.st.home/'candidates',self.st.home/'review',k)
        self.st.folder(k).rename(self.root/'previous')
        safe_copy(self.st.home/'review',self.st.home/'candidates',k)
        self.assertEqual(self.st.examine(k)[0]['request'],p['request'])
    def test_extra_file(self):
        k=stage_candidate(self.st.home,tiny('2026-12-22','10%'),self.st.active(),channel='test').name
        put(self.st.folder(k)/'other.txt','test')
        self.assertRaises(Refuse,safe_copy,self.st.home/'candidates',self.st.home/'review',k)
    def test_publication_forbidden(self):
        self.assertRaises(Refuse,pages,self.st,self.root/'site',self.root/'test','wrong')
    def test_cache(self):
        c=self.st.home/'cache'
        for i in range(5):
            url='https://eec.eaeunion.org/'+str(i)
            f=put(c/'objects'/sha(bytes([i])*10),bytes([i])*10)
            put(c/'urls'/(sha(url.encode())+'.json'),{'url':url,'sha':f})
        cache_bound(self.st,30)
        self.assertEqual(len(list((c/'objects').iterdir())),3)
        self.assertEqual(len(list((c/'urls').iterdir())),3)
        self.assertEqual(self.st.active(),tiny())
    def test_schedule(self):
        a=(ROOT/'ci/daily.yml.example').read_text()
        self.assertIn("cron: '0 3 * * *'",a)
        self.assertIn('github.event.repository.private == false',a)
        self.assertIn('github.event.repository.default_branch',a)
        self.assertIn('ubuntu-latest',a)
        self.assertNotIn('pull_request',a)
        self.assertNotIn('curl ',a)
        import re
        pins=read(ROOT/'reports/action-pins.json')
        self.assertEqual(set(pins),{'checkout','setup-python','upload-pages-artifact','deploy-pages'})
        uses=re.findall(r'(?m)^\s*-?\s*uses:\s+([^\s#]+)',a)
        self.assertCountEqual(uses,['actions/'+name+'@'+row['digest'] for name,row in pins.items()])
        for name,row in pins.items():
            self.assertRegex(row['digest'],r'^[0-9a-f]{40}$')
            self.assertEqual(row['url'],'https://github.com/actions/'+name+'/releases/tag/'+row['tag'])
            self.assertIn('actions/'+name+'@'+row['digest']+' # '+row['tag'],a)
    def test_job_failure_preserves(self):
        blank=Store(self.root/'normal')
        with patch.object(blank,'current',return_value={'head':'a'*64}),patch('libipro.operator.job',return_value={'state':'error','failures':['broken']}):
            app=self.root/'offline.html';h=put(app,b'hello')
            row,failed=runner(blank,'update','',app,self.root/'site',h,bot=Messenger({}))
            self.assertTrue(failed)
            self.assertFalse(row['exported'])
            self.assertFalse((self.root/'site').exists())
            self.assertNotIn('broken',text(read(blank.home/'joblog.json')))
    def test_wrong_hash(self):
        bad=Store(self.root/'normal')
        app=self.root/'offline.html';put(app,b'bad')
        self.assertRaises(Refuse,runner,bad,'redeploy','',app,self.root/'site','0'*64)
        self.assertFalse(bad.current())

