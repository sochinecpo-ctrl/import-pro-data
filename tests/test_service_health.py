"""Fault injection at the HTTPS response boundary. No external service needed."""
from contextlib import redirect_stdout
import io
import os
from pathlib import Path
import socket
import ssl
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import URLError
from libipro import connection,fetch,service_health as health
from libipro.core import Refuse
from libipro.sources import URLS

URL=URLS['customs']
SECRET='test-value-not-for-logs'


class Wire:
    def __init__(self,start=b'1234',*,error=None,length='4',status=200):
        self.blocks=[start,error or b'']
        self.headers={'Content-Length':length}
        self.status=status
    def geturl(self):return URL
    def getcode(self):return self.status
    def __enter__(self):return self
    def __exit__(self,*_):pass
    def read1(self,size):
        value=self.blocks.pop(0)
        if isinstance(value,Exception):raise value
        return value[:size]


class Faults(unittest.TestCase):
    def setUp(self):
        self.path=Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ,{'IMPORT_PRO_NO_CURL':'1'}))
        self.output=self.enterContext(redirect_stdout(io.StringIO()))
        self.call=self.enterContext(patch('urllib.request.OpenerDirector.open',side_effect=AssertionError('No network')))
    def client(self,*responses):
        self.call.side_effect=responses
        return fetch.Download(self.path,retries=len(responses)-1).one_run()

    def test_isolated_failures(self):
        cases=[
            (URLError(socket.gaierror(SECRET)),'dns'),(URLError(connection.NoConnection(SECRET)),'tcp'),
            (URLError(ConnectionRefusedError(SECRET)),'tcp'),(URLError(ssl.SSLCertVerificationError(SECRET)),'certificate'),
            (URLError(ssl.SSLError(SECRET)),'tls'),(TimeoutError(SECRET),'response'),
            (Wire(b'12',error=TimeoutError(SECRET)),'read'),(Wire(b'12'),'read'),
            (Wire(b'12',error=ConnectionResetError(SECRET)),'read'),(Wire(b'12345'),'content'),
            (Wire(b'',length='0'),'content'),(Wire(status=403),'HTTP 403'),(Wire(status=503),'HTTP 503')]
        for reply,kind in cases:
            with self.subTest(kind=kind):
                self.output.seek(0)
                self.output.truncate()
                net=self.client(reply)
                with self.assertRaises(Refuse):net.get(URL)
                self.assertNotIn(SECRET,self.output.getvalue())
                self.assertEqual(self.output.getvalue().strip(),'Источник · customs.gov.ru · '+health.LABEL.get(kind,kind))
                self.assertFalse(net.seen)
                self.assertFalse((self.path/'objects').exists())
                self.assertFalse((self.path/'urls').exists())

    def test_no_silent_fallback_or_poisoned_cache(self):
        old=self.client(Wire()).get(URL)
        saved={x:x.read_bytes() for x in self.path.rglob('*') if x.is_file()}
        for response in (Wire(b'12'),Wire(status=502),TimeoutError(SECRET)):
            net=self.client(response)
            self.assertRaises(Refuse,net.get,URL)
            self.assertTrue(net.events[0]['error'])
            self.assertNotIn('sha',net.events[0])
            self.assertFalse(net.seen)
            self.assertEqual(saved,{x:x.read_bytes() for x in self.path.rglob('*') if x.is_file()})
        updated=self.client(Wire(b'5678')).get(URL)
        self.assertEqual((old.read(),updated.read()),(b'1234',b'5678'))

    def test_short_read_then_verified_recovery(self):
        with patch('libipro.fetch.time.sleep'):
            net=self.client(Wire(b'3'),Wire(b'1234'))
            self.assertEqual(net.get(URL).read(),b'1234')
            self.assertEqual(net.events[0]['attempts'],2)
            self.assertNotIn('error',net.events[0])
            self.assertIn(health.LABEL['read'],self.output.getvalue())

    def test_logging_does_not_disclose_or_reclassify_input(self):
        health.note('https://customs.gov.ru.'+SECRET+'/','content')
        health.note(URL,SECRET)
        health.note(URL,'http',SECRET)
        health.failed_section([{'url':URL,'error':SECRET}],Refuse(SECRET),'format')
        self.assertEqual(self.output.getvalue(),'')
        health.failed_section([{'url':URL+'?'+SECRET}],Refuse(SECRET),'format')
        self.assertEqual(self.output.getvalue().strip(),'Источник · customs.gov.ru · '+health.LABEL['content'])
        with patch('builtins.print',side_effect=BrokenPipeError):
            health.note(URL,'read')


class AttemptNotes(unittest.TestCase):
    def setUp(self):
        from libipro import dailylog
        self.titles = dailylog.TITLES
        self.rows = {k: {'state':'ok', 'reason':'', 'note':SECRET} for k in dailylog.STEPS}

    def test_missing_receipts_alone_never_establish_a_server_pause(self):
        self.assertEqual(health.network_phase([], False),'network')
        self.assertEqual(health.network_phase([], True),'paused')
        self.assertEqual(health.network_phase([{'status':200}], True),'paused')

    def test_connect_requires_consistent_failures(self):
        bad = {'error':SECRET, 'phase':'connect'}
        self.assertEqual(health.network_phase([bad,bad],False),'tcp')
        for other in [dict(status=304), dict(error='slow'), dict(bad, mixedFailure=True),
                      dict(bad, status=500), dict(phase='connect')]:
            self.assertEqual(health.network_phase([bad,other],False),'network')

    def test_grouping_excludes_values_from_http(self):
        for k in ('monthly','seasons','tariff','tax'):
            self.rows[k].update(state='error',reason='network')
        self.rows['trade'].update(state='review',reason='change')
        self.rows['documents'].update(state='error',reason='clock')
        phases={'tariff':SECRET,'tax':'tcp','monthly':'paused','seasons':'paused',
                'trade':'tcp','practice':'paused','documents':'tcp'}
        text = health.attempt_summary(self.rows,phases)
        self.assertNotIn(SECRET,text)
        self.assertNotIn(self.titles['practice'],text)
        self.assertEqual(text.count('** — '),5)
        for name,category in [('tariff','Не получены'),('monthly','Сверка остановлена'),
                              ('seasons','Сверка остановлена'),('tax','Не удалось установить'),
                              ('trade','Есть изменения'),('documents','Требуется проверить')]:
            lines=[s for s in text.splitlines() if self.titles[name] in s]
            self.assertEqual(len(lines),1)
            self.assertIn(category,lines[0])

    def test_no_alert_on_clean_or_incomplete_input(self):
        self.assertFalse(health.attempt_summary(self.rows,{'tax':'paused'}))
        del self.rows['monthly']
        self.rows['documents'].update(state='error',reason='network')
        self.assertFalse(health.attempt_summary(self.rows,{'documents':'tcp'}))

    def test_report_has_no_authority_and_no_effect_on_local_run(self):
        from copy import deepcopy
        self.rows['quota'].update(state='error',reason='network')
        old = deepcopy(self.rows)
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/'summary.md'
            env=dict(GITHUB_STEP_SUMMARY=str(f),GITHUB_REPOSITORY='sochinecpo-ctrl/import-pro-data',
                     GITHUB_ACTIONS='true')
            with patch.dict(os.environ,dict(env,GITHUB_ACTIONS='false')):
                health.report_attempt(self.rows,{'quota':'paused'})
            with patch.dict(os.environ,dict(env,GITHUB_REPOSITORY='unrelated/fork')):
                health.report_attempt(self.rows,{'quota':'paused'})
            self.assertFalse(f.exists())
            with patch.dict(os.environ,dict(env,GITHUB_STEP_SUMMARY=tmp)):
                health.report_attempt(self.rows,{'quota':'paused'})
            f.write_text('before\n',encoding='utf-8')
            with patch.dict(os.environ,env):
                health.report_attempt(self.rows,{'quota':'paused'})
            text=f.read_text(encoding='utf-8')
            self.assertTrue(text.startswith('before\n### '))
            self.assertNotIn(SECRET,text)
            self.assertIn(self.titles['quota'],text)
        self.assertEqual(self.rows,old)
