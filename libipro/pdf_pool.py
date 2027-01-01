"""Optional cross-run reuse of public EEC PDFs only.

A runner can restore bodies, never a checkedAt time, a network event, a
decision, or a financial result. Only an online HTTPS 200/304 can create an
observation in Download. A cache miss, expiry or invalid pack is a cold start.
"""
from __future__ import annotations

import datetime as dt
from email.utils import parsedate_to_datetime, format_datetime
import gzip
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

from . import dailylog
from .core import (ROOT, Refuse, official, raw, sha, checksum, read, decode, put,
                   require, now)

POINTER = 'pdf-pool.json'
OBJECT = 'ipro-eec-pdf-v1.blob'
MAGIC = b'ipro-eec-1\n'
MAX_PACK = 390_000_000
MAX_BODY = 32_000_000
MAX_INDEX = 2_000_000
MAX_ROWS = 1000
MAX_AGE = dt.timedelta(days=7)
PREFIXES = {'eec.eaeunion.org':('/upload/', '/comission/department/catr/ett/'),
            'docs.eaeunion.org':('/upload/',)}
BAD = 'Не совпали контрольные данные открытых PDF'
TAGS = re.compile(r'"[A-Za-z0-9_.:-]{1,96}"')


def eligible(url):
    parts = urlsplit(official(url))
    return (parts.netloc in PREFIXES and parts.path.startswith(PREFIXES[parts.netloc])
            and parts.path.lower().endswith('.pdf') and len(url) < 2048
            and not parts.query and url.endswith(parts.path))


def evidence(home):
    report = dailylog.last_report(home)
    if not report:
        return {}
    body = dailylog.read_layer(home, report['trace'], 'checks')
    trace = dailylog.check_trace(decode(gzip.decompress(body)), report)
    allowed = {}
    for key, group in trace['sources'].items():
        if report['steps'][key]['state'] not in ('ok','review'):
            continue
        for url, digest, _, checked in group:
            if not eligible(url):
                continue
            mark = allowed.get(url)
            if url in allowed and (mark is None or mark[0] != digest):
                allowed[url] = None  # Two versions were observed in one scan
            elif not mark or mark[1] < checked:
                allowed[url] = (digest, checked)
    return {u:v for u,v in allowed.items() if v}


def regular(p, limit):
    return (p.is_file() and not p.is_symlink() and p.resolve()==p
            and 0 < p.stat().st_size <= limit)


def validate(meta, known, at):
    require(type(meta) is dict and set(meta)=={'url','sha','receivedAt','etag','modified'},BAD)
    url, digest, tag = meta['url'], meta['sha'], meta['etag']
    require(eligible(url) and url in known and dailylog.HEX.fullmatch(digest)
            and known[url][0]==digest and TAGS.fullmatch(tag),BAD)
    # The server's last modification time is only a validator, never a receipt.
    modified = meta['modified']
    require(type(modified) is str and len(modified)==29 and
            format_datetime(parsedate_to_datetime(modified),usegmt=True)==modified,BAD)
    received = dailylog.canonical_time(meta['receivedAt'])
    checked = dailylog.canonical_time(known[url][1])
    require(received<=checked<=at and at-received < MAX_AGE,BAD)


def index(home, known, at):
    cache = home/'cache'
    result = []
    size = 0
    for url, (digest, checked) in sorted(known.items()):
        link = cache/'urls'/(sha(url.encode())+'.json')
        body = cache/'objects'/digest
        if not regular(link,8192) or not regular(body,MAX_BODY):
            continue
        try:
            meta = read(link)
            if type(meta) is not dict or meta.pop('checkedAt',None)!=checked or meta.get('url')!=url:
                continue
            validate(meta,known,at)
        except (ValueError,TypeError,OverflowError):
            continue
        length = body.stat().st_size
        if size+length > MAX_PACK-MAX_INDEX-64 or len(result)>=MAX_ROWS:
            break
        size += length
        result.append([meta,length])
    return result


def pack(home, path, clock):
    """The only repository output is a digest and two size bounds."""
    at = dailylog.canonical_time(clock)
    entries = index(home,evidence(home),at)
    if not entries:
        return None
    header = raw(entries)
    require(len(header)<=MAX_INDEX and not path.is_symlink(),BAD)
    with TemporaryDirectory(dir=path.parent) as tmp:
        new = Path(tmp)/'public'
        with new.open('xb') as dest:
            dest.write(MAGIC+len(header).to_bytes(4,'big')+header)
            for meta, length in entries:
                data = (home/'cache'/'objects'/meta['sha']).read_bytes()
                require(len(data)==length and data.startswith(b'%PDF-') and sha(data)==meta['sha'],BAD)
                dest.write(data)
        require(regular(new,MAX_PACK),BAD)
        point = dict(version=1,sha256=checksum(new),count=len(entries),bytes=new.stat().st_size)
        new.replace(path)
        put(home/POINTER,point)
        return point


def pointer(home):
    p=home/POINTER
    if not p.exists():
        return None
    require(regular(p,512),BAD)
    item=read(p)
    require(type(item) is dict and set(item)=={'version','sha256','count','bytes'}
            and type(item['version']) is int and item['version']==1
            and dailylog.HEX.fullmatch(item['sha256'])
            and type(item['count']) is int and 0<item['count']<=MAX_ROWS
            and type(item['bytes']) is int and 0<item['bytes']<=MAX_PACK,BAD)
    return item


def restore(home,path,clock):
    mark=pointer(home)
    if not mark or not path.exists():
        return 0
    require(regular(path,MAX_PACK) and path.stat().st_size==mark['bytes']
            and checksum(path)==mark['sha256'],BAD)
    at=dailylog.canonical_time(clock)
    known=evidence(home)
    target=home/'cache'
    require(not target.exists() and not target.is_symlink(),BAD)
    # Paths in the blob never select a destination. Build in a private staging
    # directory and install atomically only after validating the last byte.
    with TemporaryDirectory(dir=home) as tmp, path.open('rb') as f:
        folder=Path(tmp)/'cache'
        require(f.read(len(MAGIC))==MAGIC,BAD)
        length=int.from_bytes(f.read(4),'big')
        require(0<length<=MAX_INDEX,BAD)
        header=f.read(length)
        rows=decode(header)
        require(type(rows) is list and len(rows)==mark['count'] and raw(rows)==header,BAD)
        previous=''
        for meta,n in rows:
            validate(meta,known,at)
            u=meta['url']
            require(u>previous and type(n) is int and 0<n<=MAX_BODY,BAD)
            previous=u
            data=f.read(n)
            require(len(data)==n and data.startswith(b'%PDF-') and sha(data)==meta['sha'],BAD)
            put(folder/'objects'/meta['sha'],data,immutable=True,private=True)
            put(folder/'urls'/(sha(u.encode())+'.json'),meta,immutable=True,private=True)
        require(not f.read(1),BAD)
        folder.replace(target)
    return len(rows)


def command(action,home,path,clock,output):
    info=None
    if action=='key':
        info=pointer(home)
    elif action=='restore':
        count=restore(home,path,clock)
        print(f'Для условных запросов подготовлено PDF ЕЭК — {count}. Нужен ответ источника.')
    elif action=='pack':
        info=pack(home,path,clock)
        if info:
            print(f"Проверены открытые PDF ЕЭК — {info['count']}, {info['bytes']} байт.")
    else:
        raise Refuse(BAD)
    if info:
        output.write('digest='+info['sha256']+'\n')


if __name__=='__main__':
    try:
        temp=Path(os.environ['RUNNER_TEMP']).resolve(strict=True)
        with open(os.environ['GITHUB_OUTPUT'],'a',encoding='utf-8') as out:
            command(sys.argv[1],ROOT/'state',temp/OBJECT,now(),out)
    except (IndexError,KeyError,TypeError,ValueError,OSError,EOFError,OverflowError):
        # No source or monetary gate is handled here. The ordinary mandatory
        # prepare, verify, seal, commit and readback checks remain in force.
        print('Сохранённые PDF не использованы. Сверка источников обязательна.')
