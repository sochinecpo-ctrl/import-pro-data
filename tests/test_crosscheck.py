"""Tests against the pinned public monthly XLS, not a list inferred from the fresh feed."""
from copy import deepcopy
from unittest import TestCase
from libipro import crosscheck as x, supplement, dailylog
from libipro.core import read, ROOT, Refuse, digest, P, sha

class RussianRows(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ns = supplement.nsi_base()
        cls.at = cls.ns['days'][-1]
        cls.cat = read(ROOT/'data/fts.json.gz')
        cls.anchor = x.reference()
        cls.n = cls.cat['months'][max(cls.cat['months'])]['rows']
        cls.ru = [i for i in cls.ns['editions'][cls.at]['records'] if cls.ns['cases'][i][3]=='RU']
    def compare(self, data, day=None):
        return x.russian_practice(data, day or self.at, self.cat, self.anchor)
    def mutate(self, field, value):
        ns = self.ns.copy()
        ns['cases'] = self.ns['cases'].copy()
        k = self.ru[0]
        ns['cases'][k] = list(ns['cases'][k])
        ns['cases'][k][field] = value
        return ns
    def test_reference_file_is_independent_of_today(self):
        self.assertNotIn('cases', self.anchor)
        self.assertEqual(len(self.anchor['books']),3)
        self.assertEqual(len(self.anchor['pdf']),34)
        self.assertEqual(self.anchor['titles']['gov']['rows'],1093)
        self.assertEqual(self.anchor['titles']['tax']['rows'],9)
    def test_matching_prior_xls(self):
        r = self.compare(self.ns)
        self.assertEqual((r['month'], r['rows'], r['equal']),('2026-11',3848,True))
        self.assertEqual((r['codes'], r['distinct'],r['missingBasis']), (962,3784,57))
        self.assertEqual(r['held'],0)
    def test_repeat_preserved(self):
        ns = self.ns.copy()
        v = ns['editions'][self.at]
        ids = v['records'][:]
        ids.remove(self.ru[1])
        ns['editions'] = {self.at:{**v,'records':ids}}
        self.assertRaises(Refuse,self.compare,ns)
    def test_code_changed_same_total(self):
        self.assertFalse(self.compare(self.mutate(1,'8517130000'))['equal'])
    def test_swapped_authority(self):
        self.assertRaises(Refuse,self.compare,self.mutate(3,'KZ'))
    def test_extra_quarantined_russian_entry(self):
        ns = self.ns.copy()
        v = ns['editions'][self.at]
        ns['editions'] = {self.at:{**v,'quarantine':v['quarantine']+[['q','1','RU','length']]}}
        self.assertFalse(self.compare(ns)['equal'])
    def test_date_is_explicit(self):
        self.assertRaises(Refuse,self.compare,self.ns,'2025-01-01')
    def test_expiry_of_entry(self):
        self.assertRaises(Refuse,self.compare,self.mutate(6,'2021-01-01'))
    def test_bad_text_position(self):
        for v in [-1,False,len(self.ns['texts'])]:
            with self.subTest(index=v):self.assertRaises(Refuse,self.compare,self.mutate(4,v))
    def test_changed_last_character_of_full_text(self):
        ns = self.ns.copy()
        ns['texts'] = self.ns['texts'].copy()
        idx = ns['cases'][self.ru[0]][4]
        s,w = ns['texts'][idx]
        ns['texts'][idx] = [s+'А',w]
        self.assertFalse(self.compare(ns)['equal'])
    def test_changed_only_basis(self):
        ns = self.ns.copy()
        ns['texts'] = self.ns['texts'].copy()
        idx = ns['cases'][self.ru[0]][4]
        s,w=ns['texts'][idx]
        ns['texts'][idx] = [s,w+'1']
        self.assertFalse(self.compare(ns)['equal'])
    def test_monthly_mismatch_not_silently_accepted(self):
        cat = deepcopy(self.cat)
        cat['sources'][max(cat['sources'])]['sha'] = 'b'*64
        self.assertRaises(Refuse, x.russian_practice, self.ns, self.at, cat, self.anchor)
    def test_reordering_no_effect(self):
        ns = self.ns.copy()
        v = ns['editions'][self.at]
        ns['editions'] = {self.at:{**v,'records':v['records'][::-1]}}
        self.assertEqual(self.compare(ns), self.compare(self.ns))
    def test_doubled_id_replaces_another(self):
        self.assertRaises(Refuse,self.compare,self.mutate(0,self.ns['cases'][self.ru[1]][0]))
    def test_invalid_day_in_russian_feed(self):
        self.assertRaises(Refuse,self.compare,self.mutate(5,'3000-03-01'))
    def test_frequency_changes_the_digest(self):
        one = ['1234567890','образец','']
        two = ['1234567890','образец','12']
        self.assertNotEqual(x.rows_summary([one,one,two]), x.rows_summary([one,two,two]))
    def test_unrecognized_sheet_in_archive(self):
        self.assertRaises(Refuse, x.exact_file, P('../missing.xls'), '0'*64)
