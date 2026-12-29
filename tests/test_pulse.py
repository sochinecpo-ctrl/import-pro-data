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
    def test_status_icon_is_the_application_icon_and_never_needs_an_external_origin(self):
        from html import unescape
        page=self.page()
        icons=re.findall(b'<link rel="icon"[^>]*>',page)
        self.assertEqual(len(icons),1)
        self.assertEqual(sha(icons[0]),'5671ce9ab27377522bf8f37d151ef5f5b5a12eb72067506fa633cd18168727ac')
        policy=unescape(page.decode().split('Content-Security-Policy" content="')[1].split('"')[0])
        rules=dict(x.strip().split(' ',1) for x in policy.split(';'))
        self.assertEqual(rules['img-src'],'data:')
        self.assertEqual(rules['default-src'],"'none'")
        self.assertNotIn('unsafe-',policy)
        for key in ('style-src','script-src'):
            self.assertRegex(rules[key],"^'sha256-[A-Za-z0-9+/]{43}='$")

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

class CalendarEvidence(TestCase):
    """Recent scheduled attempts do not imply an autonomous delivery."""
    def status(self,*items,when=NOW,meta=W,total=None):
        response=listing(*items)
        if total is not None:response['total_count']=total
        return p.inspection(meta,response,when)

    def test_recent_restart_cannot_earn_green(self):
        r=dict(sample(),run_attempt=2,conclusion='success')
        z=self.status(r)
        self.assertEqual((z['alert'],z['passed26']),('rerun',0))
        self.assertEqual((z['week']['automatic'],z['week']['rows'][0]['state']),(0,'rerun'))

    def test_two_different_days_and_creation(self):
        one=dict(sample(24,33),conclusion='success')
        two=dict(sample(1,11),conclusion='success')
        z=self.status(one,two)
        self.assertEqual(z['week']['automatic'],2)
        self.assertEqual(z['week']['expected'],2)
        self.assertEqual([t['day'] for t in z['week']['rows']],['2026-12-30','2026-12-29'])
        self.assertEqual(z['week']['rows'][1]['run'],33)
        self.assertEqual(z['week']['rows'][0]['state'],'success')

    def test_only_one_credit_per_day(self):
        z=self.status(dict(sample(2,55),conclusion='success'),dict(sample(1,33),conclusion='success'))
        self.assertEqual(z['passed26'],1)
        self.assertEqual(z['week']['automatic'],1)
        self.assertEqual(z['week']['rows'][0]['events'],2)
        self.assertEqual(z['week']['rows'][0]['run'],33)

    def test_same_day_failure_replaces_success(self):
        r=dict(sample(2,55),conclusion='success')
        for last in (sample(1,99),dict(sample(1,99),conclusion='cancelled'),
                     dict(sample(1,99),conclusion='success',run_attempt=2),
                     dict(sample(1,99),conclusion=None,status='queued')):
            for z in (self.status(r,last),self.status(last,r)):
                self.assertEqual(z['passed26'],0)
                self.assertEqual(z['days26'],1)
                self.assertEqual(z['week']['automatic'],0)

    def test_waiting_yesterday_cannot_hide_today(self):
        for state in p.PENDING+('in_progress',):
            x=dict(sample(25,416),status=state,conclusion=None)
            before=NOW.replace(hour=4,minute=59,second=59)
            z=self.status(x,when=before)
            self.assertEqual(z['alert'],'running' if state=='in_progress' else 'waiting')
            z=self.status(x,when=before+timedelta(seconds=1))
            self.assertEqual(z['alert'],'missing')
            self.assertEqual((z['finished26'],z['assessedDays']),(0,1))
            self.assertEqual(z['status'],state)

    def test_open_day_not_scored_as_failure(self):
        past=dict(sample(25,120),conclusion='success')
        for state in p.PENDING+('in_progress',):
            current=dict(sample(),status=state,conclusion=None)
            z=self.status(past,current)
            self.assertEqual(z['week']['expected'],2)
            self.assertEqual((z['assessedDays'],z['finished26'],z['passed26']),(1,1,1))

    def test_event_superseded_on_its_day(self):
        first=dict(sample(2,65),conclusion='success')
        for last in ('cancelled','timed_out','success'):
            z=self.status(first,dict(sample(),conclusion=last))
            self.assertEqual((z['assessedDays'],z['finished26'],z['passed26']),(2,1,int(last=='success')))
        z=self.status(first,dict(sample(),status='queued',conclusion=None))
        self.assertEqual((z['days26'],z['finished26'],z['passed26']),(1,0,0))

    def test_unresolved_days_have_no_denominator(self):
        events=[dict(sample(1+n/60,300+n),conclusion='success')for n in range(10)]
        z=self.status(*events,total=77,meta=dict(W,created_at='2026-12-10T08:30:00Z'))
        self.assertEqual((z['assessedDays'],z['week']['expected'],z['finished26']),(1,7,1))

    def test_noise_before_morning_not_counted_as_completion(self):
        e=dict(sample(3),conclusion='success')
        self.assertEqual(self.status(e)['finished26'],0)
        self.assertEqual(self.status(e)['passed26'],0)

    def test_no_old_green_at_eight(self):
        successful=dict(sample(21),conclusion='success')
        self.assertEqual(self.status(successful)['alert'],'missing')
        early=NOW.replace(hour=4,minute=59,second=59)
        z=self.status(successful,when=early)
        self.assertEqual(z['week']['rows'][0]['state'],'grace')
        self.assertEqual(z['alert'],'grace')
        z=self.status(successful,when=early+timedelta(seconds=1))
        self.assertEqual(z['alert'],'missing')
        self.assertEqual(z['week']['rows'][0]['state'],'absent')

    def test_deadline_and_local_day(self):
        before=NOW.replace(hour=2,minute=59,second=59)
        item=dict(sample(24),conclusion='success')
        z=self.status(item,when=before)
        self.assertEqual(z['week']['expected'],1)
        self.assertEqual(z['week']['rows'][0]['state'],'upcoming')
        self.assertEqual(z['week']['automatic'],1)
        self.assertEqual(z['alert'],'success')
        self.assertEqual(self.status(item,when=before+timedelta(seconds=1))['week']['expected'],2)
        # An early-morning event is visible, but cannot establish the 06:00 slot.
        early=dict(sample(4),conclusion='success')
        z=self.status(early)
        self.assertEqual(z['week']['automatic'],0)
        self.assertEqual(z['week']['rows'][0]['state'],'unscheduled')
        self.assertEqual(z['alert'],'unscheduled')

    def test_new_workflow_no_seven_missing_days(self):
        z=self.status(when=NOW-timedelta(hours=39))
        self.assertEqual(z['week'],dict(expected=0,automatic=0,rows=[]))
        z=self.status(when=NOW-timedelta(hours=31))
        self.assertEqual(z['week']['rows'][0]['state'],'upcoming')
        self.assertEqual(z['week']['expected'],0)

    def test_limited_listing_and_seven_days(self):
        older=dict(W,created_at='2026-11-01T00:00:00Z')
        events=[dict(sample(.2+i*.1,200+i),conclusion='success') for i in range(10)]
        z=self.status(*events,meta=older,total=13)
        self.assertEqual((z['week']['expected'],z['week']['automatic']),(7,1))
        self.assertEqual(z['week']['rows'][-1]['state'],'partial')
        z=self.status(*events,meta=older)
        self.assertEqual(z['week']['rows'][-1]['state'],'absent')

    def test_cancelled_manual_and_fresh(self):
        for result in p.RESULTS:
            with self.subTest(result=result):
                z=self.status(dict(sample(),conclusion=result))
                self.assertEqual(z['week']['automatic'],int(result=='success'))
                self.assertEqual(z['week']['rows'][0]['state'],'success' if result=='success'else'failure')
        for status in p.PENDING+('in_progress',):
            z=self.status(dict(sample(),status=status,conclusion=None))
            self.assertEqual(z['week']['automatic'],0)
            self.assertEqual(z['week']['rows'][0]['state'],'running' if status=='in_progress'else'waiting')

    def test_stale_day_and_restart_history(self):
        y=dict(sample(25,99),run_attempt=2,run_started_at=ts(NOW-timedelta(minutes=3)),conclusion='success')
        z=self.status(y,dict(sample(),conclusion='success'))
        self.assertEqual(z['alert'],'success')
        self.assertEqual(z['week']['automatic'],1)
        self.assertEqual(z['week']['rows'][1]['state'],'rerun')
        self.assertEqual(z['passed26'],1)
