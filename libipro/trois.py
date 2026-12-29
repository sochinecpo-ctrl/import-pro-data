"""Russian customs IP register. Public-only, separate from tariffs and from client data.

The CSV contains contacts, comments and legal identifiers. Never log its contents or
serve the raw rows. The small projection retains source record positions (header is
record 1), not physical line numbers. Observations of a number are NOT a verdict.
"""
from __future__ import annotations
import http.client
import csv
import datetime as dt
import gzip
import io
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path as P
from .core import MSK, ROOT, Refuse, day, now, raw, decode, put, require, sha, compressed

KEY='7730176610-trois'
UID='396a74cd-0d93-48c5-898b-7415d05499e1'
NAME='Таможенный реестр объектов интеллектуальной собственности'
PORTAL='https://data.gov.ru/datasets/'+UID
API='https://data.gov.ru/portal-back/api/v1/'
PASSPORT=API+'dataset?id='+UID
ATTACHMENT=API+'storage?id='
SITE='https://customs.gov.ru/'
CATALOG=SITE+'opendata/'+KEY
SOURCE=SITE+'storage/opendata/'+KEY+'/'
SCHEMA='20150409T0000'
STRUCT=SOURCE+'structure-'+SCHEMA+'.csv'
SPEC_HASH='f1ba353a9772c9037310012aa54ac1ab3a054587c234bfe97ca8c3ab18c9ac71'
COLUMNS='REGNOM G31_12 NOTE NPRAVO DPRAVO NAME INN KPP NAMEL ADDRESS ADDRESSL ADDRESSU MKTU NAMET NAMETB DATEEND COMM COMMB PARTICIPID'.split()
NUMBER=re.compile(r'[0-9]{5}/[0-9]{5}-[0-9]{3}/(?:ТЗ|НП|АП)-[0-9]{6}')
NOTE=re.compile(r'(?:исключен[а-яё]*|продлен[а-яё]*|приостановлен[а-яё]*|срок истек)(?: (?:до|по|с|[0-9./-]+))*',re.I)
UUID=re.compile(r'[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}')
HASH=re.compile(r'[a-f0-9]{64}')
NO_TEXT=re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069\ufeff\ufffd]')
PRIVATE=re.compile(r'@|\d{9,}|https?://|www\.|(?:инн|огрн|телефон|тел\.|факс)[: .]*(?:\d|\+)|\+\d[ \-]*\(\d{2,5}\)[ \-\d]{5}',re.I)
# A few source descriptions may contain owner/contact data even in a
# normally public mark field. Remove the whole phrase, never partial names.
OWNER=re.compile(r'правообладател|владелец товарн|\b(?:ип|чп|огрнип|индивидуальн\w* предпринимател\w*)\b|место жительства|место проживания|'
    r'\b(?:гражданин|гражданка|паспорт гражданина|уполномоченное лицо|адрес регистрации)\b|\bул\.\s|\b[а-яё]{2,27} [а-яё]\.\s?[а-яё]\.',re.I)
PHONE=re.compile(r'(?:\+7|8)[\s(-]*\d{3}[\s)\-]*\d{3}[\s\-]*\d{2}[\s\-]*\d{2}\b')
FORMAT='ipro-trois/1'
FAIL='Выгрузка ТРОИС не прошла проверку'
CAP=96_000_000
PACK=6_000_000
UNPACK=38_000_000
ROW_CAP=120000
def url(d):
    return SOURCE+'data-'+day(d).replace('-','')+'T0000-structure-'+SCHEMA+'.csv'

def uuid(s):
    require(type(s)is str and UUID.fullmatch(s),FAIL)
    return s

class PendingPublication(Refuse):
    """Carry only the validated date of a still unpublished attachment."""
    def __init__(self,stamp):
        self.stamp=day(stamp)
        super().__init__('Выпуск на модерации')

def index(body,when):
    """Only the FileId of the explicitly linked last edition and its own structure."""
    require(type(body)is bytes and 0<len(body)<4_000_000,FAIL)
    r=decode(body)
    require(type(r)is dict and r.get('id')==UID and r.get('datasetId')==KEY and r['name']==NAME and
            r['organization']['name']=='Федеральная таможенная служба' and
            r['format']['name']=='CSV' and r['publicationStatus']['name']in ('Опубликован','На модерации') and
            type(r['data'])is list and 0<len(r['data'])<=10000 and
            type(r['structure'])is list and 0<len(r['structure'])<=100,FAIL)
    fid=uuid(r['lastDatasetFile'])
    sel=[item for item in r['data']if item['fileId']==fid]
    require(len(sel)==1,FAIL)
    main=sel[0]
    date=day(main['created'])
    require(date==r['actualDate']==r['lastChangeDate'] and date<=day(when) and
            max(day(x['created'])for x in r['data'])==date and main['source']==url(date),FAIL)
    require(len({x['fileId'] for x in r['data'] if x['created']==date})==1,FAIL)
    struct=uuid(main['structureFileId'])
    rows=[x for x in r['structure'] if x['fileId']==struct]
    require(len(rows)==1 and rows[0]['source']==STRUCT and rows[0]['created']=='2015-04-09',FAIL)
    require(fid!=struct,FAIL)
    if r['publicationStatus']['name']=='На модерации':raise PendingPublication(date)
    return dict(edition=date,file=fid,schema=struct)

def check_schema(b):
    require(type(b)is bytes and sha(b)==SPEC_HASH,FAIL)
    fields=list(csv.reader(io.StringIO(b.decode('utf-8-sig'),newline=''),strict=True))
    require([r[0] for r in fields[1:]]==COLUMNS,FAIL)

def field(s,limit):
    require(type(s)is str and len(s)<=limit and not NO_TEXT.search(s),FAIL)
    return ' '.join(s.split())

def csvdate(s):
    if not s:return ''
    require(re.fullmatch(r'[0-9]{4}\.[0-9]{2}\.[0-9]{2}',s),FAIL)
    return day(s.replace('.','-'))

def protect(s):
    # Redact the complete value on any contact-like fragment. Do not split it
    # and inadvertently pass on another part of the same identifier.
    return '' if PRIVATE.search(s) or OWNER.search(s) or PHONE.search(s) else s

def project(data,ref):
    require(type(data)is bytes and 0<len(data)<=CAP and data.endswith((b'\n',b'\r')),FAIL)
    src=csv.reader(io.StringIO(data.decode('utf-8-sig'),newline=''),delimiter=';',strict=True)
    require(next(src)==COLUMNS,FAIL)
    goods={}
    rows=[]
    for i,r in enumerate(src):
        require(i<ROW_CAP and len(r)==19 and not r[14].strip() and not r[17].strip(),FAIL)
        k=field(r[0],25)
        # An isolated SOH in G31_12 is not a searchable name. Any embedded
        # control or a new placeholder is a schema change, not a spelling fix.
        mark='' if r[1]=='\x01' else field(r[1],50)
        note=field(r[2],90)
        classes=field(r[12],254)
        txt=field(r[13].replace('\v',' ').replace('\f',' '),4000)
        end=csvdate(field(r[15],10))
        # Never infer that empty/short fields establish clearance. Surface possible
        # field truncation in the source. Comments themselves remain at the FTS.
        bits=(int(len(r[1])>=50)+2*int(len(r[12])>=254)+4*int(len(r[13])>=4000)+
              8*int(bool(r[16].strip()))+16*int(protect(mark)!=mark)+32*int(protect(txt)!=txt))
        ix=goods.setdefault(protect(txt),len(goods))
        rows.append([k,protect(mark),note,classes,ix,end,bits])
    b=dict(format=FORMAT,ref=ref,sourceHash=sha(data),sourceBytes=len(data),goods=list(goods),rows=rows)
    validate(b)
    return b

def reference(ref):
    require(type(ref)is dict and set(ref)=={'file','schema','edition'} and
            ((ref['file'] is None and ref['schema'] is None)or uuid(ref['file'])!=uuid(ref['schema'])) and
            day(ref['edition'])>='2015-04-09',FAIL)
    return ref

def validate(b):
    require(type(b)is dict and set(b)=={'format','ref','sourceHash','sourceBytes','goods','rows'} and
            b['format']==FORMAT and reference(b['ref']) and type(b['sourceHash'])is str and HASH.fullmatch(b['sourceHash']) and
            type(b['sourceBytes'])is int and 0<b['sourceBytes']<=CAP,FAIL)
    goods=b['goods']
    rows=b['rows']
    require(type(rows)is list and 0<len(rows)<=ROW_CAP and type(goods)is list and 0<len(goods)<=len(rows),FAIL)
    require(all(field(s,4000)==s==protect(s)for s in goods)and len(set(goods))==len(goods),FAIL)
    used=set()
    for row in rows:
        require(type(row)is list and len(row)==7,FAIL)
        k,mark,note,classes,idx,end,bits=row
        require(type(k)is str and NUMBER.fullmatch(k) and
                field(mark,50)==mark==protect(mark)and field(note,90)==note and (not note or NOTE.fullmatch(note)) and
                field(classes,254)==classes and re.fullmatch(r'[0-9 .\-,;]*',classes) and
                type(idx)is int and 0<=idx<len(goods)and type(end)is str and (not end or day(end))and
                type(bits)is int and 0<=bits<64 and not (bits&16 and mark)and not (bits&32 and goods[idx]),FAIL)
        used.add(idx)
    require(len(used)==len(goods),FAIL)
    return b

def cut(b):
    """Summary of record counts only. The number of rows is not a count of rights."""
    keys={r[0] for r in b['rows']}
    words={r[0] for r in b['rows'] if r[1]}
    return dict(rows=len(b['rows']),numbers=len(keys),unnamed=len(keys-words))

def plausibility(b,older=None):
    counts=cut(b)
    # A lower bound catches an HTML-compatible or short partial response, even
    # when it ends cleanly at a row boundary. Large real revisions await review.
    require(b['sourceBytes']>=20_000_000 and counts['rows']>=30000 and
            counts['numbers']>=7000 and counts['numbers']-counts['unnamed']>=5000,FAIL)
    if older is not None:
        require(b['ref']['edition']>=older['ref']['edition'],FAIL)
        if b['ref']['edition']==older['ref']['edition']:
            require(b['sourceHash']==older['sourceHash'],FAIL)
        new={r[0] for r in b['rows']}
        prior={r[0] for r in older['rows']}
        require(len(prior-new)==0 and 99*len(older['rows'])<=100*counts['rows']<=120*len(older['rows']),FAIL)
    return b

def unpack(packed):
    require(type(packed)is bytes and 0<len(packed)<=PACK and packed[:2]==b'\x1f\x8b',FAIL)
    with gzip.GzipFile(fileobj=io.BytesIO(packed))as gz:
        body=gz.read(UNPACK+1)
    require(0<len(body)<=UNPACK,FAIL)
    data=decode(body)
    require(body==raw(data),FAIL)
    return plausibility(validate(data))

def serialize(data):
    body=raw(plausibility(data))
    require(len(body)<=UNPACK,FAIL)
    packed=compressed(body)
    require(0<len(packed)<=PACK,FAIL)
    return packed

# A second publisher of this same FTS dataset is the official open data portal.
# The portal may trail the FTS passport. They are not two independent IP registers.
def customs_index(body,when):
    from html.parser import HTMLParser
    links=set()
    class Finder(HTMLParser):
        def handle_starttag(self,tag,attrs):
            if tag=='a':
                a=dict(attrs).get('href','') or ''
                u=urllib.parse.urljoin(SITE,a)
                if u.startswith(SOURCE):links.add(u)
    require(type(body)is bytes and 0<len(body)<4_000_000,FAIL)
    page=body.decode('utf-8-sig')
    require(KEY in page and 'интеллектуальн' in page.lower(),FAIL)
    parser=Finder()
    parser.feed(page)
    parser.close()
    data=[x for x in links if x.startswith(SOURCE+'data-')]
    require(STRUCT in links and data,FAIL)
    # Do not silently skip a new or unfamiliar format in favour of an older link.
    require(all(re.fullmatch(re.escape(SOURCE)+r'data-\d{8}T0000-structure-'+SCHEMA+r'\.csv',s)for s in data),FAIL)
    stamp=max(data)[len(SOURCE)+5:len(SOURCE)+13]
    d=day(stamp[:4]+'-'+stamp[4:6]+'-'+stamp[6:])
    require(d<=day(when)and url(d)in links,FAIL)
    return dict(edition=d,file=None,schema=None)

class Offline(OSError):pass
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):
        return None

def retrieve(u,cap,deadline):
    """A bounded, TLS-verified public GET. No redirects, credentials or query from a shipment."""
    require(u in (PASSPORT,CATALOG,STRUCT) or
            u.startswith(ATTACHMENT)and UUID.fullmatch(u[len(ATTACHMENT):]) or
            re.fullmatch(re.escape(SOURCE)+r'data-[0-9]{8}T0000-structure-'+SCHEMA+r'\.csv',u),FAIL)
    require(0<cap<=CAP,FAIL)
    left=deadline-time.monotonic()
    if left<4:raise Offline()
    req=urllib.request.Request(u,headers={'User-Agent':'ImportPRO-OpenData/2.7 (public FTS registry)',
       'Accept-Encoding':'identity','Cache-Control':'no-cache'})
    with urllib.request.build_opener(NoRedirect).open(req,timeout=min(16,left))as r:
        require(r.status==200 and r.geturl()==u and
                r.headers.get('Content-Encoding','identity').lower()=='identity',FAIL)
        n=r.headers.get('Content-Length')
        require(n is None or n.isdigit()and 0<int(n)<=cap,FAIL)
        buf=io.BytesIO()
        while True:
            if deadline-time.monotonic()<=0:raise Offline()
            piece=r.read1(min(131072,cap+1-buf.tell()))
            if not piece:break
            buf.write(piece)
            require(buf.tell()<=cap,FAIL)
        if n and int(n)!=buf.tell():raise Offline()
        return buf.getvalue()

def interrupted(exc):
    cause=exc.reason if isinstance(exc,urllib.error.URLError)else exc
    return not isinstance(exc,urllib.error.HTTPError)and isinstance(cause,(
        TimeoutError,Offline,ConnectionAbortedError,ConnectionResetError,
        http.client.IncompleteRead,http.client.RemoteDisconnected))

def control_file(get,u,limit,until,label):
    """Retry an interrupted small control file once, under its initial deadline.
    A warm response from the second publisher is still checked independently."""
    try:
        return get(u,limit,until)
    except (OSError,http.client.HTTPException)as exc:
        if not interrupted(exc)or until-time.monotonic()<12:raise
    print('ТРОИС · '+label+' · оборвалась передача · один повтор',flush=True)
    time.sleep(3)
    if until-time.monotonic()<6:raise Offline()
    return get(u,limit,until)

def discover(get,when,until):
    sources={}
    for tag,u,parse in [('portal',PASSPORT,index),('fts',CATALOG,customs_index)]:
        try:body=control_file(get,u,4000000,until,'паспорт · '+tag)
        except (OSError,http.client.HTTPException):continue
        try:sources[tag]=parse(body,when)
        except (Refuse,KeyError,TypeError,ValueError,AttributeError):
            # A missing HTML passport is common. A new advertised CSV format
            # or a malformed public dataset is a change requiring inspection.
            if tag=='portal' or (SOURCE+'data-').encode() in body or (KEY+'/data-').encode() in body:raise
    if not sources:raise Offline()
    best=max(v['edition']for v in sources.values())
    return {k:v for k,v in sources.items()if v['edition']==best}

def registry_csv(get,u,until):
    # Only retry an interrupted transfer. Do not retry certificate failures,
    # HTTP refusals, rate limits, malformed files or other policy failures.
    try:
        return get(u,CAP,min(until,time.monotonic()+410))
    except (OSError,http.client.HTTPException) as exc:
        if not interrupted(exc) or until-time.monotonic()<90:raise
    print('ТРОИС · таблица · оборвалась передача · один повтор',flush=True)
    time.sleep(3)
    return get(u,CAP,until)

def receive(found,get,until,prior):
    valid={}
    # A passport is not proof of receipt. Bind the first successful CSV to
    # its own publisher, even when both passports name the same edition.
    for tag in ('portal','fts'):
        if tag not in found:continue
        entry=found[tag]
        pair=(ATTACHMENT+entry['schema'],ATTACHMENT+entry['file']) if tag=='portal'else (STRUCT,url(entry['edition']))
        try:
            check_schema(control_file(get,pair[0],16000,until,'структура · '+tag))
            data=registry_csv(get,pair[1],until)
        except (OSError,http.client.HTTPException):continue
        valid[tag]=sha(data)
        if len(set(valid.values()))>1:raise Refuse(FAIL)
        if len(valid)==1:
            candidate=plausibility(project(data,entry),prior)
        del data
    if not valid:raise Offline()
    tag='both' if len(valid)>1 else next(iter(valid))
    return candidate,tag

# A checked seed keeps text search available on a cold start or a failed fetch.
# The timestamp is the receipt of this exact CSV; it is never today by default.
SEED=ROOT/'data/trois.json.gz'
PIN='66eb68c70514d35f5a6255533b08f12c0ce96e07dc5b079841cadc183187c556'
SEED_TIME='2026-12-28T18:28:31+00:00'
META='trois.json'
FILE='trois.json.gz'
def utc(t):
    require(type(t)is str and re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T\d\d:\d\d:\d\d\+00:00',t),FAIL)
    return dt.datetime.fromisoformat(t)

def details(b,packed):
    return dict(**cut(b),ref=b['ref'],sourceHash=b['sourceHash'],sourceBytes=b['sourceBytes'],
                bytes=len(packed),sha256=sha(packed))

def evidence(x):
    require(type(x)is dict and set(x)=={'status','attempted','checked','channel','latest','stats'},FAIL)
    t=utc(x['attempted'])
    last=utc(x['checked'])
    stamp=last.astimezone(MSK).date().isoformat()
    require(last<=t and x['status'] in ('observed','unavailable','review','retained','moderation') and
            x['channel'] in ('portal','fts','both') and
            (not x['latest'] and x['latest'] is None or day(x['latest'])<=t.astimezone(MSK).date().isoformat()),FAIL)
    c=x['stats']
    require(type(c)is dict and set(c)=={'ref','sourceHash','sourceBytes','bytes','sha256','rows','numbers','unnamed'},FAIL)
    require(reference(c['ref'])['edition']<=stamp and all(type(c[k])is int for k in
            ('sourceBytes','bytes','rows','numbers','unnamed')) and
            0<=c['unnamed']<c['numbers']<=c['rows']<=ROW_CAP and c['numbers']>=7000 and c['rows']>=30000 and
            0<c['bytes']<=PACK and 20000000<=c['sourceBytes']<=CAP and
            all(type(c[k])is str and HASH.fullmatch(c[k]) for k in ('sha256','sourceHash')),FAIL)
    if x['status']=='observed':
        require(x['attempted']==x['checked'] and x['latest']==c['ref']['edition'],FAIL)
    if x['status']=='moderation':require(day(x['latest'])>=c['ref']['edition'],FAIL)
    if x['channel']!='fts':require(c['ref']['file'] is not None,FAIL)
    return x

def load_packet(path,pin):
    require(path.is_file() and not path.is_symlink() and 0<path.stat().st_size<=PACK,FAIL)
    b=path.read_bytes()
    require(sha(b)==pin,FAIL)
    return b,unpack(b)

def previous(state,history):
    last=next((e['trois'] for e in reversed(history)if 'trois'in e),None)
    loc=P(state)/FILE
    require(not loc.is_symlink(),FAIL)
    if last is None:
        require(not loc.exists(),FAIL)
        packed,base=load_packet(SEED,PIN)
        return packed,base,SEED_TIME,'portal'
    mark=evidence(last)
    pin=mark['stats']['sha256']
    packed,base=load_packet(loc if loc.exists() or pin!=PIN else SEED,pin)
    require(details(base,packed)==mark['stats'],FAIL)
    return packed,base,mark['checked'],mark['channel']

def stage(state,dest,history,operation,until,*,get=retrieve,clock=now):
    """Independent read-only reference. A bad staged download cannot replace the prior packet."""
    packed,base,checked,channel=previous(state,history)
    original=packed
    status='retained'
    latest=None
    if operation=='update':
        try:
            day0=utc(clock()).astimezone(MSK).date().isoformat()
            deadline=min(until,time.monotonic()+590)
            sources=discover(get,day0,deadline)
            latest=max(x['edition']for x in sources.values())
            b,place=receive(sources,get,deadline,base)
            if b!=base:
                candidate=serialize(b)
                require(unpack(candidate)==b,FAIL)
            else:candidate=original
            require(utc(clock()).astimezone(MSK).date().isoformat()==day0,FAIL)
            packed,base,channel,status=candidate,b,place,'observed'
        except PendingPublication as pending:
            if base['ref']['edition']<=pending.stamp<=day0:
                status,latest='moderation',pending.stamp
            else:
                status='review'
        except (OSError,TimeoutError,http.client.HTTPException):
            status='unavailable'
        except (Refuse,ValueError,TypeError,AttributeError,KeyError,UnicodeError,csv.Error,
                StopIteration,OverflowError,IndexError,RecursionError):
            status='review'
    at=clock()
    info=evidence(dict(status=status,channel=channel,attempted=at,
                  checked=at if status=='observed' else checked,latest=latest,stats=details(base,packed)))
    dest=P(dest)
    put(dest/META,info,immutable=True)
    put(dest/FILE,packed,immutable=True)
    if packed!=original:put(P(state)/FILE,packed)
    return info

def check_pair(meta,packed):
    if meta is None:
        require(packed is None,FAIL)
        return None
    require(type(meta)is bytes and 0<len(meta)<2000 and type(packed)is bytes,FAIL)
    info=evidence(decode(meta))
    c=info['stats']
    require(raw(info)==meta and len(packed)==c['bytes']and sha(packed)==c['sha256'],FAIL)
    require(details(unpack(packed),packed)==c,FAIL)
    return info

def local_files(folder):
    folder=P(folder)
    files=[]
    for key,cap in [(META,2000),(FILE,PACK)]:
        path=folder/key
        require(not path.is_symlink() and (not path.exists() or
                path.is_file() and 0<path.stat().st_size<=cap),FAIL)
        files.append(path.read_bytes() if path.exists()else None)
    return files

def validate_site(folder,state,entry,started,history=()):
    info=check_pair(*local_files(folder))
    require(info==entry.get('trois'),FAIL)
    old=next((evidence(row['trois'])for row in reversed(history)if 'trois'in row),None)
    a=P(state)/FILE
    if info is None:
        require(old is None and not a.exists() and not a.is_symlink(),FAIL)
        return
    require(utc(started)<=utc(info['attempted'])<=utc(entry['at']),FAIL)
    require((info['status']=='retained')==(entry.get('action','update')!='update'),FAIL)
    if old is None:
        seed,base=load_packet(SEED,PIN)
        old=dict(stats=details(base,seed),channel='portal',checked=SEED_TIME)
    before,after=old['stats'],info['stats']
    require(utc(old['checked'])<=utc(info['checked']) and
            before['ref']['edition']<=after['ref']['edition'],FAIL)
    if before['ref']['edition']==after['ref']['edition']:
        require(before['sourceHash']==after['sourceHash'],FAIL)
    if info['status']!='observed':
        require(all(info[k]==old[k] for k in ('stats','channel','checked')),FAIL)
    if not a.exists():
        require(info['stats']['sha256']==PIN and not a.is_symlink(),FAIL)
    else:
        require(a.is_file() and not a.is_symlink() and a.stat().st_size==info['stats']['bytes'] and
                sha(a.read_bytes())==info['stats']['sha256'],FAIL)
