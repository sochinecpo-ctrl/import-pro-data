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
