
"""Cross-check the classification bulletin without writing any codes or duties."""
import copy
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch
from libipro import core as c, commission as cm, unlisted as u,sitebadge as sb

BOOK=c.read(c.ROOT/'data/published-locks.json.gz')['acts']
CAT=c.read(cm.FILE)
ENTRY=BOOK[u.ID]
DATES=c.read(c.ROOT/'libipro/period-index.json')['acts']
PAPER=cm.DOC+'upload/iblock/93f/qj1c76hmbd20100l8oro42dd6i2tekha/Reshenie-Kollegii-_-164-ot-15-dekabrya-2026-g.pdf'
FACTS={'short':ENTRY['title'],'subject':ENTRY['name'],'number':'164','published':'2026-12-18',
       'adopted':'2026-12-15','start':'2027-01-17','kind':'Акты Евразийской экономической комиссии – Коллегия Евразийской экономической комиссии – Решения – 2026'}

class Fixture:
    custom=True
    content=b'fixture'
    status=200
    def __init__(self,**changes):
        self.url='https://docs.eaeunion.org/'
        self.size=len(self.content)
        self.sha=c.sha(self.content)
        self.__dict__.update(changes)
    def get(self,url,limit):
        return self
    def read(self):
        return self.content

class Links(TestCase):
    def test_gap_in_bulletin(self):
        self.assertEqual(len(CAT['list']),259)
        self.assertNotIn(ENTRY['url'],[a['url']for a in CAT['list']])
        self.assertIs(u.gap(BOOK,CAT),ENTRY)
        self.assertEqual(u.dated(ENTRY,FACTS,[PAPER],['DOCX']),PAPER)
    def test_prefix_has_two_suffixes(self):
        db=c.read(c.ROOT/'data/embedded.json.gz')
        self.assertEqual([k for k in db['items'] if k.startswith(u.PREFIX)],['8518220001','8518220009'])
        self.assertTrue('гражданских воздушных судов' in db['items']['8518220001']['name'])
        self.assertTrue(db['items']['8518220009']['name'].endswith('прочие'))
    def test_january_in_table(self):
        for k in ['11059','11089']:
            row=next(x for x in CAT['list']if x['url']==BOOK[k]['url'])
            self.assertEqual(DATES[k],['463/'+k,row['number'],row['date'],row['published'],row['start'],0])
        self.assertEqual(DATES[u.ID],['463/'+u.ID,'164',ENTRY['adopted'],ENTRY['published'],u.FIRST,0])
        self.assertEqual(c.shift(ENTRY['published'],30),u.FIRST)
    def test_no_tariff_assignment(self):
        src=sb.display_source().decode().split('function periodBox(code){',1)[1].split('function january(',1)[0]
        self.assertIn("timeLink('11121'",src)
        self.assertIn('8518 22 000',src)
        for k in ('localStorage','innerHTML','location=','fetch(','postMessage','.value=','sessionStorage','sendBeacon'):
            self.assertNotIn(k,src)
    def test_changed_catalog(self):
        t=copy.deepcopy(CAT)
        t['list'].append(dict(url=ENTRY['url']))
        with self.assertRaises(c.Refuse):u.gap(BOOK,t)
    def test_missing_entry(self):
        with self.assertRaises(c.Refuse):u.gap({k:v for k,v in BOOK.items()if k!=u.ID},CAT)
    def test_another_missing_entry(self):
        other=dict(ENTRY,url=cm.DOC+'documents/463/99999/')
        with self.assertRaises(c.Refuse):u.gap(dict(BOOK,other=other),CAT)
    def test_dropped_on_recheck(self):
        dummy=SimpleNamespace(date='2026-12-28',known={'acts':BOOK},law_start='2026-12-01')
        with self.assertRaises(c.Refuse):u.inspect(dummy,{})
    def test_not_yet_published(self):
        dummy=SimpleNamespace(date='2026-12-17',known={'acts':BOOK},law_start='2026-12-01')
        self.assertIsNone(u.inspect(dummy,{}))
    def test_wrong_pdf(self):
        job=SimpleNamespace(date='2026-12-18',known={'acts':BOOK},law_start='2026-12-01',client=Fixture())
        with patch.object(u,'obtain',side_effect=[b'card',b'%PDF-'+b' '*(u.SIZE-10)+b'%%EOF']), \
             patch.object(cm,'details',return_value=(FACTS,[PAPER],['DOCX'],0)):
            with self.assertRaises(c.Refuse):u.inspect(job,BOOK)
    def test_error_not_silenced(self):
        job=SimpleNamespace(date='2026-12-28',known={'acts':BOOK},law_start='2026-12-01',client=Fixture())
        with patch.object(u,'obtain',side_effect=TimeoutError()):
            with self.assertRaises(TimeoutError):u.inspect(job,BOOK)

def boundary(d,expect,wide):
    def case(self):
        flags=[]
        fake=b'%PDF-'+b' '*(u.SIZE-10)+b'%%EOF'
        job=SimpleNamespace(date=d,known={'acts':BOOK},law_start='2026-11-30'if wide else '2026-12-20',
                            client=Fixture(),alert=lambda k,*rest:flags.append(k))
        with patch.object(u,'obtain',side_effect=[b'card',fake])as get,patch.object(cm,'details',return_value=(FACTS,[PAPER],['DOCX'],0)),patch.object(u,'PDF',c.sha(fake)):
            self.assertEqual(u.inspect(job,BOOK if wide else {}),expect)
            self.assertEqual(flags,['unlisted-'+u.ID]if expect=='review'else[])
            self.assertEqual(get.call_count,2)
            self.assertEqual(get.call_args.args[1:],(PAPER,u.SIZE))
    return case
for i,d in enumerate(('2026-12-28','2026-12-31','2027-01-01','2027-01-16','2027-01-17','2027-01-18','2027-02-01')):
    for wide in (True,False):
        setattr(Links,'test_cutover_%02d_%s'%(i,wide),boundary(d,'review'if i>=4 else'pending',wide))

def reject_entry(k):
    def case(self):
        altered=dict(ENTRY);altered[k]=str(altered[k])+'!'
        with self.assertRaises(c.Refuse):u.gap(dict(BOOK,**{u.ID:altered}),CAT)
    return case
for k in ENTRY:setattr(Links,'test_wrong_index_'+k,reject_entry(k))

def reject_card(k):
    def case(self):
        fields=dict(FACTS);fields[k]=str(fields.get(k)or'')+'!'
        with self.assertRaises(c.Refuse):u.dated(ENTRY,fields,[PAPER],['DOCX'])
    return case
for k in (*FACTS,'end','condition'):setattr(Links,'test_wrong_card_'+k,reject_card(k))

def reject_url(link,other):
    def case(self):
        with self.assertRaises(c.Refuse):u.dated(ENTRY,FACTS,link,other)
    return case
for i,(links,other)in enumerate((([],['DOCX']),([PAPER,PAPER],['DOCX']),([PAPER.replace('.pdf','.htm')],['DOCX']),([PAPER],[]),([PAPER],['DOCX','ZIP']))):
    setattr(Links,'test_wrong_link_'+str(i),reject_url(links,other))

def reject_response(changes):
    def case(self):
        with self.assertRaises(c.Refuse):u.obtain(Fixture(**changes),cm.DOC,50)
    return case
for k,v in {'url':cm.DOC+'other','status':204,'size':10,'sha':'0'*64,'content':b'different'}.items():
    setattr(Links,'test_wrong_response_'+k,reject_response({k:v}))
