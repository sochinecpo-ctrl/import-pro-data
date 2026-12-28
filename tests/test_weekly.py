"""Isolated tests for the supplementary printed-edition signal and evidence labels."""
from copy import deepcopy
from unittest import TestCase
from unittest.mock import patch
from libipro.core import Refuse
from libipro import weekly as w,standby as s,federal as f

DAY='2026-12-28'
def issue():
    return [dict(n=2,title='№ 49 от 7 декабря 2026 г. (Часть IV)',
            pages=[[['Постановление','04.12.2026','1601','Заголовок документа',7],
                    ['Распоряжение','05.12.2026','24-р','',8]]])]
def feed():
    return dict(day=DAY,steps={k:{'state':'error'}for k in s.PRIMARY})
def known():
    return {('Постановление','1601','2026-12-04'):'Заголовок документа',
            ('Распоряжение','24-р','2026-12-05'):''}
def sample():
    return w.analysis(issue(),DAY,known())

class PrintEdition(TestCase):
    def test_official_archive_is_bound(self):self.assertEqual(len(w.archive()),1093)
    def test_same(self):
        a=sample();w.validate(a,feed())
        self.assertEqual([a[k] for k in ['same','paired','total','review','noTitle']],[1,2,2,0,1])
        self.assertNotIn('Заголовок',str(a));self.assertIn('одного выпуска',w.summary(a))
    def test_signal_on_reply(self):
        with patch.object(w,'archive',return_value=known()):
            self.assertEqual(w.signal(feed()['steps'],DAY,issue),sample())
    def test_healthy_primary_requires_no_newspaper(self):
        a=feed();a['steps']['gov']['state']='ok'
        self.assertIsNone(w.signal(a['steps'],DAY,lambda:self.fail('Не запрашивать')))
        w.validate(None,a)
        self.assertRaises(Refuse,w.validate,sample(),a)
    def test_failure_is_separate(self):
        def timeout():raise TimeoutError('no message in output')
        r=w.signal(feed()['steps'],DAY,timeout)
        w.validate(r,feed())
        self.assertEqual(r,{'unavailable':True})
        self.assertIn('нет проверенного',w.summary(r))
    def test_only_matching_ids(self):
        a=w.analysis(issue(),DAY,{})
        self.assertEqual(a['total'],2);self.assertEqual(a['paired'],0)
    def test_multiple_sections(self):
        x=issue()
        x.insert(0,dict(title='№ 49 от 7 декабря 2026 г. (Части I-III)',n=0,pages=[]))
        a=w.analysis(x,DAY,known())
        self.assertEqual(a['parts'],2);w.validate(a,feed())
    def test_different_char(self):
        x=issue()
        x[0]['pages'][0][0][3]='Заголовок документa'
        a=w.analysis(x,DAY,known())
        self.assertEqual(a['review'],1);self.assertEqual(a['same'],0)
        self.assertNotEqual(a['receipt'],sample()['receipt'])
    def test_multi_page(self):
        x=issue()
        rows=[['Постановление','04.12.2026',str(2010+k),'Название',k+1]for k in range(61)]
        x[0].update(n=61,pages=[rows[:50],rows[50:]])
        r=w.analysis(x,DAY,known());w.validate(r,feed())
        self.assertEqual((r['total'],r['pieces']),(61,2))
        x[0]['pages'][0].pop()
        self.assertRaises(Refuse,w.analysis,x,DAY,known())
    def test_tomorrow(self):self.assertRaises(Refuse,w.analysis,issue(),'2026-12-06',known())
    def test_repeated_volume(self):self.assertRaises(Refuse,w.analysis,issue()+issue(),DAY,known())
    def test_mixed_numbers(self):
        x=issue()+issue();x[1]['title']='№ 50 от 7 декабря 2026 г.'
        self.assertRaises(Refuse,w.analysis,x,DAY,known())
    def test_missing_articles(self):
        x=issue();x[0]['pages']=[]
        self.assertRaises(Refuse,w.analysis,x,DAY,known())
    def test_unexpected_field(self):
        x=issue();x[0]['personal']='text'
        self.assertRaises(Refuse,w.analysis,x,DAY,known())
    def test_repeated_document(self):
        x=issue();r=x[0]['pages'][0]
        r[1]=[*r[0][:4],9]
        self.assertRaises(Refuse,w.analysis,x,DAY,known())
    def test_unexpected_date(self):
        x=issue();x[0]['pages'][0][1][1]='30.12.2026'
        self.assertRaises(Refuse,w.analysis,x,DAY,known())
    def test_last_digit(self):
        x=issue();x[0]['pages'][0][1][2]='24-p'
        self.assertRaises(Refuse,w.analysis,x,DAY,known())
    def test_issue_without_rows(self):
        x=issue();x[0].update(n=0,pages=[])
        self.assertRaises(Refuse,w.analysis,x,DAY,known())
    def test_incorrect_number(self):
        x=issue();x[0]['title']='№ 67 от 2 декабря 2026 г.'
        self.assertRaises(Refuse,w.analysis,x,DAY,known())
    def test_articles_out_of_order(self):
        x=issue();x[0]['pages'][0].reverse()
        self.assertRaises(Refuse,w.analysis,x,DAY,known())
    def test_false_receipts(self):
        for k,z in dict(number=False,parts=7,pieces=4,total=0,paired=3,noTitle=2,same=False,review=2,unsafe=0,
                        date='2026-12-29',receipt='1'*63).items():
            with self.subTest(k=k):self.assertRaises(Refuse,w.validate,{**sample(),k:z},feed())
    def test_invalid_errors(self):
        for obj in [{'unavailable':1},{'unavailable':False},None,{},[],{'unavailable':True,'x':1}]:
            with self.subTest(obj=obj):self.assertRaises(Refuse,w.validate,obj,feed())

class Coverage(TestCase):
    def setUp(self):
        self.payload=dict(comparison=None,weekly={'unavailable':True},taxBackup=dict(files={},index=None,fault='timeout'))
        self.report=feed()
    def levels(self):return s.levels(self.payload,self.report)
    def test_no_evidence(self):
        self.assertEqual(self.levels(),{k:'archive'for k in s.PRIMARY})
    def test_never_override_primary(self):
        for v in ['ok','review']:
            for k in s.PRIMARY:self.report['steps'][k]['state']=v
            self.assertEqual(set(self.levels().values()),{'primary'if v=='ok'else'review'})
    def test_supplement_not_a_confirmation(self):
        self.payload.update(weekly=sample(),comparison={'equal':True})
        self.payload['taxBackup']['files'][f.LAW_425]=dict(sha256=f.ANCHORS[f.LAW_425][4],fault=None)
        self.assertEqual(self.levels(),dict(classification='partial',tax='archive',gov='partial',documents='partial'))
    def test_changed_receipt(self):
        self.payload.update(comparison={'equal':False})
        self.payload['taxBackup']['files'][f.LAW_425]=dict(sha256='1'*64,fault=None)
        self.assertEqual(self.levels()['documents'],'review')
        self.assertEqual(self.levels()['classification'],'review')
    def test_no_file(self):
        self.payload['taxBackup']['files'][f.LAW_425]=dict(sha256=None,fault='timeout')
        self.assertEqual(self.levels()['documents'],'archive')
    def test_tax_card_confirmation_does_not_grant_approval(self):
        self.payload['taxBackup']=dict(index=dict(start='2026-07-01',tax=[
            [t,n,title,x]for n,t,title,x,*_ in f.ANCHORS.values()if title]),fault=None,files={})
        self.assertEqual(self.levels()['tax'],'partial')
        self.payload['taxBackup']['index']['tax'].pop()
        self.assertEqual(self.levels()['tax'],'review')
