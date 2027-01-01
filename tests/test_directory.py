"""Public directory checks, including all active codes and both consumers."""
import io
import json
import subprocess
import sys
import unittest
from contextlib import redirect_stderr
from unittest.mock import patch

from libipro import directory as reader, presentation
from libipro.core import ROOT, Refuse


class PublicDirectory(unittest.TestCase):
    def test_private_arguments_are_not_accepted_or_echoed(self):
        with self.assertRaises(Refuse):
            reader.directory()
        for code in ['0101210000 ', 101210000, '٠١٠١٢١٠٠٠٠','10e8','../INVOICE','0000000000\n']:
            with self.assertRaises(Refuse):
                reader.directory(reference=True,code=code)
        with patch.object(reader,'Store',side_effect=AssertionError('Unexpected read')):
            for args in [[],['INVOICE'],['--reference','INVOICE'],['--reference','--code','INVOICE']]:
                error=io.StringIO()
                with redirect_stderr(error):
                    self.assertEqual(reader.cli(args),2)
                self.assertNotIn('INVOICE',error.getvalue())

    def test_only_codes_and_public_descriptions(self):
        fields=reader._entries({'0101210000':['A › B', 'secret',5,['a'],['c']]})
        self.assertEqual(fields,[{'code':'0101210000','name':'A 🠺 B'}])
        for key,name in [('abcdefg','A'),('0101210000',''),('0101210000',None)]:
            with self.assertRaises(Refuse):
                reader._entries({key:[name]})

    def test_no_output_after_failed_verification(self):
        with patch.object(reader.Store,'verify_feed',return_value=False):
            with self.assertRaises(Refuse):
                reader.directory(reference=True)

    def test_readers_share_all_records_and_the_format(self):
        outcome=subprocess.run([sys.executable,'-B','-m','libipro.directory','--reference'],
                               cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=90)
        self.assertEqual(outcome.returncode,0,outcome.stderr[:128])
        response=json.loads(outcome.stdout)
        self.assertGreater(response['count'],10000)
        self.assertTrue(response['archive'])
        self.assertEqual(set(response),{'schema','kind','archive','date','note','fields','count','entries'})
        self.assertTrue(all(set(entry)=={'code','name'} for entry in response['entries']))
        self.assertEqual(response['entries'],sorted(response['entries'],key=lambda v:v['code']))
        script=presentation.MODEL+r"""
const p=JSON.parse(require('fs').readFileSync(0,'utf-8'))
const dict=Object.fromEntries(p.entries.map(e=>[e.code,{name:e.name,private:1}]))
const js=review97.catalogue(dict,{day:p.date,current:true,count:p.count})
require('node:assert/strict').deepEqual(p,js)
"""
        js=subprocess.run(['node','-e',script],input=outcome.stdout,capture_output=True,timeout=30)
        self.assertEqual(js.returncode,0,js.stderr[:164])
        first=response['entries'][0]
        self.assertEqual(reader.directory(reference=True,code=first['code'])['entries'],[first])
