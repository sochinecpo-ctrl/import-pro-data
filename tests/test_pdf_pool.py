"""The public PDF pool can reduce traffic, never replace today's reading."""
import io
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from libipro import pdf_pool as pool, hosted, distribute
from libipro.core import Refuse, ROOT, sha, read, put, checksum
from libipro.fetch import Download

URL='https://eec.eaeunion.org/comission/department/catr/ett/ru.2022/table.pdf'
SECOND='https://docs.eaeunion.org/upload/files/example.PDF'
DOC=b'%PDF-1.5\npublic fixture'
AT='2027-01-01T04:00:00+00:00'
CHECK='2027-01-01T04:01:00+00:00'
DAY='2027-01-02T03:15:00+00:00'
TAG='"304a-aa"'
MOD='Wed, 01 Jul 2026 06:58:57 GMT'


class Pool(TestCase):
    def setUp(self):
        root=TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.p=Path(root.name).resolve()
        self.one=self.p/'one'
        self.two=self.p/'two'
        self.blob=self.p/pool.OBJECT
        self.known={}
        mock=patch.object(pool,'evidence',return_value=self.known)
        mock.start()
        self.addCleanup(mock.stop)
        self.seed(URL,DOC)

    def seed(self,url,data):
        key=sha(data)
        self.known[url]=(key,CHECK)
        meta=dict(receivedAt=AT,checkedAt=CHECK,url=url,sha=key,etag=TAG,modified=MOD)
        put(self.one/'cache'/'urls'/(sha(url.encode())+'.json'),meta)
        put(self.one/'cache'/'objects'/key,data)

    def publish(self):
        pin=pool.pack(self.one,self.blob,CHECK)
        put(self.two/pool.POINTER,pin)
        self.assertEqual(checksum(self.blob),pin['sha256'])
        return pin

    def rejected(self,at=DAY):
        with self.assertRaises(Refuse):pool.restore(self.two,self.blob,at)
        self.assertFalse((self.two/'cache').exists())

    def test_public_pdf_allowlist(self):
        for url in (URL,SECOND):
            self.assertTrue(pool.eligible(url))
        for url in (URL+'?path=data.pdf',URL+'?',SECOND.replace('upload','private'),
                    URL+'.html','https://www.cbr.ru/upload/q.pdf',
                    'https://customs.gov.ru/upload/x.pdf','https://docs.eaeunion.org/upload/sheet.xlsx'):
            self.assertFalse(pool.eligible(url),url)
        for url in (URL.replace('https','http'),URL+'#id',URL.replace('eec','local'),
                    URL.replace('/ru.2022/','/%2e%2e/')):
            self.assertRaises(Refuse,pool.eligible,url)

    def test_same_immutable_body_has_separate_url_entries(self):
        self.seed(SECOND,DOC)
        pin=self.publish()
        self.assertEqual(pin['count'],2)
        self.assertEqual(pool.restore(self.two,self.blob,DAY),2)
        self.assertEqual(len(list((self.two/'cache/objects').iterdir())),1)
        self.assertEqual(len(list((self.two/'cache/urls').iterdir())),2)
        self.assertNotIn(CHECK.encode(),self.blob.read_bytes())

    def test_only_data_with_exact_receipt(self):
        for value in [(sha(b'else'),CHECK),(sha(DOC),AT)]:
            self.known[URL]=value
            self.assertIsNone(pool.pack(self.one,self.blob,CHECK))
        self.assertFalse(self.blob.exists())

    def test_disallow_extra_fields_invalid_dates_and_weak_validators(self):
        link=next((self.one/'cache/urls').iterdir())
        meta=read(link)
        for bad in [dict(filename='x'),dict(etag='W/'+TAG),dict(etag=TAG+'\r\nX: bad'),
                    dict(modified='yesterday'),dict(receivedAt=DAY)]:
            put(link,{**meta,**bad})
            self.assertIsNone(pool.pack(self.one,self.blob,CHECK))
            self.assertFalse(self.blob.exists())

    def test_private_and_unlisted_files_never_saved(self):
        for name in ('invoice.xlsx','state/file.pdf','cache/objects/'+sha(b'unknown'),'cache/urls/test.json'):
            put(self.one/name,b'private data')
        mark=self.publish()
        self.assertEqual(mark['count'],1)
        self.assertNotIn(b'private data',self.blob.read_bytes())
        self.assertNotIn(URL.encode(),(self.two/pool.POINTER).read_bytes())

    def test_untrusted_pool_cannot_write_even_with_partial_header(self):
        self.seed(SECOND,b'%PDF-1.7\nanother')
        val=self.publish()
        body=self.blob.read_bytes()
        for bad in (body[:-1],body+b'tail',body[:-1]+b'?',body.replace(b'upload',b'secret'),
                    body.replace(sha(DOC).encode(),b'../a'+b'0'*60),b'bad',pool.MAGIC+b'\xff'*4):
            put(self.blob,bad)
            self.rejected()
            put(self.two/pool.POINTER,dict(val,sha256=sha(bad),bytes=len(bad)))
            self.rejected()
            put(self.two/pool.POINTER,val)

    def test_unlisted_or_expired_body_cannot_skip_a_fresh_download(self):
        self.publish()
        self.rejected('2027-01-08T04:00:00+00:00')
        self.rejected('2026-12-31T03:00:00+00:00')
        self.known.clear()
        self.rejected()

    def test_non_pdf_and_wrong_bytes_do_not_create_a_pin(self):
        self.seed(URL,b'<html/>')
        with self.assertRaises(Refuse):pool.pack(self.one,self.blob,CHECK)
        self.assertFalse((self.one/pool.POINTER).exists())

    def test_preexisting_cache_is_never_overwritten(self):
        self.publish()
        existing=self.two/'cache/other'
        put(existing,b'old')
        self.assertRaises(Refuse,pool.restore,self.two,self.blob,DAY)
        self.assertEqual(existing.read_bytes(),b'old')

    def test_link_is_rejected(self):
        self.publish()
        other=self.p/'other'
        self.blob.replace(other)
        self.blob.symlink_to(other)
        self.rejected()

    def test_empty_cache_and_empty_evidence_have_no_output(self):
        s=io.StringIO()
        pool.command('key',self.two,self.blob,DAY,s)
        self.assertEqual(s.getvalue(),'')
        self.assertEqual(pool.restore(self.two,self.blob,DAY),0)

    def test_no_new_receipts_until_server_responds(self):
        self.publish()
        pool.restore(self.two,self.blob,DAY)
        meta=read(next((self.two/'cache/urls').iterdir()))
        self.assertNotIn('checkedAt',meta)
        def get(url,headers,limit):
            self.assertEqual(headers.get('If-None-Match'),TAG)
            self.assertEqual(headers.get('If-Modified-Since'),MOD)
            return 304,{'ETag':TAG},b''
        client=Download(self.two/'cache',transport=get,delay=0)
        self.assertEqual(client.events,[])
        with patch('libipro.fetch.now',return_value=DAY):
            result=client.get(URL)
        self.assertEqual((result.status,result.read(),result.changed),(304,DOC,False))
        self.assertEqual((result.receivedAt,result.checkedAt),(AT,DAY))

    def test_timeout_or_bad_validator_never_serves_fallback(self):
        self.publish()
        pool.restore(self.two,self.blob,DAY)
        for response in ((304,{},b''),(304,{'ETag':TAG},b'x'),(304,{'ETag':'"other"'},b''),
                         (304,{'Last-Modified':MOD,'ETag':'W/'+TAG},b''),(404,{},b'')):
            client=Download(self.two/'cache',transport=lambda *a:response,retries=0)
            self.assertRaises(Refuse,client.get,URL)
            self.assertFalse(any(e.get('status') in (304,200) for e in client.events))
        def timeout(*a):raise TimeoutError()
        self.assertRaises(Refuse,Download(self.two/'cache',transport=timeout,retries=0).get,URL)

    def test_conflicting_etag_requires_unconditional_read_within_retry_budget(self):
        self.publish()
        pool.restore(self.two,self.blob,DAY)
        requests=[]
        def remote(url,headers,limit):
            requests.append(headers)
            if len(requests)==1:return 304,{'ETag':'"other"'},b''
            return 200,{},DOC+b'changed'
        r=Download(self.two/'cache',transport=remote,retries=1,delay=0).get(URL)
        self.assertEqual(r.status,200)
        self.assertEqual(r.read(),DOC+b'changed')
        self.assertNotIn('If-None-Match',requests[1])
        self.assertNotIn('If-Modified-Since',requests[1])

    def test_no_header_injection_or_unchecked_key_on_actions(self):
        s=io.StringIO()
        pin=self.publish()
        pool.command('key',self.two,self.blob,DAY,s)
        self.assertEqual(s.getvalue(),'digest='+pin['sha256']+'\n')
        put(self.two/pool.POINTER,dict(pin,sha256=pin['sha256']+'\nunsafe=1'))
        self.assertRaises(Refuse,pool.command,'key',self.two,self.blob,DAY,s)

    def test_cloud_scope(self):
        self.assertTrue(distribute.NAMES.fullmatch('state/'+pool.POINTER))
        self.assertFalse(distribute.PUBLIC.fullmatch(pool.POINTER))
        self.assertFalse(distribute.PUBLIC.fullmatch(pool.OBJECT))
        self.assertFalse(distribute.NAMES.fullmatch('state/'+pool.OBJECT))
        self.assertFalse(distribute.NAMES.fullmatch('state/cache/'+pool.POINTER))

    def test_active_workflow_requires_exact_template_or_verified_cold_rollback(self):
        plain=(ROOT/hosted.TEMPLATE).read_text()
        variant=(ROOT/hosted.CONDITIONAL).read_text()
        for name,text in [(hosted.TEMPLATE,plain),(hosted.CONDITIONAL,variant),(hosted.PATH,variant)]:
            put(self.p/name,text)
        self.assertEqual(hosted.workflow_digest(self.p),hosted.CONDITIONAL_SHA)
        put(self.p/hosted.PATH,variant.replace(pool.OBJECT,'bad'))
        self.assertRaises(Refuse,hosted.workflow_digest,self.p)
        put(self.p/hosted.CONDITIONAL,variant.replace(pool.OBJECT,'bad'))
        self.assertRaises(Refuse,hosted.workflow_digest,self.p)
        put(self.p/hosted.PATH,plain)
        self.assertEqual(hosted.workflow_digest(self.p),sha(plain.strip('\n').encode()))

    def test_workflow_can_only_store_one_fixed_blob(self):
        source=(ROOT/hosted.CONDITIONAL).read_text()
        self.assertEqual(source.count('uses: actions/cache/'),2)
        self.assertEqual(source.count('path: '+chr(36)+'{{ runner.temp }}/'+pool.OBJECT+'\n'),2)
        self.assertNotIn('restore-keys:',source)
        for part in ['path: state','path: .','push --force','--no-verify','git add .','pull_request','self-hosted']:
            self.assertNotIn(part,source)
        sequence=('distribute verify','unittest discover','pdf_pool key','cache/restore@',
                  'pdf_pool restore','libipro.operator','libipro.hosted record','pdf_pool pack',
                  'distribute seal','git add -- state','distribute check','git push',
                  'cache/save@','upload-pages-artifact','id: bundle','exit 1')
        loc=[source.index(s) for s in sequence]
        self.assertEqual(loc,sorted(loc))
