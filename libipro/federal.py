"""Independent tax-law index, for diagnostics only. Network reads are strictly bounded.
Only the exact issue date printed on the card is used. The URL may use a later posting date.
Historical anchors are checked against the same publisher. Separately compare four
new tax-law files to the exact bytes of the portal archive, with no change in authority.
"""
from __future__ import annotations
from .core import day,dt,require,re,sha,digest,Refuse
from .dailylog import HEX
import time,unicodedata

BASE='https://www.pnp.ru/law/'
# Official publication number -> number, date signed, normalised title hash, download ID,
# hash of the Parliamentary Gazette PDF, page count, length in bytes.
# 425-FZ is a separate 2025 document, outside the 2026 title window.
LAW_425='0001202511280017'
PIN='06dbb25122c09448a1cefa05ec3c9318c96dbb04d2abc7310cbd69a3e73f62f1'
ANCHORS={
    '0001202511280017':['425', '2025-11-28', None, 5572, 'a25a33610e52b60298e916150c81af8380491fd54b9e3723a59e1906d864caef', 342, 17552148],
    '0001202607040001':['218', '2026-07-04', 'b5a7c6dcd270e1c0320805414a47256b01e6320920fad248596a3a095f9065d4', 5960, '039c5d7bdf8a57d4c6187091dd3f86448e60e1bfac4a7b4fc061f2c82dfe9464', 31, 1655857],
    '0001202607040017':['228', '2026-07-04', '79026dea4fbe22cf89d170112ace0d96af74bba740e4e999594701e05f9e1ea3', 5970, 'a4ae834e9bc0a585851f4cc13c948b8d7da47038885d372c2daf01a1bf517c95', 2, 80033],
    '0001202607260002':['242', '2026-07-26', '24f80c7aa095c227944fa88cb5f4db1947937fbce48581face13025663e44b91', 6018, '71386f49586ea0987a1c2a28a9267eb653747b3c3aca39d0ad7719309807db6c', 13, 659059],
    '0001202608040006':['281', '2026-08-04', 'e19199e0914ceba8c8ba5a6c6660527dace82fd4ae5033de76715c5a21335c1c', 6023, '467ae8e8dbbf0aaeeec418431c9ae0f98aee6c3e3998aba6598d53b4815b538f', 3, 102689],
    '0001202608040029':['293', '2026-08-04', 'ff0bc11af2282ad269868a9a1338ffbba34cf8828a465f9288eccaf25d9266fe', 6037, 'a11e0ffc584e00788756592c7175fe234b8d16c127ddae741cf6bcd08dadbb45', 3, 119217],
    '0001202608040036':['292', '2026-08-04', '63f859f21bd5e2db1c418fe6dc6004f29c841605493215e8892ce2bfba5b3162', 6036, 'a4d01e468d0b95c89ab20f89528b77158f3789eb463d7c05f6d846d069d4bb2a', 22, 1193980],
    '0001202611300044':['371', '2026-11-30', '94dc4c7de49dd116f7d828c9c1d1f3551e49bdd93bdeb096c09b1c21f2497bfa', 6116, '1c2bacb10fc93a2237d8a6fb2036a96a3fad8a8b19be7e7b1183cefc8d779623', 3, 88999],
    '0001202611300083':['363', '2026-11-30', '1f5f0bcf0ef00cfe2664736b0fe6f0da3ee053c255df00a34432cd4b860ef8b4', 6108, 'a481553f55af53cfb49f94c599d22852d21f45d59b76506243605600122c9873', 287, 14217646],
    '0001202611300085':['372', '2026-11-30', '70bda4f9e6d97768e8cce931fff606682b92cb1c58356217cd3eb390d556f8e3', 6117, 'e9e1972a9b17aa12cdb9c4d29b47714137dcb65feeb356b8d29cad80d4330e95', 3, 97098],
}

def national_window(asof):
    z=dt.date.fromisoformat(day(asof))
    first=dt.date(z.year,((z.month-1)//3)*3+1,1)
    if (z-first).days<28:
        p=first-dt.timedelta(days=1)
        first=p.replace(day=1,month=p.month-2)
    return first.isoformat(),dt.date(first.year,1 if first.month<=6 else 7,1).isoformat()

def shape(s):
    return ' '.join(unicodedata.normalize('NFC',s).replace('«','"').replace('»','"').replace('–','-').split())

# The hyperlink is labelled 815 but the page and the signed PDF identify law 415.
# A changed date, title, document, or a different slug must fail closed.
MISPRINT='2026-415'
MISPRINT_PAGE=BASE+'2026/12/29/federalnyy-zakon-815.html'
MISPRINT_TITLE='cf5c9317ad9f9a7ce19ebb9915e0d568dd9db14e5529bff8ab3e54f036779d75'
MISPRINT_PDF='3c42e6dfeac3921bfa86feb73720972149e3396e74b8efa51097f14f3d59ed5a'

def cards(doc):
    from .sources import label,iso
    # Parse visible fields. Non-federal laws, such as FKZ, have separate numbering.
    entries={}
    for link in doc.xpath('//div[contains(concat(" ",normalize-space(@class)," ")," title ")]/a[@href]'):
        name=label(link)
        url=link.get('href')
        if 'federalnyy-zakon-' not in url and not re.match(r'№ *[0-9]+-ФЗ\b',name):continue
        el=link.getparent().getparent()
        # A full citation sometimes repeats the signing line after the displayed number.
        # Both printed numbers, the date in the card and the ordinary URL rules must agree.
        if re.match(r'№ *[0-9]+(?:-ФЗ)? Федеральный закон\b',name):
            repeated=re.fullmatch(r'№ *([1-9][0-9]{0,4})(?:-ФЗ)? Федеральный закон от ([0-9]{2}\.[0-9]{2}\.20[0-9]{2}) № *\1-ФЗ ((?:«.{5,1998}»|".{5,1998}"))',name)
            shown=el.xpath('./p[@class="data"]')
            require(repeated and len(shown)==1 and label(shown[0])==repeated[2],
                    'Не совпали повторные реквизиты закона')
            name='№ '+repeated[1]+'-ФЗ '+repeated[3]
        title=re.fullmatch(r'№ *([1-9][0-9]{0,4})(?:-ФЗ|(?= (?:«|"|Об? ))) (.{6,2000})',name)
        slug=re.fullmatch(re.escape(BASE)+r'(20[0-9]{2})/([0-9]{2})/([0-9]{2})/federalnyy-zakon--?([0-9]{1,5})(?:-fz)?(?:-([0-9]+))?\.html',url)
        dates=el.xpath('./p[@class="data"]')
        links=el.xpath('./a[contains(@href,"/law/download/")]/@href')
        require(title and slug and len(dates)==len(links)==1,'Нет реквизитов в карточке ФЗ')
        pdf=re.fullmatch(re.escape(BASE)+r'download/([1-9][0-9]{0,7})/',links[0])
        require(pdf,'Нет номера файла федерального закона')
        signed=iso(label(dates[0]))
        url_date=day('-'.join(slug.groups()[:3]))
        require(url_date[:4]==signed[:4],'Не совпадает год закона')
        key=signed[:4]+'-'+title[1]
        if slug[4]!=title[1] and not slug[5]:
            require(key==MISPRINT and signed=='2026-12-28' and url==MISPRINT_PAGE
                    and pdf[1]=='6161' and sha(shape(title[2]).encode())==MISPRINT_TITLE,
                    'Номер документа не совпадает с карточкой')
        require(key not in entries,'Повтор номера ФЗ')
        entries[key]=(signed,title[1],title[2],int(pdf[1]),url_date!=signed or slug[4]!=title[1])
    require(1<=len(entries)<=100,'Не удалось распознать страницу федеральных законов')
    return entries

def title_rows(doc):
    rows=cards(doc)
    require(len(rows)>=10,'Неполная подборка федеральных законов')
    return rows


def ranges(rows):
    series={}
    for v in rows:series.setdefault(v[0][:4],set()).add(int(v[1]))
    return [[yr,min(nums),max(nums),sorted(set(range(min(nums),max(nums)+1))-nums)]
            for yr,nums in sorted(series.items())]

def check_ranges(idx):
    """A partial series can explain a receipt. It cannot stand for the full index."""
    bad='Не подтверждены пропуски в подборке федеральных законов'
    series=idx['series']
    require(type(series)is list and 1<=len(series)<=2,bad)
    years={};count=0;gaps=0
    for row in series:
        require(type(row)is list and len(row)==4,bad)
        year,lo,hi,lost=row
        require(type(year)is str and re.fullmatch('[0-9]{4}',year) and
                idx['oldest'][:4]<=year<=idx['newest'][:4] and year not in years and
                type(lo)is type(hi)is int and 1<=lo<=hi<100000 and
                type(lost)is list and len(lost)<=8 and all(type(k)is int and lo<k<hi for k in lost)and
                lost==sorted(set(lost)),bad)
        gaps+=len(lost)
        count+=hi-lo+1-len(lost)
        years[year]=(lo,hi,lost)
    require(1<=gaps<=8 and count==idx['total']and list(years)==sorted(years)
            and idx['oldest'][:4]in years and idx['newest'][:4]in years,bad)
    for when,num,h,n in idx['tax']:
        require(when[:4]in years,bad)
        low,high,missing=years[when[:4]]
        require(low<=int(num)<=high and int(num)not in missing,bad)
    require(idx['seal']==digest({'type':'partial/1','rows':{k:v for k,v in idx.items() if k!='seal'}}),bad)

def scan(first,lower,upper,download,*,diagnostic=False):
    """Read through the lower boundary, then recheck page one to detect a moving list."""
    from .sources import dom
    require(day(lower)<=day(upper),'Обратный интервал подборки')
    rows={};prev=upper;proof=[];files=set();pages=0
    for p in range(1,41):
        body=first if p==1 else download(BASE+str(p)+'/',12,3_000_000)
        require(0<len(body)<=3_000_000,'Размер страницы налоговых законов')
        batch=cards(dom(body))
        if p==1:front=digest(batch)
        pages+=1
        proof.append(sha(body))
        for key,record in batch.items():
            when,num,title,doc_id,note=record
            require(key not in rows and doc_id not in files and when<=prev,'Дубли или нарушение порядка подборки')
            if key==MISPRINT and note and doc_id==6161:
                raw=download(BASE+'download/6161/',24,44069)
                require(len(raw)==44069 and sha(raw)==MISPRINT_PDF,'Не подтверждён оригинал № 415-ФЗ')
                proof.append(MISPRINT_PDF)
            prev=when
            files.add(doc_id)
            rows[key]=record
        if prev<lower:break
    else:raise Refuse('Нет начала периода в подборке')
    require(digest(cards(dom(download(BASE,12,3_000_000))))==front,'Подборка обновилась во время чтения')
    # Series must be continuous within each year, including the page across the boundary.
    actual=[v for v in rows.values() if lower<=v[0]<=upper]
    checked=ranges(rows.values())
    holes=[(year,n)for year,lo,hi,lost in checked for n in lost]
    if holes:
        # A hole *inside* a stable interval may still leave individually verifiable files.
        # A boundary gap, unbounded omission or moving first page is never used.
        require(diagnostic and len(holes)<=8,'Пропуск номера федерального закона')
        series=ranges(actual)
        require(holes==[(yr,n)for yr,lo,hi,lost in series for n in lost],'Пропуск на границе подборки')
    require(actual,'Нет карточек в периоде, полнота не подтверждена')
    selected=sorted([when,num,sha(shape(title).encode()),file_id] for when,num,title,file_id,note in actual
                    if 'налогового кодекса' in title.lower())
    require(len(selected)<=70,'Неожиданно много карточек законов')
    idx=dict(start=lower,oldest=actual[-1][0],newest=actual[0][0],total=len(actual),pages=pages,
                tax=selected,source=proof[0],proof=digest(proof),differentLinks=sum(v[-1]for v in actual))
    if holes:
        idx['series']=series
        idx['seal']=digest({'type':'partial/1','rows':idx})
        check_ranges(idx)
    return idx

def concordance(idx):
    """A match covers a dated card only, never currency or entitlement to a rate."""
    found={};covered=set()
    for k,(num,dte,title,link,_,__,___) in ANCHORS.items():
        if k==LAW_425 or dte<idx['start']:continue
        covered.add(k)
        if [dte,num,title,link] in idx['tax']:found[k]=link
    return found,covered

def _file_window(key):
    """Bound time by the locally pinned size, never by a server-provided header."""
    if key not in ANCHORS or ANCHORS[key][6]<10_000_000:return 40
    return min(160,(ANCHORS[key][6]+124_999)//125_000+12)

# Several current facsimiles took over two minutes to finish on a slow
# connection. Preserve the 40-second first pass and its existing queue.
# Only a repeat of a known large print can spend extra runner time.
FIRST_PASS = 375
SLOW_PRINT = 165
MAX_REPEATS = 2
AFTER_PRINTS = 15*60

def print_budget(reading_end, *, clock=time.monotonic):
    """Leave time for the later sources and the independent publication steps."""
    if reading_end is None:
        return FIRST_PASS
    remaining = max(0, int(reading_end-clock())-AFTER_PRINTS)
    return min(remaining, FIRST_PASS + MAX_REPEATS*SLOW_PRINT)

def _second_window(key, current):
    from . import tax_watch
    if key in current and tax_watch.locked()[key][1] >= 1_000_000:
        return SLOW_PRINT
    return _file_window(key)

def _archive_windows(tail, remaining, spare):
    """Spend existing unused repeat time on two pinned facsimiles, once.

    Avoid throwing away a long transfer and downloading the same bytes
    again. Never infer file sizes from the response, a title or user input.
    """
    keys=[k for k,num in tail if k in ANCHORS and num==ANCHORS[k][3] and ANCHORS[k][6]>=10_000_000]
    if (len(tail)!=2 or len(set(keys))!=2 or LAW_425 not in keys or
            remaining<5 or spare<5):
        return {}
    # Account for two courtesy pauses. Keep the original per-document
    # windows as a floor. The shared hard deadline is checked on each read.
    available=int(remaining+spare)-4
    weights={k:ANCHORS[k][6] for k in keys}
    return {k:max(_file_window(k),min(_file_window(k)+SLOW_PRINT,
            available*weights[k]//sum(weights.values()))) for k in keys}


def read(at,steps,first,fetch,pause,diagnose,budget=FIRST_PASS,clock=time.monotonic):
    import http.client,urllib.error
    begin=clock()
    deadline=begin+min(FIRST_PASS,budget)
    hard_stop=begin+min(FIRST_PASS+MAX_REPEATS*SLOW_PRINT,budget)
    hold=None
    def request(url,timeout,cap):
        nonlocal hold
        if hold:raise hold
        if deadline-clock()<4:raise TimeoutError()
        pause(.9)
        remaining=int(deadline-clock())
        if remaining<2:raise TimeoutError()
        try:
            data=fetch(url,min(timeout,remaining),cap)
        except urllib.error.HTTPError as e:
            if e.code in (401,403,429,451)or e.code==503 and e.headers and e.headers.get('Retry-After'):
                hold=e
            raise
        if clock()>=deadline:raise TimeoutError()
        return data
    result={'index':None,'fault':None,'files':{}}
    queue={}
    if steps['tax']['state']!='ok':
        try:
            require(first is not None,'Нет первой страницы законов')
            idx=scan(first,national_window(at)[1],at,request,diagnostic=True)
            queue=concordance(idx)[0]
            if 'series'in idx:result.update(subset=idx,fault='format')
            else:result['index']=idx
        except Exception as err:
            result['fault']=diagnose(err) if first is not None else 'other'
    if steps['documents']['state']!='ok':
        queue={LAW_425:ANCHORS[LAW_425][3],**queue}
    from . import tax_watch
    extra=tax_watch.print_queue(result)
    if extra:result['prints']={}    # First the new laws. Leave the two largest historical files to the end.
    # A delayed archive must not consume the time needed for recent material.
    order=list(extra.items())+sorted(queue.items(),key=lambda x:ANCHORS[x[0]][6])
    dropped=[]
    longer={}
    def get_file(k,num,*,again=False):
        mark={'sha256':None,'fault':None}
        try:
            if hold:mark['fault']='http'
            elif clock()+4>=deadline:mark['fault']='budget'
            else:
                window=_second_window(k,extra) if again else longer.get(k,_file_window(k))
                data=request(BASE+'download/'+str(num)+'/',window,22_000_000)
                require(0<len(data)<=22_000_000 and data.startswith(b'%PDF-')and b'%%EOF'in data[-512:],
                        'Получен неполный документ')
                mark['sha256']=sha(data)
        except Exception as err:
            mark['fault']=diagnose(err)
            cause=err.reason if isinstance(err,urllib.error.URLError)else err
            if (not again and not isinstance(err,urllib.error.HTTPError) and
                isinstance(cause,(TimeoutError,ConnectionAbortedError,ConnectionResetError,
                                  http.client.IncompleteRead,http.client.RemoteDisconnected))):
                dropped.append((k,num))
        result['prints' if k in extra else 'files'][k]=mark
    for i,(k,num) in enumerate(order):
        # Recent laws and small files always go first. If one was interrupted,
        # keep its existing second chance. Never extend a stopped collection.
        if i==len(order)-2 and not hold and not dropped and hard_stop>deadline:
            longer=_archive_windows(order[i:],deadline-clock(),hard_stop-deadline)
            if longer:deadline=hard_stop
        get_file(k,num)
    # One retry per interrupted file, at most two additional reads in the same window.
    for k,num in dropped[:MAX_REPEATS]:
        if hold:break
        repeat=_second_window(k,extra)
        if repeat==SLOW_PRINT:
            # No new collection or fresh budget. Unlock only one bounded
            # interval per interrupted long file within the same hard stop.
            deadline=min(hard_stop,deadline+SLOW_PRINT)
        if deadline-clock()<12:break
        pause(3)
        if deadline-clock()<5:break
        print('Подборка законов · повтор прерванной загрузки PDF · '+str(num),flush=True)
        get_file(k,num,again=True)
    return result

def check(info,log,first_hash,faults):
    """Standard-library validator also used after Pages deployment."""
    require(digest(ANCHORS)==PIN,'Изменена опорная выборка законов')
    require(type(info)is dict and set(info)-{'prints','subset'}=={'index','files','fault'},'Неверная опись налоговых актов')
    idx=info['index'];err=info['fault']
    partial='subset'in info
    if partial:
        require(idx is None and err=='format' and type(info['subset'])is dict
                and log['steps']['tax']['state']!='ok','Неполная подборка не может заменить основной раздел')
        idx=info['subset']
    require(err is None or err in faults,'Неизвестный отказ подборки')
    def valid_hash(s):return type(s)is str and bool(HEX.fullmatch(s))
    wanted=set()
    if log['steps']['tax']['state']=='ok':
        require(idx is None and err is None,'Повторная выдача основного раздела как резервного')
    elif idx is None:require(err is not None,'Нет причины пропуска подборки')
    else:
        extra_keys={'series','seal'}if partial else set()
        require((partial or err is None)and type(idx)is dict and
                set(idx)==set('start oldest newest total pages tax source proof differentLinks'.split())|extra_keys and
                day(idx['start'])<=day(idx['oldest'])<=day(idx['newest'])<=log['day'] and
                idx['start']==national_window(log['day'])[1] and valid_hash(idx['source']) and
                idx['source']==first_hash and valid_hash(idx['proof']) and
                type(idx['pages'])is int and 1<=idx['pages']<=40 and
                type(idx['total'])is int and 1<=idx['total']<=idx['pages']*100 and
                type(idx['differentLinks'])is int and 0<=idx['differentLinks']<=idx['total'] and
                type(idx['tax'])is list and len(idx['tax'])<=min(70,idx['total']),
                'Не подтверждены границы подборки ФЗ')
        marks=set();ids=set()
        for card in idx['tax']:
            require(type(card)is list and len(card)==4,'Формат карточки закона')
            when,num,h,n=card
            key=(day(when)[:4],num)
            require(idx['oldest']<=when<=idx['newest'] and type(num)is str and re.fullmatch('[1-9][0-9]{0,4}',num)
                    and valid_hash(h) and type(n)is int and 1<=n<100000000 and n not in ids and key not in marks,
                    'Неполное или повторное описание закона')
            marks.add(key);ids.add(n)
        if partial:check_ranges(idx)
        wanted=set(concordance(idx)[0])
    if log['steps']['documents']['state']!='ok':wanted.add(LAW_425)
    require(type(info['files'])is dict and set(info['files'])==wanted,'Не хватает подтверждений PDF')
    from . import tax_watch
    extra=set(tax_watch.print_queue(info))
    copies=info.get('prints',{})
    require(type(copies)is dict and set(copies)==extra and bool(extra)==('prints' in info)
            and not extra.intersection(wanted),'Состав дополнительных PDF не совпадает с карточками')
    for rec in [*info['files'].values(),*copies.values()]:
        require(type(rec)is dict and set(rec)=={'sha256','fault'} and
                (valid_hash(rec['sha256']) if rec['fault'] is None else
                 rec['fault']in faults and rec['sha256']is None),'Не подтверждено получение PDF закона')
    return info

def counts(info):
    idx=info['index'] or info.get('subset')
    rows=info['files']
    match,ref=concordance(idx) if idx else ({},set())
    same={k for k,v in rows.items()if v['sha256']==ANCHORS[k][4]}
    summary=dict(same=len(same),different=sum(1 for k,v in rows.items()if v['sha256'] and k not in same),
        pdf=len(rows),noData=sum(v['fault']is not None for v in rows.values()),
        pages=sum(ANCHORS[k][5]for k in same),titles=len(match),known=len(ref),
        other=len(idx['tax'])-len(match)if idx else None)
    if 'subset'in info:
        summary['gaps']=[f'№ {n}-ФЗ за {yr} год' for yr,lo,hi,holes in idx['series'] for n in holes]
    return summary

def summary(info):
    idx=info['index']
    stats=counts(info)
    text=[]
    if idx:
        text.append(f"В подборке по датам карточек с {idx['start']} найдено федеральных законов — {idx['total']}. "
            f"Новейшая карточка датирована {idx['newest']}. "
            f"С указателем налоговых законов совпало {stats['titles']} из {stats['known']}. "
            f"Дополнительных или изменённых заголовков — {stats['other']}.")
        if idx['differentLinks']:
            text.append(f"Даты или номера в адресах расходятся с карточками в {idx['differentLinks']} случаях. "
                        "За основу взяты поля карточек.")
    elif 'gaps'in stats:
        text.append('Список законов неполный. В нём нет '+', '.join(stats['gaps'])+
                    '. Удалось сверить только отдельные документы. Это не доказывает отсутствие закона.')
    elif info['fault']:text.append('Границы подборки по датам подтвердить не удалось.')
    if stats['pdf']:
        text.append(f"Копии «Парламентской газеты» · совпали {stats['same']} из {stats['pdf']} PDF "
                    f"({stats['pages']} стр.). Изменились {stats['different']}, без ответа {stats['noData']}.")
        text.append('PDF сравниваются с копиями того же издания. Это дополнительная сверка, '
                    'которая не заменяет проверку актуальности акта на портале опубликования.')
    if info.get('prints'):
        from . import tax_watch
        files=list(tax_watch.print_states(info).values())
        text.append(f"Дополнительно сверены тексты декабрьских законов. С архивом правового портала "
                    f"полностью совпали {files.count('same')} из {len(files)} PDF «Парламентской газеты» по HTTPS. "
                    f"Различий {files.count('different')}, не получено {files.count('unread')}. "
                    "Совпадение файлов не подтверждает действующую редакцию.")
    return '\n\n'.join(text)
