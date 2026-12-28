"""Offline checks for the first full scan after the two public hosts recover."""
from unittest import TestCase
from types import SimpleNamespace as Box
from libipro import sources as src, collect
from libipro.core import Refuse, sha

BASE='/storage/document/document_file/'
SEP,OCT,NOV,DEC='сентябрь','октябрь','ноябрь','декабрь'
ROOT='https://customs.gov.ru'+BASE

def month(name,yy='2026',ext='xls',file=None):
    if file is None:file=str(src.MONTHS.index(name)+1)+'-'+yy
    return '<a href="'+BASE+file+'.'+ext+'">Сборник предварительных решений за '+name+' '+yy+'</a>'
def months(*names):return ''.join(month(k)for k in names)
class ReadOnly:
    def __init__(self,*pages):
        self.pages=iter(pages);self.files=[];self.urls=[]
    def get(self,key):
        self.urls.append(key)
        p=next(self.pages)
        return Box(read=lambda:p.encode('utf-8'))
    def batch(self,urls):
        self.files=list(urls)
        return {key:key for key in self.files}
class Books(TestCase):
    def test_ignore_order(self):
        idx,_=src.refs_fts(ReadOnly(months(SEP,OCT,NOV,DEC)))
        self.assertEqual(list(idx),['2026-12','2026-11','2026-10'])
    def test_december_to_january(self):
        idx,_=src.refs_fts(ReadOnly(months(NOV,DEC)+month('январь','2027')))
        self.assertEqual(list(idx),['2027-01','2026-12','2026-11'])
    def test_repeated_identical_anchor(self):
        self.assertEqual(len(src.refs_fts(ReadOnly(months(NOV,NOV,OCT,SEP)))[0]),3)
    def reject(self,page,**kw):
        client=ReadOnly(page)
        self.assertRaises(Refuse,src.refs_fts,client,**kw)
        self.assertEqual(client.files,[])
    def test_mixed_hyperlinks_for_one_period(self):
        self.reject(months(NOV,OCT,SEP)+month(NOV,file='other'))
    def test_shared_file_under_two_months(self):
        self.reject(months(NOV,OCT)+month(SEP,file='11-2026'))
    def test_unsupported_new_month_never_ignored(self):
        self.reject(months(NOV,OCT,SEP)+month(DEC,ext='xlsx'))
    def test_gap(self):
        self.reject(months(DEC,NOV,SEP))
    def test_ambiguous_label(self):
        self.reject(months(NOV,OCT,SEP)+month(DEC,'20267'))
    def test_future_month(self):
        self.reject(months(NOV,OCT,SEP),asof='2026-10-14')
    def test_archive_cannot_go_back(self):
        self.reject(months(NOV,OCT,SEP),earliest='2026-12')
    def test_no_unrelated_files_outside_index(self):
        p=months(DEC,NOV,OCT)+month('январь','2025')
        self.assertEqual(list(src.refs_fts(ReadOnly(p),asof='2026-12-14',earliest='2026-11')[0]),['2026-12','2026-11','2026-10'])
    def test_unknown_path(self):
        self.reject(months(DEC,NOV,OCT).replace(BASE,'/documents/'))
    def test_zero_files(self):
        self.reject(months(DEC,NOV,OCT),n=0)

GOV='Постановление Правительства Российской Федерации от 02.10.2026 № '
TAX='Федеральный закон от 02.10.2026 № 100-ФЗ о внесении изменений в статью 11 Налогового кодекса Российской Федерации '
def law(i,title=GOV,prefix='000120261002'):
    return '<a class="documents-item-name" href="/document/'+prefix+str(i).zfill(4)+'">'+title+str(i)+'</a>'
def page(lo,hi,total,*rows):
    return '<html><p>Показаны на странице: с '+str(lo)+' по '+str(hi)+' из '+str(total)+'</p> '+' '.join(rows)+'</html>'
class Publications(TestCase):
    def read(self,*pages,what='gov'):
        return src.russian_publications(ReadOnly(*pages),'2026-10-01','2026-12-28',what)
    def reject(self,*pages,**kw):self.assertRaises(Refuse,self.read,*pages,**kw)
    def test_normal_page(self):
        self.assertEqual(len(self.read(page(1,1,1,law(1)))),1)
    def test_normal_tax(self):
        self.assertEqual(len(self.read(page(1,1,1,law(1,title=TAX)),what='tax')),1)
    def test_full_two_pages(self):
        self.assertEqual(len(self.read(page(1,2,3,law(1),law(3)),page(3,3,3,law(2)))),3)
    def test_moved_ending(self):
        self.reject(page(1,1,3,law(1)),page(2,2,2,law(2)))
    def test_moved_beginning(self):
        self.reject(page(1,1,2,law(1)),page(1,1,2,law(2)))
    def test_skipped_row(self):
        self.reject(page(1,2,2,law(1)),page(2,2,2,law(2)))
    def test_more_rows_than_shown(self):
        self.reject(page(1,1,2,law(1),law(2)))
    def test_last_page_beyond_total(self):
        self.reject(page(1,3,2,law(1),law(2)))
    def test_duplicate_document(self):
        self.reject(page(1,2,2,law(1),law(1)))
    def test_old_search(self):
        self.reject(page(1,1,1,law(1,prefix='000120210101')))
    def test_newer_than_requested(self):
        self.reject(page(1,1,1,law(1,prefix='000120261229')))
    def test_invalid_calendar_day(self):
        self.reject(page(1,1,1,law(1,prefix='000120261131')))
    def test_tax_instead_of_government(self):
        self.reject(page(1,1,1,law(1,title=TAX)))
    def test_government_instead_of_tax(self):
        self.reject(page(1,1,1,law(1)),what='tax')
    def test_ignored_search_term(self):
        self.reject(page(1,1,1,law(1,title='Федеральный закон о транспорте')),what='tax')
    def test_unknown_group(self):
        self.reject(page(1,1,1,law(1)),what='unknown')
    def test_removed_publication_stays_on_hold(self):
        self.assertRaises(Refuse,collect.Collector.domestic_titles,Box(
            date='2026-12-28',known={'rf':{'gov':{'0001202610020001':sha(b'A'),'0001202610020002':sha(b'B')}}}),
            {'gov':{'0001202610020001':'A'}})
    def test_previous_quarter_can_roll_out(self):
        collect.Collector.domestic_titles(Box(date='2027-04-30',
            known={'rf':{'gov':{'0001202610020001':sha(b'A'),'0001202704210002':sha(b'B')}}}),
            {'gov':{'0001202704210002':'B'}})
