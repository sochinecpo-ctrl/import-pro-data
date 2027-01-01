"""Independent reader for the prose of the reviewed ETT notes.

No value from here is written to rates. A new legal expression has to be
reviewed. In particular an unknown trigger is not an open-ended concession.
"""
import re
from collections import Counter
from .core import P, sha, require, decode, day, Refuse

PIN='5309c6f1b229271412ae27adadf525efa3b987fc6c0051e0f1f5a805e582a9fe'
BAD='Не удалось подтвердить текст примечания к ЕТТ. Сверьте документ и условия ставки.'
def evidence():
    path=P(__file__).with_name('term-evidence.json')
    require(path.is_file() and not path.is_symlink() and path.stat().st_size<14000,BAD)
    data=path.read_bytes()
    require(sha(data)==PIN,BAD)
    return decode(data)
FILES=evidence()

MONTHS='января февраля марта апреля мая июня июля августа сентября октября ноября декабря'.split()
DATE=r'(?:[0-9]{2}\.[0-9]{2}\.[0-9]{4}|[0-9]{1,2} (?:'+'|'.join(MONTHS)+r') [0-9]{4} г\.)'
DECISION=r'Решения (?:Совета|Коллегии) Евразийской экономической комиссии от ('+DATE+r') № ([0-9]{1,3})'
END=re.compile(r'\bпо ('+DATE+r') включительно\b')
START=re.compile(r'\bс (?:('+DATE+r')|даты вступления в силу '+DECISION+r')')
VALUE=re.compile(r'в размере ([0-9]+(?:,[0-9]+)?)((?: \(ноль\))?) *% от таможенной стоимости'
                 r'(?:((?:, но не менее| плюс)) ([0-9]+(?:,[0-9]+)?) евро за 1 (кг|шт))?')
EVENT=re.compile(r'квот|исчерп|до достижения|объ[её]м|продл(?:е|и)|лимит|при условии|при достижении|'
                 r'по достижении|не более|не позднее|до отмены|в пределах|количеств|приостанов|до решения|до исчерпания|'
                 r'за исключением|в зависимости|не ранее|до вступления|до принятия',re.I)

def iso(t):
    if '.' in t and ' ' not in t:return day('-'.join(t.split('.')[::-1]))
    number,month,year,_=t.split(' ')
    return day(f'{year}-{MONTHS.index(month)+1:02d}-{int(number):02d}')

def rate(m):
    number,zero,link,amount,unit=m.groups()
    require(not zero or number=='0',BAD)
    value=number.replace(',','.')+'%'
    if link:value+=link+' '+amount.replace(',','.')+' EUR за 1 '+unit
    return value

def linked_start(note,index,adopted,no,docs):
    matches=[]
    for key in note['docs'][1:]:
        require(key in FILES['acts'],BAD)
        num,issued,published,effective,path,pin=FILES['acts'][key]
        doc=docs.get(key,{})
        require(doc.get('sha256')==pin and doc.get('verification')=='file'
                and doc.get('url')=='https://docs.eaeunion.org/documents/'+path+'/'
                and doc.get('published')==published and doc.get('adopted')==issued,BAD)
        if (num,issued)==(no,iso(adopted)):matches.append((key,effective))
    require(len(matches)==1,BAD)
    key,effective=matches[0]
    if key=='act7529':
        # Note 79C, decision 96, p.2 point 3. The start cannot precede
        # decision 86, p.2. No date is inferred from a blank card field.
        require(index=='79' and set(note['docs'])=={'ett','act7529','act7618'}
                and FILES['acts']['act7618'][3]=='2023-09-10',BAD)
        effective=FILES['acts']['act7618'][3]
    return day(effective)

def compare(index,note,body,docs):
    """Read all starts, ends and values from the words before looking at fields."""
    t=' '.join(body.split())
    require(t and len(t)<2400 and not EVENT.search(t),BAD)
    if re.fullmatch(r'Примечание утратило силу в соответствии с Решением (?:Совета|Коллегии) '
                    r'Евразийской экономической комиссии (?:от )?'+DATE+r' № [0-9]+\.',t):
        require(note.get('type')=='repealed' and not note.get('periods'),BAD)
        return []
    require(t.startswith('Ставка ввозной таможенной пошлины в размере '),BAD)
    # A vocabulary list alone would miss e.g. a differently worded trigger.
    # Consume the entire sentence with the reviewed clause shapes.
    require('{' not in t and '}' not in t,BAD)
    shape=VALUE.sub('{V}',START.sub('{S}',END.sub('{E}',t)))
    require(re.fullmatch(r'Ставка ввозной таможенной пошлины \{V\},? применяется '
                         r'(?:\{S\} \{E\}(?:, \{V\} – \{S\} \{E\})?|'
                         r'(?:\{S\} \{E\}, \{S\} – \{V\} )?в отношении товаров, ввозимых в Российскую Федерацию)\.',
                         shape),BAD)
    values=[rate(m) for m in VALUE.finditer(t)]
    require(values and len(values)==t.count('%')==t.count('в размере') and
            sum('EUR' in v for v in values)==t.count('евро'),BAD)
    starts=[]; origins=[]
    for m in START.finditer(t):
        literal,adopted,no=m.groups()
        starts.append(iso(literal) if literal else linked_start(note,index,adopted,no,docs))
        origins.append('literal' if literal else 'decision')
    ends=[(iso(m[1]),'numeric' if ' ' not in m[1] else 'written') for m in END.finditer(t)]
    require(len(ends)==t.count('включительно')==len(re.findall(r'\bпо\b',t)) and
            t.count('даты вступления')==origins.count('decision'),BAD)
    kind=note.get('type')
    if not starts:
        require(kind=='ru' and not ends and len(values)==1 and not re.search(DATE,t)
                and t.endswith('в отношении товаров, ввозимых в Российскую Федерацию.'),BAD)
        starts=[None]
    else:
        require(len(starts)==len(values) and
                ((kind=='time' and len(ends)==len(starts)==1) or
                 (kind=='split' and len(starts)==2 and (len(ends)==2 or (len(ends)==1 and
                  t.endswith('в отношении товаров, ввозимых в Российскую Федерацию.'))))),BAD)
    expected=[[s,ends[i][0] if i<len(ends) else None,values[i]] for i,s in enumerate(starts)]
    require(note.get('periods')==expected and note.get('description')==t,BAD)
    return [(origins[i],form) for i,(_,form) in enumerate(ends)]

def verify(db,lines):
    """Bind the PDF text to the actual column references, not to a count."""
    require(lines and set(lines)==set(db['notes']),BAD)
    parsed={}
    for index,(body,page) in lines.items():
        note=db['notes'][index]
        require(note.get('page')==page,BAD)
        try:parsed[index]=compare(index,note,body,db['documents'])
        except (ValueError,IndexError,KeyError,TypeError) as exc:
            raise Refuse(BAD+' № '+index+'С') from exc
    result=Counter()
    seen=set();open_codes=set();open_notes=set()
    for code,item in db['items'].items():
        literal=[]
        for k in item['notes']:
            require(k in parsed and db['notes'][k]['type']!='repealed',BAD)
            periods=db['notes'][k]['periods']
            for s,e,v in periods:
                literal.append((k,s,e,v))
                if e is None:
                    open_codes.add(code);open_notes.add(k)
                    result['openFrom' if s else 'observed']+=1
            for start,end in parsed[k]:
                result['periods']+=1;result[start]+=1;result[end]+=1
                seen.add(code)
        require([(r.get('note'),r.get('start'),r.get('end'),r.get('value')) for r in item['rates'][1:]]
                ==literal,BAD+' '+code)
    result.update(notes=len(parsed),codes=len(seen),openCodes=len(open_codes),openNotes=len(open_notes))
    return dict(result)
