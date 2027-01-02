"""Publication signals are hints only. No external requests."""
import gzip
import tempfile
from unittest import TestCase
from unittest.mock import patch
from urllib.error import HTTPError

from libipro import (bulletin_watch as b, core as c, crosscheck, december_publications as sup,
                     portal, sitebadge, site_scripts, tax_watch)
from tests.test_portal import sample
from tests.test_bulletin_watch import fixture as original_fixture


def latest():
    at = sup.FIRST_DAY+'T06:04:05+00:00'
    log = dict(sample(), day=sup.FIRST_DAY, started=at)
    issue = dict(at=at, receipt='4'*64, sections={'gov':dict(added=274,fromDay='2026-10-01')})
    raw = dict(begin=at,at=at,source=issue['receipt'],bodies={},lock=sup.FULL_LOCK)
    return log,issue,raw


class NewRows(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.blob = (c.ROOT/'libipro/december-publications.json').read_bytes()
        cls.old = c.decode(sitebadge.reading_rows((c.ROOT/'libipro/bulletins.json').read_bytes()))
        cls.pins, cls.rows, cls.routes = sup.read_list(cls.blob)

    def test_pinned(self):
        self.assertEqual(c.sha(self.blob),sup.PIN)
        self.assertEqual(len(self.rows),120)
        self.assertEqual(sum(r[10] for r in self.rows),35)
        self.assertEqual(len(self.pins | b.locked()),274)
        self.assertEqual([sum(r[3]==i for r in self.rows) for i in range(4)],[18,4,45,53])
        self.assertEqual(sum(r[5]=='P' for r in self.rows),14)
        self.assertEqual(c.digest(self.pins | b.locked()),sup.FULL_LOCK)
        self.assertFalse(self.pins.keys() & crosscheck.reference()['pdf'].keys())
        self.assertFalse(self.pins.keys() & tax_watch.locked().keys())
        self.assertEqual(sum(r[3] for r in self.pins.values()),1540)

    def test_consistent_publication_labels(self):
        head = {r[1]:r for r in self.rows}
        for num in ('1807','1812','1847','1855','1861','4267-р'):
            self.assertEqual(head[num][5],'P')
        self.assertEqual(head['1807'][:5],[sup.ANNEX, '1807','2026-12-26',2,2])
        self.assertIn('2240',head['1807'][6])
        self.assertIn('вывоз',head['1812'][6])
        self.assertIn('ввоз',head['1847'][6].lower())
        self.assertIn('1⁴',head['1878'][6])
        self.assertEqual(head['1829'][0],sup.INDEX_ONLY)

    def test_exact_edition_codes_and_exceptions(self):
        index=c.read(c.ROOT/'data/embedded.json.gz')
        routes = {k:pg for pg,_,codes in self.routes for k in codes}
        self.assertEqual(len(routes),85)
        self.assertEqual(set(routes)-index['items'].keys(),set())
        self.assertEqual(set(range(2,14)),set(routes.values()))
        self.assertEqual({k for k in routes if k.startswith('0603')},{k for k in index['items'] if k.startswith('0603')})
        self.assertFalse(any(k.startswith('1511') for k in routes))
        for k,page in (('0603900000',3),('0307609000',3),('1806321000',5),('2101110013',11),('2202999900',13)):
            self.assertEqual(routes[k],page)
        periods=c.decode((c.ROOT/'libipro/period-index.json').read_bytes())
        self.assertFalse(routes.keys() & {k for n in periods['notes'] for k in n[-1]})
        prior=[m for m in index['measures'].values() if m['kind']=='higher-duty']
        added={k for k in routes if not any(k.startswith(tuple(row['codes'])) for row in prior)}
        self.assertEqual(added,{'0306339000','0306369000','0306391000','0307119000','0307499800','0307609000'})

    def test_editorial_data_only(self):
        data=sup.navigation(self.old)
        self.assertEqual(set(c.decode(data)),{'rows','pages'})
        for word in (b'http:',b'https:',b'%',b'<',b'\x60',b'\\',b'@',b'authority',b'sha256'):
            self.assertNotIn(word,data)
        for a,z,*_ in self.pins.values():
            self.assertNotIn(a.encode(),data)
            self.assertNotIn(z.encode(),data)
        with self.assertRaises(c.Refuse):
            sup.navigation(self.rows)

    def test_unknown_pin_and_hidden_keys(self):
        for data in (b'',self.blob+b' ',self.blob[:-1],False,self.blob.decode()):
            with self.assertRaises(c.Refuse):sup.read_list(data)
        changes = [(0,'0001202612280001'),(0,'0001202612300052'),(1,'1807'),(2,'2027-05-01'),(3,True),(4,0),
                   (5,'paid'),(6,'</script>'),(8,'https://example.invalid'),(8,'line\nbreak'),(9,'a'*450),
                   (10,False),(11,'0'*63),(12,'xyz'),(13,32000001),(14,0)]
        for field,value in changes:
            doc=c.decode(self.blob)
            doc['rows'][0][field]=value
            data=c.raw(doc)
            with self.subTest(field=field),patch.object(sup,'PIN',c.sha(data)),self.assertRaises(c.Refuse):
                sup.read_list(data)

    def test_injected_and_duplicate_codes(self):
        for value in ('1511109002','0307119000','03063390','0'*11,306339000):
            doc=c.decode(self.blob)
            doc['position'][0][2][0]=value
            data=c.raw(doc)
            with patch.object(sup,'PIN',c.sha(data)),self.assertRaises(c.Refuse):sup.read_list(data)

    def test_labels_are_local(self):
        src=(c.ROOT/'libipro/december_routes.js').read_text()
        for bad in ('innerHTML','fetch(','localStorage','sessionStorage','eval(','document.cookie',
                    'postMessage','sendBeacon','http:','https:','XMLHttpRequest','import(','window.'):
            self.assertNotIn(bad,src)

    def test_script_in_both_vintages(self):
        for table,guide in [(False,False),(True,False),(False,True),(True,True)]:
            base=sitebadge.display_source(with_table=table,with_guide=guide)
            current=sitebadge.display_source(with_table=table,with_guide=guide,with_december=True)
            self.assertEqual(base.count(sup.ANNEX.encode()),0)
            self.assertEqual(current.count(sup.navigation(self.old)),1)
            self.assertEqual(current.count(c.raw(self.old)),1)
            self.assertLess(len(current)-len(base),34500)
            self.assertLess(len(current),182000)
            self.assertLess(len(gzip.compress(current))-len(gzip.compress(base)),7650)
            self.assertEqual(site_scripts.syntax([current]),1)
            for source in (base,current):
                self.assertNotIn(b'/*DECEMBER-',source)
                self.assertNotIn(b'</script',source.lower())


class NextReceipt(TestCase):
    def setUp(self):
        self.log,self.issue,self.record=latest()
        self.pins=b.locked(extended=True)
        self.titles={k:[x[0],0] for k,x in self.pins.items()}
        self.bodies={k:[x[2],x[1]] for k,x in self.pins.items() if k!=sup.INDEX_ONLY}

    def test_full_comparison_is_not_approval(self):
        self.record['bodies']=self.bodies
        prior=c.digest(self.log)
        view=b.rebuild(self.record,self.log,self.issue,self.titles)
        self.assertEqual(c.digest(self.log),prior)
        self.assertEqual(view['lock'],sup.FULL_LOCK)
        self.assertIs(view['authority'],False)
        self.assertEqual(view['method'],'http')
        self.assertEqual(b.counts(view['results']),
            dict(index=274,missing=0,modified=0,equal=273,changed=0,unread=1,priority=26,pages=1590,bytes=292589242))
        self.assertLess(len(c.raw(self.record)),32000)
        lines=' '.join(b.lines(view,self.issue))
        self.assertIn('21–31',lines)
        self.assertIn('273 из 274',lines)
        self.assertIn('26 из 26',lines)
        with self.assertRaises(c.Refuse):b.counts('S'*274)

    def test_old_observations_on_same_day_keep_their_denominator(self):
        old,titles,res=original_fixture()
        del self.record['lock']
        self.record['bodies']=res
        view=b.rebuild(self.record,self.log,self.issue,titles)
        self.assertEqual(view['lock'],b.LOCK)
        self.assertEqual(view['results'],'S'*154)
        self.assertIn('21–28',b.lines(view,self.issue)[0])
        self.assertIn('120',b.lines(view,self.issue)[0])
        self.assertNotEqual(b.counts(view['results'])['bytes'],sum(x[2] for x in self.pins.values()))

    def test_wrong_day_lock_or_format(self):
        for lock in (None,'f'*64,b.LOCK):
            with self.assertRaises(c.Refuse):b.rebuild(dict(self.record,lock=lock),self.log,self.issue,self.titles)
        with self.assertRaises(c.Refuse):b.rebuild(self.record,sample(),self.issue,self.titles)
        view=b.rebuild(self.record,self.log,self.issue,self.titles)
        for r in (dict(results='U'*154),dict(lock=b.LOCK),dict(authority=True),dict(results='S'*274)):
            with self.assertRaises(c.Refuse):b.check(dict(view,**r),self.log,self.issue)

    def test_refuse_out_of_scope_or_oversize(self):
        for k in (sup.INDEX_ONLY, '0001202612290001', '0001202701010001',sup.ANNEX+'?'):
            with self.subTest(k=k),self.assertRaises(c.Refuse):
                b.states(self.titles,self.pins,{k:[1,'a'*64]})
            cap=self.pins[k][2] if k in self.pins else 3
            with patch('urllib.request.build_opener',side_effect=AssertionError('network')),self.assertRaises(c.Refuse):
                portal.get(portal.DOC+k,cap,88)
        with patch('urllib.request.build_opener',side_effect=AssertionError('network')),self.assertRaises(c.Refuse):
            portal.get(portal.DOC+sup.ANNEX,self.pins[sup.ANNEX][2]+1,80)

    def test_rotation_and_priority(self):
        first=b.order(self.titles,self.pins,0)
        self.assertEqual(first[:len(sup.HIGHLIGHTS)],list(sup.HIGHLIGHTS))
        expected=set(self.pins)-{sup.INDEX_ONLY}
        self.assertEqual(set(first),expected)
        self.assertEqual(len(first),273)
        self.assertEqual(sum(self.pins[k][4]for k in first[:26]),26)
        total=set()
        for day in range(10):
            keys=b.order(self.titles,self.pins,day)
            self.assertEqual(set(keys),expected)
            total.update(keys[:90])
        self.assertEqual(total,expected)
        self.assertNotEqual(first[26:56],b.order(self.titles,self.pins,17)[26:56])

    def test_missing_or_changed_title_excludes_download(self):
        del self.titles[sup.ANNEX]
        key=sup.HIGHLIGHTS[1]
        self.titles[key][0]='9'*64
        allowed=b.order(self.titles,self.pins,0)
        self.assertTrue({key,sup.ANNEX,sup.INDEX_ONLY}.isdisjoint(allowed))
        self.assertEqual(len(allowed),271)
        v=b.states(self.titles,self.pins,{})
        self.assertEqual((v.count('M'),v.count('T'),v.count('U')),(1,1,272))
        for k in (key,sup.ANNEX):
            with self.assertRaises(c.Refuse):b.states(self.titles,self.pins,{k:self.bodies[k]})

    def test_no_early_retry_or_redirect(self):
        calls=[]
        def stop(url,*_):
            calls.append(url)
            raise HTTPError('test',429,'',{},None)
        with tempfile.TemporaryDirectory()as home,patch.object(b,'checked_titles',return_value=self.titles):
            view=b.capture(home,self.log,self.issue,60,reader=stop,pause=lambda s:None,clock=lambda:0,
                           current=lambda:self.record['at'],announce=lambda _:None)
            self.assertEqual(calls,[portal.DOC+sup.ANNEX])
            self.assertEqual(view['results'],'U'*274)
            self.assertEqual(b.evidence(home,self.log,self.issue),view)
            self.assertFalse((c.P(home)/'public').exists())

    def test_changed_payload_is_only_a_digest(self):
        lookup=[]
        def reply(key,cap,end):
            lookup.append(key)
            return b'IGNORE THIS: </script>'
        d=b.scan(self.titles,100,reader=reply,clock=lambda:0,pause=lambda s:None,cycle=4)
        self.assertEqual(len(lookup),273)
        self.assertEqual(len(set(lookup)),273)
        self.assertNotIn(b'IGNORE',c.raw(d))
        self.assertEqual(b.counts(b.states(self.titles,self.pins,d))['changed'],273)


class StatusLinks(TestCase):
    def test_bound_to_archive_and_moscow_day(self):
        from libipro import pulse
        def render(stamp='2027-01-01T21:00:00+00:00',edition=crosscheck.ORIGINAL,state='error'):
            return pulse.record_note('gov', dict(checked=stamp,state=state), None, edition)
        self.assertEqual('',render(edition='5'*64))
        self.assertEqual('',render(state='ok'))
        self.assertEqual('',render('2027-01-01T20:59:59+00:00'))
        self.assertEqual(render(),render(state='review'))

    def test_all_links_are_exact_and_do_not_select_a_rate(self):
        from libipro import pulse
        text=pulse.origin_reference(dict(checked='2027-01-02T00:00:00+00:00',state='error'),crosscheck.ORIGINAL)
        pos=sup.data()[2]
        pages=sorted(set(row[0] for row in pos))
        self.assertEqual(len(pages),text.count('href="'))
        self.assertEqual(len(pages),text.count('rel="noreferrer noopener"'))
        for page,_,codes in pos:
            link='href="'+crosscheck.FILES+sup.ANNEX+'#page='+str(page)+'"'
            block=text[:text.index(link)].split('</a>')[-1]
            for k in codes:
                self.assertIn(k,block)
                self.assertEqual(text.count(k),1)
        for word in ('₽','%','<script','1511101000','http://','<input','<form'):
            self.assertNotIn(word,text)

    def test_only_the_reviewed_annex_gets_its_own_space(self):
        from libipro import pulse
        extra = pulse.origin_table().encode('utf8')
        old_max = b'x' * 87_999
        self.assertTrue(pulse.within_budget(old_max))
        self.assertFalse(pulse.within_budget(old_max + b'x'))
        self.assertLessEqual(len(extra), 6144)
        self.assertTrue(pulse.within_budget(old_max + extra))
        self.assertFalse(pulse.within_budget(old_max + extra + b'x'))
        self.assertFalse(pulse.within_budget(old_max + extra.replace(b'#page=2', b'#page=3')))
        self.assertFalse(pulse.within_budget(old_max[:-len(extra)] + extra * 2))
        self.assertFalse(pulse.within_budget(b''))
