from libipro.core import *
from libipro.sources import *
from libipro.tariff import index,chapter,notes,TARIFF,numeric_clause
from libipro.fetch import Fetch,Download,Replay,Redirect
from libipro.collect import rebuild_group
from libipro.ledger import *
import unittest, copy,tempfile,urllib.request
F=ROOT/'tests/fixtures'
class OfficialFiles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir=tempfile.TemporaryDirectory()
        cls.db=read(ROOT/'data/catalogue.json.gz')
        cls.files={}
        refs=read(F/'receipts.json')
        cls.receipts=refs; vals={}
        for u,x in refs.items():
            f=P(cls.dir.name)/x['file'][:-3]
            data=gzip.decompress((F/x['file']).read_bytes())
            require(sha(data)==x['sha'],'Изменились байты контрольного образца')
            put(f,data);cls.files[f.name]=f
            vals[u]=Fetch(u,f,x['sha'],x['receivedAt'],x['checkedAt'],200,False,x['size'])
        cls.client=Replay(vals)
    @classmethod
    def tearDownClass(cls):cls.dir.cleanup()
    def data(self,s):return self.files[s].read_bytes()
    def test_receipts(self):
        for u,x in self.receipts.items():
            self.assertEqual(official(u),u)
            self.assertEqual(len(self.data(x['file'][:-3])),x['size'])
    def test_public_excerpts(self):
        manifest=read(F/'html-excerpts.json')['samples']
        names={r['sample']:r for r in manifest}
        self.assertEqual(len(names),len(manifest))
        self.assertEqual(set(names),{q.name for q in F.glob('*.html.gz')})
        for name,meta in names.items():
            body=gzip.decompress((F/name).read_bytes())
            self.assertTrue(meta['excerpt'])
            self.assertRegex(meta['sourceSHA256'],r'^[a-f0-9]{64}$')
            self.assertEqual((meta['fixtureSHA256'],meta['fixtureBytes']),(sha(body),len(body)))
            self.assertNotRegex(body,br'(?i)bitrix_sessid|csrftoken|sessid|<script|javascript:|<form|<input|onload=')
        for record in self.receipts.values():
            if record.get('excerpt'):
                meta=names[record['file']]
                self.assertEqual((meta['sourceBytes'],meta['sourceSHA256']),(record['sourceBytes'],record['sourceSHA256']))
                self.assertEqual((meta['fixtureBytes'],meta['fixtureSHA256']),(record['size'],record['sha']))
    def test_tariff(self):
        g,n=index(self.data('tariff.html'));self.assertEqual(len(g),96);self.assertEqual(len(n),2)
        for k in g:self.assertEqual(self.db['documents']['gr'+k]['url'],g[k])
        self.assertIn('01.11.2026',n['ett'])
        self.assertNotIn('08.02.2024',n['ett'])
    def test_two_visible_links(self):
        b=self.data('tariff.html');x=b'<a href="ru.01_conflict.pdf">alternative</a>'
        with self.assertRaises(Refuse):index(b+x)
    def test_no_groups(self):
        with self.assertRaises(Refuse):index(b'<body>'+b'empty '*50+b'</body>')
    def test_bad_tariff(self):
        with self.assertRaises(Refuse):chapter('85',self.files['chapter-83.pdf'])
        with self.assertRaises(Refuse):chapter('01',self.files['fts.html'])
    def test_notes(self):
        a=notes(self.files['ett-notes.pdf'],'ett')
        self.assertEqual(len(a),134)
        for k,r in a.items():
            self.assertEqual([self.db['notes'][k]['description'],self.db['notes'][k]['page']],r)
        self.assertGreaterEqual(len(notes(self.files['tn-notes.pdf'],'tn')),14)
    def test_limitative_note(self):
        v='Ставка ввозной таможенной пошлины в размере 0 (ноль) % от таможенной стоимости применяется с 01.01.2026 по 31.12.2026 включительно.'
        self.assertEqual(numeric_clause(v),['2026-01-01','2026-12-31','0%'])
        with self.assertRaises(Refuse):numeric_clause(v+' Кроме особых товаров.')
        with self.assertRaises(Refuse):numeric_clause(v.replace('01.01.2026','01.01.2027'))
    def test_no_body(self):
        for fn in (non_tariff,registry_table,fts_index):
            with self.assertRaises(Refuse):fn(b'<html>'+b' '*75+b'</html>')
    def test_nt(self):
        li=non_tariff(self.data('nt.html'))
        self.assertEqual(len(li),31)
        self.assertEqual(li,read(ROOT/'data/published-locks.json.gz')['nt'])
        self.assertIn(self.db['documents']['nt2.16']['url'],li['2.16'])
    def test_department(self):
        res=decisions(self.client);self.assertEqual(len(res),487)
        self.assertIn('10611',res);self.assertIn('11126',res)
    def test_no_registry_not_zero(self):
        with self.assertRaisesRegex(Refuse,'нет читаемых'):registry_table(self.data('registry.html'))
    def test_registry_table(self):
        tab='<table><tr><td>AD-41</td><td>свечи</td><td>Китай</td><td>10.05.2026</td><td>09.05.2031</td></tr></table>'
        self.assertEqual(list(registry_table(tab.encode())),['AD-41'])
        with self.assertRaises(Refuse):registry_table((tab+tab).encode())
    def test_bulletin(self):
        b=bulletin(self.client,'2026-11-30','2026-12-21')
        self.assertEqual(len(b),81)
        self.assertIsNone(b['11126']['start'])
        self.assertEqual(b['11126']['published'],'2026-12-18')
    def test_publications(self):
        v=national(self.client,'2026-12-21')
        self.assertEqual((len(v['gov']),len(v['tax'])),(1093,9))
    def test_fiscal_window(self):
        self.assertEqual(national_window('2026-12-21'),('2026-10-01','2026-07-01'))
        self.assertEqual(national_window('2027-01-01'),('2026-10-01','2026-07-01'))
    def test_dates(self):
        self.assertNotEqual(daily_url('2026-08-03'),daily_url('2026-08-04'))
        with self.assertRaises(Refuse):daily_url('2024-02-31')
        self.assertEqual(shift('2024-02-28'),'2024-02-29')
    def test_currency(self):
        row,all_=currencies(self.client,'2026-12-21','2025-12-01')
        self.assertEqual(row,self.db['fx'])
        self.assertEqual(row['effective'],'2026-12-19')
        self.assertEqual(len(all_),4)
    def test_currency_changed(self):
        with self.assertRaises(Refuse):daily(self.data('currency.xml'),'2026-12-18')
        with self.assertRaises(Refuse):daily(self.data('currency.xml').replace(b'R01235',b'R99999'),'2026-12-21')
        with self.assertRaises(Refuse):daily(self.data('currency.xml'),'2027-01-05')
        with self.assertRaises(Refuse):xml(b'<!DOCTYPE test><empty/>','empty')
    def test_fts(self):
        use,docs=refs_fts(self.client)
        result=ft_index({m:fts_xls(docs[u].read())for m,u in use.items()})
        self.assertEqual(len(result['rows']),3856)
        self.assertEqual(result['conflicts'],4)
        self.assertEqual(result['months']['2026-11']['missingBasis'],57)
        self.assertEqual(result['months']['2026-11']['codes'],962)
        self.assertTrue(all(len(r[0])==10 and r[4]=='RU' for r in result['rows']))
        self.assertTrue(any(x[-1] for x in result['rows']))
    def test_xls_bad(self):
        for v in (b'',self.data('fts.html'),self.data('fts-2026-11.xls')[:40001]):
            with self.assertRaises(Refuse):fts_xls(v)
    def test_new_month(self):
        b=self.data('fts.html')
        idx=fts_index(b);self.assertEqual(max(idx),'2026-11')
        a='Сборник предварительных решений за декабрь 2026'
        idx=fts_index(b+('<a href="/storage/document/document_file/sample.xls">'+a+'</a>').encode())
        self.assertEqual(max(idx),'2026-12')
def test_chapter(k):
    def run(self):
        raw=chapter(k,self.files['chapter-'+k+'.pdf'])
        new={'items':{a:b for a,b in self.db['items'].items()if a.startswith(k)},'notes':self.db['notes']}
        self.assertFalse(rebuild_group(new,k,raw))
        self.assertGreater(len(new['items']),0)
    return run
for k in ('01','83','97'):setattr(OfficialFiles,'test_pdf_'+k,test_chapter(k))
class FetchTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.req=[];self.answers=[]
        def ask(u,h,limit):
            self.req.append((u,h));a=self.answers.pop(0)
            if isinstance(a,Exception):raise a
            return a
        self.client=Download(self.tmp.name,transport=ask,delay=0)
        self.ok=(200,{'ETag':'"revision"','Last-Modified':'Thu, 01 Jan 2026 10:00:00 GMT'},b'official sample')
    def tearDown(self):self.tmp.cleanup()
    def test_etag(self):
        self.answers=[self.ok,(304,{},b'')]
        a=self.client.get(TARIFF);b=self.client.get(TARIFF)
        self.assertTrue(a.changed);self.assertFalse(b.changed)
        self.assertEqual(a.read(),b.read())
        sent=self.req[1][1];self.assertEqual(sent['If-None-Match'],'"revision"')
        self.assertIn('If-Modified-Since',sent);self.assertIn('ImportPRO',sent['User-Agent'])
    def test_identical_200(self):
        self.answers=[self.ok,self.ok,(200,{},b'changed')]
        self.assertTrue(self.client.get(TARIFF).changed)
        self.assertFalse(self.client.get(TARIFF).changed)
        self.assertTrue(self.client.get(TARIFF).changed)
    def test_empty(self):
        self.answers=[(200,{},b'')]
        with self.assertRaises(Refuse):self.client.get(TARIFF)
    def test_304_without_file(self):
        self.answers=[(304,{},b'')]
        with self.assertRaises(Refuse):self.client.get(TARIFF)
    def test_304_corrupt(self):
        self.answers=[self.ok,(304,{},b'')]
        x=self.client.get(TARIFF);x.path.write_bytes(b'changed')
        with self.assertRaises(Refuse):self.client.get(TARIFF)
    def test_timing(self):
        self.answers=[(503,{},b''),TimeoutError('offline'),self.ok]
        self.assertTrue(self.client.get(TARIFF).changed)
        self.assertEqual(len(self.req),3)
    def test_429(self):
        self.answers=[(429,{'Retry-After':'3600'},b'')]
        with self.assertRaises(Refuse):self.client.get(TARIFF)
        self.assertEqual(len(self.req),1)
    def test_redirect(self):
        with self.assertRaises(Refuse):Redirect().redirect_request(urllib.request.Request(TARIFF),None,302,'',{},'https://example.org/a.pdf')
    def test_no_foreign(self):
        for url in ('https://alta.ru/','https://docs.eaeunion.org.example.org/','ftp://docs.eaeunion.org/a'):
            with self.assertRaises(Refuse):self.client.get(url)
        self.assertEqual(self.req,[])
    def test_cutoff(self):
        self.answers=[self.ok]
        with self.assertRaises(Refuse):self.client.get(TARIFF,limit=5)
if __name__=='__main__':unittest.main()


class TransportContinuity(unittest.TestCase):
    """Exercise actual bounded reading with local streams, no network I/O."""
    def setUp(self):
        from unittest.mock import patch
        from io import BytesIO
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.data=P(tmp.name)
        self.requests=[]
        self.inputs=[]
        class Response(BytesIO):
            def geturl(self):return TARIFF
            def getcode(self):return 200
        def opener(request,timeout):
            self.requests.append((request,timeout))
            raw,headers=self.inputs.pop(0)
            r=Response(raw);r.headers=headers
            return r
        op=patch('urllib.request.build_opener')
        obj=op.start();self.addCleanup(op.stop)
        obj.return_value.open.side_effect=opener
        sleep=patch('libipro.fetch.time.sleep')
        sleep.start();self.addCleanup(sleep.stop)
        self.client=Download(self.data,retries=1).one_run()
        self.short=(b'tron',{'Content-Length':'12'})
        self.answer=(b'complete',{'Content-Length':'8'})
    def test_short_read_gets_one_fresh_copy(self):
        self.inputs=[self.short,self.answer]
        self.assertEqual(self.client.get(TARIFF,limit=15).read(),b'complete')
        self.assertEqual(len(self.requests),2)
        self.assertEqual([(a['status'],a['attempts'])for a in self.client.events],[(200,2)])
        self.assertFalse((self.data/'objects'/sha(self.short[0])).exists())
    def test_two_short_reads_never_create_a_receipt(self):
        self.inputs=[self.short,self.short,self.answer]
        self.assertRaises(Refuse,self.client.get,TARIFF,limit=15)
        self.assertEqual(len(self.requests),2)
        self.assertTrue('error' in self.client.events[0]and self.client.events[0]['attempts']==2)
        self.assertFalse(self.client.seen)
        self.assertFalse(list((self.data/'objects').glob('*')))
    def test_no_retry_if_size_exceeds_ceiling(self):
        self.inputs=[self.short,self.answer]
        self.assertRaises(Refuse,self.client.get,TARIFF,limit=10)
        self.assertEqual(len(self.requests),1)
        self.assertFalse(self.client.seen)
    def test_no_retry_if_response_exceeds_declared_size(self):
        self.inputs=[(b'four',{'Content-Length':'3'}),self.answer]
        self.assertRaises(Refuse,self.client.get,TARIFF,limit=15)
        self.assertEqual(len(self.requests),1)
        self.assertFalse(self.client.seen)
    def test_large_stream_without_length_stays_blocked(self):
        self.inputs=[(b'four',{}),self.answer]
        self.assertRaises(Refuse,self.client.get,TARIFF,limit=3)
        self.assertEqual(len(self.requests),1)
    def test_success_does_not_mix_two_responses(self):
        self.inputs=[self.short,self.answer]
        a=self.client.get(TARIFF)
        b=self.client.get(TARIFF)
        self.assertEqual(a,b)
        self.assertEqual(a.size,8)
        self.assertEqual([x.get('attempts')for x in self.client.events],[2,0])
        self.assertEqual(len(self.requests),2)
    def test_read_after_failure_retries_whole_response(self):
        self.inputs=[self.short,self.short,self.answer]
        self.assertRaises(Refuse,self.client.get,TARIFF)
        self.assertEqual(self.client.get(TARIFF).read(),b'complete')
        self.assertEqual(len(self.requests),3)
    def test_no_content_length_but_valid_bytes(self):
        self.inputs=[(b'complete',{})]
        self.assertEqual(self.client.get(TARIFF,limit=8).read(),b'complete')
        self.assertEqual(len(self.requests),1)
