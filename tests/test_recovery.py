"""Public downloads only. Exercise response parsing and connection lifetime without a network."""
from __future__ import annotations
import concurrent.futures
import gzip
import http.client
import io
import ssl
import tempfile
import threading
import time
from unittest import TestCase
from unittest.mock import patch, Mock
from libipro import daily, dailylog, fetch, publisher, sweep
from libipro.core import Refuse
from libipro.nsi import endpoint

EEC = 'https://eec.eaeunion.org/'
DOC = 'https://docs.eaeunion.org/'
RF = 'https://publication.pravo.gov.ru/'
URL = endpoint('1999', '2026-12-21')


def wire(data=b'ok', status=200, headers=b'', declared=None):
    n = len(data) if declared is None else declared
    return (b'HTTP/1.1 %d response\r\n' % status + headers
            + b'Content-Length: %d\r\n\r\n' % n + data)


class Stream(io.BytesIO):
    def makefile(self, *args):
        return self


class Link:
    def __init__(self, host, port, context, timeout, feed):
        self.host, self.port, self.context, self.timeout = host, port, context, timeout
        self.sock = Mock()
        self.feed = feed
        self.requests = []

    def request(self, method, path, *, headers):
        assert self.sock is not None
        self.requests.append((method, path, headers))

    def getresponse(self):
        data = self.feed.pop(0)
        if isinstance(data, Exception):
            raise data
        raw = http.client.HTTPResponse(Stream(data))
        raw.begin()
        return raw

    def close(self):
        self.sock = None


class ReadMany(TestCase):
    def setUp(self):
        cache = self.enterContext(tempfile.TemporaryDirectory())
        self.client = fetch.Download(cache, retries=0, timeout=20).one_run()
        self.feed = []
        self.links = []
        self.enterContext(patch('urllib.request.getproxies', return_value={}))
        self.enterContext(patch('http.client.HTTPSConnection', side_effect=self.connect))
        self.fallback = self.enterContext(patch.object(self.client, '_standard', side_effect=AssertionError))
        self.enterContext(patch.object(self.client, '_pause'))
        self.enterContext(patch.object(self.client, '_system_tls', side_effect=AssertionError))

    def connect(self, host, **options):
        item = Link(host, feed=self.feed, **options)
        self.links.append(item)
        return item

    def test_separate_bodies_fresh_receipts(self):
        self.feed.extend([wire(b'one'), wire(b'two')])
        with publisher.for_scan(self.client):
            first = self.client.get(EEC+'a')
            other = self.client.get(EEC+'b?year=2026')
            self.assertEqual(first.read(), b'one')
            self.assertEqual(other.read(), b'two')
            self.assertNotEqual(first.sha, other.sha)
            self.assertEqual(first, self.client.get(EEC+'a'))
            self.assertTrue(self.client.events[-1]['sameRun'])
        self.assertEqual(len(self.links), 1)
        link, = self.links
        self.assertEqual([r[1] for r in link.requests], ['/a', '/b?year=2026'])
        self.assertTrue(all(r[0]=='GET' and r[2]['Cache-Control']=='no-cache'
                            and set(r[2]) <= (publisher.FIELDS | {'Cache-Control'}) for r in link.requests))
        self.assertEqual((link.port, link.host, link.timeout), (443, 'eec.eaeunion.org', 20))
        self.assertEqual(link.context.verify_mode, ssl.CERT_REQUIRED)
        self.assertTrue(link.context.check_hostname)
        self.assertIsNone(link.sock)
        self.assertIsNone(self.client.sessions)

    def test_connection_lifetime(self):
        self.feed.extend([wire(), wire(headers=b'Connection: close\r\n'), wire(), wire(), wire()])
        with publisher.for_scan(self.client):
            for url in [DOC, EEC, EEC+'?x=1', URL]:
                self.client.get(url)
            session = self.client.sessions
            stack = session.available['docs.eaeunion.org']
            stack[-1] = (time.monotonic()-20, stack[-1][1])
            self.client.get(DOC+'b')
        self.assertEqual(len(self.links), 5)
        self.assertEqual(self.links[3].requests[0][1], URL.split('.org')[1])
        self.assertTrue(all(link.sock is None for link in self.links))
        self.assertRaises(Refuse, session.take, 'docs.eaeunion.org', 5)
        with self.assertRaises(Refuse), publisher.for_scan(self.client):
            self.fail()

    def test_unchanged_uses_real_validator(self):
        self.feed.append(wire(headers=b'ETag: "x"\r\n'))
        previous = self.client
        with publisher.for_scan(previous):
            first = previous.get(DOC)
        client = fetch.Download(previous.dir, retries=0).one_run()
        self.feed.append(wire(b'', 304))
        with publisher.for_scan(client):
            second = client.get(DOC)
        self.assertEqual(second.status, 304)
        self.assertEqual(first.read(), second.read())
        self.assertEqual(self.links[1].requests[0][2]['If-None-Match'], '"x"')
        self.assertIsNot(first, second)
        self.assertEqual(len(self.links), 2)
        self.assertEqual(len(client.events), 1)

    def test_unexpected_not_modified(self):
        self.feed.append(wire(b'', 304))
        with self.assertRaises(Refuse), publisher.for_scan(self.client):
            self.client.get(URL)
        self.assertFalse(self.client.seen)
        self.assertFalse(self.client.sessions)

    def test_proxy_and_non_eec_unchanged(self):
        self.fallback.side_effect = None
        self.fallback.return_value = (200, {}, b'other')
        with patch('urllib.request.getproxies', return_value={'https':'configured'}):
            with publisher.for_scan(self.client):
                self.assertIsNone(self.client.sessions)
                self.client.get(EEC)
        self.assertFalse(self.links)

    def test_primary_rf_and_bank_paths(self):
        self.fallback.side_effect = None
        self.fallback.return_value = (200, {}, b'other')
        with publisher.for_scan(self.client):
            for url in [RF, 'https://customs.gov.ru/', 'https://www.cbr.ru/']:
                self.client.get(url)
        self.assertEqual(self.fallback.call_count, 3)
        self.assertFalse(self.links)

    def test_reject_custom_or_non_production_reader(self):
        for client in [fetch.Download(self.client.dir), fetch.Download(self.client.dir, transport=Mock()).one_run()]:
            with self.assertRaises(Refuse), publisher.for_scan(client):
                self.fail()

    def test_concurrent_readers_own_distinct_sockets(self):
        self.feed.extend([wire(), wire()])
        accepted = threading.Barrier(2)
        real = Link.getresponse
        def sync(link):
            accepted.wait(10)
            return real(link)
        with patch.object(Link, 'getresponse', sync), publisher.for_scan(self.client):
            rows = self.client.batch([EEC+'a', EEC+'b', EEC+'a'])
        self.assertEqual(len(rows), 2)
        self.assertEqual(len(self.links), 2)
        self.assertTrue(all(link.sock is None for link in self.links))

    def test_block_unauthorized_fields_and_paths(self):
        with publisher.for_scan(self.client):
            for headers in ({'Cookie':'a'}, {'Authorization':'a'}, {'Accept':'x\r\nx'}):
                self.assertRaises(Refuse, self.client.sessions.get, EEC, headers, 50)
            for target in ('http://eec.eaeunion.org/', EEC+'../private', 'https://nsi.eaeunion.org/'):
                self.assertRaises(Refuse, self.client.get, target)
        self.assertFalse(self.links)

    def test_block_redirect_escape(self):
        for i, destination in enumerate([DOC, 'http://eec.eaeunion.org/', 'https://example.invalid/']):
            self.feed.append(wire(b'', 302, b'Location: '+destination.encode()+b'\r\n'))
        with publisher.for_scan(self.client):
            for n in range(3):
                self.assertRaises(Refuse, self.client.get, EEC+str(n))
        self.assertFalse(self.client.seen)
        self.assertTrue(all(link.sock is None for link in self.links))

    def test_same_host_redirect_rechecks(self):
        self.fallback.side_effect = None
        self.fallback.return_value = (200, {}, b'ok')
        self.feed.append(wire(b'', 302, b'Location: /file\r\n'))
        with publisher.for_scan(self.client):
            self.assertEqual(self.client.get(EEC).read(), b'ok')
        self.assertEqual(self.fallback.call_args.args[0], EEC+'file')
        self.assertIsNone(self.links[0].sock)

    def test_truncation_consumes_attempt(self):
        self.feed.append(wire(b'abc', declared=8))
        with self.assertRaises(Refuse), publisher.for_scan(self.client):
            self.client.get(EEC)
        self.assertFalse(self.client.seen)
        self.assertEqual(len(self.links), 1)
        self.assertIn('оборвалась', self.client.events[-1]['error'])

    def test_stale_socket_retries_once_with_the_standard_transport(self):
        self.client.retries = 1
        self.fallback.side_effect = None
        self.fallback.return_value = (200, {}, b'second')
        self.feed.extend([wire(b'first'), http.client.RemoteDisconnected('closed')])
        with patch('time.sleep'), publisher.for_scan(self.client):
            self.client.get(EEC+'1')
            self.assertEqual(self.client.get(EEC+'2').read(), b'second')
        self.assertEqual(len(self.links), 1)
        self.assertEqual(self.fallback.call_count, 1)
        self.assertEqual(self.client.events[-1]['attempts'], 2)

    def test_forbidden_response_never_retried(self):
        self.client.retries = 1
        self.feed.append(wire(b'', 403))
        with self.assertRaises(Refuse), publisher.for_scan(self.client):
            self.client.get(EEC)
        self.assertEqual(self.client.events[-1]['error'], 'HTTP 403')
        self.assertEqual(self.client.events[-1]['attempts'], 1)
        self.fallback.assert_not_called()

    def test_ssl_never_unverified(self):
        self.feed.append(ssl.SSLCertVerificationError('certificate'))
        with patch.dict('os.environ', {'IMPORT_PRO_NO_CURL':'1'}), publisher.for_scan(self.client):
            self.assertRaises(Refuse, self.client.get, DOC)
        self.assertNotIn('phase', self.client.events[-1])
        self.assertFalse(self.client.seen)

    def test_bad_framing_or_excess(self):
        self.feed.extend([wire(headers=h) for h in [b'Content-Length: 3\r\n', b'Transfer-Encoding: chunked\r\n',
                                                     b'Content-Encoding: strange\r\n']])
        self.feed.append(wire(gzip.compress(b'0'*200), headers=b'Content-Encoding: gzip\r\n'))
        with publisher.for_scan(self.client):
            for n in range(4):
                self.assertRaises(Refuse, self.client.get, DOC+str(n), limit=100)
            self.assertRaises(fetch.HostPause, self.client.get, DOC+'more')
        self.assertTrue(all(link.sock is None for link in self.links))
        self.assertFalse(self.client.seen)

    def test_deadline_applies_to_each_read(self):
        self.feed.append(wire())
        real = Link.getresponse
        def expires(link):
            response = real(link)
            self.client.until = 0
            return response
        with patch.object(Link, 'getresponse', expires), publisher.for_scan(self.client):
            self.assertRaises(Refuse, self.client.get, EEC)
        self.assertFalse(self.client.seen)
        self.assertIsNone(self.links[0].sock)


    def test_offer_is_limited_to_html_without_validators(self):
        original = {'Accept-Encoding':'identity', 'User-Agent':'unit'}
        for url, gzip_ok in [
                (EEC+'comission/department/catr/ett/', True),
                (EEC+'comission/department/catr/monitor.php', True),
                (DOC+'documents/100/523/', True),
                (EEC+'comission/department/a.pdf', False),
                (DOC+'upload/a.pdf', False), (DOC+'api/documents.php', False),
                (RF+'comission/monthly/', False), (URL, False)]:
            parts = fetch.urllib.parse.urlsplit(url)
            got = publisher.request_headers(parts.netloc, parts.path, original)
            self.assertEqual('gzip' in got['Accept-Encoding'], gzip_ok, url)
            self.assertEqual(original['Accept-Encoding'], 'identity')
            for name in ('If-Modified-Since', 'If-None-Match'):
                got = publisher.request_headers(parts.netloc, parts.path, {**original,name:'v'})
                self.assertEqual(got['Accept-Encoding'], 'identity')
                self.assertEqual(got[name], 'v')

    def test_gzip_proof_is_of_decoded_bytes_and_a_fresh_get(self):
        url = DOC+'documents/31/42/?locale=ru'
        plain = b'<p>Test</p>'*500
        self.feed.extend([wire(gzip.compress(plain), headers=b'Content-Encoding: gzip\r\nETag: "x"\r\n'),
                          wire(plain)])
        with publisher.for_scan(self.client):
            row = self.client.get(url)
            self.assertEqual(row.read(), plain)
            self.assertEqual(row.size, len(plain))
            self.assertIn('gzip', self.links[0].requests[0][2]['Accept-Encoding'])
        another = fetch.Download(self.client.dir, retries=0).one_run()
        with publisher.for_scan(another):
            later = another.get(url)
        self.assertEqual(row.sha, later.sha)
        self.assertFalse(later.changed)
        self.assertNotIn('If-None-Match', self.links[1].requests[0][2])

    def test_gzip_malformed_truncated_or_ambiguous_stays_closed(self):
        hdr = b'Content-Encoding: gzip\r\n'
        compressed = gzip.compress(b'document')
        bad_block = b'\x1f\x8b\x08\x00\x00\x00\x00\x00\x00\xff\xff\xff\xff\xff'
        for i, (data, headers) in enumerate([
            (compressed[:-3],hdr), (bad_block,hdr), (compressed[:-6]+b'\0'*6,hdr),
            (compressed,hdr+b'Content-Encoding: identity\r\n')]):
            self.feed.append(wire(data, headers=headers))
            with self.subTest(i=i), publisher.for_scan(self.client):
                self.assertRaises(Refuse, self.client.get, DOC+'documents/'+str(i)+'/')
            self.assertFalse(self.client.seen)
            self.client = fetch.Download(self.client.dir, retries=0).one_run()

    def test_gzip_error_retries_identity_once(self):
        self.client.retries = 1
        self.feed.append(wire(gzip.compress(b'trial')[:-1], headers=b'Content-Encoding: gzip\r\n'))
        self.fallback.side_effect = None
        self.fallback.return_value = (200, {}, b'clean')
        with patch('time.sleep'), publisher.for_scan(self.client):
            self.assertEqual(self.client.get(DOC+'documents/2/').read(), b'clean')
        self.assertEqual(self.fallback.call_args.args[1]['Accept-Encoding'], 'identity')
        self.assertEqual(self.fallback.call_args.kwargs, {})
        self.assertEqual(self.client.events[-1]['attempts'], 2)

    def test_stream_mapping_and_duplicate_fields(self):
        def read(fields):
            fp = io.BytesIO(b'OK')
            fp.headers = fields
            fp.getcode = lambda:200
            return self.client._read(fp, URL, 512)[-1]
        self.assertEqual(read({}), b'OK')
        self.assertEqual(read({'content-Length':'2'}), b'OK')
        self.assertRaises(Refuse, read, {'content-length':'2','Content-Length':'2'})
        self.assertRaises(Refuse, read, {'Content-Length':'2','transfer-encoding':'chunked'})
        self.assertRaises(Refuse, read, {'content-ENCODING':'identity','Content-Encoding':'gzip'})

    def test_slow_publisher_can_finish_within_same_scan(self):
        self.client.retries = 1
        self.feed.append(TimeoutError('slow read'))
        self.fallback.side_effect = None
        self.fallback.return_value = (200, {}, b'complete')
        deadline = self.client.until
        with patch('time.sleep'), publisher.for_scan(self.client):
            self.assertEqual(self.client.get(URL).read(), b'complete')
            self.assertEqual(self.client.timeout, 20)
            self.assertEqual(self.client.until, deadline)
        self.assertEqual(self.fallback.call_args.kwargs, {'timeout':40})
        self.assertEqual(self.fallback.call_count, 1)
        self.assertEqual(self.client.events[-1]['attempts'], 2)

    def test_slow_publisher_limit_and_scope(self):
        with publisher.for_scan(self.client):
            pool = self.client.sessions
            with patch('time.monotonic', return_value=100):
                self.client.until = 109.5
                for url in (RF, 'https://customs.gov.ru/', 'https://www.cbr.ru/'):
                    self.assertIsNone(pool.last_timeout(url))
                for url in (EEC, DOC, URL):
                    self.assertEqual(pool.last_timeout(url), 9.5)
                self.client.timeout = 5
                self.assertIsNone(pool.last_timeout(EEC))
                self.client.timeout = 20
                self.client.until = 100
                self.assertRaises(TimeoutError, pool.last_timeout, URL)

    def test_federal_request_never_extends_timeout(self):
        self.client.retries = 1
        self.fallback.side_effect = [TimeoutError(), TimeoutError()]
        with patch('time.sleep'), publisher.for_scan(self.client):
            self.assertRaises(Refuse, self.client.get, RF)
        self.assertEqual([call.kwargs for call in self.fallback.call_args_list], [{},{}])
        self.assertFalse(self.links)

    def test_no_receipt_after_late_complete_body(self):
        body = http.client.HTTPResponse(Stream(wire()))
        body.begin()
        with patch.object(body, 'read1', side_effect=[b'ok', b'']), patch.object(
                self.client, 'reserve', side_effect=[None, None, TimeoutError()]):
            self.assertRaises(TimeoutError, self.client._read, body, URL, 200)
        body.close()
        self.assertFalse(self.client.seen)


class LastRequest(TestCase):
    def setUp(self):
        self.steps = {k:dict(state='ok', seen=1, reason='') for k in dailylog.STEPS}
        self.elapsed = {'classification':10.0, 'tax':15.0, 'trade':90.1, 'acts':119.8}
        for key in self.elapsed:
            self.steps[key] = dict(state='error', seen=0, reason='network')

    def interval(self, end, now):
        err = sweep.SourceHold(self.steps, self.elapsed, finished=end)
        return daily.retry_interval(err, clock=lambda:now)

    def test_count_only_work_done_after_all_steps(self):
        for elapsed in [0, 0.1, 99, 342, 700, 701.1, 3599.6, 3600, 10000]:
            with self.subTest(elapsed=elapsed):
                remaining = self.interval(120, 120+elapsed)
                self.assertGreaterEqual(remaining+elapsed, 3600)
                self.assertLess(remaining+elapsed, max(3600,elapsed)+1)

    def test_reject_invalid_clock(self):
        for e in (None, True, 'now', -1, 10, 119.7, float('nan'), float('inf'), 901):
            self.assertEqual(self.interval(e, 900), 3600)
        for n in (float('nan'), float('inf'), -1, 119.9):
            self.assertEqual(self.interval(120, n), 3600)

    def test_uncertain_steps_preserve_full_wait(self):
        for key in self.elapsed:
            self.steps[key]['reason'] = 'format'
            self.assertEqual(self.interval(120, 600), 3600)
            self.steps[key]['reason'] = 'network'
        self.steps.pop('register')
        self.assertEqual(self.interval(120, 600), 3600)

    def test_missing_stamp_preserves_full_wait(self):
        for k in tuple(self.elapsed):
            val = self.elapsed.pop(k)
            self.assertEqual(self.interval(121, 3100), 3600)
            self.elapsed[k] = val
