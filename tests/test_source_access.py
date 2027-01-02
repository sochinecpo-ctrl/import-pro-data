"""Separate a read-only runner comparison from the authoritative daily workflow."""
import io
import os
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from libipro import source_access as check, service_health, observer
from libipro.core import ROOT, Refuse, sha


DAY='2027-01-02'
PAGE='Показаны на странице: с 1 по 1 из {total} <a class="documents-item-name" href="/document/0001202612200001">{title}</a>'
TAX='Федеральный закон о внесении изменений в часть вторую Налогового кодекса Российской Федерации'
GOV='Постановление Правительства Российской Федерации о проверке'
INDEX='<a href="/storage/document/document_file/12.xls">Сборник предварительных решений за декабрь 2026</a>'


class TestSourceAccess(unittest.TestCase):
    def test_compare_the_same_reader_on_the_same_four_addresses(self):
        records={str(i):dict(verification='file',evidence=observer.cross.FILES+check.REFERENCE)for i in range(34)}
        self.assertEqual(observer.primary_urls(DAY,records),check.inputs(DAY))
        self.assertTrue(all(u.startswith('https://') for u in check.inputs(DAY).values()))

    def test_list_one_or_more_pages_never_fetches_the_second(self):
        for t in (1,2,201):
            for k,title in [('gov',GOV),('tax',TAX)]:
                raw=PAGE.format(total=t,title=title).encode()
                check.validate(k,DAY,raw)
                with self.assertRaises(Refuse):
                    check.validate('tax' if k=='gov' else 'gov',DAY,raw)
                with self.assertRaises(Refuse):
                    check.validate(k,DAY,raw.replace(b'20261220',b'20270103'))

    def test_partial_and_extraordinary_replies(self):
        for k in check.SECTIONS:
            for raw in [None,b'',b'503',b'<html>Browser check</html>',b'0'*(check.CAP+1)]:
                with self.assertRaises(Refuse):
                    check.validate(k,DAY,raw)
        check.validate('classification',DAY,INDEX.encode())
        with self.assertRaises(Refuse):
            check.validate('classification',DAY,INDEX.replace('12.xls','12.rar').encode())
        data=b'%PDF-only-for-this-test'
        with patch.object(check,'PDF_HASH',sha(data)):
            check.validate('documents',DAY,data)
            with self.assertRaises(Refuse):
                check.validate('documents',DAY,data+b' ')

    def test_http_response_without_a_valid_body_is_never_a_success(self):
        which={url:k for k,url in check.inputs(DAY).items()}
        hits=[]
        def read(url,delay,size):
            hits.append((url,delay,size))
            k=which[url]
            if k=='gov':
                raise urllib.error.HTTPError(url,429,'private message',{},None)
            if k=='documents':
                raise TimeoutError('sensitive')
            return INDEX.encode()
        delays=[]
        rows=check.compare(DAY,read,delays.append,lambda:2)
        self.assertEqual(sorted(hits),sorted((u,18,8_000_000) for u in which))
        self.assertEqual(delays,[.8,.8])
        self.assertEqual(rows['gov'],('HTTP 429',0))
        self.assertEqual(rows['tax'][0],service_health.LABEL['content'])
        self.assertEqual(rows['classification'][0],check.SUCCESS['classification'])
        self.assertEqual(rows['documents'][0],service_health.LABEL['response'])
        self.assertNotIn('private',repr(rows))
        self.assertNotIn('sensitive',repr(rows))

    def test_only_manual_launch_and_local_summary(self):
        with tempfile.TemporaryDirectory() as folder:
            summary=Path(folder)/'one'
            env=dict(GITHUB_REPOSITORY='sochinecpo-ctrl/import-pro-data',GITHUB_EVENT_NAME='workflow_dispatch',
                     GITHUB_REF='refs/heads/main',RUNNER_OS='macOS',GITHUB_STEP_SUMMARY=str(summary))
            with patch.object(check,'compare',return_value={k:(check.SUCCESS[k],0.0)for k in check.SECTIONS}) as network:
                for k,bad in [('GITHUB_REF','refs/heads/dev'),('GITHUB_EVENT_NAME','schedule'),
                              ('GITHUB_REPOSITORY','other/project'),('RUNNER_OS','Windows')]:
                    with patch.dict(os.environ,{**env,k:bad},clear=True), self.assertRaises(Refuse):
                        check.main()
                network.assert_not_called()
                self.assertEqual(list(Path(folder).iterdir()),[])
                with patch.dict(os.environ,env,clear=True), redirect_stdout(io.StringIO()):
                    check.main()
                text=summary.read_text()
                self.assertTrue(all(label in text for label in check.SUCCESS.values()))
                self.assertIn('Расчётная база не изменялась',text)
                self.assertEqual(list(Path(folder).iterdir()),[summary])
                self.assertNotIn('http',text)

    def test_comparison_job_is_opt_in_and_has_no_write_or_release_step(self):
        text=(ROOT/'ci/daily-guard.yml.example').read_text()
        self.assertIn('type: boolean\n        default: false',text)
        job=text.split('  access:\n')[1].split('  recover:\n')[0]
        for safe in ("github.event_name == 'workflow_dispatch' && inputs.check_access",
                     "github.event.repository.private == false && !github.event.repository.fork",
                     "github.ref == 'refs/heads/main'",'contents: read','persist-credentials: false',
                     'os: [ubuntu-latest, macos-15-intel]','--require-hashes','python -B -m libipro.source_access',
                     '/data/origins.json',"P('data/origins.json')"):
            self.assertIn(safe,job)
        for bad in ('write','POST','actions:','/state','TOKEN','secrets.','self-hosted','upload-artifact','outputs:'):
            self.assertNotIn(bad,job)
        self.assertNotIn('needs: access',text)

    def test_waiting_diagnostic_runner_cannot_reserve_the_scheduled_queue(self):
        text=(ROOT/'ci/daily-guard.yml.example').read_text()
        group="import-pro-daily-guard-${{ github.event_name }}-${{ inputs.check_access && 'access' || 'clock' }}"
        self.assertEqual(text.count('  group: '+group+'\n'),1)
        self.assertIn('  cancel-in-progress: false\n',text)
        # Both the half-hour windows and the daily alarm keep the same
        # scheduled lock. Manual work cannot request an automatic retry.
        self.assertIn("if: github.event_name == 'schedule' && needs.inspect.outputs.retry == 'yes'",text)
        self.assertNotIn('needs: [inspect, access',text)
