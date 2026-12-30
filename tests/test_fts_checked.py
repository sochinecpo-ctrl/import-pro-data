"""Projected FTS tables remain dated when publication is pending."""
import tempfile
import unittest
from pathlib import Path
from libipro import core as c, fts_guide as f

class NewerOfficialFiles(unittest.TestCase):
    def test_contact_free_projections(self):
        checked=f.vocab('checked',f.CHECKED_PIN)
        for k,n in {'doc':516,'port':228,'svh':610}.items():
            part=checked[k]
            f.compare(k,f.seed()[k],part)
            self.assertEqual(part['date'],'2026-12-29')
            self.assertEqual(n,len(part['rows']))
            self.assertTrue(all(type(x)is int or set(x)<=set('0123456789-/') for row in part['rows'] for x in row))

    def test_no_backdating_and_no_downgrade(self):
        for k in f.SET:
            self.assertIsNone(f.checked_copy(k,'2026-12-29T21:04:00+00:00','2026-12-26'))
            self.assertIsNone(f.checked_copy(k,f.CHECKED_AT[k],'2026-12-29'))
            self.assertIsNone(f.checked_copy(k,f.CHECKED_AT[k],'2026-12-30'))
            self.assertEqual('2026-12-29',f.checked_copy(k,f.CHECKED_AT[k],'2026-12-26')['date'])

    def test_waiting_keeps_real_csv_receipts(self):
        stamp='2026-12-30T03:05:00+00:00'
        def no_file(k,when,until):
            raise f.PendingPublication(when)
        with tempfile.TemporaryDirectory()as d:
            home=Path(d)/'state'
            view=Path(d)/'site'
            m=f.stage(home,view,[],'update',float('inf'),obtain=no_file,clock=lambda:stamp)
            job=dict(at=stamp,action='update',guide=m)
            f.validate_site(view,home,job,stamp,[])
            for k,v in m['parts'].items():
                self.assertEqual((v['status'],v['pending'],v['date'],v['tried'],v['checked']),
                                 ('moderation','2026-12-30','2026-12-29',stamp,f.CHECKED_AT[k]))
            m['parts']['svh']['checked']=stamp
            c.put(view/f.META,m)
            with self.assertRaises(c.Refuse):f.validate_site(view,home,job,stamp,[])

    def test_two_stages_without_an_intervening_publication(self):
        now='2026-12-30T04:00:00+00:00'
        def unavailable(*_):raise TimeoutError()
        with tempfile.TemporaryDirectory()as d:
            root=Path(d)
            home=root/'state'
            first=f.stage(home,root/'one',[],'update',float('inf'),obtain=unavailable,clock=lambda:now)
            prior=[dict(at=now,action='update',guide=first)]
            later='2026-12-31T04:00:00+00:00'
            m=f.stage(home,root/'two',prior,'update',float('inf'),obtain=unavailable,clock=lambda:later)
            f.validate_site(root/'two',home,dict(at=later,action='update',guide=m),later,prior)
            self.assertEqual((root/'one'/f.FILE).read_bytes(),(root/'two'/f.FILE).read_bytes())
            for k,v in m['parts'].items():
                self.assertEqual((v['status'],v['date'],v['tried'],v['checked']),
                                 ('unavailable','2026-12-29',later,f.CHECKED_AT[k]))
