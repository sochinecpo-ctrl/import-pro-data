"""Dates in the optional reference must not turn an outage into a verified release."""
from unittest import TestCase
from libipro import pulse


class RestrictionDates(TestCase):
    def note(self, timestamp, state="review"):
        row = {"checked": timestamp+"+00:00", "state": state}
        before = row.copy()
        text = pulse.record_note("restrictions", row, None)
        self.assertEqual(row, before)
        return text

    def test_unknown_at_capture_time(self):
        self.assertEqual(self.note("2026-12-21T20:59:59"), "")

    def test_two_week_notice_at_moscow_midnight(self):
        early = self.note("2026-12-26T20:59:59", "ok")
        self.assertIn("02.01.2027", early)
        self.assertNotIn("10.01.2027", early)
        boundary = self.note("2026-12-26T21:00:00", "ok")
        self.assertIn("Предстоят изменения с 10.01.2027", boundary)
        self.assertIn("https://docs.eaeunion.org/documents/463/11088/", boundary)

    def test_reference_stays_separate_on_a_network_failure(self):
        for state in ("error", "review"):
            with self.subTest(state=state):
                entry = self.note("2027-01-01T21:00:00", state)
                self.assertIn("СИТЕС", entry)
                self.assertIn("Изменения с 02.01.2027", entry)
                self.assertIn("Решение ЕЭК № 155", entry)
                self.assertIn("https://docs.eaeunion.org/documents/463/11058/", entry)
                self.assertIn("Предстоят изменения с 10.01.2027", entry)
                self.assertNotIn("подтвержден", entry)
                self.assertEqual(entry.count('rel="noreferrer noopener"'), 2)

    def test_no_prior_warning_after_verified_update(self):
        self.assertNotIn("СИТЕС", self.note("2027-01-01T21:00:00", "ok"))
        self.assertEqual(self.note("2027-01-09T21:00:00", "ok"), "")
