"""Isolated ZIP and transport fixtures. No public records or network calls."""
from copy import deepcopy
from email.message import Message
import io
import random
import tempfile
import time
import unittest
import urllib.error
import zipfile
from pathlib import Path
from unittest.mock import Mock, patch
from libipro import archive_index as idx, conformity, pulse
from libipro.core import Refuse, raw, digest, shift
from tests.test_conformity import DAY, moment, org, make


class Pipe(io.BytesIO):
    def seek(self, *args):
        raise io.UnsupportedOperation()


class Named(zipfile.ZipInfo):
    def _encodeFilenameFlags(self):
        return self.filename.encode('utf8'), self.flag_bits | 0x800


def sample(asof=DAY, *, version='1.0.1', kind='full', prefix='P.TS.01', size=100001,
           too_big=False, filename=None, extra=False, number=0):
    names = ['P.TS.01_1.0.1_0001.json',filename or 'P.TS.01_1.0.1_0002.json']
    meta = dict(process_code=prefix, process_version=version, archive_type=kind,
                files=names, records_count=size, snapshot_at=asof+'T00:00:00+03:00')
    if extra:
        meta['address'] = 'unexpected'
    out = Pipe()
    with zipfile.ZipFile(out, 'w') as archive:
        for filename, content in zip([*names,'metadata.json'], [
                random.Random(number).randbytes(idx.READ+1200), b'[]',
                raw(meta)+(b' '*40_000 if too_big else b'')]):
            entry=Named(filename)
            archive.writestr(entry, content, compress_type=zipfile.ZIP_DEFLATED)
    b=out.getvalue()
    return len(b), b[-idx.READ:]


def watch(previous=None, *, at=DAY, buf=None, **knobs):
    return idx.observe(previous, time.monotonic()+40, clock=lambda:moment(at),
                       get=lambda _:buf or sample(at, **knobs))


class Archive(unittest.TestCase):
    def test_structure_without_rows(self):
        result=watch()
        item=result['last']
        self.assertEqual((item['day'],item['records'],item['files']), (DAY,100001,2))
        self.assertEqual(result['result'], 'read')
        self.assertEqual(idx.confirm(result,moment()),result)
        self.assertNotIn('P.TS.',str(result))
        self.assertIn('опись', pulse.inventory_html({'inventory':result,'attempted':moment()}))

    def test_missing_overlarge_or_invalid(self):
        for args in [dict(too_big=True),dict(kind='delta'),dict(size=True),dict(size=100000),
                     dict(size=200001),dict(extra=True),dict(prefix='P.TS.02'),dict(version='1.0.2'),
                     dict(filename='../test'),dict(filename='P.TS.01_1.0.1_0003.json')]:
            with self.subTest(args=args):
                self.assertEqual(watch(**args)['result'],'review')
        for body in [b'?'*idx.READ, b'']:
            self.assertEqual(watch(buf=(idx.READ+100,body))['result'],'review')

    def test_bad_proof_and_future(self):
        issued=watch()
        for field, value in [('records',True),('day',shift(DAY)),('bytes',0),('tail','n/a'),('at',moment(shift(DAY)))]:
            item={**issued['last'],field:value}
            item['proof']=digest({k:v for k,v in item.items() if k!='proof'})
            self.assertRaises(Refuse,idx.verify,item,moment())
        invalid=deepcopy(issued)
        invalid['last']['records']+=1
        self.assertRaises(Refuse,idx.confirm,invalid,moment())
        self.assertEqual(watch(buf=sample(shift(DAY)))['result'],'review')
        self.assertRaises(Refuse,idx.confirm,{**issued,'last':None},moment())
        self.assertRaises(Refuse,idx.confirm,{**issued,'text':'external'},moment())
        self.assertRaises(Refuse,idx.confirm,{**issued,'attempt':moment(shift(DAY))},moment())

    def test_changed_within_day_does_not_replace(self):
        first=watch()
        duplicate=watch(first)
        self.assertEqual(duplicate,first)
        revised=watch(first,size=100002)
        self.assertEqual(revised['result'],'review')
        self.assertEqual(first['last'],revised['last'])
        next_day=watch(first,at=shift(DAY))
        self.assertEqual(next_day['last']['day'],shift(DAY))
        held=watch(next_day,at=shift(DAY),buf=sample())
        self.assertEqual(held['result'],'review')
        self.assertEqual(held['last'], next_day['last'])

    def test_deadlines_refusals_retain_previous(self):
        old=watch()
        for blocked,budget,state in [(False,-20,'limited'),(True,90,'unavailable')]:
            get=Mock(side_effect=AssertionError)
            result=idx.observe(old,time.monotonic()+budget,blocked=blocked,get=get,clock=moment)
            self.assertEqual(result['last'],old['last'])
            self.assertEqual(result['result'],state)
            get.assert_not_called()
        for err in [TimeoutError(),urllib.error.HTTPError(idx.ADDRESS,403,'',None,None),
                    ConnectionError(),OSError()]:
            bad=idx.observe(old,time.monotonic()+50,clock=moment,get=Mock(side_effect=err))
            self.assertEqual((bad['last'],bad['result']),(old['last'],'unavailable'))

    def test_redeploy_preserves_original_evidence(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            state=root/'state'
            state.mkdir()
            h=[]
            def obtain(d,deadline):
                return org() if d=='org' else make(d)
            def inventory(prev,until,blocked,clock):
                return idx.observe(prev,until,blocked=blocked,clock=clock,get=lambda _:sample())
            for pos,op in enumerate(['update','redeploy']):
                dest=root/str(pos)
                dest.mkdir()
                stamp=moment(shift(DAY,pos))
                with patch.object(conformity.time,'sleep'):
                    result=conformity.stage(state,dest,h,op,time.monotonic()+90,
                        get=obtain,probe=lambda _:None,clock=lambda:stamp,
                        catalogue=inventory if not pos else Mock(side_effect=AssertionError))
                entry={'at':stamp,'eac':result}
                h.append(entry)
                conformity.validate_site(dest,state,entry,stamp)
                meta=conformity.local(dest)
                self.assertEqual(meta['inventory']['attempt'],moment())
                self.assertEqual(meta['inventory']['last']['day'],DAY)
                self.assertNotIn('inventory',conformity.summary(meta))
                tamper=deepcopy(meta)
                tamper['inventory']['last']['records']+=1
                self.assertRaises(Refuse,conformity.verify,tamper)


class Response(io.BytesIO):
    def __init__(self, code, body, headers):
        super().__init__(body)
        self.url=idx.ADDRESS
        self.status=code
        self.headers=Message()
        for k,v in headers.items():
            self.headers[k]=v

    def geturl(self):
        return self.url


class Network(unittest.TestCase):
    def setUp(self):
        size,buf=sample()
        self.post=size
        self.body=buf
        common={'ETag':'"'+'1'*32+'"'}
        self.head=Response(200,b'',dict(common,**{'Content-Length':str(size),'Accept-Ranges':'bytes'}))
        self.get=Response(206,buf,dict(common,**{'Content-Length':str(len(buf)),
              'Content-Range':f'bytes {size-len(buf)}-{size-1}/{size}'}))
        self.op=Mock()
        self.op.open.side_effect=[self.head,self.get]

    def read(self):
        return idx.transfer(time.monotonic()+20, self.op)

    def test_range_get_same_entity(self):
        self.assertEqual(self.read(), (self.post,self.body))
        methods=[]
        for call in self.op.open.call_args_list:
            req=call.args[0]
            self.assertEqual(req.full_url,idx.ADDRESS)
            self.assertLessEqual(call.kwargs['timeout'],10)
            self.assertIsNone(req.data)
            methods.append(req.get_method())
        self.assertEqual(methods,['HEAD','GET'])
        self.assertEqual(req.get_header('If-match'),self.head.headers['ETag'])
        self.assertEqual(req.get_header('Range'),f'bytes={self.post-idx.READ}-{self.post-1}')

    def test_no_unknown_host_or_redirect(self):
        self.head.url='https://example.invalid/'
        self.assertRaises(Refuse,self.read)
        self.assertEqual(self.op.open.call_count,1)

    def test_changed_etag(self):
        self.get.headers.replace_header('ETag','"'+'2'*32+'"')
        self.assertRaises(Refuse,self.read)

    def test_no_duplicate_headers(self):
        self.get.headers['Content-Length']='1'
        self.assertRaises(Refuse,self.read)

    def test_no_download_if_range_ignored(self):
        self.get.status=200
        self.get.read=Mock(side_effect=AssertionError)
        self.assertRaises(Refuse,self.read)
        self.get.read.assert_not_called()

    def test_no_misaligned_range(self):
        self.get.headers.replace_header('Content-Range','bytes 0-69999/90000')
        self.assertRaises(Refuse,self.read)

    def test_no_huge_or_weak_header(self):
        self.head.headers.replace_header('ETag','W/' + self.head.headers['ETag'])
        self.assertRaises(Refuse,self.read)
        self.assertEqual(self.op.open.call_count,1)

    def test_expired(self):
        self.assertRaises(TimeoutError,idx.transfer,time.monotonic(),self.op)
        self.op.open.assert_not_called()
