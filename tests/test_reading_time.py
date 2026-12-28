"""The final scan can use the same budget as a retry, within a hard wall-time ceiling."""
from unittest import TestCase
from unittest.mock import patch
from libipro import bulletin_watch as b, core as c
from tests.test_bulletin_watch import fixture, support, sample


class Limits(TestCase):
    def test_still_time_for_full_paper_list(self):
        log=sample()
        issue=support()
        with patch.object(b,'evidence',return_value=None),patch.object(b,'capture',return_value='checked')as spy:
            self.assertEqual(b.finish('here',log,issue,9000,clock=lambda:100),'checked')
            spy.assert_called_once_with('here',log,issue,1660)

    def test_protect_finalization(self):
        log=sample()
        issue=support()
        with patch.object(b,'evidence',return_value=None),patch.object(b,'capture',return_value='partial')as spy:
            for left in (-1,0,1,4,5,12,44,59,60,61,179,180,480,741,1559,1560,312*60):
                spy.reset_mock()
                v=b.finish('here',log,issue,100+left,clock=lambda:100)
                if left<60:
                    self.assertIsNone(v)
                    spy.assert_not_called()
                else:
                    self.assertEqual(v,'partial')
                    spy.assert_called_once_with('here',log,issue,100+min(1560,left))

    def test_no_second_download(self):
        with patch.object(b,'evidence',return_value={'partial':1}),patch.object(b,'capture')as spy:
            for edge in (0,100,1000,8000):
                self.assertEqual(b.finish('here',sample(),support(),edge,clock=lambda:100),{'partial':1})
            spy.assert_not_called()

    def test_no_new_bytes_for_recovered_host(self):
        log=sample()
        log['steps']['gov']['state']='ok'
        with patch.object(b,'evidence',return_value=None),patch.object(b,'capture')as spy:
            self.assertIsNone(b.finish('here',log,support(),4000,clock=lambda:100))
            spy.assert_not_called()

    def test_bad_timer(self):
        with patch.object(b,'evidence',return_value=None),patch.object(b,'capture')as spy:
            for edge in (float('nan'),float('inf'),-float('inf'),'20261228',False):
                with self.assertRaises(c.Refuse):b.finish('here',sample(),support(),edge,clock=lambda:100)
                with self.assertRaises(c.Refuse):b.finish('here',sample(),support(),9000,clock=lambda:edge)
            spy.assert_not_called()

    def test_timing_scenario(self):
        # Slow but successful sequential HTTP reads. A short time limit is not a positive check.
        pins,table,_=fixture()
        seconds=[0]
        def wait(n):seconds[0]+=n
        def get(path,limit,end):
            wait(5.4)
            return b'preview'
        for limit in (480,1560):
            seconds[0]=0
            scan=b.scan(table,limit,clock=lambda:seconds[0],pause=wait,reader=get)
            state=b.counts(b.states(table,pins,scan))
            self.assertEqual(state['equal'],0)
            self.assertEqual(state['changed'],len(scan))
            self.assertEqual(state['unread'],b.TOTAL-len(scan))
            if limit==480:self.assertLess(len(scan),b.TOTAL)
            else:self.assertEqual(len(scan),b.TOTAL)
