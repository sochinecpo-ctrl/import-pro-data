"""Only fabricated identifiers and in-memory records. No entries in the working approvals book."""
from libipro.core import *
from libipro.collect import seed
from libipro.gate import assess,validate
from libipro.ledger import wire,contrast
from libipro.model import document
from unittest import TestCase
from unittest.mock import patch
from copy import deepcopy
from libipro import rulings
C='8517130000'
def control(when,prior,db):
    # Artificial test decision. Never a source or a reason to release a price.
    date=shift(when,-2)
    a={'number':'900000','title':'Решение Совета ЕЭК № 900000','name':'ТЕСТ. Об установлении ставки ввозной таможенной пошлины Единого таможенного тарифа',
       'department':'Тест','url':'https://docs.eaeunion.org/documents/999/999999999/','published':date,'adopted':date,'start':when}
    proposal={'id':'999999999','metaHash':digest(a),'published':date,'file':'https://docs.eaeunion.org/upload/iblock/999/testdata.pdf',
           'fileHash':'9'*64,'reviewer':'TEST-ONLY','reviewed':when,'through':shift(when,6),'scope':'only-listed-base-duties',
           'lines':[{'code':C,'from':prior['items'][C]['rates'][0]['value'],'to':db['items'][C]['rates'][0]['value'],
               'chapterHash':db['documents']['gr85']['sha256'],'page':1}]}
    return a,proposal
class Rulings(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before=seed()
        cls.when=shift(cls.before['asOf'],1)
        cls.group=cls.before['documents']['gr85']
    def setUp(self):
        self.db={**self.before,'asOf':self.when,'items':{C:deepcopy(self.before['items'][C])},'documents':{'gr85':{**self.group,'sha256':'5'*64}}}
        self.db['items'][C]['rates'][0]['value']='7%'
        self.a,self.p=control(self.when,self.before,self.db)
        self.issues={'tariff-'+C:{'reason':'Изменение'},'eec-'+self.p['id']:{'reason':'Опубликовано'},'other':{'reason':'Иная мера'}}
    def dry(self):
        return rulings.verify(self.db,self.before,self.a,self.p,'b'*64,'c'*64)
    def test_rate(self):
        proof=self.dry()
        self.assertEqual(proof['decision']['start'],self.when)
    def test_empty_book(self):
        self.assertIsInstance(rulings.plan(),list)
    def test_wrong_edition(self):
        self.db['documents']['gr85']['sha256']='e'*64
        self.assertRaises(Refuse,self.dry)
    def test_future(self):
        self.a['start']=shift(self.when,1);self.p['metaHash']=digest(self.a)
        self.assertRaises(Refuse,self.dry)
    def test_untyped_date_clause(self):
        self.a['start']=None;self.a['startText']='после вступления в силу';self.p['metaHash']=digest(self.a)
        self.assertRaises(Refuse,self.dry)
    def test_expired_review(self):
        self.p['through']=shift(self.when,-1)
        self.assertRaises(Refuse,self.dry)
    def test_only_duty(self):
        self.a['name']+=' и мер защиты внутреннего рынка';self.p['metaHash']=digest(self.a)
        self.assertRaises(Refuse,self.dry)
    def test_changed_authority(self):
        self.a['number']='A'
        self.assertRaises(Refuse,self.dry)
    def test_no_reviewer(self):
        self.p['reviewer']=''
        self.assertRaises(Refuse,self.dry)
    def test_old_case(self):
        self.a['start']=self.before['asOf'];self.p['metaHash']=digest(self.a)
        self.assertRaises(Refuse,self.dry)
    def test_conditional(self):
        self.db['items'][C]['checks']=['999']
        self.assertRaises(Refuse,self.dry)
    def test_footnote(self):
        self.db['items'][C]['notes']=['1']
        self.assertRaises(Refuse,self.dry)
    def test_name(self):
        self.db['items'][C]['name']='Другое изделие'
        self.assertRaises(Refuse,self.dry)
    def test_book_cannot_change_number(self):
        self.p['lines'][0]['to']='3%'
        self.assertRaises(Refuse,self.dry)
    def test_synthetic_mix(self):
        self.p['lines'].append(dict(self.p['lines'][0]))
        self.assertRaises(Refuse,self.dry)
    def test_address(self):
        self.p['file']='https://example.org/file.pdf'
        self.assertRaises(Refuse,self.dry)
    def test_parser(self):
        rulings.check_rows(self.p,['   Код товара    Ставка   \n 8517 13 000 0       7,0 %   \n'])
    def test_missing_page(self):
        self.assertRaises(Refuse,rulings.check_rows,self.p,[])
    def test_multiple_hits(self):
        self.assertRaises(Refuse,rulings.check_rows,self.p,['8517130000 7\n8517 13 000 0      7\n'])
    def test_mixed_rate(self):
        self.assertRaises(Refuse,rulings.check_rows,self.p,['8517130000 7, но не менее 3 евро\n'])
    def test_embedded(self):
        self.assertRaises(Refuse,rulings.check_rows,self.p,['18517130000 7\n'])
    def test_invalid_rate(self):
        self.assertRaises(Refuse,rulings.check_rows,self.p,['8517130000 70\n'])
    def test_pdf_act(self):
        self.assertRaises(Refuse,rulings.check_rows,self.p,['1234567890 7\n8517130000 7\n'])
    def test_hashid_link(self):
        self.a['url']='https://docs.eaeunion.org/documents/999/1000/';self.p['metaHash']=digest(self.a)
        self.assertRaises(Refuse,self.dry)
    def test_unknown_roles(self):
        self.p['scope']='everything'
        self.assertRaises(Refuse,self.dry)
    def test_hard_gate(self):
        d=deepcopy(self.before);d['notes'][next(iter(d['notes']))]['page']+=1
        self.assertEqual(assess(d,self.before)['state'],'blocked')
    def test_silent_rate(self):
        d=deepcopy(self.before);d['items'][C]['rates'][0]['value']='7%'
        d['documents']['gr85']['sha256']='5'*64
        self.assertEqual(assess(d,self.before)['state'],'blocked')


def imitation(root,db,prior,*,words="8517 13 000 0       7 %"):
    from pypdf import PdfWriter
    from pypdf.generic import NameObject,DictionaryObject,DecodedStreamObject
    from libipro.fetch import Fetch,Replay
    from libipro.sources import api
    # Self-contained toy data. There is no request to a server, normal releases cannot use it.
    path=P(root);p=path/'test-decision.pdf';doc=PdfWriter()
    page=doc.add_blank_page(450,380)
    face=DictionaryObject({NameObject('/Type'):NameObject('/Font'),NameObject('/Subtype'):NameObject('/Type1'),NameObject('/BaseFont'):NameObject('/Helvetica')})
    page[NameObject('/Resources')]=DictionaryObject({NameObject('/Font'):DictionaryObject({NameObject('/F1'):face})})
    stream=DecodedStreamObject()
    stream.set_data(('BT /F1 14 Tf 50 300 Td (TEST ONLY / NOT A DOCUMENT) Tj 0 -45 Td ('+words+') Tj ET').encode('ascii'))
    page[NameObject('/Contents')]=doc._add_object(stream)
    doc.write(p)
    a,plan=control(db['asOf'],prior,db);plan['fileHash']=checksum(p)
    item=a['url'];act=plan['file'];idx=api(a['published'],a['published'],1)
    listing=f'''<documents page_number="1" total="1"><document id="{plan['id']}"><title>{a['title']}</title>
        <link>{item}</link><full_name>{a['name']}</full_name><department>{a['department']}</department>
        <document_number>{a['number']}</document_number><date_published>{ru(a['published'])}</date_published>
        <date_accepted>{ru(a['adopted'])}</date_accepted><date_of_entry_into_force>{ru(a['start'])}</date_of_entry_into_force>
        </document></documents>'''
    files={item:path/'card.html',idx:path/'list.xml',act:p}
    fields={'Полный заголовок документа':a['name'],'Короткий заголовок документа':a['title'],'Номер документа':a['number'],
            'Дата опубликования':ru(a['published']),'Дата принятия документа':ru(a['adopted']),'Дата вступления в силу':ru(a['start'])}
    markup=''.join(f'<div><div class="_title">{k}</div>{v}</div>'for k,v in fields.items())
    put(files[item],f'<html><body>TEST ONLY {markup}<a href="{act}">Открыть файл</a></body></html>');put(files[idx],listing)
    stamp=db['asOf']+'T03:01:00Z'
    return plan,Replay({url:Fetch(url,f,checksum(f),stamp,stamp,200,True,f.stat().st_size) for url,f in files.items()})
class RulingWire(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prior=seed()
    def setUp(self):
        import tempfile
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup)
        self.z=deepcopy(self.prior)
        self.z['asOf']=shift(self.prior['asOf'],1);self.z['items'][C]['rates'][0]['value']='7%'
        self.z['documents']['gr85']['sha256']='5'*64
        self.z['fx']['date']=self.z['asOf']
        self.z['coverage']['amountDates']=[self.z['asOf']]
        self.plan,self.client=imitation(self.t.name,self.z,self.prior)
        self.issues={'tariff-'+C:{},'eec-'+self.plan['id']:{},'registry':{'reason':'другое основание'}}
    def collect(self):
        records=rulings.apply(self.client,self.prior,self.z,self.issues,[self.plan])
        self.z['sourceIndex']['sources']={'duties':records}
        return records
    def test_decision(self):
        record=self.collect()
        self.assertEqual(list(self.issues),['registry'])
        self.assertEqual(record[self.plan['id']]['plan']['lines'][0]['code'],C)
        with patch.object(rulings,'plan',return_value=[self.plan]):
            got=rulings.cross_check(self.z,self.prior,{v['url']:v['sha']for v in self.client.events})
            self.assertEqual(got,{C})
        self.assertEqual(assess(self.z,self.prior)['state'],'review')
        self.assertEqual(contrast(self.prior,self.z)[0]['url'],record[self.plan['id']]['decision']['url'])
    def test_wrong_card(self):
        p=next(x for u,x in self.client.rows.items() if '/documents/'in u)
        put(p.path,'<html><body>Ссылка исчезла со страницы документа.</body></html>')
        from dataclasses import replace
        self.client.rows[p.url]=replace(p,sha=checksum(p.path))
        self.assertRaises(Refuse,self.collect)
        self.assertIn('tariff-'+C,self.issues)
    def test_amount_elsewhere(self):
        self.plan,self.client=imitation(self.t.name,self.z,self.prior,words='8517 13 000 0  4 %')
        self.assertRaises(Refuse,self.collect);self.assertEqual(len(self.issues),3)
    def test_result_alteration(self):
        self.collect()
        self.z['items'][C]['rates'][0]['value']='6%'
        self.assertRaises(Refuse,validate,self.z)
    def test_lost_receipt(self):
        self.collect()
        with patch.object(rulings,'plan',return_value=[self.plan]):
            self.assertRaises(Refuse,rulings.cross_check,self.z,self.prior,{})
    def test_absent_approval(self):
        self.collect()
        with patch.object(rulings,'plan',return_value=[]):
            self.assertRaises(Refuse,rulings.cross_check,self.z,self.prior,{v['url']:v['sha']for v in self.client.events})
    def test_expired_book(self):
        self.collect()
        self.assertRaises(Refuse,rulings.apply,self.client,self.z,deepcopy(self.z),{},[])
    def test_recheck_next(self):
        self.collect()
        old=deepcopy(self.z);self.z['asOf']=shift(old['asOf'],1)
        repeated=rulings.apply(self.client,old,self.z,{},[self.plan])
        self.assertEqual(repeated,rulings.previous_proofs(old))
    def test_unscheduled_change(self):
        self.collect()
        with patch.object(rulings,'plan',return_value=[self.plan]):
            self.z['documents']['duty'+self.plan['id']]['adopted']=self.z['asOf']
            self.assertRaises(Refuse,rulings.cross_check,self.z,self.prior,{v['url']:v['sha']for v in self.client.events})


    def test_only_draft(self):
        p=self.plan
        copy0=deepcopy(self.z)
        target=rulings.make_draft(self.client,self.z,self.prior,p['id'],p['published'],p['file'])
        self.assertEqual(self.z,copy0)
        self.assertEqual(target['state'],'unsigned')
        self.assertEqual(target['decision']['lines'],p['lines'])
        self.assertTrue(all(target['decision'][k]is None for k in ('reviewed','reviewer','through','scope')))
        with self.assertRaises((Refuse,TypeError)):rulings.shape(target['decision'])
    def test_synthetic_never_approved(self):
        with patch.object(rulings,'read',return_value={'schema':SCHEMA,'decisions':[self.plan]}):
            self.assertRaises(Refuse,rulings.plan)
    def test_bad_path_draft(self):
        self.assertRaises(Refuse,rulings.make_draft,self.client,self.z,self.prior,self.plan['id'],self.plan['published'],'https://example.com/any.pdf')
        self.assertEqual(self.client.events,[])
    def test_incomplete_listing(self):
        from dataclasses import replace
        p=next(x for u,x in self.client.rows.items() if '/api/'in u)
        put(p.path,p.path.read_text().replace('total="1"','total="2"'))
        self.client.rows[p.url]=replace(p,sha=checksum(p.path))
        self.assertRaises(Refuse,self.collect)

