"""The local shortcut is unable to replace fresh CI or a release test."""
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from tools import verify_change as cmd

class Focused(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.home=Path(t.name)
        (self.home/'requirements.txt').write_text('input')
        self.edits=self.home/'libipro'
        self.edits.mkdir()
        for p in (patch.object(cmd,'ROOT',self.home),patch.dict(os.environ,CI='',GITHUB_ACTIONS='')):
            p.start();self.addCleanup(p.stop)

    def test_a_byte_and_the_group_matter(self):
        with patch.object(cmd.platform,'platform',return_value='local'),patch.object(cmd.subprocess,'check_output',return_value='node-test'):
            def key(group='quick'):return cmd.stamp(self.home,group,['tests.test_policy'])
            p=self.edits/'logic.py'
            a=key()
            p.write_bytes(b'a')
            b=key()
            p.write_bytes(b'b')
            c=key()
            self.assertEqual(len({a,b,c,key('money')}),4)

    def test_failed_suite_is_not_reused(self):
        with patch.object(cmd,'stamp',return_value='e'*64),patch.object(cmd.subprocess,'run') as mock,patch('builtins.print'):
            mock.return_value=SimpleNamespace(returncode=1)
            self.assertEqual(cmd.run('quick',True),1)
            mock.return_value=SimpleNamespace(returncode=0)
            for _ in range(2):self.assertEqual(cmd.run('quick',True),0)
            self.assertEqual(mock.call_count,2)
            cmd.run('quick')
            self.assertEqual(mock.call_count,3)

    def test_no_shortcut_in_cloud_or_full(self):
        with patch.object(cmd,'stamp',side_effect=AssertionError('must not memoize')),\
             patch.object(cmd.subprocess,'run',return_value=SimpleNamespace(returncode=0)) as mock:
            self.assertEqual(cmd.run('full',True),0)
            self.assertIn('discover',mock.call_args.args[0])
            for var in ['CI','GITHUB_ACTIONS']:
                with patch.dict(os.environ,{var:'true'}):
                    self.assertEqual(cmd.run('sources',True),0)
                    self.assertIn('tests.test_code_holds',mock.call_args.args[0])
                    self.assertIn('tests.test_edition_guard',mock.call_args.args[0])
            self.assertEqual(mock.call_count,3)
