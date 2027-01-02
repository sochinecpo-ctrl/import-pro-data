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

    def test_deploy_projection_matches_all_reviewed_decisions(self):
        from libipro import calendar_nt as nt
        locks = nt.read(nt.ROOT/'data/published-locks.json.gz')
        stamps = nt.read(nt.BOOK)['upcoming']
        current = nt.verified(max(r['seen'] for r in stamps), locks)
        want = []
        for section,entry in current.items():
            uid = entry['id']
            act = locks['acts'][uid]
            want.append((uid, section, entry['seen'], entry['from'], act['number'], act['url']))
        self.assertEqual(sorted(want), sorted(pulse.restriction_cards()))

    def test_status_render_with_only_deploy_checkout(self):
        """A local pip install must never hide a missing Pages dependency."""
        import subprocess, sys, tempfile, shutil
        from pathlib import Path
        with tempfile.TemporaryDirectory() as root:
            repo = Path(pulse.__file__).parent
            shutil.copytree(repo, Path(root)/'libipro', ignore=shutil.ignore_patterns('__pycache__'))
            script = """import sys, os
sys.path.insert(0, os.getcwd())
from libipro import pulse
print(pulse.record_note("restrictions",{"checked":"2027-01-01T21:00:00+00:00","state":"error"},None))
"""
            cmd = [sys.executable,'-I','-S','-B','-c',script]
            result = subprocess.run(cmd,cwd=root,capture_output=True,check=True,timeout=25)
            self.assertEqual(result.stdout.decode().strip(), self.note('2027-01-01T21:00:00','error'))
            path = Path(root)/'libipro/period-index.json'
            path.write_bytes(path.read_bytes().replace(b'2027-01-02',b'2027-01-03'))
            bad = subprocess.run(cmd,cwd=root,capture_output=True,timeout=25)
            self.assertNotEqual(bad.returncode,0)
