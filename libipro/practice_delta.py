"""Small, reversible changes against the NSI book bundled with this release.
The transport is additive only. The base is immutable, even after rollback.
"""
from __future__ import annotations
from .core import *

PATCH='importpro-practice/1'
LARGE=('cases','texts')
VARIABLE=('days','editions','scope','proof')
CAP=48_000_000

def _refs(before,after):
    if after==before:return None
    ids={raw(row):i for i,row in enumerate(before)}
    result=[];used=set()
    for row in after:
        pos=ids.get(raw(row))
        if pos is None or pos in used:result.append(row)
        else:
            result.append(pos);used.add(pos)
    return result

def restore(base,delta):
    require(type(delta)is dict and set(delta)=={'format','base','sha256','size','new'}and delta['format']==PATCH
            and delta['base']==digest(base)and type(delta['size'])is int and 0<delta['size']<=CAP
            and type(delta['new'])is dict and set(delta['new'])==set(LARGE+VARIABLE),
            'Пакет изменений предназначен для другого справочника НСИ')
    out=base.copy()
    for k in VARIABLE:out[k]=delta['new'][k]
    for k in LARGE:
        rows=delta['new'][k]
        if rows is None:continue
        require(isinstance(rows,list)and 0<len(rows)<=90000,'Количество строк обновления')
        seen=set();arr=[]
        for r in rows:
            if type(r)is int:
                require(0<=r<len(base[k])and r not in seen,'Неверная или повторная ссылка в сборнике')
                seen.add(r);r=base[k][r]
            require(type(r)is list and len(r)==(2 if k=='texts'else 7),'Нарушена структура строки обновления')
            arr.append(r)
        out[k]=arr
    b=raw(out)
    require(sha(b)==delta['sha256']and len(b)==delta['size'],'Состав сборника не совпал с полной редакцией')
    return out

def make(base,current):
    require(set(base)==set(current)and all(base[k]==current[k]for k in base if k not in LARGE+VARIABLE),
            'Сверьте изменения структуры справочников НСИ')
    content=raw(current)
    parts={k:current[k] for k in VARIABLE}
    for k in LARGE:parts[k]=_refs(base[k],current[k])
    delta={'format':PATCH,'base':digest(base),'sha256':sha(content),'size':len(content),'new':parts}
    require(restore(base,delta)==current,'Расхождение при восстановлении справочника')
    return delta
