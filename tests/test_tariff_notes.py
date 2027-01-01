"""Conditions derived from tariff notes must match in both publication and independent lookup."""
import collections
from copy import deepcopy
from unittest import TestCase
from libipro import core as c, gate, model, tariff_notes as tn


class TariffNoteLinks(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = c.read(c.ROOT / 'data' / 'embedded.json.gz')

    def test_all_derived_periods_including_expired_and_future(self):
        periods = collections.Counter()
        marked = 0
        for code, item in self.db['items'].items():
            tn.verify(code, item, self.db)
            if item['notes']:
                marked += 1
            for row in item['rates'][1:]:
                periods[self.db['notes'][row['note']]['type']] += 1
        self.assertEqual(marked, 1246)
        self.assertEqual(periods, {'time':1060, 'ru':183, 'split':6})

    def test_valid_examples_are_unchanged(self):
        for code, part in [('6302210000','12%'),('2830100000','0%'),('7318290001','8%'),
                           ('7326909801','7.5%'),('9603500001',self.db['notes'][self.db['items']['9603500001']['notes'][0]]['periods'][0][2])]:
            result = model.tariff(self.db, code, self.db['asOf'], 'Китай')
            self.assertTrue(result['componentOnly'])
            self.assertTrue(result['rule']['value'].startswith(part))
            self.assertIsNotNone(result['rule'].get('note'))
        self.assertEqual(model.inspect(self.db,'3912398500',self.db['asOf'],'Китай')['status'],'blocked')

    def reject(self, code, change, metadata=None):
        product = deepcopy(self.db['items'][code])
        source = {**self.db, 'items': {code:product}}
        change(product)
        if metadata:
            source['notes'] = deepcopy(self.db['notes'])
            metadata(source['notes'][product['notes'][0]])
        with self.assertRaises(c.Refuse):
            gate.item_check(code,product,source,gate.REAL)
        for trusted in (False, True):
            info = model.inspect(source, code, source['asOf'], 'Китай', verified_only=trusted)
            self.assertEqual(info['status'], 'blocked')
            self.assertIsNone(info['total'])
            self.assertNotIn('rule', info)

    def test_code_scope_origin_and_dates(self):
        for name, value in [('origin',['Беларусь']), ('end','2026-12-20'), ('start','2026-12-31'),
                            ('value','11%'), ('kind','fee'), ('note','82'), ('priority',7),
                            ('condition','Ввоз в РФ · примечание 999 к ЕТТ'),
                            ('priority',True), ('scope','observation'), ('codes',['2830100000'])]:
            with self.subTest(name=name):
                self.reject('6302210000', lambda item:item['rates'][1].update({name:value}))

    def test_document_links(self):
        for docs in (['ett'], ['gr28'], ['ett','gr28'], ['ett','gr28','act10027'], []):
            self.reject('2830100000',lambda item:item['rates'][1].update(docs=docs))
        self.reject('2830100000',lambda item:item['rates'][1].update(page=13))
        self.reject('2830100000',lambda item:item['rates'][0].update(page=7))
        self.reject('2830100000',lambda item:item['rates'][0].update(note='107'))
        self.reject('2830100000',lambda item:item['rates'][0].update(docs=['gr39']))

    def test_unverified_sources_cannot_support_a_note(self):
        key = '2830100000'
        item = self.db['items'][key]
        for alias in item['rates'][1]['docs']:
            for bad in (None, {'verification':'reference'}, {'sha256':'bad'}, {'sha256':None}):
                with self.subTest(source=alias, issue=bad):
                    docs = self.db['documents'].copy()
                    docs[alias] = None if bad is None else {**docs[alias], **bad}
                    changed = {**self.db, 'documents':docs}
                    with self.assertRaises(c.Refuse):
                        gate.item_check(key, item, changed, gate.REAL)
                    with self.assertRaises(c.Refuse):
                        model.tariff(changed, key, self.db['asOf'], 'Китай', verified_only=False)

    def test_duplicate_or_missing_period(self):
        for change in (lambda x:x['rates'].pop(), lambda x:x['notes'].clear(),
                       lambda x:x['rates'].append(deepcopy(x['rates'][-1])),
                       lambda x:x['notes'].extend(x['notes'][:]),
                       lambda x:x['rates'].reverse(),
                       lambda x:x['rates'].__setitem__(2,deepcopy(x['rates'][1]))):
            self.reject('7326909801',change)

    def test_malformed_note_values(self):
        for change in [lambda n:n.update(type='repealed'), lambda n:n.update(docs=[]),
                       lambda n:n.update(page=1), lambda n:n.update(periods=[]),
                       lambda n:n.update(periods=[['2026-02-29','2027-01-01','0%']]),
                       lambda n:n.update(periods=[['2026-01-01',None,'0%']]),
                       lambda n:n.update(periods=[['2026-12-31','2026-01-01','0%']]),
                       lambda n:n.update(periods=[None])]:
            self.reject('2830100000',lambda x:None,change)

    def test_expired_period_must_not_be_dropped(self):
        code = next(k for k,x in self.db['items'].items()
                    if len(x['rates'])==2 and x['rates'][1]['end']=='2022-09-30')
        self.reject(code, lambda x:x['rates'].pop())

    def test_split_period_without_final_date_still_needs_start(self):
        self.reject('7318290001', lambda x:x['rates'][-1].update(start=None))

    def test_undated_russian_rule_cannot_claim_an_explicit_window(self):
        self.reject('9603500001', lambda x:x['rates'][1].update(start='2025-01-01',scope='explicit'))
