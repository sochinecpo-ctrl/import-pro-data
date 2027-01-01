"""Versioned rules. A tariff component, a confirmed payable total and a preview are distinct."""
from __future__ import annotations
from dataclasses import dataclass, asdict
from typing import Optional
from . import annex13, tariff_notes
from .core import day, code, digest, official, require, Refuse, SCHEMA, one, shift, number
import re

def document(title, url, *, adopted=None, published=None, received=None, checked=None,
             evidence=None, sha256=None, locator=None, state=None):
    """Missing dates stay null. Receiving a document never sets its publication/effective date."""
    for x in (adopted,published,checked):
        if x: day(x)
    if evidence: official(evidence)
    if sha256 is not None: require(re.fullmatch('[a-f0-9]{64}',sha256), 'Хеш документа')
    return dict(title=title,url=official(url),adopted=adopted,published=published,
                receivedAt=received,checkedOn=checked,evidence=evidence,sha256=sha256,
                locator=locator,verification=state or ('file' if sha256 and received and checked else 'reference'))

def rule(kind, codes, origin, value, docs, *, start=None, end=None, condition='', scope='conditional',
         priority=0, **extra):
    if start: day(start)
    if end: day(end)
    require(not (start and end and start>end), 'Обратные даты правила')
    require(docs and origin and kind and (codes or scope=='reference'),'Пустая область нормы')
    return dict(kind=kind, codes=codes, origin=origin, value=value, start=start,end=end, docs=docs,
                condition=condition,scope=scope,priority=priority, **extra)

def check_period(rule,date):
    return (not rule['start'] or rule['start']<=date) and (not rule['end'] or date<=rule['end'])

def matches(pattern, value):
    if pattern=='*': return True
    if isinstance(pattern,list) and len(pattern)==2: return pattern[0]<=value<=pattern[1]
    return isinstance(pattern,str) and pattern.isascii() and pattern.isdigit() and value.startswith(pattern)
def measures(db,key,origin,when):
    day(when);code(key)
    require(isinstance(origin,str) and origin.strip(), "Укажите страну происхождения")
    res=[]
    for k,r in db['measures'].items():
        if not check_period(r,when) or (r['origin']!=['*'] and origin not in r['origin'] and not r.get('countryGroup')):continue
        if not any(matches(c,key) for c in r['codes']):continue
        if any(matches(c,key) for c in r.get('exceptCodes',[])): continue
        res.append((k,r))
    return res

def tariff(db, key, date, origin, *, known_on=None, verified_only=True):
    """Resolve the ETT component for RU. No preference or special duty is granted here."""
    day(date);code(key);day(db['asOf'])
    require(isinstance(origin,str) and origin.strip() not in ('','?','Не знаю','Неизвестно'),'Не указано происхождение')
    item = db['items'].get(key)
    require(item is not None, 'Код не найден в выбранной редакции')
    from . import code_holds
    warning = code_holds.reason(key, date, item)
    require(not warning, warning)
    tariff_notes.verify(key,item,db)
    require(not item.get('hold'),item.get('hold') or 'Нужно заключение')
    known=day(known_on or db['asOf'])
    require(known>=db['asOf'], 'Снимок ещё не был доступен на дату знания')
    selected=[]
    for r in item['rates']:
        if not check_period(r,date):continue
        if r['origin']!=['*'] and origin not in r['origin']: continue
        if r['scope']=='observation' and date!=db['asOf']:continue
        if r['scope']=='explicit' and not r['start']:continue
        if r['scope'] not in ('observation','explicit'):continue
        docs=[db['documents'].get(id)for id in r['docs']]
        require(all(docs),'Отсутствует документ')
        for d in docs:
            official(d['url'])
            require(not d.get('published') or d['published']<=known, 'Документ ещё не опубликован')
            if verified_only:
                require(d['verification']=='file' and d['sha256'] and d['checkedOn']<=known,
                        'Нет подтверждения официального документа')
        selected.append(r)
    require(selected,'Нельзя переносить ставку на дату за пределами проверенного периода')
    m=max(r['priority']for r in selected)
    r=one((r for r in selected if r['priority']==m),'На одну дату приходится несколько разных правил')
    require(isinstance(r['value'],str) and r['value'].strip(),'Ставка не определена')
    return {'code':key,'origin':origin,'date':date,'asOf':db['asOf'],'rule':r,
            'componentOnly':True, 'planned': date>known,
            'checks':item.get('checks',[]),'documents':[db['documents'][k] for k in r['docs']]}

def inspect(db,key,date,origin,**kw):
    try:return {'status':'component','total':None,**tariff(db,key,date,origin,**kw)}
    except Refuse as exc: return {'status':'blocked','total':None,'reason':str(exc)}
def resolve_version(versions, date, pin=None):
    """Exact pins are never substituted. Prefer the actual day for unpinned calculations."""
    day(date)
    candidates=[v for v in versions if v['id']==pin] if pin else [v for v in versions if v['asOf']==date]
    return one(candidates, 'Нет однозначной редакции базы')
def migrate(saved, versions, legacy=None):
    """Non-destructive metadata migration. UI verifies the input envelope separately."""
    obj=saved.get('data') if 'format' in saved else saved
    require(isinstance(obj,dict),'Неизвестная копия')
    if obj.get('type')=='import-pro-invoice':
        require(obj.get('v')==1 and obj.get('rows'),'Неполная копия')
        date=day(obj['base']);pin=obj.get('edition27') or (legacy or {}).get(saved.get('sha256'))
    elif 'tariffDate' in obj and 'dataEdition17' in obj:
        date=day(obj['tariffDate']);pin=obj['dataEdition17']
    else: raise Refuse('Неизвестный формат копии')
    v=resolve_version(versions,date,pin)
    require(obj.get('asOf27',date)==v['asOf'],'Даты редакции расходятся')
    return {'schema':SCHEMA,'edition':v['id'],'base':v['asOf'],'calculationDate':date,
            'evidence':('id' if obj.get('edition27') or obj.get('dataEdition17') else 'archive' if pin else 'unique-day'),'hold':v.get('hold'),'original':digest(saved),
            'needsConfirmation':True,'historicalTotalsOnly':True}
