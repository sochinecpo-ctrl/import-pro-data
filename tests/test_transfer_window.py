"""Exercise wall-time limits without a network, external packages or real delays."""
from copy import deepcopy
import ssl, urllib.error
from unittest import TestCase
from unittest.mock import MagicMock,patch
from libipro import observer as ob,federal as f
from tests.test_federal import AT,STEPS,FRONT,read

class Collection(TestCase):
    def run_archive(self,working,**kwargs):
        idx=deepcopy(read()[0]['index'])
        idx.update(total=230,oldest='2026-07-04',newest='2026-12-16',pages=14,
                   tax=[[v[1],v[0],v[2],v[3]]for v in f.ANCHORS.values()if v[2]])
        spent=[0]
        starts=[]
        def advance(n):
            spent[0]+=n
        def scan(*a,**k):
            advance(working)
            return idx
        def serve(url,limit,cap):
            j=int(url.rstrip('/').split('/')[-1])
            starts.append((j,limit,spent[0]))
            need={6108:76,5572:95}.get(j,2)
            advance(min(limit,need))
            if need>limit:raise TimeoutError()
            return b'%PDF-1.4\nPartial test data\n%%EOF'
        with patch.object(f,'scan',scan):
            data=f.read(AT,STEPS,FRONT,serve,advance,ob.failure,clock=lambda:spent[0],**kwargs)
        return data,starts,spent[0]

    def test_large_volumes_have_enough_time_after_recent_pages(self):
        data,starts,spent=self.run_archive(81)
        self.assertEqual([r[0] for r in starts[-2:]],[6108,5572])
        self.assertEqual(len(starts),10)
        self.assertGreaterEqual(starts[-2][1],100)
        self.assertGreater(starts[-1][1],95)
        self.assertLessEqual(max(r[1]for r in starts),160)
        self.assertTrue(all(limit<=40 for _,limit,_ in starts[:-2]))
        self.assertTrue(all(not proof['fault']for proof in data['files'].values()))
        self.assertLess(spent,375)
        self.assertEqual(f.counts(data)['same'],0)  # tests never stand in for matching bytes

    def test_final_volume_can_still_time_out(self):
        data,starts,spent=self.run_archive(70,budget=198)
        self.assertLessEqual(spent,198)
        self.assertTrue(all(0<time and time+t<=198 for _,time,t in starts))
        self.assertLess(starts[-1][1],40)
        self.assertEqual(data['files'][f.LAW_425],dict(fault='timeout',sha256=None))

    def test_late_start_does_not_open_new_budget(self):
        data,starts,_=self.run_archive(375)
        self.assertEqual(starts,[])
        self.assertTrue(all(row['fault']=='budget'for row in data['files'].values()))

class DirectRead(TestCase):
    def run_chunks(self,last):
        url=f.BASE
        stamp=[100.]
        opener=MagicMock()
        reply=opener.open.return_value.__enter__.return_value
        reply.status=200
        reply.geturl.return_value=url
        reply.headers={'Content-Length':'4'}
        sock=reply.fp.raw._sock
        queue=iter([(b'ab',2),(b'cd',3),(b'',last)])
        def read1(n):
            part,delta=next(queue)
            stamp[0]+=delta
            return part
        reply.read1.side_effect=read1
        with patch.object(ob.urllib.request,'build_opener',return_value=opener),patch.object(ob.time,'monotonic',side_effect=lambda:stamp[0]):
            raw=ob._direct(url,8,32)
            return raw,[call.args[0]for call in sock.settimeout.call_args_list]
    def test_stalled_final_read_cannot_pass(self):
        with self.assertRaises(TimeoutError):self.run_chunks(3.01)
    def test_remaining_read_time(self):
        raw,times=self.run_chunks(.1)
        self.assertEqual(raw,b'abcd')
        self.assertEqual(times,[8,6,3])
    def test_fallback_does_not_restart_elapsed_budget(self):
        mark=[20.]
        def late(*args):
            mark[0]+=11.
            raise urllib.error.URLError(ssl.SSLCertVerificationError('certificate verify failed'))
        with patch.object(ob,'_direct',late),patch.object(ob.time,'monotonic',side_effect=lambda:mark[0]),patch('subprocess.run')as proc,patch.dict(ob.os.environ,{'IMPORT_PRO_NO_CURL':''}):
            with self.assertRaises(TimeoutError):ob._get(f.BASE,10,4096)
            proc.assert_not_called()
