"""Replay public cards without cookies or scripts. No network used by these tests."""
from unittest import TestCase
from unittest.mock import patch
from collections import Counter
import copy, gzip, tempfile
from types import SimpleNamespace
from libipro.core import ROOT, P, Refuse, read, sha, put
from libipro.sources import eec_page
from libipro import remedies as m

FX = ROOT/'tests/fixtures/remedies'
def fixture(key):return gzip.decompress((FX/(key+'.gz')).read_bytes())
def seed():
    b=read(ROOT/'data/embedded.json.gz')
    return {key:b[key]for key in ('measures','documents','sourceIndex')}

class RemedyVerification(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base=seed()
        cls.proof=m.lock(cls.base)
        cls.expected={**m.expected(cls.proof),'changed':[]}
        cls.receipts={}
        for key,entry in cls.proof['decisions'].items():
            cls.receipts[entry['url']]=sha(key.encode())
            for f in entry['files']:cls.receipts[f['url']]=f['sha']
        cls.base['sourceIndex']={'sources':{'defense':{'remedies':cls.expected}}}
    def setUp(self):
        self.db=copy.deepcopy(self.base)
        self.lookup=self.receipts.copy()
    def test_completeness(self):
        d=self.proof['decisions']
        self.assertEqual(len(d),107)
        self.assertEqual(Counter(x['fmt'] for r in d.values() for x in r['files']),{'PDF':107,'HTML':9})
        self.assertTrue(all(sum(bool(f['main'])for f in x['files'])==1 for x in d.values()))
        self.assertEqual(len({case for r in d.values()for case in r['cases']}),28)
        self.assertEqual(len(self.lookup),223)
        self.assertTrue(m.cross_check(self.db,self.lookup))
    def test_suspension_is_preserved(self):
        self.assertEqual(m.mapping(self.db)['remedy10925'],['AD-38'])
        self.assertFalse(self.db['measures']['AD-38']['applicable'])
    def test_without_each_receipt(self):
        for url in self.receipts:
            with self.subTest(url=url):
                self.lookup.pop(url)
                self.assertRaises(Refuse,m.cross_check,self.db,self.lookup)
                self.lookup[url]=self.receipts[url]
    def test_replaced_attachment(self):
        for entry in self.proof['decisions'].values():
            for node in entry['files']:
                with self.subTest(url=node['url']):
                    self.lookup[node['url']]='0'*64
                    self.assertRaises(Refuse,m.cross_check,self.db,self.lookup)
                    self.lookup[node['url']]=node['sha']
    def test_section_mandatory(self):
        ds=self.db['sourceIndex']['sources']['defense']
        for field in ('files','cards','digest','changed'):
            ds['remedies']=self.expected.copy()
            del ds['remedies'][field]
            self.assertRaises(Refuse,m.cross_check,self.db,self.lookup)
        ds['remedies']=dict(self.expected,changed=['remedy632'])
        self.assertRaises(Refuse,m.cross_check,self.db,self.lookup)
        ds.pop('remedies')
        self.assertRaises(Refuse,m.cross_check,self.db,self.lookup)
    def test_integrity_of_lookup(self):
        for change in ['remove','duplicate','swap','link']:
            db=copy.deepcopy(self.db)
            keys=db['measures']['AD-24']['docs']
            if change=='remove':keys.pop()
            if change=='duplicate':keys.append(keys[0])
            if change=='swap':keys.append('remedy1007')
            if change=='link':db['documents'][keys[0]]['url']=db['documents'][keys[-1]]['url']
            self.assertRaises(Refuse,m.lock,db)
    def test_tampered_pin(self):
        with tempfile.TemporaryDirectory()as d:
            path=P(d)/'data.json.gz'
            put(path,dict(self.proof,date='2020-01-01'))
            with patch.object(m,'PATH',path):self.assertRaises(Refuse,m.lock,self.db)
    def test_card_fields(self):
        found=0
        for p in FX.glob('*.htm.gz'):
            row=self.proof['decisions'][p.name.split('.')[0]]
            fields,links=m.card(row['url'],fixture(p.name[:-3]))
            self.assertEqual(row['fields'],fields)
            self.assertEqual(sorted(f['url'] for f in row['files']),links)
            found+=1
        self.assertEqual(found,8)
    def test_missing_start_is_not_publication(self):
        for k in ('remedy9248','remedy632'):
            props,_=m.card(self.proof['decisions'][k]['url'],fixture(k+'.htm'))
            self.assertNotIn('start',props)
            self.assertIn('published',props)
    def test_unexpected_host(self):
        row=self.proof['decisions']['remedy632']
        body=fixture('remedy632.htm')
        for u in ('https://example.test/documents/1/1/',row['url']+'?q=x',row['url'].replace('https','http')):
            self.assertRaises(Refuse,m.card,u,body)
    def test_card_without_attachment(self):
        row=self.proof['decisions']['remedy1007']
        self.assertRaises(Refuse,m.card,row['url'],fixture('remedy1007.htm').replace(b'/upload/',b'/no/'))
    def test_changed_card(self):
        entry=self.proof['decisions']['remedyerr_22112024_128']
        url=entry['url']
        b=fixture('remedyerr_22112024_128.htm')
        self.assertRaises(Refuse,m.card,url,b.replace(b'22.12.2024',b'31.02.2024'))
        self.assertRaises(Refuse,m.card,url,b.replace(b'22.11.2024',b'22.11.2023'))
    def test_history_of_new_links(self):
        for date,num,key in [('2019-03-29','43','remedyclcd_29032019_43'),('2024-03-21','23','remedyerr_21032024_23'),('2024-11-22','128','remedyerr_22112024_128')]:
            total,allrows=eec_page(fixture(date+'.xml'),1)
            self.assertEqual(total,len(allrows))
            rows=[r for r in allrows.values()if r['number']==num and 'колесных' in r['name'].lower().replace('ё','е')]
            self.assertEqual(len(rows),1)
            r=rows[0]
            self.assertEqual(r['published'],date)
            for tag in ('антидемпингов','алюминиев','китай'):self.assertIn(tag,r['name'].lower())
            rec=self.proof['decisions'][key]
            self.assertEqual(rec['url'],r['url'])
            self.assertEqual(rec['cases'],['AD-24'])
            self.assertNotEqual(rec['original'],rec['url'])
    def test_html_truncation(self):
        content=b'<html>'+b' '*1500
        for bad in (b'',content,content+b'<script>alert(1)</script></html>'):
            doc=SimpleNamespace(url='https://docs.eaeunion.org/upload/example.html',read=lambda:bad)
            self.assertRaises(Refuse,m.check_file,doc)
    def test_inspection_requires_unchanged_files_and_metadata(self):
        key='remedy1007'
        saved=self.proof['decisions'][key]
        record={'decisions':{key:saved}}
        raw=fixture(key+'.htm')
        start=next(f for f in saved['files'] if f['main'])
        for mode in ('ok','bytes','length','metadata','new_file','wrong_address'):
            calls=[]; alerts=[]
            def batch(urls):
                calls.append(urls)
                if len(calls)==1:
                    b=raw
                    if mode=='metadata':b=raw.replace(b'26.01.2013',b'27.01.2013')
                    if mode=='new_file':b=raw.replace(b'</body>',b'<a href="/upload/new.pdf">'+ 'Рус'.encode()+b'</a></body>')
                    return {saved['url']:SimpleNamespace(url=saved['url'],read=lambda:b)}
                return {f['url']:SimpleNamespace(url='https://example.test/' if mode=='wrong_address' else f['url'],sha='1'*64 if mode=='bytes' else f['sha'],size=f['bytes']+int(mode=='length'))for f in saved['files']}
            with patch.object(m,'lock',return_value=record),patch.object(m,'check_file'):
                def run():return m.inspect(SimpleNamespace(batch=batch),self.db,lambda *a:alerts.append(a))
                if mode=='wrong_address':
                    self.assertRaises(Refuse,run);continue
                got=run()
            self.assertEqual(got['changed'],[] if mode=='ok' else [key],mode)
            self.assertEqual(bool(alerts),mode!='ok')
            self.assertEqual(len(calls),2)
            self.assertIn(start['url'],calls[1])
            self.assertNotIn('https://docs.eaeunion.org/upload/new.pdf',calls[1])


    def test_calendar_supplement(self):
        doc=m.forthcoming()
        self.assertEqual(m.card(doc['url'],fixture('11124.html')),(doc['fields'],[doc['files'][0]['url']]))
        self.assertEqual(doc['fields']['start'],'2027-01-17')
        self.assertEqual(doc['fields']['start'],self.proof['decisions']['remedy11125']['fields']['start'])
        self.assertEqual(doc['fields']['adopted'],'2026-12-15')
        self.assertEqual(doc['fields']['published'],'2026-12-18')
    def test_revision_correct_dates(self):
        before=self.db['documents']['remedy11125'].copy()
        self.assertRaises(Refuse,m.dates_match,self.db)
        m.fill_dates(self.db)
        self.assertTrue(m.dates_match(self.db))
        row=self.db['documents']['remedy11125']
        self.assertEqual(row['adopted'],'2026-12-15')
        self.assertEqual(row['published'],'2026-12-18')
        for k in ('url','sha256','receivedAt','checkedOn'):self.assertEqual(row[k],before[k])
        row['published']=None
        self.assertRaises(Refuse,m.dates_match,self.db)
    def test_schedule_receipts(self):
        m.fill_dates(self.db)
        rec=m.forthcoming()
        self.assertRaises(Refuse,m.schedule_confirm,self.db,self.lookup)
        self.db['sourceIndex']['sources']['defense']['futureAct']=m.FUTURE_PIN
        self.assertRaises(Refuse,m.schedule_confirm,self.db,self.lookup)
        self.lookup[rec['url']]='7'*64
        self.assertRaises(Refuse,m.schedule_confirm,self.db,self.lookup)
        self.lookup[rec['files'][0]['url']]=rec['files'][0]['sha']
        self.assertTrue(m.schedule_confirm(self.db,self.lookup))

