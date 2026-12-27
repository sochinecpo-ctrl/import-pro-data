"""Independent, public reference layers. No values here may overwrite a customs calculation."""
from __future__ import annotations
from .core import *
from . import nsi,commission as com
from .sources import URLS,label,dom,absolute,eec_page
from .tariff import check_pdf
import collections
NSI_PIN='ed153428768b6738db6a032bdd3eac03102650864bd6a1bb3d5bebe40bcb4a1a'
NSI_SOURCE=ROOT/'data/nsi272.json.gz'
PIN=ROOT/'data/monitors272.json.gz'
CARDLOCK='6a58306e18ca23fbaa6dbf8361eb149faf440c8e82572a5f32cdc473f2624b21'
def roots():
    config=read(PIN)
    require(digest(config)==CARDLOCK,'Нарушена целостность указателей официальных источников')
    return config
def nsi_base():
    obj=read(NSI_SOURCE)
    require(digest(obj)==NSI_PIN,'Повреждён исходный сборник практики')
    return obj

def gather_one(client,root,when,n,method='elements'):
    # Do not silently stop at 500, and do not take a successful HTTP status as proof of data.
    folder=P(root)/day(when)/n
    logs=[];ids=set();total=0
    for o in range(0,100001,nsi.SIZE):
        url=nsi.endpoint(n,when,method,o)
        response=client.get(url,limit=9_000_000)
        require(response.url==url and response.status in (200,304),'Другая страница справочника НСИ')
        buf=response.read()
        require(response.size==len(buf)and sha(buf)==response.sha,'Контрольная сумма страницы НСИ')
        rows=nsi.checked_page(decode(buf),n,when,o,method)
        total+=len(rows)
        ids.update(x['id']for x in rows)
        require(total==len(ids),'Между страницами НСИ есть повторы')
        dest=folder/('groups.json'if method=='groups'else str(o)+'.json')
        log={'source':url,'sha':response.sha,'size':len(buf),'at':response.checkedAt}
        put(dest,buf);put(str(dest)+'.log',log);logs.append(log)
        if len(rows)<nsi.SIZE:break
        require(method=='elements','Обновился формат групп НСИ')
    require(len(rows)<nsi.SIZE and total,'Не получена последняя страница НСИ')
    if method=='elements':
        put(folder/'evidence.json',dict(urls=logs,asof=when,table=n,rows=total,distinct=len(ids)))
    return total

def country_names(base):
    names={q[0]:q[1] for q in base['tables']['2021']}
    return [t+[names[t[0]]] for t in base['aliases']]

def practice(client,when,items):
    """Refresh all 14 books. The first snapshot remains immutable, including missing-code cases."""
    anchor=nsi_base()
    require(day(when)>=anchor['days'][1],'Дата проверки НСИ предшествует поставляемому снимку')
    with tempfile.TemporaryDirectory() as td:
        failures=[]
        for n in nsi.ALL:
            try:
                gather_one(client,td,when,n)
                if n in nsi.NESTED:gather_one(client,td,when,n,'groups')
            except Exception:
                failures.append(n)
        require(not failures,'Неполная загрузка справочников НСИ · '+', '.join(failures))
        days=[anchor['days'][0],when]
        res=nsi.assemble(td,days,items,country_names(anchor),base=anchor)
    last=anchor['scope'][anchor['days'][-1]];fresh=res['scope'][when]
    require(last['records']*99<=fresh['records']*100<=last['records']*125 and fresh['held']<=last['held']+50,
            'Состав практики НСИ изменился слишком сильно. Сверьте коды и пагинацию.')
    require(all(fresh['scope'][c]*100>=s*90 for c,s in last['scope'].items()),'Пропущена часть решений одной из стран')
    # No unchecked identifiers or unreviewed contacts enter the published corpus.
    require(res['aliases']==anchor['aliases'] and res['tables']==anchor['tables'],'Сверьте изменения классификаторов НСИ')
    return res

def add_resource(data,when,kind='practice'):
    require(kind in ('practice','quotas','exchange','sugar','acts','checks'),'Неизвестный вид справочника')
    if kind=='practice':
        from .practice_delta import make
        require(data['days'][1]==day(when),'Не совпадает дата сборника')
        # Reconstruct the complete book from the immutable, bundled edition.
        patch=make(nsi_base(),data)
        body=raw(patch)
        content=patch['sha256']
    else:
        body=raw(data)
        content=sha(body)
    packed=compressed(body)
    require(0<len(packed)<14_000_000 and 0<len(body)<=48_000_000,'Слишком большой дополнительный слой')
    h=sha(packed)
    meta=dict(kind=kind,asOf=day(when),sha256=h,rawSha256=sha(body),rawBytes=len(body),bytes=len(packed),content=content,
              path='supplements/'+kind+'-'+h+'.json.gz')
    return meta,packed

def attach(client,day_,out):
    # Every current-day receipt must match the bytes actually parsed.
    got={e['url']:e['sha'] for e in client.events if e.get('status') in (200,304)and not e.get('error')}
    for k,d,m,o,h,t in out['proof']:
        if d==day_:
            require(got.get(nsi.endpoint(k,d,m,o))==h,'Потеряны исходные данные НСИ')
    return out['scope'][day_]

def read_cards(client,when,db):
    """Recheck all cards, supporting files and unlisted-card index keys, not just row count."""
    pinned=com.load_index(db)
    base=client.get(com.TABLE)
    live=com.extract(base.read())
    anchors=pinned['list']
    require(len(live)==len(anchors)and digest(live)==roots()['table'],'Изменена таблица классификационных решений. Сверьте связи с кодами.')
    sources=roots()['indexes']
    main={a['url']for a in anchors}
    docs={d['url']for a in anchors for d in a['documents']}
    keys={v[0]for v in sources.values()}
    require(all(re.fullmatch(com.CARD,a) for a in main) and all(re.fullmatch(com.LINK,x,re.I)for x in docs),'Ссылки на документы ЕЭК')
    pages=client.batch(sorted(main|docs|keys))
    review=[];ok=0
    for a in anchors:
        i=a['id']
        try:
            src=a['url'];data,refs,extra,_=com.details(src,pages[src].read())
            expected={k:a[k]for k in ('number','subject','published','start','end','condition')}
            expected['adopted']=a['date']
            require(all(data.get(k,'' if k=='condition' else None)==v for k,v in expected.items()),'Изменены реквизиты решения или дата применения')
            require(extra==a['formats']and refs==sorted(x['url']for x in a['documents']),'Изменены вложения ЕЭК')
            for doc in a['documents']:
                f=pages[doc['url']]
                require(f.sha==doc['sha']and f.size==doc['size']and sha(f.read())==doc['sha'],'Содержание приложения изменилось')
            if not a['listed']:
                url,uid,match=sources[str(i)];total,items=eec_page(pages[url].read(),1)
                require(len(items)==total and uid in items and digest(items[uid])==match and items[uid]['url']==src,'Изменён указатель публикаций Комиссии')
            ok+=1
        except (ValueError,TypeError,KeyError,AttributeError):review.append(i)
    require(ok and ok==len(anchors)and not review,'Сверьте реквизиты решений ЕЭК · '+', '.join(map(str,review[:5])))
    return {'date':day(when),'acts':ok,'files':len(docs),'indexes':len(keys),'verified':com.PIN,'table':base.sha}


def quota_index(body,when):
    # The year heading, PDF and any amending decisions form an indivisible entry.
    page=dom(body)
    container=one(page.xpath('//*[contains(concat(" ",normalize-space(@class)," ")," InfoPageText__Inner ")][.//h3]'),
                  'Нет единственного перечня тарифных квот')
    latest=day(when)[:4]; years={};year=None
    for node in container.xpath('.//h3 | .//a[@href]'):
        if node.tag=='h3':
            match=re.fullmatch(r'([0-9]{4}) год',label(node))
            if not match:
                require(year and year<latest,'Проверьте год в заголовке квот')
                break
            year=match[1]
            if year<latest:break
            require(year not in years and latest<=year<=str(int(latest)+2),'Неизвестный год тарифной квоты')
            years[year]=[]
        elif year:
            where=absolute(node.get('href'),URLS['quota'])
            title=label(node)
            if re.fullmatch(r'https://eec\.eaeunion\.org/(?:comission/department/catr/ttr/|upload/)[^?#]+\.pdf',where,re.I):
                require(30<=len(title)<=1200 and year in title and 'квот' in title.casefold(),'Название или дата квоты')
                years[year].append({'pdf':where,'title':title,'acts':[]})
            else:
                require(years[year]and re.fullmatch(com.CARD,where)and 0<len(title)<300,'Изменены основания тарифной квоты')
                years[year][-1]['acts'].append([where,title])
    require(latest in years and all(years.values()),'Нет квот на расчётный год')
    rows=[r for group in years.values()for r in group]
    require(len({r['pdf']for r in rows})==len(rows)and all(1<=len(r['acts'])<=10 and
            len(r['acts'])==len({v[0]for v in r['acts']}) for r in rows),'Не хватает приложений или актов по тарифным квотам')
    return years

def quota_data(client,when):
    index=client.get(URLS['quota'])
    years=quota_index(index.read(),when)
    files={r['pdf']for group in years.values()for r in group}
    cards={a[0]for group in years.values()for r in group for a in r['acts']}
    sources=client.batch(sorted(files|cards));facts={}
    for url in sorted(cards):
        keys,refs,extra,_=com.details(url,sources[url].read())
        require(keys['published']<=when and re.search(r'квот|таможенно-тарифн|внесении изменен',keys['subject'],re.I),'Сверьте назначение решения о квотах')
        facts[url]=[keys['number'],keys['adopted'],keys['published'],keys.get('start'),keys.get('end'),digest([keys,refs,extra])]
    for y,rows in years.items():
        for r in rows:
            pdf=sources[r['pdf']];check_pdf(pdf.path);r['sha']=pdf.sha;r['size']=pdf.size
            for source,ref in r['acts']:
                if '№'in ref:require(re.search('№\\s*'+re.escape(facts[source][0])+r'(?!\d)',ref),'Неверный номер акта о квоте')
    return {'version':1,'years':years,'entries':facts,'source':URLS['quota']}

def quotas(client,when,alert):
    data=quota_data(client,when)
    expected=roots()['quota']
    for year,rows in data['years'].items():
        if digest(rows)!=expected['years'].get(year)or any(expected['entries'].get(k)!=data['entries'][k] for r in rows for k,t in r['acts']):
            alert('quota-'+year,'Обновлён перечень квот или акт. Проверьте право на квоту.','Приложения ЕЭК · '+year)
    for year in expected['years']:
        if year>=when[:4] and year not in data['years']:alert('quota-'+year,'Исчезла квота из перечня. Проверьте основания.',year)
    return data


MONTHS='январь февраль март апрель май июнь июль август сентябрь октябрь ноябрь декабрь'.split()
LOC='январе феврале марте апреле мае июне июле августе сентябре октябре ноябре декабре'.split()
def sugar_index(content):
    result={};root=dom(content)
    for a in root.xpath('//main//a[@href]'):
        name=label(a).casefold()
        if 'сахар-сырец' not in name or 'предшествующий месяц'not in name:continue
        m=re.search(r'\(([а-я]+)\s+([0-9]{4})\s+г\.?\)',name)
        if not m or m[1]not in MONTHS:
            require(len(result)>=15,'Не распознан месяц мониторинга сахара-сырца')
            break
        obs=f'{m[2]}-{MONTHS.index(m[1])+1:02d}'
        url=absolute(a.get('href'))
        require(url.startswith('https://eec.eaeunion.org/')and url.lower().endswith('.pdf') and obs not in result,
                'Проверьте ссылку и месяц мониторинга сахара-сырца')
        result[obs]=url
        if len(result)==15:break
    require(len(result)>=2 and list(result)==sorted(result,reverse=True),'Неполный календарь публикаций')
    return result

def sugar_quote(source,obs,url):
    import pypdf,calendar,io
    first=dt.date.fromisoformat(day(obs+'-01'))
    require(official(url)==source.url and source.status in (200,304),'Источник мониторинга')
    b=source.read()
    require(len(b)==source.size<2_000_000 and sha(b)==source.sha and b.startswith(b'%PDF-')and b'%%EOF' in b[-2048:],
            'Повреждена публикация ЕЭК')
    doc=pypdf.PdfReader(io.BytesIO(b))
    require(len(doc.pages)==1 and not doc.is_encrypted,'Другой вид публикации')
    t=' '.join(doc.pages[0].extract_text().split())
    dates=re.findall(r'(?<!\d)[0-9]{2}\.[0-9]{2}\.[0-9]{4}(?!\d)',t)
    require(dates==[ru(first.replace(day=i).isoformat()) for i in range(1,calendar.monthrange(first.year,first.month)[1]+1)]
            and 'сахар-сырец'in t and 'в '+LOC[first.month-1]+' '+str(first.year)+' года' in t,
            'Сверьте месяц и даты котировок')
    s=one(re.findall(r'Среднемесячная цена, долл\. США/тонна ([0-9]{2,4},[0-9]{2})(?=\s|$)',t),'Нет единственной цены в долларах за тонну')
    units=int(s.replace(',',''))
    require(1000<=units<=999999,'Проверьте размерность котировки')
    return {'forMonth':obs,'usd':units,'link':url,'sha':source.sha,'ok':True}

def monthly(client,when,alert):
    from . import seasons
    docs=seasons.index();url=docs['monitor']
    table=sugar_index(client.get(url).read())
    current=when[:7]
    n=shift((dt.date.fromisoformat(current+'-01')+dt.timedelta(days=32)).strftime('%Y-%m-01'),0)[:7]
    observed=seasons.observed_month(when)
    require(observed in table,'Нет публикации за нужный месяц')
    out={}
    for month in (current,n):
        obs=seasons.observed_month(month+'-01')
        if obs not in table and month==n:continue
        u=table[obs];value=sugar_quote(client.get(u),obs,u)
        prior=docs['months'].get(month)
        if prior and prior!=value:
            alert('calendar-changed-'+month,'Сверьте изменение месячной котировки',u)
        out[month]=value
    return {'version':1,'months':out,'source':url}

