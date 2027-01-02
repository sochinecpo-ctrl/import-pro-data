"""The build must reject broken inline scripts without running them or printing their text."""
import subprocess
import unittest
from unittest.mock import patch
from libipro import sitebadge as sb, site_scripts as guard
from libipro.core import Refuse, ROOT

class PublishScripts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.template=(ROOT/'docs/index.html').read_bytes()
        cls.window=sb.display_units(sb.local_day(cls.template))

    def test_six_pinned_calculator_blocks(self):
        self.assertEqual(guard.page(self.window,'template'),6)

    def test_independent_guides(self):
        for table in (False,True):
            for guide in (False,True):
                with self.subTest(table=table,guide=guide):
                    js=sb.display_source(with_table=table,with_guide=guide)
                    self.assertEqual(guard.syntax([js]),1)

    def test_exact_pages_and_optional_references(self):
        js=sb.display_source(with_table=True,with_guide=True)
        addition=sb.OPEN+b'{}'+sb.LOAD+js+sb.CLOSE
        full=sb.boot(self.window,addition).replace(sb.END,addition+sb.END)
        self.assertEqual(guard.page(full,'home'),7)
        with self.assertRaises(Refuse):guard.page(self.window,'home')
        with self.assertRaises(Refuse):guard.page(full,'template')

    def test_status_script(self):
        js=b'(()=>{"use strict";const pins={}\n'+(ROOT/'libipro/pulse.js').read_bytes()+b'\n})()'
        self.assertEqual(guard.page(b'<body><script>'+js+b'</script></body>','status'),1)

    def test_compile_without_executing(self):
        # Will fail deterministically if the body is ever evaluated.
        self.assertEqual(guard.syntax([b'throw new Error("should never run")',b'const s="<script>";']),2)

    def test_regression_duplicated_brace(self):
        old=b"return {type:'prefix',items}"
        self.assertEqual(self.window.count(old),1)
        bad=self.window.replace(old,old+b'}')
        with self.assertRaisesRegex(Refuse,'6'):guard.page(bad,'template')

    def test_compile_errors_and_truncation(self):
        for b in (b'function a(){',b'return 1',b'let a;const a=0',b'\xff',b'',b' /*'):
            with self.subTest(case=b):
                with self.assertRaises(Refuse):guard.syntax([b])
        for body in [b'',b'<script>',b'<script/>',b'<script>0', b'<script src="other.js"></script>',
                     b'<script type="module">void 0</script>',b'<script>0</script><script>1</script>',
                     b'<script id="check58">1</script>',b'<script type="application/json">1</script>',
                     b'<script>0</script><script id="check58">1</script>']:
            with self.subTest(length=len(body)):
                with self.assertRaises(Refuse):guard.page(body,'status')

    def test_invalid_script_does_not_leak_text(self):
        with self.assertRaises(Refuse) as c:guard.syntax([b'let exampleNeverPrint ='])
        self.assertNotIn('exampleNeverPrint',str(c.exception))

    def test_closed_if_compiler_fails(self):
        for why in [FileNotFoundError(),subprocess.TimeoutExpired('node',15)]:
            with patch.object(guard.subprocess,'run',side_effect=why):
                with self.assertRaises(Refuse):guard.syntax([b'1'])

    def test_partial_or_wrong_output_refused(self):
        import copy,json
        demo=json.loads((ROOT/'ci/expected-demo.json').read_bytes())
        self.assertEqual(len(demo['totals']),3)
        self.assertTrue(all(isinstance(x,str)and x.endswith(tuple('0123456789'))for x in demo['totals']))
        want=dict(pin='f'*64,widths=[375,1280],goods=demo['goods'],totals=demo['totals'],complete=2,bad=0)
        altered=copy.deepcopy(demo['totals'])
        altered[1]='0.00'
        for key,damage in [('goods',99),('totals',altered),('widths',[375]),('pin','0'*64),
                           ('bad',False),('bad',1),('complete',1),('extra','wrong')]:
            raw=json.dumps({**want,key:damage}).encode('ascii')
            ret=subprocess.CompletedProcess([],0,stdout=raw,stderr=b'')
            with self.subTest(field=key),patch.object(guard.subprocess,'run',return_value=ret):
                with self.assertRaises(Refuse):guard.check_browser(ROOT,want['pin'])
        ret=subprocess.CompletedProcess([],0,stdout=json.dumps(want).encode('ascii'),stderr=b'')
        with patch.object(guard.subprocess,'run',return_value=ret) as run:
            self.assertEqual(guard.check_browser(ROOT,want['pin']),want)
        self.assertLessEqual(set(run.call_args.kwargs['env']),{'PATH','LANG','HOME','USER','PLAYWRIGHT_BROWSERS_PATH','SYSTEMROOT','SystemRoot','TEMP','TMPDIR'})

    def test_no_browser_errors_propagated(self):
        for err in [b'status',b'totals',b'foreign data',b'invoice']:
            ret=subprocess.CompletedProcess([],1,stdout=b'{}',stderr=err)
            with patch.object(guard.subprocess,'run',return_value=ret):
                with self.assertRaises(Refuse)as problem:guard.check_browser(ROOT,'0'*64)
            self.assertNotIn('foreign data',str(problem.exception))


class ReadbackPreflight(unittest.TestCase):
    def test_separate_worker_no_package_or_token(self):
        from libipro import predeploy as stage
        import os
        from pathlib import Path
        pin='a'*64
        seen=[]
        def worker(command,**kwargs):
            self.assertIn('-I',command)
            self.assertIn('-S',command)
            self.assertNotIn('GITHUB_TOKEN',kwargs['env'])
            self.assertNotIn('PYTHONPATH',kwargs['env'])
            self.assertEqual([p.name for p in Path(kwargs['cwd']).iterdir()],['libipro'])
            seen.append(True)
            return subprocess.CompletedProcess(command,0,pin.encode()+b'\n')
        with patch.dict(os.environ,{'GITHUB_TOKEN':'test-only'}),patch.object(stage.subprocess,'run',side_effect=worker):
            stage.check(ROOT,pin)
        self.assertEqual(seen,[True])

    def test_other_digest_timeout_or_failure_stops_publication(self):
        from libipro import predeploy as stage
        pin='a'*64
        for value in (subprocess.CompletedProcess([],0,b'b'*64),subprocess.CompletedProcess([],1,pin.encode()),
                      subprocess.TimeoutExpired(['test'],1)):
            with patch.object(stage.subprocess,'run',side_effect=[value]), self.assertRaises(Refuse):
                stage.check(ROOT,pin)
