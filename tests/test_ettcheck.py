"""Read-only tariff evidence must never upgrade a financial release."""
from unittest import TestCase
from copy import deepcopy
from tempfile import TemporaryDirectory
from libipro import ettcheck as et
from libipro.core import P,Refuse,digest,raw
from unittest.mock import patch

T='2026-12-28T12:01:28+00:00'
OLD='8544700000';NEW=['8544700001','8544700009']
def entry(page=123,rate='0%'):
    return dict(name='Кабель',page=page,notes=[],checks=[],rates=[dict(page=page,value=rate)])
def sources():
    return [[et.INDEX,'b'*64,200,T]]+[[et.INDEX+str(k)+'.pdf','a'*64,200,T]for k in range(98)]
def log(rows):
    return {'head':'e'*64,'day':'2026-12-28','steps':{'tariff':dict(state='review',seen=len(rows),
            evidence=digest(rows),checked=T,count=0)}}
class TariffWindow(TestCase):
    def setUp(self):
        self.files=sources();self.log=log(self.files)
        self.a={str(x):entry()for x in range(1000000000,1000000112)}
        self.a[OLD]=entry()
        self.b=deepcopy(self.a)
        self.b.pop(OLD)
        self.b.update({k:entry()for k in NEW})
        self.b['1000000000']=entry(124)
        self.b['1000000001']=entry(rate='2%')
        self.b['1000000002']['rates'][0]['start']='2026-12-28'
    def build(self):
        return et.measure(self.a,self.b,self.log,self.files)
    def test_counts(self):
        got=self.build()
        self.assertEqual((got['previous'],got['observed']),(113,114))
        self.assertEqual((got['new'],got['gone'],got['edited'],got['pages']),(2,1,2,1))
        self.assertEqual(got['added'],NEW);self.assertEqual(got['removed'],[OLD])
        self.assertEqual(got['changed'],['1000000001','1000000002'])
        self.assertIsNone(got['case150'])
        self.assertEqual(self.log['steps']['tariff']['count'],0)
        self.assertEqual(et.check(got,self.log),got)
    def test_schema_and_bounds(self):
        for key,value in {'observed':0,'observedx':4000,'previous':114,'pages':120,
                          'added':['5','9'],'removed':[True],'changed':['1000000002','1000000001'],
                          'evidence':'1'*64,'new':True,'listHash':'bad','case150':{'approval':True},
                          'applied':True}.items():
            with self.subTest(k=key),self.assertRaises(Refuse):
                et.check(dict(self.build(),**{key:value}),self.log)
    def test_moved_only_is_not_rate(self):
        self.b=deepcopy(self.a)
        self.b[OLD]=entry(125)
        report=self.build()
        self.assertEqual((report['pages'],report['edited']),(1,0))
        self.b[OLD]['name']='Конструкция'
        self.assertEqual(self.build()['edited'],1)
        self.b[OLD]=entry(125)
        self.b[OLD]['checks']=['1']
        self.assertEqual(self.build()['edited'],1)
    def test_missing_or_repeated_document(self):
        for change in ('short','duplicate','wrong directory','bad code','earlier'):
            rows=sources()
            if change=='short':rows.pop()
            if change=='duplicate':rows[-1]=rows[1]
            if change=='wrong directory':rows[0][0]=et.INDEX+'other'
            if change=='bad code':rows[0][2]=206
            if change=='earlier':rows[0][3]='2026-12-26T22:10:00+00:00'
            with self.subTest(change=change),self.assertRaises(Refuse):
                et.measure(self.a,self.b,log(rows),rows)
    def test_none_for_error(self):
        self.log['steps']['tariff']['state']='error'
        with self.assertRaises(Refuse):self.build()
    def test_all_or_summary(self):
        for k in self.b:self.b[k]=entry(rate='5%')
        v=self.build()
        self.assertGreater(v['edited'],100)
        self.assertEqual(v['changed'],[])
        self.assertEqual(v['added'],NEW)
        self.assertEqual(et.check(v,self.log),v)
    def test_log_cannot_lie(self):
        self.log['steps']['tariff'].update(state='ok',count=len(self.a))
        with self.assertRaises(Refuse):self.build()
        self.log['steps']['tariff']['count']=len(self.b)
        with self.assertRaises(Refuse):self.build()
        self.b=deepcopy(self.a)
        self.log['steps']['tariff']['count']=len(self.a)
        self.assertEqual(self.build()['new'],0)
    def test_foreign_or_future_receipt(self):
        with self.assertRaises(Refuse):et.measure(self.a,self.b,log(sources()[:-1]),self.files)
        self.files[0][0]='https://example.invalid/ett'
        with self.assertRaises(Refuse):et.measure(self.a,self.b,log(self.files),self.files)
    def test_single_source_proof(self):
        a=et.match150()
        self.assertEqual(a['pdf'],et.DOC_HASH)
        self.assertEqual(a['card'],et.CARD_HASH)
        self.assertEqual((a['published'],a['effective']),('2026-11-27','2026-12-27'))
        self.assertIsNone(a['at'])
        self.assertEqual(a['status'],'saved')
    def test_known_changes_are_exact(self):
        c=et.match150()
        base=dict(self.build(),previous=13294,observed=13295,edited=0,changed=[],pages=7,
                  listHash=et.CATALOG,case150=c)
        self.assertEqual(et.check(base,self.log),base)
        for k,v in [('gone',0),('added',[NEW[0],'8544700008']),('listHash','b'*64),
                    ('evidence','a'*64),('pages',0),('case150',None)]:
            with self.subTest(k=k),self.assertRaises(Refuse):
                et.check(dict(base,**{k:v}),self.log)
        for k,v in [('effective','2026-12-26'),('at',T),('status','verified'),('pdf','b'*64),('card','4'*64),('fee',0)]:
            with self.subTest(k=k),self.assertRaises(Refuse):
                et.check(dict(base,case150=dict(c,**{k:v})),self.log)
        with self.assertRaises(Refuse):et.check(base,dict(self.log,day='2026-12-26'))
    def test_recheck_failure_never_approves(self):
        with TemporaryDirectory()as path:
            with patch.object(et,'read150',side_effect=TimeoutError):
                self.assertEqual(et.observe150(P(path))['status'],'saved')
            with patch.object(et,'read150',side_effect=Refuse('Дата')):
                self.assertEqual(et.observe150(P(path))['status'],'disputed')
    def test_same_day_only(self):
        b=dict(self.build(),previous=13294,observed=13295,edited=0,changed=[],pages=7,
               listHash=et.CATALOG,case150=et.match150('verified',T))
        self.assertEqual(et.check(b,self.log),b)
        for bad in ('2026-11-28T12:01:28+00:00','2026-12-27T12:00:00+00:00','2026-12-29T12:00:00+00:00',None):
            with self.subTest(at=bad),self.assertRaises(Refuse):
                et.check(dict(b,case150=dict(b['case150'],at=bad)),self.log)

class ActReceipts(TestCase):
    """A public status cannot stand in for the local copies read by this run."""
    def setUp(self):
        from libipro import rulings
        self.temp=TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.home=P(self.temp.name)
        self.log=log(sources())
        self.root=self.home/'runs/act150/objects'
        self.root.mkdir(parents=True)
        self.known=et.match150('verified',T)
        urls=(rulings.api('2026-11-27','2026-11-27',1),et.CARD,et.DOCLINK)
        self.events=[]
        for j,u in enumerate(urls):
            b=b'synthetic receipt'+bytes([j])
            key=et.sha(b)
            (self.root/key).write_bytes(b)
            self.events.append(dict(url=u,sha=key,checkedAt=T,status=304 if j==1 else 200))
        self.rows=[[e[k]for k in ('url','sha','status','checkedAt')]for e in self.events]

    def test_offline_bytes_and_order(self):
        calls=[]
        def offline(client):
            calls.append([client.get(row[0]).sha for row in self.rows])
        with patch.object(et,'compare150',side_effect=offline):
            et.seal150(self.home,self.log,self.known,self.events)
            self.assertEqual(et.get150(self.home,self.log),self.known)
            self.assertEqual(calls,[[row[1] for row in self.rows]]*2)
            p=self.root/self.rows[2][1];p.write_bytes(b'damaged')
            with self.assertRaises(Refuse):et.get150(self.home,self.log)
        self.assertEqual(et.act_file(self.home,self.log).stat().st_mode&0o777,0o600)

    def test_raw_text_is_not_an_act(self):
        with self.assertRaises((Refuse,ValueError)):
            et.seal150(self.home,self.log,self.known,self.events)
        self.assertFalse(et.act_file(self.home,self.log).exists())

    def test_wrong_receipts(self):
        for rows in ([],self.rows[:-1],self.rows[::-1],self.rows[:1]*3,self.rows*2,{},None):
            with self.subTest(rows=type(rows).__name__), self.assertRaises(Refuse):
                et.receipts150(self.home,self.log,self.known,rows)
        for i in range(3):
            for j,v in ((0,et.INDEX),(1,'f'*64),(1,'../'),(2,302),(2,True),(3,T.replace('28T','27T')),
                        (3,T.replace(':28+',':29+')),(3,T.replace(':28+',':27+'))):
                rows=deepcopy(self.rows);rows[i][j]=v
                with self.subTest(i=i,j=j,value=v),self.assertRaises(Refuse):
                    et.receipts150(self.home,self.log,self.known,rows)

    def test_missing_journal(self):
        with self.assertRaises(Refuse):et.get150(self.home,self.log)
        with patch.object(et,'get',return_value={'case150':et.match150()}):
            with self.assertRaises(Refuse):et.validate(self.home,self.log,{'case150':self.known})

    def test_disposition_cannot_be_changed(self):
        a=et.match150()
        et.seal150(self.home,self.log,a,[])
        self.assertEqual(et.get150(self.home,self.log),a)
        with patch.object(et,'get',return_value={'case150':a}):
            for b in (None,{}, {'case150':self.known}, {'case150':et.match150('disputed')}):
                with self.subTest(b=b),self.assertRaises(Refuse):et.validate(self.home,self.log,b)
        with self.assertRaises(Refuse):et.seal150(self.home,self.log,et.match150('disputed'),[])
        with self.assertRaises(Refuse):et.receipts150(self.home,self.log,a,self.rows)
        with self.assertRaises(Refuse):et.get150(self.home,dict(self.log,head='d'*64))

    def test_runner_binding(self):
        et.seal150(self.home,self.log,et.match150('disputed'),[])
        f=et.act_file(self.home,self.log)
        orig=et.read(f)
        for changes in [dict(log='0'*64),dict(sources=self.rows),dict(approved=True),
                        dict(observed=self.known),dict(observed=et.match150('saved',T))]:
            et.put(f,dict(orig,**changes))
            with self.assertRaises(Refuse):et.get150(self.home,self.log)
