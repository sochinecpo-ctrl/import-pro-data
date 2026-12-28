"""Check national aggregate dates separately from the overall EAEU publication marker."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import UUID
import unittest
from libipro import core, nsi, registry_rows as rr

D = '2026-12-28'
M = '2026-12-22'
Z = 'T12:00:00.000Z'
END = '2099-12-31'


def example():
    codes = sorted(nsi.LANG)
    countries, rows, entries, pending = [], [], [], []
    for ix, k in enumerate(codes, 1):
        cid = str(UUID(int=ix))
        countries.append(dict(id=cid, data=dict(Code=k, Name=nsi.LANG[k])))
        for i in range(3 if k == 'RU' else 1):
            dropped = i == 2
            stamp = M if i == 0 else '2026-04-22'
            uid = str(UUID(int=ix * 100 + i))
            code = '0101 21 000 0' if not dropped else '0101'
            ref = dict(type='2021', name=nsi.LANG[k], id=cid)
            rows.append(dict(id=uid, dateTimeFrom=stamp + Z, dateTimeUpdated=stamp + Z, dateTimeTo=END + Z,
                             data=dict(Description='Пример изделия', CodeTNVED=code, Country=ref)))
            if dropped:
                pending.append([uid, code, k, 'length'])
            else:
                entries.append([uid, '0101210000', code, k, 0, stamp, END])
    scope = {k: 1 + (k == 'RU') for k in codes}
    dataset = dict(cases=entries, texts=[['Пример изделия', '']], scope={D: dict(scope=scope)},
                   editions={D: dict(quarantine=pending, records=list(range(len(entries))))})
    return rows, countries, dataset


def data():
    rows, places, book = example()
    return rr.summarize(rows, nsi.countries(places), book, D)


def sample():
    return dict(day=D, steps=dict(practice=dict(count=6)))


class Summary(unittest.TestCase):
    def test_different_ages(self):
        result = rr.validate(data(), sample(), M, 1)
        self.assertEqual(result['RU'], dict(matched=2, held=1, codes=1, oldest='2026-04-22', newest=M))
        self.assertEqual(result['AM']['oldest'], M)
        self.assertEqual(result['KG']['newest'], M)

    def test_country_missing(self):
        q = data()
        del q['AM']
        with self.assertRaises(core.Refuse):
            rr.validate(q, sample(), M, 1)

    def test_different_period(self):
        q = sample()
        q['day'] = '2026-12-20'
        with self.assertRaises(core.Refuse):
            rr.validate(data(), q, M, 1)

    def test_missing_match(self):
        q = sample()
        q['steps']['practice']['count'] += 1
        with self.assertRaises(core.Refuse):
            rr.validate(data(), q, M, 1)

    def test_empty_final_page(self):
        q = data()
        q['KZ']['held'] += 493
        with self.assertRaises(core.Refuse):
            rr.validate(q, sample(), M, 1)
        self.assertEqual(rr.validate(q, sample(), M, 2), q)
        q['KZ']['held'] -= 1
        with self.assertRaises(core.Refuse):
            rr.validate(q, sample(), M, 2)
        self.assertEqual(rr.validate(q, sample(), M, 1), q)

    def test_old_file_or_no_comparison(self):
        self.assertIsNone(rr.check_comparison(None, None))
        self.assertIsNone(rr.check_comparison(dict(updated=M), {}))
        self.assertIsNone(rr.check_comparison(dict(countries=data()), None))

    def test_external_tallies(self):
        reference = dict(rows=2, codes=1, held=1)
        clock = dict(countries=data())
        rr.check_comparison(clock, reference)
        for key in reference:
            with self.subTest(k=key), self.assertRaises(core.Refuse):
                rr.check_comparison(clock, dict(reference, **{key: reference[key]+1}))

    def test_unrelated_key(self):
        q = data()
        q['BY']['rate'] = 0
        with self.assertRaises(core.Refuse):
            rr.validate(q, sample(), M, 1)

    def test_association(self):
        rows, names, book = example()
        def altered(case):
            r = deepcopy(rows)
            b = deepcopy(book)
            c = b['cases'][0]
            e = b['editions'][D]
            if case == 'missing': r.pop()
            if case == 'replay': r.append(r[0])
            if case == 'book position': e['records'].append(0)
            if case == 'wrong code': c[1] = '0000000000'
            if case == 'different country': c[3] = 'KZ'
            if case == 'alt text': r[1]['data']['Description'] = 'Совсем другая модель'
            if case == 'basis': r[1]['data']['Justification'] = 'Основание'
            if case == 'hold': e['quarantine'][0][1] = '9999'
            if case == 'hold reason': e['quarantine'][0][-1] = 'accept'
            if case == 'overlap': e['quarantine'][0][0] = c[0]
            if case == 'period': c[5] = '2026-01-01'
            if case == 'future': r[1]['dateTimeUpdated'] = '2027-02-10' + Z
            if case == 'new version': r[-1]['dateTimeFrom'] = '2026-11-01' + Z; r[0]['id'] = r[-1]['id']
            if case == 'wrong segment': b['scope'][D]['scope']['RU'] = 1
            return rr.summarize(r, nsi.countries(names), b, D)
        for kind in ['missing', 'replay', 'book position', 'wrong code', 'different country', 'alt text',
                     'basis', 'hold', 'hold reason', 'overlap', 'period', 'future', 'new version', 'wrong segment']:
            with self.subTest(kind=kind), self.assertRaises(core.Refuse):
                altered(kind)

    def setUp(self):
        t = TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.path = Path(t.name)
        self.receipts = []
        rows, names, _ = example()
        samples = [('1999',rows), ('2021',[dict(c,dateTimeFrom=M+Z,dateTimeTo=END+Z,dateTimeUpdated=M+Z) for c in names])]
        for n, values in samples:
            raw = core.raw(dict(pagination=dict(offset=0,limit=nsi.SIZE),dictionaryCode=n,elements=values))
            h = core.sha(raw)
            core.put(self.path/'cache'/'objects'/h,raw)
            self.receipts.append((nsi.endpoint(n,D),h,200,D+Z))

    def test_local_files(self):
        rows, countries = rr.rowset(self.path, self.receipts, D, 1)
        self.assertEqual(rr.summarize(rows, countries, example()[2], D), data())

    def test_missing_page(self):
        for r in [self.receipts[:1], self.receipts[1:], self.receipts*2, [], [(nsi.endpoint('1999', D),'../wrong',200,D+Z)]+self.receipts[1:]]:
            with self.subTest(n=len(r)), self.assertRaises(core.Refuse):
                rr.rowset(self.path, r, D, 1)

    def test_wrong_count(self):
        for n in (0, False, 1.0, 2, 300, None):
            with self.subTest(n=n), self.assertRaises(core.Refuse):
                rr.rowset(self.path, self.receipts, D, n)

    def test_wrong_date(self):
        with self.assertRaises(core.Refuse):
            rr.rowset(self.path, self.receipts, M, 1)

    def test_local_mutation(self):
        item = self.path/'cache'/'objects'/self.receipts[0][1]
        item.write_bytes(item.read_bytes() + b' ')
        with self.assertRaises(core.Refuse):
            rr.rowset(self.path, self.receipts, D, 1)

    def test_link_is_rejected(self):
        item = self.path/'cache'/'objects'/self.receipts[0][1]
        other = self.path/'copy'
        item.rename(other)
        item.symlink_to(other)
        with self.assertRaises(core.Refuse):
            rr.rowset(self.path, self.receipts, D, 1)


def reject(field, unexpected):
    def test(self):
        q = data()
        q['RU'][field] = unexpected
        with self.assertRaises(core.Refuse):
            rr.validate(q, sample(), M, 1)
    return test


for field, items in {
    'matched': [-1, 0, 3, '2', True, 2.0, 100501],
    'codes': [-1, 0, 3, '1', True, 1.0, 100501],
    'held': [-1, '1', False, 1.0, 100501],
    'oldest': ['2026-12-32','2027-01-01','2026-12-23','2026-02-29',None,0],
    'newest': ['2026-04-21','2026-12-23','2027-01-01','2026-07-46',None,0]
}.items():
    for index, value in enumerate(items, 1):
        setattr(Summary, f'test_reject_{field}_{index}', reject(field, value))
