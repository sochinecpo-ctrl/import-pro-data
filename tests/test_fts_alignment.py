"""The comparison may describe a change but must not replace an absent primary workbook."""
from copy import deepcopy
from unittest import TestCase
from libipro import core as c, fts_alignment as f, supplement as sx, crosscheck as cc, pulse


class MatchRussianPractice(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base=sx.nsi_base()
        cls.at=cls.base['days'][-1]
        cls.book=c.read(c.ROOT/'data/fts.json.gz')
        cls.ref=cc.reference()
        cls.report={'day':cls.at,'steps':{'practice':{'state':'ok'}},'layers':{'practice':{'content':'a'*64}}}
        cls.stamp=cc.russian_practice(cls.base,cls.at,cls.book,cls.ref)
        cls.result=f.build(cls.base,cls.base,cls.report,cls.book,cls.ref,cls.stamp)

    def test_complete_full_text_month(self):
        r=self.result
        self.assertEqual([r[k] for k in ('same','eecOnly','ftsOnly','gaps','excluded')],[3848,0,0,57,0])
        self.assertEqual(r['exampleCodes'],[])
        self.assertNotIn('authority',r)
        self.assertNotIn('classification',self.report['steps'])
        self.assertIs(f.check(r,self.report,self.stamp),r)
        self.assertIsNone(f.build(self.base,self.base,self.report,self.book,self.ref,dict(self.stamp,month='2026-12')))

    def test_date_or_evidence_is_wrong(self):
        for log in (dict(self.report,day='2001-09-01'),dict(self.report,steps={'practice':{'state':'error'}}),
                    dict(self.report,layers={'practice':{'content':'b'*64}})):
            with self.assertRaises(c.Refuse):f.check(self.result,log,self.stamp)
        for key,value in [('edition','2026-01-01'),('same',True),('eecOnly',1),('ftsOnly',1),
                         ('pageSet','a'*63),('excluded',1),('gaps',56),('month','2026-12'),
                         ('affected',1),('exampleCodes',['<script>']),('authority',True)]:
            with self.subTest(field=key),self.assertRaises(c.Refuse):
                f.check(dict(self.result,**{key:value}),self.report,self.stamp)

    def test_full_description_or_reason_changed(self):
        i=next(i for i in self.base['editions'][self.at]['records'] if self.base['cases'][i][3]=='RU')
        code=self.base['cases'][i][1]
        for field in (0,1):
            ns=dict(self.base,cases=self.base['cases'].copy(),texts=self.base['texts'].copy())
            row=ns['cases'][i]=list(ns['cases'][i])
            text=list(ns['texts'][row[4]])
            text[field]+='.'
            row[4]=len(ns['texts'])
            ns['texts'].append(text)
            stat=cc.russian_practice(ns,self.at,self.book,self.ref)
            out=f.build(self.base,ns,self.report,self.book,self.ref,stat)
            self.assertEqual([out[k]for k in ('same','eecOnly','ftsOnly','affected')],[3847,1,1,1])
            self.assertEqual(out['exampleCodes'],[code])
            self.assertIn(code,f.describe(out))
            with self.assertRaises(c.Refuse):f.build(self.base,ns,self.report,self.book,self.ref,self.stamp)
            with self.assertRaises(c.Refuse):f.build(ns,ns,self.report,self.book,self.ref,stat)

    def test_quarantine_does_not_certify_current_month(self):
        ns=self.base.copy()
        ns['editions']=self.base['editions'].copy()
        view=ns['editions'][self.at]=self.base['editions'][self.at].copy()
        view['quarantine']=[['held','?','RU']]
        stat=cc.russian_practice(ns,self.at,self.book,self.ref)
        out=f.build(self.base,ns,self.report,self.book,self.ref,stat)
        self.assertEqual((out['same'],out['excluded'],stat['equal']),(3848,1,False))
        with self.assertRaises(c.Refuse):f.check(out,self.report,dict(stat,equal=True))

    def test_with_repetition_not_a_set(self):
        a,b=('0101000000','Товар A',''),('0102000000','Товар B','')
        r=f._delta([a,b,b],[b,a,a])
        self.assertEqual(r,dict(same=2,eecOnly=1,ftsOnly=1,affected=2,exampleCodes=[a[0],b[0]]))
        d=f._delta([(str(1000000000+i),'Товар A','')for i in range(29)],[])
        self.assertEqual((d['affected'],len(d['exampleCodes'])),(29,12))

    def test_wrong_archive_binding(self):
        src=c.read(c.ROOT/'data/fts-lines.json.gz')
        rows=f._rows(self.base,self.at)
        with self.assertRaises(c.Refuse):f._linked(rows[:-1],self.book,src)
        altered=deepcopy(self.ref)
        altered['books'][f.MONTH]['sha256']='1'*64
        with self.assertRaises(c.Refuse):f.build(self.base,self.base,self.report,self.book,altered,self.stamp)

    def test_technical_details_read_only(self):
        v={'ftsMatch':self.result,'portalFormats':{'tax':['html','json'],'gov':['html','html']}}
        self.assertIn('не подтверждает',pulse.extra_detail('classification',v))
        self.assertIn('HTML + JSON',pulse.extra_detail('tax',v))
        self.assertIn('HTML + HTML',pulse.extra_detail('gov',v))
        self.assertEqual(pulse.extra_detail('fx',v),'')
        self.assertEqual(pulse.extra_detail('classification',{}),'')
        self.assertEqual(pulse.extra_detail('tax',None),'')
