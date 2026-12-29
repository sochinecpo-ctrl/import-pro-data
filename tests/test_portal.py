"""Regression for the read-only catalogue, without internet, tokens or a personal account."""
import copy, tempfile, unittest
from unittest.mock import patch
from libipro import core as c,portal as p,crosscheck,sources as src

DAY="2026-12-28"; BEGIN=DAY+'T10:12:12+00:00'
T0=DAY+'T10:11:00+00:00'
LINK='0001202612210020'
def sample():
    return dict(day=DAY,attempt=1,head='a'*64,status='error',started=T0,trace={'ref':'a'},
      steps={k:dict(reason='network',state='error',seen=0)for k in p.KEYS})
def event(k):
    if k=='documents':u=p.TLS+p.DOC+next(iter(crosscheck.reference()['pdf']))
    else:u=p.addresses(k,DAY)
    return {'url':u,'error':'URLError <urlopen error timed out>'}
def card(k,i=LINK,extra='',count=1):
    prefix='Федеральный закон о поправках в часть вторую Налогового кодекса'if k=='tax'else'Постановление Правительства Российской Федерации о пошлине'
    return (f'<main>Показаны на странице: с 1 по 1 из {count} <a class="documents-item-name" '
            f'href="/document/{i}">{prefix} {extra}</a></main>').encode()
def fake(path,cap,end):
    if path.startswith(p.DOC):return b'unknown'
    return card('gov'if 'government'in path else'tax')
def run(h,log=None,read=fake,keys=p.KEYS,**kw):
    return p.capture(h,log or sample(),list(map(event,keys)),reader=read,current=lambda:BEGIN,
           pause=lambda s:None,announce=lambda s:None,**kw)

class Tests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.h=c.P(tmp.name)
    def test_independent_without_change(self):
        log=sample();before=c.digest(log)
        x=run(self.h,log)
        self.assertEqual(x,p.evidence(self.h,log));self.assertEqual(c.digest(log),before)
        self.assertFalse(x['authority']);self.assertEqual(x['method'],'http')
        self.assertFalse((self.h/'public').exists());self.assertFalse((self.h/'health.json').exists())
        self.assertEqual(x['sections']['documents']['changed'],34)
        self.assertEqual(x['sections']['gov']['alerts'],1)
        self.assertEqual(x['sections']['gov']['sample'],[LINK])
        self.assertGreater(x['sections']['gov']['missing'],0)
        self.assertNotIn('о пошлине',c.text(c.read(p.file(self.h,log))))
        self.assertNotIn('unknown',c.text(c.read(p.file(self.h,log))))
        self.assertNotIn('http://',''.join(p.lines(x)))
        self.assertIn(p.TLS+'/document/'+LINK,''.join(p.lines(x)))
    def test_retries_preserve_earlier_receipt(self):
        log=sample();x=run(self.h,log);log['at']=DAY+'T13:23:11+00:00'
        self.assertEqual(x,p.evidence(self.h,log))
        log['attempt']+=1
        self.assertIsNone(p.evidence(self.h,log))
        with self.assertRaises(ValueError):p.check(x,log)
    def test_no_tls_substitution(self):
        for why in ['certificate verify failed','HTTP 403','HTTPS timeout','TLS handshake timed out',
                    'http://other.invalid','timed out. Try another server','ssl.SSLError','HTTP 503','TimeoutError other']:
            self.assertEqual(p.eligible(sample(),[{**event(k),'error':why} for k in p.KEYS],crosscheck.reference()),[])
    def test_timeouts(self):
        for why in ['TimeoutError timed out','URLError <urlopen error [Errno 110] Connection timed out>',
                    'URLError <urlopen error [Errno 60] Operation timed out>','URLError <urlopen error timed out>']:
            self.assertEqual(p.eligible(sample(),[{**event(k),'error':why}for k in p.KEYS],crosscheck.reference()),list(p.KEYS))
    def test_just_network(self):
        for k in p.KEYS:
            for part in [dict(reason='format'),dict(state='review'),dict(state='ok'),dict(seen=1)]:
                v=sample();v['steps'][k].update(part)
                self.assertNotIn(k,p.scope(v))
        self.assertIsNone(run(self.h,{**sample(),'status':'published'}))
    def test_partial_other_sections(self):
        def broken(path,cap,end):
            if path.startswith('/search/government'):raise OSError('not available')
            return fake(path,cap,end)
        v=run(self.h,read=broken)['sections']
        self.assertEqual(v['tax']['count'],1)
        self.assertIsNone(v['gov'])
        self.assertEqual(v['documents']['changed'],34)
    def test_budget(self):
        obj=run(self.h,read=lambda *a:self.fail('outside the budget'),budget=0)
        self.assertIsNone(obj['sections']['tax'])
        self.assertIsNone(obj['sections']['gov'])
        self.assertEqual(obj['sections']['documents']['unread'],34)
    def test_docs_no_reply(self):
        attempted=[]
        def broken(path,*a):attempted.append(path);raise TimeoutError()
        x=run(self.h,read=broken,keys=['documents'])
        self.assertEqual(set(x['sections']),{'documents'})
        self.assertEqual(len(attempted),2)
        self.assertEqual(x['sections']['documents']['unread'],34)
    def test_fewer_than_three_host_timeouts(self):
        attempted=[]
        def bad(path,*a):attempted.append(path);raise OSError()
        x=run(self.h,read=bad)
        self.assertEqual(len(attempted),3)
        self.assertIsNone(x['sections']['tax'])
        self.assertIsNone(x['sections']['gov'])
        self.assertEqual(x['sections']['documents']['unread'],34)
    def test_pinned_file_different(self):
        known=crosscheck.reference()
        hashes={n:[q['bytes'],q['sha256']]for n,q in known['pdf'].items()}
        self.assertEqual(p.inventory(hashes,known)['equal'],34)
        for n in hashes:
            q=copy.deepcopy(hashes)
            q[n][1]='0'*64
            self.assertEqual(p.inventory(q,known)['changed'],1)
            q[n]=[hashes[n][0]-1,hashes[n][1]]
            self.assertEqual(p.inventory(q,known)['equal'],33)
            del q[n]
            self.assertEqual(p.inventory(q,known)['unread'],1)
    def test_page_count_changes(self):
        with self.assertRaises(ValueError):p.catalogue('gov',DAY,lambda *a:card('gov',count=2))
        with self.assertRaises(ValueError):p.catalogue('tax',DAY,lambda *a:card('gov'))
    def test_injection_not_persisted(self):
        x=run(self.h,read=lambda *a:card('gov',extra='FORMULA=BAD &amp; [TEXT]'), keys=['gov'])
        self.assertNotIn('FORMULA',c.text(x))
        self.assertNotIn('FORMULA',c.text(c.read(p.file(self.h,sample()))))
    def test_too_big(self):
        x=run(self.h,read=lambda *a:b'u'*(p.LIMIT+1),keys=['gov'])
        self.assertIsNone(x['sections']['gov'])
    def test_bad_identifier(self):
        for i in ['0001202612311234','9999202612250000','0001202613320001','00012026123107','0001202501010000']:
            with self.assertRaises(ValueError):p.catalogue('gov',DAY,lambda *a:card('gov',i))
    def test_pin_window_transition(self):
        p1=p.start('gov','2027-01-01');self.assertEqual(p1,'2026-10-01')
        self.assertEqual(p.start('tax','2027-01-29'),'2027-01-01')
        self.assertIn('01.01.2027',p.addresses('tax','2027-01-29'))
        self.assertNotIn('2026',p.addresses('tax','2027-02-09'))
    def test_not_a_proxy(self):
        for path in ['https://other.invalid','//host.invalid/path','/admin','/file/pdf?eoNumber='+LINK,
                     '/file/pdf?eoNumber=0001202203070001&next=1','/search/government?Name=post',
                     '/search/?Name=1;run','/search/government#test','/a\r\nHeader: value','/search/../join']:
            with patch('urllib.request.build_opener')as mock:
                with self.assertRaises((ValueError,KeyError)):p.get(path,p.LIMIT,0)
                mock.assert_not_called()
    def test_no_redirect(self):
        self.assertIsNone(p.NoRedirect().redirect_request(None,None,302,None,None,'http://other.invalid/'))
    def test_cannot_insert_fake_day(self):
        q=run(self.h,keys=['tax'])
        for stamp in ['2026-12-27T10:12:12+00:00','2026-12-29T10:12:12+00:00',T0]:
            with self.assertRaises(ValueError):p.check({**q,'at':stamp},sample())
    def test_cannot_mix_runs(self):
        q=run(self.h)
        for field,value in [('started',DAY+'T10:11:29+00:00'),('day','2026-12-29'),('head','f'*64),('attempt',3),('trace',{}),('status','published')]:
            with self.assertRaises(ValueError):p.check(q,{**sample(),field:value})
    def test_healthy_section_must_not_be_touched(self):
        doc=sample();doc['steps']['documents']['state']='ok'
        x=run(self.h,doc);self.assertNotIn('documents',x['sections'])
    def test_receipt_is_bound_to_file(self):
        v=sample();x=run(self.h,v)
        loc=p.file(self.h,v);row=c.read(loc)
        # Two matching scans now reject tampering before the report can be returned.
        old=copy.deepcopy(row)
        row['sections']['gov']['titles'][LINK][0]='a'*64
        c.put(loc,row)
        with self.assertRaises(ValueError):p.evidence(self.h,v)
        # Retain the original test against a one-read archive.
        old.pop('pairs')
        c.put(loc,old)
        y=p.evidence(self.h,v)
        self.assertNotEqual(x,y)
        old['sections']['gov']['titles'][LINK][0]='a'*64
        c.put(loc,old)
        self.assertNotEqual(y,p.evidence(self.h,v))
    def test_official_downloader_stays_https(self):
        for u in [p.BASE+'/',p.BASE+p.DOC+'0001202203070001',p.BASE+'/search/government']:
            with self.assertRaises(ValueError):c.official(u)

def bad_case(label,route,value):
    def test(self):
        data=copy.deepcopy(READY);branch=data
        for n in route[:-1]:branch=branch[n]
        branch[route[-1]]=value
        with self.assertRaises((ValueError,TypeError,KeyError)):p.check(data,sample())
    setattr(Tests,'test_reject_'+label,test)
with tempfile.TemporaryDirectory() as d:READY=run(d)
for k,v in {'method':'https','format':'changed','authority':True,'link':'b'*64,'receipt':'bad','extra':1,'sections':{}}.items():
    bad_case('top_'+k,[k],v)
for k,v in dict(total=True,equal=34,pages=900,bytes=1,changed=-1,unread=1,body='',id='x').items():
    bad_case('document_'+k,['sections','documents',k],v)
for k in ('gov','tax'):
    for prop,v in dict(count=False,added=3,modified=-1,missing=4500,same=1,alerts=2,sample=['https://example.invalid'],lastDay='2027-01-21',fromDay='2026-12-29',listing='bad',pages=3,x=1).items():
        bad_case(k+'_'+prop,['sections',k,prop],v)

class TitleReview(unittest.TestCase):
    def test_missing(self):
        for key,title in [('tax','  '),('gov',None),('misc','Таможенная пошлина')]:
            with self.assertRaises(c.Refuse):src.domestic_topic(key,title)
    def test_same_number_different_year_and_type(self):
        from libipro import weekly
        lines=[dict(n=1,title='№ 49 от 7 декабря 2026 г. (Часть IV)',
                    pages=[[['Постановление','04.12.2026','719','Акт',7]]])]
        for kind,dt in [('Постановление','2015-07-17'),('Постановление','2026-06-10'),
                        ('Постановление','2025-12-04'),('Распоряжение','2026-12-04')]:
            self.assertEqual(weekly.analysis(lines,DAY,{(kind,'719',dt):'Акт'})['paired'],0)
        self.assertEqual(weekly.analysis(lines,DAY,{('Постановление','719','2026-12-04'):'Акт'})['paired'],1)
    def test_review_without_promoting_the_title(self):
        s=card('gov').replace('о пошлине'.encode(),'О внесении изменений в некоторые акты'.encode())
        with tempfile.TemporaryDirectory()as d:
            result=run(c.P(d),read=lambda *a:s,keys=['gov'])
            self.assertFalse(result['authority'])
            z=result['sections']['gov']
            self.assertEqual((z['alerts'],z['sample'],z['amendments'],z['checkIds']),(0,[],1,[LINK]))
            z['sample']=[LINK];z['alerts']=1
            with self.assertRaises(c.Refuse):p.check(result,sample())
    def test_duplicate_link_in_two_groups(self):
        with tempfile.TemporaryDirectory()as d:
            result=run(c.P(d),keys=['gov'])
            sec=result['sections']['gov']
            sec.update(amendments=1,checkIds=[LINK],count=2,added=2)
            with self.assertRaises(c.Refuse):p.check(result,sample())
    def test_checklist_maximum(self):
        rows={'000120261221'+str(i).zfill(4):['c'*64,2]for i in range(1,61)}
        s=p.section('gov',DAY,dict(pages=['d'*64],titles=rows),dict(gov={}))
        self.assertEqual([len(s['checkIds']),s['alerts'],s['amendments']],[40,0,60])
    def test_real_collector_reports_only_unseen(self):
        from libipro import collect
        class Seen:
            date=DAY
            known={'rf':{'gov':{LINK:c.sha('О вывозе'.encode())}}}
            docs={}
            warnings=[]
            def alert(self,*a):self.warnings.append(a[0])
        test=Seen()
        collect.Collector.domestic_titles(test,{'gov':{LINK:'О вывозе','0001202612210021':'Об изменении некоторых актов',
          '0001202612210022':'О косвенных налогах','0001202612210023':'О назначении члена совета'}})
        self.assertEqual(sorted(test.warnings),['rf-0001202612210021','rf-0001202612210022'])
        self.assertTrue(all(d.get('state')!='approved' for d in test.docs.values()))
def topic(title,level):
    def case(self):
        self.assertEqual(src.domestic_topic('gov',title),level)
        self.assertEqual(src.domestic_topic('tax',title),1)
    return case

for bucket,titles in enumerate((
    ['О награждении','О назначении заместителя','О квоте для обучения иностранных граждан',
     'О проведении форума','Об утверждении календаря','Об изменении фамилии'],
    ['О ввозе семян','Временный запрет на вывоз серы','О налогообложении по косвенным налогам',
     'О внешнеторговых операциях','О тарифных квотах','Об экспорте','О лицензировании','О специальных защитных мерах',
     'О технологическом сборе','О таможне','О подтверждении происхождения','О маркировке','О льготах по акцизу',
     'Об утилизационном сборе','О торговых преференциях','ИЗМЕНЕНИЕ\nТАМОЖЕННЫХ ПОШЛИН','Об антидемпинговой мере',
     'О внесении изменений в некоторые акты о ввозе'],
    ['О внесении изменений в некоторые акты Правительства','О внесении изменения в постановление № 719',
     'О приостановлении действия отдельных положений постановления','О признании утратившим силу распоряжения',
     'Об изменении некоторых актов','О признании недействующим решения'])):
    for ix,title in enumerate(titles):
        setattr(TitleReview,'test_topic_'+str(bucket)+'_'+str(ix+1),topic(title,bucket))

class UnknownSubject(unittest.TestCase):
    name='Распоряжение Правительства Российской Федерации от 19.12.2026 № 3994-р'
    def test_only_number_and_date(self):
        self.assertEqual(src.domestic_topic('gov',self.name),3)
        self.assertEqual(src.domestic_topic('gov',self.name+' ""'),3)
        self.assertEqual(src.domestic_topic('gov',self.name.replace('Распоряжение','Постановление').replace('-р','')),3)
    def test_subject_present(self):
        self.assertEqual(src.domestic_topic('gov',self.name+' "О поощрении"'),0)
        self.assertEqual(src.domestic_topic('gov',self.name+' "О пошлине"'),1)
    def test_already_known_unnamed(self):
        rows={LINK:[c.sha(self.name.encode()),3]}
        v=p.section('gov',DAY,dict(titles=rows,pages=['a'*64]),dict(gov={LINK:rows[LINK][0]}))
        self.assertEqual((v['same'],v['untitled'],v['untitledIds']),(1,0,[]))
    def test_aggregate_collector(self):
        from libipro import collect
        class Box:
            date=DAY
            known={'rf':{'gov':{}}}
            docs={}
            warnings=[]
            def alert(self,*v):self.warnings.append(v)
        x=Box()
        items={'0001202612210010':self.name,'0001202612210011':self.name.replace('3994','3997')}
        collect.Collector.domestic_titles(x,{'gov':items})
        self.assertEqual(len(x.warnings),1)
        self.assertEqual(x.warnings[0][0],'rf-untitled')
        self.assertEqual(x.warnings[0][-1],sorted('law'+n for n in items))
    def test_no_unnamed_acts_as_confirmed_zeros(self):
        page=card('gov').replace('Постановление Правительства Российской Федерации о пошлине'.encode(),self.name.encode())
        with tempfile.TemporaryDirectory()as d:
            report=run(c.P(d),keys=['gov'],read=lambda *a:page)
            z=report['sections']['gov']
            self.assertEqual((z['untitled'],z['amendments'],z['alerts'],z['untitledIds']),(1,0,0,[LINK]))
            for k,bad in [('untitled',False),('untitled',2),('untitledIds',[]),('untitledIds',[LINK,LINK]),
                          ('untitledIds',['0001202512210001']),('untitledIds',['http://example.invalid'])]:
                tmp=copy.deepcopy(report);tmp['sections']['gov'][k]=bad
                with self.assertRaises(c.Refuse):p.check(tmp,sample())
    def test_maximum_ids(self):
        rows={'000120261221'+str(i).zfill(4):['c'*64,3]for i in range(1,201)}
        z=p.section('gov',DAY,dict(pages=['b'*64],titles=rows),dict(gov={}))
        self.assertEqual(z['untitled'],200)
        self.assertEqual(len(z['untitledIds']),100)


class FileBudget(unittest.TestCase):
    def setUp(self):
        self.ref=crosscheck.reference()
        seq=self.ref['pdf']
        self.keys=sorted(seq,key=lambda k:(seq[k]['bytes'],k))
        self.files=[p.DOC+n for n in self.keys]
        tmp=tempfile.TemporaryDirectory()
        self.h=c.P(tmp.name)
        self.addCleanup(tmp.cleanup)
    def test_limit_by_size_never_extends_global_deadline(self):
        self.assertEqual(p.transfer_window(2048,600),45)
        self.assertEqual(p.transfer_window(4100000,600),100)
        self.assertGreater(p.transfer_window(17530000,600),180)
        self.assertLessEqual(p.transfer_window(21160000,600),240)
        self.assertEqual(p.transfer_window(p.HARD,600),240)
        for cap in [128,4500000,10000000,p.HARD]:
            for left in (-2,0,1.9,10,40,50,100,220,300):
                self.assertLessEqual(p.transfer_window(cap,left),left)
    def test_small_first_and_both_tables_checked_before_bulk(self):
        calls=[]
        def read(path,*args):
            calls.append(path)
            return fake(path,*args)
        x=run(self.h,read=read)
        self.assertEqual(calls[-34:],self.files)
        self.assertEqual(len([k for k in calls if k.startswith('/search/')]),4)
        self.assertEqual(x['sections']['documents']['changed'],34)
        self.assertFalse(x['authority'])
    def test_one_timeout_per_number_retried_without_replacing_matches(self):
        for at in range(34):
            calls=[];sleeps=[]
            def unstable(path,size):
                calls.append(path)
                if path==self.files[at] and calls.count(path)==1:raise TimeoutError()
                return b'test'
            r=p.documents(unstable,self.ref,lambda _:None,can_repeat=lambda:True,pause=sleeps.append)
            self.assertEqual(calls,self.files+[self.files[at]])
            self.assertEqual(sleeps,[5])
            self.assertEqual(len(r),34)
            self.assertEqual(p.inventory(r,self.ref)['changed'],34)
    def test_two_down_stop_even_after_success(self):
        for at in range(33):
            calls=[]
            def down(path,size):
                calls.append(path)
                if len(calls)>at:raise TimeoutError('secret text')
                return b'old'
            log=[]
            r=p.documents(down,self.ref,log.append,can_repeat=lambda:True,pause=self.fail)
            self.assertNotIn('secret',' '.join(log))
            self.assertEqual(calls,self.files[:at+2])
            self.assertEqual(len(r),at)
    def test_denied_truncated_and_malformed_are_not_replaced(self):
        for failure in (ValueError('private'), OSError('private'),p.urllib.error.HTTPError('https://invalid.example/',403,'private',{},None)):
            calls=[];out=[]
            def reject(path,cap):
                calls.append(path)
                if path==self.files[2]:raise failure
                return b'x'
            r=p.documents(reject,self.ref,out.append,can_repeat=lambda:True,pause=self.fail)
            self.assertEqual(calls,self.files)
            self.assertEqual(len(r),33)
            self.assertNotIn('private',' '.join(out))
    def test_no_renewal_when_budget_spent(self):
        calls=[]
        def stalled(path,cap):
            calls.append(path)
            if path in self.files[::3]:raise ConnectionResetError()
            return b'x'
        r=p.documents(stalled,self.ref,lambda _:None,can_repeat=lambda:False,pause=self.fail)
        self.assertEqual(calls,self.files)
        self.assertEqual(len(r),22)
    def test_limited_repeat_for_a_lost_file(self):
        calls=[]
        def stall(path,cap):
            calls.append(path)
            if path==self.files[-2]:raise ConnectionResetError()
            return b'x'
        r=p.documents(stall,self.ref,lambda _:None,can_repeat=lambda:True,pause=lambda _:None)
        self.assertEqual(calls,self.files+[self.files[-2]])
        self.assertEqual(len(r),33)

class ArchiveInRetryInterval(unittest.TestCase):
    """No connection or real wait. The 34th PDF used to have just 89 s left."""
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.h=c.P(tmp.name)
        self.docs=crosscheck.reference()['pdf']

    def test_first_attempt_and_known_pause_only(self):
        for attempt in (0,2,3,4,True,None):
            self.assertEqual(p.archive_budget(attempt,2400),720)
        for left in (-1,0,900,3600,3601,None,'1200',False,1105.5):
            self.assertEqual(p.archive_budget(1,left),720)
        self.assertEqual(p.archive_budget(1,901),721)
        self.assertEqual(p.archive_budget(1,1380),1200)
        self.assertEqual(p.archive_budget(1,2161),1200)
        self.assertEqual(p.transfer_window(3765140,200),60)

    def test_next_attempt_not_delayed(self):
        from libipro import daily, sweep, dailylog
        steps={k:dict(state='ok',seen=1,reason='') for k in dailylog.STEPS}
        with_network=sample()['steps']
        steps.update(with_network)
        hold=sweep.SourceHold(steps,{k:45 for k in with_network})
        for spent in range(0,3601,7):
            delay=daily.retry_interval(hold,clock=lambda:45+spent)
            maximum=p.archive_budget(1,delay)
            self.assertTrue(720<=maximum<=1200)
            if maximum==720:continue
            self.assertLessEqual(maximum,delay-180)
            pause=daily.retry_interval(hold,clock=lambda:45+spent+maximum)
            self.assertEqual(spent+maximum+pause,daily.GAP)

    def test_extension_limited_to_the_known_documents(self):
        calls=[]
        def reader(path,cap,end):
            calls.append((path,end))
            return fake(path,cap,end)
        observed=run(self.h,read=reader,clock=lambda:10,spare=480)
        self.assertTrue(calls)
        self.assertEqual(sum(path.startswith(p.DOC)for path,end in calls),34)
        for path,end in calls:
            self.assertEqual(end,1210 if path.startswith(p.DOC)else 730)
        self.assertFalse(observed['authority'])
        self.assertEqual(observed['sections']['documents']['changed'],34)

    def test_no_extension_of_caller_deadline(self):
        for kwargs in [dict(spare=-1),dict(spare=481),dict(budget=719,spare=1),
                       dict(log=dict(sample(),attempt=2),spare=1),dict(spare=2.2)]:
            with self.assertRaises(c.Refuse):
                run(self.h,**kwargs)

    def test_observed_speed_allows_final_file(self):
        timings=[]
        def clock():return sum(timings)
        def reader(path,cap,end):
            if not path.startswith(p.DOC):return fake(path,cap,end)
            timings.append(16 if len(timings)<32 else 103 if len(timings)==32 else 154)
            return b'changed'
        x=run(self.h,keys=['documents'],read=reader,clock=clock,spare=480)
        self.assertEqual(len(timings),34)
        self.assertGreater(sum(timings),720)
        self.assertEqual(x['sections']['documents']['changed'],34)
        self.assertEqual(x['sections']['documents']['equal'],0)
        self.assertFalse(x['authority'])

    def test_explicit_deadline_cannot_be_reopened(self):
        count=[]
        def reader(path,cap,end):
            count.append(path)
            return b'changed'
        x=run(self.h,keys=['documents'],read=reader,clock=lambda:25*len(count),budget=720)
        self.assertLess(len(count),34)
        self.assertGreater(x['sections']['documents']['unread'],0)
        self.assertFalse(x['authority'])
