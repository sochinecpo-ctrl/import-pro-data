"""Independent, fail-closed checks between download and publication."""
from __future__ import annotations
from .core import *
from .ledger import view, contrast
from .model import check_period
from . import tariff_notes
import collections,functools
from dataclasses import dataclass

@dataclass(frozen=True)
class Policy:
    low:int=10000
    high:int=18000
    threshold:int=5
    max_delta_pct:int=1
    test:bool=False
REAL=Policy()
TEST=Policy(1,18000,test=True)
D=decimal.Decimal
STAMP=re.compile(r'[a-f0-9]{64}')
NUM=r'(?:0|[1-9]\d*)(?:\.\d{1,8})?'
PCT=NUM+'%'
UNIT=r'(EUR|USD) за 1 (кг|л|см3, мл|м2|пар|т|1000 шт|шт)'
DUTY=re.compile(r'(?:'+PCT+r'(?: либо '+PCT+r')?(?:, но не менее | плюс ))?('+NUM+') '+UNIT+'|'+PCT,re.ASCII)
KINDS=('vat','higher-duty','trade-defense','fee','excise','marking','restriction','tech','recycling')
def blocked(decision):
    return decision['state'] in ('blocked','review','invalid')
def standard(s):
    return isinstance(s,str)and bool(s.strip())
@functools.lru_cache(maxsize=6000)
def _numbered(s):
    m=DUTY.fullmatch(s)
    require(m,'Неподдерживаемая запись ставки '+s[:70])
    values=tuple(D(n)for n in re.findall('('+NUM+')%',s))
    require(all(D(0)<=x<=D(100) for x in values),'Процент вне диапазона')
    factor=D(m[1])if m[1] else None
    if factor is not None:require(0<factor<=1000,'Ставка за единицу вне диапазона')
    return values, (factor,m[2],m[3],'плюс'in s,'не менее'in s)
def rate_value(s):
    require(isinstance(s,str)and 0<len(s)<125,'Отсутствует значение ставки')
    return _numbered(s)
def valid_instant(s):
    try:x=dt.datetime.fromisoformat(s)
    except (ValueError,TypeError)as exc:raise Refuse('Неизвестная дата получения')from exc
    require(x.tzinfo,'Нет часового пояса')
    return x.astimezone(MSK).date().isoformat()
def validate_docs(docs,asof):
    for k,d in docs.items():
        require(standard(d.get('title')),'Не назван документ '+k)
        official(d['url'])
        if d.get('evidence'):official(d['evidence'])
        for key in ('adopted','published','checkedOn'):
            if d.get(key):require(day(d[key])<=asof,'Сведения из будущего '+k)
        if d['verification']=='reference':continue
        require(d['verification']=='file' and STAMP.fullmatch(d.get('sha256') or ''),'Нет контрольной суммы '+k)
        require(valid_instant(d.get('receivedAt'))<=day(d.get('checkedOn')),'Проверка раньше получения '+k)
def nonrepeating(lst):
    return isinstance(lst,list) and len(lst)==len({text(x)for x in lst})
def fields(r,docs):
    require(isinstance(r.get('docs'),list)and r['docs'] and all(i in docs for i in r['docs']),'Утеряна ссылка на документ')
    require(isinstance(r['origin'],list) and r['origin'] and all(standard(v)for v in r['origin']),'Не определено происхождение')
    for k in ('start','end'):
        if r[k]is not None:day(r[k])
    require(not (r['start'] and r['end']and r['end']<r['start']),'Перепутаны даты действия')
    require(type(r['priority'])is int and 0<=r['priority']<=9,'Приоритет нормы')
def item_check(k,item,db,policy):
    code(k)
    require(standard(item.get('name')) and isinstance(item.get('rates'),list) and item['rates'],'Нет названия или ставки '+k)
    docs=db['documents'];rules=item['rates'];notes=item.get('notes',[])
    require(nonrepeating(notes)and all(j in db['notes']for j in notes),'Неизвестная сноска '+k)
    if not policy.test:
        tariff_notes.verify(k,item,db)
        require('gr'+k[:2]in docs and docs['gr'+k[:2]]['verification']=='file','Нет подтверждения группы '+k[:2])
        require(type(item.get('page'))is int and item['page']>0,'Страница ЕТТ '+k)
    count=0
    for i,r in enumerate(rules):
        require(r.get('kind')=='duty'and r['codes']==[k],'Ставка без своего кода '+k)
        fields(r,docs);rate_value(r.get('value'))
        require(r['scope']in ('explicit','observation'),'Неизвестный вид периода')
        if r['scope']=='explicit':require(r['start'],'Период без даты начала')
        else:require(r['start']==r['end']==None,'Утверждение срока без доказательств')
        if r['priority']==0:
            count+=1
            require(r['origin']==['*'] and r['scope']=='observation','База ЕТТ без общей колонки')
            if not policy.test:
                g='gr'+k[:2]
                if r['docs']!=[g]:
                    from .rulings import previous_proofs
                    tag=r['docs'][0]
                    evidence=previous_proofs(db).get(tag.removeprefix('duty'))
                    require(tag.startswith('duty')and evidence and r['docs']==[tag,g]and
                            any(l['code']==k and l['to']==r['value']and l['chapterHash']==docs[g]['sha256']for l in evidence['plan']['lines']),
                            'Не совпадает группа или документ-основание ЕТТ')
        if i and not policy.test:
            j=r.get('note')
            require(j in notes and [r['start'],r['end'],r['value']]in db['notes'][j]['periods'],'Не совпадает период сноски '+k)
        for t in rules[:i]:
            if t['priority']!=r['priority']:continue
            if '*'not in t['origin']+r['origin']and not set(t['origin']).intersection(r['origin']):continue
            require((t['end']or '9999')<(r['start']or '0000') or (r['end']or '9999')<(t['start']or '0000'),'Дубль или пересечение '+k)
    require(count==1,'Требуется одна базовая ставка '+k)
    if not policy.test:
        expected=sum(len(db['notes'][j].get('periods',[])) for j in notes)
        require(len(rules)==1+expected,'Пропущен период '+k)
def mask(s):
    if isinstance(s,list):
        require(len(s)==2 and code(s[0])<=code(s[1]),'Испорчен диапазон кодов')
    else:require(s=='*'or isinstance(s,str)and re.fullmatch('[0-9]{1,10}',s),'Неверная маска кода')
def validate_measures(db,policy):
    counter=collections.Counter()
    for k,r in db['measures'].items():
        fields(r,db['documents']);kind=r['kind'];v=r.get('value')
        require(kind in KINDS and r['scope']in ('conditional','reference'),'Неизвестная мера '+k)
        counter[kind]+=1
        require(r['codes']or r['scope']=='reference','Нет применимых кодов '+k)
        for lst in [r['codes'],r.get('exceptCodes',[])]:
            require(nonrepeating(lst),'Повтор маски '+k)
            for x in lst:mask(x)
        if kind in ('higher-duty','vat'):rate_value(v)
        elif kind=='fee':
            if isinstance(v,list):
                bound=0
                for idx,(cap,fee)in enumerate(v):
                    require((cap is None and idx==len(v)-1) or (idx<len(v)-1 and number(cap)>bound),'Пороги сбора')
                    require(0<number(fee)<=10**7,'Значение сбора');bound=cap
            else:require(0<number(v)<=10**7,'Значение сбора')
        elif kind=='trade-defense':
            if r['scope']=='conditional':
                require(isinstance(v,list)and v and all(0<=number(y)<=500 for y in v),'Ставки меры '+k)
            require(k==('archive-' if r['scope']=='reference' else '')+r.get('case','') and r.get('card'),'Нет ключа меры '+k)
        elif kind=='excise':
            if v is None:
                require(standard(r.get('hold')) and r['scope']=='reference' and not check_period(r,db['asOf']),'Нет акциза на расчётную дату')
            else:require(0<=number(v)<=10**7,'Акциз вне диапазона')
        elif kind in ('recycling','tech'):require(isinstance(v,dict)and v,'Неполное условие сбора')
        else:require(standard(v),'Отсутствует текст основания')
    if not policy.test:
        required={'trade-defense':46,'restriction':31,'vat':1,'higher-duty':1,'excise':1,'marking':1,'tech':1,'fee':2,'recycling':1}
        require(all(counter[k]>=v for k,v in required.items()),'Утрачен раздел или запись мер')
        locks=read(ROOT/'data/published-locks.json.gz')
        require(set(locks['ad'])<=set(db['measures']),'Отсутствует карточка архива защитных мер')
        require(counter['fee']==2,'Повторная шкала сбора')
def validate(db,policy=REAL):
    require(db.get('schema')==SCHEMA and db.get('destination')=='RU','Неверная схема или страна ввоза')
    when=day(db['asOf']);fx=db['fx']
    require(STAMP.fullmatch(db['edition']),'Неизвестная базовая редакция')
    require(fx['date']==when and shift(when,-15)<=day(fx['effective'])<=when,'Неверный день курса')
    for cur in ('USD','CNY','EUR'):require(0<number(fx[cur])<10**5,'Нет курса '+cur)
    require(isinstance(db['items'],dict)and policy.low<=len(db['items'])<=policy.high,'Число кодов вне доверенного диапазона')
    require(isinstance(db['sourceIndex']['alerts'],dict),'Нет заключения загрузчика')
    require(db['coverage']['amountDates']==([]if db['sourceIndex']['alerts']else[when]),'Охват дат не соответствует источникам')
    validate_docs(db['documents'],when);validate_measures(db,policy)
    if not policy.test:
        require(set(k[:2]for k in db['items'])=={f'{i:02}'for i in range(1,98)if i!=77},'Нет группы ЕТТ')
        require(len(db['notes'])>=134,'Потеряны примечания')
        c=db['classification'];seen=set()
        require(len(c['months'])==3 and len(c['rows'])>100,'Нет сборников ФТС')
        for row in c['rows']:
            k=code(row[0]);f=(k,row[6])
            require(len(row)==8 and f not in seen and row[2]in c['months']and standard(row[1]),'Повреждён индекс ФТС')
            seen.add(f)
        if 'locations'in c:
            from .fts_links import check_index
            check_index(c,c['locations'])
    for k,x in db['items'].items():item_check(k,x,db,policy)
    return True

def assess(db,previous=None,*,policy=REAL):
    validate(db,policy)
    tags=set();fails=[];samples=[];num=0
    def mark(tag,key):
        tags.add(tag)
        if len(samples)<30:samples.append([tag,key])
    if previous:
        require(previous['asOf']<=db['asOf'],'Выпуск в прошлое запрещён')
        require(previous['edition']==db['edition'],'Неизвестная платформа правил')
        removed=set(previous['items'])-set(db['items'])
        if len(removed)*100>len(previous['items'])*policy.max_delta_pct:mark('deletions>1%',len(removed))
        if set(previous['measures'])-set(db['measures']):fails.append('Пропущена мера из предыдущей редакции')
        if db['asOf']==previous['asOf'] and db!=previous:mark('same-day',db['asOf'])
        if not policy.test:
            if previous['measures']!=db['measures']:fails.append('Изменение структуры мер требует согласованной сборки расчётного модуля')
            if previous['notes']!=db['notes']:
                mark('footnote','ЕТТ');fails.append('Изменились сноски. Клиенту требуется новая проверенная редакция правил')
            from .rulings import previous_proofs,verify
            trusted=set()
            for uid,proof in previous_proofs(db).items():
                require(proof['plan']['id']==uid and verify(db,previous,proof['decision'],proof['plan'],proof['cardHash'],proof['indexHash'])==proof,'Не совпадает заключение для тарифа')
                trusted.update(l['code']for l in proof['plan']['lines'])
            # Compare the raw cell as well: a temporary zero can conceal a changed base.
            for k in previous['items'].keys()&db['items'].keys():
                old,new=previous['items'][k],db['items'][k]
                if old['rates'][0]['value']!=new['rates'][0]['value']and k not in trusted:
                    if len(fails)<50:fails.append('Изменение базы без проверенного решения и даты '+k)
                if old.get('notes')!=new.get('notes')or old.get('checks')!=new.get('checks'):
                    if len(fails)<50:fails.append('Изменены условия отдельной позиции '+k)
        for row in contrast(previous,db):
            num+=1;k=row['code'];kind=row['kind']
            if kind=='rate':
                a,sa=rate_value(row['before']);b,sb=rate_value(row['after'])
                if sa!=sb or len(a)!=len(b):mark('unit',k)
                elif any(abs(x-y)>policy.threshold for x,y in zip(a,b)):mark('rate>5',k)
                if not policy.test:
                    old,new=previous['items'][k],db['items'][k]
                    if old!=new and db['documents']['gr'+k[:2]]['sha256']==previous['documents']['gr'+k[:2]]['sha256'] and old.get('notes')==new.get('notes') and previous['notes']==db['notes']:
                        fails.append('Изменение ставки без нового официального файла '+k)
            elif kind in ('condition','code'):mark('scope',k)
            elif kind=='measure':mark('measure',k)
            elif kind=='fx'and abs(number(row['after'])/number(row['before'])-1)>D('.20'):mark('fx>20%',k)
        if not policy.test and db['asOf'][:4]!=previous['asOf'][:4]:fails.append('Переход года требует новой правовой сверки')
    for k,a in db['sourceIndex']['alerts'].items():
        mark('source',k)
        if len(fails)<50:fails.append(k+' · '+a['reason'][:145])
    if any(v.get('hold')for v in db['items'].values()):fails.append('Есть заблокированные позиции')
    state='blocked'if fails else 'review'if tags else 'unchanged'if previous==db else 'green'
    return {'state':state,'tags':sorted(tags),'failures':fails[:50],'examples':samples,'changes':num,
        'codes':len(db['items']),'date':db['asOf'],'thresholdPP':policy.threshold,'deletionPercent':policy.max_delta_pct}
