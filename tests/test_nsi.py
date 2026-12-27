"""Tests against authentic public rows. None of the auxiliary records can sign or extend a live tariff."""
import unittest as u, copy, tempfile
from libipro.nsi import *
from tools.reference import resource,PIN
from libipro.core import compressed
HERE=ROOT/'tests/fixtures/nsi.json.gz'
DAY='2026-12-27'
ORIG=read(HERE)

def at(n):return copy.deepcopy(ORIG[n]['elements'])
def expect(n,records=None,g=None):
    return glossary(n,records if records is not None else at(n),g if g is not None else at(n+'g')if n+'g'in ORIG else [],countries(at('2021')))

class Source(u.TestCase):
    def test_api(self):
        self.assertEqual(endpoint('1999',DAY,'elements',500),API+'1999/elements?offset=500&limit=500&dateActual=2026-12-27')
        self.assertEqual(endpoint('2010',DAY,'groups'),API+'2010/groups?offset=0&limit=500&dateActual=2026-12-27')
    def test_non_table(self):
        for args in [('..',DAY),('1999',DAY,'other'),('2016',DAY,'groups'),('1999',DAY,'elements',1),('1999',DAY,'elements',-500),('1999',DAY,'elements',True),('1999','2026-11-31')]:
            with self.subTest(args=args), self.assertRaises(Refuse):endpoint(*args)
    def test_counts(self):
        for n in ('2010','2009','2016','2021','2063'):
            rows=checked_page(ORIG[n],n,DAY,0,'elements')
            self.assertEqual(len(rows),EXPECTED[n])
            self.assertEqual(len(expect(n)),EXPECTED[n])
    def test_no_records(self):
        blob={**ORIG['2010'],'elements':[]}
        with self.assertRaises(Refuse):checked_page(blob,'2010',DAY,0,'elements')
    def test_duplicated_identifier(self):
        blob=copy.deepcopy(ORIG['2010']);blob['elements'][-1]=blob['elements'][0]
        with self.assertRaises(Refuse):checked_page(blob,'2010',DAY,0,'elements')
    def test_record_date(self):
        for key,v in [('dateTimeFrom','2026-12-28T00:00:00.000Z'),('dateTimeTo','2026-12-26T23:59:59Z'),('dateTimeUpdated','2026-12-27')]:
            blob=copy.deepcopy(ORIG['2010']);blob['elements'][7][key]=v
            with self.subTest(k=key),self.assertRaises(Refuse):checked_page(blob,'2010',DAY,0,'elements')
    def test_shifted(self):
        blob=copy.deepcopy(ORIG['2010'])
        with self.assertRaises(Refuse):checked_page(blob,'2009',DAY,0,'elements')
        with self.assertRaises(Refuse):checked_page(blob,'2010',DAY,500,'elements')
    def test_document_codes(self):
        codes={row[0]:row[1].casefold() for row in expect('2009')}
        self.assertIn('графич',codes['09023'])
        self.assertIn('происхожден',codes['06014'])
        self.assertNotEqual(codes['09023'],codes['06014'])
    def test_leading_zero(self):
        coords=at('2009')
        self.assertTrue(coords[0]['data']['Code'].startswith('0'))
        coords[0]['data']['Code']=coords[0]['data']['Code'][1:]
        with self.assertRaises(Refuse):expect('2009',coords)
    def test_groups_and_masks(self):
        g=expect('2010')
        self.assertEqual(len(g),251)
        self.assertEqual(len({t[0]for t in g}),186)
        self.assertEqual(sum('Х'in t[0]for t in g),16)
        self.assertEqual(sum(not t[4]for t in g),23)
        self.assertEqual(sum('RU'in t[4]for t in g),98)
        self.assertEqual(len(g),len({r[5]for r in g}))
    def test_group_not_a_wildcard(self):
        x=at('2010')
        pos=next(t for t in x if 'Х'in t['data']['Code'])
        for bad in ['15X0','15ХХ','1?50','150','0012 ']:
            pos['data']['Code']=bad
            with self.assertRaises(Refuse):expect('2010',x)
    def test_two_different_payments(self):
        common={v[0]:v[1].casefold()for v in expect('2010')if not v[4]}
        self.assertIn('ввозн',common['2010'])
        self.assertIn('антидемп',common['2050'])
    def test_missing_group(self):
        with self.assertRaises(Refuse):expect('2010',g=[])
    def test_wrong_parent(self):
        x=at('2009');x[0]['data']['ElementCode']['name']='0.'
        with self.assertRaises(Refuse):expect('2009',x)
    def test_cycle(self):
        x=at('2010');q=at('2010g')
        parent=next(t for t in q if t['id']==x[0]['parentId'])
        parent['parentId']=parent['id'];parent['data']['ParentCode']=x[0]['data']['ElementCode']
        with self.assertRaises(Refuse):expect('2010',x,q)
    def test_non_country(self):
        x=at('2063');x[0]['data']['Typeuse']=['AA']
        with self.assertRaises(Refuse):expect('2063',x)
    def test_units(self):
        x=at('2016');x[0]['data']['Code']=x[1]['data']['Code']
        with self.assertRaises(Refuse):expect('2016',x)
    def test_odd_alias(self):
        with self.assertRaises(Refuse):checked_aliases([['RU','Китай','РОССИЯ'],['CN','Китай','КИТАЙ']],{'2021':expect('2021')})
        with self.assertRaises(Refuse):checked_aliases([['RU','Россия','КИТАЙ']],{'2021':expect('2021')})
    def test_nfc(self):
        self.assertEqual(clean(' 5\u00a0 кг\n\t  '),'5 кг')
        self.assertEqual(clean(None,True),'')
        with self.assertRaises(Refuse):clean(' \t ')
        with self.assertRaises(Refuse):clean('123\x01')
    def test_incomplete_receipt(self):
        with tempfile.TemporaryDirectory()as root:
            data=raw(ORIG['2016']);base=P(root)/DAY/'2016';base.mkdir(parents=True)
            file=base/'0.json';file.write_bytes(data);url=endpoint('2016',DAY)
            q={'source':url,'size':len(data),'sha':sha(data),'at':'2026-12-27T09:00:00+03:00'}
            log=base/'0.json.log';log.write_bytes(raw(q))
            receipt=base/'evidence.json';ticket={'asof':DAY,'table':'2016','distinct':26,'rows':26,'urls':[q]}
            receipt.write_bytes(raw(ticket));meta=[]
            self.assertEqual(len(blocks(root,DAY,'2016',meta)),26)
            self.assertEqual(len(meta),1)
            for k,v in [('distinct',25),('rows',27),('table','2021'),('asof','2026-12-24'),('urls',[])]:
                receipt.write_bytes(raw(dict(ticket,**{k:v})))
                with self.subTest(k=k),self.assertRaises(Refuse):blocks(root,DAY,'2016',[])
            receipt.write_bytes(raw(ticket))
            for k,v in [('source',url+'1'),('size',len(data)-1),('sha','a'*64),('at',DAY)]:
                log.write_bytes(raw(dict(q,**{k:v})))
                with self.subTest(k=k),self.assertRaises(Refuse):blocks(root,DAY,'2016',[])
class Bundle(u.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record=ROOT/'data/nsi272.json.gz';cls.ref=read(cls.record)
        cls.ship=read(ROOT/'data/embedded.json.gz')
    def test_pin(self):
        self.assertEqual(digest(self.ref),PIN)
        self.assertEqual(resource(self.record.read_bytes(),self.ship),len(raw(self.ref)))
    def test_bad_content(self):
        body=gzip.decompress(self.record.read_bytes());mark=b'"2026-12-27"'
        self.assertIn(mark,body)
        self.assertRaises(Refuse,resource,gzip.compress(body.replace(mark,b'"2026-12-28"',1),compresslevel=1,mtime=0),self.ship)
    def test_other_date(self):
        with self.assertRaises(Refuse):resource(self.record.read_bytes(),dict(self.ship,asOf='2026-12-28'))
    def test_no_automatic_editing(self):
        for at,rev in self.ref['editions'].items():
            q=rev['quarantine']
            self.assertEqual(Counter(x[3]for x in q),{'missing':52,'length':13})
            idx={self.ref['cases'][j][0]for j in rev['records']}
            self.assertFalse(idx&{x[0]for x in q})
            self.assertTrue(all(re.sub(r'\s','',x[1])not in self.ship['items']for x in q))
    def test_origin_codes(self):
        self.assertEqual(set(self.ref['scope']),{'2026-12-21','2026-12-27'})
        for at,amount,codes,ru in [('2026-12-21',13106,2263,3778),('2026-12-27',13203,2266,3848)]:
            v=self.ref['scope'][at]
            self.assertEqual([v['records'],v['count'],v['scope']['RU'],v['without']],[amount,codes,ru,57])
    def test_all_new_identifiers_recorded(self):
        cases=self.ref['cases'];pool=self.ref['texts'];ds=self.ref['editions']
        self.assertEqual(len(cases),19983)
        self.assertEqual(len(pool),13156)
        self.assertEqual(set(range(len(cases))),set(j for rev in ds.values()for j in rev['records']))
        self.assertEqual(set(range(len(pool))),set(r[4] for r in cases))
        self.assertTrue(all(x[1]in self.ship['items'] for x in cases))
    def test_ambiguous(self):
        for rev in self.ref['editions'].values():
            self.assertEqual({tuple(v)for v in rev['conflicts'].values()},{('7308905900','7604299000')})
if __name__=='__main__':u.main()

