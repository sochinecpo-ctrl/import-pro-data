"""Verify the published EAEU archive inventory, never the status of a document.

Two HTTPS reads from one fixed public URL: a HEAD and a bounded suffix.
The archive contains millions of records. Do not download a single record,
follow a redirect, retain a contact, or use this as an approval for money.
"""
from __future__ import annotations
import http.client
import io
import re
import time
import urllib.error
import urllib.request
import zipfile
import zlib
from .core import MSK, Refuse, day, decode, digest, now, require, sha
from .trois import NoRedirect, utc

ADDRESS = 'https://opendata.eaeunion.org/registry-archives/OP35.1_v1.0.1_full.zip'
READ = 70_000
LIMIT = 32_768
NOTICE = 'Состав полной выгрузки ЕАЭС не подтверждён'
FIELDS = {'day', 'records', 'files', 'bytes', 'tail', 'at', 'proof'}


def count(n, lo, hi):
    return type(n) is int and lo <= n <= hi


def verify(row, before):
    require(type(row) is dict and set(row) == FIELDS, NOTICE)
    known = utc(row['at'])
    require(day(row['day']) <= known.astimezone(MSK).date().isoformat() and known <= utc(before), NOTICE)
    require(count(row['files'], 1, 400) and
            count(row['records'], (row['files']-1)*100000+1, row['files']*100000) and
            count(row['bytes'], READ+1, 100_000_000_000) and
            type(row['tail']) is str and re.fullmatch('[0-9a-f]{64}', row['tail']) and
            row['proof'] == digest({k:v for k,v in row.items() if k != 'proof'}), NOTICE)
    return row


def confirm(v, before):
    require(type(v) is dict and set(v) == {'attempt', 'result', 'last'} and
            utc(v['attempt']) <= utc(before) and
            v['result'] in ('read', 'review', 'limited', 'unavailable'), NOTICE)
    if v['last'] is not None:
        verify(v['last'], v['attempt'])
    if v['result'] == 'read':
        require(v['last'] is not None and v['last']['at'] == v['attempt'], NOTICE)
    return v


class Tail(io.BytesIO):
    """Seek using coordinates in the published ZIP64, without sparse files."""
    def __init__(self, size, buf):
        super().__init__(buf)
        self.start = size-len(buf)

    def tell(self):
        return self.start + super().tell()

    def seek(self, offset, mode=0):
        return self.start + super().seek(offset-self.start if mode == 0 else offset, mode)


def parse(size, buf, at):
    require(count(size, READ+1, 100_000_000_000) and type(buf) is bytes and len(buf)==READ, NOTICE)
    with zipfile.ZipFile(Tail(size, buf)) as z:
        lines = z.infolist()
        require(2 <= len(lines) <= 401 and not z.comment, NOTICE)
        leaf = lines[-1]
        require(leaf.filename == 'metadata.json' and 0 < leaf.file_size <= LIMIT and
                0 < leaf.compress_size <= LIMIT and size-READ <= leaf.header_offset < z.start_dir, NOTICE)
        require(lines[0].header_offset == 0 and all(
            p.flag_bits == 2056 and p.compress_type == zipfile.ZIP_DEFLATED and
            not p.is_dir() and not p.comment and p.orig_filename==p.filename and
            0 < p.compress_size and 0 < p.file_size <= 2_000_000_000
            for p in lines), NOTICE)
        for i, (p, following) in enumerate(zip(lines, lines[1:]), 1):
            require(p.filename == f'P.TS.01_1.0.1_{i:04d}.json' and
                    p.header_offset + p.compress_size + 30 <= following.header_offset, NOTICE)
        with z.open(leaf) as fp:
            content = fp.read(LIMIT+1)
        require(len(content) == leaf.file_size and zlib.crc32(content)==leaf.CRC, NOTICE)
        doc = decode(content)
        require(type(doc) is dict and set(doc)=={'process_code','process_version','archive_type',
                'snapshot_at','files','records_count'} and doc['process_code']=='P.TS.01' and
                doc['process_version']=='1.0.1' and doc['archive_type']=='full' and
                doc['files']==[v.filename for v in lines[:-1]] and
                type(doc['snapshot_at']) is str and
                re.fullmatch(r'\d{4}-\d{2}-\d{2}T00:00:00\+03:00', doc['snapshot_at']), NOTICE)
        result = dict(day=doc['snapshot_at'][:10], records=doc['records_count'],
                      files=len(lines)-1, bytes=size, tail=sha(buf), at=at)
        return verify(dict(result, proof=digest(result)), at)


def transfer(deadline, opener=None):
    op = opener or urllib.request.build_opener(NoRedirect)
    def read(method, headers, expect):
        remaining = deadline - time.monotonic()
        if remaining < 3:
            raise TimeoutError()
        request = urllib.request.Request(ADDRESS, method=method, headers={
            'User-Agent':'ImportPRO-OpenData/2.7', 'Accept-Encoding':'identity',
            'Cache-Control':'no-cache', **headers})
        with op.open(request, timeout=min(10, remaining)) as fp:
            h = fp.headers
            require(fp.status==expect and fp.geturl()==ADDRESS and
                    h.get('Content-Encoding', 'identity').lower()=='identity' and
                    h.get('Transfer-Encoding') is None and
                    all(len(h.get_all(k, []))==1 for k in ('Content-Length','ETag')) and
                    re.fullmatch(r'[1-9][0-9]{0,11}', h['Content-Length']), NOTICE)
            if method=='HEAD':
                require(h.get('Accept-Ranges')=='bytes', NOTICE)
                return h
            require(h['ETag']==etag and int(h['Content-Length'])==READ and
                    h.get_all('Content-Range')==[f'bytes {size-READ}-{size-1}/{size}'], NOTICE)
            body = fp.read(READ+1)
            require(len(body)==READ and time.monotonic() <= deadline, NOTICE)
            return body
    head = read('HEAD', {}, 200)
    size = int(head['Content-Length'])
    etag = head['ETag']
    require(READ < size <= 100_000_000_000 and
            re.fullmatch(r'"[0-9a-fA-F]{32}(?:-[0-9]{1,5})?"', etag), NOTICE)
    return size, read('GET', {'Range':f'bytes={size-READ}-{size-1}', 'If-Match':etag}, 206)


def observe(previous, until, *, blocked=False, clock=now, get=transfer):
    last = (previous or {}).get('last')
    tag = 'limited'
    at = clock()
    if previous is not None:
        confirm(previous, at)
    if blocked:
        tag = 'unavailable'
    elif until - time.monotonic() >= 12:
        try:
            size, buf = get(min(until, time.monotonic()+24))
            at = clock()
            row = parse(size, buf, at)
            if last:
                require(row['day']>=last['day'] and (row['day']!=last['day'] or
                        all(row[k]==last[k] for k in FIELDS-{'at','proof'})), NOTICE)
            last, tag = row, 'read'
        except urllib.error.HTTPError as exc:
            exc.close()
            tag = 'unavailable'
        except (TimeoutError, OSError, http.client.HTTPException):
            tag = 'unavailable'
        except (Refuse, ValueError, UnicodeError, KeyError, TypeError, AttributeError,
                OverflowError, RecursionError, zipfile.BadZipFile, NotImplementedError,
                zlib.error, RuntimeError, EOFError):
            tag = 'review'
    return confirm(dict(attempt=at, result=tag, last=last), at)
