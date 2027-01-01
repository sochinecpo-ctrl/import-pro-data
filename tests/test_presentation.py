"""Presentation tests. Never replace a rate, a date or a check with a label."""
import copy
import subprocess
from unittest import TestCase

from libipro import dailylog, evidence, presentation, sitebadge as sb
from libipro.core import ROOT, decode, sha


class CheckSummary(TestCase):
    def setUp(self):
        self.d = '05.11.2025'
        self.log = dict(day='2025-11-05', status='published',
                        steps={k: dict(state='ok', reason='') for k in dailylog.TITLES})

    def page(self):
        before = copy.deepcopy(self.log)
        result = presentation.summary(self.log, self.d, dailylog.TITLES)
        self.assertEqual(self.log, before)
        return result

    def test_matching_dates_are_insufficient_when_any_section_is_missing(self):
        self.assertIn('data-signal96="ok"', self.page())
        for key in dailylog.TITLES:
            with self.subTest(section=key):
                v = self.log['steps'].pop(key)
                self.assertNotIn('data-signal96="ok"', self.page())
                self.log['steps'][key] = v

    def test_failed_sections_do_not_hide_changes(self):
        self.log['status'] = 'error'
        self.log['steps']['classification'] = dict(state='error', reason='network')
        self.log['steps']['tariff'] = dict(state='review', reason='change')
        self.log['steps']['trade'] = dict(state='review', reason='other')
        out = self.page()
        self.assertIn('data-signal96="error"', out)
        for k in ('classification', 'trade', 'tariff'):
            self.assertEqual(out.count(dailylog.TITLES[k]), 1)

    def test_earlier_edition_is_not_a_new_calculation(self):
        self.d = '04.11.2025'
        out = self.page()
        self.assertNotIn('data-signal96="ok"', out)
        self.assertIn('05.11.2025', out)
        self.assertNotIn('Ставки подтверждены', out)

    def test_rollback_review_and_blocked_are_never_green(self):
        for status in dailylog.OUTCOMES - {'published','unchanged'}:
            with self.subTest(status=status):
                self.log['status'] = status
                self.assertNotIn('data-signal96="ok"', self.page())

    def test_no_journal_cannot_confirm(self):
        self.log = None
        self.assertIn('Нет журнала', self.page())

    def test_text_is_escaped(self):
        names = {**dailylog.TITLES, 'gov':'A&B <tag>'}
        self.log['steps']['gov']['state'] = 'error'
        out = presentation.summary(self.log, self.d, names)
        self.assertIn('A&amp;B &lt;tag&gt;', out)
        self.assertNotIn('<tag>', out)


class ExactCalculator(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before = (ROOT / 'docs/index.html').read_bytes()
        cls.after = sb.display_units(cls.before)

    def test_recover_exact_pre_design_script(self):
        a = self.after.index(sb.START) + len(b'<script>')
        b = self.after.index(sb.STOP)
        code = sb.local_index(self.after[a:b], True)
        for original, changed in reversed(presentation.RULES+evidence.DISPLAY):
            self.assertEqual(code.count(changed.encode()), 1)
            code = code.replace(changed.encode(), original.encode(), 1)
        code = sb.local_index(code)
        self.assertEqual(len(code.decode().encode('utf-16-le')) // 2, 1474231)
        self.assertEqual(sha(code), 'fa2231d38316ee3437bebf412ce0688a145dae9942c4da4fd6af0e91381b6326')

    def test_pins_and_preexisting_calculator_are_identical(self):
        originals = decode(sb.PIN.findall(self.before)[0])
        current = decode(sb.PIN.findall(self.after)[0])
        self.assertEqual(current[:5], originals[:5])
        self.assertEqual(current[-1], sb.DISPLAY_NEW)
        page = sb.local_day(self.after)
        self.assertEqual(sb.local_day(page, True), self.after)
        a = page.index(sb.DAY_START) + len(b'<script>')
        code = page[a:page.index(b'</script>',a)]
        def fingerprint(b):
            return [len(b.decode().encode('utf-16-le')) // 2, sha(b)]
        self.assertEqual(fingerprint(code), sb.DAY_NEW)
        for before, after in reversed(evidence.CORE):
            self.assertEqual(code.count(after.encode()), 1)
            code=code.replace(after.encode(),before.encode(),1)
        self.assertEqual(fingerprint(code), [6569397,'b6f6f5496e2154ecd691a5ba9684b0c6dc53066d84ef095ba108f67d99ee4973'])

    def test_only_markup_is_injected(self):
        # No changes to the calculator, the current day, or any I/O from this view.
        entry = presentation.asset('presentation.js',34000)
        for token in ('window.fetch', 'fetch(', 'WebSocket(', '.sendBeacon(',
                      'XMLHttpRequest', 'location.replace(', 'Feed27.update(', 'localStorage.',
                      'sessionStorage.', 'Date.now=', '.value=', 'S.date=', 'own.q.date ='):
            self.assertNotIn(token, entry)
        parsed = subprocess.run(['node', '--check', '-'], input=presentation.ENTRY,
                                text=True, timeout=12, capture_output=True)
        self.assertEqual(parsed.returncode, 0, parsed.stderr[:220])

    def test_checked_no_disclosures_from_user_inputs(self):
        source = presentation.ENTRY
        self.assertNotIn('.insertAdjacentHTML',source)
        self.assertNotIn("document.write(",source)
        self.assertIn("rel='noreferrer noopener'",source)
        self.assertIn('verifiedDay22()',source)
        self.assertIn('pageChanged27()',source)
        self.assertIn('DayRates34.bank(',source)
        self.assertIn('3912398500',source)

    def test_archive_selection_never_replaces_an_input_on_its_own(self):
        out=self.after.decode()
        self.assertIn('<details class="detailData58 stock101" id="stock101">',out)
        self.assertEqual(out.count('id="stock101"'),1)
        self.assertIn("q.closest('details').open=true",out)
        self.assertIn("q.value=m.head;refreshEdition272('select')",out)
        self.assertNotIn('Выберите другую дату для пересчёта.',out)

    def test_reference_rates_are_separate_from_the_conflict_notice(self):
        out=self.after.decode()
        a=out.index('function tariffExplanation(s,r)')
        excerpt=out[a:out.index('function breakdown(s,r)',a)]
        self.assertIn('DayRates34.code98(r.k,s.when)',excerpt)
        self.assertIn('Contract98.reason(why,s.when)',excerpt)
        self.assertIn('aTag(hold.href,hold.label)',excerpt)
        self.assertLess(excerpt.index('reason101'),excerpt.index('Базовые ставки для сверки'))
        self.assertIn("hold?'':rateLine(",excerpt)
        self.assertIn("if(!x)return ''",out)
        self.assertIn('Сверка файлов группы',out)
