"""Time of the EAEU classification register. No rate, entitlement or FTS release is inferred.
The marker covers every country. Check it on both sides of a complete, independent read.
"""
from __future__ import annotations
import gzip,re
from .core import P,day,ru,digest,sha,now,decode,read,put,require
from . import dailylog as dl
ADDRESS='https://nsi.eaeunion.org/api/v1/dictionaries/1999/update'
PREFIX='https://nsi.eaeunion.org/api/v1/dictionaries/1999/elements?'
BAD='Не подтверждены дата или состав сборника ЕАЭС'

def parse(b,when):
    require(type(b)is bytes and re.fullmatch(rb'20[0-9]{2}-[0-9]{2}-[0-9]{2}T00:00:00\.000Z',b),BAD)
    value=day(b[:10].decode('ascii'))
    require(value<=day(when),BAD)
    return value

def clock(when,fetch,current=now):
    try:
        b=fetch(ADDRESS,12,160)
        return dict(value=parse(b,when),at=current(),sha256=sha(b))
    except Exception:
        return None

def around(load,when,fetch,current=now,announce=None):
    if announce is None:announce=lambda s:print(s,flush=True)
    a=clock(when,fetch,current)
    data=load()
    b=clock(when,fetch,current)
    if a is None or b is None:
        announce('ЕАЭС · дата обновления сборника не подтверждена. Дата чтения указана отдельно.')
        return data,None
    require(a['value']==b['value'],'Сборник ЕАЭС изменился во время чтения. Нужна повторная сверка.')
    memo=dict(updated=a['value'],begin=a['at'],end=b['at'],sha256=a['sha256'])
    announce('ЕАЭС · реестр решений по всем странам обновлён '+ru(memo['updated'])+
             '. Метка до и после чтения совпала. Это не дата сборника ФТС.')
    return data,memo

def link(log):
    return digest([log[k]for k in ('head','day','attempt','started','trace')])
def file(home,log):
    return P(home)/'runs'/('nsi-time-'+link(log)+'.json')

def check(m,log):
    keys=set('updated begin end sha256 link first last pages'.split())
    require(type(m)is dict and set(m) in (keys,keys|{'countries'}),BAD)
    r=log['steps']['practice']
    state=log['steps']['classification']['state']
    require((state=='error' or ('countries' in m and state in ('ok','review'))) and r['state']=='ok' and
        m['link']==link(log) and day(m['updated'])<=log['day'] and
        m['sha256']==sha((m['updated']+'T00:00:00.000Z').encode('ascii')) and
        type(m['pages'])is int and 1<=m['pages']<=min(201,r['seen']),BAD)
    dates=[log['started'],m['begin'],m['first'],m['last'],m['end'],r['checked']]
    require(all(dl.at_day(t)==log['day']for t in dates) and
            sorted(dates,key=dl.canonical_time)==dates,BAD)
    if 'countries' in m:
        from .registry_rows import validate
        validate(m['countries'],log,m['updated'],m['pages'])
    return m

def annotate(home,log,memo,*,breakdown=False):
    events=dl.check_trace(decode(gzip.decompress(dl.read_layer(home,log['trace'],'checks'))),log)
    rows=events['sources']['practice']
    selected={u:b for u,h,s,b in rows if u.startswith(PREFIX)}
    pages=len(selected)
    require(pages and pages==sum(1 for u,*_ in rows if u.startswith(PREFIX)),BAD)
    required={PREFIX+'offset='+str(i*500)+'&limit=500&dateActual='+log['day']for i in range(pages)}
    require(required==set(selected),BAD)
    first=min(selected.values())
    last=max(selected.values())
    rec=dict(memo,link=link(log),first=first,last=last,pages=pages)
    if breakdown:
        from .registry_rows import inspect
        rec['countries']=inspect(home,log,rows,pages)
    return check(rec,log)

def remember(home,log,memo,*,breakdown=False):
    if not memo or log['steps']['practice']['state']!='ok':return
    if not breakdown and log['steps']['classification']['state']!='error':return
    value=annotate(home,log,memo,breakdown=breakdown)
    if breakdown:
        v=value['countries']['RU']
        print(f"ЕАЭС · раздел РФ · сопоставлено {v['matched']}, кодов {v['codes']}, отложено {v['held']}. "
              f"Даты записей от {ru(v['oldest'])} до {ru(v['newest'])}. Это не дата публикации ФТС.",flush=True)
    put(file(home,log),value,immutable=True,private=True)

def evidence(home,log):
    p=file(home,log)
    if not p.exists():return None
    require(not p.is_symlink()and p.is_file()and 0<p.stat().st_size<=1600,BAD)
    rec=check(read(p),log)
    actual=annotate(home,log,{k:rec[k]for k in ('begin','end','updated','sha256')},breakdown='countries' in rec)
    require(actual==rec,BAD)
    return actual
