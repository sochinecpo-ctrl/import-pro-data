"""Read the EEC list and link it to authentic decision cards.

This is a catalogue of references, not a classification engine. In particular
a heading is never silently converted into a ten-digit code or a duty rate.
"""
from __future__ import annotations
import re, copy, collections, datetime as dt
from .core import ROOT,P,require,Refuse,read,sha,digest,day,raw,official,checksum
from .sources import dom,iso

TABLE='https://eec.eaeunion.org/comission/department/dep_tamoj_zak/klassifikatsiya-tovarov-v-sootvetstvii-s-tn-ved-eaes/resheniya-o-klassifikatsii-tovarov.php'
DOC='https://docs.eaeunion.org/'
FILE=ROOT/'data/commission272.json.gz'
PIN='facb4e070f6058ccda7e3581d8ac5e04425e2cb4d9918d9d2a48c65ffc82046b'
MONTHS='января февраля марта апреля мая июня июля августа сентября октября ноября декабря'.split()
CARD=r'https://docs\.eaeunion\.org/documents/[1-9]\d*/[1-9]\d*/'
LINK=r'https://docs\.eaeunion\.org/upload/[^?#\s]+\.(?:pdf|htm|html)'
REFS={('2011-12-09','859'),('2014-12-02','215')}

def plain(v):
    require(isinstance(v,str)and len(v)<12000,'Поле перечня ЕЭК')
    return ' '.join(v.replace('\u200b','').split())
def parts(node):
    """A break between two headings is meaningful even without spaces."""
    x=copy.deepcopy(node)
    for n in x.xpath('.//br'):
        n.tail='\n||\n'+(n.tail or '')
    return [s for z in x.text_content().split('||')if (s:=plain(z))]
def citation(t):
    nums=re.findall(r'№\s*(\d+)',t)
    a=re.findall(r'\b(\d\d\.\d\d\.\d{4})\b',t)
    b=re.findall(r'\b(\d{1,2}) ([а-я]+) (\d{4})\b',t)
    require(len(nums)==1 and len(a)+len(b)==1,'Сверьте реквизиты изменения · '+t[:80])
    if a:return iso(a[0]),nums[0]
    d,m,y=b[0]
    require(m in MONTHS,'Месяц в ссылке Комиссии')
    return day(f'{y}-{MONTHS.index(m)+1:02d}-{int(d):02d}'),nums[0]
def extract(body: bytes):
    """Preserve list order, line breaks, old code spellings and cancelled entries."""
    require(isinstance(body,bytes)and 15000<=len(body)<=1_500_000,'Размер перечня ЕЭК')
    tree=dom(body)
    tabs=[x for x in tree.xpath('//table') if len(x.xpath('.//tr'))>=200]
    require(len(tabs)==1,'Не распознана таблица решений Комиссии')
    lines=tabs[0].xpath('.//tr')
    head=plain(lines[0].text_content())
    require('ТН ВЭД'in head and 'ешен' in head,'Не распознан заголовок перечня Комиссии')
    result=[];keys=set()
    for i,x in enumerate(lines[1:],1):
        cs=x.xpath('./td|./th')
        require(len(cs)==4 and re.fullmatch(str(i)+r'\.?',plain(cs[0].text_content())),'Пропуск или повтор в перечне решений')
        prefixes=[v.replace(' ','') for v in parts(cs[1])]
        require(len(prefixes)<=20 and all(re.fullmatch(r'(?:[0-9]{4}|[0-9]{6}|[0-9]{9}|[0-9]{10})',s)for s in prefixes),'Проверьте код в строке '+str(i))
        m=re.fullmatch(r'№\s*(\d+)\s+(\d\d\.\d\d\.\d{4})',plain(cs[2].text_content()))
        require(m,'Неверный номер акта · '+str(i))
        n,a=m.groups();k=(iso(a),n)
        require(k not in keys,'Повтор акта · '+str(i));keys.add(k)
        targets=set(cs[2].xpath('.//a/@href'))
        require(len(targets)==1,'Проверьте ссылку · '+str(i))
        original=targets.pop()
        require(re.fullmatch(CARD,original)or re.fullmatch(r'https?://docs\.eaeunion\.org/docs/ru-ru/\d+/(?:clcd|err)_\d+(?:_\d+)?',original)
            or re.fullmatch(r'http://www\.eurasiancommission\.org/ru/Lists/EECDocs/\d+\.pdf',original),'Изменился формат ссылки · '+str(i))
        label='\n'.join(parts(cs[3]));require(1<=len(label)<=1800,'Название в перечне решений')
        if not prefixes:
            require(re.match('О (?:внесении|признании)',label),'Пропущен код либо требуется разбор редакции · '+str(i))
        relations=[];note=''
        for link in cs[3].xpath('.//a[@href]'):
            title=plain(link.text_content())
            if not title:
                require(link.get('href')==original,'Неизвестная ссылка без названия')
                continue
            if (i,k,title)==(9,('2011-08-16','750'),'Решением Коллегии Евразийской экономической комиссии от 05.05.20015 № 40'):
                note='В строке перечня у изменения № 40 указан год «20015». Эту ссылку нельзя использовать для выбора редакции. Уточните дату по первоисточнику.'
                continue
            rel=citation(title)
            require(rel!=k and rel not in relations,'Повтор отсылки в таблице · '+str(i))
            relations.append(rel)
        result.append(dict(id=i,number=n,adopted=k[0],prefixes=prefixes,caption=label,relations=relations,
            cancelled='отменено' in label.casefold(),note=note,listed=original if original.startswith(DOC+'documents/')else ''))
    key_to_id={(v['adopted'],v['number']):v['id']for v in result}
    extras=sorted({r for v in result for r in v['relations']}-keys)
    for a,n in extras:
        i=len(result)+1
        key_to_id[(a,n)]=i
        result.append(dict(id=i,number=n,adopted=a,prefixes=[],caption='',relations=[],cancelled=False,note='',listed='',extra=True))
    for el in result:
        el['relations']=[key_to_id[x]for x in el['relations']]
    return result
def crosswalk(acts,items):
    """All prefix relationships are only pointers to the text of the act."""
    roots=collections.defaultdict(list)
    for a in acts:
        for p in set(a['prefixes']):
            roots[p].append(a['id'])
    hits={};seen=set()
    for k in sorted(items):
        require(re.fullmatch(r'\d{10}',k),'Нужен десятизначный код из тарифа')
        r=[k[:size]for size in (10,9,6,4) if k[:size] in roots]
        seen.update(r)
        if r:
            hits[k]=list(dict.fromkeys(i for p in r for i in roots[p]))
    return hits,sorted(roots.keys()-seen)


def facts(key,result,edition):
    """Match by record ID and number, not by a coincidental numeral alone."""
    require(isinstance(key,int)and 1<=key<=len(result['list']),'Нет записи Комиссии')
    a=result['list'][key-1]
    require(a['id']==key and re.fullmatch(r'[1-9]\d*',a['number'])and re.fullmatch(CARD,official(a['url'])),'Ошибка связи с карточкой Комиссии')
    require(a.get('listed')in ('',a['url']),'Подмена прямой ссылки перечня')
    require(re.fullmatch(r'[0-9a-f]{64}',a['sha']) and len(a['subject'])<3500 and len(a['condition'])<=3500 and
       re.search('классификац|внесении изменен|признании утратившими|номенклатур',a['subject'],re.I),'Проверьте реквизиты решения')
    require(day(a['date'])<=day(a['published'])<=day(edition)and day(a['adopted'])<=day(a['published']),'Проверьте дату решения Комиссии')
    conflict=(a['adopted']!=a['date'])
    if conflict:
        require((key,a['number'],a['adopted'],a['date'],a['url'])==(202,'130','2022-09-13','2022-09-20',DOC+'documents/399/6931/'),'Сверьте разночтение в источниках Комиссии')
    require(bool(a['dateIssue'])==conflict and type(a['cancelled'])is bool and a['cancelled']==('отменено'in a['caption'].casefold()),'Скрытие оговорки к решению')
    if a['start']:day(a['start'])
    if a['end']:day(a['end'])
    require(not(a['start']and a['end'])or a['start']<=a['end'],'Неверный период')
    require(a['documents']and len(a['documents'])<=24 and len({f['url']for f in a['documents']})==len(a['documents']),'Файлы Комиссии')
    for f in a['documents']:
        require(re.fullmatch(LINK,official(f['url']),re.I)and re.fullmatch(r'[a-f0-9]{64}',f['sha'])and 900<int(f['size'])<=50_000_000,'Первоисточник Комиссии')
        if f['url'].lower().endswith('.pdf'):
            require('text'not in f,'Неожиданный текст рядом с PDF')
        else:
            require(type(f.get('text'))is str and 350<=len(f['text'])<=55000 and not re.search(r'[\0-\x09\x0b-\x1f\ufffd]',f['text']),'Не проверен текст решения Комиссии')
    require(type(a['shortProof'])is bool and (not a['shortProof']or(a['number'],a['date'],a['url'])==('106','2026-08-18',DOC+'documents/463/10885/')),'Сверьте номер решения в кратком наименовании')
    require(type(a['formats'])is list and a['formats']==sorted(set(a['formats'])) and set(a['formats'])<={'DOC','DOCX','ZIP'},'Проверьте форматы ссылок')
    require(isinstance(a['prefixes'],list)and all(re.fullmatch(r'(?:\d{4}|\d{6}|\d{9}|\d{10})',p)for p in a['prefixes']),'Коды перечня Комиссии')
    require(len(a['relations'])==len(set(a['relations']))and all(type(i)is int and i!=key and 0<i<=len(result['list'])for i in a['relations']),'Отсылки к решениям Комиссии')
    return a
def validate(db,items,at):
    require(db['version']==1 and db['source']==TABLE and db['tariffAt']==day(at) and day(db['checked'])>=at and
            re.fullmatch(r'[0-9a-f]{64}',db['tableSha']),'Неверная версия перечня ЕЭК')
    n=db['n']
    acts=db['list']
    require(type(n)is int and n>=230 and n<=len(acts)<=n+64,'Неполный список актов')
    require(len({a['url']for a in acts})==len(acts)==len({(a['number'],a['date'])for a in acts}),'Повтор карточки решения')
    for i in range(1,len(acts)+1):
        a=facts(i,db,db['checked'])
        require((i>n)==(a.get('extra')is True) and (bool(a['caption'])or i>n),'Пропуск в основной таблице')
        if i>n:require((a['adopted'],a['number']) in REFS and not a['prefixes'],'Лишняя справка в перечне')
    hits,missing=crosswalk(acts,items)
    require(missing==db['orphan'] and sum(map(len,hits.values()))==db['pairs'] and len(hits)==db['matches']and digest(hits)==db['keysSha'],'Не совпадает связь между перечнем и тарифом')
    return hits
def load_index(db,path=FILE):
    a=read(path)
    require(digest(a)==PIN,'Перечень Комиссии повреждён или изменился. Повторите сверку до сборки.')
    validate(a,db['items'],db['asOf'])
    return a
def status(a,at):
    """These are negative checks only. An absence of alerts is never approval."""
    day(at)
    if a['dateIssue']:return 'conflict'
    if a['cancelled']:return 'cancelled'
    if a['published']>at:return 'later'
    if a['end']and at>a['end']:return 'ended'
    if not a['start']:return 'unknown'
    if a['start']>at:return 'future'
    if a['end']and at==a['end']:return 'last'
    return 'check'


def details(url,body):
    """Deduplicate identical anchors for Russian files before strict card parsing.

    A second identical anchor is not a second decision. Only PDF / passive HTML
    texts are indexed as local originals. Other formats are signposted on the official page.
    """
    from .sources import label
    from .remedies import KEYS
    import urllib.parse
    seen=set();twice=[];other=set()
    page=dom(body)
    for a in page.xpath('//a[@href]'):
        if label(a)!='Рус':continue
        u=urllib.parse.urljoin(url,a.attrib['href'])
        p=urllib.parse.urlsplit(u)
        if not p.path.startswith('/upload/'):continue
        require(official(u).startswith(DOC+'upload/')and not p.query,'Внешнее вложение Комиссии')
        if u in seen:
            twice.append(u)
            del a.attrib['href']
            continue
        seen.add(u)
        if not re.fullmatch(LINK,u,re.I):
            require(u.lower().endswith(('.zip','.docx','.doc')),'Проверьте дополнительное вложение')
            other.add(u.rsplit('.',1)[-1].upper())
    require(re.fullmatch(CARD,official(url)),'Сверьте адрес карточки решения')
    data={}
    for n in page.xpath('//div[contains(concat(" ",normalize-space(@class)," ")," _title ")]'):
        name=label(n)
        if name not in KEYS:continue
        field=KEYS[name]
        text=label(n.getparent())
        require(field not in data and text.startswith(name),'Повтор или ошибка реквизита ЕЭК · '+name)
        value=text[len(name):].strip()
        require(0<len(value)<=3500,'Пустой реквизит Комиссии')
        if field in ('adopted','published','start','end'):value=iso(value)
        data[field]=value
    if 'number'not in data and url==DOC+'documents/463/10885/' and data.get('short')=='Решение Коллегии ЕЭК № 106' and data.get('adopted')=='2026-08-18' and 'предколоночного' in data.get('subject',''):
        data['number']=data['short'].rsplit(' ',1)[-1];data['numberSource']='short'
    require({'kind','short','number','subject','adopted','published'}<=set(data),'Нет реквизитов акта на карточке ЕЭК')
    require(day(data['adopted'])<=day(data['published']) and re.search(r'№\s*'+re.escape(data['number'])+r'(?!\d)',data['short']),'Сверьте номер и дату акта')
    docs=sorted(u for u in seen if re.fullmatch(LINK,u,re.I))
    require(docs,'В карточке нет русского текста решения')
    require('решени' in data['kind'].casefold()and re.search(r'^Решени[ея](?:\s|№)',data['short'],re.I),'Вид документа не подтверждён')
    return data,docs,sorted(other),len(twice)


def passive(body):
    """Text-only accessibility copy of old decisions. No original markup is executed."""
    from .sources import label
    root=dom(body)
    t=root.xpath('//body')
    require(len(t)==1 and not t[0].xpath('.//script | .//style | .//form | .//iframe | .//img | .//object | .//embed'),'Нужна ручная проверка представления')
    v=t[0]
    baseline=label(v)
    for n in v.xpath('.//p|.//br|.//tr|.//li|.//div'):
        n.tail='\n||\n'+(n.tail or '')
    lines=[x for s in label(v).split('||')if (x:=plain(s))]
    require(''.join(''.join(lines).split())==''.join(baseline.split())and 350<=len(baseline)<=55000,'Потерян текст при разборе решения')
    return '\n'.join(lines)

LIB_FILE=ROOT/'data/papers272.json.gz'
LIB_PIN='6aa55411b2efcff696c495ff46b23f4bff9bac2c6e484457fbd8f3755c8464f6'
def library(catalogue,path=LIB_FILE):
    data=read(path)
    require(digest(data)==LIB_PIN,'Изменилось описание библиотеки решений Комиссии')
    return verify_library(data,catalogue)
def verify_library(data,catalogue):
    require(type(data)is list and 200<=len(data)<=720,'Размер списка PDF Комиссии')
    taken=set();urls={}
    for i,(name,h,n,pages,links,kind,tag) in enumerate(data,1):
        require(name==f'eec-acts/{i:03}.pdf'and kind=='commission'and tag==str(i),'Сбой нумерации PDF Комиссии')
        require(h not in taken and re.fullmatch('[a-f0-9]{64}',h)and type(n)is int and type(pages)is int and 0<pages<2001,'Недопустимая запись PDF Комиссии')
        require(type(links)is list and links and links==sorted(set(links)),'Повторы адресов Комиссии')
        for u in links:
            require(u not in urls and u.lower().endswith('.pdf')and re.fullmatch(LINK,official(u),re.I),'Подмена PDF Комиссии')
            urls[u]=(n,h)
        taken.add(h)
    expected={f['url']:(f['size'],f['sha'])for a in catalogue['list']for f in a['documents']if f['url'].lower().endswith('.pdf')}
    require(urls==expected,'Сводка и библиотека Комиссии расходятся')
    existing=read(ROOT/'data/benefits271.json.gz')+read(ROOT/'data/library271.json.gz')+read(ROOT/'data/calendar272.json.gz')['files']
    # Three attachments of Decision 859 already occur under trade remedies.
    # Both archives must be independently usable. Require the exact same bytes,
    # URL, length and page count. Browsers de-duplicate by digest after reading.
    shared={x[1]:x for x in existing if x[1]in taken or (set(x[4]) & urls.keys())}
    active={x[1]:x for x in data}
    require({x[0]for x in shared.values()}=={'origin/AD/remedy9248-'+str(n)+'.pdf'for n in (1,2,3)},'Изменился состав общих PDF')
    require(all(x[1:5]==active.get(h,[])[1:5]for h,x in shared.items()),'Описание общего документа расходится')
    return data
