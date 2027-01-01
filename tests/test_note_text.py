"""Treat publication, entry into force, exhaustion and review as distinct events."""
from copy import deepcopy
from unittest import TestCase
from libipro import note_text as nt, period_watch as watch, model, register, pulse
from libipro import dailylog, sitebadge, source_status
from libipro.core import ROOT, Refuse, read, raw, decode, shift
from tests.test_cloud import Work, HEAD
from tests.test_sitebadge import WHO


class Terms(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db=read(ROOT/'data/embedded.json.gz')
        cls.lines={k:(r['description'],r['page']) for k,r in cls.db['notes'].items()}

    def test_count_starts_and_ends_independently(self):
        self.assertEqual(nt.verify(self.db,self.lines),dict(periods=1064,codes=1063,notes=134,
            literal=779,decision=285,numeric=1061,written=3,openCodes=185,openNotes=18,observed=183,openFrom=2))
        mixed=self.db['notes']['105']
        self.assertIn('0.44 EUR',mixed['periods'][0][2])
        for k,end in [('58','2025-04-30'),('59','2023-12-31')]:
            self.assertIn(('decision','written'),nt.compare(k,self.db['notes'][k],self.lines[k][0],self.db['documents']))
            self.assertEqual(self.db['notes'][k]['periods'][0][1],end)

    def test_dates_do_not_imply_eligibility(self):
        open_from=[]
        for code,item in self.db['items'].items():
            for rule in item['rates'][1:]:
                if rule['end']:continue
                if rule['start']:
                    self.assertEqual(rule['scope'],'explicit')
                    open_from.append((code,rule['start']))
                else:
                    self.assertEqual(rule['scope'],'observation')
                    self.assertEqual(model.inspect(self.db,code,'2027-01-01','Китай')['status'],'blocked')
        self.assertEqual(sorted(open_from),[('7318290001','2022-10-01'),('7326909801','2022-10-01')])
        self.assertEqual(model.inspect(self.db,'3912398500','2026-12-21','Китай')['status'],'blocked')

    def test_unreviewed_triggers_are_not_open_ended(self):
        original=self.db['notes']['9']
        for clause in ['до исчерпания лимита','в пределах объёма','до решения Комиссии',
                       'при наличии лицензии','в отношении особой группы']:
            body=original['description'].replace('применяется','применяется '+clause)
            self.assertNotEqual(body,original['description'])
            self.assertRaises(Refuse,nt.compare,'9',dict(original,description=body),body,self.db['documents'])

    def test_independent_fields_do_not_mask_missing_or_changed_text(self):
        body,p=self.lines['79']
        for entry in [(body,p+1),(body.replace('2024','2027'),p)]:
            self.assertRaises(Refuse,nt.verify,self.db,{**self.lines,'79':entry})
        self.assertRaises(Refuse,nt.verify,self.db,{k:v for k,v in self.lines.items() if k!='79'})
        note=deepcopy(self.db['notes']['79'])
        note['periods'][0][0]='2023-08-13'
        self.assertRaises(Refuse,nt.compare,'79',note,body,self.db['documents'])
        for tag in ('act7529','act7618'):
            docs=self.db['documents'].copy()
            docs[tag]=dict(docs[tag],sha256='0'*64)
            self.assertRaises(Refuse,nt.compare,'79',self.db['notes']['79'],body,docs)
        item=deepcopy(self.db['items']['6302210000'])
        item['rates'][1]['value']='12%'
        self.assertRaises(Refuse,nt.verify,dict(self.db,items={'6302210000':item}),self.lines)

    def test_linked_effective_day_in_archive(self):
        for date in ('2023-07-13','2023-08-13','2023-08-29','2023-09-09',
                     '2023-09-10','2024-09-30','2024-10-01'):
            answer=model.inspect(self.db,'1605400001',date,'Китай')
            self.assertIsNone(answer['total'])
            if '2023-09-10'<=date<='2024-09-30':
                self.assertTrue(answer['componentOnly'])
                self.assertEqual(answer['rule']['note'],'79')
            else:self.assertEqual(answer['status'],'blocked')

    def test_verified_anchors_for_active_trade_defense(self):
        live={m['case']:[m['end'],m['codes'],m['card']] for m in self.db['measures'].values()
              if m['kind']=='trade-defense' and m['applicable']}
        self.assertEqual(len(live),27)
        self.assertEqual(live,nt.FILES['defense'])

    def test_horizon_and_last_day_are_inclusive(self):
        expected=[('3901209009','2027-02-24'),('8429110090','2027-02-25'),('8415200002','2027-02-28')]
        self.assertEqual(watch.deadline_alert('2027-01-01'),'')
        events=watch.dated_rules('2027-01-01')['events']
        self.assertEqual([(r['codes'][0],r['through']) for r in events],expected)
        self.assertEqual([x['case'] for x in events if 'case' in x and not x['changesDeadline']],['AD-33','AD-17'])
        for code,end in expected:
            self.assertNotIn(code,watch.deadline_alert(shift(end,-15)))
            for offset in (-14,-1,0):
                stamp=shift(end,offset)
                self.assertIn(code,watch.deadline_alert(stamp))
                self.assertIn(watch.deadline_alert(stamp),pulse.deadlines(dict(day=stamp)))
            self.assertNotIn(code,watch.deadline_alert(shift(end)))
        for link in ['399/6391','463/10706','166/10979','166/10978','447/9914']:
            self.assertIn('https://docs.eaeunion.org/documents/'+link+'/',pulse.deadlines(dict(day='2027-01-01')))
        self.assertIn('акциз',watch.deadline_alert('2027-12-31'))
        self.assertIn('утильсбор',watch.deadline_alert('2030-12-17'))

    def test_no_silent_removal_or_renewal_after_review(self):
        locks=read(ROOT/'data/published-locks.json.gz')
        snap=read(ROOT/'tests/fixtures/eec-register.json.gz')
        rows={r[0]:r for group in snap['pages'] for r in group}
        for sid,through in [('AD-33','2027-02-24'),('AD-17','2027-02-25')]:
            clock=lambda t:t+'T06:00:00+00:00'
            snap['readAt']=clock(through)
            known=register.summarize(snap,through)
            self.assertTrue(known[sid]['applied'])
            later=shift(through)
            snap['readAt']=clock(later)
            self.assertRaisesRegex(Refuse,'Проверьте продление',register.summarize,snap,later)
            self.assertNotIn(sid,pulse.record_note('trade',dict(checked=clock(through)),None))
            self.assertIn(sid,pulse.record_note('trade',dict(checked=clock(later)),None))
            saved=rows[sid][5]
            rows[sid][5]='01.10.2028'
            extended=register.summarize(snap,later)
            self.assertIn('end',register.against_catalogue(extended,self.db,locks)[sid])
            rows[sid][5]=saved
            rows[sid][-1]='Не применяется'
            snap['active']-=1
            snap['closed']+=1
            closed=register.summarize(snap,later)
            self.assertIn('applied',register.against_catalogue(closed,self.db,locks)[sid])


class NearDateJournal(Work):
    def test_alert_survives_failed_source_without_redating_edition(self):
        self.stamp()
        day='2027-02-10'
        self.run_checks(('tax',),at=day+'T04:10:00+00:00',epoch=day,start={})
        manifest=raw(dict(date='2026-12-21',release=1,codes=1,head=HEAD,sync=dailylog.last_report(self.home)))
        who=dict(WHO,start=day+'T04:00:00+00:00')
        display=sitebadge.payload(who,manifest,None)
        self.assertEqual(display['deadlineAlert'],watch.deadline_alert(day))
        self.assertIn('AD-33',display['deadlineAlert'])
        self.assertNotIn('AD-17',display['deadlineAlert'])
        self.assertEqual(display['date'],'2026-12-21')
        api=decode(source_status.build(who,manifest))
        self.assertFalse(api['deadlines']['automatic'])
        self.assertEqual([r.get('case') for r in api['deadlines']['events'] if r['warn']],['AD-33'])
        self.assertIsNone(api['check']['confirmedFor'])
