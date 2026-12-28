"""The public reading of the EEC tariff and the calculation release are different products."""
from copy import deepcopy
from tempfile import TemporaryDirectory
from unittest import TestCase
from libipro import printed as t
from libipro.core import P, ROOT, Refuse, compressed, raw, read, day, sha, digest
from libipro.ettcheck import INDEX
from libipro import dailylog as dl

KEY='8517130000'
START='2026-12-21T10:14:32+00:00'
TIME='2026-12-21T10:15:00+00:00'
AT='2026-12-21T10:15:01+00:00'
def source(db):
    return sorted([[INDEX,'a'*64,200,TIME]]+[
        [db['documents'][k]['url'],db['documents'][k]['sha256'],304,TIME]for k in t.DOCS])
def log(rows):
    return {'head':'c'*64,'day':dl.at_day(TIME),'steps':{'tariff':dict(state='ok',seen=len(rows),
            evidence=digest(rows),checked=TIME,count=13294)}}

class Reading(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db=read(ROOT/'data/embedded.json.gz')
        cls.rows=source(cls.db)
        cls.log=log(cls.rows)
        cls.data=t.columns(cls.db,cls.db,cls.log,cls.rows)
        cls.b=compressed(raw(cls.data))
        cls.card=t.facts(cls.b,cls.data,cls.log)
        cls.m=t.stamp('read',cls.card)
    def folder(self):
        box=TemporaryDirectory()
        self.addCleanup(box.cleanup)
        return P(box.name)
    def test_coverage(self):
        self.assertEqual(set(self.db['items']),set(self.data['rows']))
        self.assertEqual(98,len(self.data['docs']))
        self.assertEqual({'format','rows','docs'},set(self.data))
        self.assertEqual(self.db['items'][KEY]['rates'][0]['value'],self.data['rows'][KEY][1])
        self.assertEqual(t.check_pair(raw(self.m),self.b),self.m)
        self.assertLess(len(self.b),800000)
    def test_not_a_calculation(self):
        out=t.lookup(self.m,self.data,KEY)
        self.assertIsNone(out['declarationRate'])
        self.assertIsNone(out['total'])
        self.assertEqual(out['page'],self.db['items'][KEY]['page'])
        self.assertTrue(out['url'].endswith('#page='+str(out['page'])))
        self.assertEqual(out['status'],'read')
        for k in ['0000000000','0000000001']:
            self.assertIsNone(t.lookup(self.m,self.data,k))
        self.assertRaises(Refuse,t.lookup,self.m,self.data,KEY[1:])
        self.assertRaises(Refuse,t.lookup,self.m,self.data,int(KEY))
    def test_reject_empty_or_duplicate_material(self):
        for b in [self.b[1:],self.b[:-1],self.b+self.b,self.b+b'\0',b'',compressed(b'{"x":1,"x":1}'),compressed(b'{}')]:
            with self.subTest(size=len(b)):self.assertRaises(Refuse,t.decode_table,b)
        self.assertRaises(Refuse,t.check_pair,None,self.b)
        self.assertRaises(Refuse,t.check_pair,raw(self.m),None)
        self.assertIsNone(t.check_pair(None,None))
    def test_no_unregistered_column(self):
        for k,v in [('format','v3'),('issuer','private')]:
            self.assertRaises(Refuse,t.validate,{**self.data,k:v})
        for j,v in [(0,'<b>текст'),(0,'закупка@test.invalid'),(0,'A\u202eB'),(0,'a\nb'),(1,'-1%'),
                    (1,'101%'),(1,0),(1,'нет данных'),(2,0),(2,True),(2,'5'),(3,['0']),(3,['3','3']),(4,['x'])]:
            a=deepcopy(self.data['rows'][KEY]);a[j]=v
            with self.subTest(field=j,value=v):self.assertRaises(Refuse,t.row,KEY,a)
        self.assertRaises(Refuse,t.row,KEY,self.data['rows'][KEY]+[['recipient']])
    def test_source_scope(self):
        for val in ['https://invalid.example/ru.85_2022.pdf',INDEX+'../ru.85_2022.pdf',INDEX+'ru.85_2022.pdf?a=x',
                    INDEX+'ru.85_2022.pdf#name',INDEX+'ru.85_2022.pdf.html',INDEX+'ru.84_2022.pdf',
                    INDEX+'ru.2022/%2f..%2f/ru.85_2022.pdf',INDEX+'ru.85_2022_31.02.2026.pdf']:
            with self.subTest(name=val):
                self.assertRaises(Refuse,t.address,'gr85',val)
        self.assertRaises(Refuse,t.address,'ett',self.data['docs']['tn'][0])
        self.assertRaises(Refuse,t.address,'tn',self.data['docs']['ett'][0])
    def test_held_and_tampered_records(self):
        for name,v in [('observed','not a time'),('evidence','x'*64),('catalogue','e'*64),('sha256','f'*64),
                       ('rows',13293),('rawBytes',1),('bytes',len(self.b)+1),('applied',True)]:
            a=deepcopy(self.m);a['table'][name]=v
            with self.subTest(field=name):self.assertRaises(Refuse,t.check_pair,raw(a),self.b)
        self.assertRaises(Refuse,t.check_pair,raw({**self.m,'status':'published'}),self.b)
        self.assertRaises(Refuse,t.check_pair,raw({**self.m,'customer':'x'}),self.b)
    def test_sources_are_bound_by_the_receipt(self):
        changed=deepcopy(self.rows);changed[-1][1]='a'*64
        for rows in [changed,self.rows[1:]]:
            self.assertRaises(Refuse,t.columns,self.db,self.db,log(rows),rows)
        r=deepcopy(self.log);r['steps']['tariff']['state']='error'
        self.assertRaises(Refuse,t.columns,self.db,self.db,r,self.rows)
        r=deepcopy(self.log);r['steps']['tariff']['count']-=1
        self.assertRaises(Refuse,t.columns,self.db,self.db,r,self.rows)
    def test_new_table_must_not_overwrite_holds(self):
        for v in ['6%','20%','1 EUR за 1 кг']:
            z=deepcopy(self.data['rows'][KEY]);z[1]=v
            self.assertRaises(Refuse,t.movement,self.data['rows'][KEY],z)
        z=deepcopy(self.data['rows'][KEY]);z[1]='5%'
        t.movement(self.data['rows'][KEY],z)
        fewer=dict(list(self.data['rows'].items())[200:])
        self.assertRaises(Refuse,t.compare,self.data['rows'],fewer)
        self.assertRaises(Refuse,t.compare,fewer,self.data['rows'])
    def test_reference_move_and_return(self):
        s=self.folder();d=self.folder();d2=self.folder();d3=self.folder()
        t.save(s,self.log,self.data)
        m=t.stage(s,d,[],'update',self.log)
        self.assertEqual(m,self.m)
        self.assertEqual(t.local(d),m)
        t.validate_site(d,s,{'action':'update','at':AT,'printed':m},START,self.log,[])
        history=[{'printed':m}]
        a=deepcopy(self.log);a['steps']['tariff'].update(state='error',seen=0,count=0)
        n=t.stage(s,d2,history,'update',a)
        self.assertEqual(n['status'],'unavailable')
        self.assertEqual(n['table'],m['table'])
        self.assertEqual(t.local(d2),n)
        t.validate_site(d2,s,{'action':'update','at':AT,'printed':n},START,a,history)
        o=t.stage(s,d3,history,'rollback',None)
        self.assertEqual(o['status'],'retained')
        self.assertEqual((d/t.FILE).read_bytes(),(d3/t.FILE).read_bytes())
        self.assertEqual(t.local(d3),o)
        self.assertRaises(Refuse,t.validate_site,d3,s,{'action':'update','at':AT,'printed':o},START,self.log,history)
    def test_first_attempt_cannot_mint_reference(self):
        s=self.folder();d=self.folder()
        self.assertIsNone(t.stage(s,d,[],'redeploy',None))
        self.assertIsNone(t.stage(s,d,[],'update',self.log))
        self.assertIsNone(t.local(d))
        self.assertFalse((s/t.FILE).exists())
        self.assertRaises(Refuse,t.stage,s,d,[{'printed':self.m}],'redeploy',None)
    def test_conflicting_receipts(self):
        s=self.folder();d=self.folder()
        t.save(s,self.log,self.data)
        q=t.record_file(s,self.log)
        q.write_bytes(q.read_bytes()[:-1])
        self.assertRaises(Refuse,t.stage,s,d,[],'update',self.log)
        self.assertFalse((d/t.FILE).exists())
    def test_same_public_bytes_reused(self):
        s=self.folder();d=self.folder()
        t.save(s,self.log,self.data)
        m=t.stage(s,d,[],'update',self.log)
        old=(s/t.FILE).stat()
        n=t.stage(s,self.folder(),[{'printed':m}],'update',self.log)
        self.assertEqual(n,m)
        self.assertEqual((s/t.FILE).stat().st_mtime_ns,old.st_mtime_ns)
        (s/t.FILE).write_bytes(b'bad')
        self.assertRaises(Refuse,t.stage,s,self.folder(),[{'printed':m}],'update',self.log)

class Display(TestCase):
    def test_explicit_feature_and_total_budget(self):
        import gzip
        from libipro import sitebadge as sb
        basic=sb.display_source()
        expanded=sb.display_source(with_table=True)
        self.assertNotIn(b'.iprPtResult',basic)
        self.assertIn(b'.iprPtResult',expanded)
        self.assertEqual(expanded.count(b"validate('ett-table.json.gz?v='"),1)
        self.assertLess(len(expanded)-len(basic),14500)
        self.assertLess(len(gzip.compress(expanded,compresslevel=6))-len(gzip.compress(basic,compresslevel=6)),4800)
        self.assertLess(len(expanded),136000)
        self.assertLess(len(gzip.compress(expanded,compresslevel=6)),43300)
        source=(ROOT/'docs/index.html').read_bytes()
        start=source.index(sb.START)+8
        script=source[start:source.index(sb.STOP)]
        # Compare the same views with the original catalogue. The optional
        # controls must fit inside the space saved by interning PDF paths.
        self.assertLess(len(sb.local_index(script))+len(expanded),len(script)+len(basic)-13000)

    def test_search_is_local(self):
        src=(ROOT/'libipro/printed.js').read_text('utf8').lower()
        for token in ('fetch(','xhr','xmlhttprequest','sendbeacon','postmessage','localstorage','sessionstorage',
                      'indexeddb','cookie','innerhtml','outerhtml','document.write','new function','eval(',
                      'import(','script.src','iframe','post(','location.','data-f53','setitem('):
            self.assertNotIn(token,src)
        self.assertEqual(src.count('await validate('),2)
        self.assertIn("validate('ett-table.json.gz?v='+t.sha256",src)
        self.assertIn("validate('ett-table.json',receipt.printedmeta",src)
        self.assertIn('if(!live())return',src)

    def test_pdf_inventory_roundtrip(self):
        from libipro import sitebadge as sb
        src=(ROOT/'docs/index.html').read_bytes()
        first=src.split(sb.REF_START,1)[1].split(b'\n')[0]
        self.assertEqual(sha(first),sb.REF_HASH)
        before=b'left\n'+sb.REF_START+first+b'\nright'
        compact=sb.local_index(before)
        self.assertEqual(sb.local_index(compact,True),before)
        self.assertGreater(len(before)-len(compact),27000)
        self.assertNotIn(b'eval(',compact)
        self.assertNotIn(b'Function(',compact)
        for record,rev in ((before,False),(compact,True)):
            for bad in (record+record,record.replace(sb.REF_START,b'other'),record.replace(b'01.pdf',b'02.pdf',1),record[:-15]):
                with self.subTest(rev=rev,n=len(bad)):self.assertRaises(Refuse,sb.local_index,bad,rev)
