"""Independent of the rate in column 4, a fee can require a separate review."""
from copy import deepcopy
from unittest import TestCase

from libipro import fee_scope as f, public_card, core


class FeeScope(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = core.read(core.ROOT/'data/embedded.json.gz')
        cls.rule = cls.source['measures']['fee-radio']
        cls.masks = cls.rule['codes']

    def test_dictionary_and_prefixes(self):
        a = f.coverage(self.source['items'], self.masks)
        self.assertEqual(len(a), 106)
        self.assertEqual(sum(map(len, a.values())), 301)
        self.assertEqual(a[f.OLD], (f.OLD,))
        self.assertIn('8517130000', a['8517130000'])
        self.assertFalse(any('8513100000' in group for group in a.values()))
        for k, v in a.items():
            self.assertEqual(list(v), sorted(c for c in self.source['items'] if c.startswith(k)))

    def test_changed_list_requires_a_new_check(self):
        for changed in ([], None, self.masks[:-1], self.masks+['85'],
                        ['8544700001' if m == f.OLD else m for m in self.masks],
                        ['851713000０' if m == '8517130000' else m for m in self.masks],
                        self.masks[::-1], [None]+self.masks[1:]):
            self.assertRaises(core.Refuse, f.checked, changed)

    def test_no_reference_at_an_inapplicable_date(self):
        self.assertEqual(f.hold(f.OLD, '2026-12-26'), '')
        for k in f.NEW:
            self.assertEqual(f.hold(k, '2026-12-26'), f.EARLY)
        for date in (None, '', 'not-a-date', '2026-02-31', '2026-12-27', '2027-01-01'):
            self.assertEqual(f.hold(f.OLD, date), f.RETIRED)
            for k in f.NEW:
                self.assertEqual(f.hold(k, date), f.PENDING)
            self.assertFalse(f.hold('8517130000', date))

    def check_db(self, db, ref=None):
        changes = []
        facts = f.audit(db, ref or self.source, lambda *r: changes.append(r))
        self.assertEqual(['fee-scope-'+k for k in facts['hold']], [r[0] for r in changes])
        return facts, changes

    def test_original_before_split(self):
        self.assertEqual(self.check_db(self.source), (dict(prefixes=106, matches=301, hold=[]), []))

    def test_unchanged_table_still_requires_date_check(self):
        db = dict(self.source, asOf=f.SINCE)
        self.assertEqual(self.check_db(db, db)[1][0][1], f.RETIRED)

    def replacement(self):
        rows = dict(self.source['items'])
        old = rows.pop(f.OLD)
        for k in f.NEW:
            new = deepcopy(old)
            for rule in new['rates']:
                rule['codes'] = [k]
            rows[k] = new
        return dict(self.source, items=rows, asOf=f.SINCE)

    def test_split_does_not_move_the_fee(self):
        db = self.replacement()
        keep = core.digest(db)
        for ref in (self.source, db):
            facts, alerts = self.check_db(db, ref)
            self.assertEqual(facts, dict(prefixes=106, matches=300, hold=[f.OLD]))
            self.assertEqual(alerts[0][1], f.PENDING)
            self.assertEqual(alerts[0][3], ['gr85', *f.DOCS])
        self.assertEqual(keep, core.digest(db))

    def test_tariff_reference_is_not_fee_approval(self):
        cat = public_card.Catalogue(self.replacement(), {}, None)
        for k in f.NEW:
            info = cat.card(k)
            self.assertEqual(info['status'], 'hold')
            self.assertIsNone(info['declarationRate'])
            self.assertIsNone(info['total'])
            self.assertEqual(info['advisory']['decision'], f.ettcheck.CARD)
            self.assertEqual(info['advisory']['feeReference'], f.LIST_PAGE)
            self.assertIsNone(info['advisory']['fee'])
            self.assertFalse(info['advisory']['automatic'])
            self.assertTrue(info['baseColumn'])

    def test_other_prefix_has_gained_items(self):
        db = dict(self.source, items=dict(self.source['items'], **{'8443311234': {}}))
        self.assertEqual(self.check_db(db)[0]['hold'], ['844331'])

    def test_changed_basis_cannot_pass(self):
        for row in (dict(value=0), dict(docs=[]), dict(origin=['RU']), dict(end='2026-12-26'),
                    dict(exceptCodes=['85']), dict(start='2027-01-01')):
            db = dict(self.source, measures={'fee-radio': dict(self.rule, **row)})
            self.assertRaises(core.Refuse, self.check_db, db)
