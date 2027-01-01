"""Only local examples. Both public formats must agree, and neither is a financial source."""
from copy import deepcopy
import tempfile
from unittest import TestCase
import urllib.error
from libipro import core as c,portal as p,portal_json as aux

DAY='2026-12-30'
ID='0001202612280113'
TITLE='"О внесении изменений в часть вторую Налогового кодекса Российской Федерации"'


def record(k='tax',i=1):
    typ=next(iter(aux.KINDS[k]))
    name=aux.KINDS[k][typ]
    number='449-ФЗ'if k=='tax'else'1839'
    text=name+' от 28.12.2026 № '+number
    subject=TITLE if k=='tax' else '"О порядке ввоза"'
    return dict(eoNumber=ID if i==1 else '000120261228'+str(7000+i).zfill(4),
          publishDateShort='2026-12-28T00:00:00',viewDate='28.12.2026',
          id='12345678-1234-4321-aabb-'+str(i).zfill(12),pagesCount=3,pdfFileLength=109547,
          number=number,documentDate='2026-12-28T00:00:00',documentTypeId=typ,
          signatoryAuthorityId=aux.AUTHOR[k],title=text+'<br /> '+subject,
          complexName=text+'\n '+subject)


def page(k='tax', values=None, total=1, index=1):
    return dict(items=values if values is not None else [record(k)],itemsTotalCount=total,
                currentPage=index,itemsPerPage=200,pagesTotalCount=(total+199)//200)


def html(k='tax',extra=''):
    text=' '.join(record(k)['complexName'].split())
    return (f'<main>Показаны на странице: с 1 по 1 из 1 <a class="documents-item-name" '
            f'href="/document/{ID}">{text}{extra}</a></main>').encode()


def both(sequence,k='tax',room=True):
    stack=iter(sequence)
    def read(path,cap):
        fmt,reply=next(stack)
        if path!=(p.addresses(k,DAY)[len(p.TLS):] if fmt=='html' else aux.address(k,DAY,1)):
            raise AssertionError(path)
        if isinstance(reply,Exception):raise reply
        return reply
    return aux.compare(k,DAY,read,lambda _:None,lambda:room)


class OfficialPublicLists(TestCase):
    def test_two_distinct_encodings_same_content(self):
        for key in ('tax','gov'):
            pages,pair=both([('html',html(key)),('json',c.raw(page(key)))],key)
            self.assertEqual(pair['formats'],['html','json'])
            self.assertEqual(pair['matched'],c.digest(pages['titles']))
            self.assertEqual(pages['titles'][ID][0],c.sha(' '.join(record(key)['complexName'].split()).encode()))
            self.assertNotEqual(pair['previous'],pages['pages'])

    def test_ordinary_search_unavailable_two_complete_api_lists(self):
        raw=c.raw(page())
        _,pair=both([('html',TimeoutError()),('json',raw),('json',raw)])
        self.assertEqual(pair['formats'],['json','json'])
        self.assertEqual(pair['scans'],2)

    def test_secondary_timeout_uses_another_full_page(self):
        _,pair=both([('html',html()),('json',ConnectionResetError()),('html',html())])
        self.assertEqual(pair['formats'],['html','html'])

    def test_changing_lists_need_two_successive_equal_versions(self):
        raw=c.raw(page())
        with self.assertRaises(c.Refuse):
            both([('html',html(extra=' X')),('json',raw),('html',html(extra=' Y'))])
        _,pair=both([('html',html(extra=' X')),('json',raw),('html',html())])
        self.assertEqual(pair['formats'],['html','json','html'])
        self.assertEqual(pair['scans'],3)
        with self.assertRaises(TimeoutError):
            both([('html',html(extra=' X')),('json',raw),('html',TimeoutError())])

    def test_retry_is_bounded_and_respects_server(self):
        with self.assertRaises(TimeoutError):both([('html',TimeoutError())],room=False)
        with self.assertRaises(TimeoutError):both([('html',TimeoutError()),('json',TimeoutError())])
        for code in (301,403,429,503):
            with self.assertRaises(urllib.error.HTTPError):
                both([('html',urllib.error.HTTPError('',code,'',{},None))])

    def test_only_exact_public_queries(self):
        for k in ('gov','tax'):
            url=aux.address(k,DAY,1)
            aux.allowed(url)
            for bad in (url+'&Index=2',url+'&query=bad',url.replace('Size=200','Size=10'),
                        url+'#x',url.replace('Index=1','Index=33'),url.replace('2026','2001',1),
                        url.replace('Documents','Document'),url.replace('From=','From=z')):
                with self.assertRaises((ValueError,KeyError)):aux.allowed(bad)
        for n in (0,True,-1,33):
            with self.assertRaises(ValueError):aux.address('gov',DAY,n)

    def test_tax_title_wrong_recipient_dates_or_issuer_rejected(self):
        for name,value in [('eoNumber','000120261228555'), ('eoNumber','0001202612290113'),
             ('viewDate','27.12.2026'),('publishDateShort','2026-12-30T00:00:00'),
             ('documentDate','2027-01-01T00:00:00'),('signatoryAuthorityId',aux.AUTHOR['gov']),
             ('documentTypeId',next(iter(aux.KINDS['gov']))),('pdfFileLength',0),
             ('pagesCount',True),('id','x'),('number','12-ФЗ'),('title','Налогового кодекса')]:
            with self.subTest(name=name),self.assertRaises(ValueError):
                aux.row(dict(record(),**{name:value}),'tax',p.start('tax',DAY),DAY)
        for title in ('Налогового кодекса<script>', 'Только название','Налогового кодекса'+'я'*4400):
            x=record()
            for k in ('title','complexName'):x[k]=x[k].replace(TITLE,title)
            with self.assertRaises(ValueError):aux.row(x,'tax',p.start('tax',DAY),DAY)

    def test_clipped_lists_bad_counters_and_repeated_keys(self):
        for name,value in [('itemsTotalCount',True),('currentPage',2),('itemsPerPage',10),
                           ('pagesTotalCount',0),('itemsTotalCount',6500),('items',[])]:
            raw=c.raw(dict(page(),**{name:value}))
            with self.subTest(name=name),self.assertRaises(ValueError):
                aux.catalogue('tax',DAY,lambda *_:raw)
        for raw in (b'{"items":[],"items":[]}',b'{"extra":NaN}',b'[]',b'not JSON',b'',
                    c.raw(page(values=[record(),record()],total=2))):
            with self.assertRaises(ValueError):aux.catalogue('tax',DAY,lambda *_:raw)

    def test_whole_sections_only(self):
        first=page(values=[record(i=i)for i in range(1,201)],total=201)
        last=page(values=[record(i=201)],total=201,index=2)
        def two(z):
            replies=iter([c.raw(first),c.raw(z)])
            return aux.catalogue('tax',DAY,lambda *_:next(replies))
        self.assertEqual(len(two(last)['titles']),201)
        for bad in [dict(last,itemsTotalCount=202),dict(last,currentPage=1),
                    dict(last,items=[record()]),dict(last,items=[dict(record(i=201),id=record()['id'])])]:
            with self.assertRaises(ValueError):two(bad)

    def test_proof_is_checked_without_updating_rates(self):
        stamp=DAY+'T10:00:00+00:00'
        r=dict(day=DAY,started=stamp,attempt=1,status='error',head='a'*64,trace={'ref':1},
               steps={k:dict(reason='network',state='error',seen=0)for k in p.KEYS})
        first=deepcopy(r)
        events=[{'url':p.addresses('tax',DAY),'error':'URLError <urlopen error timed out>'}]
        def get(path,cap,until):
            return c.raw(page()) if path.startswith(aux.API) else html()
        with tempfile.TemporaryDirectory() as tmp:
            result=p.capture(tmp,r,events,dual=True,reader=get,pause=lambda _:None,current=lambda:stamp,
                             announce=lambda _:None)
            self.assertFalse(result['authority'])
            self.assertEqual(result['method'],'http')
            self.assertEqual(r,first)
            self.assertEqual(p.evidence(tmp,r),result)
            self.assertEqual(result['formats'],{'tax':['html','json']})
            for changed in ({'tax':['html']},{'tax':['json','tls']},{'gov':['json','html']},{}):
                with self.assertRaises(c.Refuse):p.check(dict(result,formats=changed),r)
            receipt=c.read(p.file(tmp,r))
            receipt['pairs']['tax']['formats']=['json','html','json']
            with self.assertRaises(c.Refuse):p.check_pairs(receipt)
