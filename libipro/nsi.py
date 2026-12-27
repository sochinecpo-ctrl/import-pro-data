"""Read the public EAEU indexes as dated reference material. No rate or declaration is inferred."""
from .core import P,ROOT,Refuse,require,sha,digest,read,day,raw
from collections import Counter, defaultdict
from datetime import datetime
import re,unicodedata,gzip
from urllib.parse import urlencode
import uuid
API='https://nsi.eaeunion.org/api/v1/dictionaries/'
SECTIONS=('2010','2009','2008','2011','2012','2002','2004','2005','2014','2016','2021','2022','2063')
ALL=('1999',)+SECTIONS
NESTED={'2010','2009','2008','2063'}
EXPECTED={'2002':18,'2004':12,'2005':7,'2008':415,'2009':332,'2010':251,'2011':12,'2012':10,'2014':17,'2016':26,'2021':249,'2022':169,'2063':27}
SIZE=500
LANG={'RU':'РОССИЯ','KZ':'КАЗАХСТАН','KG':'КЫРГЫЗСТАН','AM':'АРМЕНИЯ','BY':'БЕЛАРУСЬ'}
def endpoint(n,at,method='elements',offset=0):
    require(n in ALL and method in ('elements','groups','scheme','update'),'Недопустимый справочник')
    day(at)
    require(method!='groups'or n in NESTED,'Нет разделов')
    require(type(offset)is int and 0<=offset<=100_000 and offset%SIZE==0,'Позиция в источнике')
    target=API+n+'/'+method
    if method=='update':return target
    if method=='scheme':return target+'?dateActual='+at
    return target+'?'+urlencode({'offset':offset,'limit':SIZE,'dateActual':at})
def clean(s,optional=False):
    if optional and s is None:return ''
    require(isinstance(s,str)and len(s)<=10_000 and not re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f]',s),'Изменился формат текста НСИ')
    v=' '.join(unicodedata.normalize("NFC",s.replace('\u200b','')).split())
    require(v or optional,'Пустой текст в справочнике')
    return v
def check_id(k):
    try:
        require(str(uuid.UUID(k))==k,'Идентификатор записи НСИ')
        return k
    except (ValueError,TypeError,AttributeError)as e:raise Refuse('Идентификатор записи НСИ')from e
def checked_page(data,n,at,o,method):
    require(isinstance(data,dict)and data.get('pagination')==dict(offset=o,limit=SIZE)and data.get('dictionaryCode')==n,'Сдвиг страницы или подмена справочника')
    records=data.get('elements')
    require(isinstance(records,list)and len(records)<=SIZE and (o or records),'Нет записей или изменилась длина страницы')
    for el in records:
        check_id(el['id'])
        require(isinstance(el['data'],dict)and el['data'],'Нет полей в записи')
        for k in ('dateTimeFrom','dateTimeTo','dateTimeUpdated'):
            v=el[k];require(re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?Z',v),'Изменился формат даты')
            datetime.fromisoformat(v[:-1]+'+00:00')
        require(el['dateTimeFrom'][:10]<=at<=el['dateTimeTo'][:10],'Запись вне запрошенной даты НСИ')
    require(len({x["id"]for x in records})==len(records),'Повтор идентификатора на странице')
    return records
def load_file(root,at,n,method,offset,meta):
    base=P(root)/at/n
    target=endpoint(n,at,method,offset)
    f=base/('groups.json'if method=='groups'else str(offset)+'.json')
    receipt=read(str(f)+'.log')
    data=f.read_bytes()
    require(receipt['source']==target and receipt['size']==len(data)and receipt['sha']==sha(data),'Не совпадает источник НСИ '+n)
    ts=datetime.fromisoformat(receipt['at'].replace('Z','+00:00'))
    require(ts.utcoffset()is not None,'Дата получения без часового пояса')
    meta.append([n,at,method,offset,receipt['sha'],receipt['at']])
    return checked_page(read(f),n,at,offset,method)
def blocks(root,at,n,meta,method='elements'):
    rows=[];receipts=[]
    for o in range(0,100001,SIZE):
        page=load_file(root,at,n,method,o,receipts)
        rows.extend(page)
        if len(page)<SIZE:break
        require(method=='elements','Слишком много групп, нужно проверить разбиение')
    require(len(page)<SIZE and len(rows)==len({r['id']for r in rows}),'Сборник не завершён или есть повторы между страницами')
    if method=='elements':
        ticket=read(P(root)/at/n/'evidence.json')
        require(ticket['asof']==at and ticket['table']==n and ticket['rows']==ticket['distinct']==len(rows),'Неполная выгрузка '+n)
        require(len(ticket['urls'])==len(receipts)and all(a['sha']==b[4]and a['source']==endpoint(n,at,method,b[3])for a,b in zip(ticket['urls'],receipts)),'Пропуск в журнале страниц')
    meta.extend(receipts)
    return rows
def reference(obj,kind):
    if isinstance(obj,list):
        require(len(obj)==1,'Связь с несколькими разделами требует проверки')
        obj=obj[0]
    require(isinstance(obj,dict)and obj.get('type')==kind,'Проверьте тип раздела '+kind)
    return check_id(obj.get('id')),clean(obj.get('name'))
def countries(rows):
    a={t['id']:(clean(t['data']['Code']),clean(t['data']['Name']))for t in rows}
    require(len(a)==len({r[0]for r in a.values()}) and all(re.fullmatch('[A-Z]{2}',r[0])for r in a.values()),'Неверный код территории')
    require(all((k,v)in a.values()for k,v in LANG.items()),'Нет стран ЕАЭС')
    return a
def place(o,book):
    i,name=reference(o,'2021')
    require(i in book and book[i][1]==name,'Изменилось наименование страны НСИ')
    return book[i][0]
def group_chain(row,n,index,areas):
    node=row;seen=set();regions=set();refs=[]
    while node.get('parentId'):
        up=check_id(node['parentId'])
        require(up in index and up not in seen and len(seen)<10,'Раздел НСИ отсутствует или ссылка идёт по кругу')
        i,name=reference(node["data"].get("ParentCode" if seen else "ElementCode"),n+'_1')
        seen.add(up)
        node=index[up]
        contents=node['data']
        require(i==up and name==contents["Code"],'Ссылка не совпадает с разделом '+n)
        refs.append([name,clean(contents['Name'])])
        if contents.get('CountryCode'):regions.add(place(contents.get('CountryCode'),areas))
    require((n in NESTED)==bool(seen)and len(regions)<=1 and regions.issubset(LANG),'Неопределённая область применения')
    region=sorted(regions)
    if n=='2063':
        region=sorted(row['data']['Typeuse'])
        require(region and len(set(region))==len(region)and set(region).issubset(LANG),'Проверьте страны для разрешения')
    return list(reversed(refs)),region
def glossary(n,rows,groups,areas):
    nodes={r['id']:r for r in groups}; out=[]
    for x in rows:
        t=x['data'];key=clean(t['Code']);name=clean(t['Name'])
        require(0<len(key)<=8 and re.fullmatch('[0-9A-ZА-ЯЁа-яе./-]+',key) and key==t['Code'],'Непривычный код '+n+' '+repr(key))
        if n in ('2010','2009','2016','2022'):
            length={'2010':4,'2009':5,'2016':3,'2022':3}[n]
            if n=='2010' and 'Х' in key:
                require(re.fullmatch('(?:[0-9]{2}Х[0-9]|ХХХ[1-3])',key),'Неизвестный шаблон кода платежа')
            else:require(re.fullmatch('[0-9]{'+str(length)+'}',key),'Не хватает цифр в '+n)
        trail,region=group_chain(x,n,nodes,areas)
        other={'2016':'ShortName','2014':'Region','2022':'LiteralCode'}.get(n)
        clean_label=clean(t[other])if other else ''
        out.append([key,name,clean_label,trail,region,x['id'],x['dateTimeFrom'][:10],x['dateTimeTo'][:10]])
    require(len({r[0]for r in out})==len(out)or n in ('2010','2008'),'Неожиданный повтор кода')
    return sorted(out,key=lambda r:('RU'not in r[4]and bool(r[4]),r[0],r[3],r[5]))
def dictionary(root,at,receipts):
    mirror={n:blocks(root,at,n,receipts) for n in SECTIONS}
    groups={n:blocks(root,at,n,receipts,'groups')for n in sorted(NESTED)}
    areas=countries(mirror['2021'])
    return {n:glossary(n,mirror[n],groups.get(n,[]),areas)for n in SECTIONS},areas
def assemble(root,days,codes,aliases,*,base=None):
    require(isinstance(days,list)and days==sorted(set(days))and len(days)==2,'Сверьте даты снимков')
    articles={};versions={};receipts=[];section=None;stat={}
    corpus={};textPool=[]
    if base is not None:
        # Keep the original day byte-for-byte as an independent anchor. A new
        # download must never rewrite an earlier observation, even if the portal does.
        from copy import deepcopy
        a=days[0]
        require(base['version']==1 and base['days'][0]==a and a<day(days[1]),'Не совпадает опорная дата практики')
        section=base['tables']
        receipts=[list(x)for x in base['proof']if x[1]==a]
        versions[a]=deepcopy(base['editions'][a]);stat[a]=deepcopy(base['scope'][a])
        rows=[base['cases'][x]for x in versions[a]['records']]
        versions[a]['records']=[x[0]for x in rows]
        last=max(x[4]for x in rows)
        require(set(x[4]for x in rows)==set(range(last+1)),'Пропуск описаний в опорном снимке')
        textPool=list(base['texts'][:last+1])
        corpus={tuple(pair):i for i,pair in enumerate(textPool)}
        articles={x[0]:x[1:]for x in rows}
        require(len(articles)==stat[a]['records'] and len(corpus)==len(textPool),'Повтор в опорном снимке')
    for at in (days if base is None else days[1:]):
        lookup,nations=dictionary(root,at,receipts)
        if section:require(section==lookup,'Для этих дат различаются справочники. Нужна отдельная редакция.')
        else:section=lookup
        ok=[];held=[];bytext=defaultdict(set);count=Counter();grounds=0
        for row in blocks(root,at,'1999',receipts):
            i=row['id'];d=row['data']
            src=d['CodeTNVED'];k=re.sub(r'\s','',src)
            require(re.fullmatch(r'[0-9]{1,14}',k) and len(src)<32,'Непонятная запись кода. Разбор остановлен')
            who=place(d['Country'],nations);require(who in LANG,'Нет участника ЕАЭС')
            if not re.fullmatch(r'[0-9]{10}',k)or k not in codes:
                held.append([i,src,who,'length'if len(k)!=10 else 'missing'])
                continue
            desc=clean(d.get('Description'));why=clean(d.get('Justification'),True);pair=(desc,why)
            require(not re.search(r'[\w.-]+@[\w.-]+\.[a-zA-Z]{2,}|https?://',desc+why),'Адрес в описании. Требуется просмотр.')
            if pair not in corpus:corpus[pair]=len(textPool);textPool.append(list(pair))
            rec=[k,src,who,corpus[pair],row['dateTimeFrom'][:10],row['dateTimeTo'][:10]]
            if i in articles:require(articles[i]==rec,'Строка изменилась при неизменном ID')
            articles[i]=rec
            ok.append(i);count[who]+=1
            bytext[desc.casefold()].add(k)
            if not why:grounds+=1
        require(ok and set(count)==set(LANG),'В сборнике нет части стран')
        ok.sort(key=lambda i:(articles[i][0],articles[i][2]!='RU',articles[i][2],i))
        conflict={articles[i][3]:sorted(bytext[textPool[articles[i][3]][0].casefold()]) for i in ok if len(bytext[textPool[articles[i][3]][0].casefold()])>1}
        stat[at]={'scope':dict(count),'records':len(ok),'held':len(held),'without':grounds,'count':len({articles[i][0]for i in ok}),'conflicts':len({z for v in conflict.values()for z in v})}
        versions[at]={'records':ok,'quarantine':sorted(held),'conflicts':{str(k):v for k,v in conflict.items()}}
    # Use integer positions only inside this self-contained resource. The exposed identifier is always NSI's ID.
    ids=sorted(articles);idx={v:i for i,v in enumerate(ids)}
    for v in versions.values():v['records']=[idx[i]for i in v['records']]
    m=checked_aliases(aliases,section)
    return {'version':1,'days':days,'scope':stat,'editions':versions,'cases':[[k]+articles[k]for k in ids],'texts':textPool,
           'tables':section,'aliases':m,'proof':receipts}
def checked_aliases(aliases,section):
    en={t[0]:t[1]for t in section['2021']}
    require(len({a[0]for a in aliases})==len(aliases)==len({a[1]for a in aliases}),'Дубли в названиях')
    require(all(en.get(a[0])==a[2] and a[1] for a in aliases),'Имена стран не совпали')
    return [a[:2]for a in aliases]

