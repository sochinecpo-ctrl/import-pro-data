"""Offline samples. No private credentials, shipment, query or contact data."""
import functools, io, tempfile, time, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
from libipro import conformity as C, issuers as A
from libipro.core import Refuse, raw, sha, shift

DAY='2026-12-28'
def moment(d=DAY):return d+'T06:12:33+00:00'
def stamp(d=DAY):return {'$date':d+'T00:00:00.000Z'}
def record():
    return dict(_sysIsDeleted=False,docId='ТР № SAMPLE-001',unifiedCountryCode={'value':'RU'},
        conformityDocKindCode='05',docStatusDetails=dict(docStatusCode='01',startDate=stamp(DAY)),
        docStartDate=stamp(),docValidityDate=stamp('2027-01-28'),technicalRegulationId=['ТР ТС 004/2011'],
        applicantDetails={'businessEntityName':'ТЕСТ-ЗАЯВИТЕЛЬ'},
        conformityAuthorityV2Details={'businessEntityName':'ТЕСТ-ОРГАН','conformityAuthorityId':'ОРГАН-0'},
        technicalRegulationObjectDetails=dict(manufacturerDetails=[{'businessEntityName':'ТЕСТ-ЗАВОД'}],
        productDetails=[dict(commodityCode=['0000000001','8888'],productName='ТЕСТ-ПРОДУКТ',
            productInstanceDetails=[{'productName':'ТЕСТ-ИЗДЕЛИЕ'}])]))
def entity(i):
    return dict(_sysIsDeleted=False,conformityAuthorityId='ОРГАН-'+str(i),
        unifiedCountryCode={'value':C.NATIONS[i%5]},conformityAuthorityKindCode='01',
        statusV2Details={'statusCode':{'value':'02'if i==0 else '01'},'eventDate':stamp()},
        accreditationCertificateDetails=dict(docId='АККРЕДИТАЦИЯ-'+str(i),docStartDate=stamp(),
        statusV2Details={'statusCode':{'value':'01'},'eventDate':stamp()}))
def archive(metadata,file,data):
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED)as z:
        for name,item in [('metadata.json',metadata),(file,data)]:
            f=zipfile.ZipInfo(name)
            f.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(f,item if type(item)is bytes else raw(item))
    return out.getvalue()
def make(d=DAY,rows=None,**overrides):
    f='P.TS.01_1.0.1_0001.json'
    meta=dict(process_code='P.TS.01',process_version='1.0.1',archive_type='delta',
              delta_period=C.period(d),delta_date=d,records_count=1,files=[f])
    return archive(dict(meta,**overrides),f,rows if rows is not None else [record()])
@functools.lru_cache
def org(d=DAY,total=A.MIN):
    f='P.TS.02_2.0.0_0001.json'
    data=dict(process_code='P.TS.02',process_version='2.0.0',archive_type='full',
              snapshot_at=d+'T00:00:00+03:00',records_count=total,files=[f])
    return archive(data,f,[entity(i)for i in range(total)])

class Docs(unittest.TestCase):
    def test_strict_identifiers(self):
        self.assertEqual(C.identifier('  ПрИмер   НоМЕР '),C.identifier('пример номер'))
        self.assertEqual(C.identifier('И\u0306-000000'),C.identifier('Й-000000'))
        self.assertNotEqual(C.identifier('N 123456'),C.identifier('№ 123456'))
        self.assertNotEqual(C.identifier('А-123456'),C.identifier('A-123456'))
        for item in [None,'','…','И'*181,'0123\u202e567']:
            with self.assertRaises(Refuse):C.identifier(item)
        for name in ['-','НЕТ ДАННЫХ','0000','нет',None]:self.assertFalse(A.fingerprint(name))

    def test_accreditation_number_and_registration_date_are_disjoint_from_period(self):
        r=record()
        r['conformityAuthorityV2Details'].update(docId='АМ-777',docCreationDate=stamp('2020-05-04'),
                         accreditationCertificateId='АМ-888',unifiedCountryCode={'value':'AM'})
        a=C.convert(make(rows=[r]),DAY)
        row=a['rows'][0]
        self.assertEqual(a['format'],'ipro-eac-day/2')
        self.assertEqual(row[12],['AM',sorted(map(A.fingerprint,['АМ-777','АМ-888'])),'2020-05-04'])
        self.assertNotIn('АМ-',raw(a).decode())
        e=entity(0)
        e['accreditationCertificateDetails']['docCreationDate']=stamp('2020-05-04')
        self.assertEqual(A.project(e)[8:],[DAY,'','2020-05-04'])
        self.assertEqual(C.unpack(C.pack(a)),a)
        self.assertEqual(C.project(record())[12],['',[],''])
        for no in ['0000','-',None,'НЕТ','']:
            r['conformityAuthorityV2Details'].update(docId=no,accreditationCertificateId=no)
            self.assertEqual(C.project(r)[12][1],[])

    def test_accreditation_old_slots_and_bad_extra_fields(self):
        x=C.convert(make(),DAY)
        old=dict(x,format='ipro-eac/1',rows=[x['rows'][0][:12]])
        self.assertEqual(C.unpack(C.pack(old)),old)
        for z in [['EU',[],DAY],['',[],'2026-02-31'],['',[]],['',['НЕТ'],''],['',[A.fingerprint('a')]*2,''],
                   ['',sorted(map(A.fingerprint,['a','b','c'])),''],['',None,''],['',[],DAY,1],None]:
            with self.subTest(v=z),self.assertRaises(Refuse):
                C.valid(dict(x,rows=[old['rows'][0]+[z]]))
        for z in [dict(x,rows=old['rows']),dict(old,rows=x['rows']),dict(old,format='ipro-eac/2')]:
            with self.assertRaises(Refuse):C.valid(z)
        o=A.convert(org(),DAY)
        self.assertEqual(o['format'],'ipro-issuers/2')
        oldorg=dict(o,format='ipro-issuers/1',rows=[q[:10]for q in o['rows']])
        self.assertEqual(A.unpack(A.pack(oldorg)),oldorg)
        for z in [dict(o,rows=oldorg['rows']),dict(oldorg,rows=o['rows']),dict(oldorg,format='ipro-issuers/3')]:
            with self.assertRaises(Refuse):A.valid(z)
        o['rows'][0][-1]='2026-02-31'
        with self.assertRaises(Refuse):A.valid(o)

    def test_public_projection(self):
        r=record()
        a=C.convert(make(),DAY)
        v=a['rows'][0]
        self.assertEqual(v[0],C.identifier(r['docId']))
        self.assertEqual(v[9],['0000000001'])
        self.assertEqual(v[10],2)
        self.assertEqual(v[11][4],[A.fingerprint('ОРГАН-0')])
        self.assertTrue(all(len(x)==1 for x in v[11]))
        self.assertNotIn('ТЕСТ-',raw(a).decode())
        self.assertNotIn(r['docId'],raw(a).decode())
        self.assertEqual(C.unpack(C.pack(a)),a)
        r['docValidityDate']=stamp('2026-01-01')
        self.assertEqual(C.project(r)[10]&4,4)
        del r['docValidityDate'];r['docStatusDetails']['docStatusCode']='09'
        self.assertEqual(C.project(r)[10]&8,8)
        r['applicantDetails']['businessEntityName']='X'*2001
        self.assertEqual(C.project(r)[10]&16,16)

    def test_advertised_schema_and_number_of_rows(self):
        for k,v in [('records_count',2),('records_count',True),('archive_type','full'),('process_code','P.TS.02'),
             ('process_version','2.0.0'),('delta_date',shift(DAY)),('delta_period',C.period(shift(DAY))),
             ('files',['../unexpected']),('unknown',None)]:
            with self.subTest(key=k), self.assertRaises(Refuse):C.convert(make(**{k:v}),DAY)
        for b in [b'<html>',make()[:-55],make(rows=b'[{"a":1,"a":1}]'),make(rows=[]),
                  make(rows=[dict(record(),_sysIsDeleted=True)]),make(rows=[dict(record(),conformityDocKindCode='77')])]:
            with self.assertRaises((Refuse,zipfile.BadZipFile)):C.convert(b,DAY)
        a=C.convert(make(rows=[record(),record()],records_count=2),DAY)
        self.assertEqual(len(a['rows']),2)  # Ambiguity is retained for the viewer.
        with self.assertRaises(Refuse):C.convert(make(),shift(DAY))

    def test_org_snapshot_is_disjoint_from_document_status(self):
        b=A.convert(org(),DAY)
        self.assertEqual(b['rows'][0][0],C.project(record())[11][4][0])
        self.assertEqual(b['rows'][0][1],[A.fingerprint('АККРЕДИТАЦИЯ-0')])
        self.assertEqual((b['rows'][0][4],b['rows'][0][6],C.project(record())[3]),('02','01','01'))
        self.assertEqual(A.unpack(A.pack(b)),b)
        for case,target in [(org(),shift(DAY,-1)),(org(total=A.MIN-1),DAY),(make(),DAY)]:
            with self.assertRaises(Refuse):A.convert(case,target)
        for index,new in [(0,b['rows'][1][0]),(4,'99'),(6,'99'),(3,'00'),(2,'EU')]:
            row=b['rows'][0];before=row[index];row[index]=new
            with self.assertRaises(Refuse):A.valid(b)
            row[index]=before
        self.assertEqual(A.valid(b),b)

    def test_probe_is_not_a_proof_of_status(self):
        for val in [dict(csv='unavailable',count=1),dict(csv='fake'),dict(csv='sample',count=20,
            bytes=True,tableMs=1234,exportMs=12),dict(csv='sample',count=20,bytes=10,tableMs=12,exportMs=3,extra='x')]:
            with self.assertRaises(Refuse):C.check_ui(val)
        for status in ('unverified','timeout','error'):
            self.assertTrue(C.check_ui(dict(csv=status,count=1,tableMs=10)))
        self.assertTrue(C.check_ui(dict(csv='sample',tableMs=10,count=12,exportMs=10,bytes=123)))
        self.assertEqual(C.browser(0),{'csv':'unavailable'})
        self.assertEqual(C.touch('home',0),'unknown')
        with self.assertRaises(C.Missing):C.fetch(DAY,0)

class Ring(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root=Path(t.name)
        self.state=self.root/'history'
        self.hist=[]
        self.calls=[]
    def run_day(self,day,*,op='update',sources=None,seconds=120,probe=lambda _:None):
        self.calls=[]
        def get(d,_):
            self.calls.append(d)
            item=(sources or {}).get(d)
            if isinstance(item,BaseException):raise item
            return item if item is not None else (org() if d=='org'else make(d))
        folder=self.root/('edition-'+str(len(self.hist)))
        with patch.object(C.time,'sleep'):
            report=C.stage(self.state,folder,self.hist,op,time.monotonic()+seconds,get=get,probe=probe,
                           clock=lambda:moment(day))
        row={'at':moment(day),'eac':report}
        C.validate_site(folder,self.state,row,moment(day))
        self.hist.append(row)
        return C.local(folder)

    def legacy(self,change=False):
        original=C.convert
        orig_body=A.convert
        def legacy_doc(data,d):
            s=original(data,d)
            rows=[z[:12]for z in s['rows']]
            if change:rows[0][3]='02'
            return dict(s,format='ipro-eac/1',rows=rows)
        def legacy_org(data,d):
            t=orig_body(data,d)
            rows=[z[:10]for z in t['rows']]
            if change:rows[0][4]='01'
            return dict(t,format='ipro-issuers/1',rows=rows)
        with patch.object(C,'convert',legacy_doc),patch.object(A,'convert',legacy_org):
            return self.run_day(DAY)

    def test_entire_window_upgraded_only_on_byte_identical_archives(self):
        a=self.legacy()
        get=lambda s:C.unpack((self.state/C.path(s)).read_bytes())['format']
        bodies=lambda:A.unpack((self.state/A.FILE).read_bytes())['format']
        self.assertEqual((get(DAY),bodies()),('ipro-eac/1','ipro-issuers/1'))
        self.run_day(DAY,op='redeploy')
        self.assertEqual((get(DAY),bodies()),('ipro-eac/1','ipro-issuers/1'))
        self.assertFalse(self.calls)
        result=self.run_day(DAY)
        self.assertEqual(self.calls,[DAY,shift(DAY,-1),'org']+[shift(DAY,-j)for j in range(2,7)])
        self.assertEqual((get(DAY),get(shift(DAY,-2)),bodies()),('ipro-eac-day/2','ipro-eac-day/2','ipro-issuers/2'))
        self.assertEqual(a['org']['archive'],result['org']['archive'])
        self.assertNotEqual(a['org']['sha256'],result['org']['sha256'])
        again=self.run_day(DAY)
        self.assertEqual(result['org']['sha256'],again['org']['sha256'])
        self.assertEqual(result['days'][0]['sha256'],again['days'][0]['sha256'])
        self.assertEqual(C.local(self.root/'edition-0'),a)
        for i in range(1,7):self.run_day(shift(DAY,i))
        self.assertEqual({get(shift(DAY,i))for i in range(7)},{'ipro-eac-day/2'})

    def test_backfill_only_once_for_one_week_after_primary_sources(self):
        self.legacy()
        result=self.run_day(DAY)
        visits=[DAY,shift(DAY,-1),'org']+[shift(DAY,-i) for i in range(2,7)]
        self.assertEqual(self.calls,visits)
        self.assertEqual(result['tried'],dict.fromkeys([d for d in visits if d!='org'],'ok'))
        for d in visits:
            if d!='org':
                self.assertEqual(C.unpack((self.state/C.path(d)).read_bytes())['format'],C.DATA_V)
        self.run_day(DAY)
        self.assertEqual(self.calls,visits[:3])

    def test_archive_mismatch_during_backfill_keeps_original_and_retries_by_day(self):
        old=self.legacy()
        lost=shift(DAY,-4)
        first=self.run_day(DAY,sources={lost:make(shift(lost))})
        self.assertEqual(first['tried'].get(lost),'review')
        self.assertEqual(old['days'][4],first['days'][4])
        self.assertEqual(C.unpack((self.state/C.path(lost)).read_bytes())['format'],C.V)
        self.assertEqual(self.run_day(DAY)['tried'][lost],'ok')
        self.assertEqual(self.calls,[DAY,shift(DAY,-1),lost,'org'])
        self.assertEqual(C.unpack((self.state/C.path(lost)).read_bytes())['format'],C.DATA_V)
        self.assertEqual(C.local(self.root/'edition-0'),old)

    def test_hold_archives_on_access_refusal(self):
        from urllib.error import HTTPError
        for code in (401,403,429,451,503):
            with self.subTest(code=code):
                err=HTTPError(C.remote(DAY),code,'no',{'Retry-After':'120'},None)
                m=self.run_day(DAY,sources={DAY:err})
                self.assertEqual(self.calls,[DAY])
                self.assertEqual(m['tried'][DAY],'unavailable')
                self.assertEqual(m['orgStatus'],'unavailable')
                self.assertFalse(m['days'])

    def test_hold_during_issuer_maintenance_preserves_pending_older_files(self):
        from urllib.error import HTTPError
        old=self.legacy()
        err=HTTPError(A.URL,429,'no',{},None)
        m=self.run_day(DAY,sources={'org':err})
        self.assertEqual(self.calls,[DAY,shift(DAY,-1),'org'])
        self.assertEqual(m['orgStatus'],'unavailable')
        self.assertEqual(m['org'],old['org'])
        self.assertEqual(m['days'][2:],old['days'][2:])
        self.assertEqual(m['tried'][shift(DAY,-5)],'unavailable')
        self.assertEqual(self.run_day(DAY)['tried'][shift(DAY,-5)],'ok')

    def test_missing_day_does_not_mask_following_or_issuer(self):
        from urllib.error import HTTPError
        err=HTTPError(C.remote(DAY),404,'not published',{},None)
        m=self.run_day(DAY,sources={DAY:err})
        self.assertEqual(self.calls,[shift(DAY,-j) for j in range(7)]+['org'])
        self.assertEqual(m['tried'][DAY],'unavailable')
        self.assertEqual(m['orgStatus'],'ok')
        self.assertEqual(len(m['days']),6)

    def test_migration_never_rewrites_a_previous_status(self):
        a=self.legacy(change=True)
        b=self.run_day(DAY)
        self.assertEqual(b['orgStatus'],'review')
        self.assertEqual(b['tried'][DAY],'review')
        self.assertEqual((a['org'],a['days']),(b['org'],b['days']))

    def test_cold_warm_no_network_and_backfill(self):
        a=self.run_day(DAY)
        self.assertEqual(len(self.calls),8)
        self.assertEqual((C.summary(a)['n'],a['orgStatus']),(7,'ok'))
        b=self.run_day(shift(DAY),sources={shift(DAY):C.Missing(), 'org':C.Missing()})
        self.assertEqual(self.calls,[shift(DAY),shift(DAY),DAY,'org','org'])
        self.assertEqual((C.summary(b)['n'],C.summary(b)['known']),(0,7))
        self.assertEqual((a['org'],b['orgStatus']),(b['org'],'unavailable'))
        old_slot=C.path(shift(DAY))
        self.assertEqual((self.state/old_slot).read_bytes(),(self.root/'edition-0'/old_slot).read_bytes())
        c=self.run_day(shift(DAY),op='redeploy')
        self.assertEqual(self.calls,[])
        self.assertEqual(c['days'],b['days'])
        self.assertEqual(c['tried'],{shift(DAY):'unavailable'})
        d=self.run_day(shift(DAY,2))
        self.assertEqual(self.calls,[shift(DAY,2),shift(DAY),'org'])
        self.assertEqual(C.summary(d)['n'],7)
        self.assertEqual(d['days'][-1]['stamp'],shift(DAY,-4))
        self.assertEqual(len(list(self.state.glob('eac-*.gz'))),8)

    def test_reissue_does_not_turn_green_by_age(self):
        self.run_day(DAY)
        changed=make(rows=[dict(record(),docId='ТР № SAMPLE-002')])
        for i in [0,1,2]:
            m=self.run_day(shift(DAY,i),sources={DAY:changed})
            self.assertEqual(m['tried'][DAY],'review')
            self.assertEqual(next(e['archive'] for e in m['days'] if e['stamp']==DAY),sha(make()))
        self.assertEqual(self.run_day(shift(DAY,3))['tried'][DAY],'ok')
        self.assertNotIn(DAY,self.run_day(shift(DAY,4))['tried'])

    def test_review_unverified_agency_and_cold_budget(self):
        m=self.run_day(DAY,seconds=0)
        self.assertFalse(self.calls)
        self.assertEqual((m['orgStatus'],m['days']),('limited',[]))
        def no_probe(_):raise OSError()
        m=self.run_day(DAY,probe=no_probe,sources={DAY:b'broken','org':b'broken'})
        self.assertEqual((m['orgStatus'],m['tried'][DAY]),('review','review'))
        self.assertEqual(m['observed']['eaeu'],{'csv':'unavailable'})
        self.assertIsNone(m['org'])
        self.assertEqual(C.summary(m)['n'],0)

    def test_corrupt_cache_or_receipt_never_used(self):
        m=self.run_day(DAY)
        packets={p.name:p.read_bytes()for p in self.state.glob('*.gz')}
        for bad in [dict(packets,extra=b'bad'),{},dict(packets,**{A.FILE:b'bad'}),dict(packets,**{C.path(DAY):b'bad'})]:
            with self.assertRaises(Refuse):C.check_files(raw(m),bad)
        wrong=dict(m,days=m['days'][::-1])
        with self.assertRaises(Refuse):C.verify(wrong)
        wrong=dict(m,org=dict(m['org'],stamp='2026-02-30'))
        with self.assertRaises(Refuse):C.verify(wrong)
        with self.assertRaises(Refuse):C.check_files(None,packets)
        with self.assertRaises(Refuse):C.stage(self.state,self.root/'unexpected',[],'update',0)
        (self.state/C.path(DAY)).write_bytes(b'old')
        with self.assertRaises(Refuse):C.local(self.state)
