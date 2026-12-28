"""Two independent readings of a volatile bulletin, with no public-network calls."""
import copy
import tempfile
import unittest
from libipro import sources as src,fetch,core as c,portal as p
from tests.test_portal import card,run,sample,DAY,LINK

def reply(k,i):
    return card(k,extra='в редакции '+str(i))

def batch(k,page,total=201,variant=''):
    lo=1+200*(page-1)
    hi=min(total,lo+199)
    label='Федеральный закон о поправках в часть вторую Налогового кодекса'if k=='tax'else'Постановление Правительства Российской Федерации о пошлине'
    text='<main>Показаны на странице: с %d по %d из %d '%(lo,hi,total)
    for item in range(lo,hi+1):
        title=label+' '+str(item)+(variant if item==180 else '')
        text+='<a class="documents-item-name" href="/document/000120261221%04d">%s</a>'%(item,title)
    return (text+'</main>').encode()

class Pairs(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.h=c.P(temp.name)
        self.answers=[];self.calls=[]
    def https(self,k,*seq):
        self.answers=list(seq)
        def get(url,headers,cap):
            self.calls.append((url,headers,cap))
            body=self.answers.pop(0)
            if isinstance(body,BaseException):raise body
            if type(body)is int:return body,{},b''
            return 200,{},body
        self.client=fetch.Download(self.h,transport=get,delay=0,retries=0).one_run()
        return src.steady_publications(self.client,p.start(k,DAY),DAY,k)
    def http(self,k,*seq):
        self.answers=list(seq)
        def read(path,*args):
            self.calls.append(path)
            body=self.answers.pop(0)
            if isinstance(body,BaseException):raise body
            return body
        result=run(self.h,read=read,keys=[k])
        self.assertIs(result['authority'],False)
        self.assertEqual(result,p.evidence(self.h,sample()))
        return result['sections'][k]
    def test_second_tls_is_a_veto_only(self):
        k='tax'
        a=reply(k,1)
        x=self.https(k,a,a+b'<!-- new request ID -->')
        self.assertEqual(list(x),[LINK])
        self.assertEqual(len(self.calls),2)
        self.assertEqual(self.calls[0][0],self.calls[1][0])
        self.assertEqual(self.calls[1][1]['Cache-Control'],'no-cache')
        self.assertEqual(len(self.client.events),1)
        self.assertEqual(self.client.events[0]['sha'],c.sha(a))
        self.assertEqual(self.client.seen[self.calls[0][0]].read(),a)
    def test_reject_title_change_without_count_change(self):
        with self.assertRaisesRegex(ValueError,'изменился'):
            self.https('tax',reply('tax',1),reply('tax',2))
    def test_multi_page_https(self):
        z=batch('gov',1),batch('gov',2)
        self.assertEqual(len(self.https('gov',*z,*z)),201)
        self.assertEqual(len(self.calls),4)
        self.assertEqual(len(self.client.events),2)
    def test_multi_page_http(self):
        z=batch('gov',1),batch('gov',2)
        self.assertEqual(self.http('gov',*z,*z)['count'],201)
        self.assertEqual(len(self.calls),4)
    def test_interior_change(self):
        with self.assertRaises(ValueError):
            self.https('gov',batch('gov',1),batch('gov',2),batch('gov',1,variant=' новая'),batch('gov',2))
    def test_reject_different_counts(self):
        with self.assertRaises(ValueError):
            self.https('gov',batch('gov',1),batch('gov',2),batch('gov',1,202),batch('gov',2,202))
    def test_moving_list_cannot_be_reported(self):
        self.assertIsNone(self.http('tax',*(reply('tax',i) for i in (0,1,2))))
        self.assertEqual(len(self.calls),3)
    def test_moving_back_is_not_consecutive(self):
        self.assertIsNone(self.http('gov',*(reply('gov',i) for i in (0,1,0))))
    def test_moving_gov_then_consistent(self):
        result=self.http('gov',*(reply('gov',i)for i in (0,1,1)))
        self.assertEqual(result['count'],1)
        self.assertEqual(len(self.calls),3)
        obj=c.read(p.file(self.h,sample()))
        self.assertEqual(obj['pairs']['gov']['scans'],3)
        self.assertEqual(obj['pairs']['gov']['matched'],c.digest(obj['sections']['gov']['titles']))
    def test_new_page_markup(self):
        result=self.http('gov',reply('gov',5),reply('gov',5)+b'<footer>42</footer>')
        self.assertEqual(result['count'],1)
        self.assertEqual(len(self.calls),2)
    def test_old_receipt_remains_separate(self):
        self.http('gov',reply('gov',5),reply('gov',5))
        fp=p.file(self.h,sample())
        z=c.read(fp)
        chk=p.evidence(self.h,sample())
        z.pop('pairs');c.put(fp,z)
        old=p.evidence(self.h,sample())
        self.assertNotEqual(old['receipt'],chk['receipt'])
        self.assertEqual(old['sections'],chk['sections'])
    def test_refuse_if_document_identity_changes(self):
        self.assertIsNone(self.http('tax',reply('tax',0),card('tax','0001202612210067'),reply('tax',1)))
    def test_recheck_after_http_timeout_is_not_approval(self):
        self.assertIsNone(self.http('tax',reply('tax',0),TimeoutError()))
    def test_https_timeout_after_one_good_result(self):
        with self.assertRaises(TimeoutError):self.https('tax',reply('tax',0),TimeoutError())
    def test_failed_first_request_stops(self):
        with self.assertRaises(ValueError):self.https('gov',503)
        self.assertEqual(len(self.calls),1)

def tls_bad(n,b):
    def test(self):
        with self.assertRaises(ValueError):self.https('gov',reply('gov',0),b)
        self.assertEqual(len(self.calls),2)
    setattr(Pairs,'test_tls_second_'+n,test)
for code in (204,301,302,304,401,403,408,429,500,502,503,504):
    tls_bad('http'+str(code),code)
for tag,body in [('empty',b''),('html',b'<html>not documents</html>'),('oversize',b'0'*4000001),
                 ('wrong_section',card('tax')),('wrong_date',card('gov','0001202612290020'))]:
    tls_bad(tag,body)

def broken(name,change):
    def test(self):
        self.http('gov',reply('gov',1),reply('gov',1))
        fp=p.file(self.h,sample())
        z=copy.deepcopy(c.read(fp))
        change(z['pairs'])
        c.put(fp,z)
        with self.assertRaises(ValueError):p.evidence(self.h,sample())
    setattr(Pairs,'test_invalid_receipt_'+name,test)

for name,x in [('large',4),('bool',True),('small',1),('str','2'),('no_count',None)]:
    broken(name,lambda q,x=x:q['gov'].update(scans=x))
broken('missing',lambda q:q.clear())
broken('extra',lambda q:q.update(tax=q['gov']))
broken('wrong_digest',lambda q:q['gov'].update(matched='b'*64))
broken('no_pages',lambda q:q['gov'].update(previous=[]))
broken('bad_digest',lambda q:q['gov'].update(previous=['bad']))
broken('hidden_field',lambda q:q['gov'].update(unknown=2))

class UnavailableFirst(unittest.TestCase):
    def setUp(self):
        from tests.test_portal import event,BEGIN
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory=c.P(tmp.name)
        self.anchor=BEGIN
        self.event=event
        self.steps=[];self.times=[];self.log=[]
    def call(self,sequence,group='tax',budget=720):
        start=20
        self.payload=list(sequence)
        def pause(seconds):
            nonlocal start
            self.times.append(seconds)
            start+=seconds
        def read(path,cap,end):
            self.steps.append(path)
            result=self.payload.pop(0)
            if isinstance(result,BaseException):raise result
            return result
        x=p.capture(self.directory,sample(),[self.event(group)],reader=read,
                    current=lambda:self.anchor,clock=lambda:start,budget=budget,pause=pause,
                    announce=self.log.append)
        self.assertFalse(x['authority'])
        self.assertEqual(x,p.evidence(self.directory,sample()))
        self.assertNotIn('REMOTE_FAKE_',str(self.log)+c.text(x))
        return x['sections'][group]
    def test_exact_timeout_then_two_readings(self):
        row=reply('tax',1)
        x=self.call([TimeoutError("REMOTE_FAKE_\n::warning::"),row,row])
        self.assertIsNotNone(x)
        self.assertEqual(x['count'],1)
        self.assertEqual(len(self.steps),3)
        self.assertGreaterEqual(max(self.times),4)
        self.assertTrue(any('время ожидания' in v for v in self.log))
    def test_timeout_only_on_first(self):
        row=reply('tax',1)
        self.assertIsNone(self.call([row,TimeoutError(),row,row]))
        self.assertEqual(len(self.steps),2)
    def test_full_retry_then_change(self):
        row=reply('gov',1)
        x=self.call([ConnectionResetError(),row,reply('gov',2),reply('gov',2)],'gov')
        self.assertIsNotNone(x)
        self.assertEqual(len(self.steps),4)
    def test_limited(self):
        row=reply('tax',1)
        self.assertIsNone(self.call([TimeoutError(),TimeoutError(),row,row]))
        self.assertEqual(len(self.steps),2)
    def test_only_one_full_observation(self):
        row=reply('tax',1)
        self.assertIsNone(self.call([TimeoutError(),row,TimeoutError(),row]))
        self.assertEqual(len(self.steps),3)
    def test_no_time_for_retry(self):
        self.assertIsNone(self.call([TimeoutError(),reply('tax',1)],budget=15))
        self.assertEqual(len(self.steps),1)
    def test_long_tax_search(self):
        path=p.addresses('tax',DAY)[len(p.TLS):]
        self.assertGreater(p.wait_for_entry(path,45),12)
        self.assertLessEqual(p.wait_for_entry(path,6),6)
        self.assertEqual(p.wait_for_entry(p.DOC+LINK,60),12)
    def test_http_error_means_stop(self):
        from urllib.error import HTTPError
        self.assertIsNone(self.call([HTTPError('REMOTE_FAKE_',429,'slow',{},None),reply('tax',1)]))
        self.assertEqual(len(self.steps),1)
        self.assertTrue(any('429' in v for v in self.log))
    def test_transport_only(self):
        from urllib.error import URLError
        row=reply('gov',1)
        x=self.call([URLError(TimeoutError('REMOTE_FAKE_')),row,row],'gov')
        self.assertIsNotNone(x)
    def test_invalid_class_not_attempted_again(self):
        self.assertIsNone(self.call([reply('gov',0),reply('tax',0)]))
        self.assertEqual(len(self.steps),1)
        self.assertTrue(any('содерж' in v for v in self.log))
    def test_first_failed_on_page_two(self):
        rows=[(card('gov',count=2)), TimeoutError(), reply('gov',1),reply('gov',1)]
        x=self.call(rows,'gov')
        self.assertIsNotNone(x)
        self.assertEqual(x['count'],1)
        self.assertEqual(self.steps, [p.addresses('gov',DAY,i)[len(p.TLS):] for i in [1,2,1,1]])
