"""Delivery means the scheduled revision is visible, not just planned."""
import datetime as dt
import io
from contextlib import redirect_stdout, redirect_stderr
from unittest.mock import patch

from libipro import dailylog, delivery as d, hosted, pulse, sitebadge, source_status
from libipro.core import decode, raw, sha
from tests import test_pulse as p
from tests.test_cloud import Work, HEAD, DAY, AT
from tests.test_sitebadge import WHO

NOW = dt.datetime(2026, 12, 27, 10, tzinfo=dt.timezone.utc)
CREATED = '2026-12-27T03:01:01Z'


class Delivery(Work):
    def setUp(self):
        super().setUp()
        self.stamp()
        self.run = dict(p.sample(ident=733), created_at=CREATED, run_started_at=CREATED,
                        conclusion='success', run_number=7)
        self.api = {pulse.API: dict(p.W, created_at='2026-12-25T00:00:00Z'),
                    pulse.SCHEDULE: p.listing(self.run)}

    def receipt(self, failed=(), review=(), *, event='schedule', operation='update',
                unchanged=False, attempt=1):
        self.run_checks(failed, alert=review, start={})
        sync = dailylog.last_report(self.home)
        if unchanged:
            sync['status'] = 'unchanged'
        manifest = dict(date=DAY if not failed and not review else '2026-12-26',
                        codes=1, release=2, head=HEAD, sync=sync, issuedAt=AT)
        data = raw(manifest)
        who = dict(WHO, event=event, operation=operation, attempt=attempt)
        self.visible = sitebadge.payload(who, data, None)
        self.files = {d.MANIFEST: data, source_status.FILE: source_status.build(who, data),
                      'data/changelog.md': b'summary', 'status.html': b'status'}
        after = hosted.point(manifest)
        state = sync['status'] if operation == 'update' else 'unchanged'
        before = dict(id=sha(b'previous'), date='2026-12-26', release=1,
                      codes=1) if state == 'published' else dict(after)
        self.cloud = dict(who, revision=self.run['head_sha'], finished=AT, before=before, after=after,
                          version=hosted.IDENTITY, workflow=sha(b'workflow'))
        self.cloud.update(hosted.compare(before, after, operation, state, sync, who['start'], AT))
        self.row = dict(action=operation, state=state, active=HEAD, exported=True, cloud=self.cloud)
        self.resign()

    def resign(self):
        self.files['index.html'] = (sitebadge.OPEN + raw(self.visible) +
                                    sitebadge.LOAD + b'/*test*/' + sitebadge.CLOSE)
        self.files[d.TABLE] = ''.join(sha(data)+'  '+key+'\n'
                                      for key, data in sorted(self.files.items())
                                      if key != d.TABLE).encode()
        self.cloud['site'] = sha(self.files[d.TABLE])

    def read(self, when=NOW, **overrides):
        return d.check(**dict(dict(get=self.files.__getitem__, history=lambda: [self.row],
                                   github=self.api.__getitem__, clock=lambda: when), **overrides))

    def test_success(self):
        for unchanged in (False, True):
            with self.subTest(unchanged=unchanged):
                self.receipt(unchanged=unchanged)
                got = self.read()
                self.assertEqual(got['problems'], [])
                self.assertEqual(got['schedule']['number'], 7)
                self.assertEqual(got['publication']['editionDate'], DAY)
                self.assertEqual(got['publication']['ageSeconds'], 13*3600)
                self.assertTrue(got['publication']['current'])
                self.assertTrue(got['scheduledDelivery'])
                self.assertEqual(len(got['publication']['sections']), 15)

    def test_lost_section_does_not_mark_existing_database_current(self):
        for name in dailylog.STEPS:
            with self.subTest(name=name):
                self.receipt((name,))
                got = self.read()
                self.assertFalse(got['scheduledDelivery'])
                self.assertFalse(got['publication']['current'])
                self.assertEqual(got['publication']['sections'][name]['state'], 'error')
                self.assertNotIn('private raw response', str(got))
        self.receipt(review=('trade',))
        self.assertFalse(self.read()['scheduledDelivery'])

    def test_actual_calendar_in_moscow(self):
        self.receipt()
        self.assertTrue(self.read(NOW.replace(hour=20, minute=59, second=59))['scheduledDelivery'])
        for when in (NOW.replace(hour=21), NOW.replace(hour=23), NOW.replace(hour=23, second=1)):
            got = self.read(when)
            self.assertFalse(got['scheduledDelivery'])
            self.assertFalse(got['publication']['current'])
            self.assertEqual(got['moscowDay'], '2026-12-28')

    def test_fresh_site_not_a_successful_scheduled_delivery(self):
        for operation in ('update', 'redeploy'):
            self.receipt(event='workflow_dispatch', operation=operation)
            self.assertTrue(self.read()['publication']['current'])
            self.assertFalse(self.read()['scheduledDelivery'])
        self.receipt()
        for field, value in [('conclusion', 'failure'), ('head_sha', '2'*40), ('run_attempt', 2),
                             ('run_started_at', '2026-12-27T03:04:05Z')]:
            with self.subTest(field=field), patch.dict(self.run, {field: value}):
                self.assertTrue(self.read()['publication']['current'])
                self.assertFalse(self.read()['scheduledDelivery'])
        self.api[pulse.SCHEDULE] = p.listing()
        self.assertEqual(self.read()['schedule']['alert'], 'missing')
        self.assertFalse(self.read()['scheduledDelivery'])

    def test_partial_reads_and_invalid_metadata(self):
        self.receipt()

        def missing(*args):
            raise OSError('raw private response')

        for extra, missing_key in ((dict(get=missing), 'publication'),
                                   (dict(history=lambda: []), 'publication'),
                                   (dict(history=missing), 'publication'),
                                   (dict(github=missing), 'schedule')):
            got = self.read(**extra)
            self.assertEqual(got['problems'], [missing_key])
            self.assertIsNone(got[missing_key])
            self.assertIsNotNone(got['publication' if missing_key == 'schedule' else 'schedule'])
            self.assertNotIn('raw private response', str(got))
        for field, value in (('run_number', True), ('run_number', -123), ('head_branch', 'other'),
                             ('event', 'workflow_dispatch'), ('repository', dict(p.ME, id=2))):
            with self.subTest(field=field), patch.dict(self.run, {field: value}):
                self.assertEqual(self.read()['problems'], ['schedule'])

    def test_crossed_receipt_and_files(self):
        self.receipt()
        for item in ('index.html', 'status.html', d.MANIFEST, source_status.FILE, d.TABLE):
            with self.subTest(item=item), patch.dict(self.files, {item: self.files[item]+b' '}):
                self.assertEqual(self.read()['problems'], ['publication'])
        for record, field, value in (
            (self.row, 'active', sha(b'other')), (self.row, 'exported', 1),
            (self.cloud, 'attempt', True), (self.cloud, 'full', 1), (self.cloud, 'changed', False),
            (self.cloud, 'finished', '2026-12-28T00:00:00+00:00'),
            (self.cloud['checked'], 'stamp', sha(b'wrong')), (self.cloud['after'], 'codes', True),
            (self.cloud, 'site', sha(b'other')), (self.cloud, 'checked', None)):
            with self.subTest(field=field), patch.dict(record, {field: value}):
                self.assertEqual(self.read()['problems'], ['publication'])
        for k, v in (('date', '2026-12-26'), ('passed', 14), ('issues', [1]), ('codes', True)):
            with self.subTest(k=k), patch.dict(self.visible, {k: v}):
                self.resign()
                self.assertEqual(self.read()['problems'], ['publication'])

    def test_publishing_during_read(self):
        self.receipt()
        tables = iter([self.files[d.TABLE]]*2+[b'changed'])

        def race(key):
            return next(tables) if key == d.TABLE else self.files[key]

        self.assertEqual(self.read(get=race)['problems'], ['publication'])

    def test_exit_codes_and_private_input(self):
        self.receipt()
        for answer, code in ((self.read(), 0), (self.read(NOW.replace(hour=21)), 1),
                             (self.read(history=lambda: []), 2)):
            with patch.object(d, 'check', return_value=answer), redirect_stdout(io.StringIO()) as out:
                self.assertEqual(d.main([]), code)
                self.assertEqual(decode(out.getvalue()), answer)
        with patch.object(d, 'check') as observer, redirect_stderr(io.StringIO()) as err:
            self.assertEqual(d.main(['private.csv']), 2)
            self.assertNotIn('private.csv', err.getvalue())
            observer.assert_not_called()

    def test_choose_most_recent_schedule_without_confusing_another_run_or_attempt(self):
        self.receipt()
        later = dict(p.sample(ident=734), created_at='2026-12-27T03:07:00Z',
                     run_started_at='2026-12-27T03:07:02Z', run_number=8, conclusion='success')
        for pair in ((self.run, later), (later, self.run)):
            self.api[pulse.SCHEDULE] = p.listing(*pair)
            answer = self.read()
            self.assertFalse(answer['scheduledDelivery'])
            self.assertEqual(answer['schedule']['number'], 8)
            self.assertEqual(answer['publication']['run'], 733)
        self.api[pulse.SCHEDULE] = p.listing(self.run)
        self.run.update(run_attempt=2)
        self.receipt(attempt=2)
        self.assertFalse(self.read()['scheduledDelivery'])
        self.api[pulse.API]['state'] = 'disabled_manually'
        self.assertEqual(self.read()['schedule']['alert'], 'disabled')

    def test_public_paths_have_no_user_options(self):
        with patch.object(hosted, 'public_file', return_value=b'page') as page, \
                patch.object(d.guard, 'public', return_value=b'meta') as meta:
            self.assertEqual(d.ordinary('index.html'), b'page')
            page.assert_called_once_with('index.html', hosted.LIMIT, '')
            self.assertEqual(d.ordinary('status.html'), b'page')
            page.assert_called_with('status.html', 2_000_000, '')
            self.assertEqual(d.ordinary(d.MANIFEST), b'meta')
            meta.assert_called_once_with(d.MANIFEST)
        with patch.object(d.request, 'build_opener') as builder:
            opener = builder.return_value
            response = opener.open.return_value.__enter__.return_value
            response.status = 200
            response.url = d.JOURNAL
            response.read.return_value = b'[{}]'
            self.assertEqual(d.public_journal(), [{}])
            response.read.assert_called_once_with(16_000_001)
            req = opener.open.call_args.args[0]
            self.assertEqual(req.full_url, 'https://raw.githubusercontent.com/'+pulse.REPO+
                             '/main/state/joblog.json')
            self.assertEqual(req.get_method(), 'GET')
            self.assertIsNone(req.data)
            self.assertEqual({s.lower() for s in req.headers}, {'user-agent', 'cache-control', 'accept-encoding'})
            response.url = d.JOURNAL+'?redirect'
            self.assertRaises(ValueError, d.public_journal)
            response.url = d.JOURNAL
            response.read.return_value = b'[{"cloud":1,"cloud":2}]'
            self.assertRaises(ValueError, d.public_journal)
            response.status = 304
            response.read.return_value = b'[{}]'
            self.assertRaises(ValueError, d.public_journal)
