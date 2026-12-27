"""Coverage of FTS classification provenance. Includes references with an empty reason."""
from copy import deepcopy
from unittest import TestCase
from libipro.fts_links import locations, check_index
from libipro.sources import ft_index
from libipro.core import Refuse, ROOT, read, digest, sha

class SourceLineCoverage(TestCase):
    def setUp(self):
        code="0012345678"
        self.items={
            "2026-11":[(code,"Образец А","RU","",2),
                       (code,"Образец А","RU","ОПИ 1",3)],
            "2026-10":[(code,"Образец а","RU","ОПИ 2",4)],
            "2026-09":[("1012345678","Образец А","RU","ОПИ 6",8)]}
        self.bank=ft_index(self.items)
        self.bank["sources"]={m:{"sha":sha(m.encode())}for m in self.items}
        self.lines=locations(self.items,self.bank)
    def check_bad(self,table,key,value,*,reseal=True):
        b=deepcopy(self.bank);i=deepcopy(self.lines)
        dst=i if table=="index"else b
        for q in key[:-1]:dst=dst[q]
        dst[key[-1]]=value
        if reseal:
            i["binding"]=digest([b['rows'],i['months'],i['basis'],i['lines']])
        with self.assertRaises(Refuse):check_index(b,i)
    def test_all_months(self):
        self.assertEqual(self.lines["lines"],[[[0,2,0],[0,3,1],[1,4,2]],[[2,8,3]]])
        self.assertEqual(self.lines["basis"],["","ОПИ 1","ОПИ 2","ОПИ 6"])
        self.assertEqual(self.bank["conflicts"],1)
        self.assertEqual(locations(dict(reversed(list(self.items.items()))),self.bank),self.lines)
    def test_originals(self):
        book=read(ROOT/'data/fts.json.gz');all_rows=read(ROOT/'data/fts-lines.json.gz')
        check_index(book,all_rows)
        self.assertEqual(sum(len(r)for r in all_rows['lines']),sum(v['rows']for v in book['months'].values()))
        self.assertEqual([row[0] for row,lines in zip(book['rows'],all_rows['lines'])if len({ref[2]for ref in lines})>1],['2924190009','8428330000'])
        self.assertEqual(next(lines for row,lines in zip(book['rows'],all_rows['lines'])if row[0]=='2924190009'and row[3]==561)[1][:2],[0,563])
    def test_no_hide_missing_reason(self):
        self.check_bad('book',['rows',0,5],True)
        self.check_bad('book',['months','2026-11','missingBasis'],0)
        self.check_bad('index',['lines',0,0,2],1)
        self.check_bad('index',['lines',0,1,2],0)
    def test_broken_references(self):
        for v in (-1,0,1,2,True,3.5,100002,"3"):
            with self.subTest(value=v):self.check_bad('index',['lines',0,1,1],v)
        for v in (2,0,-1,False,3):
            with self.subTest(value=v):self.check_bad('index',['lines',0,2,0],v)
        for v in (-1,True,4,"1"):
            with self.subTest(value=v):self.check_bad('index',['lines',0,1,2],v)
    def test_tampered_count(self):
        for key in ('rows','codes','missingBasis'):
            self.check_bad('bank',['months','2026-09',key],5)
        self.check_bad('index',['lines',0],self.lines['lines'][0][1:])
        self.check_bad('index',['lines'],self.lines['lines'][:-1])
        self.check_bad('index',['lines',0],[])
        self.check_bad('index',['basis'],self.lines['basis']+['Нет в сборнике'])
        self.check_bad('index',['months'],self.lines['months'][::-1])
        self.check_bad('index',['months',0,1],'a'*64)
        self.check_bad('book',['rows',0,3],999)
        self.check_bad('book',['rows',0,4],'KZ')
        self.check_bad('book',['rows',0,2],'2026-09')
    def test_no_unbound_provenance(self):
        self.check_bad("index",["binding"],'0'*64,reseal=False)
        self.check_bad('index',['basis',2],'Другое основание',reseal=False)
        self.check_bad('index',['lines',0,1,1],92,reseal=False)
        self.check_bad('book',['rows',0,1],'Другая запись',reseal=False)
        self.check_bad('index',['format'],'fts-lines/2')
    def test_reject_unsafe_content(self):
        for v in ["=1+1","@строка","https://example.invalid","<тег>","+1","-1"," причина","a\nb","a  b","",None,"а"*1001]:
            with self.subTest(value=str(v)[:10]):self.check_bad("index",['basis',1],v)
    def test_source_row_reuse(self):
        source=deepcopy(self.items)
        k,word,country,reason,_=source['2026-09'][0]
        source['2026-09'].append((k,word,country,reason,8))
        with self.assertRaises(Refuse):locations(source,self.bank)
    def test_foreign_and_added_row(self):
        orig=self.items['2026-10'][0]
        for data in [(orig[0],orig[1],"BY","ОПИ 2",4),
                     (orig[0],"Другой текст","RU","ОПИ 2",4)]:
            source=deepcopy(self.items);source['2026-10'][0]=data
            with self.assertRaises(Refuse):locations(source,self.bank)

