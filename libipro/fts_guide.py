"""Supplemental public FTS indexes. Never read an invoice, set a rate or assert licence validity.

Business identifiers, owner contacts, addresses, comments and responses do not enter the
projection. All published text comes from a reviewed dictionary. New text gets index -1.
The patterns in the document catalogue are inert source quotations, never regex programs.
"""
from __future__ import annotations
import collections
import csv
import http.client
import io
import re
import time
import urllib.error
import urllib.request
import zlib
from pathlib import Path as P

from .core import MSK, Refuse, compressed, day, decode, now, put, raw, require, sha
from .trois import API, ATTACHMENT, HASH, UUID, NoRedirect, PendingPublication, utc, uuid

SET={
    'svh':('7730176610-revlsvrhr','23fd8580-5a41-4ea7-bc83-f0b84e415aad',
           'Реестр владельцев складов временного хранения','20130527T0000',
           'adce14a0f0ed9305bcb42415ffaca0138ff0376dc31b54c9b51b024255a77f51'),
    'port':('7730176610-mestavh','57902246-0a7e-485a-9cd8-c44a83a1bb0d',
            'Места временного хранения (генеральные разрешения на временное хранение в пределах территории морского (речного) порта и железнодорожных станций)',
            '20250730T0959','2f4efb5213596bde278b39dbfe38bb1197c841c12560fd5d5748407c633b5190'),
    'doc':('7730176610-mask44','34c348f4-8116-4e82-873d-8af66e756894',
           'Маски номеров документов, используемых при заявлении сведений в графе 44 ДТ и ТД',
           '20190816T0940','dc1f91daab505ddedeb1e506dac260843958dc3b2c23b782d7cbdacd467ea28a')
}
COLUMNS={
'svh':('ST KODT NAMT ITAM TYP_DOC NLIC PR_PER DBEGIN DEND IDEL TYPES AREAS VOLUME OWNER ADROWN ADROWNB '
       'TELEFON WEBSITE EMAIL ADRS ADRSB TELEFS IAKCIZ ASOVAM DATE_MOD VIDTRANS PR441PRIL3 ATA D_ISL OGRN INN KPP').split(),
'port':'KODT KODTP OWNER NAME STAT NUMB DBEGIN DEND NUMB_ORDER DBEGIN_ORDER DEND_ORDER ADDRESS AREAS TYPES ADD_INF'.split(),
'doc':'SID_SMEV KOD N_MSK NAME_MSK K_MASKA DSCR_MSK DATBEG NUMBEGDOC DATBEGDOC DATEND NUMENDDOC DATENDDOC PRIZNAK P_DOP'.split()
}
TEXT={'svh':{2:'agency'},'port':{5:'kind'},'doc':{2:'title',7:'shape',8:'basis',10:'closure'}}
LOW={'svh':400,'port':100,'doc':300}
SEEN={'svh':'2026-12-28T22:49:41+00:00','port':'2026-12-28T22:49:54+00:00','doc':'2026-12-28T22:49:48+00:00'}
PIN='e385df0a7fb1cc6419e495621be03f33017bfc77f8a7953031f942183e4cf43f'
WORDS='10158d135af15534924459331e4e2180ed175655edac41a098711fa7ab18adc6'
META='fts-guide.json'
FILE='fts-guide.json.gz'
FMT='ipro-fts-guide/1'
BAD='Справочник ФТС требует проверки'
CAP=3_000_000
RAW=1_400_000
PACK=320_000

def number(n,a,b):
    return type(n)is int and a<=n<=b
def keys(obj,required):
    require(type(obj)is dict and set(obj)==set(required),BAD)
def hashed(s):
    require(type(s)is str and HASH.fullmatch(s),BAD)
def vocab(n,h):
    p=P(__file__).with_name('fts_'+n+'.json')
    require(p.is_file()and not p.is_symlink()and p.stat().st_size<128000,BAD)
    b=p.read_bytes()
    require(sha(b)==h,BAD)
    return decode(b)
def words():
    return vocab('words',WORDS)
def seed():
    return vocab('seed',PIN)
def folder(k):
    return 'https://customs.gov.ru/storage/opendata/'+SET[k][0]+'/'
def schema_day(k):
    x=SET[k][3]
    return day(x[:4]+'-'+x[4:6]+'-'+x[6:8])
def origin(k,date):
    return folder(k)+'data-'+day(date).replace('-','')+'T0000-structure-'+SET[k][3]+'.csv'

def passport(k,body,stamp):
    require(k in SET and type(body)is bytes and 0<len(body)<=CAP,BAD)
    r=decode(body)
    key,uid,name,spec,_=SET[k]
    require(type(r)is dict and r['id']==uid and r['datasetId']==key and r['name']==name and
            r['organization']['name']=='Федеральная таможенная служба' and
            r['format']['name']=='CSV' and r['publicationStatus']['name']in ('Опубликован','На модерации') and
            type(r['data'])is list and 0<len(r['data'])<=10000 and
            type(r['structure'])is list and 0<len(r['structure'])<=100,BAD)
    last=uuid(r['lastDatasetFile'])
    row,=[x for x in r['data'] if x['fileId']==last]
    date=day(row['created'])
    require(date==r['actualDate']==r['lastChangeDate'] and date<=day(stamp)and
            date==max(day(x['created'])for x in r['data'])and
            sum(x['created']==date for x in r['data'])==1 and row['source']==origin(k,date),BAD)
    fid=uuid(row['structureFileId'])
    it,=[x for x in r['structure'] if x['fileId']==fid]
    require(fid!=last and it['created']==schema_day(k)and it['source']==folder(k)+'structure-'+spec+'.csv',BAD)
    if r['publicationStatus']['name']=='На модерации':raise PendingPublication(date)
    return date,fid,last

def project(k,b,date):
    require(k in SET and type(b)is bytes and 0<len(b)<=CAP,BAD)
    labels={key:{word:i for i,word in enumerate(items)}for key,items in words().items()}
    def lookup(key,txt):
        return labels[key].get(txt.strip(),-1)
    def iso(s):
        if not s:return ''
        require(re.fullmatch(r'[0-9]{4}\.[0-9]{2}\.[0-9]{2}',s),BAD)
        return day(s.replace('.','-'))
    rows=[]
    # The sequence of TYP_DOC and NLIC in the 2013 description differs
    # from the CSV. Check the whole CSV heading and extract by *name*.
    data=csv.DictReader(io.StringIO(b.decode('utf-8-sig'),newline=''),delimiter=';',strict=True)
    require(data.fieldnames==COLUMNS[k],BAD)
    for r in data:
        require(None not in r and None not in r.values()and len(rows)<5000,BAD)
        if k=='svh':
            require(r['ST']=='RU'and r['TYP_DOC']=='2'and not r['PR_PER'],BAD)
            item=[r['NLIC'],r['KODT'],lookup('agency',r['NAMT']),iso(r['DBEGIN']),iso(r['DEND']),r['IDEL'],r['TYPES']]
        elif k=='port':
            require(r['STAT']=='Генеральное',BAD)
            item=[r['NUMB'],r['KODT'],r['KODTP'],iso(r['DBEGIN']),iso(r['DEND']),lookup('kind',r['NAME'])]
        else:
            item=[r['KOD'],r['N_MSK'],lookup('title',r['NAME_MSK']),iso(r['DATBEG']),iso(r['DATEND']),
                  r['PRIZNAK'],r['P_DOP'],lookup('shape',r['K_MASKA']),lookup('basis',r['NUMBEGDOC']),
                  iso(r['DATBEGDOC']),lookup('closure',r['NUMENDDOC']),iso(r['DATENDDOC'])]
        rows.append(item)
    return validate(k,dict(rows=rows,sha256=sha(b),bytes=len(b),date=day(date)))

def validate(k,part):
    keys(part,('date','sha256','bytes','rows'))
    hashed(part['sha256'])
    stamp=day(part['date'])
    rows=part['rows']
    require(k in SET and type(rows)is list and LOW[k]<=len(rows)<=5000 and
            number(part['bytes'],len(rows)*10,CAP),BAD)
    labels=words()
    sizes={'svh':7,'port':6,'doc':12}
    for r in rows:
        require(type(r)is list and len(r)==sizes[k],BAD)
        for i,v in enumerate(r):
            field=TEXT[k].get(i)
            if field:require(number(v,-1,len(labels[field])-1),BAD)
            else:require(type(v)is str,BAD)
        require(day(r[3])and (not r[4] or day(r[4])>=r[3]),BAD)
        if k=='svh':
            require(re.fullmatch(r'[0-9]{5}/[0-9]{6}/[0-9]{5}(?:/[0-9]{1,2})?',r[0])and
                    re.fullmatch('[0-9]{8}',r[1])and r[5]in tuple('0123456789')and r[6]in('0','1'),BAD)
        elif k=='port':
            require(re.fullmatch(r'[0-9]{8}/[0-9]{6}/[0-9]{5}/[0-9]',r[0])and
                    re.fullmatch('[0-9]{8}',r[1])and (not r[2]or re.fullmatch('[0-9]{8}',r[2]))and r[4],BAD)
        else:
            require(re.fullmatch('[0-9]{5}',r[0])and re.fullmatch('[0-9]{1,2}',r[1])and
                    r[5]in('0','1','2','3')and r[6]in('0','1','2')and
                    all(not r[i]or day(r[i])for i in (9,11)),BAD)
    if k=='svh':require(len(set(r[0]for r in rows))==len(rows),BAD)
    # Port permits may repeat across records, and different rules can share a code.
    return part

def compare(k,older,candidate):
    a,b=validate(k,older),validate(k,candidate)
    if b['date']==a['date']:require(raw(b)==raw(a),BAD)
    def counts(x):
        return collections.Counter((v[0],v[1],v[3]) if k=='doc'else v[0]for v in x['rows'])
    left,right=counts(a),counts(b)
    removed=left-right
    gone=sum(removed.values())
    added=sum((right-left).values())
    require(b['date']>=a['date']and added*10<=len(a['rows']),BAD)
    if gone*100>len(a['rows']):
        # Mass expiry is visible in the *previous* public snapshot. A truncated
        # download, a partially missing repeated permit or a still-valid permit
        # cannot use this exception. Never infer expiry from the machine clock.
        require(k=='port'and b['date']>a['date']and all(not right[i] for i in removed),BAD)
        require(all(a['date']<=r[4]<b['date'] for r in a['rows'] if r[0]in removed),BAD)
    return True

def summary(k,obj):
    rows=validate(k,obj)['rows']
    return dict(date=obj['date'],source=obj['sha256'],bytes=obj['bytes'],rows=len(rows),
                unique=len({r[0] for r in rows}),
                hidden=sum(any(row[c]<0 for c in TEXT[k])for row in rows))

PASSPORT={k:API+'dataset?id='+v[1]for k,v in SET.items()}
def fetch(u,limit,deadline):
    """Only the public passport and the two attachments named in its verified entry."""
    require(type(u)is str and (u in PASSPORT.values() or
            u.startswith(ATTACHMENT)and UUID.fullmatch(u[len(ATTACHMENT):]))and number(limit,1,CAP),BAD)
    if deadline-time.monotonic()<5:raise TimeoutError()
    time.sleep(1)
    req=urllib.request.Request(u,headers={'User-Agent':'ImportPRO-OpenData/2.7 (public FTS registry)',
              'Accept-Encoding':'identity','Cache-Control':'no-cache'})
    with urllib.request.build_opener(NoRedirect).open(req,timeout=min(20,max(1,deadline-time.monotonic())))as response:
        # Close-delimited CSV can end on a valid row even if the connection broke.
        # Accept only an exact byte count or the HTTP client's complete chunk stream.
        lengths=response.headers.get_all('Content-Length')or[]
        enc=[v.lower()for v in response.headers.get_all('Content-Encoding')or[]]
        transfer=[v.lower()for v in response.headers.get_all('Transfer-Encoding')or[]]
        require(response.geturl()==u and response.status==200 and enc in ([],['identity'])and
                not response.headers.get_all('Content-Range')and
                ((not lengths and transfer==['chunked'])or
                 (not transfer and len(lengths)==1 and re.fullmatch(r'[1-9][0-9]{0,6}',lengths[0])and
                  int(lengths[0])<=limit)),BAD)
        buf=io.BytesIO()
        while True:
            if time.monotonic()>=deadline:raise TimeoutError()
            chunk=response.read1(min(65536,limit+1-buf.tell()))
            if time.monotonic()>=deadline:raise TimeoutError()
            if not chunk:break
            buf.write(chunk)
            require(buf.tell()<=limit,BAD)
        if lengths and buf.tell()<int(lengths[0]):
            raise http.client.IncompleteRead(b'',int(lengths[0])-buf.tell())
        require(buf.tell()>0 and (not lengths or int(lengths[0])==buf.tell()),BAD)
        return buf.getvalue()

def read_one(k,when,deadline,get=fetch):
    """One interruption per index. Keep the passport, the verified schema and the original deadline."""
    retried=False
    def read_part(label,url,cap):
        nonlocal retried
        try:return get(url,cap,deadline)
        except (OSError,http.client.HTTPException) as exc:
            cause=exc.reason if isinstance(exc,urllib.error.URLError)else exc
            if (retried or isinstance(exc,urllib.error.HTTPError)or
                not isinstance(cause,(TimeoutError,ConnectionAbortedError,ConnectionResetError,
                                  http.client.IncompleteRead,http.client.RemoteDisconnected))or
                deadline-time.monotonic()<8):raise
        retried=True
        print('Справочник ФТС · '+k+' · оборвалась передача · '+label+' · один повтор',flush=True)
        time.sleep(3)
        if deadline-time.monotonic()<5:raise TimeoutError()
        return get(url,cap,deadline)
    date,schema,content=passport(k,read_part('паспорт',PASSPORT[k],CAP),when)
    spec=read_part('структура',ATTACHMENT+schema,100000)
    require(sha(spec)==SET[k][4],BAD)
    return project(k,read_part('таблица',ATTACHMENT+content,CAP),date)

def evidence(x):
    keys(x,('format','at','bytes','rawBytes','sha256','parts'))
    at=utc(x['at'])
    require(x['format']==FMT and number(x['bytes'],1,PACK) and number(x['rawBytes'],1,RAW),BAD)
    hashed(x['sha256'])
    keys(x['parts'],SET)
    for k,b in x['parts'].items():
        is_pending=type(b)is dict and b.get('status')=='moderation'
        fields=('date','source','bytes','rows','unique','hidden','status','checked','tried')
        keys(b,fields+('pending',)if is_pending else fields)
        hashed(b['source'])
        checked=utc(b['checked'])
        tried=utc(b['tried'])
        if is_pending:require(day(b['date'])<=day(b['pending'])<=tried.astimezone(MSK).date().isoformat(),BAD)
        require(checked<=tried<=at and b['status']in ('read','retained','unavailable','review','moderation')and
                (b['status']!='read'or checked==tried)and
                day(b['date'])<=checked.astimezone(MSK).date().isoformat()and
                number(b['bytes'],1,CAP)and number(b['rows'],LOW[k],5000)and
                number(b['unique'],1,b['rows'])and number(b['hidden'],0,b['rows']),BAD)
    return x

def archive(parts):
    keys(parts,SET)
    for k,t in parts.items():validate(k,t)
    r=raw(dict(format=FMT,parts=parts,words=words()))
    b=compressed(r)
    require(0<len(b)<=PACK and len(r)<=RAW,BAD)
    return b,len(r)
def unpack(b):
    require(type(b)is bytes and 0<len(b)<=PACK,BAD)
    try:
        reader=zlib.decompressobj(31)
        buf=reader.decompress(b,RAW+1)
        require(reader.eof and not reader.unused_data and not reader.unconsumed_tail and 0<len(buf)<=RAW,BAD)
        x=decode(buf)
    except (ValueError,zlib.error,RecursionError)as e:raise Refuse(BAD)from e
    keys(x,('format','words','parts'))
    require(x['format']==FMT and raw(x['words'])==raw(words())and raw(x)==buf,BAD)
    keys(x['parts'],SET)
    for k,v in x['parts'].items():validate(k,v)
    return x['parts'],len(buf)
def bind(r,b):
    m=evidence(r)
    require(type(b)is bytes and len(b)==m['bytes']and sha(b)==m['sha256'],BAD)
    values,n=unpack(b)
    require(n==m['rawBytes'],BAD)
    for k,item in values.items():
        v=summary(k,item)
        require(all(m['parts'][k][field]==value for field,value in v.items()),BAD)
    return values

def previous(state,history):
    prior=next((entry['guide']for entry in reversed(history)if 'guide'in entry),None)
    p=P(state)/FILE
    require(not p.is_symlink(),BAD)
    if not prior:
        require(prior is None and not p.exists(),BAD)
        return seed(),dict(SEEN),None
    require(p.is_file()and p.stat().st_size<=PACK,BAD)
    packed=p.read_bytes()
    values=bind(prior,packed)
    return values,{k:v['checked']for k,v in prior['parts'].items()},(packed,prior['rawBytes'])

# Independently received official CSVs, projected without names or contacts.
# Keep the original seeds for audit and historical replays. Do not describe
# these receipts as today's retrieval, even when moderation is still pending.
CHECKED_PIN='9503a22cab5b5e149ba26913c8318d8a3274cb4f1976da7e8024e08b55273b46'
CHECKED_AT={'svh':'2026-12-29T21:05:38+00:00','port':'2026-12-29T21:05:44+00:00','doc':'2026-12-29T21:05:50+00:00'}

def checked_copy(k,at,old_date):
    if utc(at)<utc(CHECKED_AT[k]) or old_date>='2026-12-29':return None
    row=vocab('checked',CHECKED_PIN)[k]
    require(row['date']=='2026-12-29',BAD)
    compare(k,seed()[k],row)
    return row

def stage(state,site,history,operation,until,*,obtain=read_one,clock=now):
    base,dates,stored=previous(state,history)
    original=raw(base) if stored else None
    parts={}
    deadline=min(until,time.monotonic()+185)
    for k in SET:
        status='retained'
        pending=None
        if operation=='update':
            at=clock()
            checked=checked_copy(k,at,base[k]['date'])
            if checked:
                compare(k,base[k],checked)
                base[k],dates[k]=checked,CHECKED_AT[k]
            try:
                stamp=utc(at).astimezone(MSK).date().isoformat()
                end=min(deadline,time.monotonic()+59)
                if end-time.monotonic()<5:raise TimeoutError()
                rec=obtain(k,stamp,end)
                checked_at=clock()
                if time.monotonic()>end:raise TimeoutError()
                require(rec['date']<=stamp and utc(checked_at).astimezone(MSK).date().isoformat()==stamp,BAD)
                compare(k,base[k],rec)
                base[k]=rec
                status='read'
            except PendingPublication as err:
                if base[k]['date']<=err.stamp<=stamp:
                    status,pending='moderation',err.stamp
                else:
                    status='review'
            except (OSError,http.client.HTTPException):
                status='unavailable'
            except (Refuse,ValueError,TypeError,AttributeError,KeyError,IndexError,UnicodeError,
                    OverflowError,RecursionError,csv.Error):
                status='review'
        tried=checked_at if status=='read'else clock()
        parts[k]=dict(**summary(k,base[k]),status=status,tried=tried,
                      checked=tried if status=='read'else dates[k])
        if pending:parts[k]['pending']=pending
    # Equal content must keep the verified bytes. gzip headers and deflate
    # streams can differ across runners, even with the same mtime.
    packed,size=stored if stored and raw(base)==original else archive(base)
    result=evidence(dict(format=FMT,at=clock(),sha256=sha(packed),bytes=len(packed),rawBytes=size,parts=parts))
    bind(result,packed)
    put(P(site)/FILE,packed,immutable=True)
    put(P(site)/META,result,immutable=True)
    p=P(state)/FILE
    if not p.is_file()or p.read_bytes()!=packed:put(p,packed)
    return result

def check_pair(meta,packed):
    if meta is None:
        require(packed is None,BAD)
        return None
    require(type(meta)is bytes and 0<len(meta)<4800,BAD)
    m=decode(meta)
    require(raw(m)==meta,BAD)
    bind(m,packed)
    return m
def local(site):
    def file(name,cap):
        p=P(site)/name
        require(not p.is_symlink()and(not p.exists()or p.is_file()and 0<p.stat().st_size<=cap),BAD)
        return p.read_bytes()if p.is_file()else None
    return check_pair(file(META,4800),file(FILE,PACK))

def validate_site(site,state,entry,started,history):
    r=local(site)
    require(r==entry.get('guide'),BAD)
    prior=next((x['guide']for x in reversed(history)if 'guide'in x),None)
    stored=P(state)/FILE
    if r is None:
        require(prior is None and not stored.exists()and not stored.is_symlink(),BAD)
        return
    require(stored.is_file()and not stored.is_symlink()and stored.stat().st_size==r['bytes']and
            stored.read_bytes()==(P(site)/FILE).read_bytes(),BAD)
    begin,end=utc(started),utc(entry['at'])
    require(begin<=utc(r['at'])<=end,BAD)
    old=evidence(prior)['parts']if prior is not None else {
        k:dict(**summary(k,v),checked=SEEN[k]) for k,v in seed().items()}
    if prior and all(item['date']==old[k]['date'] for k,item in r['parts'].items()):
        require(r['sha256']==prior['sha256'],BAD)
    for k,v in r['parts'].items():
        a=old[k]
        if entry['action']=='update' and v['date']!=a['date']:
            cached=checked_copy(k,v['tried'],a['date'])
            if cached:
                if v['date']==cached['date']:
                    require(bind(r,stored.read_bytes())[k]==cached,BAD)
                a=dict(**summary(k,cached),checked=CHECKED_AT[k])
        require(begin<=utc(v['tried'])<=end and (v['status']=='retained')==(entry['action']!='update'),BAD)
        require(v['date']>=a['date']and utc(v['checked'])>=utc(a['checked']),BAD)
        if v['status']!='read':
            require(v['checked']==a['checked']and v['date']==a['date'],BAD)
        if a['date']==v['date']:
            require(all(a[q]==v[q] for q in ('bytes','rows','unique','hidden','source')),BAD)
    return r
