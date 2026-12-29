"""Daily status references are a strict, smaller projection of verified public releases."""
import copy, unittest
from unittest.mock import patch
from libipro.core import Refuse, raw, sha, shift
from libipro import conformity as C, distribute as Dist
from tests import test_conformity as samples

class Retention(unittest.TestCase):
    def setUp(self):
        self.r=samples.Ring('test_cold_warm_no_network_and_backfill')
        self.r.setUp()
        self.addCleanup(self.r.doCleanups)
    def test_previous_week_has_a_date_and_no_material_on_individuals(self):
        a=self.r.run_day(samples.DAY)
        self.assertNotIn('past',a)
        first=shift(samples.DAY,-6)
        old=a['days'][-1]
        self.assertEqual(old['stamp'],first)
        b=self.r.run_day(shift(samples.DAY))
        self.assertIn('past',b)
        self.assertEqual(len(b['past']),1)
        item=b['past'][0]
        self.assertEqual(item['stamp'],old['stamp'])
        self.assertEqual(item['at'],old['at'])
        self.assertEqual(item['archive'],old['archive'])
        self.assertEqual(item['from'],old['sha256'])
        from libipro import doc_archive as arc
        key=arc.name(first)
        buf=(self.r.state/key).read_bytes()
        self.assertEqual(len(buf),item['bytes'])
        self.assertEqual(sha(buf),item['sha256'])
        self.assertNotIn(b'SAMPLE-001',buf)
        self.assertNotIn('ТЕСТ'.encode(),buf)
        self.assertTrue(C.group(key))
        self.assertRegex(key,Dist.PUBLIC)
        self.assertRegex('state/'+key,Dist.NAMES)
        self.assertEqual(self.r.calls,[shift(samples.DAY),samples.DAY,'org'])
        again=self.r.run_day(shift(samples.DAY),op='redeploy')
        self.assertEqual(self.r.calls,[])
        self.assertEqual(again['past'],b['past'])
        self.assertEqual((self.r.state/key).read_bytes(),buf)
    def test_unresolved_day_never_enters_the_archive(self):
        a=self.r.run_day(samples.DAY)
        changed=samples.make(rows=[dict(samples.record(),docId='ТР № ИНОЙ-123')])
        for k in range(1,9):
            b=self.r.run_day(shift(samples.DAY,k),sources={samples.DAY:changed})
            if k<7:self.assertEqual(b['tried'][samples.DAY],'review')
        self.assertIn('past',b)
        self.assertNotIn(samples.DAY,{x['stamp']for x in b['past']})
        self.assertEqual(len(b['past']),7)
    def test_two_months_and_year_end_without_connectivity_for_issuers(self):
        from libipro import doc_archive as arc
        with patch.object(C,'fetch',side_effect=AssertionError('no live requests')):
            for t in range(73):
                d=shift(samples.DAY,t)
                m=self.r.run_day(d,sources={'org':C.Missing()})
                held=m.get('past',[])
                self.assertLessEqual(len(held),arc.WINDOW)
                self.assertEqual([s['stamp']for s in held if arc.active(s,d)],
                    [shift(d,-(j+7)) for j in range(min(t,53))])
                self.assertEqual(len(self.r.calls),9 if not t else 4)
            self.assertEqual(len(held),60)
            hashes=[v['sha256']for v in held]
            self.assertEqual(len(set(hashes)),60)
            self.assertEqual(len(list(self.r.state.glob('eac-log-*.bin'))),60)
            self.assertEqual(len(list(self.r.state.glob('eac-*.json.gz'))),7)
            self.assertLess(len(raw(m)),arc.META_MAX)
            from libipro import sitebadge as sb,pulse
            from tests.test_sitebadge import WHO
            data=raw(dict(date='2026-12-21',release=1,codes=5,head='b'*64))
            self.assertEqual(sb.receipt_limit(None),16000)
            self.assertEqual(sb.receipt_limit({}),16000)
            info=sb.marker(WHO,data,None,eac=m).split(sb.OPEN)[1].split(sb.LOAD)[0]
            self.assertGreater(len(info),16000)
            self.assertLess(len(info),sb.receipt_limit(m))
            self.assertEqual(len(raw(m['past'])),sb.receipt_limit(m)-16000)
            p=pulse.conform_html(m)
            self.assertIn('Ранние выпуски · 53 дня',p)
            self.assertEqual(p.count('OP35.1_v1.0.1_delta_'),7)
            self.assertEqual(p.count('<li>За '),53)
            self.assertNotIn('SAMPLE-',p)
            for op in ('rollback','redeploy','review'):
                a=self.r.run_day(d,op=op)
                self.assertEqual(m['past'],a['past'])
                self.assertEqual(self.r.calls,[])
    def test_bad_same_day_source_is_not_merged_after_an_outage(self):
        from libipro import doc_archive as arc
        self.r.run_day(samples.DAY)
        changed=samples.make(rows=[dict(samples.record(),docId='ТР № ИНОЙ-123')])
        b=self.r.run_day(shift(samples.DAY),sources={samples.DAY:changed})
        self.assertEqual(b['tried'][samples.DAY],'review')
        late=shift(samples.DAY,30)
        c=self.r.run_day(late)
        self.assertNotIn(samples.DAY,[v['stamp']for v in c['past']])
        self.assertFalse(any(v['stamp']==shift(late,-8)for v in c['past']))
        final=self.r.run_day(shift(late,66))
        self.assertFalse(any(arc.active(v,final['target'])for v in final['past']))
    def test_forged_slots_or_receipt_halt_before_source_reads(self):
        from libipro import doc_archive as arc
        self.r.run_day(samples.DAY)
        a=self.r.run_day(shift(samples.DAY))
        rec=a['past'][0]
        p=self.r.state/arc.name(rec['stamp'])
        original=p.read_bytes()
        for corrupt in (original+b' ',original[:-1],original[:13]+b'\x00'+original[14:],original[1:]+original[:1]):
            with self.subTest(mutation=sha(corrupt)):
                p.write_bytes(corrupt)
                with self.assertRaises(Refuse):
                    self.r.run_day(shift(samples.DAY,2))
                self.assertEqual(self.r.calls,[])
        p.write_bytes(original)
        self.assertEqual(a,C.local(self.r.state))
        self.assertEqual(a,C.local(self.r.root/'edition-1'))
        wrong=copy.deepcopy(a)
        wrong['past'][0]['sha256']='0'*64
        (self.r.state/C.META).write_bytes(raw(wrong))
        with self.assertRaises(Refuse):C.local(self.r.state)
        (self.r.state/C.META).write_bytes(raw(a))
        (self.r.state/'eac-log-60.bin').write_bytes(original)
        with self.assertRaises(Refuse):C.local(self.r.state)
    def test_history_receipt_schema(self):
        from libipro import doc_archive as arc
        self.r.run_day(samples.DAY)
        a=self.r.run_day(shift(samples.DAY))
        n=a['past'][0]
        for key,bad in [
               ('at',samples.moment(shift(samples.DAY,4))),('stamp',samples.DAY),
               ('stamp','2026-02-29'),('count',0),('count',True),('bytes',n['bytes']+1),
               ('size',-1),('from','0'),('from',n['archive']),('archive',''),('archive',None),
               ('sha256','f'*65),('sha256',n['from']),('filename','ignore')]:
            with self.subTest(key=key),self.assertRaises(Refuse):
                C.verify({**a,'past':[{**n,key:bad}]})
        for bad in ([],[n,n],tuple([n]),[n]*61,[None],[n,{**n,'stamp':shift(n['stamp'],-60)}]):
            with self.subTest(shape=type(bad)),self.assertRaises(Refuse):
                C.verify({**a,'past':bad})
        for k in ('eac-log-1.bin','eac-log-60.bin','eac-log-00.BIN','eac-log-00.bin/','eac-log-00.bin?x','eac-log-01.bin\n','eac-log-12.bin.zip'):
            self.assertIsNone(Dist.NAMES.fullmatch('state/'+k))
            self.assertIsNone(Dist.PUBLIC.fullmatch(k))
            self.assertFalse(C.group(k))
    def test_same_number_twice_keeps_order_and_fields_no_text(self):
        from libipro import doc_archive as arc
        day=shift(samples.DAY,-6)
        base=samples.record()
        ended=dict(base,docStatusDetails=dict(docStatusCode='03',startDate=samples.stamp(day),
                    endDate=samples.stamp(shift(day,3)),noteText='ТЕСТ-ПРИМЕЧАНИЕ'))
        self.r.run_day(samples.DAY,sources={day:samples.make(day,[base,ended,dict(base,docId='Номер 000333')],records_count=3)})
        m=self.r.run_day(shift(samples.DAY))
        rec=m['past'][0]
        self.assertEqual(rec['count'],3)
        v=(self.r.state/arc.name(day)).read_bytes()
        self.assertEqual(rec['bytes'],86+3*54)
        for word in ('ТЕСТ','ТР №','Номер','ПРИМЕЧАНИЕ','000333','SAMPLE-001'):
            self.assertNotIn(word.encode(),v)
        fields=list(arc.ROW.iter_unpack(v[86:]))
        by={item[1]:item for item in fields}
        self.assertEqual(by[1][0],by[2][0])
        self.assertNotEqual(by[3][0],by[2][0])
        # The sample contains one partial commodity code (bit 2). Row 2 also has a note (bit 1).
        self.assertEqual(by[1][2:6],(1,5,1,2))
        self.assertEqual(by[2][2:6],(1,5,3,3))
        self.assertEqual(by[2][-2:],(20261222,20261225))
        for off,data in [(0,b'Y'),(10,b'3'),(34,b'\x02'*16),(55,b'\x23'*12),(84,b'\x00\x00'),
                         (86+32,b'\0\0'),(86+34,b'\xff'),(86+35,b'\0'),(86+36,b'\xff'),
                         (86+37,b'\x20'),(86+38,int(20260229).to_bytes(4,'big'))]:
            mutated=v[:off]+data+v[off+len(data):]
            with self.subTest(offset=off),self.assertRaises(Refuse):
                arc.validate({**rec,'sha256':sha(mutated)},mutated)
        dup=v[:86]+v[86:140]*2+v[194:]
        with self.assertRaises(Refuse):arc.validate({**rec,'sha256':sha(dup)},dup)
        reverse=v[:86]+b''.join(arc.ROW.pack(*f)for f in reversed(fields))
        with self.assertRaises(Refuse):arc.validate({**rec,'sha256':sha(reverse)},reverse)
