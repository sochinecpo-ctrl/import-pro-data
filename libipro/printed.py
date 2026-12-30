"""Read-only EEC table. This module never selects an edition or calculates a payment.

The collector has already retrieved 96 group PDFs and two books of notes. Keep
only their public columns, provenance and a receipt independent of domestic law.
Neither an alert nor a network outage can become an approval to use a rate.
"""
from __future__ import annotations
import re, urllib.parse, zlib
from .core import (P, ROOT, Refuse, code, compressed, day, decode, digest, official, put,
                   raw, read, require, sha)
from . import dailylog as dl, ettcheck, gate, row_titles

FORMAT='ipro-printed-ett/1'
FILE='ett-table.json.gz'
META='ett-table.json'
PACK=1800000
LIMIT=14000000
GROUPS=frozenset(f'{i:02}' for i in range(1,98) if i!=77)
DOCS={'gr'+g for g in GROUPS}|{'ett','tn'}
BAD='Строки справочного тарифа ЕЭК не прошли проверку'
BAD_TEXT=re.compile(r'[\x00-\x1f\x7f-\x9f<>@\u200b-\u200f\u2028-\u202e\u2066-\u2069\ufeff\ufffd]|://|www\.',re.I)
FOLDERS=(ettcheck.INDEX,'https://eec.eaeunion.org/upload/files/catr/ett/')
STATUSES={'read','retained','unavailable','review'}

def keys(x,names):
    require(type(x)is dict and set(x)==set(names.split()),BAD)

def hash_ok(h):
    return type(h)is str and bool(dl.HEX.fullmatch(h))

def integer(n,a,b):
    return type(n)is int and a<=n<=b

def address(k,u):
    require(k in DOCS and type(u)is str and official(u).startswith(FOLDERS)and len(u)<420,BAD)
    tail=next(u[len(f):] for f in FOLDERS if u.startswith(f))
    p=urllib.parse.unquote(tail,errors='strict')
    require(urllib.parse.quote(p,safe='./_')==tail,BAD)
    prefix={'ett':'Примечания к ЕТТ','tn':'Примечания к ТН ВЭД'}.get(k,r'ru\.'+k[2:]+r'_20[0-9]{2}')
    m=re.fullmatch(r'(?:ru\.20[0-9]{2}/)?'+prefix+r'(?:_([0-9]{2})\.([0-9]{2})\.(20[0-9]{2}))?\.pdf',p)
    require(m,BAD)
    if m[3]:day('-'.join((m[3],m[2],m[1])))
    return u

def row(k,r):
    require(code(k)[:2]in GROUPS and type(r)is list and len(r)==5,BAD)
    title,base,page,notes,checks=r
    require(type(title)is str and 1<=len(title)<=2300 and title.strip()==title and
            not BAD_TEXT.search(title)and integer(page,1,750),BAD)
    gate.rate_value(base)
    for fields in (notes,checks):
        require(type(fields)is list and len(fields)<=16 and all(type(v)is str and
                re.fullmatch('[1-9][0-9]{0,3}',v)for v in fields) and len(fields)==len(set(fields)),BAD)
    return r

def files(data):
    refs=data['docs']
    require(type(refs)is dict and refs.keys()==DOCS,BAD)
    found={}
    for k,x in refs.items():
        require(type(x)is list and len(x)==2 and hash_ok(x[1]),BAD)
        found[address(k,x[0])]=x[1]
    require(len(found)==len(DOCS),BAD)
    return found

def validate(data):
    keys(data,'format docs rows')
    require(data['format']==FORMAT,BAD)
    files(data)
    records=data['rows']
    require(type(records)is dict and gate.REAL.low<=len(records)<=gate.REAL.high,BAD)
    for k,r in records.items():row(k,r)
    require({k[:2] for k in records}==GROUPS,BAD)
    return data

def movement(a,b):
    if a[1]==b[1]:return
    old,factor1=gate.rate_value(a[1])
    new,factor2=gate.rate_value(b[1])
    require(factor1==factor2 and len(old)==len(new) and old and
            all(abs(i-j)<=gate.REAL.threshold for i,j in zip(old,new)),BAD)

def compare(a,b):
    require(a and b and len(a.keys()-b.keys())*100<=len(a)*gate.REAL.max_delta_pct and
            len(b.keys()-a.keys())*100<=len(a)*gate.REAL.max_delta_pct,BAD)
    for k in a.keys()&b.keys():movement(a[k],b[k])

GLASS='772ddd017b6a480b18433d524194b0fb1b3c230859d6ce8f5025e4eca3c862c3'
TITLE_PIN='b94603fbd55898f668d362fe28422386a380b7c8dc4009282e0f25abdb9c1cf0'
def display_title(k,text,bindings,grp):
    # The only substitutions are exact pre-reviewed PDF segments. Four glass
    # titles require the exponent in the PDF. Never infer one for other words.
    key=ettcheck.LEGACY if k in ettcheck.NEW and grp==ettcheck.CHAPTER else k
    parts=text.split(' › ')
    for idx,number in bindings['replace'].get(key,[]):
        original,shown=bindings['segments'][number]
        if idx>=len(parts)or parts[idx]!=original:continue
        compact=original.replace(' ','')
        if '5х10на'in compact:
            require(k.startswith('70') and grp==GLASS,BAD)
            compact=compact.replace('5х10на','5х10⁻⁶на')
        require(compact==shown.replace(' ',''),BAD)
        parts[idx]=shown
    return ' › '.join(parts)

def extract(db):
    bindings=read(ROOT/'data/titles271.json.gz')
    require(digest(bindings)==TITLE_PIN,BAD)
    table={}
    for k,item in db['items'].items():
        gate.item_check(k,item,db,gate.REAL)
        rules=[r for r in item['rates']if r['priority']==0]
        require(len(rules)==1 and rules[0].get('page')==item['page'],BAD)
        title=display_title(k,item['name'],bindings,db['documents']['gr'+k[:2]]['sha256'])
        title=row_titles.shown(k,title,item['page'],db['documents']['gr'+k[:2]]['sha256'])
        require(not row_titles.BOUNDARY.search(title), 'Нужно сверить раздел таблицы ЕЭК для '+k)
        table[k]=[title,rules[0]['value'],item['page'],list(item['notes']),list(item['checks'])]
    return table

def columns(old,new,log,receipts):
    """Project only the printed column. No precedence, country or customs value enters this file."""
    verified=ettcheck.file_list(receipts,log)
    s=log['steps']['tariff']
    require(s['state']in ('ok','review')and dl.at_day(s['checked'])==log['day']==new['asOf']and
            (s['count']==len(new['items']) if s['state']=='ok'else s['count']==0),BAD)
    docs=new['documents']
    info={k:[docs[k]['url'],docs[k]['sha256']]for k in DOCS}
    require(files(dict(docs=info))==verified,BAD)
    # Changed notes must be reviewed first. A base rate is not a replacement
    # for a footnote. Do not cross group boundaries or drop an unparsed column.
    require(all(docs[k]['verification']=='file'for k in DOCS)and
            all(docs[k]['sha256']==old['documents'][k]['sha256']for k in ('tn','ett')),BAD)
    rows=extract(new)
    prior=rows if old is new else extract(old)
    compare(prior,rows)
    same={k[2:]for k in DOCS if k.startswith('gr')and info[k][1]==old['documents'][k]['sha256']}
    require(all(prior.get(k)==rows.get(k)for k in prior.keys()|rows.keys()if k[:2]in same),BAD)
    return validate(dict(format=FORMAT,docs=info,rows=rows))

def decode_table(b):
    try:
        require(type(b)is bytes and 0<len(b)<=PACK,BAD)
        inflater=zlib.decompressobj(16+zlib.MAX_WBITS)
        body=inflater.decompress(b,LIMIT+1)
        require(inflater.eof and not inflater.unconsumed_tail and not inflater.unused_data and 0<len(body)<=LIMIT,BAD)
        data=validate(decode(body))
        require(raw(data)==body,BAD)
        return data
    except (zlib.error,ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError)as exc:
        raise Refuse(BAD)from exc

def facts(b,data,log):
    s=log['steps']['tariff']
    return dict(observed=s['checked'],evidence=s['evidence'],catalogue=digest(files(data)),
                sha256=sha(b),rows=len(data['rows']),rawBytes=len(raw(data)),bytes=len(b))

def evidence(m):
    keys(m,'format status table')
    t=m['table']
    keys(t,'observed evidence catalogue sha256 bytes rawBytes rows')
    require(m['format']==FORMAT and type(m['status'])is str and m['status']in STATUSES and
            all(hash_ok(t[k])for k in ('evidence','catalogue','sha256')) and dl.at_day(t['observed']) and
            integer(t['bytes'],1,PACK)and integer(t['rawBytes'],1,LIMIT)and
            integer(t['rows'],gate.REAL.low,gate.REAL.high),BAD)
    return m

def stamp(status,card):
    return evidence(dict(format=FORMAT,status=status,table=card))

def check_pair(meta,b):
    if meta is None:
        require(b is None,BAD)
        return None
    require(type(meta)is bytes and 0<len(meta)<1200 and type(b)is bytes,BAD)
    m=evidence(decode(meta))
    t=m['table']
    require(meta==raw(m)and t['bytes']==len(b) and t['sha256']==sha(b),BAD)
    data=decode_table(b)
    require(t['rows']==len(data['rows']) and t['rawBytes']==len(raw(data))and digest(files(data))==t['catalogue'],BAD)
    return m

def lookup(m,data,k):
    """For callers that have already verified the whole pair. Never return a payable rate."""
    item=data['rows'].get(code(k))
    if item is None:return None
    u,h=data['docs']['gr'+k[:2]]
    return dict(code=k,title=row_titles.shown(k,item[0],item[2],h),baseColumn=item[1],page=item[2],notes=list(item[3]),checks=list(item[4]),
                observed=m['table']['observed'],status=m['status'],url=u+'#page='+str(item[2]),
                pdfSha256=h,declarationRate=None,total=None)

def small(path,cap):
    require(not path.is_symlink()and path.is_file()and 0<path.stat().st_size<=cap,BAD)
    return path.read_bytes()

def record_file(home,log):
    h=log['steps']['tariff']['evidence']
    require(hash_ok(h),BAD)
    return P(home)/'runs'/('printed-'+h+'.json.gz')

def save(home,log,data):
    p=record_file(home,log)
    b=compressed(raw(data))
    require(decode_table(b)==data,BAD)
    m=stamp('read',facts(b,data,log))
    put(p,b,immutable=True,private=True)
    put(p.with_suffix('.receipt'),m,immutable=True,private=True)

def capture(home,job,log,receipts):
    s=log['steps']['tariff']
    if s['state']=='error' or s['seen']!=99:return
    try:
        table=columns(job.prior,job.db,log,receipts)
    except (Refuse,KeyError,TypeError,IndexError,ValueError,OverflowError):
        # Honest omission. Do not write a partial catalogue and never omit a source alert.
        print('::warning::Таблица ЕЭК требует сверки. Оставлен прежний справочный выпуск, если он есть.',flush=True)
        return
    save(home,log,table)

def local_files(root):
    folder=P(root)
    out=[]
    for k,n in ((META,1200),(FILE,PACK)):
        p=folder/k
        require(not p.is_symlink(),BAD)
        out.append(small(p,n)if p.exists()else None)
    return out

def local(root):
    return check_pair(*local_files(root))

def bound(m,log):
    """Never describe retention, a failed connection or a previous run as today's reading."""
    if m is None or m['status']!='read':return
    t=evidence(m)['table']
    require(log and log['steps'].get('tariff'),BAD)
    step=log['steps']['tariff']
    require(step['state']in ('ok','review')and step['evidence']==t['evidence']and
            step['seen']==99 and step['checked']==t['observed']and dl.at_day(t['observed'])==log['day']and
            (step['count']==t['rows'] if step['state']=='ok' else step['count']==0),BAD)

def prior_info(history):
    return next((evidence(x['printed'])for x in reversed(history)if 'printed'in x),None)

def previous_table(state,card):
    # Private evidence used by the second verification on the same runner.
    # Never part of Pages or of the next calculation release.
    h=card['sha256']
    require(hash_ok(h),BAD)
    parent=P(state)/'runs'
    require(not parent.is_symlink(),BAD)
    p=parent/('previous-ett-'+h+'.json.gz')
    require(not p.is_symlink(),BAD)
    return p

def verify_titles(before,after):
    """Reproduce the reviewed display correction from the old rows alone."""
    require(before['format']==after['format'] and before['docs']==after['docs'],BAD)
    rows=before['rows'].copy()
    changed=0
    for k in row_titles.ROWS.keys() & rows.keys():
        row=rows[k]
        pdf=before['docs']['gr'+k[:2]][1]
        title=row_titles.shown(k,row[0],row[2],pdf)
        if title!=row[0]:
            rows[k]=[title,*row[1:]]
            changed+=1
    # An equal length, count or title alone cannot approve a change to a
    # code, heading path, base column, page, footnote, flag or PDF.
    require(changed and rows==after['rows'],BAD)
    return changed

def choose(state,previous,operation,log,prior_bytes=None):
    if operation!='update':return 'retained',None,None
    if not log or log['steps']['tariff']['state']=='error':return 'unavailable',None,None
    p=record_file(state,log)
    receipt=p.with_suffix('.receipt')
    require(not p.is_symlink()and not receipt.is_symlink(),BAD)
    if not p.exists()and not receipt.exists():return 'review',None,None
    b=small(p,PACK)
    m=check_pair(small(receipt,1200),b)
    require(m['status']=='read',BAD)
    bound(m,log)
    if previous:
        t=m['table'];old=previous['table']
        require(old['observed']<=t['observed'],BAD)
        if old['catalogue']==t['catalogue']:
            require(old['rows']==t['rows'],BAD)
            if old['sha256']==t['sha256']:
                require(old['rawBytes']==t['rawBytes'] and old['bytes']==t['bytes'],BAD)
            else:
                # stage and validate_site both check the authenticated prior file.
                check_pair(raw(previous),prior_bytes)
                a=decode_table(prior_bytes)
                d=decode_table(b)
                if a==d:  # A different gzip encoder is not a new table.
                    return 'read',stamp('read',facts(prior_bytes,a,log)),prior_bytes
                verify_titles(a,d)
    return 'read',m,b

def stage(state,dest,history,operation,log):
    last=prior_info(history)
    path=P(state)/FILE
    require(not path.is_symlink() and path.exists()==(last is not None),BAD)
    old=small(path,PACK) if last else None
    if last:check_pair(raw(last),old)
    status,m,b=choose(state,last,operation,log,old)
    if old and b and old!=b:
        if m['table']['catalogue']==last['table']['catalogue']:
            put(previous_table(state,last['table']),old,immutable=True,private=True)
            print('Справочная таблица ЕЭК · сверены исправления названий. Ставки, коды, страницы и примечания идентичны.',flush=True)
        else:
            a=decode_table(old);d=decode_table(b)
            try:compare(a['rows'],d['rows'])
            except Refuse:
                status,m,b='review',None,None
    if m is None:
        if not last:return None
        b,m=old,stamp(status,last['table'])
    put(P(dest)/FILE,b,immutable=True)
    put(P(dest)/META,m,immutable=True)
    if b!=old:put(path,b)
    return m

def validate_site(folder,state,entry,started,log,history):
    local_meta,b=local_files(folder)
    m=check_pair(local_meta,b)
    require(entry.get('printed')==m,BAD)
    path=P(state)/FILE
    last=prior_info(history)
    require(not path.is_symlink(),BAD)
    if m is None:
        require(not last and not path.exists(),BAD)
        if entry['action']=='update'and log and log['steps']['tariff']['state']!='error':
            p=record_file(state,log)
            require(not p.exists()and not p.is_symlink()and not p.with_suffix('.receipt').exists()and
                    not p.with_suffix('.receipt').is_symlink(),BAD)
        return
    require(small(path,PACK)==b,BAD)
    prior=b
    if (last and m['table']['catalogue']==last['table']['catalogue'] and
            m['table']['sha256']!=last['table']['sha256']):
        prior=small(previous_table(state,last['table']),PACK)
    status,candidate,new=choose(state,last,entry['action'],log,prior)
    if status=='read'and m['status']=='review' and last and m['table']==last['table']:
        require(last['table']['catalogue']!=candidate['table']['catalogue'],BAD)
        try:compare(decode_table(b)['rows'],decode_table(new)['rows'])
        except Refuse:return
        raise Refuse(BAD)
    require(m['status']==status,BAD)
    if status=='read':
        bound(m,log)
        require(dl.canonical_time(started)<=dl.canonical_time(m['table']['observed'])<=dl.canonical_time(entry['at']),BAD)
        require(new==b and m==candidate,BAD)
        if 'tariff'in entry.get('reserve',{}):
            claim=entry['reserve']['tariff']
            require(claim['evidence']==m['table']['evidence']and claim['listHash']==m['table']['catalogue']and
                    claim['observed']==m['table']['rows'],BAD)
    else:require(last and m['table']==last['table'],BAD)
