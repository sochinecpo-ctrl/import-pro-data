"""Boundary tests use every bounded row, including those in a split note."""
from collections import Counter
import copy
import subprocess
from unittest import TestCase
from libipro import annex13, code_holds, ledger, model, period_watch as w, public_card
from libipro import sitebadge as sb, distribute, portable, pulse, tariff_notes
from libipro.core import ROOT, Refuse, read, shift, raw, text, ru, digest


class Calendar(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db=read(ROOT/'data/embedded.json.gz')

    def test_full_inventory_is_not_just_future_dates(self):
        before=digest(self.db)
        rows=w.inventory(self.db,'2027-01-01')
        self.assertEqual(before,digest(self.db))
        tariff=[r for r in rows if r['kind']=='duty']
        self.assertEqual(len(tariff),1064)
        self.assertEqual(len({r['code'] for r in tariff}),1063)
        self.assertEqual([r['end'] for r in tariff if r['code']=='7606129203'],['2022-09-30','2023-02-28'])
        self.assertEqual(Counter(r['phase'] for r in tariff),dict(past=967,within=97))
        self.assertEqual(Counter(r['kind'] for r in rows if r['kind']!='duty'),
                         {'trade-defense':46,'excise':168,'recycling':1})
        self.assertEqual([(r['key'],r['end']) for r in rows if '2027-01-01'<=r['end']<='2027-04-01'],
                         [('AD-33','2027-02-24'),('AD-17','2027-02-25'),('100','2027-02-28')])
        expected={r['code']:(r['key'],r['start'],r['end']) for r in tariff if r['end']>=w.CUT}
        self.assertEqual(dict((k,tuple(v)) for k,v in w.MAP.items()),expected)
        self.assertEqual(len(expected),102)
        self.assertEqual({k for k,x in expected.items() if x[2]=='2026-12-31'},set(code_holds.TERMS))
        for key,note in w.WINDOWS.items():
            self.assertEqual(note[1],self.db['notes'][note[0]]['page'])
            self.assertTrue(w.source(key)['decisions'])

    def test_both_edges_of_every_period(self):
        for k,item in self.db['items'].items():
            for row in item['rates']:
                if not row['end']: continue
                self.assertFalse(model.check_period(row,shift(row['start'],-1)),k)
                self.assertTrue(model.check_period(row,row['start']),k)
                self.assertTrue(model.check_period(row,row['end']),k)
                self.assertFalse(model.check_period(row,shift(row['end'])),k)

    def test_no_reversion_after_deadline_across_output_paths(self):
        for k,(_,_,_,end,_) in w.WINDOWS.items():
            after=shift(end)
            copydb=dict(self.db,asOf=after)
            reason=code_holds.term_hold(k,after)
            if k==annex13.CELLULOSE:
                self.assertEqual(reason,annex13.WARNING)
                self.assertEqual(code_holds.term_hold(k,end),reason)
            else:
                self.assertEqual(code_holds.term_hold(k,end),'')
                self.assertIn(ru(end),reason,k)
                self.assertIn('документ',reason)
            for date in (after,'',None,'2027-02-29'):
                self.assertTrue(code_holds.reason(k,date,{'notes':[],'rates':[]}),k)
            self.assertEqual(ledger.view(copydb,k)[0],'Нужна проверка')
            card=public_card.Catalogue(copydb,{},None).card(k)
            self.assertEqual(card['status'],'hold',k)
            for field in ('total','declarationRate','rateAtSnapshot'):self.assertIsNone(card[field],k)
            for verified in (False,True):
                quote=model.inspect(copydb,k,after,'Китай',verified_only=verified)
                self.assertEqual(quote['status'],'blocked')
                self.assertEqual(quote['reason'],reason)
                self.assertIsNone(quote['total'])
                self.assertNotIn('rule',quote)

    def test_reject_silent_removal_and_synchronised_redating(self):
        code='8415200002'
        collapse=copy.deepcopy(self.db['items'][code])
        collapse['rates']=collapse['rates'][:1]
        collapse['notes']=[]
        self.assertRaises(Refuse,tariff_notes.verify,code,collapse,self.db)
        for when in ('2027-02-27','2027-03-31','2026-01-31'):
            db=dict(self.db,notes=copy.deepcopy(self.db['notes']))
            row=copy.deepcopy(self.db['items'][code])
            db['notes']['100']['periods'][0][1]=row['rates'][1]['end']=when
            self.assertTrue(w.changed(code,row))
            self.assertRaises(Refuse,tariff_notes.verify,code,row,db)
        self.assertTrue(w.changed('0000000000',self.db['items'][code]))

    def test_exact_90_day_horizon_and_end_day(self):
        self.assertIsNone(w.calendar(None))
        self.assertFalse(w.calendar('2026-11-29')['upcoming'][-1]['through']=='2027-02-28')
        self.assertEqual(w.calendar('2026-11-30')['upcoming'][-1]['through'],'2027-02-28')
        self.assertEqual(w.calendar('2027-01-01')['upcoming'],
                         [dict(through='2027-02-28',codes=['8415200002'])])
        self.assertEqual(w.calendar('2027-02-28')['upcoming'][0]['through'],'2027-02-28')
        self.assertEqual(w.calendar('2027-03-01')['upcoming'][0]['through'],'2027-04-30')
        self.assertEqual(w.calendar('2031-01-01')['past'],102)
        self.assertEqual(w.calendar('2031-01-01')['upcoming'],[])
        self.assertEqual(len(code_holds.holds_for('2031-01-01')),104)
        self.assertLess(len(raw(code_holds.holds_for('2031-01-01'))),42000)
        self.assertRaises(Refuse,w.calendar,'2027-02-29')
        self.assertRaises(Refuse,w.phase,'2027-03-01','2027-02-28','2027-01-01')
        self.assertRaises(Refuse,w.phase,'2027-02-29','2027-03-01','2027-01-01')

    def test_receipts_explain_scope_without_amount(self):
        notice=w.summary(self.db,'2027-01-01')
        for item in ('1064','1063','215','3901209009','8429110090','8415200002'):
            self.assertIn(item,notice)
        self.assertNotIn('5402190001',notice)
        self.assertNotIn('₽',notice)
        rendered=pulse.deadlines({'day':'2027-01-01'})
        for word in ('8415200002','28.02.2027','100С','стр. 6','https://docs.eaeunion.org/documents/447/9914/'):
            self.assertIn(word,rendered)
        self.assertNotIn('5402190001',rendered)
        self.assertNotIn('8%',rendered)
        self.assertNotIn('8415200002',pulse.deadlines({'day':'2027-03-01'}))
        late=pulse.record_note('tariff',{'checked':'2027-02-28T21:00:00+00:00'},None)
        self.assertIn('8415200002',late)
        self.assertIn('28.02.2027',late)
        self.assertEqual(pulse.deadlines(None),'')

    def test_new_pin_only_accepts_the_complete_delta(self):
        initial=distribute.program(ROOT/'dist')[0].read_bytes()
        old=sb.restrict_periods(sb.local_day(initial))
        out=sb.restrict_calendar(old)
        self.assertEqual(sb.restrict_calendar(out,True),old)
        self.assertRaises(Refuse,sb.restrict_calendar,sb.local_day(initial))
        self.assertRaises(Refuse,sb.restrict_calendar,out)
        self.assertRaises(Refuse,sb.restrict_calendar,out.replace(b'2027-02-28',b'2027-12-28'),True)
        self.assertIn(w.EDITS[0],portable.edits(b'{}')[0][-1])
        self.assertTrue(all(x in portable.edits(b'{}')[0][-1] for x in w.EDITS))

    def test_online_and_offline_javascript_deadlines(self):
        def guards(page):
            s=page.decode()
            return (s[s.index('const scope39='):s.index('function tariffHold13(')]+'\n'+
                    s[s.index('function findRate(db,c,d){'):s.index('function observedEntry13(')])
        base=sb.display_units(sb.local_day(distribute.program(ROOT/'dist')[0].read_bytes()))
        js=guards(sb.restrict_calendar(sb.restrict_periods(base)))
        self.assertEqual(js,guards(portable.rewrite(base,b'{}')))
        js+='\nconst rows='+text([
            [k,v[3],shift(v[3]),ru(v[3])] for k,v in w.WINDOWS.items()])+'\n'
        js+='\nconst db='+text(dict(asOf=w.CUT,items={k:self.db['items'][k] for k in w.WINDOWS},
                   notes=self.db['notes'],documents=self.db['documents']))+'\n'
        js+=r"""
const assert=require('node:assert/strict')
const cleanTN40=k=>String(k).replace(/[\s.]/g,'')
const date18=d=>/^\d{4}-\d\d-\d\d$/.test(d)&&Number.isFinite(Date.parse(d))&&new Date(d).toISOString().slice(0,10)===d
const Price41={warning:()=>''}
function observedEntry13(){throw Error('A blocked row reached the rate selector')}
for(const [k,end,after,display] of rows){
 assert.equal(findRate(db,k,after),null)
 assert.equal(noteReason91(db,k),'')
 const expect=k==='3912398500'?'108':display
 for(const c of [k,k.slice(0,4)+' '+k.slice(4),k.split('').join('.')]){
  if(k!=='3912398500')assert.equal(annexIssue13(c,end,[]),'')
  for(const date of [after,'',null,'2027-02-29','2031-01-01'])assert.ok(annexIssue13(c,date,[]).includes(expect),k)
 }
 const old=db.items[k]
 db.items[k]={...old,rates:old.rates.slice(0,1),notes:[]}
 assert.match(noteReason91(db,k),/закрыт/)
 assert.equal(findRate(db,k,end),null)
 db.items[k]=old
}
assert.equal(annexIssue13('8517130000','2031-01-01',[]),'')
"""
        result=subprocess.run(['node','-'],input=js,text=True,capture_output=True,timeout=15)
        self.assertEqual(result.returncode,0,result.stderr[-640:])
