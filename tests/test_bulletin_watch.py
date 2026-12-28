"""Offline tests. No network response is ever a decision to change a payment."""
from copy import deepcopy
import tempfile
from unittest import TestCase
from unittest.mock import patch
from urllib.error import HTTPError
from libipro import core as c, bulletin_watch as b, portal as p, sitebadge as badge
from tests.test_portal import sample, BEGIN


def fixture():
    pins = b.locked()
    titles = {k:[item[0],0] for k,item in pins.items()}
    responses = {k:[item[2],item[1]] for k,item in pins.items()}
    return pins,titles,responses


def support():
    return {'at':BEGIN,'receipt':'4'*64,'sections':{'gov':{'fromDay':'2026-10-01','added':154}}}


class Watch(TestCase):
    def setUp(self):
        self.pins,self.titles,self.responses = fixture()
        self.first = next(iter(self.pins))
        self.issue = support()
        self.original = dict(begin=BEGIN,at=BEGIN,source=self.issue['receipt'],bodies=self.responses)
        self.result = b.rebuild(self.original,sample(),self.issue,self.titles)

    def test_rates_untouched(self):
        self.assertIs(self.result['authority'],False)
        self.assertEqual(self.result['method'],'http')
        self.assertEqual(self.result['results'],'S'*154)
        q=b.counts(self.result['results'])
        self.assertEqual((q['equal'],q['priority'],q['pages'],q['bytes']),(154,12,909,165919120))
        self.assertIn('909',' '.join(b.lines(self.result,self.issue)))
        self.assertTrue(all(len(line)<450 for line in b.lines(self.result,self.issue)))

    def test_reading_list_and_mandatory_files_are_disjoint(self):
        from libipro import crosscheck
        self.assertFalse(self.pins.keys() & crosscheck.reference()['pdf'].keys())

    def test_catalogue_pins(self):
        guide = c.decode(badge.reading_rows((c.ROOT/'libipro/bulletins.json').read_bytes()))
        self.assertEqual(sorted(x[0]for x in guide),sorted(self.pins))
        self.assertEqual({k for k in self.pins if self.pins[k][4]},{x[0]for x in guide if x[5]=='P'})
        for row in guide:
            h1,h2,size,pages,priority = self.pins[row[0]]
            self.assertTrue(p.valid_hash(h1) and p.valid_hash(h2))
            self.assertTrue(1<=row[4]<=pages)
            self.assertTrue(0<size<=p.HARD)
            self.assertLessEqual(b.START,p.stamp(row[0]))
            self.assertLessEqual(p.stamp(row[0]),b.AS_OF)

    def test_prior_archive_remains_a_partial_result(self):
        prior={k:v for k,v in self.pins.items() if k<'0001202612280000'}
        self.assertEqual(len(prior),129)
        self.assertEqual(c.sha(c.raw(prior)+b'\n'),'d359550d5e369cac08f208b896fe874e4f5d53fd5bf979a476590279220b0ff5')
        vector=b.states({k:self.titles[k] for k in prior},self.pins,{k:self.responses[k] for k in prior})
        q=b.counts(vector)
        self.assertEqual((q['equal'],q['priority'],q['pages'],q['bytes'],q['missing']),(129,9,774,140165196,25))

    def test_priority_first(self):
        wanted = b.order(self.titles,self.pins)
        self.assertEqual([self.pins[k][4]for k in wanted],[1]*12+[0]*142)

    def test_one_different(self):
        self.responses[self.first][1]='0'*64
        code=b.states(self.titles,self.pins,self.responses)
        self.assertEqual(code,'D'+'S'*153)
        v=b.counts(code)
        self.assertEqual(v['equal'],153)
        self.assertEqual(v['changed'],1)
        self.assertEqual(v['pages'],909-self.pins[self.first][3])

    def test_different_record(self):
        self.titles[self.first][0]='e'*64
        with self.assertRaises(c.Refuse):b.states(self.titles,self.pins,self.responses)
        del self.responses[self.first]
        self.assertEqual(b.states(self.titles,self.pins,self.responses),'T'+'S'*153)

    def test_omitted(self):
        del self.titles[self.first]
        with self.assertRaises(c.Refuse):b.states(self.titles,self.pins,self.responses)
        del self.responses[self.first]
        self.assertEqual(b.states(self.titles,self.pins,self.responses),'M'+'S'*153)

    def test_unread(self):
        self.assertEqual(b.states(self.titles,self.pins,{}),'U'*154)
        self.assertEqual(b.counts('U'*154)['bytes'],0)

    def test_bad_size(self):
        self.responses[self.first][0]-=1
        with self.assertRaises(c.Refuse):b.states(self.titles,self.pins,self.responses)

    def test_wrong_keys(self):
        for key in ('bad','0001202612269955','../test'):
            with self.subTest(key=key),self.assertRaises(c.Refuse):
                b.states(self.titles,self.pins,{key:[1,'a'*64]})

    def test_bad_digests(self):
        for value in (None,False,'zz','x'*64,'a'*63,'1'*65):
            with self.subTest(v=value),self.assertRaises(c.Refuse):
                b.states(self.titles,self.pins,{self.first:[1,value]})

    def test_public_scope(self):
        for result in (None,'','S'*155,'S'*153,'A'*154, True):
            with self.subTest(v=result),self.assertRaises(c.Refuse):b.counts(result)

    def test_untrusted_fields(self):
        for q in (dict(source='1'*64),dict(results='ok'),dict(lock='2'*64),dict(url='wrong'),
                  dict(receipt='a'*62),dict(authority=True),dict(method='https'),dict(begin='2026-12-28T10:00:00+00:00'),
                  dict(at='2026-12-28T09:00:00+00:00'),dict(at='2026-12-30T11:11:11+00:00')):
            with self.subTest(q=q),self.assertRaises(c.Refuse):
                b.check(dict(self.result,**q),sample(),self.issue)

    def test_impossible_index(self):
        self.issue['sections']['gov']['added']=153
        with self.assertRaises(c.Refuse):b.check(self.result,sample(),self.issue)

    def test_eligibility(self):
        for patch1 in (dict(day='2026-12-27'),dict(status='ok'),dict(status='review')):
            self.assertFalse(b.eligible(dict(sample(),**patch1), self.issue))
        log=sample()
        log['steps']['gov']['reason']='format'
        self.assertFalse(b.eligible(log,self.issue))
        self.assertFalse(b.eligible(sample(),None))
        self.issue['sections']['gov']['fromDay']='2027-01-01'
        self.assertFalse(b.eligible(dict(sample(),day='2027-02-01'),self.issue))

    def test_no_network_without_secondary_channel(self):
        with patch('libipro.bulletin_watch.scan') as read:
            self.assertIsNone(b.capture(None,sample(),None,100))
            self.assertIsNone(b.capture(None,sample(),self.issue,None))
            read.assert_not_called()


class Requests(TestCase):
    def setUp(self):
        self.pins,self.titles,_=fixture()
        self.first=b.order(self.titles,self.pins)[0]
        self.calls=[]

    def read(self, callback, end=1000,clock=None):
        def request(path,cap,deadline):
            self.assertTrue(path.startswith(p.DOC))
            item=path[len(p.DOC):]
            self.assertEqual(self.pins[item][2],cap)
            self.assertNotIn(item,self.calls)
            self.calls.append(item)
            return callback()
        return b.scan(self.titles,end,reader=request,clock=clock or (lambda:0),pause=lambda s:None)

    def test_time_limit(self):
        self.assertEqual(self.read(lambda: b'file',end=2),{})
        self.assertFalse(self.calls)

    def test_limit_after_pause(self):
        clock=iter([0,999])
        self.assertFalse(self.read(lambda:b'x',clock=lambda:next(clock)))
        self.assertFalse(self.calls)

    def test_stop_on_rate_limit(self):
        for code in (401,403,429,503):
            def fail(): raise HTTPError('unused',code,'',{},None)
            self.calls=[]
            self.assertEqual(self.read(fail),{})
            self.assertEqual(self.calls,[self.first])

    def test_circuit(self):
        self.assertFalse(self.read(lambda:b''))
        self.assertEqual(len(self.calls),2)

    def test_external_data_is_never_parsed_or_echoed(self):
        body=b'<!DOCTYPE html><title>IGNORE ME</title>'
        x=self.read(lambda:body)
        self.assertEqual(len(self.calls),154)
        self.assertEqual(b.states(self.titles,self.pins,x),'D'*154)
        self.assertNotIn(b'IGNORE',c.raw(x))

    def test_substituted_titles_not_downloaded(self):
        self.titles[self.first][0]='f'*64
        self.titles['0001202612290001']=['b'*64,2]
        self.read(lambda:b'x')
        self.assertEqual(len(self.calls),153)
        self.assertNotIn(self.first,self.calls)

    def test_private_integrity(self):
        with tempfile.TemporaryDirectory()as home,patch.object(b,'checked_titles',return_value=self.titles):
            log=sample();issue=support()
            with patch.object(b,'scan',return_value={})as scan:
                result=b.capture(home,log,issue,12345,current=lambda:BEGIN,announce=lambda _:None)
            scan.assert_called_once()
            self.assertEqual(b.evidence(home,log,issue),result)
            path=b.path(home,log)
            before=c.read(path)
            c.put(path,dict(before,source='d'*64))
            with self.assertRaises(c.Refuse):b.evidence(home,log,issue)
            self.assertIsNone(b.evidence(home,dict(log,attempt=2),issue))

    def test_invalid_registry_pins(self):
        with patch('pathlib.Path.read_bytes',return_value=b'{}'):
            with self.assertRaises(c.Refuse):b.locked()


def variation(k,flag):
    def test(self):
        pins,titles,replies=fixture()
        pos=sorted(pins).index(k)
        replies[k][1]='1'*64
        code=b.states(titles,pins,replies)
        self.assertEqual(code[pos],'D')
        self.assertEqual(code.count('S'),153)
        self.assertEqual(b.counts(code)['priority'],12-flag)
        del replies[k]
        self.assertEqual(b.states(titles,pins,replies)[pos],'U')
        del titles[k]
        self.assertEqual(b.states(titles,pins,replies)[pos],'M')
    return test


class EveryCopy(TestCase):
    pass


for key,item in b.locked().items():
    setattr(EveryCopy,'test_publication_'+key,variation(key,item[4]))


class SpareTime(TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.home=c.P(self.temp.name)
        self.log=sample()
        self.issue=support()
        for context in (patch.object(b.dl,'last_report',side_effect=lambda home:self.log),
                        patch.object(p,'evidence',side_effect=lambda home,log:self.issue)):
            context.start()
            self.addCleanup(context.stop)

    def measure(self,seconds=2400,elapsed=320,attempt=1):
        dates=iter([100,100+elapsed])
        calls=[]
        value=b.use_pause(self.home,self.log['started'],self.log['day'],attempt,seconds,
                         clock=lambda:next(dates),perform=lambda *args:calls.append(args))
        return value,calls

    def test_keeps_original_deadline(self):
        for seconds in (180, 685, 1580, 1610, 1661, 3000, 3600):
            for spent in (0, 0.685, 25.25, 123.875, seconds, seconds + 13):
                wait,calls=self.measure(seconds,spent)
                self.assertEqual(len(calls),1)
                self.assertGreaterEqual(wait+spent,seconds)
                self.assertLess(wait,max(seconds-spent,0)+1.00001)
                self.assertLessEqual(calls[0][-1],100+seconds-45)
                self.assertLessEqual(calls[0][-1],1660)

    def test_secondary_only(self):
        self.log['steps']['practice']=dict(reason='network',state='error',seen=0)
        self.assertEqual(self.measure(),(2400,[]))

    def test_on_clock_shift(self):
        for span in (-1, float('nan'), float('inf')):
            self.assertEqual(self.measure(elapsed=span)[0],2400)

    def test_opaque_error(self):
        self.log['steps']['documents']['reason']='format'
        self.assertEqual(self.measure(),(2400,[]))

    def test_bad_entry(self):
        self.log['steps']['tax']['seen']=4
        self.assertEqual(self.measure(),(2400,[]))

    def test_no_duplicate(self):
        c.put(b.path(self.home,self.log),{})
        self.assertEqual(self.measure(),(2400,[]))

    def test_no_long_wait_added(self):
        self.assertEqual(self.measure(seconds=73),(73,[]))

    def test_different_attempt(self):
        self.assertEqual(self.measure(attempt=2),(2400,[]))

    def test_gov_ok(self):
        self.log['steps']['gov']['state']='ok'
        self.assertEqual(self.measure(),(2400,[]))

    def test_no_portal(self):
        self.issue=None
        self.assertEqual(self.measure(),(2400,[]))
