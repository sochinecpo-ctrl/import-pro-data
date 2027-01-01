"""Changes in a portal entry never settle a tariff or accept a substituted PDF."""
import unittest, tempfile, types
from pathlib import Path
from unittest.mock import patch
from libipro import advisories as a
from libipro.core import digest, sha, read, put, Refuse
from tests.test_advisories import record, AT


def markup(fields,target,files):
    rows=[]
    for k,v in fields.items():
        value='<a href="'+target+'">'+v+'</a>' if k=='Связанные документы' else v
        rows.append('<div><div class="_title">'+k+'</div> '+value+'</div>')
    links=['<a href="'+url+'">PDF</a>' for url in files]
    return ('<html><body>'+''.join(rows+links)+'</body></html>').encode()


class Metadata(unittest.TestCase):
    def setUp(self):
        self.key='11144'
        self.original={'Дата принятия документа':'01.10.2026','Номер документа':'1'}
        self.extra={**self.original,'Связанные документы':'Приложение'}
        self.url,self.pdf,_,_=a.CARDS[self.key]
        self.target=a.RELATED[self.key][1]
        self.files=[self.pdf,a.ALSO[self.key]]
        self.data=b'%PDF-1.4\ncomparison fixture'
        for values,item in ((a.RELATED,(digest(self.extra),self.target)),
                            (a.CARDS,(self.url,self.pdf,digest(self.original),sha(self.data)))):
            hold=patch.dict(values,{self.key:item})
            hold.start();self.addCleanup(hold.stop)

    def inspect(self,fields=None,target=None,files=None,data=None):
        self.calls=[]
        def get(url,*_):
            self.calls.append(url)
            if url==self.url:return markup(fields or self.extra,target or self.target,files or self.files)
            self.assertEqual(self.pdf,url)
            return self.data if data is None else data
        return a.inspect_document(self.key,get,lambda _:None)

    def test_distinguish_approved_addition_and_baseline(self):
        self.assertEqual(self.inspect(self.original),('same',sha(self.data)))
        self.assertEqual(self.inspect(),('cardUpdated',sha(self.data)))
        self.assertEqual(self.calls,[self.url,self.pdf])

    def test_duplicate_or_unknown_addition_cannot_match(self):
        for extra in ({'Поле':'значение'},{'Дата принятия документа':'02.10.2026'},
                      {'Связанные документы':'Другой документ'}):
            self.assertEqual(self.inspect({**self.extra,**extra}),('cardReview',None))
            self.assertEqual(self.calls,[self.url])

    def test_new_pin_cannot_relax_a_prior_field(self):
        altered={**self.extra,'Номер документа':'2'}
        with patch.dict(a.RELATED,{self.key:(digest(altered),self.target)}):
            self.assertEqual(self.inspect(altered),('cardReview',None))

    def test_same_label_another_link_not_followed(self):
        for target in ('/documents/292/1712/','https://example.invalid/','//example.invalid'):
            self.assertEqual(self.inspect(target=target),('cardReview',None))
            self.assertEqual(self.calls,[self.url])

    def test_changed_files_never_approved(self):
        for files in ([self.pdf],self.files+['/extra.pdf'],[self.pdf+'?extra']):
            self.assertEqual(self.inspect(files=files),('cardReview',None))
            self.assertEqual(self.calls,[self.url])
        self.assertEqual(self.inspect(data=self.data+b' changed'),('fileReview',None))
        self.assertRaises(Refuse,self.inspect,data=b'<html>Error</html>')

    def test_department_172_pin_has_no_effect_on_another_row(self):
        prev={'department':'','number':'172','published':'2026-12-29'}
        more={**prev,'department':'Служба'}
        with patch.dict(a.REFERENCE,{'11147':(digest(prev),None),'11144':(digest(prev),None)}),\
             patch.object(a,'DEPARTMENT_172',digest(more)):
            self.assertTrue(a.listed('11147',more))
            self.assertTrue(a.listed('11147',prev))
            self.assertFalse(a.listed('11147',{**more,'published':'2026-12-28'}))
            self.assertFalse(a.listed('11144',more))

    def test_byte_replay_also_validates_state(self):
        log=record()
        job=types.SimpleNamespace(trade_alerts=['eec-11144'],trade_references={'eec-11144':'11144'})
        for state,target,data in [('cardUpdated',self.target,self.data),('cardReview','/unexpected/',self.data),
                                  ('fileReview',self.target,self.data+b'!')]:
            with self.subTest(state=state),tempfile.TemporaryDirectory() as temp:
                home=Path(temp)
                a.remember(home,job,log)
                def get(url,*_):
                    if url==self.url:return markup(self.extra,target,self.files)
                    if url==self.pdf:return data
                    raise TimeoutError()
                info=a.observe(home,log,get,lambda _:None,lambda:AT)
                a.validate(home,log,info)
                self.assertFalse(info['applied'])
                self.assertEqual(info['results'][self.key]['state'],state)
                self.assertIn('№ 169',' '.join(a.summary(info)))
                fp=a.proof_file(home,log)
                saved=read(fp)
                info['results'][self.key]=dict(state='same',digest=sha(self.data))
                put(fp,{**saved,'summary':info})
                self.assertRaises(Refuse,a.validate,home,log,info)

    def test_no_status_change_for_tech(self):
        log=record()
        with tempfile.TemporaryDirectory() as temp:
            h=Path(temp)
            a.remember(h,types.SimpleNamespace(trade_alerts=['other'],trade_references={}),log)
            def unavailable(*_):raise TimeoutError()
            item=a.observe(h,log,unavailable,lambda _:None,lambda:AT)
            item['results']['tech']=dict(state='cardReview',digest=None)
            self.assertRaises(Refuse,a.check,item,log)
