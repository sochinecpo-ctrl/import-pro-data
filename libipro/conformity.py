"""Public EAEU P.TS.01 changes. Neither an exhaustive register nor a Russian permit.

One slot per weekday. An invalid or missing day never overwrites its prior slot.
Only document fingerprints, official codes, dates and one-way comparison fields
from public records are published. No contact data, client list or queries.
"""
from __future__ import annotations
import base64, datetime as dt, gzip, http.client, io, re, time, unicodedata
import urllib.error, urllib.request, zipfile, zlib
from .core import MSK, P, Refuse, compressed, day, decode, now, put, raw, require, sha, shift
from .trois import utc, NoRedirect
from . import doc_archive as daily_history

ROOT='https://opendata.eaeunion.org/registry-archives/OP35.1_v1.0.1_delta_'
REG='https://tech.eaeunion.org/tech/registers/35-1'
CARD=REG+'/ru/registry-card'
META='eac.json'
V='ipro-eac/1'
DATA_V='ipro-eac-day/2'
WINDOW=7
ZIP_MAX=55_000_000
RAW_MAX=260_000_000
DATA_MAX=36_000_000
PACK_MAX=12_000_000
RECORD_MAX=48000
BAD='Не удалось сверить изменения реестра ЕАЭС'
HEX=re.compile('[a-f0-9]{64}')
KEY=re.compile('[a-zA-Z0-9_-]{43}')
TAG=re.compile('[a-zA-Z0-9_-]{22}')
TR=re.compile('ТР (?:ТС|ЕАЭС) [0-9]{3}/[0-9]{4}')
CC=re.compile('[0-9]{10}')
NATIONS=('RU','BY','KG','KZ','AM')
# Published UI dictionaries P.TS.01.CLS.058 and P.TS.01.CLS.057.
STATUSES=('01','02','03','04','05','09')
KINDS=('05','10','15','20')
class Missing(OSError):pass

def remote(stamp):
    return ROOT+day(stamp)+'.zip'

def path(d):
    return 'eac-'+str(dt.date.fromisoformat(day(d)).weekday())+'.json.gz'

def fetch(stamp,until):
    from . import issuers
    link=issuers.URL if stamp=='org' else remote(stamp)
    req=urllib.request.Request(link,headers={'User-Agent':'ImportPRO-OpenData/2.7',
       'Cache-Control':'no-cache','Accept-Encoding':'identity'})
    if until-time.monotonic()<5:raise Missing()
    with urllib.request.build_opener(NoRedirect).open(req,timeout=min(22,until-time.monotonic()))as r:
        require(r.status==200 and r.geturl()==link and
                r.headers.get('Content-Encoding','identity').lower()=='identity',BAD)
        n=r.headers.get('Content-Length')
        require(n is None or n.isdigit() and 0<int(n)<=ZIP_MAX,BAD)
        body=io.BytesIO()
        while True:
            if until<=time.monotonic():raise Missing()
            piece=r.read1(min(131072,ZIP_MAX+1-body.tell()))
            if not piece:break
            body.write(piece)
            require(body.tell()<=ZIP_MAX,BAD)
        if n and int(n)!=body.tell():raise Missing()
        return body.getvalue()

def text(s):
    require(type(s)is str and not re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f\u202a-\u202e\u2066-\u2069\ufffd]',s),BAD)
    return ' '.join(unicodedata.normalize('NFC',s).upper().split())

def token(s,k=32):
    return base64.urlsafe_b64encode(bytes.fromhex(sha(s.encode('utf-8')))[:k]).decode().rstrip('=')

def identifier(s):
    normal=text(s)
    require(6<=len(normal)<=180,BAD)
    # Do not conflate Cyrillic and Latin letters, N and №, or punctuation.
    return token('EAC1|'+normal)

def fingerprints(key,what,strings):
    values={text(x)for x in strings if x is not None and x!=''}
    return sorted({token(key+'|'+what+'|'+x,16)for x in values if x and len(x)<=2000})

def field_date(obj):
    if obj is None:return ''
    require(type(obj)is dict and set(obj)=={'$date'} and type(obj['$date'])is str,BAD)
    v=obj['$date']
    require(re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T00:00:00(?:\.000)?Z',v),BAD)
    return day(v[:10])

def project(r):
    require(type(r)is dict and r.get('_sysIsDeleted') is False,BAD)
    key=identifier(r['docId'])
    country=r['unifiedCountryCode']['value']
    kind=r['conformityDocKindCode']
    st=r['docStatusDetails']
    status=st['docStatusCode']
    require(country in NATIONS and kind in KINDS and status in STATUSES,BAD)
    start=field_date(r.get('docStartDate'))
    end=field_date(r.get('docValidityDate'))
    since=field_date(st.get('startDate'))
    until=field_date(st.get('endDate'))
    data=r.get('technicalRegulationObjectDetails',{})
    app=r.get('applicantDetails',{})
    org=r.get('conformityAuthorityV2Details',{})
    factories=data.get('manufacturerDetails',[])
    products=data.get('productDetails',[])
    require(type(products)is list and type(factories)is list and type(r.get('technicalRegulationId'))is list,BAD)
    rules=sorted(set(r['technicalRegulationId']))
    require(all(TR.fullmatch(t)for t in rules),BAD)
    hs=set()
    for g in products:
        seq=g.get('commodityCode',[])
        require(type(seq)is list and all(type(c)is str for c in seq),BAD)
        hs.update(seq)
    codes=sorted(c for c in hs if CC.fullmatch(c))
    flags=(1 if st.get('noteText') else 0)|(2 if len(codes)!=len(hs) else 0)
    if start and end and start>end or since and until and since>until:flags|=4
    if status=='09' and not end:flags|=8
    checks=[]
    for label,strings in (
        ('app',[app.get('businessEntityName')]),
        ('maker',[x.get('businessEntityName')for x in factories]),
        ('item',[x.get('productName')for x in products]),
        ('body',[org.get('businessEntityName')]),
        ('bodyId',[org.get('conformityAuthorityId')]),
        ('model',[v.get('productName')for x in products for v in x.get('productInstanceDetails',[])])):
        if label=='bodyId':
            from .issuers import fingerprint
            keys=sorted(set(filter(None,map(fingerprint,strings))))
        else:keys=fingerprints(key,label,strings)
        if len(keys)>32 or any(s and len(s)>2000 for s in strings):flags|=16
        checks.append(keys[:32])
    from .issuers import references
    # This is the registration date of the accreditation document. It is
    # neither the issue date of the product document nor the period start.
    agency_cc=org.get('unifiedCountryCode',{}).get('value','')
    require(agency_cc==''or agency_cc in NATIONS,BAD)
    extra=[agency_cc,references(org),field_date(org.get('docCreationDate'))]
    return [key,country,kind,status,start,end,since,until,rules,codes,flags,checks,extra]

def upgrade(saved,data,stamp,*,bodies=False):
    """Extend a retained projection only on the same authenticated archive.

    Version 1 remains readable. No additional requests for quiet slots.
    A difference in any previously retained field holds the entire slot.
    """
    from . import issuers
    unpacker,packer,make,latest=(issuers.unpack,issuers.pack,issuers.convert,issuers.V) if bodies else (unpack,pack,convert,DATA_V)
    baseline=unpacker(saved)
    require(len(data)==baseline['size'] and sha(data)==baseline['archive'],BAD)
    if baseline['format']==latest:return saved
    refreshed=make(data,stamp)
    require(refreshed['format']==latest and all(baseline[k]==refreshed[k]for k in ('stamp','size','archive'))
       and len(baseline['rows'])==len(refreshed['rows'])
       and all(a==b[:-1]for a,b in zip(baseline['rows'],refreshed['rows'],strict=True)),BAD)
    packet=packer(refreshed)
    require(unpacker(packet)==refreshed,BAD)
    return packet

def period(stamp):
    return dict(from_date=shift(stamp,-1)+'T00:00:00+03:00',to_date=stamp+'T00:00:00+03:00')

def convert(data,stamp):
    """Reject partial archives, duplicate keys, unexpected members, dates and formats."""
    require(type(data)is bytes and 0<len(data)<=ZIP_MAX and data.startswith(b'PK\x03\x04'),BAD)
    day(stamp)
    with zipfile.ZipFile(io.BytesIO(data))as z:
        parts=z.infolist()
        require(2<=len(parts)<=12 and len({p.filename for p in parts})==len(parts)
          and sum(p.file_size for p in parts)<=RAW_MAX and all(p.file_size>0 and
          p.compress_type in (zipfile.ZIP_DEFLATED,zipfile.ZIP_STORED)and not p.flag_bits&1 for p in parts),BAD)
        require(z.getinfo('metadata.json').file_size<=32000,BAD)
        m=decode(z.read('metadata.json'))
        require(type(m)is dict and type(m.get('records_count'))is int and
          0<m['records_count']<=RECORD_MAX and type(m.get('files'))is list,BAD)
        files=['P.TS.01_1.0.1_'+str(i).zfill(4)+'.json' for i in range(1,len(parts))]
        require(m==dict(process_code='P.TS.01',process_version='1.0.1',archive_type='delta',
          delta_period=period(stamp),delta_date=stamp,records_count=m['records_count'],files=files)
          and set(z.namelist())==set(files+['metadata.json']),BAD)
        rows=[]
        for f in files:
            content=decode(z.read(f))
            require(type(content)is list and 0<len(content)<=m['records_count']-len(rows),BAD)
            rows.extend(project(v)for v in content)
            del content
        require(len(rows)==m['records_count'],BAD)
    return valid(dict(format=DATA_V,stamp=stamp,archive=sha(data),size=len(data),rows=rows))

def valid(a):
    require(type(a)is dict and set(a)=={'format','stamp','archive','size','rows'} and
        a['format']in (V,DATA_V) and day(a['stamp']) and HEX.fullmatch(a['archive']) and type(a['size'])is int and
        0<a['size']<=ZIP_MAX and type(a['rows'])is list and 0<len(a['rows'])<=RECORD_MAX,BAD)
    for v in a['rows']:
        require(type(v)is list and len(v)==(13 if a['format']==DATA_V else 12),BAD)
        if len(v)==13:
            extra=v[12]
            require(type(extra)is list and len(extra)==3,BAD)
            agency_cc,numbers,registered=extra
            require((agency_cc==''or agency_cc in NATIONS) and type(numbers)is list and len(numbers)<=2
              and all(type(x)is str and KEY.fullmatch(x)for x in numbers) and numbers==sorted(set(numbers))
              and (registered==''or day(registered)),BAD)
        key,country,kind,status,start,end,since,until,rules,codes,flags,checks=v[:12]
        require(KEY.fullmatch(key) and country in NATIONS and kind in KINDS and status in STATUSES and
          all(t==''or day(t)for t in (start,end,since,until)) and
          type(flags)is int and 0<=flags<32 and type(checks)is list and len(checks)==6,BAD)
        for values,pat,limit in [(rules,TR,70),(codes,CC,5000)]+[(x,KEY if i==4 else TAG,1 if i==4 else 32)for i,x in enumerate(checks)]:
            require(type(values)is list and len(values)<=limit and
              all(type(k)is str and pat.fullmatch(k)for k in values)and values==sorted(set(values)),BAD)
    return a

def pack(obj):
    data=raw(valid(obj))
    require(len(data)<=DATA_MAX,BAD)
    out=compressed(data)
    require(0<len(out)<=PACK_MAX,BAD)
    return out

def unpack(buf):
    require(type(buf)is bytes and 0<len(buf)<=PACK_MAX and buf[:2]==b'\x1f\x8b',BAD)
    with gzip.GzipFile(fileobj=io.BytesIO(buf))as z:
        data=z.read(DATA_MAX+1)
    require(0<len(data)<=DATA_MAX,BAD)
    obj=valid(decode(data))
    require(raw(obj)==data,BAD)
    return obj

FSA={
 'home':'https://fsa.gov.ru/use-of-technology/elektronnye-reestry/',
 'cert':'https://pub.fsa.gov.ru/rss/certificate',
 'declaration':'https://pub.fsa.gov.ru/rds/declaration',
 'agencies':'https://pub.fsa.gov.ru/ral',
}
STEPS=('tableMs','exportMs','bytes','count')
def check_ui(q):
    require(type(q)is dict and set(q)<=set(STEPS)|{'csv'} and
       q['csv']in ('unavailable','unverified','timeout','error','sample')and
       all(type(v)is int and 0<=v<=1000000000 for k,v in q.items() if k in STEPS),BAD)
    if q['csv']=='unavailable':require(len(q)==1,BAD)
    else:
        require(q['count']>0 and 'tableMs'in q,BAD)
        if q['csv']=='sample':require(0<q['bytes']<=1500000 and 'exportMs'in q,BAD)
        else:require('bytes'not in q,BAD)
    return q

def browser(deadline):
    import subprocess,os
    from .core import ROOT as home
    allow=('PATH','HOME','USER','LANG','TMPDIR','PLAYWRIGHT_BROWSERS_PATH','IMPORT_CHROME','IMPORT_PLAYWRIGHT_CORE','SystemRoot','TEMP')
    try:
        if deadline-time.monotonic()<12:raise Missing()
        job=subprocess.run(['node',str(home/'ci/check-eac.cjs')],capture_output=True,
             cwd=home,timeout=min(100,deadline-time.monotonic()),env={k:os.environ[k]for k in allow if k in os.environ})
        require(job.returncode==0 and 0<len(job.stdout)<=500,BAD)
        return check_ui(decode(job.stdout))
    except (OSError,ValueError,TypeError,subprocess.SubprocessError,KeyError):
        return {'csv':'unavailable'}

def touch(k,deadline):
    # Public home pages only. No session, search, cookies or attempts to pass a challenge.
    if deadline-time.monotonic()<5:return 'unknown'
    try:
        link=FSA[k]
        req=urllib.request.Request(link,headers={'User-Agent':'ImportPRO-OpenData/2.7',
           'Accept':'text/html','Accept-Encoding':'identity'})
        with urllib.request.build_opener(NoRedirect).open(req,timeout=min(12,deadline-time.monotonic()))as r:
            if r.geturl()!=link or r.status!=200 or 'text/html'not in r.headers.get('Content-Type',''):return 'unknown'
            page=r.read(200000).decode('utf-8','replace').lower()
            if not re.search(r'росаккредитац|аккредитованн|реестр',page)or re.search(
                 r'капч|captcha|доступ ограничен|подтвердите|access denied|проверка браузера',page):return 'unknown'
            return 'page'
    except (OSError,ValueError,http.client.HTTPException):return 'unavailable'

def observe(deadline):
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=3)as pool:
        e=pool.submit(browser,deadline)
        pages={k:pool.submit(touch,k,deadline)for k in FSA}
        return dict(eaeu=e.result(),rf={k:f.result()for k,f in pages.items()})

def proof(a,b,clock,elapsed):
    return dict(stamp=a['stamp'],archive=a['archive'],size=a['size'],count=len(a['rows']),
        bytes=len(b),sha256=sha(b),at=clock,ms=elapsed)

def verify(m):
    from . import issuers
    require(type(m)is dict and set(m)-{'past','retained','inventory'}=={'format','attempted','target','days','tried','observed','org','orgStatus'} and
        m['format']==V and type(m['days'])is list and len(m['days'])<=WINDOW,BAD)
    at=utc(m['attempted'])
    require(day(m['target'])==at.astimezone(MSK).date().isoformat(),BAD)
    org=m['org']
    require(m['orgStatus']in ('ok','review','unavailable','limited','skipped')and
            (m['orgStatus']!='ok'or org is not None),BAD)
    visited=set()
    for slot in m['days']+([org]if org is not None else []):
        require(type(slot)is dict and set(slot)=={'stamp','archive','size','count','bytes','sha256','at','ms'}
          and utc(slot['at'])<=at and slot['stamp']<=utc(slot['at']).astimezone(MSK).date().isoformat()
          and HEX.fullmatch(slot['archive']) and HEX.fullmatch(slot['sha256'])
          and all(type(slot[k])is int for k in ('bytes','size','count','ms'))
          and 0<slot['bytes']<=PACK_MAX and 0<slot['size']<=ZIP_MAX and 0<=slot['ms']<=3600000
          and 0<slot['count']<=RECORD_MAX,BAD)
        if slot is org:
            require(day(slot['stamp']) and issuers.MIN<=slot['count']<=issuers.MAX and slot['bytes']<=issuers.MAX_BYTES,BAD)
        else:
            require(path(slot['stamp']) not in visited,BAD)
            visited.add(path(slot['stamp']))
    stamps=[x['stamp']for x in m['days']]
    require(stamps==sorted(stamps,reverse=True),BAD)
    seen=m['tried']
    require(type(seen)is dict and len(seen)<=WINDOW and all(shift(m['target'],-WINDOW)<=day(d)<=m['target']and
        v in ('ok','review','unavailable','limited')and(v!='ok'or d in stamps) for d,v in seen.items()),BAD)
    view=m['observed']
    if view is not None:
        require(type(view)is dict and set(view)=={'eaeu','rf'}and check_ui(view['eaeu']) and
         type(view['rf'])is dict and set(view['rf'])==set(FSA) and
         all(x in ('unknown','unavailable','page')for x in view['rf'].values()),BAD)
    if 'inventory' in m:
        from . import archive_index
        archive_index.confirm(m['inventory'],m['attempted'])
    daily_history.listing(m)
    daily_history.check_retained(m)
    return m

def summary(m):
    verify(m)
    dates={s['stamp'] for s in m['days']}
    n=0
    while n<WINDOW and shift(m['target'],-n) in dates:n+=1
    return dict(at=m['attempted'],pin=sha(raw(m)),n=n,known=len(dates),rows=sum(x['count'] for x in m['days']))

def check_files(meta,files):
    from . import issuers
    require(type(files)is dict,BAD)
    if meta is None:
        require(not files,BAD)
        return None
    require(type(meta)is bytes and 0<len(meta)<=daily_history.META_MAX,BAD)
    m=verify(decode(meta))
    org=m['org']
    names={path(s['stamp'])for s in m['days']}
    history=daily_history.listing(m)
    names.update(history)
    if org is not None:names.add(issuers.FILE)
    require(raw(m)==meta and set(files)==names and ('past'in m or len(meta)<=7600),BAD)
    for k,d in history.items():daily_history.validate(d,files[k])
    for slot in m['days']+([org]if org is not None else []):
        x=files[issuers.FILE if slot is org else path(slot['stamp'])]
        require(len(x)==slot['bytes'] and sha(x)==slot['sha256'],BAD)
        a=issuers.unpack(x)if slot is org else unpack(x)
        require(proof(a,x,slot['at'],slot['ms'])==slot,BAD)
    return m

def group(k):
    return bool(re.fullmatch(r'eac-[0-7]\.json\.gz',k)or daily_history.NAME.fullmatch(k))

def local(home):
    root=P(home)
    p=root/META
    require(not p.is_symlink(),BAD)
    if p.exists():require(p.is_file()and p.stat().st_size<=daily_history.META_MAX,BAD)
    files={}
    for item in root.glob('eac-*'):
        cap=daily_history.MAX_BYTES if daily_history.NAME.fullmatch(item.name) else PACK_MAX
        require(group(item.name)and item.is_file()and not item.is_symlink()and 0<item.stat().st_size<=cap,BAD)
        files[item.name]=item.read_bytes()
    return check_files(p.read_bytes()if p.exists()else None,files)

def _pause_archive(err):
    # Both extracts are provided by the same host. Respect rate limits and refusals.
    return err.code in (401,403,429,451) or bool(err.headers and err.headers.get('Retry-After'))

def _registry_deadline(until,shared_until=None,*,clock=time.monotonic):
    start=clock()
    normal=start+590
    if shared_until is not None:
        require(type(shared_until) in (int,float) and shared_until<=until,BAD)
        # Only unused time from the previous registry. No new retries or
        # additional requests, and no extension of any parent deadline.
        normal=max(normal,min(shared_until,start+1180))
    return min(until,normal)


def stage(state,dest,history,operation,until,*,get=fetch,clock=now,probe=observe,catalogue=None,shared_until=None):
    state=P(state);dest=P(dest)
    from . import issuers
    prev=local(state)
    receipt=next((row['eac'] for row in reversed(history) if 'eac'in row),None)
    require((prev is None and receipt is None)or prev is not None and receipt==summary(prev),BAD)
    ready={path(s['stamp']):s for s in (prev or {}).get('days',[])}
    packets={k:(state/k).read_bytes()for k in ready}
    target=utc(clock()).astimezone(MSK).date().isoformat()
    org=(prev or {}).get('org')
    if org is not None:packets[issuers.FILE]=(state/issuers.FILE).read_bytes()
    orgstatus='skipped'
    inventory=(prev or {}).get('inventory')
    # A reissued or unavailable day is never silently promoted when it ages
    # past the two most recent rechecks, or during an unrelated redeployment.
    unresolved={d:v for d,v in (prev or {}).get('tried',{}).items()
                if v!='ok' and shift(target,1-WINDOW)<=d<=target}
    tried={};observed=None
    if operation!='update':
        tried.update(unresolved)
    if operation=='update':
        deadline=_registry_deadline(until,shared_until,clock=time.monotonic)
        # Process both recent days, missing days, pending checks and issuers first.
        # Add fields to older slots only when matched against the archived source.
        hold=False
        pending=[]
        def check_day(d):
            nonlocal hold
            k=path(d)
            old=ready.get(k)
            if old and old['stamp']>d:raise Refuse(BAD)
            for attempt in range(2):
                if hold:
                    tried[d]='unavailable'
                    break
                if deadline-time.monotonic()<8:
                    tried.setdefault(d,'limited')
                    break
                begin=time.monotonic()
                try:
                    data=get(d,deadline)
                    elapsed=round(1000*(time.monotonic()-begin))
                    if old and old['stamp']==d:
                        # Reissue with a different hash requires review.
                        require(len(data)==old['size']and sha(data)==old['archive'],BAD)
                        compressed_data=upgrade(packets[k],data,d)
                        slot=dict(old,at=clock(),ms=elapsed,bytes=len(compressed_data),sha256=sha(compressed_data))
                    else:
                        parsed=convert(data,d)
                        compressed_data=pack(parsed)
                        require(unpack(compressed_data)==parsed,BAD)
                        slot=proof(parsed,compressed_data,clock(),elapsed)
                    ready[k]=slot
                    packets[k]=compressed_data
                    tried[d]='ok'
                    break
                except (zipfile.BadZipFile,zipfile.LargeZipFile,Refuse,UnicodeError,TypeError,
                        ValueError,OverflowError,RecursionError,IndexError,KeyError,AttributeError,
                        NotImplementedError,zlib.error,EOFError):
                    tried[d]='review'
                    break
                except urllib.error.HTTPError as err:
                    tried[d]='unavailable'
                    hold=_pause_archive(err)
                    if hold or err.code not in (408,500,502,503,504):break
                    if attempt==0 and time.monotonic()+9<deadline:time.sleep(0.45)
                except (OSError,http.client.HTTPException):
                    tried[d]='unavailable'
                    if attempt==0 and time.monotonic()+9<deadline:time.sleep(0.45)
            print('Изменения ЕАЭС · '+d+' · '+tried[d]+(' · '+str(ready[k]['count'])if tried[d]=='ok'else''),flush=True)
        for index in range(WINDOW):
            d=shift(target,-index)
            k=path(d)
            old=ready.get(k)
            if old and old['stamp']==d and index>=2 and d not in unresolved:
                if unpack(packets[k])['format']==V:pending.append(d)
                continue
            check_day(d)
        orgstatus='limited'
        for attempt in range(2):
            if hold:
                orgstatus='unavailable'
                break
            if deadline-time.monotonic()<9:break
            begin=time.monotonic()
            try:
                body=get('org',deadline)
                elapsed=round(1000*(time.monotonic()-begin))
                if org and sha(body)==org['archive']:
                    require(len(body)==org['size'],BAD)
                    saved=upgrade(packets[issuers.FILE],body,target,bodies=True)
                    org=dict(org,at=clock(),ms=elapsed,bytes=len(saved),sha256=sha(saved))
                    packets[issuers.FILE]=saved
                else:
                    item=issuers.convert(body,target)
                    require(not org or item['stamp']>org['stamp']and
                         org['count']*9<=len(item['rows'])*10<=org['count']*11,BAD)
                    saved=issuers.pack(item)
                    require(issuers.unpack(saved)==item,BAD)
                    org=proof(item,saved,clock(),elapsed)
                    packets[issuers.FILE]=saved
                orgstatus='ok'
                break
            except (zipfile.BadZipFile,zipfile.LargeZipFile,Refuse,UnicodeError,TypeError,
                    ValueError,OverflowError,RecursionError,IndexError,KeyError,AttributeError,
                    NotImplementedError,zlib.error,EOFError):
                orgstatus='review'
                break
            except urllib.error.HTTPError as err:
                orgstatus='unavailable'
                hold=_pause_archive(err)
                if hold or err.code not in (408,500,502,503,504):break
                if attempt==0 and time.monotonic()+10<deadline:time.sleep(0.45)
            except (OSError,http.client.HTTPException):
                orgstatus='unavailable'
                if attempt==0 and time.monotonic()+10<deadline:time.sleep(0.45)
        print('Органы ЕАЭС · '+orgstatus+(' · '+str(org['count'])if orgstatus=='ok'else''),flush=True)
        if time.monotonic()+12<deadline:
            try:observed=probe(deadline)
            except (OSError,ValueError,http.client.HTTPException,KeyError,TypeError):
                observed={'eaeu':{'csv':'unavailable'},'rf':dict.fromkeys(FSA,'unknown')}
        for d in pending:check_day(d)
        # Optional inventory at the very end. A failed CSV sample cannot be
        # rescued by this metadata, nor can it certify a particular number.
        if catalogue is not None:
            inventory=catalogue(inventory,deadline,blocked=hold,clock=clock)
            result=inventory['result']
            if result=='read':
                z=inventory['last']
                print('ЕАЭС · опись полной выгрузки от '+z['day']+' · записей по описи '+
                    str(z['records'])+'. Проверены только метаданные.',flush=True)
            else:
                print('ЕАЭС · опись полной выгрузки не сверена. Документы требуют отдельной проверки.',flush=True)
    attempted=clock()
    report=verify(dict(format=V,target=utc(attempted).astimezone(MSK).date().isoformat(),attempted=attempted,
                       days=sorted(ready.values(),key=lambda o:o['stamp'],reverse=True),tried=tried,observed=observed,
                       org=org,orgStatus=orgstatus,**({'inventory':inventory} if inventory is not None else {})))
    packets.update(daily_history.retain(state,prev,report,operation,path,unpack))
    check_files(raw(report),packets)
    for k,b in packets.items():
        put(dest/k,b,immutable=True)
        if not (state/k).exists()or (state/k).read_bytes()!=b:put(state/k,b)
    put(dest/META,report,immutable=True)
    put(state/META,report)
    return summary(report)

def validate_site(folder,state,entry,started):
    m=local(folder)
    require((m is None and 'eac'not in entry)or m is not None and summary(m)==entry.get('eac'),BAD)
    if m is None:return
    require(utc(started)<=utc(m['attempted'])<=utc(entry['at']),BAD)
    require((P(state)/META).read_bytes()==raw(m),BAD)
    require(len(daily_history.previous(state,m))==len(m.get('past',[])),BAD)
    from . import issuers
    org=m['org']
    for o in m['days']+([org] if org is not None else []):
        s=P(state)/(issuers.FILE if o is org else path(o['stamp']))
        require(not s.is_symlink()and s.is_file()and s.stat().st_size==o['bytes']and sha(s.read_bytes())==o['sha256'],BAD)
