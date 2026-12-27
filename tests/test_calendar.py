"""New hyperlinks on the EEC list can appear well before an act takes effect."""
from libipro.core import *
from libipro import calendar_nt as n
from libipro.sources import non_tariff,URLS
from libipro.release import announce
import unittest, copy, gzip, dataclasses
def fixture(k):return gzip.decompress((ROOT/'tests/fixtures'/k).read_bytes())
class TestSchedule(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.book=read(ROOT/'data/announcements.json')
        cls.base=read(ROOT/'data/published-locks.json.gz')
        cls.cur=non_tariff(fixture('nt-new.html.gz'))
        cls.xml={p['id']:fixture('future-'+p['id']+'.html.gz')for p in cls.book['upcoming']}
        cls.day=max(p['seen'] for p in cls.book['upcoming'])
    def test_calendar(self):
        for p in self.book['upcoming']:
            self.assertEqual(n.card(self.xml[p['id']],p,self.base),p['from'])
    def test_before_seen(self):
        self.assertEqual(n.verified(shift(self.day,-1),self.base),{})
    def test_window(self):
        for p in self.book['upcoming']:
            for shift_d in (-7,-2,-1,0,1,13):
                date=shift(p['from'],shift_d)
                self.assertEqual(n.when(date,p),'pending'if shift_d<0 else'review')
    def test_repeated(self):
        with self.assertRaises(Refuse):n.verified(self.day,self.base,self.book|{'upcoming':self.book['upcoming']*2})
    def test_removed_baseline(self):
        a=copy.deepcopy(self.base);a['nt'].pop('2.7')
        with self.assertRaises(Refuse):n.verified(self.day,a,self.book)
    def test_dates(self):
        for r in self.book['upcoming']:
            a=self.xml[r['id']]
            for field in ('from','adopted','published'):
                on=r.get(field)or self.base['acts'][r['id']][field]
                date=ru(on).encode();self.assertIn(date,a)
                with self.assertRaises(Refuse):n.card(a.replace(date,b'01.01.2000'),r,self.base)
    def test_pdf(self):
        p=self.book['upcoming'][0]
        with self.assertRaises(Refuse):n.card(self.xml[p['id']],dict(p,act=self.book['upcoming'][1]['act']),self.base)
    def test_changed_text(self):
        p=self.book['upcoming'][0];q=copy.deepcopy(self.base)
        q['acts'][p['id']]['name']='Иной раздел'
        with self.assertRaises(Refuse):n.card(self.xml[p['id']],p,q)
    def test_numbers(self):
        a,b=self.book['upcoming']
        with self.assertRaises(Refuse):n.card(self.xml[a['id']],b,self.base)
    def proof(self):
        full=n.verified(self.day,self.base)
        checks={};series={}
        for k,r in full.items():
            a=self.base['acts'][r['id']]
            checks[r['act']]=r['pdfSHA'];checks[r['sectionURL']]=r['sectionSHA']
            checks[a['url']]=sha(self.xml[r['id']]);checks[self.base['sections'][k]['url']]=self.base['sections'][k]['sha']
            series[k]=n.proof(r,self.base,self.day,checks[a['url']])
        checks[URLS['nt']]=sha(fixture('nt-new.html.gz'))
        db={'asOf':self.day,'sourceIndex':{'alerts':{},'sources':{'restrictions':{'forthcoming':series,'digest':digest(self.cur),'index':checks[URLS['nt']]}}}}
        return db,checks
    def test_verified(self):
        db,checks=self.proof()
        self.assertEqual(list(sorted(n.validate(db,checks))),['2.12','2.7'])
    def test_missing_receipt(self):
        db,checks=self.proof()
        for u in checks:
            c=checks.copy();del c[u]
            with self.assertRaises(Refuse):n.validate(db,c)
    def test_other_section(self):
        db,checks=self.proof()
        t=copy.deepcopy(self.cur);t['2.16'].pop()
        db['sourceIndex']['sources']['restrictions']['digest']=digest(t)
        with self.assertRaises(Refuse):n.validate(db,checks)
    def test_doesnt_clear_expiry(self):
        db,checks=self.proof()
        db['asOf']=self.book['upcoming'][0]['from']
        with self.assertRaises(Refuse):n.validate(db,checks)
    def test_requires_card(self):
        db,checks=self.proof()
        db['sourceIndex']['sources']['restrictions']['forthcoming'].clear()
        with self.assertRaises(Refuse):n.validate(db,checks)
    def test_other_url(self):
        db,checks=self.proof()
        db['sourceIndex']['sources']['restrictions']['forthcoming']['2.12']['url']='https://example.invalid/'
        with self.assertRaises(Refuse):n.validate(db,checks)
    def test_notice(self):
        db,checks=self.proof()
        z=announce({'state':'published','date':self.day,'upcoming':n.brief(db)})
        self.assertIn('02.01.2027',z);self.assertIn('10.01.2027',z);self.assertIn('2.7',z)
    def test_legacy(self):
        self.assertEqual(n.brief({'sourceIndex':{'sources':'bundled'}}),[])
def generate(kind,bad):
    def trial(self):
        x=copy.deepcopy(self.book);x['upcoming'][0][kind]=bad
        with self.assertRaises((Refuse,ValueError)):n.verified(self.day,self.base,x)
    return trial
for key,bad in [('section','2.11'),('id','001'),('act','https://shop.invalid/'),('pdfSHA','2'*63),('oldRow','1'*64),('newRow','0'*64),('sectionURL','https://eec.eaeunion.org/no.pdf'),('from','2027-01-03'),('seen','2024-01-01')]:
    setattr(TestSchedule,'test_tamper_'+key,generate(key,bad))

