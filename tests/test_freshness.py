"""The per-source menu is a projection of a single verified log."""
from libipro import sitebadge as sb,dailylog as dl
from libipro.core import raw,decode,P,Refuse
from tests.test_cloud import Work,HEAD
from tests.test_sitebadge import WHO
from unittest import TestCase
from unittest.mock import patch
from copy import deepcopy

class Menu(Work):
    def setUp(self):
        super().setUp()
        self.stamp()
        self.run_checks(['classification','tax','gov','documents'],alert=['trade'],start={})
        self.log=dl.last_report(self.home)
        self.m=dict(date='2026-12-21',release=1,codes=5,head=HEAD,sync=self.log)

    def test_no_log_no_filter(self):
        self.assertNotIn('panel',sb.payload(WHO,raw(dict(self.m,sync=None)),None))

    def test_log_and_date(self):
        m=sb.payload(WHO,raw(self.m),None)
        self.assertEqual(set(m['panel']),set(dl.STEPS))
        for k,r in self.log['steps'].items():
            evidence,minute,seen,network,extra=m['panel'][k]
            self.assertEqual(evidence,r['evidence'])
            self.assertEqual(seen,r['state']=='ok')
            self.assertEqual(network,r['reason']=='network')
            self.assertEqual(extra,'')
            self.assertRegex(minute,r'^\d\d\.\d\d\.\d{4} в \d\d:\d\d$')

    def test_damaged(self):
        for field,value in [('evidence','wrong'),('checked',''),('reason','fake')]:
            obj=deepcopy(self.m)
            obj['sync']['steps']['tax'][field]=value
            with self.assertRaises(Refuse):
                sb.payload(WHO,raw(obj),None)

    def test_connected_does_not_inherit_reserve(self):
        log={'steps':{k:dict(evidence='a'*64,checked='2026-12-31T21:01:12+00:00',reason='network',state='error')for k in dl.STEPS}}
        item=dict(levels=dict.fromkeys(sb.standby.PRIMARY,'partial'))
        empty=sb.filter_rows(log,None)
        self.assertEqual(empty['classification'][1],'01.01.2027 в 00:01')
        self.assertEqual([v[-1]for v in empty.values()],['']*15)
        for state,note in [('error','partial'),('ok',''),('review','')]:
            for rec in log['steps'].values():rec.update(state=state)
            for k,v in sb.filter_rows(log,item).items():
                self.assertEqual(v[-1],note if k in sb.standby.PRIMARY else '')
        item.update(levels=dict.fromkeys(sb.standby.PRIMARY,'review'))
        for rec in log['steps'].values():rec.update(state='error')
        self.assertEqual(sb.filter_rows(log,item)['documents'][-1],'review')
        item.update(levels=dict.fromkeys(sb.standby.PRIMARY,'archive'))
        self.assertEqual(sb.filter_rows(log,item)['tax'][-1],'archive')

class Asset(TestCase):
    def test_offline_and_readonly(self):
        s=P(sb.__file__).with_name('freshness.js').read_text('utf8')
        for bad in ('innerhtml','outerhtml','fetch(','xmlhttprequest','storage','cookie','postmessage','indexeddb','eval(','sendbeacon','://','location','document.write','session','localstorage','import(','iframe','new function'):
            self.assertNotIn(bad,s.lower())
        src=sb.display_source()
        self.assertIn(b'function filterSources(',src)
        self.assertEqual(src.count(b'function filterSources('),1)
        import gzip
        self.assertLess(len(src),121000)
        self.assertLess(len(gzip.compress(src,compresslevel=6)),39000)

    def test_notes_only(self):
        tick=bytes([96])
        marker=b'handStyle.textContent='+tick+b'.iprHintMobile,\n // keep this'+tick
        body=b'const u="https://a/b" // inline\n'+marker+b'\n'
        original=b'  // first\n'+body+b' // second\n a()'
        self.assertEqual(sb.without_notes(original),b'\n'+body+b'\n a()')
        for suffix in [tick,b'\\\n',b'\xe2\x80\xa8',b'\xe2\x80\xa9',b'\r']:
            with self.assertRaises(Refuse):sb.without_notes(original+suffix)

    def test_unambiguous_markers(self):
        with patch.object(sb,'compact_source',lambda x:x),patch.object(sb,'pack_css',lambda x:x):
            source=sb.display_source()
        for x in (b'&',b'Q',b'X',b'Z',b'J'):
            with self.assertRaises(Refuse):sb.pack_css(source.replace(b'.iprHintMobile,',x+b'.iprHintMobile,'))
