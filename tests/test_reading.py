"""Reading guide is a local dated reference, never a channel for network HTML."""
from unittest import TestCase
from unittest.mock import patch
from libipro import core as c, sitebadge as sb

class Reading(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body = (c.ROOT/'libipro/bulletins.json').read_bytes()
        cls.index = c.decode(sb.reading_rows(cls.body))

    def test_reviewed(self):
        self.assertEqual(c.sha(self.body), sb.READING_PIN)
        self.assertEqual(len(self.index),154)
        self.assertEqual(sum(x[5]=='P' for x in self.index),12)
        self.assertEqual(sum(x[3]==3 for x in self.index),97)
        self.assertEqual(sum(x[3]==2 for x in self.index),37)
        self.assertEqual(sum(x[-1] for x in self.index),28)

    def test_navigation(self):
        guide={k[1]:k for k in self.index}
        self.assertEqual(guide['1813'][0],'0001202612280091')
        self.assertEqual(guide['1813'][4:6],[2,'P'])
        self.assertIn('квот',guide['1813'][6])
        self.assertIn('меха',guide['1820'][7])
        self.assertIn('Гохран',guide['4198-р'][6])
        self.assertIn('Сабетта',guide['4154-р'][6])
        self.assertEqual(guide['1757'][4],5)
        self.assertEqual(guide['1782'][4],2)
        self.assertIn('4415 20',guide['1782'][6])
        self.assertIn('2015',guide['1758'][8])
        self.assertIn('2020',guide['1794'][8])

    def test_static(self):
        data=sb.display_source()
        self.assertNotIn(b'/*PUBLIC-READING', data)
        self.assertNotIn(b'</script',data.lower())
        self.assertEqual(data.count(sb.reading_rows(self.body)),1)
        ui=(c.ROOT/'libipro/bulletins.js').read_text()
        for k in ('innerHTML','document.write','eval(', 'fetch(', 'XMLHttpRequest',
                  'localStorage','indexedDB','window.open','postMessage','import(', 'location.href'):
            self.assertNotIn(k,ui)

    def test_incorrect_bytes(self):
        for data in (b'',self.body+b' ',self.body[:-1],self.body.decode('utf8'),b'[]',b'x'*33000):
            with self.assertRaises(c.Refuse):
                sb.reading_rows(data)

    def test_unexpected_content(self):
        for t in (b'<script>',b'&a@b',b'https://',b'http://',b'\\u0000'):
            data=self.body.replace(self.index[0][6].encode(),t+b'bad change in a title')
            with self.subTest(key=t),patch.object(sb,'READING_PIN',c.sha(data)), self.assertRaises(c.Refuse):
                sb.reading_rows(data)

    def test_require_every_field(self):
        for n in range(11):
            rows=c.decode(self.body)
            del rows[0][n]
            data=c.raw(rows)
            with self.subTest(key=n),patch.object(sb,'READING_PIN',c.sha(data)), self.assertRaises(c.Refuse):
                sb.reading_rows(data)

def invalid(field,value):
    def test(self):
        rows=c.decode(self.body)
        rows[0][field]=value
        data=c.raw(rows)
        with patch.object(sb,'READING_PIN',c.sha(data)),self.assertRaises(c.Refuse):
            sb.reading_rows(data)
    return test

for key,values in {
    0:['0001202612290001', '0001',1,'0'*16], 1:['0','123456','4201-a',None], 2:['2026-13-01','2027-11-03',''],
    3:[True,-1,4],4:[False,'1',0,-1,701],5:['rate','ok',True],6:[1,'', 'A'*169],
    7:['A'*400,None],8:['A'*400,None],9:['A'*400,None],10:[None,False,'0',2]
}.items():
    for ix,value in enumerate(values):
        setattr(Reading,'test_field_%02d_%02d'%(key,ix),invalid(key,value))
