"""No external calls. Reproduction of partial outages, receipts, versioning and exported state."""
from libipro.core import *
from libipro.fetch import Download, Fetch
from libipro import dailylog as status, supplement as sx, sweep, seasons, practice_delta as diff, distribute, operator, daily
from unittest import TestCase
from unittest.mock import patch
from types import SimpleNamespace
import copy,itertools,subprocess
DAY='2026-12-27'
AT='2026-12-27T03:12:34+00:00'
HEAD=sha(b'approved')
DOC='https://eec.eaeunion.org/'
FIX=ROOT/'tests/fixtures/cloud'

def receipt(key,*,at=AT,response=200):
    return {'url':DOC+key,'status':response,'sha':sha(key.encode()),'receivedAt':at,'checkedAt':at,'size':96}
def sample(name,day):
    return {'what':name,'stamp':day}
def stub_asset(obj,day,name):
    # This stub is only for journal fault tests. Full NSI is tested separately below.
    b=raw(obj);encoded=compressed(b);h=sha(encoded)
    return dict(kind=name,bytes=len(encoded),rawBytes=len(b),asOf=day,sha256=h,rawSha256=sha(b),content=sha(b),
                path='supplements/'+name+'-'+h+'.json.gz'),encoded

class Work(TestCase):
    def setUp(self):
        z=tempfile.TemporaryDirectory()
        self.addCleanup(z.cleanup)
        self.home=P(z.name)
    def stamp(self):
        t=patch.object(status,'now',return_value=AT)
        self.addCleanup(t.stop)
        self.clock=t.start()
        p=patch.object(sx,'add_resource',side_effect=stub_asset)
        self.addCleanup(p.stop)
        p.start()
    def run_checks(self,failed=(),alert=(),start=None,at=AT,epoch=DAY,tariff_count=1):
        self.clock.return_value=at
        job=SimpleNamespace(client=SimpleNamespace(events=[],custom=True),issues={})
        ran=[]
        j=status.Journal(self.home,epoch,HEAD,2,previous=start)
        def plan(k):
            def _take():
                ran.append(k)
                if k in failed:raise ConnectionError('LOCAL ONLY · private raw response')
                if k in alert:job.issues[k]='raw terms'
                job.client.events.append(receipt(k,at=at,response=304 if k=='acts' else 200))
                return (tariff_count if k=='tariff'else 1),sample(k,epoch)
            return _take
        bad=sweep.process(j,job,{k:plan(k)for k in status.STEPS})
        self.assertEqual(list(status.STEPS),ran)
        self.assertEqual(set(failed),set(bad))
        self.assertEqual(set(j.faults),set(bad))
        for k,r in j.body['steps'].items():
            f=k in failed;a=k in alert
            self.assertEqual(r['state'],'error'if f else'review'if a else'ok')
            self.assertEqual(r['count'],0 if f or a else tariff_count if k=='tariff'else 1)
            self.assertEqual(r['reason'],'network'if f else'change' if a else'')
            self.assertEqual(r['reused'],int(k=='acts'and not f))
        if failed or alert:self.assertRaises(Refuse,j.seal,'published',HEAD)
        log=j.seal('error'if failed else'review'if alert else'published',HEAD)
        self.assertNotIn('private raw response',text(log))
        self.assertNotIn('raw terms',text(log))
        return j

class Partial(Work):
    def setUp(self):
        super().setUp();self.stamp()
    def test_combinations(self):
        cases=0
        for n in (1,2):
            for failed in itertools.combinations(status.STEPS,n):
                with self.subTest(failed=failed):
                    j=self.run_checks(failed,start={})
                    self.assertEqual(set(j.body['layers']),{v for k,v in status.LAYERS.items()if k not in failed})
                    self.assertTrue(all(j.body['steps'][k]['last']is None for k in failed))
                    cases+=1
        self.assertEqual(cases,120)
    def test_never_promote_alerts(self):
        for k in status.STEPS:
            with self.subTest(k=k):self.run_checks(alert=(k,),start={})
    def test_yesterday_success_is_not_today(self):
        old=self.run_checks(start={},at='2026-12-26T04:22:11+00:00',epoch='2026-12-26').body
        issue=self.run_checks(['practice','fx','acts'],['quota'],start=old)
        self.assertEqual('2026-12-26',issue.body['layers']['practice']['asOf'])
        self.assertEqual('2026-12-26',issue.body['layers']['exchange']['asOf'])
        self.assertEqual('2026-12-26',issue.body['layers']['quotas']['asOf'])
        self.assertEqual(DAY,issue.body['layers']['sugar']['asOf'])
        self.assertEqual('2026-12-26T04:22:11+00:00',issue.body['steps']['acts']['last'])
        dst=self.home/'private-dist'
        paths=status.for_web(self.home,dst,{'head':HEAD})
        self.assertEqual(len(paths),6)
        self.assertEqual(read(dst/'manifest.json')['sync'],issue.body)
        self.assertEqual(paths|{'manifest.json'},{p.relative_to(dst).as_posix()for p in dst.rglob('*')if p.is_file()})
        self.assertTrue(all((self.home/p).read_bytes()==(dst/p).read_bytes()for p in paths))
        self.assertRaises(Refuse,status.for_web,self.home,dst,{'head':'1'*64})
        ok=self.run_checks(start=issue.body).body
        self.assertTrue(all(v['asOf']==DAY for v in ok['layers'].values()))
        keep=self.home/'supplements'/'readme.json.gz'
        put(keep,{'keep':True})
        status.trim(self.home)
        self.assertEqual(7,len(list(keep.parent.iterdir())))
        self.assertTrue(keep.exists())
    def test_no_success_from_bad_time_or_missing_receipts(self):
        for events,why in [([], 'missing'),([receipt('a',at='2026-12-26T16:03:00+00:00')],'clock'),
                ([{**receipt('a'),'size':0}],'clock'),([{**receipt('a'),'sha':'no'}],'clock')]:
            j=status.Journal(self.home,DAY,HEAD,1)
            j.record('tariff','ok',events,1)
            self.assertEqual(why,j.faults['tariff'])
            self.assertRaises(Refuse,j.record,'tariff','ok',events,1)
            self.assertRaises(Refuse,j.seal,'error',HEAD)
    def test_broken_resource_not_published(self):
        b=self.run_checks(start={}).body
        info=b['layers']['practice'];p=self.home/info['path']
        c=p.read_bytes()
        p.write_bytes(c[:-1])
        self.assertRaises(Refuse,status.for_web,self.home,self.home/'site',{'head':HEAD})
        self.assertFalse((self.home/'site/manifest.json').exists())
        p.unlink()
        x=self.home/'replacement';x.write_bytes(c);p.symlink_to(x)
        self.assertRaises(Refuse,status.read_layer,self.home,info,'practice')
    def test_anti_tamper(self):
        src=self.run_checks(start={}).body
        def refuse(path,value):
            a=copy.deepcopy(src);target=a
            *fields,last=path.split('.')
            for k in fields:target=target[k]
            if value is ...:del target[last]
            else:target[last]=value
            with self.subTest(path=path,value=value):self.assertRaises((ValueError,TypeError),status.valid,a,HEAD)
        for k in status.STEPS:
            for field,value in [('seen',0),('count',True),('reason','other'),('checked',AT[:10]),('state','review'),
                                ('reused',12),('last',None),('evidence','')]:
                refuse('steps.'+k+'.'+field,value)
            refuse('steps.'+k,...)
        for name in status.LAYERS.values():
            for field,value in [('bytes',0),('rawBytes',48_000_001),('kind','extra'),('sha256','1'*64),
                                 ('rawSha256','xxx'),('path','../local'),('asOf','2026-12-31'),('content','x')]:
                refuse('layers.'+name+'.'+field,value)
            refuse('layers.'+name,...)
        for k,v in [('format','another'),('attempt',0),('attempt',5),('head','6'*64),('day','2026-02-29'),
                    ('at','2026-12-28T11:00:00+00:00'),('at',AT[:-6]+'Z'),('status','test')]:
            refuse(k,v)
    def test_rollback_realigns_head(self):
        self.run_checks()
        changed='2'*64
        newer=status.reflect(self.home,changed,'rollback')
        self.assertEqual(newer['head'],changed)
        self.assertEqual(newer['status'],'rollback')
        self.assertEqual(read(self.home/'daily-index.json')[-1]['head'],HEAD)
        self.assertEqual(status.last_report(self.home),newer)
    def test_current_moscow_day(self):
        self.assertEqual(status.at_day('2026-12-26T20:59:59+00:00'),'2026-12-26')
        self.assertEqual(status.at_day('2026-12-26T21:00:00+00:00'),DAY)
        self.assertEqual(status.at_day('2026-12-31T21:00:00+00:00'),'2027-01-01')
        self.assertRaises(Refuse,status.Journal,self.home,'2026-12-28',HEAD,1)
    def test_operator_can_send_status_only_without_touching_payments(self):
        h=self.home
        st=operator.Store(h/'state')
        man=st.initialize()
        self.home=st.home
        log=self.run_checks(failed=('gov',)).seal('error',man['head'])
        app=h/'app.html';key=put(app,b'only-test')
        with patch.object(operator,'today',return_value=DAY),patch.object(operator,'job',return_value={'state':'error','attempt':4}):
            row,bad=operator.runner(st,'update','',app,h/'web',key,bot=daily.Messenger({}))
        self.assertTrue(bad and row['healthOnly']and row['exported'])
        self.assertEqual(st.current(),man)
        self.assertEqual(read(h/'web/data/manifest.json'),{**man,'sync':log})
        self.assertFalse((h/'web/health.json').exists())
    def test_prior_journal_not_reported_as_new_attempt(self):
        st=operator.Store(self.home)
        self.run_checks(failed=('tax',))
        app=self.home/'app.html';key=put(app,b'only-test')
        with patch.object(operator,'today',return_value='2026-12-28'),patch.object(st,'current',return_value={'head':HEAD}),patch.object(operator,'job',return_value={'state':'error','attempt':4}):
            row,bad=operator.runner(st,'update','',app,self.home/'web',key,bot=daily.Messenger({}))
            self.assertTrue(bad)
            self.assertFalse(row['exported'])
            self.assertFalse((self.home/'web').exists())

class Delivery(Work):
    def test_browser_and_cache_policy(self):
        src=(ROOT/'ci/daily.yml.example').read_text()
        self.assertIn("cron: '0 3 * * *'",src)
        self.assertIn('!github.event.repository.fork',src)
        self.assertIn("github.ref_type == 'branch'",src)
        self.assertIn('!cancelled()',src)
        self.assertIn('needs.prepare.outputs.incomplete',src)
        self.assertIn('steps.bundle.outputs.ready',src)
        for k in ('self-hosted','pull_request','macos-','windows-','workflow_run','/Users/','127.0.0.1','localhost','alta.ru','api.openai.com'):
            self.assertNotIn(k,src)
        for first,second in [('distribute app','unittest discover'),('git add -- state','distribute check'),('distribute check','git push'),
                            ('git push','upload-pages-artifact'),('upload-pages-artifact','id: bundle'),('id: bundle','exit 1')]:
            self.assertLess(src.index(first),src.index(second))
        for row in re.findall('uses: (.*)',src):self.assertRegex(row,r'^actions/[-/a-z]+@[a-f0-9]{40}\s+#')
    def test_parts_reconstructed_without_machine_paths(self):
        parts=[b'<html>',b'public',b'</html>'];a=b''.join(parts)
        listing=[]
        for i,b in enumerate(parts,1):
            name=f'app-{i:02d}.part'
            listing.append({'name':name,'sha256':put(self.home/name,b),'bytes':len(b)})
        def set_meta(rows):
            put(self.home/'app.json',{'app':APP,'sha256':sha(a),'parts':rows})
        for bad in (listing[1:],listing[:-1],listing[::-1],[{**listing[0],'name':'../ill'}],
                    [{**listing[0],'bytes':0}],[],[listing[0]]*10):
            set_meta(bad)
            self.assertRaises(Refuse,distribute.program,self.home)
            self.assertFalse((self.home/'index.html').exists())
        set_meta(listing)
        target,h=distribute.program(self.home)
        self.assertEqual((target.read_bytes(),h),(a,sha(a)))
        self.assertEqual(distribute.program(self.home),(target,h))
        put(target,a+b'!')
        self.assertRaises(Refuse,distribute.program,self.home)
    def test_allowed_repository_paths(self):
        def git(*args):
            env={k:v for k,v in os.environ.items()if not k.startswith('GIT_')}
            return subprocess.run(['git',*args],cwd=self.home,env=env,capture_output=True,check=True)
        git('init','-q')
        put(self.home/'state/health.json',{'okay':True})
        git('add','--','state')
        # Local test index contains no network remotes and never creates commits.
        with patch.dict(os.environ,{k:v for k,v in os.environ.items()if not k.startswith('GIT_')},clear=True):
            self.assertEqual(distribute.tracked(self.home)['changed'],1)
            put(self.home/'state/other/anything.txt','test')
            git('add','--','state')
            self.assertRaises(Refuse,distribute.tracked,self.home)
        for key in ['state/cache/urls/'+HEAD+'.json','state/errors/a.json','state/runs/summary.json','invoice.xlsx','index.html',
                    'state/review/missing/manifest.json','state/public/subfolder/index.html','state/.key','state/history/entries/../../manifest.json']:
            self.assertIsNone(distribute.NAMES.fullmatch(key))
    def test_same_document_one_request_per_attempt(self):
        seen=[]
        def serve(url,h,n):
            seen.append(url)
            if 'If-None-Match' in h:return 304,{},b''
            return 200,{'ETag':'"one"'},b'one document'
        url=DOC+'x'
        client=Download(self.home,delay=0,transport=serve).one_run()
        a=client.get(url)
        self.assertEqual(a,client.batch([url,url])[url])
        self.assertEqual(len(seen),1)
        self.assertTrue(client.events[-1]['sameRun'])
        self.assertEqual(client.events[-1]['attempts'],0)
        self.assertRaises(Refuse,client.get,url,limit=1)
        self.assertRaises(Refuse,client.one_run)
        second=Download(self.home,delay=0,transport=serve).one_run()
        self.assertEqual(second.get(url).status,304);self.assertEqual(len(seen),2)
        put(a.path,b'bad file')
        self.assertRaises(Refuse,client.get,url)
    def test_breaker_only_affected_domain(self):
        seen=[]
        def source(url,h,n):
            seen.append(url)
            if url.startswith(DOC):raise TimeoutError()
            return 200,{},b'abc'
        c=Download(self.home,delay=0,transport=source,retries=0).one_run()
        for i in range(4):self.assertRaises(Refuse,c.get,DOC+str(i))
        for i in range(4,120):self.assertRaises(ConnectionError,c.get,DOC+str(i))
        self.assertEqual(len(seen),4)
        self.assertEqual(c.get('https://www.cbr.ru/').read(),b'abc')
        self.assertEqual(len(seen),5)
        c.until=0
        self.assertRaises(TimeoutError,c.get,'https://docs.eaeunion.org/')
        self.assertEqual(len(seen),5)
    def test_network_separate_from_user_files(self):
        c=Download(self.home,delay=0,transport=lambda *a:self.fail('unexpected network')).one_run()
        for u in ['file:///Documents/invoice','http://eec.eaeunion.org/','https://alta.ru/','https://www.alta.ru/','https://api.openai.com/',
                   'https://other.invalid/bill','https://nsi.eaeunion.org/api/private','https://www.cbr.ru/#fragment']:
            self.assertRaises(Refuse,c.get,u)
        self.assertFalse(c.events)
    def test_source_for_diff_same_day(self):
        old={'version':1,'days':['2026-12-21',DAY],'proof':[],'editions':{},'scope':{},
             'cases':[['ABC','k',1,2,3,4,5],['CDE','k',1,2,3,4,5]],'texts':[['A','a'],['B','b']]}
        new={**old,'days':['2026-12-21','2026-12-28'],'cases':list(reversed(old['cases'])),'texts':[old['texts'][0],['New','new']]}
        d=diff.make(old,new)
        self.assertEqual(d['new']['cases'],[1,0])
        self.assertEqual(d['new']['texts'][0],0)
        self.assertEqual(new,diff.restore(old,d))
        self.assertRaises(Refuse,diff.make,old,{**new,'version':9})
        for key,q in [('format',''),('base','f'*64),('size',99999),('sha256','0'*64)]:
            self.assertRaises(Refuse,diff.restore,old,{**d,key:q})
        for cases in ([],[0,0],[1,1],[1,-1],[1,False],[1,4],[1,'x'],[[0,1]],[1,[0]*6],None):
            self.assertRaises(Refuse,diff.restore,old,{**d,'new':{**d['new'],'cases':cases}})
    def test_reference_full_against_small_changes_and_revert(self):
        anchor=sx.nsi_base();when=anchor['days'][1]
        meta,c=sx.add_resource(anchor,when,'practice')
        self.assertEqual(meta['content'],sx.NSI_PIN)
        self.assertLess(meta['bytes'],150000)
        restored=diff.restore(anchor,decode(gzip.decompress(c)))
        self.assertEqual(restored,anchor)
        self.assertEqual(digest(restored),meta['content'])
        self.assertEqual(meta['sha256'],sha(c))
    def test_public_page_fragments(self):
        meta=read(FIX/'receipt.json')
        for k in ('quota','sugar'):
            fragment=gzip.decompress((FIX/(k+'.html.gz')).read_bytes())
            self.assertEqual(sha(fragment),meta['meta'][k]['part'])
            observe=lambda x:sx.sugar_index(x) if k=='sugar'else sx.quota_index(x,DAY)
            self.assertEqual(digest(observe(fragment)),meta['meta'][k]['result'])
            self.assertRaises(Refuse,observe,b'<html><main></main></html>')
            if k=='quota':
                self.assertEqual(8,sum(map(len,observe(fragment).values())))
                self.assertRaises(Refuse,sx.quota_index,fragment,'2035-09-11')
                self.assertRaises(Refuse,observe,fragment.replace(b'2026',b'1900'))
            else:self.assertEqual(len(observe(fragment)),15)
    def test_reference_period_quotes(self):
        meta=read(FIX/'receipt.json')
        z=gzip.decompress((FIX/'sugar.html.gz').read_bytes())
        m={seasons.index()['monitor']:z}
        for period in ['2026-12','2027-01']:
            r=meta['meta'][period]
            b=gzip.decompress((FIX/(period+'.pdf.gz')).read_bytes())
            self.assertEqual(r['sha'],sha(b))
            m[r['link']]=b
        serve=lambda url,h,n:(200,{},m[url])
        c=Download(self.home,delay=0,transport=serve).one_run()
        values=sx.monthly(c,DAY,lambda *a:self.fail(str(a)))
        self.assertEqual(values['months'],{k:meta['meta'][k] for k in ['2026-12','2027-01']})
        self.assertEqual(len(c.seen),3)
        jan=sx.monthly(c,'2027-01-01',lambda *a:self.fail(str(a)))
        self.assertEqual(set(jan['months']),{'2027-01'})
        self.assertRaises(Refuse,sx.monthly,c,'2027-02-01',lambda *a:None)
        r=meta['meta']['2026-12'];f=c.get(r['link'])
        self.assertRaises(Refuse,sx.sugar_quote,f,'2026-11',r['link'])
        self.assertRaises(Refuse,sx.sugar_quote,f,'2026-10',r['link']+'1')

class Website(Work):
    def make(self):
        import base64
        p=self.home/'docs'
        self.body=b'<!doctype html><script>let n=1</script>\n'
        for i,k in enumerate(distribute.PARTS):
            start='<template' if i==10 else '<script type="application/octet-stream"'
            end='template' if i==10 else 'script'
            self.body+=(start+' id="'+k+'">').encode()+base64.b64encode(compressed(k.encode()))+f'</{end}>\n'.encode()
        self.pin=put(p/'index.html',self.body)
        self.w=distribute.webify(p,self.pin)
        self.meta={'app':APP,'sha256':self.pin,'layout':'web','site':self.w['site']}
        put(self.home/'dist/app.json',self.meta)
        return p
    def test_roundtrip(self):
        site=self.make()
        self.assertEqual(self.w['attachments'],11)
        self.assertEqual(distribute.restore_web(site,self.pin),self.body)
        f,key=distribute.program(self.home/'dist')
        self.assertEqual((f.read_bytes(),key),(self.body,self.pin))
        self.assertEqual(distribute.program(self.home/'dist'),(f,key))
        self.assertTrue(b'<script>let n=1</script>'in (site/'index.html').read_bytes())
    def test_broken_asset_rejected_even_with_existing_full_copy(self):
        site=self.make();distribute.program(self.home/'dist')
        for q in (site/'assets').glob('*.bin'):
            body=q.read_bytes()
            put(q,body[:-1]+bytes([body[-1]^16]))
            self.assertRaises(Refuse,distribute.program,self.home/'dist')
            put(q,body)
    def test_changed_script_rejected(self):
        site=self.make();q=site/'index.html';raw=q.read_bytes()
        for bad in [raw.replace(b'n=1',b'n=2'),raw.replace(b'web272:',b'file:/'),raw.replace(b'asset58_rus',b'asset58_new')]:
            put(q,bad)
            self.assertRaises(Refuse,distribute.program,self.home/'dist')
            self.assertFalse((self.home/'dist/index.html').exists())
    def test_cannot_reuse_dirty_site(self):
        site=self.make()
        put(site/'index.html',self.body)
        self.assertRaises(Refuse,distribute.webify,site,self.pin)
    def test_no_follow_links(self):
        site=self.make();q=next((site/'assets').glob('*'))
        f=self.home/'elsewhere'
        q.rename(f);q.symlink_to(f)
        self.assertRaises(Refuse,distribute.program,self.home/'dist')
    def test_unrelated_site_intact(self):
        site=self.home/'not-the-site';pin=put(site/'index.html',b'Root page')
        self.assertRaises(Refuse,distribute.webify,site,pin)
        self.assertFalse((site/'assets').exists())
        self.assertEqual(checksum(site/'index.html'),pin)

class VisibleFiles(Work):
    def setup_site(self):
        target=self.home/'web'
        put(target/'index.html',b'one')
        put(target/'data/manifest.json',{})
        return target
    def test_hash_page(self):
        q=self.setup_site()
        x=distribute.seal_files(q)
        self.assertEqual(x['count'],2)
        self.assertEqual(x,distribute.seal_files(q,verify=True))
        self.assertIn(sha(b'one'),(q/distribute.CHECK).read_text())
    def test_hashes_removed_object(self):
        q=self.setup_site()
        distribute.seal_files(q)
        (q/'data/manifest.json').unlink()
        self.assertRaises(Refuse,distribute.seal_files,q,verify=True)
    def test_never_trust_private_attachments(self):
        q=self.setup_site()
        for name in ['warning.log','invoice.xlsx','data/note.html','assets/list.xml','DT.pdf','data/.env','state/joblog.json','result.csv','.nojekyll']:
            put(q/name,b'not for publication')
            self.assertRaises(Refuse,distribute.seal_files,q)
            (q/name).unlink()
    def test_no_alias(self):
        q=self.setup_site()
        target=q/'data/manifest.json'
        target.unlink();target.symlink_to(q/'index.html')
        self.assertRaises(Refuse,distribute.seal_files,q)
    def test_ignore_unpublished_state_files(self):
        q=self.home/'state'
        put(q/'cache/urls/t.json',b'{}')
        put(q/'runs/example.json',b'{}')
        put(q/'public/manifest.json',b'{}')
        info=distribute.seal_files(q,state=True)
        self.assertEqual(info['count'],1)
        self.assertEqual((q/distribute.CHECK).read_text(),sha(b'{}')+'  public/manifest.json\n')
        put(q/'public/manifest.json',b'{"test":true}')
        self.assertRaises(Refuse,distribute.seal_files,q,state=True,verify=True)
    def test_only_authenticated_publish_scope(self):
        script=(ROOT/'ci/daily.yml.example').read_text()
        for fragment in ['actions/cache','path: state/cache','path: .','path: state\n','push --force','--no-verify','git add .']:
            self.assertNotIn(fragment,script)
        for fragment in ['--quiet -c SHA256SUMS.txt','distribute seal','distribute verify','distribute check','path: site\n']:
            self.assertIn(fragment,script)
    def test_reject_changed_staged_file(self):
        put(self.home/'state/health.json',{'ok':True})
        def git(*args):
            subprocess.run(['git',*args],cwd=self.home,check=True,capture_output=True)
        git('init','-q')
        git('add','--','state')
        put(self.home/'state/health.json',{'ok':False})
        self.assertRaises(Refuse,distribute.tracked,self.home)
    def test_empty_web_bundle(self):
        self.home.mkdir(exist_ok=True)
        self.assertRaises(Refuse,distribute.seal_files,self.home)

