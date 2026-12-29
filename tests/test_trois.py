"""Small public-format examples, plus a replay of the approved minimal projection."""
import copy, csv, io, tempfile, time, unittest
from pathlib import Path
from unittest.mock import patch
from libipro import trois as T
from libipro.core import Refuse, raw, sha

DAY='2026-12-28'
NOW='2026-12-28T19:00:00+00:00'
FID='00000000-1111-2222-3333-111111111111'
SID='00000000-1111-2222-3333-222222222222'
REF=dict(edition=DAY,file=FID,schema=SID)
DIRECT=dict(REF,file=None,schema=None)
CODE='00001/00001-001/ТЗ-011226'

def portal():
    return dict(id=T.UID,datasetId=T.KEY,name=T.NAME,
        organization=dict(name='Федеральная таможенная служба'),format=dict(name='CSV'),
        publicationStatus=dict(name='Опубликован'),actualDate=DAY,lastChangeDate=DAY,lastDatasetFile=FID,
        data=[dict(fileId=FID,structureFileId=SID,created=DAY,source=T.url(DAY))],
        structure=[dict(fileId=SID,created='2015-04-09',source=T.STRUCT)])

def fts(d=DAY):
    return ('интеллектуальная собственность<a href="'+T.STRUCT+'">структура</a><a href="'+T.url(d)+'">csv</a>').encode()

def sample(**kwargs):
    row=dict(REGNOM=CODE,G31_12='  Учебная   марка ',MKTU='1, 2',NAMET='образец',DATEEND='2027.01.01')
    for k in ('NPRAVO','NAME','INN','KPP','NAMEL','ADDRESS','ADDRESSL','ADDRESSU','COMM','PARTICIPID'):
        row[k]='СЛУЖЕБНОЕ'
    row.update(kwargs)
    buf=io.StringIO(newline='')
    w=csv.DictWriter(buf,fieldnames=T.COLUMNS,delimiter=';')
    w.writeheader(); w.writerow(row)
    return buf.getvalue().encode('utf-8-sig')

class Identification(unittest.TestCase):
    def test_publisher_and_unique_attachment(self):
        self.assertEqual(T.index(raw(portal()),DAY),REF)
        self.assertEqual(T.customs_index(fts(),DAY),DIRECT)
        for k,v in [('datasetId','not-it'),('lastDatasetFile',SID),('publicationStatus',{'name':'Архив'}),
                    ('organization',dict(name='нет данных')),('format',dict(name='XML')),
                    ('lastChangeDate','2026-12-25'),('actualDate','2026-12-26')]:
            with self.subTest(k), self.assertRaises(Refuse):T.index(raw(dict(portal(),**{k:v})),DAY)
        p=portal(); p['data'].append(dict(p['data'][0],fileId=SID))
        with self.assertRaises(Refuse):T.index(raw(p),DAY)
        p=portal(); p['data'][0]['source']=T.url('2026-12-26')
        with self.assertRaises(Refuse):T.index(raw(p),DAY)
        p=portal(); p['structure'][0]['source']=T.STRUCT.replace('https:','http:')
        with self.assertRaises(Refuse):T.index(raw(p),DAY)
        for check,body in ((T.index,raw(portal())),(T.customs_index,fts())):
            with self.assertRaises(Refuse):check(body,'2026-12-27')
        with self.assertRaises(Refuse):T.customs_index(fts().replace(b'.csv',b'.zip'),DAY)

    def test_most_recent_only(self):
        for date,expected in [('2026-12-27',{'portal'}),(DAY,{'portal','fts'}),('2026-12-29',{'fts'})]:
            with self.subTest(date):
                self.assertEqual(set(T.discover(lambda u,*_:raw(portal())if u==T.PASSPORT else fts(date),
                                                 '2026-12-29',0)),expected)
        def get(u,*_):
            if u==T.PASSPORT:raise T.Offline()
            return fts()
        self.assertEqual(T.discover(get,DAY,0),{'fts':DIRECT})
        with self.assertRaises(Refuse):T.discover(lambda u,*_:b'{}' if u==T.PASSPORT else fts(),DAY,0)

    def test_same_day_disagreement_and_fallback(self):
        pair={'fts':DIRECT,'portal':REF}
        def source(u,*_):
            if u.startswith(T.ATTACHMENT):raise T.Offline()
            return sample()
        with patch.object(T,'check_schema'),patch.object(T,'plausibility',lambda b,_:b):
            b,k=T.receive(pair,source,0,None)
            self.assertEqual((k,b['ref']),('fts',DIRECT))
            b,k=T.receive(pair,lambda *_:sample(),0,None)
            self.assertEqual((k,b['ref']),('both',REF))
            with self.assertRaises(Refuse):T.receive(pair,lambda u,*_:sample(NAMET=u[-9:]),0,None)
        with self.assertRaises(Refuse):T.receive(pair,lambda *_:b'wrong schema',0,None)
        for bad in ('file:///','http://customs.gov.ru/','https://example.org/',T.PASSPORT+'&p=1',T.SOURCE+'data-x'):
            with self.assertRaises(Refuse):T.retrieve(bad,10,0)

    def test_projection_is_minimal_and_search_does_not_leak_contacts(self):
        b=T.project(sample(),REF)
        self.assertNotIn('СЛУЖЕБНОЕ',raw(b).decode())
        self.assertEqual(b['rows'][0],[CODE,'Учебная марка','','1, 2',0,'2027-01-01',8])
        self.assertEqual(b['goods'],['образец'])
        self.assertEqual(T.cut(b),dict(rows=1,numbers=1,unnamed=0))
        r=T.project(sample(G31_12='ИНН 1234567890',NAMET='проверка www.example.invalid'),REF)
        self.assertEqual((r['rows'][0][1],r['goods'][0],r['rows'][0][-1]),('','',8|16|32))
        for name in ['Правообладатель — ИП Пример', 'ИП Пример А. Б.', '8 (000) 000-00-00']:
            res=T.project(sample(G31_12=name,NAMET=name),REF)
            self.assertEqual((res['rows'][0][1],res['goods'][0],res['rows'][0][-1]),('','',8|16|32))
        r=T.project(sample(G31_12='\x01',NAMET='я'*4000),REF)
        self.assertEqual(T.cut(r)['unnamed'],1)
        self.assertEqual(r['rows'][0][-1],12)
        for event in [b'<html>\n',sample().strip(),sample(NAMETB='unparsed'),sample(COMMB='unknown'),
                     sample(NOTE='unrecognized'),sample(REGNOM='12'),sample(G31_12='x\u202ey'),
                     sample(MKTU='все'),sample(DATEEND='2027.02.29')]:
            with self.assertRaises(Refuse):T.project(event,REF)
        with self.assertRaises(Refuse):T.serialize(b)

    def test_rejected_source_does_not_relabel_seed(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            def unavailable(*a):raise T.Offline()
            out=T.stage(root/'state',root/'first',[],'update',time.monotonic()+10,get=unavailable,clock=lambda:NOW)
            self.assertEqual((out['status'],out['checked'],out['latest']),('unavailable',T.SEED_TIME,None))
            self.assertEqual(sha((root/'first'/T.FILE).read_bytes()),T.PIN)
            self.assertFalse((root/'state'/T.FILE).exists())
            row=dict(at=NOW,trois=out)
            T.validate_site(root/'first',root/'state',row,T.SEED_TIME)
            p=copy.deepcopy(out);p['stats']['numbers']+=1
            with self.assertRaises(Refuse):T.check_pair(raw(p),(root/'first'/T.FILE).read_bytes())
            p=copy.deepcopy(out);p['status']='observed'
            with self.assertRaises(Refuse):T.evidence(p)
            out2=T.stage(root/'state',root/'next',[row],'update',time.monotonic()+10,get=lambda *_:b'{}',clock=lambda:NOW)
            self.assertEqual((out2['status'],out2['checked'],out2['stats']),('review',T.SEED_TIME,out['stats']))
            with self.assertRaises(Refuse):T.check_pair(raw(out2),b'broken')
            with self.assertRaises(Refuse):T.check_pair(None,b'broken')
            with self.assertRaises(Refuse):T.validate_site(root/'next',root/'state',row,T.SEED_TIME)

    def test_staged_change_then_failure_is_retained(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            original=T.unpack(T.SEED.read_bytes())
            clone=dict(original,ref=REF,sourceHash=sha(b'training example'))
            for bad in [dict(clone,ref=original['ref']),dict(clone,sourceBytes=12),dict(clone,rows=clone['rows'][:30])]:
                with self.assertRaises(Refuse):T.plausibility(bad,original)
            with patch.object(T,'discover',return_value={'portal':REF}),patch.object(T,'receive',return_value=(clone,'portal')):
                accepted=T.stage(root/'state',root/'a',[],'update',time.monotonic()+10,clock=lambda:NOW)
            self.assertEqual(accepted['status'],'observed')
            self.assertNotEqual(accepted['stats']['sha256'],T.PIN)
            row=dict(at=NOW,trois=accepted)
            other=T.stage(root/'state',root/'b',[row],'redeploy',0,get=self.fail,clock=lambda:NOW)
            self.assertEqual((other['status'],other['stats']),('retained',accepted['stats']))
            self.assertEqual((root/'state'/T.FILE).read_bytes(),(root/'b'/T.FILE).read_bytes())
            (root/'state'/T.FILE).write_bytes(b'wrong')
            with self.assertRaises(Refuse):T.previous(root/'state',[row])

class PublisherInterruption(unittest.TestCase):
    def test_passport_timeout_then_newer_passport_wins(self):
        calls=[]
        def get(u,cap,until):
            calls.append((u,cap,until))
            if len(calls)==1:raise T.urllib.error.URLError(TimeoutError())
            return raw(portal())if u==T.PASSPORT else fts('2026-12-26')
        with patch.object(T.time,'monotonic',return_value=50),patch.object(T.time,'sleep')as wait:
            self.assertEqual(T.discover(get,DAY,66),{'portal':REF})
            self.assertEqual(calls,[(T.PASSPORT,4000000,66)]*2+[(T.CATALOG,4000000,66)])
            wait.assert_called_once_with(3)

    def test_one_time_retry_on_broken_stream_only(self):
        import ssl
        from unittest.mock import Mock
        with patch.object(T.time,'monotonic',return_value=0),patch.object(T.time,'sleep')as wait:
            for exc in [TimeoutError(),T.Offline(),ConnectionAbortedError(),ConnectionResetError(),
                        T.http.client.IncompleteRead(b''),T.http.client.RemoteDisconnected()]:
                fn=Mock(side_effect=[exc,b'valid'])
                self.assertEqual(T.control_file(fn,T.STRUCT,16000,65,'структура'),b'valid')
                self.assertEqual(fn.call_count,2)
                self.assertEqual(fn.call_args_list[0],fn.call_args_list[1])
                fn=Mock(side_effect=[exc,TimeoutError(),b'unreachable'])
                with self.assertRaises(TimeoutError):T.control_file(fn,T.STRUCT,16000,65,'структура')
                self.assertEqual(fn.call_count,2)
            self.assertEqual(wait.call_count,12)
            for exc in [ssl.SSLCertVerificationError(),T.urllib.error.URLError(ssl.SSLError()),
                        Refuse(T.FAIL),ValueError(),OSError(),
                        *(T.urllib.error.HTTPError(T.PASSPORT,n,'',None,None)for n in (301,403,404,429,503))]:
                fn=Mock(side_effect=exc)
                with self.assertRaises(type(exc)):T.control_file(fn,T.PASSPORT,4000000,65,'паспорт')
                self.assertEqual(fn.call_count,1)
                self.assertFalse(T.interrupted(exc))
            self.assertEqual(wait.call_count,12)

    def test_deadline_never_reset(self):
        from unittest.mock import Mock
        fn=Mock(side_effect=TimeoutError())
        with patch.object(T.time,'monotonic',side_effect=[99,80,96]),patch.object(T.time,'sleep')as wait:
            with self.assertRaises(TimeoutError):T.control_file(fn,T.STRUCT,16000,100,'структура')
            wait.assert_not_called()
            with self.assertRaises(T.Offline):T.control_file(fn,T.STRUCT,16000,100,'структура')
            wait.assert_called_once_with(3)
            self.assertEqual(fn.call_count,2)

    def test_malformed_second_passport_stops_check_and_is_not_retried(self):
        from unittest.mock import Mock
        for bad,why in [(b'{}',Refuse),(raw(dict(portal(),publicationStatus={'name':'На модерации'})),T.PendingPublication)]:
            get=Mock(side_effect=[ConnectionResetError(),bad,fts()])
            with patch.object(T.time,'monotonic',return_value=0),patch.object(T.time,'sleep')as wait:
                with self.assertRaises(why):T.discover(get,DAY,90)
                wait.assert_called_once_with(3)
                self.assertEqual(get.call_count,2)
