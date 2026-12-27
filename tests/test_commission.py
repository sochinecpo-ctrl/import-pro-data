"""Replay official list, preserve collisions and refuse broken links. No network."""
import copy, unittest, tempfile
from libipro import commission as m
from libipro.core import ROOT, P, Refuse, digest, sha, read, put
from libipro.sources import dom
from lxml import html

class Decisions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture=read(ROOT/'tests/fixtures/commission272.json.gz')
        cls.table=cls.fixture['table'].encode()
        cls.db=read(ROOT/'data/embedded.json.gz')
        cls.items=cls.db['items']
        cls.data=m.load_index(cls.db)
        cls.lib=m.library(cls.data)
        cls.rows=cls.data['list']
    def invalid(self,i,key,val):
        patch=copy.deepcopy(self.data)
        patch['list'][i-1][key]=val
        with self.assertRaises(Refuse):m.validate(patch,self.items,self.db['asOf'])
    def test_examples_are_pinned(self):
        self.assertEqual(digest(self.fixture),'71214c6df804f6e761c7304b54adc1f977e2084b4a643ef5973bb8d3f6cc05ad')
        self.assertEqual(self.data['tableSha'],self.fixture['received']['table'])
        self.assertEqual(len(self.rows),259)
    def test_list(self):
        data=m.extract(self.table)
        self.assertEqual(digest(data),'24cdea0801b54db4760566309418605c3cd92ed96e44c8761babc57a2b9cc93d')
        for entry,row in zip(data,self.rows,strict=True):
            self.assertEqual({k:row[k]for k in entry},entry)
    def test_cards(self):
        duplicates=0
        for a in self.rows:
            key=str(a['id']);b=self.fixture['cards'][key].encode()
            self.assertEqual(sha(b),self.fixture['sha'][key])
            self.assertEqual(a['sha'],self.fixture['received'][key])
            v,links,formats,count=m.details(a['url'],b)
            self.assertEqual(links,[f['url']for f in a['documents']])
            self.assertEqual(formats,a['formats']);duplicates+=count
            for field in ('number','subject','published','start','end'):
                self.assertEqual(a[field],v.get(field))
            self.assertEqual(a['date'],v['adopted'])
            self.assertEqual(a['condition'],v.get('condition',''))
        self.assertEqual(duplicates,3)
    def test_heading_is_not_code(self):
        a,b=m.crosswalk([{'prefixes':['0001','0001000002'],'id':1},{'prefixes':['000100000','000100','0001000003'],'id':2}],{'0001000002','0001000001'})
        self.assertEqual(a,{'0001000002':[1,2],'0001000001':[2,1]})
        self.assertEqual(b,['0001000003'])
        with self.assertRaises(Refuse):m.crosswalk(self.rows,['123456789'])
    def test_all_prefixes_against_plain_scan(self):
        hits,missing=m.crosswalk(self.rows,self.items)
        actual={k:set(v)for k,v in hits.items()}
        wanted={}
        for r in self.rows:
            for p in set(r['prefixes']):
                for k in self.items:
                    if k.startswith(p):wanted.setdefault(k,set()).add(r['id'])
        self.assertEqual(actual,wanted)
        self.assertEqual((len(hits),sum(map(len,hits.values())),len(missing)),(2623,4239,17))
        self.assertEqual(sum(not x['prefixes']for x in self.rows[:257]),17)
        self.assertEqual(self.rows[62]['prefixes'],['0710900000'])
        self.assertIn('8517120000',missing)
        self.assertNotIn('8517130000', [k for k,a in hits.items() if any(self.rows[i-1]['prefixes']==['8517120000']for i in a)])
    def test_no_guesses_on_dates(self):
        s=lambda i,d:m.status(self.rows[i-1],d)
        self.assertEqual(s(1,'2026-12-27'),'unknown')
        self.assertEqual(s(94,'2026-12-27'),'cancelled')
        self.assertEqual(s(157,'2026-12-27'),'cancelled')
        self.assertEqual(s(202,'2026-12-27'),'conflict')
        self.assertEqual([s(255,'2026-12-'+i)for i in ['26','27','28']],['future','check','check'])
        self.assertEqual([s(256,'2027-01-0'+i)for i in ['1','2','3']],['future','check','check'])
        self.assertEqual([s(257,'2027-01-'+i)for i in ['09','10','11']],['future','check','check'])
        self.assertEqual(s(257,'2026-12-09'),'later')
        sample={**self.rows[254],'end':'2027-01-02'}
        self.assertEqual(m.status(sample,'2027-01-02'),'last')
        self.assertEqual(m.status(sample,'2027-01-03'),'ended')
        with self.assertRaises(Refuse):s(202,'2026-02-29')
    def test_disagreeing_date_unchanged(self):
        r=self.rows[201]
        self.assertEqual([r[k]for k in ('number','adopted','date','dateIssue')],['130','2022-09-13','2022-09-20',True])
        self.assertIn('20015',self.rows[8]['note'])
        self.assertEqual([(a['id'],a['number'])for a in self.rows if a['shortProof']],[(251,'106')])
    def test_chains(self):
        self.assertEqual(self.rows[14]['relations'],[258,23])
        self.assertEqual(self.rows[17]['relations'],[259])
        self.assertEqual(sum(len(x['relations'])for x in self.rows),51)
        self.assertEqual(sorted(x['number']for x in self.rows if x.get('extra')),['215','859'])
    def test_link_must_refer_to_act(self):
        self.invalid(202,'relations',[202])
        self.invalid(3,'relations',[111,111])
        self.invalid(7,'relations',[260])
        self.invalid(1,'url',self.rows[1]['url'])
        self.invalid(2,'listed',self.rows[0]['url'])
    def test_book_rejects_replaced_dates(self):
        self.invalid(2,'published','2027-01-12')
        self.invalid(202,'dateIssue',False)
        self.invalid(202,'adopted','2022-09-14')
        self.invalid(255,'end','2026-12-26')
        self.invalid(94,'cancelled',False)
    def test_pin(self):
        with tempfile.TemporaryDirectory()as out:
            file=P(out)/'doc.gz';z=copy.deepcopy(self.data);z['list'][14]['subject']+='*';put(file,z)
            with self.assertRaises(Refuse):m.load_index(self.db,file)
            put(file,self.lib[:-1])
            with self.assertRaises(Refuse):m.library(self.data,file)
    def test_wrong_document(self):
        self.invalid(5,'documents',[])
        self.invalid(1,'shortProof',True)
        self.invalid(1,'formats',['EXE'])
        self.invalid(1,'documents',[{**self.rows[0]['documents'][0],'text':''}])
        self.invalid(1,'prefixes',['1234567'])
        self.invalid(1,'prefixes',['312222'])
        self.invalid(1,'documents',[{**self.rows[0]['documents'][0],'url':'https://example.invalid/x.html'}])
    def test_raw_deletion(self):
        for v in (b'',b'{}',self.table[:1013],self.table+self.table):
            with self.assertRaises(Refuse):m.extract(v)
    def test_preserve_linebreaks(self):
        self.assertEqual(m.parts(html.fromstring('<p>0102<br> 0901 <br> 00\n12 </p>')),['0102','0901','00 12'])
        self.assertEqual(m.citation('Решение от 1 апреля 2001 года № 80'),('2001-04-01','80'))
        with self.assertRaises(Refuse):m.citation('20015 год № 40')
    def test_wrong_index_or_prefix(self):
        for fi in (0,1,2):
            t=dom(self.table)
            row=t.xpath('//tr')[1]
            row.xpath('td')[fi].text='99999.'
            with self.assertRaises(Refuse):m.extract(html.tostring(t,encoding='utf-8'))
    def test_address_barrier(self):
        url=self.rows[0]['url'];b=self.fixture['cards']['1'].encode()
        with self.assertRaises(Refuse):m.details(url,b.replace(b'/upload/',b'https://example.invalid/upload/'))
        with self.assertRaises(Refuse):m.details(url,b.replace(b'.html"',b'.txt"'))
        with self.assertRaises(Refuse):m.details('https://example.invalid/',b)
    def test_passive_text(self):
        p='Акт Комиссии по классификации '*20
        self.assertEqual(m.passive(('<html><body><p>'+p+'</p><p>Итог</p></body></html>').encode()),p.strip()+'\nИтог')
        for frag in ('<script></script>','<img>','<iframe></iframe>','<form></form>','<object></object>'):
            with self.assertRaises(Refuse):m.passive(('<html><body><p>'+p+'</p>'+frag+'</body></html>').encode())
    def test_report_and_inventory(self):
        self.assertEqual((len(self.lib),sum(i[3]for i in self.lib)),(240,466))
        self.assertEqual(sum(bool(x.get('text'))for a in self.rows for x in a['documents']),23)
        for key,value in ((0,'eec-acts/002.pdf'),(1,self.lib[2][1]),(2,189),(3,0),(4,['https://example.invalid/x.pdf']),(5,'ett'),(6,'9')):
            v=copy.deepcopy(self.lib);v[0][key]=value
            with self.assertRaises(Refuse):m.verify_library(v,self.data)
        with self.assertRaises(Refuse):m.verify_library(self.lib[:-1],self.data)
if __name__=='__main__':unittest.main()
