"""Read official public sources only. All untrusted documents are data, never executed."""
from __future__ import annotations
from .core import *
from .federal import national_window
from .tariff import absolute, clean, page_text
from lxml import html
import xml.etree.ElementTree as ET
import collections,unicodedata,decimal
URLS=read(ROOT/'data/origins.json')
DEPT='https://docs.eaeunion.org/documents/?filter_departament%5B%5D=14'
NEXT='https://docs.eaeunion.org/documents/?filter_departament%5B0%5D=14&PAGEN_1='
CB='https://www.cbr.ru/scripts/'
MONTHS='январь февраль март апрель май июнь июль август сентябрь октябрь ноябрь декабрь'.split()
CURRENCY={'USD':'R01235','EUR':'R01239','CNY':'R01375'}
def iso(s):
    require(isinstance(s,str)and re.fullmatch(r'\d\d\.\d\d\.\d{4}',s),'Дата официального источника не распознана')
    return day('-'.join(s.split('.')[::-1]))
def xml(raw,root,limit=20_000_000):
    require(0<len(raw)<=limit and b'<!' not in raw and b'\x00' not in raw,'Недопустимый XML')
    enc='cp1251' if b'windows-1251'in raw[:160].lower() else 'utf-8-sig'
    try:x=ET.fromstring(raw.decode(enc).split('?>',1)[-1])
    except (UnicodeError,ET.ParseError)as exc:raise Refuse('Не удалось прочитать XML')from exc
    require(x.tag==root,'Иной корневой узел XML')
    return x
def val(e):
    nominal=number(e.findtext('Nominal'));value=number(e.findtext('Value'))
    require(nominal in (1,10,100,1000,10000) and 0<value/nominal<10**6,'Курс вне диапазона')
    per=e.findall('VunitRate')
    require(len(e.findall('Nominal'))==1 and len(e.findall('Value'))==1 and len(per)<=1 and
            (not per or number(per[0].text)==value/nominal),'Противоречие в номинале или курсе ЦБ')
    return value/nominal
def daily_url(date):
    return CB+'XML_daily.asp?date_req='+ru(day(date)).replace('.','/')
def series_url(cur,start,end):
    return CB+'XML_dynamic.asp?date_req1='+ru(day(start)).replace('.','/')+'&date_req2='+ru(day(end)).replace('.','/')+'&VAL_NM_RQ='+CURRENCY[cur]
def daily(raw,asof):
    x=xml(raw,'ValCurs',1_000_000)
    eff=iso(x.get('Date'))
    require(shift(asof,-16)<=eff<=asof,'Нельзя переносить курс через пропуск')
    out={'date':asof,'effective':eff}
    for key,c in CURRENCY.items():
        z=one((v for v in x.findall('Valute')if v.findtext('CharCode')==key),'Нет единственного курса '+key)
        iso_num={'CNY':'156','USD':'840','EUR':'978'}
        require(z.get('ID')==c and len(z.findall('CharCode'))==1 and
                sum(a.get('ID')==c for a in x)==1 and z.findtext('NumCode')==iso_num[key] and
                len(z.findall('NumCode'))==1 and sum(a.findtext('NumCode')==iso_num[key]for a in x)==1,
                'Код валюты не соответствует идентификатору ЦБ')
        out[key]=float(val(z))
    return out
def series(raw,cur,start,end):
    x=xml(raw,'ValCurs')
    require(x.get('ID')==CURRENCY[cur]and iso(x.get('DateRange1'))==start and iso(x.get('DateRange2'))==end,'Неверный период курсов')
    rows={}
    for v in x.findall('Record'):
        d=iso(v.get('Date'))
        require(start<=d<=end and d not in rows and v.get('Id')==x.get('ID'),'Повтор или чужая дата ряда курсов')
        rows[d]=val(v)
    require(rows,'Нет значений валюты')
    return rows
def currencies(client,date,start=None):
    start=start or shift(date,-21)
    url=daily_url(date)
    keys={c:series_url(c,start,date)for c in CURRENCY}
    results=client.batch([url,*keys.values()])
    row=daily(results[url].read(),date)
    for c,u in keys.items():
        days=series(results[u].read(),c,start,date)
        require(row['effective']==max(days)and number(row[c])==days[row['effective']],'Суточный курс отличается от ряда ЦБ · '+c)
    return row,results
def dom(raw):
    try:return html.fromstring(page_text(raw))
    except (TypeError,ValueError) as exc:raise Refuse('Не читается HTML')from exc
def label(a):
    return clean(' '.join(a.itertext()))
def non_tariff(raw):
    groups={}
    for row in dom(raw).xpath('//tr'):
        text=label(row)
        m=re.match(r'^([12]\.\d{1,2})\.?\s',text)
        if not m:continue
        k=m[1]
        urls=[]
        for a in row.xpath('.//a[@href]'):
            link=a.get('href')
            if not link or not link.lower().endswith('.pdf'):continue
            u=absolute(link,URLS['nt'])
            require(u.startswith(('https://eec.eaeunion.org/','https://docs.eaeunion.org/')),'Чужой акт в перечне')
            urls.append(u)
        require(k not in groups,'Повтор раздела перечня')
        groups[k]=sorted(set(urls))
    require(groups and {'1.1','2.16','2.19'}<=set(groups),'Указатель нетарифных мер неполный')
    return groups
def registry_table(raw):
    """The registry application occasionally returns only a JS shell. Never count that as zero measures."""
    rows={}
    for tr in dom(raw).xpath('//tr'):
        cells=[label(a) for a in tr.xpath('./td')]
        ids=[t for t in cells if re.fullmatch(r'(?:AD|SG|CV|CVD)-[0-9]{1,5}',t)]
        if not ids:continue
        require(len(ids)==1 and ids[0]not in rows and len(cells)>=5,'Неоднозначная строка реестра')
        links=[absolute(a.get('href'),URLS['protect'])for a in tr.xpath('.//a[@href]')if a.get('href')]
        rows[ids[0]]={'cells':cells,'urls':links}
    require(rows,'В ответе реестра нет читаемых карточек')
    return rows
def department(raw,page):
    out={};doc=dom(raw);next_page=False
    for a in doc.xpath('//a[@href]'):
        h=a.get('href')
        page_n=re.search(r'[?&]PAGEN_1=(\d+)(?:&|$)',h)
        if page_n and int(page_n[1])==page+1:next_page=True
        match=re.fullmatch(r'(?:https://docs\.eaeunion\.org)?/documents/(\d+)/(\d+)/',h)
        if not match:continue
        k=match[2];s=label(a)
        if len(s)<5:continue
        u=absolute(h,DEPT)
        require(k not in out or out[k][1]==u,'Конфликт в указателе решений')
        if k not in out or len(s)>len(out[k][0]):out[k]=[s,u]
    require(out,'Нет документов департамента защиты рынка')
    return out,next_page
def decisions(client):
    rows={}
    for n in range(1,31):
        u=DEPT if n==1 else NEXT+str(n)
        m,more=department(client.get(u).read(),n)
        require(not(set(rows)&set(m)),'Страницы указателя мер пересекаются')
        rows.update(m)
        if not more:
            require(len(rows)>=400,'Неполный указатель защитных мер')
            return rows
    raise Refuse('Слишком много страниц официального указателя')
def api(start,end,n):
    # The document API uses an open lower bound and a closed upper bound.
    # An equal pair denotes one publication date. Other callers already supply
    # the previous calendar date as the lower boundary.
    require(day(start)<=day(end),'Начало поиска публикаций позже его окончания')
    if start==end:
        require(start>'0001-01-01','Невозможно определить начало суток')
        start=shift(start,-1)
    return f'https://docs.eaeunion.org/api/documents.php?page_size=100&page_number={n}&date_published_from={start}&date_published_to={end}'
def eec_page(raw,n):
    root=xml(raw,'documents')
    require(root.get('page_number')==str(n)and (root.get('total')or'').isdigit(),'Неверная страница актов ЕЭК')
    total=int(root.get('total'));rows={}
    for el in root.findall('document'):
        k=el.get('id'); u=el.findtext('link') or ''
        require(k and k.isdigit()and k not in rows and re.fullmatch(r'https://docs\.eaeunion\.org/documents/\d+/'+k+'/',u),'Неверная ссылка или дубль акта ЕЭК')
        title=clean(el.findtext('title')or'')
        require(title,'Безымянный документ')
        row={'title':title,'name':clean(el.findtext('full_name')or title),'url':official(u),
             'published':iso(el.findtext('date_published')),'department':clean(el.findtext('department')or''),
             'number':el.findtext('document_number')or None}
        for field,src in (('adopted','date_accepted'),('start','date_of_entry_into_force')):
            s=clean(el.findtext(src)or'')
            row[field]=iso(s)if re.fullmatch(r'\d\d\.\d\d\.\d{4}',s)else None
            if s and not row[field]:row[field+'Text']=s
        rows[k]=row
    require(len(rows)<=100 and total>=len(rows)and(total==0 or rows),'Итоги указателя актов не сходятся')
    return total,rows
def bulletin(client,start,end):
    """Read (start, end], or the single day for an equal pair.

    The annual XML response observed on 28 Dec 2026 said total=500, yet
    separate monthly and quarterly reads both returned the same 711 IDs.
    Verify long windows independently. Never claim that a capped leaf is complete.
    """
    left=dt.date.fromisoformat(day(start))
    right=dt.date.fromisoformat(day(end))
    require(left<=right,'Начало поиска публикаций позже его окончания')
    if left==right:
        require(left>dt.date.min,'Невозможно определить начало суток')
        left-=dt.timedelta(days=1)
    one=dt.timedelta(days=1)
    ceiling=500
    max_records=2500
    remaining=50
    def read_window(lo,hi):
        nonlocal remaining
        a,b=lo.isoformat(),hi.isoformat()
        rows={}
        expected=None
        for n in range(1,26):
            require(remaining>0,'Слишком много страниц сверки решений ЕЭК')
            remaining-=1
            total,batch=eec_page(client.get(api(a,b,n)).read(),n)
            require(type(total)is int and 0<=total<=max_records and
                    (expected is None or total==expected),'Итог выдачи ЕЭК изменился')
            expected=total
            require(len(batch)==min(100,total-len(rows)) and not rows.keys()&batch.keys(),
                    'Пропуск или повтор на странице решений ЕЭК')
            require(all(a<item['published']<=b for item in batch.values()),
                    'Дата публикации вне запрошенного окна')
            rows.update(batch)
            if len(rows)==total:
                return rows
        raise Refuse('Не удалось загрузить весь список решений')
    def check_range(lo,hi):
        snapshot=read_window(lo,hi)
        width=(hi-lo).days
        if len(snapshot)<ceiling and width<=31:
            return snapshot
        require(width>1,'За сутки получен предельный объём решений ЕЭК. Нужна сверка полноты.')
        if width>31:
            def cut(cur):
                first=cur+one
                if (first.year,first.month)==(hi.year,hi.month):return hi
                return (first.replace(day=28)+dt.timedelta(days=4)).replace(day=1)-one
        else:
            midpoint=lo+dt.timedelta(days=width//2)
            def cut(cur):return midpoint if cur==lo else hi
        cursor=lo
        verified={}
        while cursor<hi:
            upper=cut(cursor)
            require(cursor<upper<=hi,'Сбой деления периода поиска ЕЭК')
            part=check_range(cursor,upper)
            require(not verified.keys()&part.keys() and len(verified)+len(part)<=max_records,
                    'Повтор решения или слишком большая выдача ЕЭК')
            verified.update(part)
            cursor=upper
        require(all(verified.get(k)==v for k,v in snapshot.items()) and
                (len(snapshot)==ceiling or len(verified)==len(snapshot)),
                'Выдача ЕЭК расходится при проверке по периодам')
        return verified
    result=check_range(left,right)
    require(result,'Пустой интервал публикаций ЕЭК')
    return result
def fts_index(raw):
    out={}
    for a in dom(raw).xpath('//a[@href]'):
        link=a.get('href')
        name=label(a).lower()
        if 'сборник предварительных решений' not in name:continue
        # An unsupported new extension must not make the old three months look current.
        if not link.lower().endswith('.xls') and not re.search(r'\bза\b',name):continue
        require(link.lower().endswith('.xls'),'Изменился формат файла сборника ФТС')
        m=re.search(r'\bза (\w+) (20[0-9]{2})\b',name)
        require(m and m[1]in MONTHS,'Непонятное название сборника ФТС')
        month=m[2]+'-'+str(MONTHS.index(m[1])+1).zfill(2)
        u=absolute(link,URLS['customs'])
        require(u.startswith('https://customs.gov.ru/storage/document/document_file/')
                and not urllib.parse.urlsplit(u).query and urllib.parse.urlsplit(u).path.lower().endswith('.xls'),
                'Чужой файл в указателе ФТС')
        require(month not in out or out[month]==u,'Два сборника за один месяц')
        out[month]=u
    require(out,'ФТС не опубликовала читаемый список XLS')
    return dict(sorted(out.items(),reverse=True))
def fts_xls(raw):
    import xlrd
    require(len(raw)>4096 and len(raw)%512==0 and raw.startswith(bytes.fromhex('d0cf11e0a1b11ae1')),'Пустой или неполный XLS ФТС')
    try:w=xlrd.open_workbook(file_contents=raw,on_demand=True)
    except Exception as exc:raise Refuse('Не удалось прочитать сборник ФТС')from exc
    try:
        require(w.nsheets==1,'Новая структура сборника ФТС')
        sh=w.sheet_by_index(0)
        require(sh.ncols==4 and 1<sh.nrows<=100_001,'Размер сборника ФТС')
        hdr=[clean(str(c)).lower()for c in sh.row_values(0)]
        require(hdr[0].startswith('код товара') and 'описание' in hdr[1] and 'стран' in hdr[2] and 'обоснован' in hdr[3],'Новые столбцы сборника ФТС')
        out=[]
        for i in range(1,sh.nrows):
            values=sh.row_values(i)
            if all(x=='' for x in values):continue
            require(all(sh.cell_type(i,q) in (0,1,6)for q in range(4)),'ФТС · не текст в строке '+str(i+1))
            k,name,authority,why=[clean(x)for x in values]
            k=code(re.sub(r'\s','',k))
            require(authority and len(authority)<=5 and len(name)>5,'Нет описания в строке '+str(i+1))
            out.append((k,name,authority,why or None,i+1))
        require(out,'Пустые строки ФТС')
        return out
    finally:w.release_resources()
def refs_fts(client,n=3,*,asof=None,earliest=None):
    require(type(n)is int and n>0,'Укажите число месячных сборников ФТС')
    index=fts_index(client.get(URLS['customs']).read())
    use=dict(list(index.items())[:n]);require(len(use)==n,'Недостаточно сборников ФТС')
    months=list(use)
    if asof is not None:
        require(months[0]<=day(asof)[:7],'Дата сборника ФТС позже даты сверки')
    if earliest is not None:
        require(months[0]>=day(earliest+'-01')[:7],'Потерян ранее проверенный сборник ФТС')
    require(len({urllib.parse.unquote(u)for u in use.values()})==n,'Один файл ФТС указан за разные месяцы')
    for newer,older in zip(months,months[1:]):
        require(shift(newer+'-01',-1)[:7]==older,'Не все месяцы ФТС доступны подряд')
    return use,client.batch(use.values())
def ft_index(corpus):
    """Description fingerprints are comparable across months. Authority is never treated as origin."""
    entries={};stats={};bydesc=collections.defaultdict(set)
    for month,rows in sorted(corpus.items(),reverse=True):
        stats[month]={'rows':len(rows),'codes':len({r[0]for r in rows}),'missingBasis':sum(1 for r in rows if not r[3])}
        for k,name,auth,why,i in rows:
            h=sha(clean(name).casefold().encode())
            bydesc[h].add(k)
            pair=(k,h)
            if pair not in entries:entries[pair]=[k,' '.join(name.split()[:18])[:175],month,i,auth,bool(why),h[:16]]
    clash={k for k,v in bydesc.items()if len(v)>1}
    return {'months':stats,'conflicts':len(clash),'rows':[row+[h in clash] for (k,h),row in sorted(entries.items())]}

# Classification for review only. Never infer that an amendment applies
# from a word in a title, a shared serial number or its year alone.
RF_TERMS=re.compile(r'пошлин|таможенн|маркировк|товаров|технологическ.{0,8} сбор|утилизационн|ввоз|импорт|производител|налогов|акциз|происхожден|лицензирован|тариф|санкци|ограничени.{0,30}продукци'
    r'|налогооблож|косвенн.{0,16}налог|вывоз|экспорт|внешн.{0,8}торгов|эмбарго|антидемпинг|преференци'
    r'|(?:тарифн|импортн|экспортн|специальн).{0,12}квот|квот.{0,20}(?:товар|поставк|продукц)'
    r'|запрет.{0,40}товар|специальн.{0,10}защитн|нетарифн|таможн|фискальн.{0,15}сбор',re.I)
RF_AMENDMENT=re.compile(r'изменени.{0,65}(?:правительств|акты|актов|постановлени|распоряжени)'
    r'|утративш.{0,20}силу|приостановлени.{0,36}действи|признани.{0,65}недействующ',re.I)
def domestic_topic(group,name):
    require(group in ('gov','tax')and type(name)is str and name.strip(),'Нет заголовка российского акта')
    t=' '.join(unicodedata.normalize('NFC',name).split())
    if group=='tax'or RF_TERMS.search(t):return 1
    if RF_AMENDMENT.search(t):return 2
    if re.fullmatch(r'(?:Постановление|Распоряжение) Правительства (?:Российской Федерации|РФ) от \d{2}\.\d{2}\.\d{4} № \d+(?:-р)?(?: ["«» ]+)?',t,re.I):return 3
    return 0

def russian_index_url(what,start,end,page):
    which='government'if what=='gov'else''
    q={'block':which,'PublishDateSearchType':'0','PublishDateFrom':ru(start),'PublishDateTo':ru(end),'Name':'Налогового кодекса'if what=='tax'else'','pageSize':200,'index':page}
    if what=='tax':q['DocumentTypes']='82a8bf1c-3bc7-47ed-827f-7affd43a7f27'
    return 'https://publication.pravo.gov.ru/search/'+which+'?'+urllib.parse.urlencode(q)
def rf_registration(number):
    require(re.fullmatch('[0-9]{16}',number),'Неверный номер публикации РФ')
    return day(number[4:8]+'-'+number[8:10]+'-'+number[10:12])

def russian_publications(client,start,end,what):
    require(what in ('tax','gov') and day(start)<=day(end),'Неизвестный раздел или период актов РФ')
    found={};expected=None
    for n in range(1,106):
        d=dom(client.get(russian_index_url(what,start,end,n)).read())
        marks=re.findall(r'Показаны на странице:\s*с ([0-9]+) по ([0-9]+) из ([0-9]+)',label(d))
        require(marks and len(set(marks))==1,'Неполная выдача официального портала опубликования')
        first,last,total=map(int,marks[0])
        if expected is None:expected=total
        require(0<total==expected<=21000 and first==len(found)+1 and first<=last<=total and
                last-first<200,'Состав или диапазон выдачи актов РФ изменился во время проверки')
        links=d.xpath('//a[contains(concat(" ",normalize-space(@class)," ")," documents-item-name ")]')
        require(len(links)==last-first+1,'Неполная страница правовых актов')
        for el in links:
            m=re.fullmatch(r'/document/([0-9]{16})',el.get('href') or '')
            require(m and m[1]not in found and start<=rf_registration(m[1])<=end,
                    'Номер, дата или дубль публикации РФ')
            title=label(el)
            if what=='tax':
                require(title.startswith('Федеральный закон ') and 'налогового кодекса' in title.lower(),
                        'Не подтверждён фильтр налоговых законов')
            else:
                require(re.match(r'(?:Распоряжение|Постановление) Правительства Российской Федерации ',title),
                        'Не подтверждён раздел актов Правительства')
            found[m[1]]=title
        if len(found)==total:return found
    raise Refuse('Не все публикации прочитаны')
def steady_publications(client,start,end,what):
    """The dated list can grow mid-run. A second TLS read is a veto only.

    The financial record is made from the first verified copy. The independent
    reader cannot inject a URL, cache data, change that copy or issue a 304.
    Comparing the parsed list avoids false differences from per-request markup.
    """
    from .fetch import Download, UA
    first=russian_publications(client,start,end,what)
    if not isinstance(client,Download):
        # Offline snapshot readers have no second observation. They cannot issue a release.
        return first
    require(0<len(first)<=6400,'Размер списка публикаций вне ожидаемого диапазона')
    seen=[]
    class Confirm:
        def get(self,url):
            require(len(seen)<32 and official(url)==russian_index_url(what,start,end,len(seen)+1),
                    'Неверная ссылка повторного чтения правового портала')
            client.reserve(url)
            client._pause(url)
            client.reserve(url)
            headers={'User-Agent':UA,'Accept-Encoding':'identity','Cache-Control':'no-cache'}
            code,_,body=client.transport(url,headers,4_000_000)
            client.reserve(url)
            require(code==200 and type(body)is bytes and 0<len(body)<=4_000_000,
                    'Правовой портал не подтвердил полный ответ')
            seen.append(sha(body))
            class Page:
                def read(self):return body
            return Page()
    repeat=russian_publications(Confirm(),start,end,what)
    require(repeat==first and len(seen)==(len(first)+199)//200 and len(set(seen))==len(seen),
            'Список правового портала изменился за время проверки. Требуется новый обход.')
    if not client.custom:
        print(what+' · два чтения HTTPS совпали · записей '+str(len(first))+' · '+digest(first),flush=True)
    return first

def national(client,asof):
    g,t=national_window(asof)
    laws=steady_publications(client,t,asof,'tax')
    gov=steady_publications(client,g,asof,'gov')
    require(laws and gov,'Нет публикаций РФ')
    return {'tax':laws,'gov':gov}

