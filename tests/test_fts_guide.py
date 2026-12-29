"""Pure fixtures derived only from the clean reference. No calls to the portal."""
import copy
import csv
import io
import pathlib
import tempfile
import unittest
from libipro import fts_guide as f
from libipro import core as c

STAMP='2026-12-29T04:35:01+00:00'

def passport(k,date='2026-12-29'):
    key,uid,name,spec,_=f.SET[k]
    a,b=['12345678-1234-1234-1234-123456789ab'+s for s in 'ab']
    return dict(id=uid,datasetId=key,name=name,publicationStatus={'name':'Опубликован'},
                organization={'name':'Федеральная таможенная служба'},format={'name':'CSV'},
                actualDate=date,lastChangeDate=date,lastDatasetFile=a,
                data=[dict(created=date,fileId=a,structureFileId=b,source=f.origin(k,date))],
                structure=[dict(created=f.schema_day(k),fileId=b,source=f.folder(k)+'structure-'+spec+'.csv')])

def csv_bytes(k,records=None):
    sheet=io.StringIO(newline='')
    writer=csv.writer(sheet,delimiter=';')
    w=f.words()
    writer.writerow(f.COLUMNS[k])
    for a in records or f.seed()[k]['rows']:
        r={h:''for h in f.COLUMNS[k]}
        date=lambda i:a[i].replace('-','.')
        if k=='svh':
            r.update(ST='RU',TYP_DOC='2',NLIC=a[0],KODT=a[1],NAMT=w['agency'][a[2]],
                     DBEGIN=date(3),DEND=date(4),IDEL=a[5],TYPES=a[6])
        elif k=='port':
            r.update(STAT='Генеральное',NUMB=a[0],KODT=a[1],KODTP=a[2],DBEGIN=date(3),
                     DEND=date(4),NAME=w['kind'][a[5]])
        else:
            r.update(KOD=a[0],N_MSK=a[1],NAME_MSK=w['title'][a[2]],DATBEG=date(3),
                     DATEND=date(4),PRIZNAK=a[5],P_DOP=a[6],K_MASKA=w['shape'][a[7]],
                     NUMBEGDOC=w['basis'][a[8]],DATBEGDOC=date(9),NUMENDDOC=w['closure'][a[10]],
                     DATENDDOC=date(11))
        for key in ['OWNER','TELEFS','EMAIL','ADRS','ADDRESS','INN','KPP','ADD_INF','SID_SMEV']:
            if key in r:r[key]='TEST-NEVER-PUBLISH;\n"ROW"'
        writer.writerow([r[h]for h in f.COLUMNS[k]])
    return sheet.getvalue().encode('utf-8-sig')

class FtsRegistry(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=pathlib.Path(tmp.name)
        self.state=self.path/'state'
        self.site=self.path/'site'
        self.state.mkdir()
        self.site.mkdir()
        self.seeds=f.seed()
    def block(self,fn,*args):
        with self.assertRaises((c.Refuse,KeyError,ValueError,TypeError,IndexError)):
            fn(*args)
    def test_official_inventory_keeps_all_duplicates_and_gaps(self):
        self.assertEqual([610,231,516],[len(self.seeds[k]['rows'])for k in f.SET])
        wh,port,masks=[self.seeds[k]['rows'] for k in f.SET]
        self.assertEqual(302,len(set(r[1]for r in wh)))
        self.assertEqual(610,sum(not r[4]for r in wh))
        self.assertEqual(2,sum(not r[2]for r in port))
        self.assertEqual(230,len(set(r[0]for r in port)))
        self.assertEqual(22,sum(r[3]>'2026-12-28'for r in port))
        self.assertEqual([423,14,79],[sum(r[6]==x for r in masks)for x in '012'])
        self.assertEqual(2,len({r[0]for r in masks if r[6]=='2'}))
        self.assertEqual(76,sum(r[6]=='2'and not r[4]for r in masks))
        self.assertEqual(84,len(set(r[0]for r in masks)))
        self.assertEqual(152,sum(bool(r[4])for r in masks))
    def test_read_by_header_no_contacts_or_owner_fields(self):
        for k in f.SET:
            body=csv_bytes(k)
            self.assertIn(b'TEST-NEVER',body)
            parsed=f.project(k,body,'2026-12-29')
            self.assertEqual(self.seeds[k]['rows'],parsed['rows'])
            self.assertNotIn(b'TEST-NEVER',c.raw(parsed))
            for b in (body[300:],body+b'x',body.replace(b';',b':',1),body[:20],b'<html>stop</html>'):
                self.block(f.project,k,b,'2026-12-29')
    def test_unknown_labels_redacted_and_never_run(self):
        for k,field in [('svh','agency'),('port','kind'),('doc','title')]:
            src=csv_bytes(k)
            word=f.words()[field][self.seeds[k]['rows'][0][5 if k=='port'else 2]]
            self.assertIn(word.encode(),src)
            new=src.replace(word.encode(),b'PRIVATE-BODY@example.invalid',1)
            got=f.project(k,new,'2026-12-29')
            self.assertNotIn(b'PRIVATE-BODY',c.raw(got))
            self.assertGreater(f.summary(k,got)['hidden'],0)
    def test_days_sizes_fields_and_identifiers(self):
        for k in f.SET:
            for index,val in [(0,'=1'),(1,'00000000xxx'),(3,'2026-02-29'),(4,'1980-01-01'),(-1,True)]:
                part=copy.deepcopy(self.seeds[k])
                part['rows'][0][index]=val
                self.block(f.validate,k,part)
            part=copy.deepcopy(self.seeds[k])
            part['rows'][0].append('PRIVATE-BODY')
            self.block(f.validate,k,part)
    def test_passport_requires_current_official_file_and_correct_schema(self):
        for k in f.SET:
            obj=passport(k)
            self.assertEqual('2026-12-29',f.passport(k,c.raw(obj),'2026-12-29')[0])
            self.block(f.passport,k,c.raw(obj),'2026-12-28')
            for at,value in [('actualDate','2027-01-01'),('lastDatasetFile','other'),('organization',{'name':'X'}),
                             ('name','X'),('datasetId','invalid'),('data',obj['data']*2),('id','x')]:
                self.block(f.passport,k,c.raw(dict(obj,**{at:value})),'2026-12-29')
            for key in ['data','structure']:
                altered=copy.deepcopy(obj)
                altered[key][0]['source']='https://example.invalid/file.csv'
                self.block(f.passport,k,c.raw(altered),'2026-12-29')
    def test_small_edits_allowed_not_large_removals_or_backdating(self):
        for k,prev in self.seeds.items():
            obj=f.project(k,csv_bytes(k),'2026-12-29')
            self.assertTrue(f.compare(k,prev,obj))
            self.block(f.compare,k,prev,dict(obj,date=prev['date']))
            self.block(f.compare,k,prev,dict(obj,date='2026-12-19'))
            self.block(f.compare,k,prev,dict(obj,rows=obj['rows'][:-12]))
            self.block(f.compare,k,prev,dict(obj,rows=obj['rows']+obj['rows'][:75]))
            self.assertTrue(f.compare(k,prev,dict(obj,rows=obj['rows'][:-1])))
    def retirement(self,date='2026-12-29',limit='2026-12-28'):
        previous=self.seeds['port']
        gone=[r for r in previous['rows'] if r[4]==limit]
        self.assertGreater(len(gone)*100,len(previous['rows']))
        newer=[r[:]for r in previous['rows']if r[4]!=limit]
        return previous,dict(previous,date=date,rows=newer),gone
    def test_three_expired_permissions_may_disappear_next_day(self):
        prev,obj,gone=self.retirement()
        self.assertEqual(3,len(gone))
        self.assertEqual(228,len(obj['rows']))
        self.assertTrue(f.compare('port',prev,obj))
        self.assertTrue(f.compare('port',prev,dict(obj,rows=obj['rows'][::-1])))
    def test_year_end_expiry_uses_prior_end_date_not_receipt_time(self):
        prev,obj,gone=self.retirement('2027-01-01','2026-12-31')
        self.assertEqual(27,len(gone))
        self.assertTrue(f.compare('port',prev,obj))
        self.block(f.compare,'port',prev,dict(obj,date='2026-12-31'))
        self.block(f.compare,'port',prev,dict(obj,date='2026-12-30'))
    def test_one_current_permission_cannot_ride_an_expiry_batch(self):
        prev,obj,gone=self.retirement()
        for end in ('2026-12-29','2026-12-30','2026-12-27'):
            edited=copy.deepcopy(prev)
            next(r for r in edited['rows']if r==gone[0])[4]=end
            self.block(f.compare,'port',edited,obj)
    def test_dropped_repeated_permission_cannot_hide_behind_expiry(self):
        prev,obj,gone=self.retirement()
        extra=gone[0][:]
        extra[4]='2027-03-10'
        double=dict(prev,rows=prev['rows']+[extra])
        self.block(f.compare,'port',double,obj)
        self.block(f.compare,'port',double,dict(obj,rows=obj['rows']+[extra]))
    def test_batch_expiry_still_enforces_new_number_limit(self):
        prev,obj,gone=self.retirement()
        self.block(f.compare,'port',prev,dict(obj,rows=obj['rows']+obj['rows'][:24]))
    def test_valid_annual_retirement_keeps_only_unexpired_rows(self):
        prev,obj,gone=self.retirement()
        def obtain(k,d,deadline):
            return obj if k=='port' else self.seeds[k]
        out=f.stage(self.state,self.site,[],'update',10**13,obtain=obtain,clock=lambda:STAMP)
        self.assertEqual('read',out['parts']['port']['status'])
        packet,_=f.unpack((self.site/f.FILE).read_bytes())
        self.assertEqual(obj,packet['port'])
        kept={r[0]for r in packet['port']['rows']}
        self.assertFalse(any(r[0]in kept for r in gone))
        f.validate_site(self.site,self.state,dict(action='update',at=STAMP,guide=out),STAMP,[])
    def test_separate_failures_do_not_replace_or_suppress_other_parts(self):
        def get(k,d,deadline):
            if k=='svh':raise TimeoutError()
            if k=='port':raise c.Refuse('bad')
            return f.project(k,csv_bytes(k),d)
        meta=f.stage(self.state,self.site,[],'update',10**13,obtain=get,clock=lambda:STAMP)
        self.assertEqual(['unavailable','review','read'],[meta['parts'][k]['status'] for k in f.SET])
        self.assertEqual(f.local(self.site),meta)
        entry={'at':STAMP,'action':'update','guide':meta}
        f.validate_site(self.site,self.state,entry,STAMP,[])
        self.assertTrue((self.state/f.FILE).is_file())
        other=self.path/'other'
        other.mkdir()
        next_meta=f.stage(self.state,other,[entry],'redeploy',0,obtain=self.fail,clock=lambda:STAMP)
        self.assertTrue(all(x['status']=='retained'for x in next_meta['parts'].values()))
        self.assertEqual((self.site/f.FILE).read_bytes(),(other/f.FILE).read_bytes())
        f.validate_site(other,self.state,{'action':'redeploy','at':STAMP,'guide':next_meta},STAMP,[entry])
    def foreign_packet(self):
        import gzip
        old=f.stage(self.state,self.site,[],'update',0,clock=lambda:STAMP)
        packed=(self.state/f.FILE).read_bytes()
        foreign=gzip.compress(gzip.decompress(packed),compresslevel=3,mtime=0)
        self.assertNotEqual(c.sha(foreign),c.sha(packed))
        prior=dict(old,sha256=c.sha(foreign),bytes=len(foreign))
        self.assertEqual(f.bind(prior,foreign),self.seeds)
        (self.state/f.FILE).write_bytes(foreign)
        return foreign,dict(action='update',at=STAMP,guide=prior)
    def test_unchanged_archive_survives_cross_platform_redeployment(self):
        foreign,entry=self.foreign_packet()
        def timeout(*args):raise TimeoutError()
        def same(k,*args):return self.seeds[k]
        for name,op,fn in [('restore','redeploy',self.fail),('offline','update',timeout),('same','update',same)]:
            with self.subTest(name=name):
                (self.state/f.FILE).write_bytes(foreign)
                site=self.path/name
                meta=f.stage(self.state,site,[entry],op,10**13,obtain=fn,clock=lambda:STAMP)
                self.assertEqual(c.sha(foreign),meta['sha256'])
                self.assertEqual(foreign,(site/f.FILE).read_bytes())
                self.assertEqual(foreign,(self.state/f.FILE).read_bytes())
                f.validate_site(site,self.state,dict(action=op,at=STAMP,guide=meta),STAMP,[entry])
    def test_intact_manifest_cannot_justify_repacking_without_source_change(self):
        foreign,entry=self.foreign_packet()
        next_meta=f.stage(self.state,self.path/'other',[entry],'redeploy',0,clock=lambda:STAMP)
        packed=(self.site/f.FILE).read_bytes()
        next_meta=dict(next_meta,bytes=len(packed),sha256=c.sha(packed))
        c.put(self.site/f.META,next_meta)
        c.put(self.state/f.FILE,packed)
        record=dict(action='redeploy',at=STAMP,guide=next_meta)
        self.block(f.validate_site,self.site,self.state,record,STAMP,[entry])
    def test_change_rebuilds_archive_while_unchanged_entries_are_preserved(self):
        foreign,entry=self.foreign_packet()
        prev,obj,gone=self.retirement()
        def obtain(k,*a):return obj if k=='port'else self.seeds[k]
        site=self.path/'next'
        meta=f.stage(self.state,site,[entry],'update',10**13,obtain=obtain,clock=lambda:STAMP)
        self.assertNotEqual(c.sha(foreign),meta['sha256'])
        self.assertEqual(dict(self.seeds,port=obj),f.bind(meta,(self.state/f.FILE).read_bytes()))
        f.validate_site(site,self.state,dict(action='update',at=STAMP,guide=meta),STAMP,[entry])
    def test_bad_prior_bytes_never_reused(self):
        foreign,entry=self.foreign_packet()
        for b in (foreign[:-1],foreign+b'!',(self.site/f.FILE).read_bytes()):
            (self.state/f.FILE).write_bytes(b)
            self.block(f.stage,self.state,self.path/'next',[entry],'redeploy',0)
            self.assertFalse((self.path/'next'/f.FILE).exists())
    def test_damage_truncation_extra_keys_prevent_publication(self):
        meta=f.stage(self.state,self.site,[],'update',0,clock=lambda:STAMP)
        packet=(self.site/f.FILE).read_bytes()
        self.assertEqual(f.check_pair(c.raw(meta),packet),meta)
        for edited in [packet[:-1],packet+b'!',packet[:30]+b'x'+packet[31:],None]:
            self.block(f.check_pair,c.raw(meta),edited)
        for field,value in [('bytes',0),('rawBytes',True),('other',1),('sha256','f'*64)]:
            self.block(f.check_pair,c.raw(dict(meta,**{field:value})),packet)
        entry={'guide':meta,'at':STAMP,'action':'update'}
        self.block(f.validate_site,self.site,self.state,entry,'2026-12-30T00:00:00+00:00',[])
        (self.state/f.FILE).write_bytes(packet[:-1])
        self.block(f.validate_site,self.site,self.state,entry,STAMP,[])
    def test_network_never_receives_values_from_the_client(self):
        for bad in ['http://data.gov.ru/file','https://not-data.gov.ru/a','https://data.gov.ru/portal-back/api/v1/storage?id=1234','file:///example']:
            self.block(f.fetch,bad,5,10**12)
    def test_swapped_duplicate_and_absent_headers_refused(self):
        for k in f.SET:
            data=csv_bytes(k)
            line,rest=data.split(b'\r\n',1)
            cols=line.split(b';')
            for edit in [cols[:2]+cols[3:],cols[:3]+[cols[2]]+cols[4:],cols[:4]+cols[4:6][::-1]+cols[6:]]:
                self.block(f.project,k,b';'.join(edit)+b'\r\n'+rest,'2026-12-29')
    def test_unknown_text_not_replaceable_by_untrusted_dictionary(self):
        d=self.seeds
        w=f.words()
        w['title'][0]='Other'
        self.block(f.unpack,c.compressed(c.raw(dict(words=w,parts=d,format=f.FMT))))
        self.block(f.unpack,c.compressed(b'x'*(f.RAW+1)))
        self.block(f.unpack,f.archive(d)[0]+f.archive(d)[0])
    def test_same_date_content_changes_refused_even_with_correct_edition(self):
        def read(k,when,deadline):
            p=copy.deepcopy(self.seeds[k])
            p['sha256']='b'*64
            return p
        meta=f.stage(self.state,self.site,[],'update',10**13,obtain=read,clock=lambda:STAMP)
        self.assertTrue(all(r['status']=='review' for r in meta['parts'].values()))
        self.assertEqual(f.unpack((self.site/f.FILE).read_bytes())[0],self.seeds)
    def test_size_and_lazy_loading(self):
        import gzip
        from libipro import sitebadge as sb
        a=sb.display_source(with_table=True)
        b=sb.display_source(with_table=True,with_guide=True)
        self.assertLess(len(b),149000)
        self.assertLess(len(gzip.compress(b)),47400)
        self.assertLess(len(gzip.compress(b))-len(gzip.compress(a)),4500)
        self.assertNotIn(b'fts-guide.json.gz',a)
        self.assertEqual(1,b.count(b'fts-guide.json.gz'))
        self.assertNotIn(b'10311/261212/20038/8',b)

class RegistryTransport(unittest.TestCase):
    """The catalogue release must survive a brief interruption of any one response."""
    def walk(self,k,errors,limit=59):
        import time
        from unittest.mock import patch
        order=self.order=[]
        sleeps=self.sleeps=[]
        self.tries={0:0,1:0,2:0}
        stamp='2026-12-29'
        entry=passport(k,stamp)
        body=csv_bytes(k)
        test_spec=b'clean reference'
        files=[c.raw(entry),test_spec,body]
        paths=[f.PASSPORT[k],f.ATTACHMENT+entry['structure'][0]['fileId'],f.ATTACHMENT+entry['lastDatasetFile']]
        spec={k:(*f.SET[k][:-1],c.sha(test_spec))}
        def get(u,cap,t):
            self.assertEqual(t,end)
            which=paths.index(u)
            count=self.tries[which]
            self.tries[which]+=1
            self.assertLessEqual(len(files[which]),cap)
            order.append(which)
            err=errors.get((which,count))
            if isinstance(err,bytes):return err
            if err:raise err
            return files[which]
        end=time.monotonic()+limit
        with patch.dict(f.SET,spec),patch.object(f.time,'sleep',side_effect=sleeps.append):
            actual=f.read_one(k,stamp,end,get)
        self.assertEqual(actual,f.project(k,body,stamp))

    def test_transient_interruptions_retry_only_the_missing_part(self):
        import http.client,urllib.error
        for k in f.SET:
            for i in range(3):
                for err in (TimeoutError(),ConnectionResetError(),ConnectionAbortedError(),http.client.IncompleteRead(b''),http.client.RemoteDisconnected(),urllib.error.URLError(TimeoutError())):
                    with self.subTest(k=k,i=i,err=type(err).__name__):
                        self.walk(k,{(i,0):err})
                        self.assertEqual(self.order,list(range(i+1))+list(range(i,3)))
                        self.assertEqual(self.sleeps,[3])

    def test_http_refusals_malformed_records_and_certificate_failures_are_terminal(self):
        import ssl,urllib.error
        for exc in (ssl.SSLError(),urllib.error.URLError(ssl.SSLCertVerificationError()),PermissionError(),
                    *[urllib.error.HTTPError('https://data.gov.ru/',code,'',None,None) for code in (301,401,403,404,429,503)]):
            with self.subTest(exc=type(exc).__name__):
                with self.assertRaises(OSError):self.walk('svh',{(0,0):exc})
                self.assertEqual(self.order,[0])
                self.assertEqual(self.sleeps,[])
        for i in range(3):
            with self.assertRaises((ValueError,c.Refuse,KeyError)):self.walk('port',{(i,0):b'{}'})
            self.assertEqual(self.order,list(range(i+1)))
            self.assertEqual(self.sleeps,[])

    def test_deadline_applies_across_retries(self):
        with self.assertRaises(TimeoutError):self.walk('doc',{(1,0):TimeoutError()},7)
        self.assertEqual(self.sleeps,[])
        self.assertEqual(self.order,[0,1])

    def test_only_one_second_try_per_catalogue(self):
        for i in range(3):
            for j in range(i,3):
                with self.assertRaises(TimeoutError):self.walk('svh',{(i,0):TimeoutError(),(j,int(i==j)):TimeoutError()})
                self.assertEqual(self.sleeps,[3])
                self.assertEqual(self.order,list(range(i+1))+list(range(i,j+1)))

    def test_mismatched_schema_after_timeout_is_blocked(self):
        with self.assertRaises(c.Refuse):self.walk('doc',{(1,0):TimeoutError(),(1,1):b'new structure'})
        self.assertEqual(self.order,[0,1,1])
        self.assertEqual(self.sleeps,[3])

class CheckedTransfer(unittest.TestCase):
    """In-memory stand-in for a single public response. No real requests, secrets or retries."""
    def call(self,headers=(('Content-Length','3'),),data=b'one',deadline=80,seconds=0,status=200,same=True):
        from email.message import Message
        from unittest import mock
        import types
        url=next(iter(f.PASSPORT.values()))
        body=io.BytesIO(data)
        self.reads=[]
        fields=Message()
        for name,value in headers:fields[name]=value
        t=[1000]
        def receive(n):
            self.reads.append(n)
            t[0]+=seconds
            return body.read(n)
        with mock.patch.object(f.time,'monotonic',lambda:t[0]),mock.patch.object(f.time,'sleep',lambda dt:t.__setitem__(0,t[0]+dt)),\
             mock.patch.object(f.urllib.request,'build_opener')as builder:
            response=types.SimpleNamespace(status=status,headers=fields,geturl=lambda:url if same else url+'/test',read1=receive)
            builder.return_value.open.return_value.__enter__.return_value=response
            try:return f.fetch(url,10,t[0]+deadline)
            finally:
                self.assertLessEqual(builder.return_value.open.call_count,1)
                if builder.return_value.open.called:
                    request=builder.return_value.open.call_args.args[0]
                    self.assertEqual(request.get_method(),'GET')
                    self.assertEqual(request.full_url,url)

    def test_clear_lengths_or_one_chunked_transfer_only(self):
        for h in [(('Content-Length','3'),),(('Transfer-Encoding','chunked'),),
                  (('Content-Length','3'),('Content-Encoding','identity'))]:
            self.assertEqual(self.call(h),b'one')
        for length in ('0','-1','+3',' 3','3 ','3_0','03','3.0','11','2,3','٣'):
            with self.subTest(length=length):
                with self.assertRaises(c.Refuse):self.call((('Content-Length',length),))
                self.assertFalse(self.reads)
        length=('Content-Length','3')
        chunk=('Transfer-Encoding','chunked')
        for h in [(),(length,length),(length,chunk),(chunk,chunk),(length,('Content-Range','bytes 0-2/5')),
                  (('Transfer-Encoding','identity'),),(length,('Content-Encoding','gzip')),
                  (length,('Content-Encoding','identity'),('Content-Encoding','identity'))]:
            with self.subTest(headers=h):
                with self.assertRaises(c.Refuse):self.call(h)
                self.assertFalse(self.reads)
    def test_partial_not_promoted_and_only_a_real_length_shortage_is_retryable(self):
        import http.client
        with self.assertRaises(http.client.IncompleteRead)as r:self.call(data=b'xx')
        self.assertEqual((r.exception.partial,r.exception.expected),(b'',1))
        with self.assertRaises(c.Refuse):self.call(data=b'four')
        with self.assertRaises(c.Refuse):self.call((('Transfer-Encoding','chunked'),),data=b'0123456789a')
        self.assertEqual(self.reads,[11])
        with self.assertRaises(c.Refuse):self.call((('Transfer-Encoding','chunked'),),data=b'')
    def test_budget_includes_eof_and_header_identity(self):
        for status in (204,206,302,403,429):
            with self.assertRaises(c.Refuse):self.call(status=status)
            self.assertFalse(self.reads)
        with self.assertRaises(c.Refuse):self.call(same=False)
        self.assertFalse(self.reads)
        with self.assertRaises(TimeoutError):self.call(deadline=4)
        self.assertFalse(self.reads)
        with self.assertRaises(TimeoutError):self.call(deadline=7,seconds=3)
        self.assertEqual(self.call(deadline=8,seconds=3),b'one')
