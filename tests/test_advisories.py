"""Fixed, offline checks. A matching bulletin never passes the primary section on its own."""
import unittest,copy,tempfile,types
from pathlib import Path
from libipro.core import Refuse,read,put,sha,digest
from libipro import advisories as n

AT='2026-12-28T12:41:49+00:00'
def fns(url=n.PRAVO,title='Технологический сбор',stamp='приказом Минпромторга России от 13.10.2026 № 5366'):
    return ('<html><h1>'+title+'</h1><div class="page-content__center"><a href="'+url+'">'+stamp+'</a></div></html>').encode()
def record():
    return {'day':AT[:10],'steps':{'trade':{'state':'review','checked':AT,'evidence':sha(b't') }}}
def job():
    rel={'eec-11066':'11066','protect-11066':'11066','eec-11142':'11142','protect-11142':'11142','eec-11136':'11136'}
    return types.SimpleNamespace(trade_alerts=list(rel),trade_references=rel)
class Checks(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory()
        self.addCleanup(self.t.cleanup)
        self.base=Path(self.t.name)
        self.log=record()
        self.fake=job()
    def collect(self):
        n.remember(self.base,self.fake,self.log)
        def fetch(url,*_):
            if url==n.FNS:return fns()
            raise TimeoutError()
        return n.observe(self.base,self.log,fetch,lambda _:None,lambda:AT)
    def test_same_key_in_two_sources(self):
        a=self.collect()
        self.assertEqual(a['group']['count'],5)
        self.assertEqual(len(a['group']['pairs']),3)
        self.assertEqual(a['group']['pairs']['11136'],['eec'])
        self.assertEqual(a['group']['pairs']['11142'],['eec','protect'])
        self.assertIs(a['applied'],False)
        n.validate(self.base,self.log,a)
    def test_unknown_alert_is_counted(self):
        self.fake.trade_alerts.append('remedy-new')
        self.assertEqual(self.collect()['group']['count'],6)
    def test_new_text_never_auto_matches(self):
        self.assertEqual(n.select({'11066':['new']},{'11136':{'name':'Суд'}}),{})
    def test_no_bulletin_for_court(self):
        a=n.projection(['protect-11136'],{'protect-11136':'11136'})
        self.assertEqual(a,{'count':1,'pairs':{}})
    def test_no_alert(self):
        self.log['steps']['trade']['state']='ok'
        self.assertEqual(self.collect()['group'],{'count':0,'pairs':{}})
    def test_no_response(self):
        self.log['steps']['trade']['state']='error'
        a=self.collect()
        self.assertFalse(a['group']['pairs'])
        self.assertEqual(a['results']['11066'],{'state':'noData','digest':None})
    def test_claimed_check_with_missing_bytes(self):
        a=self.collect()
        (self.base/'runs'/'notice-bytes'/sha(fns())).unlink()
        self.assertRaises(Refuse,n.validate,self.base,self.log,a)
    def test_corrupted_bytes(self):
        a=self.collect()
        (self.base/'runs'/'notice-bytes'/sha(fns())).write_bytes(fns()+b' ')
        self.assertRaises(Refuse,n.validate,self.base,self.log,a)
    def test_corrupted_binding(self):
        a=self.collect()
        y=n.proof_file(self.base,self.log);note=read(y)
        note['receipts']['tech']['0'][0]=sha(b'evil')
        put(y,note)
        self.assertRaises(Refuse,n.validate,self.base,self.log,a)
    def test_earlier_evidence(self):
        a=self.collect();a['at']='2026-12-28T11:41:49+00:00'
        self.assertRaises(Refuse,n.check,a,self.log)
    def test_stale(self):
        a=self.collect();a['at']='2026-12-28T22:41:49+00:00'
        self.assertRaises(Refuse,n.check,a,self.log)
    def test_cannot_suppress(self):
        self.collect()
        self.assertRaises(Refuse,n.validate,self.base,self.log,None)
    def test_unrelated_evidence(self):
        a=self.collect()
        self.log['steps']['trade']['evidence']=sha(b'different')
        self.assertRaises(Refuse,n.check,a,self.log)
    def test_cannot_reduce_count(self):
        a=self.collect();a['group']['count']=4
        self.assertRaises(Refuse,n.check,a,self.log)
    def test_no_bool_counts(self):
        a=self.collect();a['group']={'count':True,'pairs':{}}
        self.assertRaises(Refuse,n.check,a,self.log)
    def test_duplicate_claim(self):
        a=self.collect();a['group']['pairs']['11066']=['eec','eec']
        self.assertRaises(Refuse,n.check,a,self.log)
    def test_missing_claim(self):
        a=self.collect();del a['results']['tech']
        self.assertRaises(Refuse,n.check,a,self.log)
    def test_missing_reason(self):
        a=self.collect();a['results']['11066']['state']='same'
        self.assertRaises(Refuse,n.check,a,self.log)
    def test_substitute_receipt(self):
        a=self.collect();a['results']['11066']={'state':'same','digest':n.CARDS['11142'][3]}
        self.assertRaises(Refuse,n.check,a,self.log)
    def test_summary_omission(self):
        a=self.collect();del a['group']['pairs']['11142']
        self.assertRaises(Refuse,n.validate,self.base,self.log,a)
    def test_cannot_promote(self):
        a=self.collect();a['applied']=True
        self.assertRaises(Refuse,n.check,a,self.log)
    def test_no_additional_text(self):
        a=self.collect();a['comment']='raw page'
        self.assertRaises(Refuse,n.check,a,self.log)
    def test_changed_card_is_not_fetched(self):
        calls=[]
        def one(url,*_):
            calls.append(url)
            return b'<html><a href="https://example.invalid/change.pdf">PDF</a></html>'
        self.assertRaises(Refuse,n.compare,'11066',one,lambda _:None)
        self.assertEqual(calls,[n.CARDS['11066'][0]])
    def test_fns_reference(self):
        n.fns(fns());n.fns(fns(n.PRAVO.replace('https','http')))
    def test_fns_title(self):
        self.assertRaises(Refuse,n.fns,fns(title='Акцизы'))
    def test_fns_other_act(self):
        self.assertRaises(Refuse,n.fns,fns(url=n.PRAVO[:-1]+'4'))
    def test_fns_other_link(self):
        self.assertRaises(Refuse,n.fns,fns(n.PRAVO+'?altered'))
    def test_fns_changed_date(self):
        self.assertRaises(Refuse,n.fns,fns(stamp='приказом Минпромторга России от 11.10.2026 № 5366'))
    def test_fns_duplicate(self):
        self.assertRaises(Refuse,n.fns,fns()+fns())
    def test_fns_transport_only_one_get(self):
        sent=[]
        self.assertEqual(n.compare('tech',lambda u,*_:(sent.append(u),fns())[1],lambda _:None),n.FINGER)
        self.assertEqual(sent,[n.FNS])
    def test_legacy_receipt(self):
        n.validate(self.base,self.log,None)
        self.assertIsNone(n.previous(self.base,self.log))
