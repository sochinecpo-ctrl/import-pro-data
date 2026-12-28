"""Only date anchors and page pointers. No legal decisions are made here."""
from unittest import TestCase
from unittest.mock import patch
from libipro import core as c, sitebadge as sb
import collections,re

HERE=c.P(sb.__file__).parent
RAW=(HERE/'period-index.json').read_bytes()
DATES=c.decode(RAW)
def each(k):
    return c.read(c.ROOT/'data'/k)

class Notes(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index=each('embedded.json.gz')

    def test_no_rate_values(self):
        self.assertEqual(c.raw(DATES),sb.period_rows(RAW))
        for text in [b'%',b'EUR',b'RUB',b'script',b'://',b'0.']:
            self.assertNotIn(text,RAW)

    def test_current_edition(self):
        self.assertEqual(self.index['asOf'],'2026-12-21')
        self.assertIn(self.index['documents']['ett']['url'].encode(),sb.display_source())

    def test_exact_coverage(self):
        expected={}
        for key,item in self.index['items'].items():
            for row in item['rates'][1:]:
                if row['start'] and row['end']and row['start']<=self.index['asOf']<=row['end']:
                    self.assertNotIn(key,expected)
                    expected[key]=(row['note'],row['page'],row['start'],row['end'])
        actual={code:(num,p,lo,hi)for num,p,lo,hi,ids,keys in DATES['notes']for code in keys}
        self.assertEqual(expected,actual)
        self.assertEqual(len(actual),102)

    def test_lapse_on_cutover(self):
        keys={k for n,p,start,end,ids,keys in DATES['notes']if end=='2026-12-31'for k in keys}
        self.assertEqual(keys,{'3906909003','6302210000','2830100000','3912398500','8408209904'})
        self.assertTrue(all(k.encode()in sb.display_source()for k in keys))

    def test_note_118_separate_effect_and_application(self):
        n=next(n for n in DATES['notes']if n[0]=='118')
        self.assertEqual(n,['118',7,'2026-01-01','2026-12-31',['10626'],['8408209904']])
        self.assertEqual(DATES['acts']['10626'],['461/10626','39','2026-02-24','2026-04-17','2026-04-27',1])

    def test_three_different_starts(self):
        observed={(n,key)for n,p,start,end,ids,ks in DATES['notes']for key in ids if start<DATES['acts'][key][4]}
        self.assertEqual(observed,{('101','9920'),('118','10626'),('128','10777')})
        self.assertTrue(all(DATES['acts'][i][5]for _,i in observed))

    def test_companion_documents(self):
        for src in each('announcements.json')['upcoming']:
            self.assertEqual(DATES['acts'][src['id']][4],src['from'])
        for key,doc in [('11124',each('tyres271.json')),('11125',each('remedies271.json.gz')['decisions']['remedy11125'])]:
            self.assertEqual(doc['url'],'https://docs.eaeunion.org/documents/'+DATES['acts'][key][0]+'/')
            self.assertEqual(doc['fields']['start'],DATES['acts'][key][4])
        self.assertEqual(each('tyres271.json')['codes'],['4011201000','4011209000'])

    def test_missing_rate_links_only_fill_reader(self):
        self.assertEqual([n for n,_,_,_,_,_ in DATES['notes']if self.index['notes'][n]['docs']==['ett']],['101','118','128'])

    def test_no_duplicate_api(self):
        obj=sb.display_source()
        self.assertEqual(obj.count(b'const timeMap='),1)
        self.assertNotIn(b'/*PERIOD-INDEX*/',obj)
        self.assertNotIn(b'/*PUBLIC-READING-',obj)
        self.assertNotIn(b'</script',obj.lower())
        # Separate the dated, pinned rows from executable code and styles.
        rows=sb.reading_rows((HERE/'bulletins.json').read_bytes())
        self.assertEqual(obj.count(rows),1)
        self.assertLess(len(obj)-len(rows),90000)
        self.assertLess(len(obj),121000)

    def test_separate_readonly(self):
        for f in ('commodity_review.js','bulletins.js','panel_state.js','period_help.js'):
            data=(HERE/f).read_text(encoding='utf8')
            for bad in ['.innerHTML','outerHTML','localStorage','sessionStorage','indexedDB','fetch(','XMLHttpRequest','sendBeacon','postMessage','document.cookie','eval(','http://']:
                self.assertNotIn(bad,data)

    def test_unique_routes(self):
        data=(HERE/'commodity_review.js').read_text()
        codes=re.findall(r'\b[0-9]{10}\b',data)
        self.assertEqual(len(codes),41)
        self.assertEqual(len(set(codes)),len(codes))
        self.assertEqual(set(codes)-self.index['items'].keys(),set())
        self.assertFalse(set(codes)&{k for row in DATES['notes']for k in row[5]})

    def test_1813_page_2_inclusions_only(self):
        src=(HERE/'commodity_review.js').read_text()
        a=re.findall(r"\['1813',2,'([\d ]+)'",src)
        self.assertEqual(len(a),2)
        self.assertEqual(a[0].split(),['0201100001','0201202001','0201203001','0201205001','0201209001','0201300004'])
        self.assertEqual(a[1].split(),['0202100001','0202201001','0202203001','0202205001','0202209001','0202301004','0202305004','0202309004'])
        self.assertIn('Совпадения кода недостаточно.',src)

    def test_number_in_reading_list(self):
        ref=c.decode(sb.reading_rows((HERE/'bulletins.json').read_bytes()))
        index=collections.Counter(r[1] for r in ref)
        for num in ('1760','1773','1782','1786','1813'):self.assertEqual(index[num],1)
        self.assertEqual(len(index),len(ref))

    def test_edition_bound(self):
        script=(HERE/'commodity_review.js').read_text()
        self.assertIn(c.digest(self.index),script)
        self.assertIn("receipt.day>='2026-12-28'",script)

    def test_denies_page_without_pin(self):
        for v in (b'',None,RAW+b' ',RAW[:-2],b'{}',RAW.replace(b'10626',b'10625'),RAW.decode()):
            with self.assertRaises(ValueError):sb.period_rows(v)

def attach(name,fn):
    def test(self):
        x=c.decode(RAW);fn(x);body=c.raw(x)
        with patch.object(sb,'PERIOD_PIN',c.sha(body)):
            with self.assertRaises(ValueError):sb.period_rows(body)
    setattr(Notes,'test_period_reject_'+name,test)

for k,v in [('link','463/10027'),('site','https://example.test'),('short','/10026')]:
    attach(k,lambda x,v=v:x['acts']['10026'].__setitem__(0,v))
for label,i,v in [('num',1,'A'),('year',2,'2028-01-01'),('published',3,'2025-02-30'),('effect',4,'2024-02-29'),('qualifier',5,True)]:
    attach(label,lambda x,i=i,v=v:x['acts']['10026'].__setitem__(i,v))
for label,i,v in [('bad_note',0,'1'),('script',0,'</script>'),('bad_byte',0,'>'),('page',1,0),('page_float',1,1.0),
                   ('bad_start',2,'2027-12-01'),('bad_end',3,'2026-12-20'),('page_out',1,10),('empty',4,[]),
                   ('foreign',4,['99999']),('twice',4,['7873','7873']),('wrong_length',5,['12345678']),
                   ('bad_code',5,['0000A00000']),('duplicate',5,['3906909003','3906909003'])]:
    attach(label,lambda x,i=i,v=v:x['notes'][0].__setitem__(i,v))
attach('missing_id',lambda x:x['acts'].pop('11088'))
attach('missing_note',lambda x:x['notes'].pop())
attach('extra',lambda x:x.update(override=0))
attach('replaced',lambda x:x['notes'].__setitem__(0,x['notes'][1]))

class Compact(TestCase):
    def original(self):
        with patch.object(sb,'compact_source',lambda data:data):
            return sb.display_source()

    def test_compaction_only_indent(self):
        before=self.original()
        after=sb.display_source()
        self.assertLess(len(after),len(before))
        a,b,c=before.split(bytes([96]))
        x,y,z=after.split(bytes([96]))
        self.assertEqual(b,y)
        for pre,post in [(a,x),(c,z)]:
            self.assertEqual([ln.lstrip(b' \t') for ln in pre.split(b'\n')],post.split(b'\n'))
        self.assertEqual(sb.compact_source(after),after)

    def test_no_implicit_literal_rewrite(self):
        marker=bytes([96])
        s=self.original()
        for data in [s+marker, s+marker+b'\n  aaa'+marker, s+b'\\\n aa', s+b'\r',
                     s+b'\\\xe2\x80\xa9',s+b'\\\xe2\x80\xa8',
                     s.replace(b'handStyle.textContent=',b'other='),
                     s.replace(b'.iprHintMobile,',b'.other,'),
                     s.replace(b'.iprHintMobile,',b'.iprHintMobile,\x24{v}')]:
            with self.subTest(size=len(data)),self.assertRaises(c.Refuse):
                sb.compact_source(data)

    def test_jumps_are_local(self):
        src=(HERE/'quick_sources.js').read_text(encoding='utf8')
        self.assertEqual(src.count('http://www.w3.org/2000/svg'),2)
        service=src.replace('http://www.w3.org/2000/svg','')
        for t in ('http:', 'https:', 'fetch(', 'XMLHttpRequest', 'sendBeacon','postMessage',
                  '.cookie','storage', 'indexedDB', '.innerHTML', 'document.write', 'eval(',
                  '.open(', 'location.href', 'import('):
            self.assertNotIn(t.lower(),service.lower())
        for k in ['.iprReading','.iprJanuary','.iprPrimary']:
            self.assertIn(k,src)

    def test_replay_static_css(self):
        with patch.object(sb,'pack_css',lambda data:data):
            standard=sb.display_source()
        current=sb.display_source()
        self.assertLess(len(current),len(standard))
        for name,left,right,ch in sb.STYLE_BLOCKS:
            begin=b'\n'+name+b'.textContent='+left
            src=standard.split(begin,1)[1].split(right,1)[0]
            body=current.split(begin,1)[1]
            packed,tail=body.split(right,1)
            tail=tail.split(b'\n',1)[0]
            rows=re.findall(rb"\.replaceAll\('([^']+)','([^']+)'\)",tail)
            self.assertEqual(len(rows),len(ch))
            for token,word in rows:
                self.assertEqual(len(token),1)
                packed=packed.replace(token,word)
            self.assertEqual(packed,src)

    def test_unsafe_compression_or_missing_sheet(self):
        for i in (b'~',b'|',b'^',b'?'):
            with self.assertRaises(c.Refuse):
                sb.pack_css(b' handStyle.textContent='+bytes([96])+i+bytes([96])+b'\n document.head.append(handStyle)')
        with patch.object(sb,'compact_source',lambda data:data),patch.object(sb,'pack_css',lambda data:data):
            before=sb.display_source()
        for i in (b'~',b'|',b'^',b'?'):
            with self.assertRaises(c.Refuse):
                sb.pack_css(before.replace(b'.iprHintMobile,',i+b'.iprHintMobile,'))
        with self.assertRaises(c.Refuse):
            sb.pack_css(before+before)
