"""Public EEC card excerpts. Scripts, form fields and remote assets removed. A proposal still requires a reviewed PDF, plan and official tariff."""
import unittest,gzip
from libipro import rulings
from libipro.core import Refuse,day,shift,sha
from libipro.sources import eec_page
from tests.test_daily_index import proof,F
fixtures={
 '6108':'a5713bdf6d1964d9c2d77baf6f1a0569b8b7c04db6e93be014c244a5fe03ed31',
 '6209':'98a04b20357a1ceb60b06571989563e3b9335402d00f17bd8c1561e2d986c215',
 '10420':'efe650fb0b042818d6af9614377b2d0a3c5696947075668f40b9956cf2b0e1ff',
 '7529':'a6ed432c409349040e06faa06cdb49ed0c1f3ac86701a917eb1ec40a83ec8d5d',
}
def source(k):
 bits=gzip.decompress((F/(k+'.html.gz')).read_bytes())
 if sha(bits)!=fixtures[k]:raise ValueError('изменена контрольная карточка')
 return bits
def item(k):
 return eec_page(proof(k)[1],1)[1][k]
class CardDates(unittest.TestCase):
 def setUp(self):
  self.idx,self.card=item('6108'),source('6108')
 def test_card_date(self):
  self.assertIsNone(self.idx['start'])
  self.assertEqual(rulings.card_date(self.idx,self.card),dict(self.idx,start='2022-01-02'))
  self.assertIsNone(self.idx['start'])
 def test_other_date(self):
  self.assertEqual(rulings.card_date(item('6209'),source('6209'))['start'],'2022-01-02')
 def test_both(self):
  a=dict(self.idx,start='2022-01-02')
  self.assertEqual(rulings.card_date(a,self.card),a)
 def reject(self,**change):
  self.assertRaises(Refuse,rulings.card_date,dict(self.idx,**change),self.card)
 def test_qualified(self):
  self.assertRaises(Refuse,rulings.card_date,item('10420'),source('10420'))
 def test_dependent(self):self.assertRaises(Refuse,rulings.card_date,self.idx,source('7529'))
 def test_foreign(self):self.assertRaises(Refuse,rulings.card_date,self.idx,source('6209'))
 def test_bad_title(self):self.reject(title='Решение без номера')
 def test_wrong_document(self):self.reject(number='000')
 def test_altered_name(self):self.reject(name=self.idx['name']+' и отдельно')
 def test_date_contradiction(self):self.reject(start='2022-01-03')
 def test_bad_adoption(self):self.reject(adopted='2021-12-05')
 def test_qualified_text(self):self.reject(startText='за исключением')
 def test_bad_day(self):self.reject(published='2021-12-06')
 def test_gone(self):self.assertRaises(Refuse,rulings.card_date,self.idx,b'<html><body>Offline</body></html>')
 def test_dup(self):self.assertRaises(Refuse,rulings.card_date,self.idx,self.card+self.card)
 def test_bad_stamp(self):
  a=self.card.replace(b'02.01.2022',b'31.02.2022')
  self.assertNotEqual(a,self.card)
  self.assertRaises(Refuse,rulings.card_date,self.idx,a)
 def test_early(self):
  a=self.card.replace(b'02.01.2022',b'02.01.2020')
  self.assertRaises(Refuse,rulings.card_date,self.idx,a)

