"""Immutable content-addressed snapshots, explicit deltas and public, bounded history."""
from __future__ import annotations
from .core import *
import math, copy, collections, io
from . import annex13
from .model import check_period, inspect
MAPS=('items','documents','notes','measures','classification','sourceIndex')
LIMIT=60
FULL_MAX=48_000_000
def wire(x):
    """No NaN, duplicate or unsafe keys. Stable with the browser's sorted-key serializer."""
    if isinstance(x,dict):
        require(all(isinstance(k,str) and k not in ('__proto__','prototype','constructor') and
                  not any(ord(z)>0xffff for z in k) for k in x),'Недопустимый ключ')
        return {k:wire(v) for k,v in x.items()}
    if isinstance(x,(tuple,list)):return [wire(v)for v in x]
    if type(x) is float:
        require(math.isfinite(x)and abs(x)<2**53 and (x==0 or abs(x)>=.0001),'Число не переносится в JavaScript')
        return int(x)if x.is_integer()else x
    if type(x)is int:require(abs(x)<2**53,'Целое вне точности браузера')
    require(type(x) in (str,int,bool,type(None)),'Неизвестный тип')
    return x
def patch(a,b):
    require(a['schema']==b['schema']==SCHEMA,'Версия данных не совпадает')
    out={'schema':SCHEMA,'from':digest(a),'to':digest(b),'metadata':{},'maps':{}}
    for k in sorted(set(a)|set(b)):
        if a.get(k)==b.get(k) and (k in a)==(k in b):continue
        if k not in MAPS:
            require(k in b and b[k] is not None,'Удалено обязательное поле')
            out['metadata'][k]=b[k];continue
        left,right=a.get(k,{}),b.get(k,{})
        require(isinstance(left,dict)and isinstance(right,dict),'Повреждён словарь дельты')
        ops=[]
        for i in sorted(set(left)|set(right)):
            if left.get(i)!=right.get(i):
                ops.append([i,right.get(i)])
        out['maps'][k]=ops
    return out
def apply(a,p):
    require(p['schema']==a['schema']==SCHEMA and digest(a)==p['from'],'Неверная исходная версия дельты')
    require(not(set(p['metadata']) & set(MAPS))and set(p['maps'])<=set(MAPS),'Дельта затрагивает неверное поле')
    b={**a,**p['metadata']}
    for k,ops in p['maps'].items():
        visited=set();b[k]=dict(a.get(k,{}))
        for i,v in ops:
            require(i not in visited and isinstance(i,str)and i not in ('__proto__','constructor','prototype'),'Дубль ключа в дельте')
            visited.add(i)
            if v is None:
                require(i in b[k],'Удаление отсутствующей строки')
                del b[k][i]
            else:b[k][i]=v
    require(digest(b)==p['to'],'Не совпадает результат применения дельты')
    return b
def view(db,k):
    if k not in db['items']:return None,[]
    from . import code_holds
    if code_holds.reason(k,db['asOf'],db['items'][k]) or db['items'][k].get('hold'):return 'Нужна проверка',db['items'][k]['rates'][0]['docs']
    opts=[r for r in db['items'][k]['rates']if check_period(r,db['asOf'])and r['scope'] in ('explicit','observation')]
    if not opts:return 'Не проверено',[]
    top=max(r['priority']for r in opts)
    rows=[r for r in opts if r['priority']==top]
    return (rows[0]['value'] if len(rows)==1 else 'Конфликт',rows[0]['docs'])
def contrast(old,new):
    """Semantic change list. A re-check timestamp alone is never a rate change."""
    entries=[]
    def add(kind,k,a,b,refs=(),reason='',codes=None):
        d=next((new['documents'].get(x)or old['documents'].get(x) for x in refs if x in new['documents'] or x in old['documents']),None)
        entries.append({'code':k,'kind':kind,'before':a,'after':b,'docs':refs,'cause':reason or (d or {}).get('title') or 'Сравнение редакций',
                        'url':(d or {}).get('url'),'affected':codes or ([k] if kind in ('rate','code','condition','name')else [])})
    for k in sorted(set(old['items'])|set(new['items'])):
        a=old['items'].get(k);b=new['items'].get(k)
        before,prev=view(old,k);after,refs=view(new,k)
        if not a or not b:add('code',k,before,after,refs or prev,'Появление позиции' if b else 'Исключение позиции')
        elif before!=after:add('rate',k,before,after,refs)
        elif a!=b:
            if a.get('name')!=b.get('name'):add('name',k,a.get('name'),b.get('name'),refs)
            if a['rates']!=b['rates'] or a.get('checks')!=b.get('checks'):
                add('condition',k,before,after,refs,'Изменились условия или ссылка на страницу')
    for k in sorted(set(old['measures'])|set(new['measures'])):
        a=old['measures'].get(k);b=new['measures'].get(k)
        was=bool(a and check_period(a,old['asOf']));will=bool(b and check_period(b,new['asOf']))
        if a==b and was==will:continue
        m=b or a
        def display(o,active):
            if not o:return None
            if not active:return 'Вне срока'
            return text(o.get('value'))[:180] if not isinstance(o.get('value'),str)else o['value']
        affected=[]
        for v in (a,b):
            for mask in (v or {}).get('codes',[]):
                if mask not in affected:affected.append(mask)
        add('measure',k,display(a,was),display(b,will),m['docs'],m['condition'][:200],affected)
    for cur in ('USD','EUR','CNY'):
        x,y=old['fx'].get(cur),new['fx'].get(cur)
        if x!=y:add('fx',cur,x,y,['fx'],'Банк России')
    if new.get('classification',{}).get('months')!=old.get('classification',{}).get('months'):
        add('fts','ФТС',sorted(old.get('classification',{}).get('months',{})),sorted(new.get('classification',{}).get('months',{})),['fts-index'],'Сборники предварительных решений')
    for k,v in sorted(new.get('sourceIndex',{}).get('alerts',{}).items()):
        if old.get('sourceIndex',{}).get('alerts',{}).get(k)!=v:
            add('review',k,None,v.get('title','Требует решения'),v.get('docs',[]),v['reason'])
    return entries
def bundle(name,b,kind):
    data=compressed(b)
    return {'path':name,'sha256':sha(data),'bytes':len(data),'rawSha256':sha(b),'rawBytes':len(b),'kind':kind},data
def unpack(meta,b):
    require(len(b)==meta['bytes'] and sha(b)==meta['sha256'],'Файл не совпадает с манифестом')
    require(0<meta['rawBytes']<=FULL_MAX,'Снимок слишком большой')
    try:
        with gzip.GzipFile(fileobj=io.BytesIO(b))as f:body=f.read(meta['rawBytes']+1)
    except (OSError,EOFError)as exc:raise Refuse('Не читается gzip')from exc
    require(len(body)==meta['rawBytes'] and sha(body)==meta['rawSha256'],'Не совпал SHA-256 содержимого')
    return decode(body)
def safe_file(root,ref):
    require(re.fullmatch(r'(?:snapshots|deltas|diff)/\d{4}-\d\d-\d\d-[a-f0-9]{64}\.json\.gz',ref),'Неверный путь в манифесте')
    f=(P(root)/ref).resolve()
    require(f.is_relative_to(P(root).resolve()),'Выход за границы хранилища')
    return f
def materialize(root,descriptor):
    return unpack(descriptor,safe_file(root,descriptor['path']).read_bytes())
def meta_pack(db,previous=None):
    """Build but do not publish. The gate must independently validate the serialized artifacts."""
    db=wire(db)
    date=day(db['asOf']);body=raw(db);key=sha(body)
    baseid=digest(previous) if previous is not None else None
    diff=contrast(previous,db) if previous else []
    entry={'asOf':date,'id':key,'parent':baseid,'codes':len(db['items']),'changes':len(diff),'fx':db['fx']['effective']}
    files={}
    for folder,value,kind in [('snapshots',body,'full'),('diff',raw(diff),'changes')]:
        file=folder+'/'+date+'-'+key+'.json.gz'
        entry[kind],files[file]=bundle(file,value,kind)
    # Use an independently readable count, not the descriptor, in the manifest.
    entry['diff']=entry.pop('changes');entry['changes']=len(diff)
    if previous:
        require(day(previous['asOf'])<=date,'Обратное движение даты требует отката')
        delta=patch(previous,db)
        require(apply(previous,delta)==db,'Не воспроизводится дельта')
        path='deltas/'+date+'-'+key+'.json.gz'
        entry['delta'],files[path]=bundle(path,raw(delta),'delta')
    return entry,files,diff
def chain_id(entry):
    return digest({k:v for k,v in entry.items()if k!='chain'})
def manifest(history,active=None,*,seq=1,issued=None):
    require(history and len(history)<=LIMIT,'Длина истории')
    head=active or history[-1]['id']
    current=one((v for v in history if v['id']==head),'Нет активной редакции')
    return {'schema':SCHEMA,'release':seq,'date':current['asOf'],'head':head,'codes':current['codes'],'changes':current['changes'],
            'diff':current['diff'],'sha256':head,'issuedAt':issued or now(),'versions':history}
def public_history(entries):
    """Start each published ISO week with a full image, and cap the replay at six deltas.

    A failed Monday never creates a fictitious release. When sources recover,
    the first eligible edition of that week has a self-contained copy.
    """
    out=[];last_week=None;last_full=0
    for i,rec in enumerate(entries[-LIMIT:]):
        stamp=dt.date.fromisoformat(rec['asOf'])
        week=stamp.isocalendar()[:2]
        # Existing 2.7 clients require a full copy for every Monday edition.
        anchor=week!=last_week or stamp.weekday()==0 or i-last_full>=7
        last_week=week
        row=dict(rec)
        if not i or (out and rec['parent']!=out[-1]['id']):
            row.pop('delta',None)
            anchor=True
        if anchor:last_full=i
        else:row.pop('full',None)
        row['chain']=chain_id(row)
        out.append(row)
    return out
def reconstruct(root,m,target=None):
    require(m.get('schema')==SCHEMA and m.get('sha256')==m.get('head'),'Ошибка схемы манифеста')
    target=target or m['head'];rows=m['versions']
    n=one((i for i,x in enumerate(rows)if x['id']==target),'Нет запрошенной редакции')
    a=max((i for i in range(n+1) if rows[i].get('full')),default=None)
    require(a is not None,'В истории нет полного снимка')
    obj=None
    for i in range(a,n+1):
        row=rows[i]
        require(row.get('chain')==chain_id(row),'Повреждена запись истории')
        if i==a:obj=materialize(root,row['full'])
        else:
            require(row['parent']==rows[i-1]['id'],'Разрыв цепочки дельт')
            obj=apply(obj,materialize(root,row['delta']))
        require(digest(obj)==row['id'] and obj['asOf']==row['asOf'] and len(obj['items'])==row['codes'],'Повреждена цепочка')
    return obj
def changelog(m):
    lines=['# Изменения базы','',f'Активна редакция на {ru(m["date"])}. Обновление № {m["release"]}.','',
           '| Дата | Кодов | Изменений | SHA-256 редакции | Список |','|---|---:|---:|---|---|']
    for it in reversed(m['versions']):
        lines.append(f'| {ru(it["asOf"])} | {it["codes"]} | {it["changes"]} | \x60{it["id"][:16]}\x60 | [JSON gzip]({it["diff"]["path"]}) |')
    return '\n'.join(lines)+'\n'

