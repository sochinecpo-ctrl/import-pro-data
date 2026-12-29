"""Guard the optional public, offline package. No registry or GitHub traffic."""
import io, tempfile, unittest, zipfile
from unittest.mock import patch
from libipro import portable as z, pulse, distribute as d
from libipro.core import P, Refuse, raw, sha, put, decode, compressed

class Offline(unittest.TestCase):
    def setUp(self):
        place=tempfile.TemporaryDirectory()
        self.addCleanup(place.cleanup)
        self.home=P(place.name).resolve()
        self.key=sha(b'example')
        self.base=("const SCHEMA='importpro/27.1', BASE='"+self.key+"', PACK='sample'").encode()
        self.data=compressed(b'fake trace for a unit test')
        self.trace=dict(kind='checks',sha256=sha(self.data),bytes=len(self.data),
                        path='supplements/checks-'+sha(self.data)+'.json.gz')
        self.path=self.home/'data'/self.trace['path']
        put(self.path,self.data)
        self.obj=dict(date='2026-12-01',head=self.key,sync=dict(day='2026-12-10',head=self.key,trace=self.trace,layers={}))
    def test_no_labelling_after_new_base_or_rollback(self):
        self.assertTrue(z.scope(raw(self.obj),self.base))
        for raw_html in (b'',b'ordinarily web only',self.base+self.base,self.base.replace(self.key.encode(),b'0'*64)):
            self.assertIsNone(z.frozen(self.home,raw_html,{},raw(self.obj),None))
        self.obj['sync']['head']=sha(b'new')
        self.assertFalse(z.scope(raw(self.obj),self.base))
        self.obj.pop('sync')
        self.assertFalse(z.scope(raw(self.obj),self.base))
        with self.assertRaises(Refuse):z.scope(raw(dict(self.obj,simulation=True)),self.base)
    def test_only_pinned_public_bytes(self):
        def get():return z.inputs(self.home,raw(self.obj),None,None,None,None)
        put(self.home/'do-not-use.txt',b'not a publication')
        self.assertEqual(set(get()),{'refLocal30_manifest','refLocal30_checks'})
        for k,v in [('sha256','3'*64),('bytes',0),('bytes',len(self.data)+1),('path','../do-not-use.txt'),('kind','somefile')]:
            with self.subTest(k=k),patch.dict(self.trace,{k:v}),self.assertRaises(Refuse):get()
        put(self.path,self.data[:-1]+bytes([self.data[-1]^1]))
        with self.assertRaises(Refuse):get()
        self.path.unlink()
        self.path.symlink_to(self.home/'do-not-use.txt')
        with self.assertRaises(Refuse):get()
    def test_zip_contains_one_html_with_no_invented_metadata(self):
        blob=b'<!doctype html><html lang="ru"></html>'
        a=z.as_zip(blob)
        self.assertEqual(a,z.as_zip(blob))
        self.assertEqual(z.info(a),dict(sha256=sha(a),bytes=len(a)))
        with zipfile.ZipFile(io.BytesIO(a))as f:
            self.assertEqual(f.namelist(),[z.MEMBER])
            self.assertIsNone(f.testzip())
            self.assertEqual(f.read(z.MEMBER),blob)
            self.assertFalse(f.comment)
            info=f.getinfo(z.MEMBER)
            self.assertEqual((info.extra,info.comment),(b'',b''))
            self.assertEqual(info.external_attr>>16,0o100644)
        with patch.object(z,'MAX_ZIP',len(a)):
            self.assertIsNone(z.as_zip(blob))
            with self.assertRaises(Refuse):z.info(a)
    def test_optional_content_is_pinned(self):
        self.assertIsNone(z.local(self.home))
        for name in ['local.zip','import-pro.zip/other','assets/import-pro.zip','import-proXzip','export.ip35','state/import-pro.zip']:
            self.assertFalse(d.PUBLIC.fullmatch(name))
        self.assertTrue(d.PUBLIC.fullmatch(z.FILE))
        self.assertFalse(d.NAMES.fullmatch('state/'+z.FILE))
        put(self.home/z.FILE,b'not an archive')
        with self.assertRaises(Refuse):z.verify(self.home,b'no',b'unbound')
        with self.assertRaises(Refuse):pulse.confirm(b'',None,b'',None,offline=z.local(self.home))
        with self.assertRaises(Refuse):pulse.local(self.home,b'no')
        (self.home/z.FILE).unlink()
        (self.home/z.FILE).symlink_to(self.path)
        with self.assertRaises(Refuse):z.local(self.home)
    def test_status_pin_is_bounded(self):
        pin=z.info(b'zip')
        day='2026-12-25'
        html,script=pulse.offline_box(pin,'21.12.2026',day)
        self.assertIn('25.12.2026',html)
        self.assertIn('21.12.2026',html)
        self.assertIn('id="save-offline"',html)
        self.assertNotIn('href=',html)
        self.assertIn("redirect:'manual'",script)
        self.assertIn("credentials:'omit'",script)
        for bad in (dict(pin,bytes=True),dict(pin,sha256='0'),dict(pin,bytes=z.MAX_ZIP),dict(pin,sha256='A'*64),{},dict(pin,url='other')):
            with self.assertRaises(Refuse):pulse.offline_box(bad,'21.12.2026',day)
    def test_full_chain_reverts_both_scripts(self):
        # Pinned base in the public repository. No writes to its dist folder.
        root=P(__file__).resolve().parents[1]
        expected=decode((root/'dist/app.json').read_bytes())['sha256']
        html=d.restore_web(root/'docs',expected)
        manifest=raw(self.obj)
        old=z.sb.display_units(z.sb.local_day(html))
        out=z.rewrite(old,manifest)
        self.assertNotEqual(out,old)
        self.assertIn(sha(manifest).encode(),out)
        self.assertEqual(z.rewrite(out,manifest,reverse=True),old)
        with self.assertRaises(Refuse):z.rewrite(out,b'different',reverse=True)
        with self.assertRaises(Refuse):z.rewrite(out.replace(b'isolated file',b'isolated filE',1),manifest,reverse=True)
        with self.assertRaises(Refuse):z.rewrite(out,manifest)

class ArchivePortability(unittest.TestCase):
    body=bytes(range(256))*20+b'*'*170000
    def alternate(self,n):
        out=io.BytesIO()
        info=zipfile.ZipInfo(z.MEMBER)
        info.create_system=3
        info.external_attr=0o100644<<16
        with zipfile.ZipFile(out,'w',allowZip64=False)as f:
            f.writestr(info,self.body,compress_type=zipfile.ZIP_DEFLATED,compresslevel=n)
        return out.getvalue()

    def test_different_deflate_same_bytes_and_envelope(self):
        a=z.as_zip(self.body)
        b=self.alternate(9)
        self.assertNotEqual(a,b)
        for value in (a,b,self.alternate(0)):
            z.verify_member(value,self.body)
            with self.assertRaises(Refuse):z.verify_member(value,self.body+b'!')
            with self.assertRaises(Refuse):z.verify_member(value,self.body[::-1])

    def test_all_headers_and_plaintext_are_checked(self):
        a=z.as_zip(self.body)
        for i in [*range(30+len(z.MEMBER)),*range(len(a)-46-22-len(z.MEMBER),len(a))]:
            with self.subTest(i=i),self.assertRaises(Refuse):
                z.verify_member(a[:i]+bytes([a[i]^1])+a[i+1:],self.body)
        for v in [a[1:],a[:-1],b' '+a,a+b' ',a+a,None,bytes(len(a)),a[:52]+b'\xff'*64+a[116:]]:
            with self.assertRaises(Refuse):z.verify_member(v,self.body)

    def test_extra_compressed_data_and_size_lie(self):
        import struct,zlib
        a=z.as_zip(self.body)
        start=30+len(z.MEMBER);end=len(a)-22-46-len(z.MEMBER)
        def replace(stream):
            data=bytearray(a[:start]+stream+a[end:])
            pos=start+len(stream)
            for off,x in [(18,len(stream)),(pos+20,len(stream)),(len(data)-6,pos)]:
                struct.pack_into('<I',data,off,x)
            return bytes(data)
        raw=a[start:end]
        z.verify_member(replace(raw),self.body)
        for v in [raw[:-1],raw+b' ',raw+raw,zlib.compress(self.body*3,wbits=-15),zlib.compress(self.body,wbits=15)]:
            with self.assertRaises(Refuse):z.verify_member(replace(v),self.body)
