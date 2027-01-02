
"""An interrupted public observation has no financial authority."""
import io
from unittest import TestCase
from urllib.error import HTTPError, URLError
from libipro import bulletin_watch as b, core as c, portal as p


class BoundedReading(TestCase):
    def setUp(self):
        self.pins = b.locked(extended=True)
        # Real public, pinned identifiers and title hashes. Bytes below are synthetic.
        self.titles = {k: [v[0], v[3]] for k, v in self.pins.items()}
        self.ids = b.order(self.titles, self.pins, 0)[:9]
        self.titles = {k: self.titles[k] for k in self.ids}
        self.ids = b.order(self.titles, self.pins, 0)
        self.queue, self.calls, self.pauses, self.labels = {}, [], [], []
        self.time = 0.0

    def pause(self, delta):
        self.pauses.append(delta)
        self.time += delta

    def read(self, path, size, until):
        self.assertEqual(until, self.deadline)
        self.assertLess(self.time, until)
        self.assertTrue(path.startswith(p.DOC))
        key = path[len(p.DOC):]
        self.assertEqual(size, self.pins[key][2])
        self.assertLessEqual(size, p.HARD)
        self.calls.append(key)
        values = self.queue.get(key)
        value = values.pop(0) if values else b'original'
        if isinstance(value, BaseException):
            raise value
        return value

    def scan(self, deadline=100):
        self.deadline = deadline
        return b.scan(self.titles, deadline, cycle=0, reader=self.read,
                      clock=lambda: self.time, pause=self.pause, announce=self.labels.append)

    def test_only_two_interrupted_files_after_entire_main_pass(self):
        x, y, z = self.ids[0:6:2]
        self.queue = {x: [TimeoutError('private'), b'later'], y: [URLError(ConnectionResetError())],
                      z: [TimeoutError()]}
        out = self.scan()
        self.assertEqual(self.calls, self.ids+[x,y])
        self.assertEqual(out[x], [5,c.sha(b'later')])
        self.assertEqual(out[y], [8,c.sha(b'original')])
        self.assertNotIn(z, out)
        self.assertEqual(self.pauses.count(5), 1)
        self.assertNotIn('private', str(self.labels))
        self.assertNotIn('S', b.states(self.titles, self.pins, out))

    def test_never_retry_a_received_body_or_validation_failure(self):
        x,y,z = self.ids[:3]
        self.queue = {x:[b'conflict',b'replacement'],y:[ValueError('private')],z:[b'bad']}
        out = self.scan()
        self.assertEqual(self.calls, self.ids)
        self.assertEqual(out[x], [8,c.sha(b'conflict')])
        self.assertNotIn(y, out)
        self.assertNotIn('private',str(self.labels))

    def test_stop_if_two_consecutive_transfers_fail(self):
        self.queue = {k: [TimeoutError()] for k in self.ids[3:5]}
        self.scan()
        self.assertEqual(self.calls, self.ids[:5])

    def test_http_denial_does_not_reactivate_old_timeout(self):
        for status in (401,403,429,503):
            with self.subTest(status=status):
                self.calls.clear()
                q = io.BytesIO()
                self.queue = {self.ids[0]: [TimeoutError()],
                              self.ids[3]: [HTTPError('private',status,'private',{},q)]}
                self.scan()
                self.assertTrue(q.closed)
                self.assertEqual(self.calls, self.ids[:4])

    def test_any_http_response_stops_retries(self):
        self.queue = {self.ids[0]:[TimeoutError()],self.ids[3]:[HTTPError('',404,'',{},None)]}
        self.scan()
        self.assertEqual(self.calls, self.ids)

    def test_no_time_left(self):
        self.queue = {self.ids[1]:[TimeoutError()]}
        self.scan(30)
        self.assertEqual(self.calls,self.ids)
        self.assertNotIn(5,self.pauses)

    def test_clock_jump_inside_backoff(self):
        self.queue = {self.ids[1]:[TimeoutError()]}
        old = self.pause
        self.pause = lambda s: old(110 if s == 5 else s)
        self.scan()
        self.assertEqual(self.calls, self.ids)

    def test_single_repeat_no_loop(self):
        k = self.ids[1]
        self.queue = {k:[TimeoutError(),TimeoutError(),b'late']}
        out = self.scan()
        self.assertNotIn(k,out)
        self.assertEqual(self.calls, self.ids + [k])

    def test_denial_during_recovery(self):
        x, y = self.ids[0],self.ids[3]
        self.queue = {x:[TimeoutError(),HTTPError('',429,'',{},None)],y:[TimeoutError()]}
        self.scan()
        self.assertEqual(self.calls,self.ids+[x])

    def test_no_lookups_for_removed_or_modified_entries(self):
        x,y,z = self.ids[:3]
        self.titles.pop(x)
        self.titles[y][0] = 'f'*64
        self.queue = {z:[TimeoutError()]}
        self.scan()
        self.assertNotIn(x,self.calls)
        self.assertNotIn(y,self.calls)
        self.assertEqual(self.calls.count(z),2)
