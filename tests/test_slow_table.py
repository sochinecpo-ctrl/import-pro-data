"""Slow public table and transport failures. Never use the unrendered HTML as proof."""
import subprocess
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch
from libipro import dailylog, register as r
from libipro.core import ROOT, Refuse, raw


class SlowTable(TestCase):
    def test_bounded_second_browser_and_no_partial_rows(self):
        sample = {'test': 'complete'}
        for elapsed in (3, 182, 290, 300):
            with self.subTest(elapsed=elapsed), patch('time.sleep') as pause, \
                    patch('time.monotonic',side_effect=[37,37+elapsed+2.5]), \
                    patch('subprocess.run',side_effect=[
                        SimpleNamespace(returncode=3,stdout=raw({'partial': 1})),
                        SimpleNamespace(returncode=0,stdout=raw(sample))]) as run:
                self.assertEqual(r.capture(),sample)
                pause.assert_called_once_with(2.5)
                self.assertEqual([a.kwargs['timeout'] for a in run.call_args_list],
                                 [300,min(300,370-elapsed)])

    def test_navigation_timeout_is_not_a_format_error_or_success(self):
        for code,reason,error in [(3,'network',r.TableTimeout),(2,'format',Refuse)]:
            child=SimpleNamespace(returncode=code,stdout=b'{"total":46}',stderr=b'private path or remote error')
            with self.subTest(exit=code),patch('subprocess.run',return_value=child) as run, \
                    patch('time.sleep'),self.assertRaises(error) as cm:
                r.capture()
            self.assertNotIn('private',str(cm.exception))
            self.assertEqual(run.call_count,2)
            self.assertEqual(dailylog.reason([{'status':200}],cm.exception),reason)

    def test_expired_window_does_not_start_another_process(self):
        with patch('time.monotonic',side_effect=[0,373]),patch('time.sleep'), \
                patch('subprocess.run',return_value=SimpleNamespace(returncode=3)) as run:
            self.assertRaises(r.TableTimeout,r.capture)
            self.assertEqual(1,run.call_count)

    def test_document_can_load_slowly_only_with_the_right_address(self):
        src = """
const assert=require('node:assert/strict')
const {navigate,NavigationTimeout}=require('./ci/read-register.cjs')
const link='https://remedies.eaeunion.org/dimd/ru/security/actions?actual=true'
async function exercise(code,address,final,at){
 const visits=[]
 let current=link
 const timeout=()=>{throw Object.assign(Error('do not expose this path'),{name:'TimeoutError'})}
 await navigate({
  goto:async(url,opt)=>{
   visits.push(url)
   assert.equal(url,link)
   assert.deepEqual(opt,{waitUntil:'commit',timeout:46000})
   if(at==='opening')timeout()
   return {status:()=>code,url:()=>address}
  },
  url:()=>current,
  waitForLoadState:async(state,opt)=>{
   assert.equal(state,'domcontentloaded')
   assert.equal(opt.timeout,245000)
   current=final
   if(at==='reading')timeout()
  }
 })
 assert.deepEqual(visits,[link])
}
;(async()=>{
 await exercise(200,link,link)
 for(const phase of ['opening','reading'])
  await assert.rejects(exercise(200,link,link,phase),
    e=>e instanceof NavigationTimeout&&!e.message.includes('expose'))
 for(const code of [204,206,302,403,429,500])
  await assert.rejects(exercise(code,link,link),/Адрес/)
 for(const a of [link+'#other',link.replace('https:','http:')]){
  await assert.rejects(exercise(200,a,link),/Адрес/)
  await assert.rejects(exercise(200,link,a),/Адрес/)
 }
})().catch(e=>{console.error(e.message);process.exitCode=1})
"""
        run=subprocess.run(['node','-'],cwd=ROOT,input=src,text=True,capture_output=True,timeout=20)
        self.assertEqual(run.returncode,0,run.stderr[:1000])
