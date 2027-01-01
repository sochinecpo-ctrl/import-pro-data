"""A reference may be collected while waiting, never a payment or source decision."""
import math
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock
from contextlib import redirect_stdout
from io import StringIO
from tests.test_cloud import DAY, AT, HEAD
from libipro import daily, dailylog, staged_refs as s
from libipro.core import Refuse, put, shift, read


class Window(unittest.TestCase):
    def setUp(self):
        root=Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.home=root/'state'
        self.web=root/'site'
        self.home.mkdir()
        self.web.mkdir()
        self.previous=[dict(at=AT,action='update')]
        put(self.home/'joblog.json',self.previous)
        put(self.home/'eac.json',b'before')
        put(self.home/'private.bin',b'not part of public data')
        put(self.web/'index.html',b'before')
        (self.web/'data').mkdir()
        self.enterContext(redirect_stdout(StringIO()))
        self.enterContext(patch('urllib.request.OpenerDirector.open',side_effect=AssertionError('no network')))
        self.enterContext(patch.object(s,'today',return_value=DAY))
        self.enterContext(patch.object(s,'now',return_value=AT))
        self.check=self.enterContext(patch.object(s,'check'))
        self.source=self.enterContext(patch.object(s,'collect',side_effect=self.collect))
        self.w=self.enterContext(s.staging(self.home,True,9000))
        self.receipts={'eac':{'n':2},'guide':{},'trois':{}}

    def collect(self,state,site,history,operation,until,*,in_pause):
        self.assertIs(in_pause,True)
        self.assertEqual(operation,'update')
        self.assertEqual(history,self.previous)
        self.assertEqual(until,300+s.WINDOW)
        self.assertEqual([f.name for f in state.iterdir()],['eac.json'])
        self.assertEqual((state/'eac.json').read_bytes(),b'before')
        self.assertFalse(list(site.iterdir()))
        self.assertNotEqual(site,self.web)
        self.assertNotEqual(state,self.home)
        for name in ('trois.json.gz','fts-guide.json.gz','eac.json','eac-1.json.gz','eac-log-34.bin'):
            put(site/name,b'new')
            put(state/name,b'new')
        for name in ('trois.json','fts-guide.json'):
            put(site/name,b'new')
        return self.receipts

    def run_stage(self,elapsed=4.2):
        return self.w.during(DAY,3600,clock=iter([300,300+elapsed]).__next__)

    def test_only_once_time_is_not_rounded_down(self):
        self.assertEqual(self.run_stage(),3596)
        self.assertEqual(self.run_stage(),3600)
        self.source.assert_called_once()
        self.assertEqual((self.home/'eac.json').read_bytes(),b'before')
        self.assertFalse((self.web/'eac.json').exists())
        self.assertEqual(self.w.install(self.web,self.previous),self.receipts)
        self.assertEqual(self.check.call_count,3)
        self.assertEqual((self.home/'eac.json').read_bytes(),b'new')
        self.assertEqual((self.home/'private.bin').read_bytes(),b'not part of public data')
        self.assertFalse((self.web/'private.bin').exists())
        self.assertEqual((self.web/'index.html').read_bytes(),b'before')
        self.assertEqual(read(self.home/'joblog.json'),self.previous)
        self.assertFalse((self.home/'fts-guide.json').exists())
        with self.assertRaises(Refuse):self.w.install(self.web,self.previous)

    def test_no_time_or_wrong_day(self):
        for amount in (0,100,s.WINDOW+s.RESERVE-1):
            self.assertEqual(self.w.during(DAY,amount,clock=lambda:300),amount)
        self.assertEqual(self.w.during(shift(DAY,1),3600,clock=lambda:300),3600)
        self.w.cutoff=300+s.WINDOW+s.RESERVE-1
        self.assertEqual(self.run_stage(),3600)
        self.source.assert_not_called()

    def test_nonmonotonic_and_time_exhausted(self):
        for elapsed,expected in ((-1,3600),(math.inf,3600),(math.nan,3600),(3600,0),(3700,0)):
            with s.staging(self.home,True,9000)as self.w:
                self.assertEqual(self.run_stage(elapsed),expected)

    def test_only_allowed_names(self):
        self.assertEqual(s.cap('eac-2.json.gz',True),s.conformity.PACK_MAX)
        self.assertEqual(s.cap('eac-log-59.bin',False),s.doc_archive.MAX_BYTES)
        for name in ('eac-log-60.bin','eac-8.json.gz','../trois.json','manifest.json','eac.json.gz',
                     'index.html','trois.json.','token','source.bin','checks'):
            for public in (True,False):self.assertEqual(s.cap(name,public),0)
        self.assertEqual(s.cap('trois.json',False),0)

    def test_temporary_copy_failure_does_not_cancel_normal_retry(self):
        self.source.side_effect=OSError()
        self.assertEqual(self.run_stage(),3596)
        self.assertFalse(self.w.ready)
        self.assertEqual((self.home/'eac.json').read_bytes(),b'before')
        self.assertFalse((self.web/'eac.json').exists())

    def test_invalid_trial_is_not_promoted(self):
        self.check.side_effect=Refuse('invalid')
        self.run_stage()
        self.assertFalse(self.w.ready)
        self.assertEqual((self.home/'eac.json').read_bytes(),b'before')

    def test_no_stage_on_redeploy(self):
        with s.staging(self.home,False,9000)as w:self.assertIsNone(w)
        self.source.assert_not_called()

    def refused(self):
        with self.assertRaises(Refuse):self.w.install(self.web,self.previous)
        self.assertFalse((self.web/'trois.json').exists())

    def test_changed_day_after_retry(self):
        self.run_stage()
        with patch.object(s,'today',return_value=shift(DAY,1)):self.refused()

    def test_changed_history_after_retry(self):
        self.run_stage()
        self.previous.append({'action':'redeploy'})
        self.refused()

    def test_changed_report_after_retry(self):
        self.run_stage()
        self.w.result['eac']['n']=7
        self.refused()

    def test_changed_previous_after_retry(self):
        self.run_stage()
        put(self.home/'eac.json',b'another')
        self.refused()
        self.assertEqual((self.home/'eac.json').read_bytes(),b'another')

    def test_changed_archive_after_retry(self):
        self.run_stage()
        put(self.w.state/'eac-1.json.gz',b'other')
        self.refused()

    def test_extra_file(self):
        self.run_stage()
        put(self.w.site/'customer.csv',b'not allowed')
        self.refused()

    def test_broken_symlink(self):
        self.run_stage()
        (self.w.site/'eac-2.json.gz').symlink_to(self.home/'invalid')
        self.refused()

    def test_changed_page(self):
        self.run_stage()
        put(self.w.site/'fts-guide.json',b'other')
        self.refused()

    def test_no_overwrite(self):
        self.run_stage()
        put(self.web/'trois.json.gz',b'other')
        expected=(self.web/'trois.json.gz').read_bytes()
        self.refused()
        self.assertEqual((self.web/'trois.json.gz').read_bytes(),expected)

    def test_four_attempts_and_the_last_pause_only(self):
        st=MagicMock(test=False)
        st.current.return_value={'head':HEAD}
        st.home=self.home
        st.event.side_effect=lambda x:x
        def fail(obj,date,attempt):
            raise Refuse('external outage')
        calls=[]
        def mark(d,n):
            calls.append(('used',d,n))
            return n-11
        def wait(seconds,i,total):
            calls.append(('wait',seconds,i,total))
        with patch.object(daily,'today',return_value=DAY),patch.object(daily,'collect',side_effect=fail)as pull,\
             patch.object(daily,'wait_for_retry',side_effect=wait),patch.object(daily,'tell',side_effect=lambda s,b,e,*args:e),\
             patch.object(dailylog,'last_report',return_value=None),patch.object(self.w,'during',side_effect=mark),\
             patch('libipro.observer.later',return_value=False),patch('libipro.bulletin_watch.use_pause',return_value=3198):
            event=daily.job(st,bot=MagicMock(),probes=[],references=self.w)
        self.assertEqual(event['state'],'error')
        self.assertEqual(pull.call_count,4)
        self.assertEqual(calls,[('wait',3198,2,4),('wait',3198,3,4),('used',DAY,3198),('wait',3187,4,4)])
        st.publish.assert_not_called()


class RegistryBudget(unittest.TestCase):
    def test_release_path_keeps_normal_limit(self):
        self.assertEqual(s.conformity._registry_deadline(3000,clock=lambda:101),691)
        self.assertEqual(s.conformity._registry_deadline(301,clock=lambda:101),301)
        with patch.object(s.trois,'stage'), patch.object(s.conformity,'stage') as register, patch.object(s.fts_guide,'stage'):
            s.collect('from','to',[],'update',3000)
            self.assertIsNone(register.call_args.kwargs['shared_until'])

    def test_slow_first_register_cannot_create_more_time(self):
        calc=s.conformity._registry_deadline
        self.assertEqual(calc(1800,1480,clock=lambda:304),1480)
        self.assertEqual(calc(1800,1480,clock=lambda:890),1480)
        self.assertEqual(calc(1800,1480,clock=lambda:900),1490)
        self.assertEqual(calc(1800,1480,clock=lambda:1600),1800)
        self.assertEqual(calc(5000,4900,clock=lambda:310),1490)
        self.assertRaises(Refuse,calc,1800,1801,clock=lambda:300)
        self.assertRaises(Refuse,calc,1800,True,clock=lambda:300)
        self.assertRaises(Refuse,calc,1800,float('nan'),clock=lambda:300)

    def test_pause_reserves_time_for_guide_and_checks(self):
        order=[]
        with patch.object(s.time,'monotonic',return_value=325), \
                patch.object(s.trois,'stage',side_effect=lambda *a:order.append('marks')), \
                patch.object(s.conformity,'stage',side_effect=lambda *a,**kw:order.append('documents')) as register, \
                patch.object(s.fts_guide,'stage',side_effect=lambda *a:order.append('guide')) as guide:
            s.collect('from','to',[],'update',1800,in_pause=True)
            self.assertEqual(order,['marks','documents','guide'])
            self.assertEqual(register.call_args.kwargs['shared_until'],1480)
            self.assertIs(register.call_args.kwargs['catalogue'],s.archive_index.observe)
            self.assertEqual(guide.call_args.args[-1],1800)
            self.assertRaises(Refuse,s.collect,'from','to',[],'redeploy',1800,in_pause=True)
            register.assert_called_once()
