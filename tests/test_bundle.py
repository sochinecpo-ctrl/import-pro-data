from unittest import TestCase
from libipro.release import Store, all_files, Refuse, P, read, checksum, sha
from tests.light import tiny
import base64,tempfile
class Bundle(TestCase):
    @classmethod
    def setUpClass(cls):
        folder=tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.root=P(folder.name)
        cls.store=Store(cls.root/'open')
        cls.manifest=cls.store.initialize()
        cls.out=cls.root/'offline.json'
        cls.info=cls.store.bundle(cls.out)
        cls.data=read(cls.out)
    def test_digest(self):
        self.assertEqual(self.info['expectedSHA256'],checksum(self.out))
    def test_all_files(self):
        self.assertEqual(set(self.data['files']),set(all_files(self.manifest)))
        for key,f in self.data['files'].items():
            self.assertEqual(sha(base64.b64decode(f,validate=True)),checksum(self.store.pub/key))
        self.assertEqual(self.data['manifest'],self.manifest)
    def test_no_private(self):
        self.assertEqual(set(self.data),{'format','files','manifest'})
        self.assertEqual(self.data['format'],'importpro-update/1')
        self.assertTrue(all(k.startswith(('deltas/','diff/','snapshots/')) for k in self.data['files']))
    def test_wrong_extension(self):
        with self.assertRaises(Refuse):self.store.bundle(self.root/'file.html')
    def test_simulation_no_export(self):
        s=Store(self.root/'trial',testing=True)
        s.initialize(tiny())
        with self.assertRaises(Refuse):s.bundle(self.root/'trial.json')
    def test_no_overwrite(self):
        name=self.root/'exists.json'
        name.write_bytes(b'old')
        with self.assertRaises(Refuse):self.store.bundle(name)
        self.assertEqual(name.read_bytes(),b'old')

