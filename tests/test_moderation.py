"""Publication gates and safe retry. No external requests."""
import copy, http.client, io, ssl, tempfile, time, unittest, urllib.error
from pathlib import Path
from unittest.mock import patch
from libipro import trois as t, fts_guide as f, pulse
from libipro.core import Refuse, raw, sha
from tests.test_trois import portal, DAY, sample, REF
from tests.test_fts_guide import passport, STAMP, csv_bytes

def pending(record):
    return dict(record,publicationStatus=dict(name='На модерации'))

class Publication(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root=Path(folder.name)
        self.site=self.root/'site'
        self.state=self.root/'state'
        self.site.mkdir()
        self.state.mkdir()

    def test_hold_shows_date_but_never_fetches_unpublished_files(self):
        calls=[]
        def get(url,*_):
            calls.append(url)
            return raw(pending(portal()))
        row=t.stage(self.state,self.site,[],'update',time.monotonic()+15,get=get,clock=lambda:STAMP)
        self.assertEqual(calls,[t.PASSPORT])
        self.assertEqual((row['status'],row['latest'],row['checked']),('moderation',DAY,t.SEED_TIME))
        self.assertEqual(sha((self.site/t.FILE).read_bytes()),t.PIN)
        t.validate_site(self.site,self.state,dict(at=STAMP,action='update',trois=row),t.SEED_TIME)
        self.assertIn('на модерации',pulse.register_html(row))
        for x in (None, '2026-12-22', '2026-12-30', '2026-12-292'):
            with self.subTest(x),self.assertRaises(Refuse):t.evidence(dict(row,latest=x))

    def test_an_attempt_may_not_relabel_or_remove_a_retained_file(self):
        row=t.stage(self.state,self.site,[],'update',time.monotonic()+10,get=lambda *_:raw(pending(portal())),clock=lambda:STAMP)
        entry=dict(at=STAMP,action='update',trois=row)
        t.validate_site(self.site,self.state,entry,t.SEED_TIME,[])
        for history,action in (([dict(trois=dict(row,checked=STAMP))],'update'),([], 'redeploy'),
                               ([dict(trois=dict(row,channel='both'))],'update')):
            with self.subTest(action),self.assertRaises(Refuse):
                t.validate_site(self.site,self.state,dict(entry,action=action),t.SEED_TIME,history)
        with self.assertRaises(Refuse):t.validate_site(self.root/'missing',self.state,{},STAMP,[entry])
        fake=dict(row,checked=STAMP)
        (self.site/t.META).write_bytes(raw(fake))
        with self.assertRaises(Refuse):t.validate_site(self.site,self.state,dict(entry,trois=fake),t.SEED_TIME,[])

    def test_malformed_older_or_unpublished_passports_are_distinct(self):
        old='2026-12-22'
        stale=dict(portal(),actualDate=old,lastChangeDate=old)
        stale['data'][0].update(created=old,source=t.url(old))
        for i,b in enumerate([pending(stale),pending(dict(portal(),lastChangeDate='2027-01-01')),
                              dict(portal(),publicationStatus=dict(name='Архив'))]):
            with self.subTest(i):
                row=t.stage(self.state,self.root/str(i),[],'update',time.monotonic()+15,
                    get=lambda *_:raw(b),clock=lambda:STAMP)
                self.assertEqual((row['status'],row['latest'],row['checked']),('review',None,t.SEED_TIME))

    def test_guide_parts_hold_independently_and_require_distinct_dates(self):
        req=[]
        def read(k,stamp,until):
            def get(url,*_):
                req.append(url)
                return raw(pending(passport(k)))
            return f.read_one(k,stamp,until,get)
        m=f.stage(self.state,self.site,[],'update',10**11,obtain=read,clock=lambda:STAMP)
        self.assertEqual(req,[f.PASSPORT[k] for k in f.SET])
        self.assertEqual(f.local(self.site),m)
        f.validate_site(self.site,self.state,dict(at=STAMP,action='update',guide=m),STAMP,[])
        self.assertEqual(pulse.guide_html(m).count('на модерации'),len(f.SET))
        for k,b in m['parts'].items():
            self.assertEqual((b['status'],b['pending'],b['checked'],b['date']),
                             ('moderation','2026-12-29',f.SEEN[k],f.seed()[k]['date']))
            for delta in ({'pending':None},{'pending':'2026-12-22'},{'pending':'2026-12-30'},
                          {'status':'retained'},{'status':'unavailable'}):
                z=copy.deepcopy(m)
                z['parts'][k].update(delta)
                with self.subTest(k,delta=delta),self.assertRaises(Refuse):f.evidence(z)
        def mixed(k,stamp,until):
            if k=='doc':return f.project(k,csv_bytes(k),stamp)
            if k=='port':raise TimeoutError()
            return read(k,stamp,until)
        row=dict(at=STAMP,action='update',guide=m)
        end=f.stage(self.state,self.root/'new',[row],'update',10**11,obtain=mixed,clock=lambda:STAMP)
        self.assertEqual([end['parts'][k]['status']for k in f.SET],['moderation','unavailable','read'])
        for k in ('port','doc'):self.assertNotIn('pending',end['parts'][k])

    def test_guide_deceptive_pending_label_never_accepted(self):
        for k in f.SET:
            for b in (pending(passport(k,'2026-12-30')),pending(dict(passport(k),id='X')),
                      dict(passport(k),publicationStatus=dict(name='На модерации '))):
                with self.subTest(k),self.assertRaises(Refuse) as e:f.passport(k,raw(b),'2026-12-29')
                self.assertFalse(hasattr(e.exception,'stamp'))

class Recover(unittest.TestCase):
    def download(self,issue,left=165,failures=1):
        self.calls=0
        def source(*_):
            self.calls+=1
            if self.calls<=failures:raise issue
            return sample()
        with patch.object(t,'check_schema'),patch.object(t,'plausibility',lambda b,_:b),patch.object(t.time,'sleep'):
            return t.receive({'portal':REF},lambda u,*a:source() if u.endswith(REF['file'])else b'schema',
                             time.monotonic()+left,None)
    def test_second_attempt_only_for_temporarily_interrupted_csv(self):
        for issue in (TimeoutError(),t.Offline(),ConnectionResetError(),
                      http.client.IncompleteRead(b''),urllib.error.URLError(TimeoutError())):
            with self.subTest(type(issue)):
                self.assertEqual(self.download(issue)[1],'portal')
                self.assertEqual(self.calls,2)
    def test_bad_tls_http_format_and_deadline_do_not_trigger_retries(self):
        for issue in (ssl.SSLError(),urllib.error.URLError(ssl.SSLError()),
                      urllib.error.HTTPError('https://example.invalid',403,'not allowed',{},io.BytesIO()),
                      urllib.error.HTTPError('https://example.invalid',429,'retry later',{},io.BytesIO()),Refuse('bad')):
            with self.subTest(type(issue)),self.assertRaises((Refuse,t.Offline)):self.download(issue)
            self.assertEqual(self.calls,1)
        with self.assertRaises(t.Offline):self.download(TimeoutError(),20)
        self.assertEqual(self.calls,1)
        with self.assertRaises(t.Offline):self.download(TimeoutError(),165,3)
        self.assertEqual(self.calls,2)
