"""Independent checks for text-only changes to a tariff row."""
from copy import deepcopy
from unittest import TestCase
from unittest.mock import patch

from libipro import headings, printed, row_titles
from libipro.core import ROOT, read, digest


class TableRows(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = read(ROOT / 'data/embedded.json.gz')
        cls.names = read(ROOT / 'data/titles271.json.gz')

    def test_approved_rows_match_the_exact_pages(self):
        self.assertEqual(len(row_titles.ROWS), 26)
        self.assertEqual(set(row_titles.PINS), {'28', '29', '39', '63', '69', '71', '72'})
        for k, (page, literal, corrected) in row_titles.ROWS.items():
            with self.subTest(code=k):
                row = self.base['items'][k]
                sha = self.base['documents']['gr' + k[:2]]['sha256']
                self.assertEqual(sha, row_titles.PINS[k[:2]])
                self.assertEqual(row['page'], page)
                self.assertEqual(row['name'].split(' › ')[-1], literal)
                self.assertTrue(literal.startswith(corrected + ' '))
                self.assertTrue(row_titles.BOUNDARY.search(literal))
                self.assertFalse(row_titles.BOUNDARY.search(corrected))
                self.assertEqual(row_titles.shown(k, literal, page, sha), corrected)

    def test_no_change_when_source_page_or_word_differs(self):
        for k, (page, literal, _) in row_titles.ROWS.items():
            sha = row_titles.PINS[k[:2]]
            for code, name, n, source in (
                (k, literal, page, '0' * 64), (k, literal, page + 1, sha),
                (k, literal + ' ', page, sha), ('7002320000', literal, page, sha),
                (k, literal + ' › прочие', page, sha)
            ):
                with self.subTest(code=code, page=n):
                    self.assertEqual(row_titles.shown(code, name, n, source), name)

    def test_base_rates_notes_and_original_text_do_not_change(self):
        before = digest(self.base)
        extracted = printed.extract(self.base)
        changed = set()
        for k, row in self.base['items'].items():
            sha = self.base['documents']['gr' + k[:2]]['sha256']
            original = printed.display_title(k, row['name'], self.names, sha)
            display, rate, page, notes, checks = extracted[k]
            if display != original:
                changed.add(k)
                self.assertEqual(display.split(' › ')[:-1], original.split(' › ')[:-1])
                self.assertEqual(display.split(' › ')[-1], row_titles.ROWS[k][2])
            base = [r for r in row['rates'] if r['priority'] == 0]
            self.assertEqual([rate, page, notes, checks],
                             [base[0]['value'], row['page'], row['notes'], row['checks']])
        self.assertEqual(changed, set(row_titles.ROWS))
        self.assertEqual(digest(self.base), before)
        self.assertEqual({k for k, x in extracted.items() if '5 х 10⁻⁶' in x[0]},
                         {'7002320000', '7013420000', '7017200000', '7020003000'})

    def test_display_legacy_table_does_not_mutate_it(self):
        item = '2842908000'
        page, literal, corrected = row_titles.ROWS[item]
        table = {'rows': {item: ['подгруппа › ' + literal, '5%', page, [], []]},
                 'docs': {'gr28': ['https://eec.eaeunion.org/', row_titles.PINS['28']]}}
        old = deepcopy(table)
        view = printed.lookup({'table': {'observed': '2026-12-21'}, 'status': 'review'}, table, item)
        self.assertEqual(table, old)
        self.assertEqual(view['title'], 'подгруппа › ' + corrected)
        self.assertIsNone(view['total'])
        self.assertIsNone(view['declarationRate'])

    def test_roman_heading_may_start_on_the_next_page(self):
        pages = [[('2801', 0, 'Класс'), ('2801000000', 1, 'предмет')],
                 [('', 0, 'с признаком'), ('', 0, 'II. НОВЫЙ РАЗДЕЛ'),
                  ('', 0, 'ПРОДОЛЖЕНИЕ'), ('2802', 0, 'Другая группа'),
                  ('2802000000', 1, 'товар II. Класс качества')]]
        with patch.object(headings, 'heading9', side_effect=lambda group, rows: iter(rows)):
            data = headings.extract9('28', pages, {'2801000000', '2802000000'})
        self.assertEqual(data['labels'], ['Класс', 'предмет с признаком', 'Другая группа',
                                         'товар II. Класс качества'])

    def test_roman_text_and_wrapped_qualifiers_are_preserved(self):
        pages = [[('2801', 0, 'Глава'), ('2801000000', 1, 'для оборудования'),
                  ('', 0, 'II. Класс точности'), ('', 0, 'особого назначения')]]
        with patch.object(headings, 'heading9', side_effect=lambda group, rows: iter(rows)):
            data = headings.extract9('28', pages, {'2801000000'})
        self.assertEqual(data['labels'][1], 'для оборудования II. Класс точности особого назначения')
