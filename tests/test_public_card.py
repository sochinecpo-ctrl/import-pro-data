"""Local-only coverage for the public, read-only catalogue."""
import copy
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from libipro.core import ROOT, Refuse, digest, put, raw, read, sha
from libipro import distribute, ledger, public_card as api, hosted


class OpenFiles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        files = TemporaryDirectory()
        cls.addClassCleanup(files.cleanup)
        cls.folder = base = Path(files.name)
        cls.source = db = read(ROOT/'data/embedded.json.gz')
        cls.row, parts, _ = ledger.meta_pack(db)
        cls.manifest = manifest = ledger.manifest(ledger.public_history([cls.row]))
        put(base/'index.html', b'public test')
        put(base/'data/changelog.md', b'public fixture')
        put(base/api.MANIFEST, manifest)
        for name, body in parts.items():
            put(base/'data'/name, body)
        cls.pin = distribute.seal_files(base)['sha256']
        cls.catalogue = api.open_catalogue(base, pin=cls.pin)

    def test_all_accepted_items(self):
        data = self.catalogue
        self.assertEqual(data.release['edition'], digest(self.source))
        self.assertTrue(data.release['pinChecked'])
        self.assertEqual(len(data.data['items']), 13294)
        for key in self.source['items']:
            r = data.card(key)
            if key == '3912398500':
                self.assertEqual('Нужна проверка', ledger.view(self.source, key)[0])
                self.assertEqual('hold', r['status'])
                self.assertIsNone(r['rateAtSnapshot'])
                self.assertIsNone(r['declarationRate'])
                self.assertIsNone(r['total'])
                self.assertFalse(r['advisory']['automatic'])
                self.assertEqual('2026-03-08', r['advisory']['effective'])
                self.assertEqual('5%', r['baseColumn']['text'])
                self.assertEqual(16, r['baseColumn']['source']['page'])
                self.assertEqual(['108'], r['baseColumn']['notes'])
                self.assertIn('108', r['advisory']['reason'])
                self.assertEqual('unverified', r['currentComparison'])
                self.assertEqual(r['code'], key)
                continue
            self.assertEqual(r['rateAtSnapshot']['text'], ledger.view(self.source, key)[0])
            self.assertEqual(r['baseColumn']['source']['page'],self.source['items'][key]['page'])
            self.assertEqual(r['code'], key)
            self.assertIsNone(r['total'])
            self.assertIsNone(r['declarationRate'])
            self.assertEqual(r['currentComparison'], 'unverified')
            self.assertEqual(r['rateAtSnapshot']['asOf'], self.source['asOf'])

    def test_without_origin_or_date_no_inference(self):
        r = self.catalogue.card('0101210000')
        self.assertEqual(r['status'], 'reference')
        self.assertEqual(r['rateAtSnapshot']['scope'], 'observation')
        self.assertIsNone(r['total'])
        self.assertIsNone(r['declarationRate'])
        self.assertIsNone(r['advisory'])

    def test_group_and_note_each_use_own_page(self):
        card = self.catalogue.card('0801110000')
        r = card['rateAtSnapshot']
        self.assertNotEqual(r['text'], card['baseColumn']['text'])
        self.assertEqual(r['note'], '97')
        self.assertEqual(len(r['sources']), 3)
        pages = {d['sha256']:d['page'] for d in r['sources']}
        self.assertEqual(pages[self.source['documents']['gr08']['sha256']], self.source['items']['0801110000']['page'])
        self.assertEqual(pages[self.source['documents']['ett']['sha256']], self.source['notes']['97']['page'])
        self.assertIsNone(pages[self.source['documents']['act8210']['sha256']])
        self.assertEqual(card['baseColumn']['source']['page'], 2)

    def test_absent_not_zero(self):
        r = self.catalogue.card('0000000000')
        self.assertEqual(r['status'], 'absent')
        for key in ('name','rateAtSnapshot','total','declarationRate','checks'):
            self.assertIsNone(r[key])

    def test_new_or_removed_codes_not_auto_substituted(self):
        t = dict(removed=['8544700000'], added=['8544700001','8544700009'],
                 changed=[], gone=1, new=2, edited=0, case150=api.ettcheck.match150())
        c = api.Catalogue(self.source, self.catalogue.release, t)
        for k in t['added']+t['removed']:
            r = c.card(k)
            self.assertEqual(r['code'], k)
            self.assertEqual(r['status'],'hold')
            self.assertFalse(r['advisory']['automatic'])
            self.assertIsNone(r['declarationRate'])
            self.assertEqual(r['rateAtSnapshot'] is None, k in t['added'])
        t.update(edited=105)
        self.assertEqual(c.card('0101210000')['currentComparison'], 'incomplete')

    def test_strict_keys(self):
        for key in ('', 1234567890, ' 0123456789','１２３４５６７８９０','8517130000\n','?code=0101210000', '010121000'):
            with self.assertRaises(Refuse):
                self.catalogue.card(key)

    def test_no_query_in_reader(self):
        calls = []
        def reader(name,limit,tag):
            calls.append((name, tag))
            return (self.folder/name).read_bytes()
        with patch.object(hosted, 'public_file', reader):
            c = api.open_catalogue(pin=self.pin)
            reached = len(calls)
            for key in ('0000000000','8517130000','0101210000'):
                c.card(key)
            self.assertEqual(len(calls),reached)
        self.assertEqual([k for k,v in calls], [hosted.CHECK,api.MANIFEST,'data/'+self.row['full']['path'],hosted.CHECK])
        self.assertEqual(len(set(v for k,v in calls)),1)

    def test_corruption(self):
        for bad in (hosted.CHECK, api.MANIFEST, 'data/'+self.row['full']['path']):
            def reader(k,limit,tag):
                b = (self.folder/k).read_bytes()
                return b[:-1]+bytes([b[-1]^1]) if k==bad else b
            with self.assertRaises(Refuse):
                api._load(reader, pin=self.pin)

    def test_atomic_reread(self):
        n = 0
        def reader(k,limit,tag):
            nonlocal n
            b = (self.folder/k).read_bytes()
            if k==hosted.CHECK:
                n += 1
                if n==2:
                    return b+b'\n'
            return b
        with self.assertRaisesRegex(Refuse, 'сменилась'):
            api._load(reader)

    def test_same_day_missing_pin_no_substitution(self):
        with self.assertRaises(Refuse):
            api.open_catalogue(self.folder, edition='c'*64)
        with self.assertRaises(Refuse):
            api.open_catalogue(self.folder, pin='a'*64)

    def test_paths(self):
        get = api._disk(self.folder)
        for name in ('../../../a','https://example.org/test','data/../manifest.json','tmp'):
            self.assertRaises(Refuse, get, name, 500, '')
        self.assertRaises(Refuse, get, api.MANIFEST, 12, '')

    def test_mutating_result_does_not_change_following_results(self):
        r = self.catalogue.card('8517130000')
        saved = copy.deepcopy(r)
        r['release']['codes'] = 0
        r['checks'].append('irrelevant')
        r['rateAtSnapshot']['sources'].clear()
        self.assertEqual(self.catalogue.card('8517130000'), saved)

    def test_nearest_anchor(self):
        rows = [dict(id='a',full=1),dict(id='b',delta=2),dict(id='c',delta=3,full=4),dict(id='d',delta=5)]
        self.assertEqual(list(api._path(rows,'d')), [4,5])
        self.assertEqual(list(api._path(rows,'b')), [1,2])
        with self.assertRaises(Refuse):
            list(api._path(rows[1:],'b'))

    def test_reject_test_data_even_with_new_checksums(self):
        m = dict(self.manifest, simulation=True)
        def reader(k,limit,tag):
            if k == api.MANIFEST:
                return raw(m)
            if k == hosted.CHECK:
                b = (self.folder/k).read_bytes()
                return b.replace(sha((self.folder/api.MANIFEST).read_bytes()).encode(), digest(m).encode())
            return (self.folder/k).read_bytes()
        with self.assertRaisesRegex(Refuse,'Тестовая'):
            api._load(reader)
