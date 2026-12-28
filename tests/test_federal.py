"""Synthetic navigation and public archive checks. No live calls or non-public files."""
from __future__ import annotations
from unittest import TestCase
from libipro.core import *
from libipro import federal as f, sources, standby, observer
from copy import deepcopy

AT='2026-12-28'
FIRST='2026-07-01'
STEPS={'tax':{'state':'error'},'documents':{'state':'error'}}
def issued(num,stamp='2026-08-04',post=None,slug=None,pdf=None,title='«Название федерального закона»'):
    route=(post or stamp).replace('-','/')
    address=f.BASE+route+'/federalnyy-zakon-'+(slug or str(num))+'-fz.html'
    return (f'<section><a href="{f.BASE}download/{pdf or num}/">Приложение</a>'
            f'<div class="title"><a href="{address}"><p>№ {num}-ФЗ</p> {title}</a></div>'
            f'<p class="data">{ru(stamp)}</p></section>').encode()
def parse(blob):return f.cards(sources.dom(blob))
FRONT=issued(103)+issued(102)
LOWER=issued(101,'2026-06-29')
def scan(*bodies):
    rest=iter(bodies[1:])
    return f.scan(bodies[0],FIRST,AT,lambda *a:next(rest))
def read(data=FRONT,steps=STEPS,error=None,budget=155):
    visited=[]
    def hit(url,limit,n):
        visited.append(url)
        if error:raise error
        if url==f.BASE:return data
        if url==f.BASE+'2/':return LOWER
        if url==f.BASE+'download/5572/':return b'%PDF-1.4\nTEST\n%%EOF'
        raise AssertionError('Нет такого адреса')
    return f.read(AT,steps,data,hit,lambda _:None,observer.failure,budget=budget),visited

class Publication(TestCase):
    def test_uses_card_date(self):
        row=parse(issued(293,post='2026-08-05',slug='-293'))['2026-293']
        self.assertEqual(row[0],'2026-08-04')
        self.assertTrue(row[-1])
    def test_not_the_adjacent_card(self):
        self.assertRaises(Refuse,parse,issued(373,slug='374'))
    def test_publication_suffix_distinguishes_an_alias(self):
        blob=issued(391,slug='390').replace(b'-fz.html',b'-fz-2.html')
        self.assertTrue(parse(blob)['2026-391'][-1])
    def test_no_number_from_mismatched_year(self):
        self.assertRaises(Refuse,parse,issued(17,post='2025-08-04'))
    def test_russian_date_required(self):
        self.assertRaises(Refuse,parse,issued(100).replace(b'04.08.2026',b'31.11.2026'))
    def test_reject_ambiguous_source(self):
        self.assertRaises(Refuse,parse,issued(17).replace(b'www.pnp.ru/law/download',b'invalid.example/law/download'))
    def test_reject_two_dates(self):
        self.assertRaises(Refuse,parse,issued(6).replace(b'</section>',b'<p class="data">01.01.2026</p></section>'))
    def test_no_edition_without_boundary(self):
        self.assertRaises(Refuse,scan,FRONT,FRONT)
    def test_page_switch_halfway(self):
        self.assertRaises(Refuse,scan,FRONT,LOWER,issued(104)+issued(103))
    def test_gap_between_pages(self):
        self.assertRaises(Refuse,scan,FRONT,issued(100,'2026-06-29'),FRONT)
    def test_repeated_document_across_pages(self):
        self.assertRaises(Refuse,scan,FRONT,issued(101,'2026-06-29',pdf=102),FRONT)
    def test_bad_order(self):
        self.assertRaises(Refuse,scan,FRONT,issued(101,'2026-08-12')+issued(100,'2026-06-26'),FRONT)
    def test_same_day_numbers_need_not_be_in_order(self):
        head=issued(102)+issued(103)
        self.assertEqual(scan(head,LOWER,head)['total'],2)
    def test_date_outside_interval(self):
        self.assertRaises(Refuse,scan,issued(411,'2026-12-29'),issued(410,'2026-06-26'),issued(411,'2026-12-29'))
    def test_first_page_only(self):
        head=FRONT+LOWER
        a=scan(head,head)
        self.assertEqual((a['pages'],a['total']),(1,2))
    def test_skip_non_tax(self):
        self.assertFalse(scan(FRONT,LOWER,FRONT)['tax'])
    def test_new_act_not_preapproved(self):
        body=issued(103,title='«Изменения Налогового кодекса РФ»')+issued(102)
        z=scan(body,LOWER,body)
        self.assertEqual(len(z['tax']),1)
        self.assertEqual(f.counts({'index':z,'files':{}})['other'],1)
    def test_no_title_in_public_log(self):
        s=issued(103,title='«Изменение Налогового кодекса РФ»')+issued(102)
        self.assertNotIn('Изменение',text(scan(s,LOWER,s)))
    def test_source_quotes(self):
        self.assertEqual(f.shape('«Внести  изменения»'),f.shape('"Внести изменения"'))

class Recovery(TestCase):
    def setUp(self):
        self.info,self.urls=read()
        self.log=dict(day=AT,steps=deepcopy(STEPS))
    def verify(self):
        f.check(self.info,self.log,sha(FRONT),standby.FAULTS)
    def reject(self):
        self.assertRaises(Refuse,self.verify)
    def test_pins_with_official_publication(self):
        locks=readfile('data/published-locks.json.gz')['rf']['tax']
        anchors={k:v for k,v in f.ANCHORS.items() if v[2]}
        self.assertEqual(set(anchors),set(locks))
        raw=gzip.decompress((ROOT/'tests/fixtures/publication-0.html.gz').read_bytes())
        doc=sources.dom(raw)
        for el in doc.xpath('//a[contains(@class,"documents-item-name")]'):
            k=el.get('href').split('/')[-1]
            label=sources.label(el)
            self.assertEqual(sha(label.encode()),locks[k])
            num,date,title,*_=anchors[k]
            lead='Федеральный закон от '+ru(date)+' № '+num+'-ФЗ '
            self.assertTrue(label.startswith(lead))
            self.assertEqual(sha(f.shape(label[len(lead):]).encode()),title)
        self.assertEqual(digest(f.ANCHORS),f.PIN)
    def test_no_extra_calls_if_primary_is_available(self):
        good=deepcopy(STEPS)
        for row in good.values():row['state']='ok'
        info,visits=read(steps=good)
        self.assertFalse(visits)
        f.check(info,dict(steps=good),None,standby.FAULTS)
        self.assertFalse(f.summary(info))
    def test_direct_pdf_even_if_page_unavailable(self):
        info,visits=read(data=None)
        self.assertEqual(visits,[f.BASE+'download/5572/'])
        self.assertEqual(info['fault'],'other')
        self.assertEqual(f.counts(info)['different'],1)
    def test_changed_pdf_no_credit(self):
        self.verify()
        self.assertEqual(f.counts(self.info)['pages'],0)
        self.assertEqual(f.counts(self.info)['different'],1)
    def test_timeout_no_credit(self):
        d,_=read(error=TimeoutError('private'))
        self.assertEqual(f.counts(d)['noData'],1)
        self.assertEqual(d['fault'],'timeout')
        self.assertNotIn('private',text(d))
    def test_hard_time_limit(self):
        d,visits=read(budget=1)
        self.assertFalse(visits)
        self.assertEqual(d['files'][f.LAW_425]['fault'],'budget')
    def test_all_archive_matches_explained(self):
        idx=self.info['index']
        idx.update(total=193,oldest='2026-07-04',newest='2026-12-16',pages=10,
                   tax=[[v[1],v[0],v[2],v[3]]for v in f.ANCHORS.values()if v[2]])
        self.info['files']={k:{'sha256':v[4],'fault':None}for k,v in f.ANCHORS.items()}
        self.verify()
        self.assertEqual(f.counts(self.info),dict(same=10,different=0,pdf=10,noData=0,pages=709,titles=9,known=9,other=0))
        self.info['index']['tax'][0][2]='f'*64
        self.reject()
    def test_wrong_period(self):
        self.info['index']['start']='2026-01-01'
        self.reject()
    def test_wrong_first_page(self):
        self.info['index']['source']='e'*64
        self.reject()
    def test_changed_count(self):
        self.info['index']['total']=0
        self.reject()
    def test_other_website(self):
        self.info['unsafe']='not allowed'
        self.reject()
    def test_footnote_lost(self):
        self.info['files']={}
        self.reject()
    def test_no_count_for_missing_document(self):
        self.info['files'][f.LAW_425]['fault']='budget'
        self.reject()
    def test_double_reporting(self):
        self.log['steps']['tax']['state']='ok'
        self.reject()
    def test_bad_hash_length(self):
        self.info['files'][f.LAW_425]['sha256']='e'*63
        self.reject()
    def test_primary_cannot_be_issued_as_backup(self):
        self.log['steps']['documents']['state']='ok'
        self.reject()

from libipro.core import read as _read
def readfile(path):return _read(ROOT/path)
