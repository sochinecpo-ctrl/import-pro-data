"""Rolling, status-only history of verified OP35.1 daily changes.

The recent week stays in the rich format. Once displaced, a verified day can
still be searched by the same digest. Fixed-width rows cannot carry a name,
product text, address, Russian annotation, invoice, search query or URL.
A missing or reissued day is never reconstructed from a different release.
"""
from __future__ import annotations
import datetime as dt, re, base64, struct
from functools import lru_cache
from .core import MSK, P, day, sha, shift, require, digest
from .trois import utc

WINDOW=60
RECENT=7
MAX_ROWS=48000
META_MAX=36_000
MAGIC=b'IPROEAC1'
PREFIX=struct.Struct('>8s10s32s32sI')
ROW=struct.Struct('>32sHBBBBIIII')
CC=('RU','BY','KZ','KG','AM')
KINDS=(5,10,15,20)
STATES=(1,2,3,4,5,9)
MAX_BYTES=PREFIX.size+MAX_ROWS*ROW.size
NAME=re.compile(r'eac-log-[0-5][0-9]\.bin')
SHA=re.compile(r'[a-f0-9]{64}')
BAD='Проверьте историю выпусков документов ЕАЭС'
def name(stamp):
    ix=dt.date.fromisoformat(day(stamp)).toordinal()%WINDOW
    return f'eac-log-{ix:02d}.bin'
def active(item,target):
    return shift(target,1-WINDOW)<=item['stamp']<=shift(target,-RECENT)

def check_retained(m):
    """A delayed file may occupy last week's slot. Bind its old receipt, never a new successful probe."""
    if 'retained' not in m:return
    kept=m['retained']
    require(type(kept)is dict and 0<len(kept)<=RECENT,BAD)
    eligible={v['stamp']:digest(v)for v in m['days']if active(v,m['target'])}
    for d,v in kept.items():
        require(d in eligible and d not in m['tried'] and type(v)is str and eligible[d]==v,BAD)

def accepted(prev,slot):
    d=slot['stamp']
    # For a displaced day a missing result is ambiguous in older manifests.
    # A review, failed connection or skipped check must never acquire a receipt by ageing.
    if prev['tried'].get(d,'ok')!='ok':return False
    if d>=shift(prev['target'],1-RECENT):return True
    return prev.get('retained',{}).get(d)==digest(slot)

def listing(m):
    # Older reports have no 'past'. Preserve the exact encoding of all older reports.
    if 'past' not in m:return {}
    history=m['past']
    require(type(history)is list and 0<len(history)<=WINDOW,BAD)
    last=m['target']
    found={}
    used={x['stamp']for x in m['days']}
    for s in history:
        require(type(s)is dict and set(s)=={'stamp','at','archive','size','from','count','sha256','bytes'},BAD)
        d=day(s['stamp'])
        key=name(d)
        require(d<last and d<=shift(m['target'],-RECENT) and key not in found and d not in used and
                all(type(s[k])is int for k in ('count','size','bytes'))and 0<s['count']<=MAX_ROWS and
                s['bytes']==PREFIX.size+ROW.size*s['count']and 0<s['size']<=55_000_000 and
                all(type(s[k])is str and SHA.fullmatch(s[k])for k in ('from','archive','sha256')) and
                len({s['from'],s['archive'],s['sha256']})==3 and
                utc(s['at'])<=utc(m['attempted'])and d<=utc(s['at']).astimezone(MSK).date().isoformat(),BAD)
        found[key]=s
        last=d
    return found

def head(row):
    return PREFIX.pack(MAGIC,row['stamp'].encode('ascii'),bytes.fromhex(row['archive']),
                       bytes.fromhex(row['from']),row['count'])
def encode_date(d):
    return int(day(d).replace('-','')) if d else 0
@lru_cache(maxsize=1024)
def checked_date(n):
    if not n:return True
    t=f'{n:08d}'
    require(len(t)==8,BAD)
    return day(t[:4]+'-'+t[4:6]+'-'+t[6:])
def digest_key(s):
    key=base64.urlsafe_b64decode(s+'=')
    require(len(key)==32 and base64.urlsafe_b64encode(key).decode()[:-1]==s,BAD)
    return key
def build(obj,proof,old):
    require(obj['stamp']==proof['stamp']and len(obj['rows'])==proof['count']and
            obj['archive']==proof['archive']and obj['size']==proof['size']and
            sha(old)==proof['sha256']and len(old)==proof['bytes'],BAD)
    rec={k:proof[k]for k in ('stamp','archive','size','at','count')}
    rec['from']=proof['sha256']
    rows=[ROW.pack(digest_key(v[0]),i,CC.index(v[1])+1,int(v[2]),int(v[3]),v[10],
                   *(encode_date(d)for d in v[4:8]))for i,v in enumerate(obj['rows'],1)]
    body=head(rec)+b''.join(sorted(rows))
    rec.update(sha256=sha(body),bytes=len(body))
    validate(rec,body)
    return rec,body

def validate(rec,body):
    require(type(body)is bytes and len(body)==rec['bytes']<=MAX_BYTES and
            body[:PREFIX.size]==head(rec) and sha(body)==rec['sha256']and
            len(body)==PREFIX.size+rec['count']*ROW.size,BAD)
    seen=bytearray(rec['count']+1)
    prior=(b'',0)
    for key,i,cc,k,s,f,a,b,c,d in ROW.iter_unpack(memoryview(body)[PREFIX.size:]):
        require(prior<(key,i)and 1<=i<=rec['count']and not seen[i]and
                1<=cc<=len(CC)and k in KINDS and s in STATES and f<32 and
                checked_date(a)and checked_date(b)and checked_date(c)and checked_date(d),BAD)
        prior=(key,i)
        seen[i]=1
    return True
def previous(state,prev):
    files={}
    if prev:
        for k,s in listing(prev).items():
            p=P(state)/k
            require(not p.is_symlink()and p.is_file()and p.stat().st_size==s['bytes'],BAD)
            b=p.read_bytes()
            require(sha(b)==s['sha256'],BAD)
            files[k]=b
    return files

def retain(state,prev,report,operation,path,unpack):
    # Compare verified prior slots with the final week, before replacing anything.
    # Re-publication and rollback do not manufacture a new date or an extra release.
    if not prev:return {}
    before=listing(prev)
    packets=previous(state,prev)
    live={r['stamp']:r for r in report['days']}
    # A timeout can delay reassignment of a weekday until another attempt
    # later in the day. Keep proof of the unchanged, previously accepted bytes.
    kept={s['stamp']:digest(s)for s in prev['days'] if active(s,report['target'])
          and s['stamp'] not in report['tried'] and live.get(s['stamp'])==s and accepted(prev,s)}
    if kept:
        report['retained']=kept
        check_retained(report)
    if operation=='update':
        for slot in prev['days']:
            d=slot['stamp']
            if d in live or not active(slot,report['target'])or not accepted(prev,slot):continue
            key=name(d)
            existing=before.get(key)
            require(not existing or existing['stamp']<d and not active(existing,report['target']),BAD)
            src=P(state)/path(d)
            require(not src.is_symlink()and src.is_file()and src.stat().st_size==slot['bytes'],BAD)
            buf=src.read_bytes()
            before[key],packets[key]=build(unpack(buf),slot,buf)
    if before:
        report['past']=sorted(before.values(),key=lambda x:x['stamp'],reverse=True)
        require(set(listing(report))==set(packets),BAD)
    return packets
