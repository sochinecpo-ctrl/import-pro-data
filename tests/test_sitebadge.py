"""Synthetic release receipts. The UI does not approve any rule or persist input."""
from pathlib import Path
from unittest import TestCase
from libipro.core import raw,decode,sha,Refuse
from libipro import sitebadge as sb,dailylog as dl
from tests.test_cloud import Work,HEAD,DAY
from copy import deepcopy

WHO={'run':733,'attempt':1,'start':'2026-12-27T03:02:01+00:00','operation':'update','event':'workflow_dispatch'}
PIN=raw([[i+1,sha(bytes(i+1))] for i in range(6)])
DOC=b'<!doctype html><html lang="ru"><body><script>const expected='+PIN+b'\n</script><div id="shell"></div>\n</body></html>\n'

class RetryClock(TestCase):
    def setUp(self):
        self.t=lambda t:'2026-12-28T'+t+':00+00:00'
        self.base={'status':'error','steps':{'tax':{'checked':self.t('16:40')},'gov':{'checked':self.t('16:42')}},
                   'attempt':2,'trace':{'sha256':'a'*64},'at':self.t('18:30')}
        self.events=[dict(at=self.t('17:28'),attempt=3),dict(at=self.t('18:30'),attempt=4)]

    def test_late_contacts(self):
        from libipro import pulse
        view=sb.retry_rounds(self.base,self.events)
        self.assertEqual(view,dict(full=2,last=4,finished=self.t('16:42'),at=self.t('18:30'),trace='a'*64))
        contact,label=pulse.last_contact(self.base,{'rounds':view})
        self.assertEqual(contact,self.t('18:30'))
        for part in ('4 из 4','№ 2','19:42'):self.assertIn(part,label)
        self.assertNotIn('попытка 2 из 4',label)

    def test_no_newer_contacts(self):
        self.assertIsNone(sb.retry_rounds(self.base,[]))
        self.assertIsNone(sb.retry_rounds(dict(self.base,attempt=4),self.events))
        from libipro import pulse
        self.assertEqual(pulse.last_contact(None,None),(None,'Журнал не получен'))
        self.assertIn('попытка 2 из 4',pulse.last_contact(self.base,None)[1])

    def test_first_attempt_and_recovery(self):
        seen=[dict(at=self.t('16:43'),attempt=2),*self.events]
        self.assertEqual(sb.retry_rounds(dict(self.base,attempt=1),seen)['last'],4)
        self.assertIsNone(sb.retry_rounds(dict(self.base,status='published',attempt=4),seen))

    def test_disallow_missing_or_reversed_attempts(self):
        for rows in (self.events[1:],self.events[::-1],[self.events[0]]*2):
            with self.assertRaises(Refuse):sb.retry_rounds(self.base,rows)
        for change in (dict(at=self.t('18:29')),dict(status='published'),dict(status='review')):
            with self.assertRaises(Refuse):sb.retry_rounds({**self.base,**change},self.events)

class Display(Work):
    def setUp(self):
        super().setUp()
        self.stamp()
        self.run_checks(['classification','tax','gov','documents'],alert=['trade'],start={})
        self.log=dl.last_report(self.home)
        self.m=dict(date='2026-12-21',release=1,codes=5,head=HEAD,sync=self.log)
        self.data=raw(self.m)
    def frame(self,who=None,manifest=None,backup=None,html=DOC):
        return sb.insert(html,who or WHO,manifest or self.data,backup)
    def test_reversible(self):
        b=self.frame()
        self.assertIn(b'id="iproSourceReceipt"',b)
        self.assertIn(b'id="iproSourceDisplay"',b)
        self.assertIn(sha(self.data).encode(),b)
        self.assertEqual(sb.strip(b,self.data,None,WHO),DOC)
        self.assertEqual(sb.strip(b,self.data,None),DOC)
        self.assertEqual(sb.strip(DOC,self.data,None),DOC)
        self.assertEqual(self.frame(),b)
    def test_omits_values_outside_display_contract(self):
        b=self.frame(dict(WHO,extra='hidden operator note'),raw(dict(self.m,ignored='hidden data')))
        self.assertNotIn(b'hidden operator note',b)
        self.assertNotIn(b'hidden data',b)
        self.assertNotIn(b'private raw',b)
        self.assertNotIn(b'raw terms',b)
        self.assertNotIn(b'local-test',b)
    def test_hold_is_visible(self):
        q=sb.payload(WHO,self.data,None)
        self.assertEqual(q['passed'],10)
        self.assertEqual(len(q['issues']),5)
        self.assertEqual({z['key']:z['state'] for z in q['issues']},
                         {k:p['state'] for k,p in self.log['steps'].items() if p['state']!='ok'})
        self.assertEqual(next(z['state'] for z in q['issues'] if z['key']=='classification'),'error')
        self.assertEqual(q['day'],DAY)
        self.assertEqual(q['date'],'2026-12-21')
        self.assertIsNone(q['backup'])
        self.assertIsNone(q['reserve'])
        self.assertEqual(q['source']['event'],'workflow_dispatch')
        self.assertEqual(q['source']['operation'],'update')
    def test_all_sections_checked_never_equates_to_approval(self):
        self.run_checks(start={})
        p=dl.last_report(self.home)
        # A full receipt for a different date or tariff cannot label this site current.
        self.assertRaises(Refuse,sb.payload,WHO,raw(dict(self.m,sync=p)),None)
        q=sb.payload(WHO,raw(dict(self.m,date=p['day'],codes=p['steps']['tariff']['count'],sync=p)),None)
        self.assertEqual(q['passed'],15)
        self.assertFalse(q['issues'])
        self.assertNotIn('approved',q)
        self.assertNotIn('legal',q)
    def test_no_sync_report(self):
        m=raw({k:v for k,v in self.m.items() if k!='sync'})
        q=sb.payload(dict(WHO,operation='rollback'),m,None)
        self.assertIsNone(q['day'])
        self.assertIsNone(q['passed'])
        self.assertEqual(sb.strip(self.frame(dict(WHO,operation='rollback'),m),m,None),DOC)
    def test_rendering_mutations(self):
        b=self.frame()
        for a,c in [(b'id="iproSourceDisplay"',b''),
                    (sha(self.data).encode(),b'0'*64),
                    (b'"passed":10',b'"passed":15'),
                    (b'"run":733',b'"run":744'),
                    (b'role',b'word'),
                    (b'workflow_dispatch',b'schedule'),
                    (b'</body>',b'x</body>')]:
            with self.subTest(piece=a):
                edit=b.replace(a,c,1)
                self.assertNotEqual(b,edit)
                with self.assertRaises(Refuse):sb.strip(edit,self.data,None,WHO)
    def test_block_missing(self):
        with self.assertRaises(Refuse):sb.strip(DOC,self.data,None,WHO)
    def test_cannot_attach_twice(self):
        with self.assertRaises(Refuse):self.frame(html=self.frame())
    def test_payload_not_transferable(self):
        b=self.frame()
        with self.assertRaises(Refuse):sb.strip(b,raw(dict(self.m,release=8)),None)
        with self.assertRaises(Refuse):sb.strip(b,self.data,None,dict(WHO,run=42))
        with self.assertRaises(Refuse):sb.strip(b,self.data,raw({}),WHO)
    def test_only_hosted_actions(self):
        for k,v in [('event','push'),('run',True),('attempt',0),('run',-1),('attempt','1'),
                    ('operation','</script>'),('start','<button>'),('start',None),('run',10**19)]:
            with self.subTest(name=k,value=v),self.assertRaises(Refuse):self.frame(dict(WHO,**{k:v}))
    def test_schedule_can_only_update(self):
        for op in ('rollback','redeploy','review'):
            with self.subTest(op=op),self.assertRaises(Refuse):self.frame(dict(WHO,operation=op,event='schedule'))
    def test_disallows_mismatched_report(self):
        for k,v in [('date','2026-02-31'),('head','0'*64),('release',0),('codes',True),('simulation',True)]:
            with self.subTest(k=k),self.assertRaises(Refuse):self.frame(manifest=raw(dict(self.m,**{k:v})))
    def test_same_run_rebuild_canonical(self):
        for op in ('update','review','redeploy','rollback'):
            who=dict(WHO,operation=op);site=self.frame(who)
            with self.subTest(op=op):
                self.assertEqual(sb.strip(site,self.data,None,who),DOC)

    def test_summary_allowance_excludes_untrusted_lengths(self):
        self.assertEqual(sb.receipt_limit(None),16000)
        for bad in (None,b'',{'bytes':24000},'x'*4000,bytearray(1234),b'x'*24001):
            self.assertEqual(sb.receipt_limit(None,bad),16000)
        # Reproduce the size of the fourth run with one earlier day and
        # test that only the externally supplied reserve changes its budget.
        days={'past':[dict(name='x'*315)]}
        self.assertEqual(sb.receipt_limit(days),16328)
        self.assertLess(16328,16261+100)
        self.assertGreater(sb.receipt_limit(days,b'x'*9000),16261+100)
        many={'past':['x'*1500]*60}
        self.assertEqual(sb.receipt_limit(many,b'x'*24000),76000)
        self.assertEqual(sb.receipt_limit({'past':['x']*61},b'x'*24000),40000)

    def test_receipt_byte_budget_does_not_trust_a_larger_report(self):
        for b in (b'x'*20000,raw({'officialRelease':True,'more':'x'*18000}),b' '*24001):
            with self.subTest(length=len(b)),self.assertRaises(Refuse):self.frame(backup=b)
        doc=self.frame()
        start=doc.partition(sb.OPEN)[0]+sb.OPEN
        note,sep,after=doc.partition(sb.OPEN)[2].partition(sb.LOAD)
        changed=start+raw(dict(decode(note),reserve={'more':'x'*17500}))+sep+after
        with self.assertRaises(Refuse):sb.strip(changed,self.data,None)

    def test_no_unverified_reserves(self):
        with self.assertRaises(Refuse):self.frame(backup=raw({'officialRelease':True}))
    def test_no_missing_root(self):
        for x in (b'example',DOC+DOC):
            with self.subTest(x=x),self.assertRaises(Refuse):self.frame(html=x)

    def test_previous_six_scripts_preserved(self):
        site=self.frame()
        pins=decode(sb.PIN.findall(site)[0])
        self.assertEqual(len(pins),8)
        self.assertEqual(pins[:6],decode(PIN))
        self.assertEqual(sb.strip(site,self.data,None,WHO),DOC)
        for index in (6,7):
            b=site.replace(pins[index][1].encode(),b'0'*64)
            with self.subTest(index=index),self.assertRaises(Refuse):sb.strip(b,self.data,None,WHO)
    def test_unknown_boot_shape_fails(self):
        for q in (b'[]',raw(decode(PIN)[:5]),raw(decode(PIN)+decode(PIN)[:1])):
            with self.subTest(q=q),self.assertRaises(Refuse):self.frame(html=DOC.replace(PIN,q))

class DisplayUnits(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old=(Path(__file__).resolve().parents[1]/'docs/index.html').read_bytes()
        cls.new=sb.display_units(cls.old)

    def test_short_chain_is_reversible(self):
        result=sb.local_day(self.old)
        self.assertEqual(result.count(sb.PATH_TO),1)
        self.assertNotIn(sb.PATH_FROM,result)
        self.assertIn(sb.PATH_FROM,self.old)
        self.assertEqual(sb.local_day(result,True),self.old)
        for page,rev,marker in ((self.old,False,sb.PATH_FROM),(result,True,sb.PATH_TO)):
            with self.assertRaises(Refuse):sb.local_day(page.replace(marker,b'other',1),rev)
            with self.assertRaises(Refuse):sb.local_day(page.replace(marker,marker*2,1),rev)

    def test_restores_full_original(self):
        self.assertNotEqual(self.new,self.old)
        self.assertEqual(sb.display_units(self.new,reverse=True),self.old)

    def test_display_script_only(self):
        old=decode(sb.PIN.findall(self.old)[0])
        new=decode(sb.PIN.findall(self.new)[0])
        self.assertEqual([len(old),len(new)],[6,6])
        self.assertEqual(old[:5],new[:5])
        self.assertEqual(old[-1],sb.DISPLAY_OLD)
        self.assertEqual(new[-1],sb.DISPLAY_NEW)
        self.assertEqual(self.new.split(sb.STOP)[1],self.old.split(sb.STOP)[1])


    def test_destinations_are_explained_before_download(self):
        doc=self.new.decode('utf8')
        menu=doc.split("modal58('Скачать расчёт',",1)[1].split('Exchange25.controls()',1)[0]
        for action,words in {
            'xlsx':('артикулы','марки','курсы'),
            'pdf':('артикулами','марками'),
            'brief27':('без списка товаров','условия'),
            'json':('имена файла и листа','цены')
        }.items():
            hint=menu.split("actionCard('"+action+"'",1)[1].split(')+',1)[0]
            for token in words:self.assertIn(token,hint)
        self.assertIn('Фильтры не меняют состав файла',menu)
        self.assertIn('артикулы, марки и платежи',doc)

    def test_rate_text_only(self):
        for before,after in sb.LABELS:
            self.assertEqual(self.old.count(before.encode()),1)
            self.assertEqual(self.new.count(after.encode()),1)
        for code in (b"check(use===f.source,'different')",b'e.inputs.rate',b'e?.inputs?.rate',b'parseDutyText(tariff(p,S))'):
            self.assertGreater(self.old.count(code),0)
            self.assertEqual(self.old.count(code),self.new.count(code))

    def test_refuse_if_unknown(self):
        for page,rev,pin in ((self.old,False,sb.DISPLAY_OLD),(self.new,True,sb.DISPLAY_NEW)):
            for text in (page+sb.START,page+sb.STOP,page.replace(sb.START,b'x',1),page.replace(sb.STOP,b'y',1),
                         page.replace(pin[1].encode(),b'0'*64,1),page.replace(b'const Book31=',b'const book31=',1)):
                with self.subTest(rev=rev,length=len(text)),self.assertRaises(Refuse):sb.display_units(text,rev)
        for text,rev in [(self.old,True),(self.new,False)]:
            with self.assertRaises(Refuse):sb.display_units(text,rev)
