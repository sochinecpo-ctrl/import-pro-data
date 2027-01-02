"""Require the main app and the offline download to share the search filter only."""
import unittest
from libipro import efficiency, portable, sitebadge as sb
from libipro.core import ROOT, Refuse, sha


class SearchPrompts(unittest.TestCase):
    def test_prior_rate_price_and_input_layers_remain_exact(self):
        src = (ROOT/'docs/index.html').read_bytes()
        self.assertEqual(sha(src), '40806d96ccd8050f33d1302e197d87ac45751788dcae628225e43dce930ff29c')
        old = sb.price_proof(sb.fast_share(sb.restrict_calendar(sb.restrict_periods(sb.local_day(src)))))
        self.assertEqual(sb.INPUT_129, [6648125, 'd7772880f2252b7c680f38db7003722d1b3398c7c7bc5e8ab6751c5be4c23543'])
        new = sb.search_prompts(old)
        self.assertEqual(sb.search_prompts(new, True), old)
        edits = portable.edits(b'{}')[0][-1]
        self.assertEqual(len(efficiency.SEARCH_132), 4)
        for a,b in efficiency.SEARCH_132:
            self.assertIn('ItemIntent131', a)
            self.assertIn('ItemIntent131', b)
            self.assertIn((a,b),edits)
            self.assertEqual(old.count(a.encode()),1)
            self.assertEqual(new.count(b.encode()),1)
            self.assertEqual(new.count(a.encode()),0)
        self.assertEqual(new.count(b'if(!value.eq(total))stop('),1)
        with self.assertRaises(Refuse):
            sb.search_prompts(new)
        with self.assertRaises(Refuse):
            sb.search_prompts(new.replace(b'if(!value.eq(total))stop(', b'if(false)stop(',1),True)
        with self.assertRaises(Refuse):
            sb.search_prompts(new.replace(b'if(ItemIntent131.prompt(q))return []',b'if(false)return []',1),True)
