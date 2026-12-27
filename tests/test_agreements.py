from unittest import TestCase
from libipro.core import ROOT,read,Refuse
from tools.agreement_proof import cross
import copy
class AgreementRows(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=read(ROOT/'data/agreements271.json.gz')
    def test_exact_rates(self):
        self.assertEqual(cross(self.data),'a667a426c714da597a635eb40230c5dbc7bc87cfe0d7de570c9becaa8a9377ee')
    def test_affected_units(self):
        for k,r in [('VN','2918140000'),('MN','040690'),('RS','8702400001'),('AE','7310211101'),('IR','2002901900')]:
            z=copy.deepcopy(self.data);z['original']['fta'][k]['rows'][r][1]='999%'
            with self.subTest(k=k):self.assertRaises(Refuse,cross,z)
    def test_year(self):
        z=copy.deepcopy(self.data);z['original']['years']['1006101000'][1]='8.8%'
        self.assertRaises(Refuse,cross,z)
    def test_page(self):
        z=copy.deepcopy(self.data);z['observed']['AE']['entries'][12][1]+=1
        self.assertRaises(Refuse,cross,z)
    def test_missing(self):
        z=copy.deepcopy(self.data);z['observed']['MN']['entries'].pop()
        self.assertRaises(Refuse,cross,z)
    def test_mismatch_condition(self):
        z=copy.deepcopy(self.data);z['original']['fta']['AE']['warn']=[]
        self.assertRaises(Refuse,cross,z)
    def test_duplicate(self):
        z=copy.deepcopy(self.data);z['observed']['IR']['entries'][0]=z['observed']['IR']['entries'][1]
        self.assertRaises(Refuse,cross,z)

