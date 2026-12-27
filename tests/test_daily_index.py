"""Regression for a publication start that the open EEC index excludes from the query.
The XML fixtures were recorded on 26.12.2026 from the public EEC document service."""
import unittest,gzip,json
from pathlib import Path
from libipro import rulings
from libipro.core import Refuse,day,shift,sha
from libipro.sources import api,eec_page
from types import SimpleNamespace
F=Path(__file__).parent/'fixtures'/'publication-days'
rows=json.loads((F/'report.json').read_text())['result']
def endpoint(a,b):return 'https://docs.eaeunion.org/api/documents.php?page_size=100&page_number=1&date_published_from='+a+'&date_published_to='+b
def proof(k,label='left'):
 meta=rows[k][label];d=rows[k]['left']['url'].split('=')[-1]
 body=gzip.decompress((F/(d+'-'+label+'.xml.gz')).read_bytes())
 if sha(body)!=meta['hash']:raise ValueError(k+' day fixture mismatch')
 return d,body
def mock(k):
 byURL={meta['url']:proof(k,label)[1]for label,meta in rows[k].items()}
 return SimpleNamespace(get=lambda url:SimpleNamespace(read=lambda:byURL[url]))
class DayWindow(unittest.TestCase):
 def record(self,k):
  day_,body=proof(k)
  self.assertEqual(eec_page(proof(k,'same')[1],1),(0,{}))
  self.assertNotIn(k,eec_page(proof(k,'right')[1],1)[1])
  item,ref=rulings.source_index(mock(k),{'published':day_,'id':k})
  self.assertEqual(item['published'],day_)
  self.assertEqual(ref.read(),body)
  self.assertTrue(item['url'].endswith('/'+k+'/'))
 def test_day_thursday(self):self.record('6108')
 def test_day_friday(self):self.record('6209')
 def test_day_december(self):self.record('10420')
 def test_new_year(self):self.assertEqual(api('2026-01-01','2026-01-01',1),endpoint('2025-12-31','2026-01-01'))
 def test_leap_year(self):self.assertEqual(api('2024-03-01','2024-03-01',1),endpoint('2024-02-29','2024-03-01'))
 def test_do_not_extend_monthly_window_twice(self):self.assertEqual(api('2026-11-30','2026-12-21',1),endpoint('2026-11-30','2026-12-21'))
 def test_invalid_span(self):self.assertRaises(Refuse,api,'2026-12-21','2026-12-20',1)
 def test_tampered_day(self):
  d,b=proof('6108')
  wrong=b.replace(b'07.10.2021',b'08.10.2021')
  self.assertNotEqual(b,wrong)
  self.assertRaises(Refuse,rulings.source_index,SimpleNamespace(get=lambda url:SimpleNamespace(read=lambda:wrong)),{'published':d,'id':'6108'})
 def test_empty_day_is_not_a_legal_source(self):
  d,b=proof('10420','same')
  self.assertRaises(Refuse,rulings.source_index,SimpleNamespace(get=lambda url:SimpleNamespace(read=lambda:b)),{'published':d,'id':'10420'})
 def test_forbidden_empty_key(self):
  d,b=proof('10420')
  self.assertRaises(Refuse,rulings.source_index,mock('10420'),{'published':d,'id':'000000'})

