"""The PDF transcription and the right to charge a rate are separate facts."""
from copy import deepcopy
from unittest import TestCase
from libipro import annex13 as a, model, ledger, sitebadge as sb
from libipro.core import ROOT, read, digest, Refuse


class Annex(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = read(ROOT/'data/embedded.json.gz')
        cls.samples = cls.source['items']

    def test_integrity_and_page_boundaries(self):
        keys = sorted(a.REMOVED)
        self.assertEqual(len(keys), 328)
        self.assertEqual([keys[i] for i in [0,92,93,232,233,327]], [
            '1108130000','2938903000','2939200000',
            '4703210009','4805400000','9616101000'])
        self.assertEqual(a.REMOVED-self.samples.keys(), {a.INK})
        self.assertEqual([k for k in keys if self.samples.get(k,{}).get('notes')], [a.CELLULOSE])
        self.assertEqual(self.samples[a.CELLULOSE]['notes'], ['108'])
        self.assertTrue(set(a.INK_OPTIONS).issubset(self.samples))

    def test_changed_or_short_list_rejected(self):
        b = (ROOT/'libipro/annex13.txt').read_bytes()
        for changed in [b[:-11], b+b[:11], b.replace(b'3912398500', b'3912398501'),
                        b[11:]+b[:11], b.replace(b'\n', b'\r\n')]:
            with self.subTest(length=len(changed)),self.assertRaises(Refuse):
                a.checked_list(changed)

    def test_spelling_and_invalid_dates_do_not_restore_a_rate(self):
        for key in (3912398500, '3912 39 850 0', '3912.39.85.00', ' 3912398500 '):
            for day in ('2026-12-21', '01.10.2026', '2026-02-30', None):
                with self.subTest(key=key, date=day):
                    self.assertEqual(a.notice(key, day)['reason'], a.WARNING)
        self.assertEqual(a.notice(3215110000, None)['decision'], a.INK_DOC)

    def test_boundary_is_registration_date(self):
        for when in ['2025-10-11','2025-12-31','2026-03-07']:
            self.assertEqual('', a.reason(a.CELLULOSE, when, self.samples[a.CELLULOSE]))
        for when in ['2026-03-08','2026-12-21','2026-12-31','2027-01-01']:
            self.assertEqual(a.WARNING, a.reason(a.CELLULOSE, when))

    def test_hold_precedes_origin_priority_and_verification_options(self):
        for origin in ('Китай','Беларусь','Германия','*'):
            for verified in [True,False]:
                r=model.inspect(self.source,a.CELLULOSE,self.source['asOf'],origin,verified_only=verified)
                self.assertEqual(r, dict(status='blocked', total=None, reason=a.WARNING))
                with self.assertRaises(Refuse):
                    model.tariff(self.source,a.CELLULOSE,self.source['asOf'],origin,verified_only=verified)

    def test_no_other_code_is_silently_frozen_or_zeroed(self):
        for k in a.REMOVED - {a.CELLULOSE, a.INK}:
            self.assertFalse(a.reason(k, self.source['asOf'], self.samples[k]))
            rate = model.tariff(self.source,k,self.source['asOf'],'Китай')['rule']
            self.assertEqual(rate, self.samples[k]['rates'][0])
        for other in ['3912392000','3912901000','3913900000']:
            self.assertFalse(a.reason(other, self.source['asOf'], self.samples[other]))

    def test_ink_no_implicit_successor(self):
        self.assertFalse(a.notice(a.INK,'2026-06-30'))
        r = a.notice(a.INK,'2026-07-01')
        self.assertEqual(r['options'], list(a.INK_OPTIONS))
        self.assertEqual(r['decision'],a.INK_DOC)
        self.assertFalse(r['automatic'])
        for k in r['options']:
            self.assertIsNone(a.notice(k, self.source['asOf'], self.samples[k]))

    def test_as_received_evidence_not_modified(self):
        key = a.CELLULOSE
        prior = digest(self.samples[key])
        self.assertEqual(ledger.view(self.source,key)[0],'Нужна проверка')
        self.assertEqual([r['value'] for r in self.samples[key]['rates']],['5%','0%'])
        self.assertEqual(a.notice(key,self.source['asOf'])['sha256'],a.FILE_HASH)
        self.assertEqual(digest(self.samples[key]), prior)

    def test_daily_scan_known_case_held_per_code_new_one_escalates(self):
        events=[]
        self.assertEqual(a.audit(self.samples, self.source['asOf'], lambda *r:events.append(r)),[a.CELLULOSE])
        self.assertFalse(events)
        k='3912901000'
        for key in ('notes','rates'):
            altered=deepcopy(self.samples[k])
            if key=='notes':
                altered['notes']=['108']
            else:
                altered['rates'].append(dict(note='108',value='0%'))
            events.clear()
            held=a.audit({k:altered},self.source['asOf'],lambda *r:events.append(r))
            self.assertEqual(held,[k])
            self.assertEqual(events,[('annex13-'+k,a.REVIEW,'Проверить основание для '+k,['gr39'])])

    def test_fts_letter_is_a_reference_only(self):
        page=(ROOT/'docs/index.html').read_bytes()
        candidate=sb.display_units(sb.local_day(page)).decode()
        self.assertNotIn(b'05-19/34544',page)
        self.assertEqual(candidate.count('Письмо ФТС России от 05.06.2026 № 05-19/34544'),1)
        self.assertEqual(candidate.count('tiny58(proof13.letter)'),1)
        self.assertEqual(candidate.count("z.c==='3912398500'?'<small>'+e8(proof13.letter)"),1)
        reference=sb.display_source(with_table=True).decode()
        self.assertEqual(reference.count("el('small',proof13.letter)"),1)
        self.assertEqual(reference.count("line(x.letter+'. В копии письма"),1)
        self.assertIn('с исключениями по Договору о ЕАЭС',reference)

    def test_original_and_scripts_are_reversible_and_fail_closed(self):
        page=(ROOT/'docs/index.html').read_bytes()
        candidate=sb.display_units(sb.local_day(page))
        self.assertNotEqual(candidate, page)
        self.assertEqual(sb.local_day(sb.display_units(candidate,True),True),page)
        for _,after in sb.ANNEX_CORE:
            self.assertEqual(candidate.count(after.encode()),1)
        marker=b'if(hold13)throw new Error(hold13)'
        self.assertEqual(candidate.count(marker),1)
        bad=candidate.replace(marker,b'if(false)throw new Error(hold13)')
        with self.assertRaises(Refuse):
            sb.local_day(sb.display_units(bad,True),True)
