"""The whole register's timestamp must never pose as a new national workbook."""
import unittest,gzip,tempfile
from unittest.mock import patch
from libipro import registry_time as r,core as c,nsi

D='2026-12-28'
F='2026-12-22'
A=b'2026-12-22T00:00:00.000Z'
def t(n):return D+'T10:00:'+str(n).zfill(2)+'+00:00'
def sample():
    return dict(head='a'*64,day=D,started=t(0),attempt=1,trace={'sha256':'b'*64},
        steps={'classification':{'state':'error'},'practice':dict(state='ok',seen=44,checked=t(30))})
def memo():return dict(updated=F,begin=t(2),end=t(23),sha256=c.sha(A))
def body():return dict(memo(),pages=2,first=t(6),last=t(18),link=r.link(sample()))
def rows():return [[nsi.endpoint('1999',D,'elements',500*i),'c'*64,200,t(6+i*12)]for i in range(2)]
def quiet(s):return None
class Registry(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.home=c.P(self.temp.name)
        self.pages=rows()
        for fn in (patch.object(r.dl,'read_layer',return_value=gzip.compress(b'{}')),
                   patch.object(r.dl,'check_trace',side_effect=lambda *args:dict(sources={'practice':self.pages}))):
            fn.start();self.addCleanup(fn.stop)
    def test_published_url(self):
        self.assertEqual(r.ADDRESS,nsi.endpoint('1999',D,'update'))
        self.assertEqual(r.parse(A,D),F)
    def test_signal_before_and_after(self):
        record=[];times=iter([t(2),t(23)])
        def take(url,timeout,n):
            record.append((url,timeout,n))
            return A
        data,x=r.around(lambda:record.append('download')or [1],D,take,lambda:next(times),quiet)
        self.assertEqual(data,[1]);self.assertEqual(x,memo())
        self.assertEqual(record,[(r.ADDRESS,12,160),'download',(r.ADDRESS,12,160)])
    def test_unstable(self):
        a=iter([A,b'2026-12-23T00:00:00.000Z'])
        with self.assertRaises(c.Refuse):r.around(lambda:True,D,lambda *a1:next(a),lambda:t(3),quiet)
    def test_bad_clock(self):
        self.assertIsNone(r.clock(D,lambda *a:(_ for _ in ()).throw(TimeoutError())))
    def test_missing_one_side(self):
        for z in ([A,b'bad'],[b'',A],[None,None]):
            a=iter(z)
            self.assertEqual(r.around(lambda:'ok',D,lambda *_:next(a),lambda:t(3),quiet),('ok',None))
    def test_pass_error_on(self):
        with self.assertRaises(TimeoutError):
            r.around(lambda:(_ for _ in ()).throw(TimeoutError()),D,lambda *a:A,lambda:t(3),quiet)
    def test_observation_does_not_change_log(self):
        log=sample()
        self.assertIsNone(r.evidence(self.home,log))
        r.remember(self.home,log,memo())
        self.assertEqual(r.evidence(self.home,log),body())
        self.assertEqual(log,sample())
        self.assertIsNone(r.evidence(self.home,dict(log,attempt=2)))
    def test_different_request(self):
        self.pages[0][0]=self.pages[0][0].replace(D,'2026-12-21')
        with self.assertRaises(c.Refuse):r.remember(self.home,sample(),memo())
    def test_unknown_files_not_needed(self):
        for k,state in [('classification','ok'),('classification','review'),('practice','error')]:
            log=sample();log['steps'][k]['state']=state
            r.remember(self.home,log,memo())
            self.assertIsNone(r.evidence(self.home,log))
    def test_empty(self):
        self.pages.clear()
        with self.assertRaises(c.Refuse):r.remember(self.home,sample(),memo())
    def test_tampered(self):
        log=sample();r.remember(self.home,log,memo())
        c.put(r.file(self.home,log),dict(body(),first=t(5)))
        with self.assertRaises(c.Refuse):r.evidence(self.home,log)
    def test_two_page_one(self):
        self.pages[1][0]=self.pages[0][0]
        with self.assertRaises(c.Refuse):r.remember(self.home,sample(),memo())
    def test_gap(self):
        self.pages[1][0]=self.pages[1][0].replace('offset=500','offset=1000')
        with self.assertRaises(c.Refuse):r.remember(self.home,sample(),memo())
    def test_cached_timestamp(self):
        self.pages[0][3]=t(1)
        with self.assertRaises(c.Refuse):r.remember(self.home,sample(),memo())
    def test_reverse_order_valid(self):
        self.pages=self.pages[::-1]
        self.assertEqual(r.annotate(self.home,sample(),memo()),body())
    def test_bad_object(self):
        with self.assertRaises(c.Refuse):r.check(dict(body(),authority=True),sample())
    def test_incorrect_line(self):
        o=body()
        del o['link']
        with self.assertRaises(c.Refuse):r.check(o,sample())
    def test_host_mismatch(self):
        self.pages[1][0]=self.pages[1][0].replace('nsi.eaeunion.org','example.invalid')
        self.pages[0][0]=self.pages[1][0]
        with self.assertRaises(c.Refuse):r.remember(self.home,sample(),memo())
def check_bad(b):
    def test(self):
        with self.assertRaises(c.Refuse):r.parse(b,D)
    return test
for i,b in enumerate([None,A.decode(),b'',A+b'\n',b' '+A,A.lower(),b'2026-12-29T00:00:00.000Z',A.replace(b'12-',b'13-'),
                      A.replace(b'22T',b'32T'),A.replace(b'00:',b'01:'),A.replace(b'.000',b'.002'),b'<doc />',b'2026-12-22',A+b'\x00']):
    setattr(Registry,'test_reject_format_'+str(i+1),check_bad(b))
def check_bad_field(k,v):
    def test(self):
        with self.assertRaises(c.Refuse):r.check(dict(body(),**{k:v}),sample())
    return test
for k,vs in {'pages':[0,True,45,-1,'2'],'begin':[t(9),t(42)],'end':[t(15),t(31)],'first':[t(1),t(19)],'last':[t(24),t(4)],
             'updated':['2026-12-29',D],'sha256':['d'*64,''],'link':['e'*64,'']}.items():
    for i,v in enumerate(vs):setattr(Registry,'test_reject_'+k+'_'+str(i+1),check_bad_field(k,v))
