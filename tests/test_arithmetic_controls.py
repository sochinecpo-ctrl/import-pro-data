"""Offline release gates. No package installation, time-dependent rates or invoices."""
import json
import subprocess
import unittest

from libipro.core import ROOT


def verify(name, seconds):
    entry = ROOT/'ci'/'preflight'/(name+'.cjs')
    reply = subprocess.run(['node', str(entry)], check=True, cwd=ROOT, stdout=subprocess.PIPE, timeout=seconds)
    return json.loads(reply.stdout)


class ReleaseControls(unittest.TestCase):
    def test_isolated_duty_and_vat_arithmetic(self):
        report = verify('million', 240)
        self.assertEqual((report['codes'], report['rows'], report['formulas']), (13294,14543,258))
        self.assertEqual(report['scenarios'], 1047096)
        self.assertEqual(sum(report['modes'].values()), report['scenarios'])
        self.assertEqual(report['modes']['cap15'], 432)
        self.assertEqual(report['feeChecks'], 23)
        self.assertEqual(report['graphChoices'], 8061)
        self.assertEqual(set(report['units']), {'кг','т','л','м2','пар','см3, мл','1000 шт','шт'})

    def test_arithmetic_regression_rejects_planted_errors(self):
        report = verify('mutations', 120)
        self.assertEqual(report['changed'], 19)
        self.assertEqual(report['caught'], report['changed'])
        self.assertEqual(report['catalogue'], 258)
        self.assertEqual(len(report['found']), report['changed'])

    def test_accessory_kit_and_unrelated_queries(self):
        report = verify('accessories', 20)
        self.assertEqual(report['checked'], {'part':179, 'set':85, 'other':86})
        self.assertGreaterEqual(report['extended']['phrases'], 333)
        self.assertGreaterEqual(report['extended']['variants'], 1000)
