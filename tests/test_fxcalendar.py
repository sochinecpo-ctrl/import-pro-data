"""Synthetic local-only CBR XML and calendar tests. No financial publication or live traffic."""
from __future__ import annotations
import unittest, tempfile
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
from libipro.core import shift,ru,Refuse,read
from libipro import sources as bank, fxcalendar as fx, pipeline
from libipro.fetch import Download, Replay

END='2027-01-01'
FIRST=shift(END,-415)
EFFECT=shift(END,-1)
CX={'USD':('840','R01235'),'EUR':('978','R01239'),'CNY':('156','R01375')}
VALUES={'USD':81,'CNY':12,'EUR':89}

def xml_bundle():
    def rate(value):
        return f'<Nominal>10</Nominal><Value>{value*10},0000</Value><VunitRate>{value},0000</VunitRate>'
    dates=[shift(FIRST,i)for i in range(0,415)if i%7 not in (2,3)or i==414]
    records={}
    daily=f'<ValCurs Date="{ru(EFFECT)}">'
    for k,(code,serial) in CX.items():
        daily+=f'<Valute ID="{serial}"><NumCode>{code}</NumCode><CharCode>{k}</CharCode>{rate(VALUES[k])}</Valute>'
        s=f'<ValCurs ID="{serial}" DateRange1="{ru(FIRST)}" DateRange2="{ru(END)}">'
        for d in dates:
            s+=f'<Record Date="{ru(d)}" Id="{serial}">{rate(VALUES[k]+int(d<EFFECT))}</Record>'
        records[bank.series_url(k,FIRST,END)]=(s+'</ValCurs>').encode()
    records[bank.daily_url(END)]=(daily+'</ValCurs>').encode()
    return records

def reading(v):
    return {k:SimpleNamespace(url=k,read=lambda b=b:b)for k,b in v.items()}

class Calendar(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.xml=xml_bundle()
        cls.row=bank.daily(cls.xml[bank.daily_url(END)],END)
        cls.book=fx.build(cls.row,reading(cls.xml))
    def test_iso_identifiers(self):
        self.assertEqual({k:v[1]for k,v in CX.items()},bank.CURRENCY)
        self.assertEqual(set(self.xml),{'https://www.cbr.ru/scripts/XML_daily.asp?date_req=01/01/2027',
            *['https://www.cbr.ru/scripts/XML_dynamic.asp?date_req1='+ru(FIRST).replace('.','/')+'&date_req2=01/01/2027&VAL_NM_RQ='+v for _,v in CX.values()]})
    def test_official_nominal_normalized(self):
        self.assertEqual(self.row,dict(VALUES,date=END,effective=EFFECT))
    def test_calendar_on_first_of_january(self):
        self.assertEqual(fx.quote(self.book,self.row,END),self.row)
        self.assertEqual(fx.quote(self.book,self.row,EFFECT),dict(VALUES,date=EFFECT,effective=EFFECT))
    def test_no_rollover_to_previous_requested_day(self):
        d=shift(END,-2)
        self.assertEqual(fx.quote(self.book,self.row,d)['USD'],VALUES['USD']+1)
    def test_every_day_in_range(self):
        for offset in range(400):
            key=shift(END,-offset)
            r=fx.quote(self.book,self.row,key)
            self.assertEqual((r['date'],r['effective']),(key,max(x[0]for x in self.book['rows']if x[0]<=key)))
    def test_calendar_limits(self):
        for d in (shift(END,-400),shift(END,1),'','2026-02-29','01.01.2027',None):
            with self.subTest(day=d),self.assertRaises(Refuse):fx.quote(self.book,self.row,d)
    def test_date_must_be_exact(self):
        for d in (shift(END,1),shift(END,-1),None):
            with self.subTest(d=d),self.assertRaises(Refuse):fx.dated(self.row,d)
    def test_date_of_quote(self):
        for d in (shift(END,1),shift(END,-16),''):
            with self.subTest(d=d),self.assertRaises(Refuse):fx.dated(dict(self.row,effective=d),END)
    def test_date_key_annual(self):
        for patch in ({'first':FIRST},{'start':END},{'currencies':list(VALUES)},{'unknown':0},{'rows':[]}):
            with self.assertRaises(Refuse):fx.check(self.book|patch,self.row)
    def test_clean_values(self):
        for k in VALUES:
            for bad in (None,'1',-2,0,False,True,float('nan'),float('inf'),100000):
                with self.subTest(k=k,value=bad),self.assertRaises(Refuse):fx.check(self.book,{**self.row,k:bad})
    def test_missing_currency(self):
        for k in CX:
            v={j:c for j,c in self.row.items()if j!=k}
            with self.assertRaises(Refuse):fx.dated(v,END)
    def test_spurious_quote(self):
        with self.assertRaises(Refuse):fx.dated(dict(self.row,GBP=80),END)
    def test_tampered_series(self):
        for f in (lambda rows:rows.reverse(),lambda rows:rows.pop(),lambda rows:rows.insert(1,rows[0]),
                  lambda rows:rows.__delitem__(slice(0,20)),lambda rows:rows.__delitem__(slice(12,41)),
                  lambda rows:rows[0].append(1),lambda rows:rows[1].pop(),
                  lambda rows:rows[-1].__setitem__(1,33),lambda rows:rows[0].__setitem__(2,0),
                  lambda rows:rows[0].__setitem__(3,'12')):
            c=deepcopy(self.book)
            f(c['rows'])
            with self.assertRaises(Refuse):fx.check(c,self.row)
    def test_missing_or_extra_receipt(self):
        for url in self.xml:
            x=reading(self.xml)
            x.pop(url)
            with self.assertRaises(Refuse):fx.build(self.row,x)
        with self.assertRaises(Refuse):fx.build(self.row,dict(reading(self.xml),other=1))
    def test_receipt_url_and_payload(self):
        q=reading(self.xml)
        for k in q:
            old=q[k].url
            q[k].url=old.replace('https:', 'http:')
            with self.assertRaises(Refuse):fx.build(self.row,q)
            q[k].url=old
    def test_series_difference(self):
        with self.assertRaises(Refuse):fx.build(dict(self.row,CNY=22),reading(self.xml))
        for k in CX:
            z=bank.series_url(k,FIRST,END);d=self.xml[z]
            a=d.index(b'<Record');b=d.index(b'</Record>')+9
            with self.assertRaises(Refuse):fx.build(self.row,reading({**self.xml,z:d[:a]+d[b:]}))
    def test_closing_value_mismatch(self):
        z=bank.series_url('CNY',FIRST,END)
        d=self.xml[z].replace(b'120,0000',b'130,0000').replace(b'12,0000',b'13,0000')
        with self.assertRaises(Refuse):fx.build(self.row,reading({**self.xml,z:d}))
    def test_corrupt_currency_xml(self):
        x=self.xml[bank.daily_url(END)]
        for a,b in [(b'840',b'841'),(b'R01235',b'R01236'),(b'USD',b'GBP'),(b'>10<',b'>1<'),
                    (b'81,0000',b'82,0000'),(b'<NumCode>',b'<NumCode>840</NumCode><NumCode>'),
                    (b'<CharCode>',b'<CharCode>USD</CharCode><CharCode>'),
                    (b'<VunitRate>',b'<VunitRate>81</VunitRate><VunitRate>'),
                    (b'<Value>',b'<Value>810</Value><Value>'),
                    (b'<Nominal>',b'<Nominal>10</Nominal><Nominal>'),
                    (b'ID="R01239"',b'ID="R01235"'),(b'978',b'840')]:
            with self.subTest(text=a),self.assertRaises(Refuse):bank.daily(x.replace(a,b,1),END)
    def test_malformed_dynamic(self):
        data=self.xml[bank.series_url('CNY',FIRST,END)]
        for a,b in [(b'R01375',b'R01239'),(b'Id="R01375"',b'Id="R01235"'),(b'01.01.2027',b'02.01.2027'),
                    (b'130,0000',b'0'),(b'13,0000',b'99,0000'),(b'13,0000',b'NaN')]:
            with self.subTest(a=a),self.assertRaises(Refuse):bank.series(data.replace(a,b,1),'CNY',FIRST,END)
    def test_legacy_xml_has_no_unit_tag(self):
        data=self.xml[bank.daily_url(END)].replace(b'<VunitRate>81,0000</VunitRate>',b'')
        self.assertEqual(bank.daily(data,END),self.row)
    def test_corrupt_xml_never_zero(self):
        for b in (b'',b'<html>ok</html>',b'<!DOCTYPE data>',b'0',b'\x00',b'<ValCurs/>'):
            with self.assertRaises(Refuse):bank.daily(b,END)

class Evidence(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)
        self.xml=xml_bundle()
        self.loader=Download(self.path/'data',workers=1,delay=0,retries=0,transport=lambda u,h,lim:(200,{},self.xml[u]))
        self.out=self.path/'saved'
    def test_capture_current_and_replay_with_no_network(self):
        r,b=bank.currencies(self.loader,END,FIRST)
        self.assertEqual(len(b),4)
        self.assertFalse(self.loader.seen)
        pipeline.archive_export(self.loader,self.out)
        self.assertEqual(len(read(self.out/'receipts.json')),4)
        replay=pipeline.inputs(self.out)
        self.assertIsInstance(replay,Replay)
        a,t=bank.currencies(replay,END,FIRST)
        self.assertEqual(fx.build(a,t),fx.build(r,b))
        pipeline.archive_export(replay,self.path/'copy')
        self.assertEqual(bank.currencies(pipeline.inputs(self.path/'copy'),END,FIRST)[0],a)
    def test_source_bytes_are_verified(self):
        row=self.loader.get(bank.daily_url(END))
        row.path.write_bytes(b'x'*row.size)
        with self.assertRaises(Refuse):pipeline.archive_export(self.loader,self.out)
    def test_multiple_different_versions_disallowed(self):
        self.loader.get(bank.daily_url(END))
        self.loader.events.append(dict(self.loader.events[0],sha='9'*64))
        with self.assertRaises(Refuse):pipeline.archive_export(self.loader,self.out)
    def test_no_empty_archive(self):
        with self.assertRaises(Refuse):pipeline.archive_export(self.loader,self.out)
    def test_missing_trace_disallowed(self):
        self.loader.get(bank.daily_url(END))
        self.loader.events[0].pop('sha')
        with self.assertRaises(Refuse):pipeline.archive_export(self.loader,self.out)
