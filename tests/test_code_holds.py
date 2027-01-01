"""Focused quarantine, independent of network failure, date mismatch or origin."""
import copy
import subprocess
import unittest
from libipro import annex13, code_holds as h, dailylog, fee_scope as f, ledger, model, public_card as cards
from libipro import sitebadge as sb, source_status as api, pulse, portable
from libipro.core import ROOT, P, raw, read, digest, Refuse, sha, decode
from tests.test_cloud import Work,DAY,HEAD
from tests.test_sitebadge import WHO

EXPECTED={'2830100000','3906909003','3912398500','6302210000','8408209904'}
JAN='2027-01-01'


class MonetaryHolds(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base=read(ROOT/'data/embedded.json.gz')
        cls.loaded=dict(cls.base,items=dict(cls.base['items']),asOf=JAN)
        old=cls.loaded['items'].pop(f.OLD)
        for k in f.NEW:
            item=copy.deepcopy(old)
            for r in item['rates']:r['codes']=[k]
            cls.loaded['items'][k]=item

    def test_source_cutoffs_and_all_codes(self):
        index=read(ROOT/'libipro/period-index.json')
        ended={k:a for a in index['notes'] if a[3]==h.THROUGH for k in a[5]}
        self.assertEqual(set(ended),EXPECTED)
        self.assertEqual(set(h.TERMS),set(ended))
        for code,entry in ended.items():
            rec=h.term_record(code)
            self.assertEqual(self.base['items'][code]['notes'],[rec['note']])
            self.assertTrue(any(r.get('end')==h.THROUGH and r.get('note')==entry[0]
                                for r in self.base['items'][code]['rates']))
            act=index['acts'][entry[4][0]]
            self.assertEqual(rec['decision'],'https://docs.eaeunion.org/documents/'+act[0]+'/')
            self.assertEqual(rec['number'],act[1])
            self.assertRegex(rec['sha256'],r'^[0-9a-f]{64}$')
            proof=self.base['documents'].get('act'+entry[4][0])
            if proof:self.assertEqual(rec['sha256'],proof['sha256'])
        self.assertEqual([k for k in sorted(annex13.REMOVED) if self.base['items'].get(k,{}).get('notes')],
                         [annex13.CELLULOSE])

    def test_no_previous_day_regression(self):
        for k in self.base['items']:
            item=self.base['items'][k]
            expected=annex13.reason(k,self.base['asOf'],item) or f.hold(k,self.base['asOf'])
            self.assertEqual(h.reason(k,self.base['asOf'],item),expected,k)
        for k in h.ADDITIONAL:
            self.assertFalse(h.reason(k,h.THROUGH))
            self.assertEqual(h.reason(k,JAN),h.EXPIRED)
        self.assertEqual(h.reason(annex13.CELLULOSE,h.THROUGH),annex13.WARNING)
        self.assertEqual(h.reason(annex13.CELLULOSE,JAN),annex13.WARNING)
        self.assertEqual(h.reason(annex13.INK,JAN),annex13.CHANGE)
        self.assertEqual(h.reason(f.OLD,JAN),f.RETIRED)

    def test_narrow_set_even_if_a_note_disappears(self):
        before=digest(self.loaded)
        for key in self.loaded['items']:
            reason=h.reason(key,JAN,{'notes':[],'rates':[]})
            self.assertEqual(bool(reason),key in EXPECTED.union(f.NEW),key)
        self.assertEqual(digest(self.loaded),before)

    def test_no_component_for_quarantined_items_in_any_override(self):
        for k in (*h.TERMS,*f.NEW):
            for origin in ('*','Китай','Беларусь','Не знаю'):
                for verified in (True,False):
                    with self.subTest(code=k,origin=origin,verified=verified):
                        result=model.inspect(self.loaded,k,JAN,origin,verified_only=verified,known_on=JAN)
                        self.assertEqual(result['status'],'blocked')
                        self.assertNotIn('rule',result)
                        self.assertIsNone(result['total'])
                        if origin!='Не знаю':self.assertEqual(result['reason'],h.reason(k,JAN))

    def test_no_payment_or_snapshot_rate_in_catalogue(self):
        cat=cards.Catalogue(self.loaded,{},None)
        for k in (*h.TERMS,*f.NEW):
            card=cat.card(k)
            self.assertEqual(card['status'],'hold')
            self.assertFalse(card['advisory']['automatic'])
            for field in ('declarationRate','rateAtSnapshot','total'):
                self.assertIsNone(card[field])
            self.assertEqual(ledger.view(self.loaded,k)[0],'Нужна проверка')

    def test_invalid_dates_or_stale_note_metadata_cannot_unlock(self):
        for k in (*h.TERMS,*f.NEW):
            for s in ('',None,'2027-02-29','01.01.2026','2028-02-29'):
                self.assertTrue(h.reason(k,s,{'notes':[],'rates':[]}))
        self.assertEqual(len(h.holds_for('2026-12-26')),1)
        self.assertEqual(len(h.holds_for('2026-12-27')),3)
        self.assertEqual(len(h.holds_for('2026-12-31')),3)
        self.assertEqual(len(h.holds_for(JAN)),7)

    def test_separate_pin_before_and_after_hold(self):
        # The approved day script is still required before these two edits.
        from libipro import distribute
        original=distribute.program(ROOT/'dist')[0].read_bytes()
        old=sb.local_day(original)
        new=sb.restrict_periods(old)
        self.assertEqual(sb.restrict_periods(new,True),old)
        self.assertEqual(sb.local_day(old,True),original)
        self.assertEqual(decode(sb.PIN.findall(old)[0])[2],sb.DAY_NEW)
        self.assertEqual(decode(sb.PIN.findall(new)[0])[2],sb.PERIOD_STOP)
        self.assertEqual(tuple(portable.edits(b'{}')[0][-1][-2:]),h.EDITS)
        for x,y in h.EDITS:
            self.assertRaises(Refuse,sb.restrict_periods,old.replace(x.encode(),y.encode()))
            self.assertRaises(Refuse,sb.restrict_periods,new.replace(y.encode(),x.encode()),True)
        self.assertRaises(Refuse,sb.restrict_periods,new.replace(b"day>'2026-12-31'",b"day>'2027-12-31'"),True)

    def test_date_scope_in_browser_adapter(self):
        from libipro import annex13_ui
        js=annex13_ui.JS.split('const scope39=',1)[1]
        js='const scope39='+js[:js.index('function tariffHold13(')]
        self.assertEqual(js.count(h.BEFORE),1)
        js=js.replace(h.BEFORE,h.AFTER)
        js+=r"""
const assert=require('node:assert/strict')
const date18=d=>/^\d{4}-\d\d-\d\d$/.test(d)&&Number.isFinite(Date.parse(d))&&new Date(d).toISOString().slice(0,10)===d
const cleanTN40=c=>String(c).replace(/[\s.]/g,'')
for(const c of ['2830100000','3906909003','6302210000','8408209904']){
 assert.equal(annexIssue13(c,'2026-12-31',[]),'')
 for(const d of ['2027-01-01','2027-02-29','2028-01-01',null,undefined,''])
  for(const v of [c,c.slice(0,4)+' '+c.slice(4)])assert.match(annexIssue13(v,d,[]),/закрыт/)
}
assert.match(annexIssue13('3912398500','2027-01-01',[]),/108/)
assert.match(annexIssue13('3215110000','2027-01-01',[]),/заменён/)
assert.equal(annexIssue13('8517130000','2027-01-01',[]),'')
for(const c of ['8544700001','8544700009'])assert.match(feeHold39(c,'2027-01-01'),/сбор/)
"""
        result=subprocess.run(['node','-'],input=js,text=True,capture_output=True,timeout=15)
        self.assertEqual(result.returncode,0,result.stderr[:360])


class BlockDates(Work):
    def setUp(self):
        super().setUp()
        self.stamp()

    def sample(self,missing=(),alert=()):
        self.run_checks(missing,alert=alert,start={})
        j=dailylog.last_report(self.home)
        m=raw(dict(date=DAY,release=1,codes=1,head=HEAD,sync=j))
        return decode(api.build(WHO,m)),j

    def test_references_are_distinct_from_financial_evidence(self):
        summary,_=self.sample(('classification','practice'))
        self.assertIsNone(summary['check']['confirmedFor'])
        self.assertEqual(summary['coverage']['shipment']['checkedFor'],DAY)
        self.assertEqual([k for k,row in sorted(summary['sections'].items()) if row['role']=='reference'],
                         ['classification','practice'])
        self.assertEqual(summary['usage'],'reference-only')

    def test_all_failures_change_only_their_block(self):
        for key in dailylog.STEPS:
            summary,j=self.sample((key,))
            self.assertEqual(summary['check']['pending'],[key])
            for b in summary['blocks']:
                self.assertEqual(b['confirmedFor'],None if key in b['sources'] else DAY)
            for field in ('duty','vat','excise','fee','shipment'):
                item=summary['coverage'][field]
                self.assertEqual(item['pending'],[key] if key in item['required'] else [])
            if key=='tax':
                self.assertIn('Для НДС',pulse.block_dates(j))
                for scope in ('vat','excise','fee','shipment'):
                    self.assertIsNone(summary['coverage'][scope]['checkedFor'])

    def test_references_after_a_split_stay_reference_only(self):
        doc,j=self.sample(('classification','tax','gov','documents'),('tariff','trade'))
        self.assertEqual({b['id']for b in doc['blocks'] if b['confirmedFor']},
                         {'rates','restrictions','conditions','decisions'})
        self.assertEqual(doc['coverage']['duty']['pending'],['tariff','trade'])
        self.assertEqual(doc['coverage']['vat']['pending'],['tariff','trade','tax','gov','documents'])
        self.assertEqual(doc['edition']['alarmAfter'],'2026-12-28T02:00:00+03:00')
        self.assertNotIn('НДС',pulse.block_dates(None))
        self.assertIn('Даты сверки',pulse.block_dates(j))
