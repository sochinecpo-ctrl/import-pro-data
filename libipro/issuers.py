"""P.TS.02. Snapshot of authorities, distinct from individual documents.

No contact details or titles. Fingerprints are lookup keys, not secrets. They
must never be used to prove the validity of a document in a particular state.
"""
import gzip, io, re, zipfile
from .core import compressed, day, decode, raw, require, sha
from .conformity import BAD, HEX, KEY, NATIONS, ZIP_MAX, field_date, text, token

URL='https://opendata.eaeunion.org/registry-archives/OP36_v2.0.0_full.zip'
CARD='https://tech.eaeunion.org/tech/ru/registers/36'
FILE='eac-7.json.gz'
V='ipro-issuers/2'
OLD='ipro-issuers/1'
MAX_BYTES=2500000
MAX_DATA=8000000
MIN=2400
MAX=16000

def fingerprint(s):
    if not s:return ''
    v=text(s)
    if not v or v in ('-','НЕТ ДАННЫХ','НЕТ')or re.fullmatch('0+',v):return ''
    require(len(v)<=200,BAD)
    return token('Issuer1|'+v)

def references(c):
    # OP35.1 v1.0.1 and OP36 v2.0.0 carry two names for accreditation
    # numbers. Keep both where supplied and never mix in the authority ID.
    values=[c.get(k) for k in ('docId','accreditationCertificateId')]
    require(all(x is None or type(x)is str for x in values),BAD)
    return sorted(set(filter(None,map(fingerprint,values))))

def project(r):
    require(type(r)is dict and r.get('_sysIsDeleted')is False,BAD)
    identity=fingerprint(r['conformityAuthorityId'])
    cc=r['unifiedCountryCode']['value']
    kind=r['conformityAuthorityKindCode']
    stat=r['statusV2Details']
    cert=r['accreditationCertificateDetails']
    cs=cert['statusV2Details']
    numbers=references(cert)
    return [identity,numbers,cc,kind,stat['statusCode']['value'],field_date(stat['eventDate']),
            cs['statusCode']['value'],field_date(cs['eventDate']),field_date(cert['docStartDate']),
            field_date(cert.get('docValidityDate')),field_date(cert.get('docCreationDate'))]

def valid(a):
    require(type(a)is dict and set(a)=={'format','stamp','archive','size','rows'} and
        a['format']in (V,OLD) and day(a['stamp']) and HEX.fullmatch(a['archive']) and type(a['size'])is int and
        0<a['size']<=ZIP_MAX and type(a['rows'])is list and MIN<=len(a['rows'])<=MAX,BAD)
    seen=set()
    for v in a['rows']:
        require(type(v)is list and len(v)==(11 if a['format']==V else 10),BAD)
        if len(v)==11:require(v[10]==''or day(v[10]),BAD)
        key,ids,country,kind,status,since,cs,at,start,end=v[:10]
        require(KEY.fullmatch(key)and key not in seen and
          type(ids)is list and 1<=len(ids)<=2 and ids==sorted(set(ids)) and all(KEY.fullmatch(k)for k in ids)
          and country in NATIONS and kind in ('01','02','03')and status in ('01','02')
          and cs in ('01','02','03','04')and day(since) and day(at) and day(start) and (end==''or day(end)),BAD)
        seen.add(key)
    require({row[2] for row in a['rows']}==set(NATIONS),BAD)
    return a

def convert(b,target):
    require(type(b)is bytes and 0<len(b)<=ZIP_MAX and b.startswith(b'PK\x03\x04'),BAD)
    with zipfile.ZipFile(io.BytesIO(b))as z:
        parts=z.infolist()
        require(2<=len(parts)<=12 and len({p.filename for p in parts})==len(parts)
          and sum(p.file_size for p in parts)<=300000000 and all(p.file_size>0 and
          p.compress_type in (zipfile.ZIP_DEFLATED,zipfile.ZIP_STORED) and not p.flag_bits&1 for p in parts),BAD)
        require(z.getinfo('metadata.json').file_size<=32000,BAD)
        m=decode(z.read('metadata.json'))
        require(type(m)is dict and type(m.get('records_count'))is int and
          MIN<=m['records_count']<=MAX and type(m.get('snapshot_at'))is str,BAD)
        stamp=day(m['snapshot_at'][:10])
        names=['P.TS.02_2.0.0_'+str(i).zfill(4)+'.json' for i in range(1,len(parts))]
        require(stamp<=day(target) and m==dict(process_code='P.TS.02',process_version='2.0.0',archive_type='full',
          snapshot_at=stamp+'T00:00:00+03:00',records_count=m['records_count'],files=names)
          and set(z.namelist())==set(names+['metadata.json']),BAD)
        rows=[]
        for name in names:
            data=decode(z.read(name))
            require(type(data)is list and 0<len(data)<=m['records_count']-len(rows),BAD)
            rows.extend(project(r)for r in data)
            del data
        require(len(rows)==m['records_count'],BAD)
    return valid(dict(format=V,stamp=stamp,archive=sha(b),size=len(b),rows=rows))

def pack(obj):
    data=raw(valid(obj))
    require(len(data)<=MAX_DATA,BAD)
    b=compressed(data)
    require(0<len(b)<=MAX_BYTES,BAD)
    return b

def unpack(b):
    require(type(b)is bytes and 0<len(b)<=MAX_BYTES and b.startswith(b'\x1f\x8b'),BAD)
    with gzip.GzipFile(fileobj=io.BytesIO(b))as f:
        data=f.read(MAX_DATA+1)
    require(0<len(data)<=MAX_DATA,BAD)
    obj=valid(decode(data))
    require(raw(obj)==data,BAD)
    return obj
