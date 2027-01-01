"""Dropped facsimiles do not prolong the source scan or change approval."""
from copy import deepcopy
from unittest import TestCase
from unittest.mock import patch
import urllib.error
from libipro import federal as f, observer, tax_watch
from tests.test_federal import AT, FRONT, STEPS, read


class SlowPrints(TestCase):
    def setUp(self):
        self.idx = deepcopy(read()[0]['index'])
        self.idx.update(newest=AT, total=11, tax=[
            [AT, p[3], p[4], 6200 + i] for i, p in enumerate(tax_watch.locked().values())])
        self.fake = b'%PDF-1.7\nunverified\n%%EOF'

    def run_pass(self, delays, total, fail=None, overhead=18):
        now = 0.0
        sent = []

        def spend(n):
            nonlocal now
            now += n

        def navigate(*args, **kw):
            spend(overhead)
            return self.idx

        def receive(url, timeout, limit):
            num = int(url.split('/')[-2])
            self.assertEqual(url, f.BASE + 'download/' + str(num) + '/')
            self.assertEqual(limit, 22_000_000)
            self.assertGreater(timeout, 0)
            self.assertLessEqual(now+timeout, total)
            sent.append((num, timeout))
            if fail and num == 6200:
                raise fail
            delay = delays.get(num, 1)
            spend(min(delay, timeout))
            if delay > timeout:
                raise TimeoutError
            return self.fake

        with patch.object(f, 'scan', navigate):
            receipt = f.read(AT, STEPS, FRONT, receive, spend, observer.failure,
                             budget=total, clock=lambda: now)
        return receipt, sent, now

    def test_two_large_current_prints_recover_without_changing_first_pass(self):
        # Observed durations rounded up; these bytes must still fail the digest comparison.
        data, calls, elapsed = self.run_pass({6200:124, 6202:142, 5572:95}, 705)
        self.assertEqual(calls, [(6200,40),(6201,40),(6202,40),(6203,40),
                                 (5572,153),(6200,165),(6202,165)])
        self.assertGreater(elapsed, 375)
        self.assertLess(elapsed, 705)
        self.assertEqual(set(tax_watch.print_states(data).values()), {'different'})
        self.assertTrue(all(x['sha256'] and not x['fault'] for x in data['prints'].values()))

    def test_small_prints_keep_their_short_limit(self):
        data, calls, _ = self.run_pass({6201:50,6203:80}, 705)
        self.assertEqual(calls[-2:], [(6201,40),(6203,40)])
        self.assertEqual(list(tax_watch.print_states(data).values()).count('unread'),2)

    def test_recovery_limited_by_total_deadline(self):
        for total in (0, 16, 85, 126, 188, 222, 315, 375, 414, 540, 705, 3600):
            with self.subTest(total=total):
                data, calls, end = self.run_pass({6200:400,6202:400,5572:99}, total, overhead=0)
                self.assertLessEqual(end, min(total,705))
                self.assertLessEqual(len(calls),7)
                self.assertTrue(all(v <= 165 for _,v in calls))
                self.assertEqual([x for x in tax_watch.print_states(data).values() if x == 'same'], [])

    def test_no_restart_if_access_is_restricted(self):
        for status in (401,403,429,451,503):
            with self.subTest(status=status):
                error=urllib.error.HTTPError(f.BASE,status,'',{'Retry-After':'30'},None)
                data, calls, _ = self.run_pass({},705,error)
                self.assertEqual(calls,[(6200,40)])
                self.assertEqual(set(tax_watch.print_states(data).values()), {'unread'})

    def test_no_long_window_for_untrusted_content_or_wrong_title(self):
        self.idx['tax'][0][2]='1'*64
        data,calls,_=self.run_pass({6200:100},705)
        self.assertNotIn(6200, [i for i,_ in calls])
        self.assertTrue(all(t<=153 for _,t in calls))

    def test_budget_leaves_following_sources_time(self):
        for remaining,expected in ((-1,0),(0,0),(899,0),(900,0),(912,12),(1180,280),
                                    (1275,375),(1380,480),(1605,705),(7200,705)):
            with self.subTest(remaining=remaining):
                self.assertEqual(f.print_budget(6000+remaining,clock=lambda:6000),expected)
        self.assertEqual(f.print_budget(None),375)

    def add_archive(self):
        for key,record in f.ANCHORS.items():
            if key!=f.LAW_425:
                num,date,title,doc,*_=record
                self.idx['tax'].append([date,num,title,doc])
        self.idx['tax'].sort()
        self.idx['total']+=len(f.ANCHORS)-1

    def test_long_pinned_copies_finish_in_a_single_read(self):
        self.add_archive()
        data,calls,end=self.run_pass({6108:201,5572:242},705,overhead=130)
        self.assertTrue(375<end<705)
        self.assertEqual([n for n,t in calls[-2:]],[6108,5572])
        self.assertTrue(all(t<=40 for n,t in calls[:-2]))
        self.assertEqual(len(calls),len(set(n for n,_ in calls)))
        self.assertTrue(all(not m['fault']for m in data['files'].values()))
        self.assertEqual(f.counts(data)['same'],0)
        self.assertEqual(set(tax_watch.print_states(data).values()),{'different'})

    def test_previous_timeout_still_gives_recent_laws_priority(self):
        self.add_archive()
        data,calls,end=self.run_pass({6202:139,6108:84,5572:91},705)
        self.assertEqual(calls[-3:],[(6108,126),(5572,153),(6202,165)])
        self.assertLess(end,705)
        self.assertEqual(set(tax_watch.print_states(data).values()),{'different'})

    def test_no_extra_window_for_an_expired_scan_or_changed_url(self):
        pair=[(k,v[3])for k,v in f.ANCHORS.items()if v[6]>=10_000_000]
        self.assertEqual(len(f._archive_windows(pair,210,330)),2)
        for v in (pair[1:],pair+pair,[pair[0],pair[0]],[(pair[0][0],7),pair[1]]):
            self.assertEqual(f._archive_windows(v,190,330),{})
        self.assertEqual(f._archive_windows(pair,4,330),{})
        self.assertEqual(f._archive_windows(pair,210,0),{})
        self.add_archive()
        data,calls,end=self.run_pass({},705,overhead=380)
        self.assertFalse(calls)
        self.assertTrue(all(m['fault']=='budget' for m in data['files'].values()))

    def test_slow_tail_never_extends_the_shared_deadline(self):
        self.add_archive()
        for total in (115,310,375,397,610,705,920):
            data,calls,end=self.run_pass({6108:335,5572:369},total,overhead=80)
            self.assertLessEqual(end,min(total,705))
            self.assertTrue(all(limit<=f._file_window(k)+165 for k,v in f.ANCHORS.items()
                                for n,limit in calls if n==v[3]))
            self.assertEqual(f.counts(data)['same'],0)
            self.assertTrue(data['files'][f.LAW_425]['fault'])

    def test_limited_time_retains_first_pass_pacing(self):
        self.add_archive()
        data,calls,end=self.run_pass({6108:127,5572:160},375,overhead=150)
        self.assertLessEqual(end,375)
        self.assertLessEqual(max(t for n,t in calls),160)
        self.assertEqual(data['files'][f.LAW_425]['fault'],'timeout')
