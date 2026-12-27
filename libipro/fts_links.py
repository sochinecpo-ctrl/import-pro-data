"""Every source occurrence behind a compact FTS example. No tariff inference."""
from __future__ import annotations
import collections
import re
from .core import require, sha, digest

MONTH=re.compile(r'20[0-9]{2}-(?:0[1-9]|1[012])')
STAMP=re.compile(r'[0-9a-f]{64}')

def check_index(book, idx):
    """Validate source identity, primary references, completeness and per-month counts."""
    require(isinstance(idx,dict) and set(idx)=={'format','months','basis','lines','binding'} and idx['format']=='fts-lines/1','Неизвестная форма указателя ФТС')
    months=idx['months']
    require(isinstance(months,list) and len(months)==len(book['sources'])==len(book['months'])==3,'Неполный список выпусков ФТС')
    require(months==[[m,book['sources'][m]['sha']] for m in sorted(book['months'],reverse=True)]
            and all(MONTH.fullmatch(m)and STAMP.fullmatch(h) for m,h in months),'Не те файлы ФТС')
    texts=idx['basis']
    require(isinstance(texts,list) and 1<=len(texts)<=5000 and texts[0]=='' and
            all(isinstance(s,str) and len(s)<=1000 and s==' '.join(s.split()) and
                not re.search(r'[\x00-\x1f<>@]|^[-=+]|://',s) for s in texts)
            and len(set(texts))==len(texts),'Обоснование ФТС требует проверки')
    lines=idx['lines']
    require(isinstance(lines,list) and len(lines)==len(book['rows']) and len(lines)>0,'Не хватает описаний ФТС')
    used=set()
    grouped=[set() for m in months]
    missing=collections.Counter()
    applied=set()
    for row,refs in zip(book['rows'],lines):
        require(isinstance(refs,list) and 0<len(refs)<=300000,'Пропуск ссылок на сборник ФТС')
        last=(-1,0)
        for n,ref in enumerate(refs):
            require(isinstance(ref,list) and len(ref)==3 and all(type(i)is int for i in ref),'Формат ссылки на строку ФТС')
            a,b,c=ref
            require(0<=a<len(months) and 2<=b<=100001 and 0<=c<len(texts) and (a,b)>last
                    and (a,b)not in used,'Неверная, повторная или неупорядоченная строка ФТС')
            if n==0:
                require(months[a][0]==row[2] and b==row[3] and row[4]=='RU' and bool(c)==row[5],
                        'Карточка не соответствует первой строке ФТС')
            last=(a,b);used.add(last);grouped[a].add(row[0]);applied.add(c)
            missing[a]+=int(c==0)
    require(applied-{0}==set(range(1,len(texts))),'В указателе есть лишние обоснования')
    sizes=collections.Counter(x for x,_ in used)
    for i,(k,_) in enumerate(months):
        s=book['months'][k]
        require(s['rows']==sizes[i] and s['codes']==len(grouped[i]) and s['missingBasis']==missing[i],
                'Не совпали число строк, коды или пропуски в сборнике ФТС')
    require(idx['binding']==digest([book['rows'],months,texts,lines]),'Нарушена связь с краткими описаниями ФТС')

def locations(corpus, book):
    months=[[k,book['sources'][k]['sha']]for k in sorted(corpus,reverse=True)]
    terms={'':0};lines=collections.defaultdict(list);seen={}
    for i,(m,_) in enumerate(months):
        for k,full,country,why,number in corpus[m]:
            require(country=='RU','Страна решения ФТС требует проверки')
            full=full.casefold()
            key=k,sha(full.encode('utf8'))[:16]
            require(seen.setdefault(key,full)==full,'Неоднозначное описание ФТС')
            lines[key].append([i,number,terms.setdefault(why or '',len(terms))])
    ordered=[]
    for row in book['rows']:
        key=(row[0],row[6])
        require(key in lines,'Отсутствует соответствие описанию ФТС')
        ordered.append(lines.pop(key))
    require(not lines,'Потеря исходных строк ФТС')
    texts=list(terms)
    idx={'format':'fts-lines/1','months':months,'basis':texts,'lines':ordered,'binding':digest([book['rows'],months,texts,ordered])}
    check_index(book,idx)
    return idx

