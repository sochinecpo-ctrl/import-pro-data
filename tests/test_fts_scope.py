"""An explanation of aggregated cards may only accompany the matching source files."""
from copy import deepcopy
from unittest import TestCase
from libipro import core as c, fts_scope as f, sources

WHEN = '2026-12-28'
T = WHEN+'T02:11:23+00:00'
INDEX = sources.URLS['customs']


class Counts(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.book = c.read(c.ROOT/'data/fts.json.gz')
        cls.ix = c.read(c.ROOT/'data/fts-lines.json.gz')
        cls.events = [(INDEX, 'a'*64, 200, T)] + [
            (file['url'], file['sha'], 200, T) for file in cls.book['sources'].values()]
        cls.report = dict(steps=dict(classification=dict(state='ok', count=3856, seen=4)), day=WHEN)
        cls.view = f.summarize(cls.book, cls.ix, cls.events, INDEX)

    def test_numbers_are_separate(self):
        z = f.validate(self.view, self.report)
        self.assertEqual(z['month'], '2026-11')
        self.assertEqual(z['rows'], sum(x['rows'] for x in self.book['months'].values()))
        self.assertEqual((z['files'], z['rows'], z['cards'], z['codes']), (3,11318,3856,962))
        self.assertEqual((z['newestRows'], z['newestCards'], z['cards']-z['newestCards']), (3848,3783,73))
        self.assertIn('3783', ' '.join(f.lines(z)))

    def test_response_order(self):
        self.assertEqual(f.summarize(self.book, self.ix, list(reversed(self.events)), INDEX), self.view)

    def test_another_file(self):
        events = list(self.events)
        events[2] = (events[2][0], 'f'*64, 200, T)
        self.assertIsNone(f.summarize(self.book,self.ix,events,INDEX))

    def test_another_address(self):
        events = list(self.events)
        events[1] = (events[1][0]+'?new', events[1][1], 200, T)
        self.assertIsNone(f.summarize(self.book,self.ix,events,INDEX))

    def test_missing_index(self):
        self.assertIsNone(f.summarize(self.book,self.ix,self.events[1:],INDEX))

    def test_duplicate(self):
        self.assertIsNone(f.summarize(self.book,self.ix,self.events+self.events[:1],INDEX))

    def test_missing_file(self):
        self.assertIsNone(f.summarize(self.book,self.ix,self.events[:-1],INDEX))

    def test_replaced_by_copy(self):
        self.assertIsNone(f.summarize(self.book,self.ix,self.events[:-1]+self.events[1:2],INDEX))

    def test_bad_mapping(self):
        ix=deepcopy(self.ix)
        ix['lines'][0][0][1]+=1
        with self.assertRaises(c.Refuse):
            f.summarize(self.book, ix, self.events, INDEX)

    def test_other_month(self):
        with self.assertRaises(c.Refuse):
            f.validate(self.view,dict(self.report,day='2026-10-31'))

    def test_bad_log(self):
        for patch in [dict(seen=3),dict(seen=5),dict(count=3848),dict(count=3783),
                      dict(state='review'),dict(state='error')]:
            with self.subTest(change=patch), self.assertRaises(c.Refuse):
                log=deepcopy(self.report)
                log['steps']['classification'].update(patch)
                f.validate(self.view,log)

    def test_omitted_on_failure(self):
        for state in ('error','review'):
            log=deepcopy(self.report)
            log['steps']['classification']['state']=state
            self.assertIsNone(f.evidence(None,log))

    def test_pinned_summary(self):
        for key in self.view:
            with self.subTest(key=key), self.assertRaises(c.Refuse):
                q=dict(self.view)
                q[key]='2026-12' if key=='month' else 0
                f.validate(q,self.report)
