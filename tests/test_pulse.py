"""Only a confirmed daily run counts. Published source information is read-only."""
from datetime import datetime, timedelta, timezone
from copy import deepcopy
from unittest import TestCase
import re
from libipro import pulse as p,sitebadge as sb,dailylog as dl,distribute as dist
from libipro.core import raw,decode,sha,Refuse
from tests.test_cloud import Work,HEAD
from tests.test_sitebadge import WHO

UTC=timezone.utc
def ts(v):return v.isoformat(timespec='seconds').replace('+00:00','Z')
NOW=datetime(2026,12,30,5,15,tzinfo=UTC)
ME={'full_name':'sochinecpo-ctrl/import-pro-data','id':1513589059}
W={'id':471409450,'path':'.github/workflows/daily.yml','state':'active',
   'created_at':'2026-12-28T10:34:52.000Z','html_url':'https://github.com/sochinecpo-ctrl/import-pro-data/actions/workflows/daily.yml'}
def sample(hours=1,ident=923):
    at=NOW-timedelta(hours=hours)
    return dict(id=ident,workflow_id=W['id'],path=W['path'],repository=dict(ME),head_repository=dict(ME),
                event='schedule',head_branch='main',run_attempt=1,head_sha='e'*40,
                html_url='https://github.com/'+ME['full_name']+'/actions/runs/'+str(ident),
                status='completed',conclusion='failure',created_at=ts(at),run_started_at=ts(at))
def listing(*runs):return dict(workflow_runs=list(runs),total_count=len(runs))

class Clock(TestCase):
    def status(self,*runs,w=W,at=NOW):
        return p.inspection(w,listing(*runs),at)

    def test_no_success_on_zero(self):
        self.assertEqual(self.status()['alert'],'missing')
        self.assertEqual(self.status(at=NOW-timedelta(hours=38))['alert'],'first')
        self.assertEqual(self.status(w=dict(W,state='disabled_inactivity'))['alert'],'disabled')

    def test_created_not_manual_retry(self):
        old=sample(28)
        old.update(run_attempt=3,run_started_at=ts(NOW-timedelta(minutes=2)),conclusion='success')
        self.assertEqual(self.status(old)['alert'],'late')

    def test_two_days(self):
        a,b=sample(25,777),sample(1,882)
        z=self.status(a,b)
        self.assertEqual(z['run'],882)
        self.assertEqual(z['alert'],'failure')
        self.assertEqual(z['days26'],2)
        self.assertEqual(z['passed26'],0)
        a['conclusion']=b['conclusion']='success'
        z=self.status(a,b)
        self.assertEqual(z['passed26'],2)
        self.assertEqual(z['alert'],'success')
        a=sample(2,778)
        self.assertEqual(self.status(a,b)['days26'],1)

    def test_threshold(self):
        for seconds,expected in ((26*3600-1,'failure'),(26*3600,'late'),(26*3600+1,'late')):
            r=sample(seconds/3600)
            self.assertEqual(self.status(r)['alert'],expected)
        for state in ('queued','in_progress','pending','waiting','requested'):
            z=self.status(dict(sample(),status=state,conclusion=None))
            self.assertEqual(z['alert'],'running' if state=='in_progress' else 'waiting')
            self.assertEqual(z['passed26'],0)
            self.assertEqual(z['days26'],int(state=='in_progress'))

    def test_untrusted(self):
        for v in [dict(ME,id=12),dict(ME,full_name='another/repository'),None]:
            with self.assertRaises(Refuse):self.status(dict(sample(),head_repository=v))
            with self.assertRaises(Refuse):self.status(dict(sample(),repository=v))
        for delta in ({'id':0},{'state':'invented'},{'path':'ci/daily.yml.example'},{'html_url':'https://invalid.example/'},
                      {'created_at':'2026-13-29T00:00:00Z'}):
            with self.assertRaises(Refuse):self.status(w=dict(W,**delta))
        with self.assertRaises(Refuse):self.status(sample(),sample())
        for obj in [None,{},listing(*[sample(1,n+1)for n in range(11)]),dict(listing(),total_count=23)]:
            with self.assertRaises(Refuse):p.inspection(W,obj,NOW)
        with self.assertRaises(Refuse):self.status(at=datetime(2026,12,30))
        with self.assertRaises(Refuse):self.status(sample(-1))
        with self.assertRaises(Refuse):self.status(sample(50))

    def test_separate_api(self):
        seen=[]
        def read(key):
            seen.append(key)
            return W if len(seen)==1 else listing(sample())
        result=p.diagnose(read,NOW)
        self.assertEqual(result['alert'],'failure')
        self.assertEqual(len(seen),2)
        self.assertIn('event=schedule',seen[1])
        self.assertIn('branch=main',seen[1])
        self.assertTrue(all(x.startswith('https://api.github.com/repos/'+ME['full_name']+'/actions/workflows/')for x in seen))

for key,value in {'id':True,'head_sha':'b'*41,'event':'workflow_dispatch','head_branch':'test',
    'path':'daily.yml','workflow_id':111,'run_attempt':0,'html_url':'https://invalid.example/',
    'created_at':'2026-12-30T06:00:00Z','run_started_at':'2026-12-28T20:00:00Z',
    'status':'not_started','conclusion':None}.items():
    def broken(self,k=key,v=value):
        with self.assertRaises(Refuse):self.status(dict(sample(),**{k:v}))
    setattr(Clock,'test_invalid_'+key,broken)

class Card(Work):
    def setUp(self):
        super().setUp()
        self.stamp()
        self.run_checks(['classification','tax','gov','documents'],alert=['trade'],start={})
        self.log=dl.last_report(self.home)
        self.m=dict(date='2026-12-21',release=1,codes=5,head=HEAD,sync=self.log)
        self.data=raw(self.m)
    def page(self,who=WHO):
        return p.render(who,self.data,None)
    def test_sections(self):
        a=self.page()
        self.assertEqual(self.page(),a)
        self.assertLess(len(a),88000)
        self.assertEqual(a.count(b'<li data-key='),15)
        self.assertEqual(a.count(b'data-state="error"'),4)
        self.assertIn(sha(self.data).encode(),a)
        self.assertIn(b'workflow_dispatch',a)
        self.assertIn('Ручной запуск'.encode(),a)
        for root in (b'Users',b'home',b'private/var',b'tmp'):
            self.assertNotIn(b'/'+root+b'/',a)
        self.assertIn(b'default-src &#x27;none&#x27;',a)
        for key in (b'.innerHTML',b'localStorage',b'document.cookie',b'IndexedDB',b'XMLHttpRequest',b'Beacon(',b'eval(',b'onclick=',b'googleapis',b'fonts.'):
            self.assertNotIn(key.lower(),a.lower())

    def test_no_private_input(self):
        a=self.page(dict(WHO,private='secret operator detail'))
        self.assertNotIn(b'secret operator',a)
        self.assertEqual(p.render(WHO,raw(dict(self.m,note='secret operator')),None).count(b'secret operator'),0)
        self.assertRaises(Refuse,self.page,dict(WHO,operation='review',event='schedule'))
        self.assertRaises(Refuse,p.render,WHO,self.data,b'{}')

    def test_separate_release(self):
        self.assertNotEqual(self.page(dict(WHO,event='schedule')),self.page())
        self.assertIn('По расписанию'.encode(),self.page(dict(WHO,event='schedule')))
        self.assertNotIn(b'<li data-key=',p.render(WHO,raw(dict(self.m,sync=None)),None))
        self.assertRaises(Refuse,p.check,self.page()+b' ',WHO,self.data,None)
        self.assertRaises(Refuse,p.check,self.page(),dict(WHO,run=120),self.data,None)
        self.assertRaises(Refuse,p.check,self.page(),WHO,raw(dict(self.m,release=5)),None)
        self.assertTrue(p.check(self.page(),WHO,self.data,None))
    def test_paths(self):
        self.assertTrue(dist.PUBLIC.fullmatch('status.html'))
        for path in ('Status.html','statuses.html','data/status.html','status.html.json','other.html','status.html/1'):
            self.assertIsNone(dist.PUBLIC.fullmatch(path))

    def test_paired_homepage(self):
        from tests.test_sitebadge import DOC
        home=sb.insert(DOC,WHO,self.data,None)
        page=self.page()
        self.assertEqual(p.confirm(home,page,self.data,None),DOC)
        self.assertEqual(p.confirm(DOC,None,self.data,None),DOC)
        for pair in [(DOC,page),(home,None),(home,page+b'x'),(home,self.page(dict(WHO,run=85))),(home.replace(b'btn',b'zzz',1),page)]:
            with self.assertRaises(Refuse):p.confirm(*pair,self.data,None)
        self.assertRaises(Refuse,p.confirm,home,page,self.data,None,dict(WHO,run=837))

    def test_untrusted_filename(self):
        from tests.test_sitebadge import DOC
        d=self.home/'pulse-test'
        d.mkdir()
        file=d/'status.html'
        file.write_bytes(b'junk')
        self.assertRaises(Refuse,p.local,d,DOC)
        file.unlink()
        file.symlink_to(d/'missing')
        self.assertRaises(Refuse,p.local,d,DOC)

    def test_backup_cannot_change_counters(self):
        dummy={'levels':dict.fromkeys(sb.standby.PRIMARY,'archive')}
        for k in dl.STEPS:
            for s in ('ok','review'):
                self.assertEqual(p.reserve(dummy,k,s),('',False))
            if k in sb.standby.PRIMARY:
                text,shown=p.reserve(dummy,k,'error')
                self.assertFalse(shown)
                self.assertIn('архив',text)

class Support(TestCase):
    def test_request_limits(self):
        for x in ('http://example.invalid',p.API+'?token=removed',p.SCHEDULE+'&another=1',p.API+'#value'):
            with self.assertRaises(Refuse):p.public_json(x)

    def test_disabled_never_passes(self):
        for key in ['disabled_inactivity','disabled_manually','deleted','disabled_fork']:
            self.assertEqual(p.inspection(dict(W,state=key),listing(dict(sample(),conclusion='success')),NOW)['alert'],'disabled')
    def test_listing_bound(self):
        events=[sample(i+1,i+3) for i in range(10)]
        r=p.inspection(W,dict(listing(*events),total_count=28),NOW)
        self.assertEqual(r['count'],28)
        self.assertEqual(r['run'],3)

    def test_bad_api_structure(self):
        for x in [dict(sample(),id=-1),dict(sample(),run_started_at=None),dict(sample(),created_at=23),
                  dict(sample(),status='queued'),dict(sample(),status='in_progress'),dict(sample(),event='push'),
                  dict(sample(),event='pull_request'),dict(sample(),path='dynamic/pages/pages-build-deployment')]:
            with self.assertRaises(Refuse):p.inspection(W,listing(x),NOW)
