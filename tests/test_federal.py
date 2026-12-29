"""Synthetic navigation and public archive checks. No live calls or non-public files."""
from __future__ import annotations
from unittest import TestCase
from libipro.core import *
from libipro import federal as f, sources, standby, observer
from copy import deepcopy

AT='2026-12-28'
FIRST='2026-07-01'
STEPS={'tax':{'state':'error'},'documents':{'state':'error'}}
def issued(num,stamp='2026-08-04',post=None,slug=None,pdf=None,title='«Название федерального закона»'):
    route=(post or stamp).replace('-','/')
    address=f.BASE+route+'/federalnyy-zakon-'+(slug or str(num))+'-fz.html'
    return (f'<section><a href="{f.BASE}download/{pdf or num}/">Приложение</a>'
            f'<div class="title"><a href="{address}"><p>№ {num}-ФЗ</p> {title}</a></div>'
            f'<p class="data">{ru(stamp)}</p></section>').encode()
def parse(blob):return f.cards(sources.dom(blob))
FRONT=issued(103)+issued(102)
LOWER=issued(101,'2026-06-29')
def scan(*bodies):
    rest=iter(bodies[1:])
    return f.scan(bodies[0],FIRST,AT,lambda *a:next(rest))
def read(data=FRONT,steps=STEPS,error=None,budget=155):
    visited=[]
    def hit(url,limit,n):
        visited.append(url)
        if error:raise error
        if url==f.BASE:return data
        if url==f.BASE+'2/':return LOWER
        if url==f.BASE+'download/5572/':return b'%PDF-1.4\nTEST\n%%EOF'
        raise AssertionError('Нет такого адреса')
    return f.read(AT,steps,data,hit,lambda _:None,observer.failure,budget=budget),visited

class Publication(TestCase):
    def test_uses_card_date(self):
        row=parse(issued(293,post='2026-08-05',slug='-293'))['2026-293']
        self.assertEqual(row[0],'2026-08-04')
        self.assertTrue(row[-1])
    def test_not_the_adjacent_card(self):
        self.assertRaises(Refuse,parse,issued(373,slug='374'))
    def test_publication_suffix_distinguishes_an_alias(self):
        blob=issued(391,slug='390').replace(b'-fz.html',b'-fz-2.html')
        self.assertTrue(parse(blob)['2026-391'][-1])
    def test_no_number_from_mismatched_year(self):
        self.assertRaises(Refuse,parse,issued(17,post='2025-08-04'))
    def test_russian_date_required(self):
        self.assertRaises(Refuse,parse,issued(100).replace(b'04.08.2026',b'31.11.2026'))
    def test_reject_ambiguous_source(self):
        self.assertRaises(Refuse,parse,issued(17).replace(b'www.pnp.ru/law/download',b'invalid.example/law/download'))
    def test_reject_two_dates(self):
        self.assertRaises(Refuse,parse,issued(6).replace(b'</section>',b'<p class="data">01.01.2026</p></section>'))
    def test_no_edition_without_boundary(self):
        self.assertRaises(Refuse,scan,FRONT,FRONT)
    def test_page_switch_halfway(self):
        self.assertRaises(Refuse,scan,FRONT,LOWER,issued(104)+issued(103))
    def test_gap_between_pages(self):
        self.assertRaises(Refuse,scan,FRONT,issued(100,'2026-06-29'),FRONT)
    def test_repeated_document_across_pages(self):
        self.assertRaises(Refuse,scan,FRONT,issued(101,'2026-06-29',pdf=102),FRONT)
    def test_bad_order(self):
        self.assertRaises(Refuse,scan,FRONT,issued(101,'2026-08-12')+issued(100,'2026-06-26'),FRONT)
    def test_same_day_numbers_need_not_be_in_order(self):
        head=issued(102)+issued(103)
        self.assertEqual(scan(head,LOWER,head)['total'],2)
    def test_date_outside_interval(self):
        self.assertRaises(Refuse,scan,issued(411,'2026-12-29'),issued(410,'2026-06-26'),issued(411,'2026-12-29'))
    def test_first_page_only(self):
        head=FRONT+LOWER
        a=scan(head,head)
        self.assertEqual((a['pages'],a['total']),(1,2))
    def test_skip_non_tax(self):
        self.assertFalse(scan(FRONT,LOWER,FRONT)['tax'])
    def test_new_act_not_preapproved(self):
        body=issued(103,title='«Изменения Налогового кодекса РФ»')+issued(102)
        z=scan(body,LOWER,body)
        self.assertEqual(len(z['tax']),1)
        self.assertEqual(f.counts({'index':z,'files':{}})['other'],1)
    def test_no_title_in_public_log(self):
        s=issued(103,title='«Изменение Налогового кодекса РФ»')+issued(102)
        self.assertNotIn('Изменение',text(scan(s,LOWER,s)))
    def test_source_quotes(self):
        self.assertEqual(f.shape('«Внести  изменения»'),f.shape('"Внести изменения"'))

class Recovery(TestCase):
    def setUp(self):
        self.info,self.urls=read()
        self.log=dict(day=AT,steps=deepcopy(STEPS))
    def verify(self):
        f.check(self.info,self.log,sha(FRONT),standby.FAULTS)
    def reject(self):
        self.assertRaises(Refuse,self.verify)
    def test_pins_with_official_publication(self):
        locks=readfile('data/published-locks.json.gz')['rf']['tax']
        anchors={k:v for k,v in f.ANCHORS.items() if v[2]}
        self.assertEqual(set(anchors),set(locks))
        raw=gzip.decompress((ROOT/'tests/fixtures/publication-0.html.gz').read_bytes())
        doc=sources.dom(raw)
        for el in doc.xpath('//a[contains(@class,"documents-item-name")]'):
            k=el.get('href').split('/')[-1]
            label=sources.label(el)
            self.assertEqual(sha(label.encode()),locks[k])
            num,date,title,*_=anchors[k]
            lead='Федеральный закон от '+ru(date)+' № '+num+'-ФЗ '
            self.assertTrue(label.startswith(lead))
            self.assertEqual(sha(f.shape(label[len(lead):]).encode()),title)
        self.assertEqual(digest(f.ANCHORS),f.PIN)
    def test_no_extra_calls_if_primary_is_available(self):
        good=deepcopy(STEPS)
        for row in good.values():row['state']='ok'
        info,visits=read(steps=good)
        self.assertFalse(visits)
        f.check(info,dict(steps=good),None,standby.FAULTS)
        self.assertFalse(f.summary(info))
    def test_direct_pdf_even_if_page_unavailable(self):
        info,visits=read(data=None)
        self.assertEqual(visits,[f.BASE+'download/5572/'])
        self.assertEqual(info['fault'],'other')
        self.assertEqual(f.counts(info)['different'],1)
    def test_changed_pdf_no_credit(self):
        self.verify()
        self.assertEqual(f.counts(self.info)['pages'],0)
        self.assertEqual(f.counts(self.info)['different'],1)
    def test_timeout_no_credit(self):
        d,_=read(error=TimeoutError('private'))
        self.assertEqual(f.counts(d)['noData'],1)
        self.assertEqual(d['fault'],'timeout')
        self.assertNotIn('private',text(d))
    def test_hard_time_limit(self):
        d,visits=read(budget=1)
        self.assertFalse(visits)
        self.assertEqual(d['files'][f.LAW_425]['fault'],'budget')
    def test_all_archive_matches_explained(self):
        idx=self.info['index']
        idx.update(total=193,oldest='2026-07-04',newest='2026-12-16',pages=10,
                   tax=[[v[1],v[0],v[2],v[3]]for v in f.ANCHORS.values()if v[2]])
        self.info['files']={k:{'sha256':v[4],'fault':None}for k,v in f.ANCHORS.items()}
        self.verify()
        self.assertEqual(f.counts(self.info),dict(same=10,different=0,pdf=10,noData=0,pages=709,titles=9,known=9,other=0))
        self.info['index']['tax'][0][2]='f'*64
        self.reject()
    def test_wrong_period(self):
        self.info['index']['start']='2026-01-01'
        self.reject()
    def test_wrong_first_page(self):
        self.info['index']['source']='e'*64
        self.reject()
    def test_changed_count(self):
        self.info['index']['total']=0
        self.reject()
    def test_other_website(self):
        self.info['unsafe']='not allowed'
        self.reject()
    def test_footnote_lost(self):
        self.info['files']={}
        self.reject()
    def test_no_count_for_missing_document(self):
        self.info['files'][f.LAW_425]['fault']='budget'
        self.reject()
    def test_double_reporting(self):
        self.log['steps']['tax']['state']='ok'
        self.reject()
    def test_bad_hash_length(self):
        self.info['files'][f.LAW_425]['sha256']='e'*63
        self.reject()
    def test_primary_cannot_be_issued_as_backup(self):
        self.log['steps']['documents']['state']='ok'
        self.reject()

from libipro.core import read as _read
def readfile(path):return _read(ROOT/path)

# A single reviewed posting has a typo in its URL. A different adjacent card remains invalid.
def dec(num,slug=None,pdf=None,title='«Изменение закона о развитии»',when='2026-12-28',post='2026-12-29'):
    return issued(num,when,post,str(slug or num),pdf,title).replace('-ФЗ</p>'.encode(),b'</p>').replace(b'-fz.html',b'.html')

REVIEWED='«О внесении изменения в статью 18 Федерального закона «О развитии сельского хозяйства»'
def typo(**kw):
    return dec(**dict(dict(num=415,slug=815,pdf=6161,title=REVIEWED),**kw))

class December(TestCase):
    def test_number_without_suffix(self):
        self.assertEqual(parse(dec(418,post='2026-12-28')),parse(issued(418,'2026-12-28',title='«Изменение закона о развитии»')))
    def test_opening_without_typographic_quotes(self):
        for head in ('О внесении изменений в федеральный закон','Об изменении статей','"О введении в действие"'):
            with self.subTest(text=head):self.assertEqual(parse(dec(420,title=head))['2026-420'][2],head)
    def test_require_recognised_form(self):
        for broken in (dec(417,title='Чужая запись'),dec(416,slug=415),dec(414).replace(b'www.pnp.ru',b'untrusted.invalid'),dec(414).replace('№ 414'.encode(),'№ 414-ФКЗ'.encode())):
            with self.subTest():self.assertRaises(Refuse,parse,broken)
    def test_exact_posting(self):
        self.assertEqual(parse(typo()),{'2026-415':('2026-12-28','415',REVIEWED,6161,True)})
    def test_pin_is_narrow(self):
        for kw in (dict(pdf=6162),dict(title=REVIEWED+' тест'),dict(slug=816),dict(num=416),
                   dict(when='2026-12-29'),dict(post='2026-12-28')):
            with self.subTest(kw=kw):self.assertRaises(Refuse,parse,typo(**kw))
    def test_crosscheck_required_for_typo(self):
        for answer in (b'%PDF-1.5\nBAD\n%%EOF',b'',b'{}'):
            urls=[]
            def retrieve(u,*args):
                urls.append(u)
                return answer if 'download/'in u else dec(414,when='2026-06-01')
            self.assertRaises(Refuse,f.scan,typo(),FIRST,'2026-12-29',retrieve)
            self.assertEqual(urls,[f.BASE+'download/6161/'])

class SecondPublisher(TestCase):
    def setUp(self):
        from libipro import tax_watch as tw
        self.tw=tw
        self.pins=tw.locked()
        self.keys=sorted(self.pins)
        self.valid=read()[0]
        self.idx=self.valid['index']
        self.idx.update(newest=AT,total=11,tax=[
            [AT,v[3],v[4],6200+i] for i,v in enumerate(self.pins.values())])
        self.valid['prints']={k:dict(sha256=v[2],fault=None)for k,v in self.pins.items()}
        self.log=dict(day=AT,steps=deepcopy(STEPS))
    def verify(self):
        f.check(self.valid,self.log,sha(FRONT),standby.FAULTS)
    def test_all_matches(self):
        self.verify()
        self.assertEqual(self.tw.print_states(self.valid),{k:'same'for k in self.keys})
        obs={k:o[:3]for k,o in self.pins.items()}
        cmp=self.tw.summary(dict(taxCopies=obs,sections={'tax':{'sample':self.keys}}),self.valid)
        self.assertEqual(cmp,{k:['same','same','same']for k in self.keys})
        self.assertEqual(f.counts(self.valid)['same'],0)
    def test_refuse_removed_set(self):
        self.valid.pop('prints')
        self.assertRaises(Refuse,self.verify)
    def test_refuse_missing_repeated_or_extra_print(self):
        rows=self.valid['prints']
        for bad in ({},dict(rows,extra={}),dict(list(rows.items())[1:]),[],None):
            self.valid['prints']=bad
            with self.subTest():self.assertRaises(Refuse,self.verify)
    def test_refuse_unlinked_target(self):
        for n,value in [(0,'2026-12-16'),(1,'999'),(2,'a'*64)]:
            pending=deepcopy(self.idx['tax'])
            self.idx['tax'][0][n]=value
            with self.subTest(column=n):self.assertRaises(Refuse,self.verify)
            self.idx['tax']=pending
    def test_refuse_mixed_or_fake_proof(self):
        for d in [None,{},dict(sha256='?',fault=None),dict(sha256='a'*64,fault='timeout'),
                  dict(sha256=None,fault=None),dict(sha256=None,fault='pass'),dict(sha256='b'*64,fault=None,equal=True)]:
            self.valid['prints'][self.keys[0]]=d
            with self.subTest():self.assertRaises(Refuse,self.verify)
    def test_shortage_and_changed_document_never_pass(self):
        for value,status in [(dict(sha256='f'*64,fault=None),'different'),(dict(sha256=None,fault='timeout'),'unread')]:
            self.valid['prints'][self.keys[0]]=value
            self.verify()
            self.assertEqual(self.tw.print_states(self.valid)[self.keys[0]],status)
            self.assertIn('3 из 4',f.summary(self.valid))
    def test_opaque_http_result_stays_separate(self):
        obs={k:[o[0],0,None]for k,o in self.pins.items()}
        x=self.tw.summary(dict(taxCopies=obs,sections={'tax':{'sample':self.keys}}),self.valid)
        self.assertEqual(x,{k:['unread','same','same']for k in self.keys})
    def test_budget_and_fresh_opaque_downloads(self):
        from unittest.mock import patch
        sent=[]
        def fetch(url,timeout,cap):
            sent.append(url)
            if url==f.BASE+'download/6201/':raise TimeoutError
            return b'%PDF-\nTEST\n%%EOF'
        step=dict(STEPS,documents=dict(state='ok'))
        with patch.object(f,'scan',return_value=self.idx):
            res=f.read(AT,step,FRONT,fetch,lambda n:None,observer.failure)
            expired=f.read(AT,step,FRONT,fetch,lambda n:None,observer.failure,budget=0)
        self.assertEqual(list(res['prints']),self.keys)
        self.assertEqual(sent,[f.BASE+f'download/{6200+i}/' for i in (0,1,2,3,1)])
        self.assertEqual(self.tw.print_states(res)[self.keys[1]],'unread')
        self.assertEqual(self.tw.print_states(expired),{k:'unread'for k in self.keys})
    def observe_attachments(self,supply,stamp=None,rest=None,budget=240):
        from unittest.mock import patch
        stamp=[0] if stamp is None else stamp
        def pause(n):
            stamp[0]+=n
            if rest is not None:rest.append(n)
        calls=[]
        def fetch(u,t,cap):
            self.assertEqual(cap,22_000_000)
            calls.append((u,t))
            return supply(int(u.rstrip('/').rsplit('/',1)[1]),t)
        with patch.object(f,'scan',return_value=self.idx):
            info=f.read(AT,STEPS,FRONT,fetch,pause,observer.failure,budget=budget,clock=lambda:stamp[0])
        return info,calls
    def test_current_prints_before_archive_and_long_read_for_bound_volume(self):
        info,calls=self.observe_attachments(lambda i,t:b'%PDF-X\n%%EOF')
        self.assertEqual([r[0] for r in calls],[f.BASE+'download/'+str(i)+'/'for i in (6200,6201,6202,6203,5572)])
        self.assertTrue(all(0<t<=40 for u,t in calls[:-1]))
        self.assertTrue(70<=calls[-1][1]<=90)
        self.assertEqual(f.counts(info)['different'],1)
    def test_one_dropped_transfer_retried_only_after_the_queue(self):
        import urllib.error,http.client
        for fault in (TimeoutError(),ConnectionResetError(),http.client.IncompleteRead(b''),
                      urllib.error.URLError(TimeoutError()),http.client.RemoteDisconnected()):
            with self.subTest(kind=type(fault).__name__):
                events=[];rests=[]
                def read(n,t):
                    events.append(n)
                    if n==6201 and events.count(n)==1:raise fault
                    return b'%PDF-2.0\n%%EOF'
                info,calls=self.observe_attachments(read,rest=rests)
                self.assertEqual(events,[6200,6201,6202,6203,5572,6201])
                self.assertTrue(any(n>=3 for n in rests))
                self.assertEqual(self.tw.print_states(info)[self.keys[1]],'different')
                self.assertEqual(info['prints'][self.keys[1]]['sha256'],sha(b'%PDF-2.0\n%%EOF'))
    def test_no_mass_retries_on_long_outage(self):
        def lost(n,t):raise TimeoutError()
        info,calls=self.observe_attachments(lost)
        self.assertEqual(len(calls),7)
        self.assertTrue(all(sum(x==u for x,t in calls)<=2 for u,t in calls))
        self.assertEqual(self.tw.print_states(info),dict.fromkeys(self.keys,'unread'))
        self.assertEqual(f.counts(info)['noData'],1)
    def test_never_retry_policy_tls_or_pdf_errors(self):
        import ssl,urllib.error
        for fault in (ssl.SSLCertVerificationError(),urllib.error.HTTPError(f.BASE,403,'',{},None),
                      urllib.error.HTTPError(f.BASE,429,'',{},None),ValueError(),b'<!doctype html>',b'%PDF-X'):
            with self.subTest(name=type(fault).__name__):
                def fetch(n,t):
                    if n!=6200:return b'%PDF-\n%%EOF'
                    if isinstance(fault,bytes):return fault
                    raise fault
                info,calls=self.observe_attachments(fetch)
                self.assertEqual(1,len([v for v in calls if '/6200/'in v[0]]))
                self.assertEqual(self.tw.print_states(info)[self.keys[0]],'unread')
                if getattr(fault,'code',None)in (429,403):self.assertEqual(len(calls),1)
    def test_time_limit_applies_to_returned_file_and_next_requests(self):
        at=[0]
        def drift(n,t):
            at[0]+=41
            return b'%PDF-\n%%EOF'
        info,calls=self.observe_attachments(drift,stamp=at,budget=39)
        self.assertEqual(len(calls),1)
        self.assertLess(calls[0][1],39)
        self.assertEqual(self.tw.print_states(info),dict.fromkeys(self.keys,'unread'))
        self.assertEqual(info['prints'][self.keys[0]]['fault'],'timeout')
        self.assertEqual(info['files'][f.LAW_425]['fault'],'budget')
    def test_no_extra_read_if_pause_consumes_remaining_time(self):
        def fail(n,t):raise ConnectionResetError
        info,calls=self.observe_attachments(fail,budget=8)
        self.assertTrue(len(calls)<=5)
        self.assertEqual(len(set(u for u,t in calls)),len(calls))
        self.assertTrue(all(0<t<=8 for u,t in calls))
        self.assertTrue(all(p['fault'] and p['sha256'] is None for p in info['prints'].values()))
    def test_no_extra_when_different_title(self):
        from unittest.mock import patch
        for row in self.idx['tax']:row[2]='a'*64
        step=dict(STEPS,documents=dict(state='ok'))
        with patch.object(f,'scan',return_value=self.idx):
            info=f.read(AT,step,FRONT,lambda *_:self.fail(),lambda n:None,observer.failure)
        self.assertNotIn('prints',info)
        self.assertEqual(self.tw.print_states(info),{})
