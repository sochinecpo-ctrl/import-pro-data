"""A presentation-only tariff change may not change either the fee or the evidence."""
import gzip
from copy import deepcopy
from tempfile import TemporaryDirectory
from unittest import TestCase

from libipro import printed as pt, row_titles
from libipro.core import ROOT, P, Refuse, compressed, raw, read, sha, put

START='2026-12-21T10:00:00+00:00'
AT='2026-12-21T10:05:00+00:00'
END='2026-12-21T10:10:00+00:00'


class TitlesTransition(TestCase):
    @classmethod
    def setUpClass(cls):
        db=read(ROOT/'data/embedded.json.gz')
        docs={k:[db['documents'][k]['url'],db['documents'][k]['sha256']] for k in pt.DOCS}
        cls.new=pt.validate(dict(format=pt.FORMAT,docs=docs,rows=pt.extract(db)))
        cls.legacy=deepcopy(cls.new)
        names=read(ROOT/'data/titles271.json.gz')
        for k in row_titles.ROWS:
            item=db['items'][k]
            cls.legacy['rows'][k][0]=pt.display_title(k,item['name'],names,docs['gr'+k[:2]][1])
        cls.log=dict(day='2026-12-21',steps=dict(tariff=dict(
            state='review',seen=99,count=0,checked=AT,evidence=sha(b'title review'))))
        cls.blob=compressed(raw(cls.legacy))
        cls.m=pt.stamp('read',pt.facts(cls.blob,cls.legacy,cls.log))
        cls.history=[{'printed':cls.m}]

    def setup_stage(self, data):
        scope=TemporaryDirectory()
        self.addCleanup(scope.cleanup)
        root=P(scope.name)
        state=root/'state'
        put(state/pt.FILE,self.blob)
        pt.save(state,self.log,data)
        return state,root/'site'

    def test_old_names_migrate_once_and_the_independent_check_requires_the_original(self):
        self.assertNotEqual(len(raw(self.new)),len(raw(self.legacy)))
        self.assertEqual(pt.verify_titles(self.legacy,self.new),26)
        state,site=self.setup_stage(self.new)
        result=pt.stage(state,site,self.history,'update',self.log)
        entry=dict(printed=result,action='update',at=END)
        check=lambda:pt.validate_site(site,state,entry,START,self.log,self.history)
        check()
        self.assertEqual(read(site/pt.FILE),self.new)
        self.assertEqual(pt.local(site),result)
        self.assertEqual(result['status'],'read')
        self.assertEqual(result['table']['catalogue'],self.m['table']['catalogue'])
        self.assertEqual(pt.stage(state,site.parent/'repeat',self.history+[entry],'update',self.log),result)
        self.assertIsNone(pt.lookup(result,self.new,'3912398500')['total'])
        proof=pt.previous_table(state,self.m['table'])
        self.assertEqual(proof.read_bytes(),self.blob)
        self.assertEqual(set(f.name for f in site.iterdir()),{pt.FILE,pt.META})
        proof.write_bytes((site/pt.FILE).read_bytes())
        self.assertRaises(Refuse,check)
        proof.unlink()
        self.assertRaises(Refuse,check)

    def test_reject_unreviewed_differences_in_all_five_columns(self):
        codes=tuple(sorted(row_titles.ROWS))+('3912398500','8517130000')
        for code in codes:
            row=self.new['rows'][code]
            for field,value in enumerate((row[0]+' А','1%' if row[1]!='1%' else '2%',
                                          row[2]+1,[] if row[3] else ['1'],[] if row[4] else ['1'])):
                with self.subTest(code=code,field=field):
                    other=row.copy()
                    other[field]=value
                    candidate=dict(self.new,rows={**self.new['rows'],code:other})
                    self.assertRaises(Refuse,pt.verify_titles,self.legacy,candidate)
        self.assertRaises(Refuse,pt.verify_titles,self.new,self.legacy)
        self.assertRaises(Refuse,pt.verify_titles,self.legacy,self.legacy)

    def test_no_partial_removal_and_no_new_or_missing_code(self):
        code=next(iter(row_titles.ROWS))
        candidate=deepcopy(self.new)
        candidate['rows'][code]=self.legacy['rows'][code]
        self.assertRaises(Refuse,pt.verify_titles,self.legacy,candidate)
        removed=candidate['rows'].pop(code)
        self.assertRaises(Refuse,pt.verify_titles,self.legacy,candidate)
        candidate['rows']['0000000000']=removed
        self.assertRaises(Refuse,pt.verify_titles,self.legacy,candidate)

    def test_document_or_page_mismatch_cannot_authorize_cleanup(self):
        k=next(iter(row_titles.ROWS))
        a,b=deepcopy(self.legacy),deepcopy(self.new)
        a['docs']['gr'+k[:2]][1]='0'*64
        self.assertRaises(Refuse,pt.verify_titles,a,b)
        b['docs']=a['docs']
        self.assertRaises(Refuse,pt.verify_titles,a,b)
        a['docs']=b['docs']=self.new['docs']
        a['rows'][k][2]+=1
        b['rows'][k][2]+=1
        self.assertRaises(Refuse,pt.verify_titles,a,b)

    def test_a_different_rate_stops_staging_before_any_output(self):
        forged=deepcopy(self.new)
        value=forged['rows']['3912398500'][1]
        forged['rows']['3912398500'][1]='0%' if value!='0%' else '5%'
        state,site=self.setup_stage(forged)
        self.assertRaises(Refuse,pt.stage,state,site,self.history,'update',self.log)
        self.assertEqual((state/pt.FILE).read_bytes(),self.blob)
        self.assertFalse(site.exists())

    def test_different_gzip_encoding_preserves_the_verified_file(self):
        state,site=self.setup_stage(self.legacy)
        p=pt.record_file(state,self.log)
        other=gzip.compress(raw(self.legacy),compresslevel=1,mtime=0)
        self.assertNotEqual(sha(other),sha(self.blob))
        p.write_bytes(other)
        put(p.with_suffix('.receipt'),pt.stamp('read',pt.facts(other,self.legacy,self.log)))
        result=pt.stage(state,site,self.history,'update',self.log)
        self.assertEqual((site/pt.FILE).read_bytes(),self.blob)
        self.assertFalse(pt.previous_table(state,self.m['table']).exists())
        pt.validate_site(site,state,dict(printed=result,action='update',at=END),START,self.log,self.history)
