"""Compare full Russian EEC records to the verified monthly FTS inventory, with multiplicity.

The reference comes from an immutable public EEC edition only after its complete
sorted content matches the archived FTS workbook. The short card key is never
the basis for equality. This module cannot authorize a new rate or FTS release.
"""
from collections import Counter
import re
from .core import day, require, digest, ROOT, read, sha

BAD = 'Нельзя подтвердить сопоставление российского раздела ЕАЭС и строк архива ФТС'
MONTH = '2026-11'
COUNT = 3848
COLUMNS = {'edition','same','eecOnly','ftsOnly','affected','exampleCodes','month','pageSet','gaps','excluded'}
MAX_CODES = 12


def _rows(source,at):
    require(day(at)==source['days'][-1],BAD)
    cases = source['cases']
    texts = source['texts']
    rows = []
    used = set()
    for index in source['editions'][at]['records']:
        require(type(index)is int and 0<=index<len(cases),BAD)
        uid,code,_,country,pos,begin,end=cases[index]
        if country!='RU':continue
        require(uid not in used and type(pos)is int and 0<=pos<len(texts)
                and day(begin)<=at<=day(end) and re.fullmatch('[0-9]{10}',code), BAD)
        used.add(uid)
        description,reason=texts[pos]
        require(type(description)is str and len(description)>5 and type(reason)is str,BAD)
        rows.append((code,description,reason))
    return rows


def _linked(rows, book, links):
    """Check the label-to-file mapping as well as the digest of the full texts."""
    from .fts_links import check_index
    check_index(book,links)
    require(links['months'][0][0]==MONTH,BAD)
    expected=Counter((v[0],v[6],links['basis'][b])
                     for v,refs in zip(book['rows'],links['lines'])for m,_,b in refs if m==0)
    observed=Counter()
    labels={}
    for code,text,why in rows:
        full=text.casefold()
        key=(code,sha(full.encode())[:16])
        require(labels.setdefault(key,full)==full, BAD)
        observed[(*key,why)]+=1
    require(observed==expected and sum(observed.values())==COUNT, BAD)


def _delta(then,now):
    before,after=Counter(then),Counter(now)
    missing,more=before-after,after-before
    codes=sorted({v[0]for v in missing.keys()|more.keys()})
    return dict(same=sum((before&after).values()),eecOnly=sum(more.values()),
                ftsOnly=sum(missing.values()),affected=len(codes),exampleCodes=codes[:MAX_CODES])


def build(anchor, current, log, book, ref, comparison):
    from . import crosscheck as cross
    if comparison['month']!=MONTH:return None
    original=cross.russian_practice(anchor,anchor['days'][-1],book,ref)
    require(original['month']==MONTH and original['equal'] and original['rows']==COUNT,BAD)
    baseline=_rows(anchor,anchor['days'][-1])
    _linked(baseline,book,read(ROOT/'data/fts-lines.json.gz'))
    rows=_rows(current,log['day'])
    require(cross.rows_summary(rows)['fingerprint']==comparison['fingerprint'], BAD)
    result=dict(_delta(baseline,rows),edition=log['day'],month=MONTH,
                pageSet=log['layers']['practice']['content'],gaps=comparison['missingBasis'],
                excluded=comparison['held'])
    return check(result,log,comparison)


def check(item,log,comparison):
    # Used on the sparse runner. The full runner additionally reconstructs the two sets.
    require(type(item)is dict and set(item)==COLUMNS and type(comparison)is dict
            and item['month']==comparison['month']==MONTH and day(item['edition'])==log['day']
            and log['steps']['practice']['state']=='ok'
            and item['pageSet']==log['layers']['practice']['content']
            and re.fullmatch('[0-9a-f]{64}',item['pageSet']),BAD)
    require(all(type(item[k])is int and item[k]>=0 for k in ('same','eecOnly','ftsOnly','affected','gaps','excluded'))
            and item['same']+item['ftsOnly']==COUNT
            and item['same']+item['eecOnly']==comparison['rows']
            and item['gaps']==comparison['missingBasis'] and item['excluded']==comparison['held'],BAD)
    delta=item['eecOnly']+item['ftsOnly']
    codes=item['exampleCodes']
    require((item['affected']==0)==(delta==0) and item['affected']<=delta
            and type(codes)is list and len(codes)==min(item['affected'],MAX_CODES)
            and all(type(k)is str and re.fullmatch('[0-9]{10}',k)for k in codes)
            and codes==sorted(set(codes))
            and comparison['equal'] is (delta==0 and item['excluded']==0),BAD)
    return item


def describe(item):
    text=(f"Российский раздел ЕАЭС и архив ФТС за {item['month']}. Совпали по коду, полному описанию "
          f"и обоснованию {item['same']} строк. Только в ЕАЭС — {item['eecOnly']}, только в архиве — {item['ftsOnly']}. "
          f"Без обоснования в ЕАЭС — {item['gaps']}. Отложено записей — {item['excluded']}.")
    if item['exampleCodes']:
        text+=' Сверьте коды, в том числе '+', '.join(item['exampleCodes'])+'.'
    return text+' Это сравнение не подтверждает отсутствие более нового сборника ФТС.'
