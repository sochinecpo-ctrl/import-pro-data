from unittest import TestCase
from libipro.core import ROOT,read,checksum,digest
from libipro.headings import heading9,phrases9
from libipro.columns import parse_rows
from copy import deepcopy
from collections import defaultdict

def flatten(rows):
    temp=defaultdict(list);code=None
    for c,level,title in rows:
        if c or level:code=c
        temp[code].append(title)
    return {c:phrases9(p)for c,p in temp.items()if c}

class ColumnTwo(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw=read(ROOT/'tests/fixtures/headings70.json.gz')
        cls.archive=read(ROOT/'data/embedded.json.gz')
        cls.registry=read(ROOT/'data/titles271.json.gz')
    def test_hash_and_source(self):
        src=self.archive['documents']['gr70']
        self.assertEqual(self.raw['sha'],src['sha256'])
        self.assertEqual(self.raw['url'],src['url'])
        self.assertEqual([x[0]for x in self.raw['samples'].values()],[3,11,13,17])
    def test_minus_in_superscript(self):
        for k,(_,tokens) in self.raw['samples'].items():
            with self.subTest(k=k):
                headings=flatten(heading9('70',tokens))
                self.assertIn('5 х 10⁻⁶ на',headings[k])
                self.assertNotIn('10 на',headings[k])
    def test_another_negative_power(self):
        t=deepcopy(self.raw['samples']['7002320000'][1])
        for token in t:
            if token[0]=='6' and token[3]<10:token[0]='12'
        self.assertIn('10⁻¹²',flatten(heading9('70',t))['7002320000'])
    def test_lost_power_must_be_reviewed(self):
        t=[r for r in self.raw['samples']['7013420000'][1]if not (r[0]=='6' and r[3]<10)]
        with self.assertRaisesRegex(ValueError,'степени'):flatten(heading9('70',t))
    def test_rates_did_not_change(self):
        for k,(_,t) in self.raw['samples'].items():
            item=self.archive['items'][k];parsed=parse_rows('70',[t],strict=False)[k]
            self.assertEqual(parsed[4] if len(parsed)>3 else parsed[0],item['rates'][0]['value'])
    def test_not_a_footnote(self):
        t=self.raw['samples']['7002320000'][1]
        z=deepcopy(t)
        z=[r for r in z if not (180<r[1]<396 and r[3]<10)]
        z.append(['6)',230.12,624.22,8.52])
        self.assertNotIn('⁶',flatten(heading9('70',z))['7002320000'])
    def test_all_tn_references(self):
        out={k:v['checks']for k,v in self.archive['items'].items()if v['checks']}
        self.assertEqual(len(out),817)
        self.assertEqual(self.registry['refs'],out)
        self.assertEqual(out['7305110001'],['1'])
    def test_typography_is_a_view(self):
        changelog=self.registry
        self.assertEqual(len(changelog['segments']),138)
        self.assertEqual(len(changelog['replace']),1256)
        repaired=0
        for code,changes in changelog['replace'].items():
            raw=self.archive['items'][code]['name'];parts=raw.split(' › ')
            for i,j in changes:
                literal,new=changelog['segments'][j]
                self.assertEqual(literal,parts[i]);parts[i]=new
            final=' › '.join(parts)
            self.assertNotEqual(final,raw)
            self.assertEqual(final.replace(' ',''),raw.replace(' ','').replace('5х10на','5х10⁻⁶на'))
            repaired+=int('10⁻⁶' in final)
        self.assertEqual(repaired,4)
        self.assertNotIn('7612908001',changelog['replace'])
    def test_assembly_fails_on_incorrect_title_pins(self):
        self.assertEqual(digest(self.registry),'b94603fbd55898f668d362fe28422386a380b7c8dc4009282e0f25abdb9c1cf0')

