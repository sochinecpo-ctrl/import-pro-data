"""A missing card must never become an approval. Intact PDFs remain comparable."""
from unittest import TestCase
from copy import deepcopy
from libipro import federal as f, standby, observer, tax_watch as tw
from libipro.core import Refuse, sha, digest

DAY='2026-12-29'
STEPS={'tax':{'state':'error'},'documents':{'state':'error'}}
def law(no,when='2026-12-28',name='«О внесении изменений в статьи закона»',num=None):
    date='.'.join(when.split('-')[::-1])
    href=f.BASE+when.replace('-','/')+'/federalnyy-zakon-'+str(no)+'.html'
    return ('<section><a href="'+f.BASE+'download/'+str(num or no)+'/">PDF</a><div class="title">'
            '<a href="'+href+'">№ '+str(no)+' '+name+'</a></div><p class="data">'+date+'</p></section>').encode()

TOP=law(452)+law(450)+law(449,name='«О внесении изменений в статьи 333-36 и 333-37 части второй Налогового кодекса Российской Федерации»',num=6195)
OLD=law(448,when='2026-06-01')
KEY=next(k for k,v in tw.PINS.items() if v[3]=='449')

def pull(top=TOP,older=OLD,again=None,steps=STEPS,fail=False):
    requests=[]
    def get(url,t,n):
        requests.append(url)
        if url==f.BASE:return top if again is None else again
        if url==f.BASE+'2/':return older
        if url==f.BASE+'download/6195/'and fail:raise TimeoutError()
        if url in [f.BASE+'download/'+i+'/' for i in ('6195','5572')]:return b'%PDF-1.7\nTEST\n%%EOF'
        raise AssertionError('Адрес отсутствует в тестовом наборе')
    res=f.read(DAY,steps,top,get,lambda _:None,observer.failure)
    f.check(res,dict(day=DAY,steps=steps),sha(top),standby.FAULTS)
    return res,requests

class Partial(TestCase):
    def test_strict_default(self):
        again=iter((OLD,TOP))
        with self.assertRaisesRegex(Refuse,'Пропуск номера'):
            f.scan(TOP,'2026-07-01',DAY,lambda *a:next(again))
    def test_no_index_despite_file(self):
        obj,req=pull()
        self.assertIsNone(obj['index'])
        self.assertEqual(obj['fault'],'format')
        self.assertEqual(obj['subset']['series'],[['2026',449,452,[451]]])
        self.assertEqual(set(obj['prints']),{KEY})
        self.assertEqual(tw.gazette(KEY,obj),'same')
        self.assertEqual(tw.print_states(obj)[KEY],'different')
        self.assertEqual(req,[f.BASE+s for s in ['2/','','download/6195/','download/5572/']])
        self.assertIn('№ 451',f.summary(obj))
        self.assertEqual(f.counts(obj)['gaps'],['№ 451-ФЗ за 2026 год'])
        self.assertTrue(all(tw.gazette(k,obj)=='waiting' for k in tw.PINS if k!=KEY))
    def test_pdf_interrupted(self):
        obj,req=pull(fail=True)
        self.assertEqual(tw.print_states(obj)[KEY],'unread')
        self.assertEqual(req.count(f.BASE+'download/6195/'),2)
    def test_omitted_report_cannot_be_relabelled_complete(self):
        obj,_=pull()
        mutations=[lambda v:v.update(index=v.pop('subset'),fault=None),
                   lambda v:v.update(index=v['subset']),lambda v:v.update(fault=None),
                   lambda v:v.pop('subset'),lambda v:v.pop('prints'),lambda v:v.update(subset=None)]
        for key,bad in [('series',[]),('series',[['2026',449,452,[]]]),('series',[['2026',449,452,[449]]]),
                        ('series',[['2026',449,452,[450,451]]]),('series',[['2026',449,452,[False]]]),
                        ('series',[['2026',449,452,[451,451]]]),('series',[['2027',449,452,[451]]]),
                        ('total',4),('total',True),('unknown',True),('proof','2'*64),('source','1'*64)]:
            mutations.append(lambda v,k=key,b=bad:v['subset'].update({k:b}))
        for i,change in enumerate(mutations):
            row=deepcopy(obj)
            change(row)
            with self.subTest(i=i),self.assertRaises(Refuse):
                f.check(row,dict(day=DAY,steps=STEPS),sha(TOP),standby.FAULTS)
    def test_no_derived_index_for_inconsistent_input(self):
        for top,old,again in [(TOP,OLD,TOP+law(448)),(TOP,TOP,None),
                              (TOP+law(450),OLD,None),(TOP,law(441,'2026-06-01'),None),
                              (law(991)+TOP,OLD,None),(TOP.replace(b'6195/',b'450/'),OLD,None),
                              (TOP,law(448,'2026-12-30'),None)]:
            obj,req=pull(top,old,again)
            self.assertIsNone(obj['index'])
            self.assertNotIn('subset',obj)
            self.assertNotIn('prints',obj)
            self.assertNotIn(f.BASE+'download/6195/',req)
    def test_multiple_gaps_and_wrong_issue(self):
        obj,_=pull(law(455)+TOP)
        self.assertEqual(obj['subset']['series'],[['2026',449,455,[451,453,454]]])
        obj,req=pull(law(452)+law(450)+law(449,name='«Статьи части первой Налогового кодекса Российской Федерации»',num=6195))
        self.assertEqual(tw.gazette(KEY,obj),'different')
        self.assertNotIn(f.BASE+'download/6195/',req)
    def test_complete_after_gap(self):
        obj,_=pull(law(451)+TOP)
        self.assertIsNotNone(obj['index'])
        self.assertNotIn('subset',obj)
        self.assertNotIn('gaps',f.counts(obj))
        self.assertEqual(tw.gazette(KEY,obj),'same')
    def test_primary_wins(self):
        steps={s:{'state':'ok'}for s in STEPS}
        obj,req=pull(steps=steps)
        self.assertNotIn('subset',obj)
        self.assertEqual(req,[])
        self.assertNotIn('gaps',f.counts(obj))

class RepeatedCaption(TestCase):
    # Some index cards include the signing line again between label and title.
    text='«О внесении изменений в отдельные законодательные акты»'
    prefix='Федеральный закон от 28.12.2026 № 465-ФЗ '
    def read(self,prefix,who='465',suffix=None,stamp='2026-12-28',tail=''):
        from libipro import sources
        caption=prefix+(suffix if suffix is not None else self.text)
        res=law(465,stamp,caption,num=6211).decode().replace('>№ 465 ',f'>№ {who} ').replace('-465.html','-465'+tail+'.html')
        return f.cards(sources.dom(res.encode()))
    def test_repeated_form_and_short_form_produce_the_same_title(self):
        self.assertEqual(self.read(self.prefix),self.read(''))
        self.assertEqual(self.read(self.prefix,'465-ФЗ'),self.read(''))
    def test_second_number_cannot_disagree_even_with_fz(self):
        for first in ('465','465-ФЗ'):
            with self.assertRaises(Refuse):self.read(self.prefix.replace('465','464'),first)
    def test_second_date_cannot_disagree(self):
        for first in ('465','465-ФЗ'):
            with self.assertRaises(Refuse):self.read(self.prefix,first,stamp='2026-12-27')
    def test_caption_date_does_not_override_posted_date(self):
        with self.assertRaises(Refuse):self.read(self.prefix.replace('28.12','32.12'))
    def test_wrong_law_type_or_unfinished_caption(self):
        for first in ('465','465-ФЗ'):
            for pre,after in ((self.prefix.replace('ФЗ','ФКЗ'),None),(self.prefix,''),(self.prefix,'№ 123-ФЗ Текст'),
                              (self.prefix.replace('28.12.',''),None),(self.prefix,self.prefix+self.text)):
                with self.assertRaises(Refuse):self.read(pre,first,after)
    def test_outer_code_and_pdf_still_required(self):
        with self.assertRaises(Refuse):self.read(self.prefix.replace('465','463'),'463')
        from libipro import sources
        first=law(465,name=self.prefix+self.text,num=6211)
        with self.assertRaises(Refuse):f.cards(sources.dom(first.replace(b'download/',b'stale/')))
        with self.assertRaises(Refuse):f.cards(sources.dom(first+law(465)))
    def test_number_gap_is_still_fatal_for_index(self):
        first=law(465,name=self.prefix+self.text,num=6211)+law(463)
        more=iter([law(462,'2026-06-11'),first])
        with self.assertRaisesRegex(Refuse,'Пропуск номера'):
            f.scan(first,'2026-07-01',DAY,lambda *args:next(more))
