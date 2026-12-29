"""Isolated transport tests. No outbound connections, no real credentials."""
import ssl
import tempfile
import urllib.error
import urllib.request
from pathlib import Path
from unittest import TestCase
from unittest.mock import Mock,patch

from libipro import availability, connection as net, fetch, observer
from libipro.core import Refuse
from libipro.sources import URLS

URL=URLS['customs']
HOST='publication.pravo.gov.ru'


class ConnectClock(TestCase):
    def dial(self,timeout=20,host=HOST):
        c=net._PrimaryHTTPS(host,timeout=timeout)
        raw=Mock()
        dial=Mock(return_value=raw)
        c._create_connection=dial
        return c,raw,dial

    def test_transport_only(self):
        for host in net.PRIMARY:
            for seconds in (2,6,12,20,34):
                with self.subTest(host=host,seconds=seconds):
                    c,raw,dial=self.dial(seconds,host)
                    self.assertEqual(c._context.verify_mode,ssl.CERT_REQUIRED)
                    self.assertTrue(c._context.check_hostname)
                    with patch.object(c._context,'wrap_socket') as tls:
                        c.connect()
                    self.assertIs(c._create_connection,dial)
                    self.assertEqual(dial.call_args.args[:2],((host,443),min(seconds,6)))
                    raw.settimeout.assert_called_once_with(seconds)
                    self.assertEqual(tls.call_args.kwargs['server_hostname'],host)
                    self.assertIs(c.sock,tls.return_value)

    def test_current_limits_for_other_issuers(self):
        for host in ('www.cbr.ru','nsi.eaeunion.org','publication.pravo.gov.ru.invalid'):
            c,raw,dial=self.dial(host=host)
            with patch.object(c._context,'wrap_socket'):
                c.connect()
            self.assertEqual(dial.call_args.args[1],20)
            raw.settimeout.assert_not_called()

    def test_tunnel_is_unchanged(self):
        c,raw,dial=self.dial()
        c.set_tunnel('example.invalid',443)
        with patch.object(c._context,'wrap_socket'),patch.object(c,'_tunnel') as tunnel:
            c.connect()
        tunnel.assert_called_once()
        self.assertEqual(dial.call_args.args[1],20)
        raw.settimeout.assert_not_called()

    def test_connect_errors_only(self):
        c,raw,dial=self.dial()
        dial.side_effect=TimeoutError('expired')
        with self.assertRaises(net.NoConnection):
            c.connect()
        self.assertIs(c._create_connection,dial)
        raw.settimeout.assert_not_called()
        for error in (ConnectionRefusedError(),ConnectionResetError()):
            dial.side_effect=error
            with self.assertRaises(type(error)):
                c.connect()
            self.assertIs(c._create_connection,dial)

    def test_handshake_is_not_a_tcp_outage(self):
        for error in (ssl.SSLCertVerificationError(),TimeoutError('TLS handshake timed out')):
            c,raw,dial=self.dial()
            with patch.object(c._context,'wrap_socket',side_effect=error):
                with self.assertRaises(type(error)) as seen:
                    c.connect()
            self.assertIs(seen.exception,error)
            self.assertFalse(net.preconnect(urllib.error.URLError(error)))
            self.assertIs(c._create_connection,dial)

    def test_redirect_and_verification_handlers(self):
        op=net.opener(URL,fetch.Redirect())
        self.assertEqual(sum(isinstance(h,net._Handler) for h in op.handlers),1)
        self.assertEqual(sum(isinstance(h,fetch.Redirect) for h in op.handlers),1)
        op=net.opener('https://www.cbr.ru/',observer.NoRedirect())
        self.assertFalse(any(isinstance(h,net._Handler) for h in op.handlers))
        self.assertTrue(any(isinstance(h,observer.NoRedirect) for h in op.handlers))


class Retries(TestCase):
    def setUp(self):
        root=tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.folder=Path(root.name)
        self.client=fetch.Download(self.folder,retries=1,timeout=20).one_run()
        wait=patch('libipro.fetch.time.sleep')
        pause=patch.object(self.client,'_pause')
        self.addCleanup(wait.stop)
        self.addCleanup(pause.stop)
        wait.start()
        pause.start()

    def test_skip_immediate_redial_without_releasing_cached_bytes(self):
        previous=fetch.Download(self.folder,retries=0)
        with patch.object(previous,'transport',return_value=(200,{'ETag':'test'},b'previous')):
            previous.get(URL)
        error=urllib.error.URLError(net.NoConnection('timed out'))
        with patch.object(self.client,'transport',side_effect=error) as send:
            self.assertRaises(Refuse,self.client.get,URL)
        send.assert_called_once()
        self.assertFalse(self.client.seen)
        event,=self.client.events
        self.assertNotIn('status',event)
        self.assertNotIn('sha',event)
        self.assertEqual((event['attempts'],event['phase']),(1,'connect'))
        self.assertIn('не удалось подключиться',availability.note([event]))
        self.assertEqual(observer.failure(event['error']),'timeout')
        self.assertIsNotNone(availability.TIMEOUT.fullmatch(event['error']))

    def test_another_operation_same_host_still_runs(self):
        error=urllib.error.URLError(net.NoConnection('timed out'))
        with patch.object(self.client,'transport',side_effect=[error,(200,{},b'government')]) as send:
            self.assertRaises(Refuse,self.client.get,'https://'+HOST+'/search/')
            self.assertEqual(self.client.get('https://'+HOST+'/search/government').read(),b'government')
        self.assertEqual(send.call_count,2)
        self.assertEqual(len(self.client.seen),1)

    def test_timeout_read_still_retries(self):
        for error in (TimeoutError('timed out'),urllib.error.URLError(TimeoutError('timed out'))):
            trial=fetch.Download(self.folder,retries=1).one_run()
            with patch.object(trial,'transport',side_effect=[error,(200,{},b'current')]) as send:
                self.assertEqual(trial.get(URL).read(),b'current')
            self.assertEqual(send.call_count,2)
            self.assertEqual(trial.events[0]['attempts'],2)
            self.assertNotIn('phase',trial.events[0])

    def test_permission_denial_not_a_connect_timeout(self):
        with patch.object(self.client,'transport',return_value=(403,{},b'')) as send:
            self.assertRaises(Refuse,self.client.get,URL)
        send.assert_called_once()
        event,=self.client.events
        self.assertEqual(event['error'],'HTTP 403')
        self.assertNotIn('phase',event)

    def test_mixed_transport_error_does_not_enable_portal_comparison(self):
        from tests.test_portal import event, sample
        from libipro import portal, crosscheck
        url=event('tax')['url']
        fail=urllib.error.URLError(net.NoConnection('timed out'))
        with patch.object(self.client,'transport',side_effect=[(503,{},b''),fail]):
            self.assertRaises(Refuse,self.client.get,url)
        log,=self.client.events
        self.assertTrue(log['mixedFailure'])
        self.assertEqual(portal.eligible(sample(),[log],crosscheck.reference()),[])
        self.assertEqual(portal.eligible(sample(),[event('tax')],crosscheck.reference()),['tax'])
