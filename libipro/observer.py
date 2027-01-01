"""Secondary official observations, deliberately isolated from release certificates.
No authentication or personal data. Official interactive pages use an isolated browser.
"""
from __future__ import annotations
import collections, concurrent.futures as cf
from . import federal,weekly,ettcheck,advisories,portal,registry_time,fts_scope
import http.client, socket, ssl, time, urllib.error, urllib.request
from .core import *
from . import crosscheck as cross, dailylog as dl, standby as public, sources
from .fetch import UA
from . import connection

MAX=3_000_000
FAILURE_TYPES = {
    'classification': 'customs.gov.ru', 'tax': 'publication.pravo.gov.ru',
    'gov': 'publication.pravo.gov.ru', 'documents': 'publication.pravo.gov.ru'
}
def failure(e):
    err = getattr(e,'reason',e)
    hint = str(err).lower()
    if isinstance(e,urllib.error.HTTPError) or hint.startswith('http '):return 'http'
    if isinstance(err,ssl.SSLError) or 'certificate' in hint or 'tls' in hint:return 'tls'
    if isinstance(err,socket.gaierror) or 'name resolution' in hint or 'nodename' in hint:return 'dns'
    if isinstance(err,TimeoutError) or 'timed out' in hint or 'timeout' in hint:return 'timeout'
    if isinstance(e,(OSError,http.client.HTTPException)) or 'urlerror' in hint:return 'connection'
    if isinstance(e,(ValueError,KeyError,TypeError)):return 'format'
    return 'other'

def primary_urls(at,items):
    g,t=sources.national_window(at)
    links=[r['evidence'] for r in items.values() if r.get('verification')=='file'
           and (r.get('evidence') or '').startswith(cross.FILES)]
    require(len(links)>=34 and re.fullmatch(re.escape(cross.FILES)+r'[0-9]{16}',links[0]),'Нет опорной ссылки РФ')
    out={'classification':sources.URLS['customs'],'tax':sources.russian_index_url('tax',t,at,1),
         'gov':sources.russian_index_url('gov',g,at,1),'documents':links[0]}
    for k,u in out.items():
        require(urllib.parse.urlsplit(official(u)).hostname==FAILURE_TYPES[k],'Чужой адрес основного источника')
    return out

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None

def _get(url, timeout, cap):
    end=time.monotonic()+timeout
    try:return _direct(url,timeout,cap)
    except urllib.error.URLError as e:
        if not isinstance(e.reason,ssl.SSLCertVerificationError) or os.environ.get('IMPORT_PRO_NO_CURL'):raise
        # On macOS a stock Python may lack the intermediate that the native trust store has.
        # No added roots, -k, redirects, proxy services, header logging or persistence.
        import subprocess,shutil
        curl=shutil.which('curl')
        if not curl:raise
        with tempfile.TemporaryDirectory() as td:
            target=P(td)/'source'
            timeout=int(end-time.monotonic())
            if timeout<1:raise TimeoutError() from None
            flags=['-q','--proto','=https','--silent','--fail','--max-time',str(timeout),
                   '--max-filesize',str(cap),'--user-agent',UA,'--header','Accept-Encoding: identity',
                   '--write-out','%{http_code}','--output',str(target),'--url',url]
            try:result=subprocess.run([curl]+flags,capture_output=True,timeout=timeout)
            except subprocess.TimeoutExpired:raise TimeoutError() from None
            if time.monotonic()>=end or result.returncode==28:raise TimeoutError() from None
            if result.returncode or result.stdout!=b'200':raise
            require(target.is_file() and 0<target.stat().st_size<=cap,'Неполный ответ')
            return target.read_bytes()

def _direct(url,timeout,cap):
    # Only callers below assemble the URL, never use a link from the network.
    req = urllib.request.Request(url,headers={'User-Agent':UA,'Accept-Encoding':'identity'},method='GET')
    opener=connection.opener(url,NoRedirect())
    started=time.monotonic()
    with opener.open(req,timeout=timeout) as f:
        require(f.status==200 and f.geturl()==url and f.headers.get('Content-Encoding','identity')=='identity',
                'Не прямой ответ на запрос')
        declared=f.headers.get('Content-Length')
        require(declared is None or (declared.isdigit() and 0<int(declared)<=cap),'Размер ответа вне допуска')
        data=bytearray()
        # The HTTPS socket timeout normally restarts on every read.
        # Apply only what remains, including the final read and chunk trailers.
        sock=getattr(getattr(getattr(f,'fp',None),'raw',None),'_sock',None)
        while len(data)<=cap:
            left=started+timeout-time.monotonic()
            if left<=0:raise TimeoutError()
            if sock is not None and getattr(f,'fp',None) is not None:sock.settimeout(left)
            part=f.read1(min(cap+1-len(data),65536))
            if time.monotonic()>=started+timeout:raise TimeoutError()
            if not part:break
            data.extend(part)
        require(0<len(data)<=cap and (declared is None or int(declared)==len(data)),'Неполный ответ')
        return bytes(data)

def group_reads(urls, task, pause=time.sleep):
    by_host=collections.defaultdict(list)
    for k,u in urls.items(): by_host[urllib.parse.urlsplit(u).hostname].append(k)
    def series(group):
        result={}
        for k in group:
            if result:pause(0.8)
            result[k]=task(k,urls[k])
        return result
    out={}
    with cf.ThreadPoolExecutor(max_workers=3) as pool:
        for data in pool.map(series,by_host.values()):out.update(data)
    return {k:out[k] for k in urls}

def timed_probes(urls, task, pause=time.sleep):
    """Only four fixed first-party URLs. Space starts, not completions.
    One slow portal endpoint must not impose its timeout on the next two.
    """
    require(0 < len(urls) <= 4 and set(urls)<=set(public.PRIMARY) and
            len(set(urls.values()))==len(urls) and all(
            urllib.parse.urlsplit(official(u)).netloc==FAILURE_TYPES[k] for k,u in urls.items()),
            'Неверный набор повторных запросов')
    hosts=set()
    pending={}
    with cf.ThreadPoolExecutor(max_workers=len(urls)) as pool:
        for key,url in urls.items():
            host=FAILURE_TYPES[key]
            if host in hosts:pause(.8)
            hosts.add(host)
            pending[key]=pool.submit(task,key,url)
        return {key:pending[key].result() for key in urls}


def recheck(data,items,attempt,fetch=_get,pause=time.sleep):
    """Only probe if *all* failures were transport failures at initial RF entry points.
    Any single recovered response requires the complete scan, in a new attempt,
    with its own dated receipts. No bytes or stamps here can be used for release.
    """
    if not data:return None
    dl.valid(data)
    if data['status']!='error' or not 1<=data['attempt']<attempt<=4:return None
    miss={k for k,v in data['steps'].items()if v['state']=='error'}
    if (not miss or not miss<=set(public.PRIMARY) or
        any(data['steps'][k]['reason']!='network' or data['steps'][k]['seen'] for k in miss)):return None
    table=primary_urls(data['day'],items)
    def probe(k,url):
        started=time.monotonic()
        try:
            got=fetch(url,12,50_000_000 if k=='documents' else 8_000_000)
            require(isinstance(got,bytes) and bool(got),'Пусто')
            return 'response'
        except Exception as e:
            if connection.preconnect(e):
                elapsed=round(time.monotonic()-started,1)
                print(f'{dl.TITLES[k]} · соединение не установлено за {elapsed} с. Данные не получены.',flush=True)
            return failure(e)
    outcomes=timed_probes({k:table[k] for k in public.PRIMARY if k in miss},probe,pause)
    return dict(attempt=attempt,at=now(),outcomes=outcomes)

def later(home,since,at,attempt,probes,items):
    """A missed entry point is not a new observation of the other 11 sections."""
    if attempt<2 or probes is None:return False
    data=dl.last_report(home)
    if not data or data['day']!=at or data['started']<since or at!=today():return False
    p=recheck(data,items,attempt)
    if not p or dl.at_day(p['at'])!=at:return False
    probes.append(p)
    print('Повторная проверка · '+str(attempt)+' · '+text(p['outcomes']),flush=True)
    # TLS, format changes and HTTP errors may mean the host has recovered.
    # Fall through to the normal complete verification in all uncertain cases.
    return all(v in ('dns','timeout','connection') for v in p['outcomes'].values())

def _date_ru(s):
    return dt.datetime.strptime(s,'%d.%m.%Y').date().isoformat()
def _laws(doc):
    return federal.title_rows(doc)
def _cabinet(doc,k):
    selected='11'if k=='decrees'else'43'
    what='Постановление'if k=='decrees'else'Распоряжение'
    # The Ministry uses both a checkbox list and a select widget. Its
    # data-id values are ordinals, not the TYPE_ID_4 identifiers. Accept only
    # one unambiguous, enabled selection and still verify every result title.
    boxes=doc.xpath('//input[@name="TYPE_ID_4[]" and @checked]')
    menus=doc.xpath('//select[@name="TYPE_ID_4[]"]')
    problem='Фильтр Минфина снят'
    if menus:
        require(len(menus)==1 and not boxes and menus[0].get('disabled') is None,problem)
        active=menus[0].xpath('.//option[@selected]')
        require(len(active)==1 and active[0].get('value')==selected and
                active[0].get('disabled') is None and not active[0].xpath('ancestor::optgroup[@disabled]') and
                not active[0].xpath('ancestor::fieldset[@disabled]') and
                len(menus[0].xpath('.//option[@value=$key]',key=selected))==1 and
                sources.label(active[0]) in (what+' Правительства Российской Федерации',
                                             what+' Правительства РФ'),problem)
    else:
        require(len(boxes)==1 and boxes[0].get('value')==selected and
                boxes[0].get('disabled') is None and boxes[0].get('type','checkbox') in ('checkbox','radio')
                and not boxes[0].xpath('ancestor::fieldset[@disabled]'),problem)
    rows={}
    for a in doc.xpath('//a[@class="document_title"]'):
        title=sources.label(a)
        h=re.fullmatch(r'/ru/document\?id_4=([0-9]+)-[^?/#\s]+',a.get('href')or'')
        require(h and h[1] not in rows and title.startswith((what+' Правительства Российской Федерации ',what+' Правительства РФ ')),
                'Состав подборки Правительства изменился')
        pub=[sources.label(m) for m in a.getparent().xpath('.//span[@class="date"]')]
        d=next((v.split(':',1)[1].strip() for v in pub if v.startswith('Опубликовано:')),None)
        require(d,'Дата размещения не определена')
        rows[h[1]]=(_date_ru(d),title)
    require(8<=len(rows)<=100,'Неполная подборка Правительства')
    return rows
def _fns(doc,k):
    name='Налог на добавленную стоимость' if k=='vat' else 'Акцизы'
    titles=doc.xpath('//h1')
    require(len(titles)==1 and sources.label(titles[0]).startswith(name),'Страница другого налога')
    root=doc.xpath('//div[contains(concat(" ",normalize-space(@class)," ")," page-content__center ")]')
    require(len(root)==1,'Нет текста ФНС')
    headers=[sources.label(h)for h in root[0].xpath('.//h2')]
    items=['Налогообложение НДС','Вычеты','Льготы'] if k=='vat' else ['Плательщики акцизов','Ставки акциза','Уплата акциза']
    require(all(t in headers for t in items) and 5<=len(headers)<=60,'Не все разделы ФНС прочитаны')
    parts=root[0].xpath('.//text()[not(ancestor::script) and not(ancestor::style) and not(ancestor::noscript) and not(ancestor::select) and not(ancestor::textarea) and not(ancestor::button)]')
    body=sources.clean(' '.join(parts))
    require(4500<len(body)<400000 and 'ввоз' in body.lower(),'Выдача ФНС неполна')
    return len(headers),digest([headers,body]),None

def parse(k,buf,at):
    require(0<len(buf)<=MAX and k in public.SOURCES,'Неизвестная подборка')
    doc=sources.dom(buf)
    if k in ('vat','excise'):return _fns(doc,k)
    rows=_laws(doc)if k=='laws'else _cabinet(doc,k)
    last=max(v[0]for v in rows.values())
    require(last<=day(at),'Подборка из будущего')
    return len(rows),digest(rows),last
def observations(at,earlier=None,fetch=_get,pause=time.sleep):
    earlier=earlier or {}
    def one(k,url):
        try:
            # Retry only a dropped connection once. Never retry an invalid format or new host.
            try:body=fetch(url,12,MAX)
            except (OSError,http.client.HTTPException) as exc:
                if failure(exc) not in ('timeout','connection'):raise
                pause(2)
                body=fetch(url,18,MAX)
            n,fingerprint,last=parse(k,body,at)
            prior=earlier.get(k,{}).get('content')
            require(prior is None or public.stamp(prior),'Непроверенное предыдущее наблюдение')
            return dict(state=('first' if prior is None else 'same'if prior==fingerprint else 'changed'),
                        at=now(),fault=None,raw=sha(body),content=fingerprint,rows=n,latest=last)
        except Exception as exc:
            return dict(state='noData',at=now(),fault=failure(exc),raw=None,content=None,rows=None,latest=None)
    return group_reads({k:v[1]for k,v in public.SOURCES.items()},one,pause)

def practice(home,report,book,ref,*,match=None):
    """Cryptographically bind the reconstructed book to the same scan and all official pages."""
    from . import supplement as sx, practice_delta, nsi
    if report['steps']['practice']['state']!='ok':return None
    at=report['day']
    meta=report['layers']['practice']
    require(meta['asOf']==at,'Дата практики не совпадает')
    trace=dl.check_trace(decode(gzip.decompress(dl.read_layer(home,report['trace'],'checks'))),report)
    patch=decode(gzip.decompress(dl.read_layer(home,meta,'practice')))
    require(patch['sha256']==meta['content'],'Другая редакция практики')
    anchor=sx.nsi_base()
    ns=practice_delta.restore(anchor,patch)
    expected=sorted((nsi.endpoint(num,when,method,offset),fingerprint,t)
                    for num,when,method,offset,fingerprint,t in ns['proof']if when==at)
    actual=sorted((u,h,t) for u,h,status,t in trace['sources']['practice'])
    require(expected and expected==actual and any('/1999/' in url for url,h,t in actual)
            and report['steps']['practice']['count']==ns['scope'][at]['records'],
            'Нет всех квитанций российского раздела практики')
    summary=cross.russian_practice(ns,at,book,ref)
    if match is not None:
        from . import fts_alignment
        rows=fts_alignment.build(anchor,ns,report,book,ref,summary)
        if rows is not None:match.update(rows)
    return summary

def archive_note(ref):
    return dict(date=ref['asOf'],pin=cross.PIN,books=len(ref['books']),pdf=len(ref['pdf']),
                pages=sum(v['pages'] for v in ref['pdf'].values()),
                rows=sum(v['rows'] for v in ref['books'].values()),tax=ref['titles']['tax']['rows'],
                gov=ref['titles']['gov']['rows'])

def diagnoses(home,report):
    failed={k:v['reason']for k,v in report['steps'].items()if k in public.PRIMARY and v['state']=='error'}
    result={k:'format' if v=='format' else 'other'for k,v in failed.items()}
    for p in sorted((P(home)/'errors').glob('*.json'),reverse=True):
        try:
            r=read(p)
            if not report['started']<=r['timestamp']<=report['at']:continue
            for e in r['events']:
                if e.get('error'):
                    u=urllib.parse.urlsplit(e['url'])
                    if u.netloc=='publication.pravo.gov.ru':
                        k='gov'if u.path=='/search/government'else'tax'if u.path=='/search/'else'documents'
                    elif u.netloc=='customs.gov.ru':k='classification'
                    else:continue
                    if k in result:result[k]=failure(e['error'])
            break
        except (ValueError,TypeError,KeyError,OSError):continue
    return result
def build(home,log,base,probes,earlier=None,fetch=_get,pause=time.sleep,week_reader=weekly.inspect,*,reading_end=None):
    dl.valid(log)
    anchor=cross.reference()
    require(digest(base)==log['head'] and log['day']==today(),'Опора не из этой проверки')
    note=archive_note(anchor)
    match={}
    try:detail=practice(home,log,base['classification'],anchor,match=match)
    except (Refuse,ValueError,TypeError,KeyError,OSError,IndexError):
        print('Сверка ФТС с ЕЭК отложена. Проверьте опись и все страницы НСИ.',flush=True)
        detail=None
    front=[]
    def remember(url,timeout,maximum):
        blob=fetch(url,timeout,maximum)
        if url==federal.BASE:front.append(blob)
        return blob
    sources_seen=observations(log['day'],earlier,remember,pause)
    first=front[-1] if front and sources_seen['laws']['raw']==sha(front[-1])else None
    taxes=federal.read(log['day'],log['steps'],first,fetch,pause,failure,
                       budget=federal.print_budget(reading_end))
    issue=weekly.signal(log["steps"],log["day"],week_reader)
    report=dict(format=public.VERSION,head=log['head'],day=log['day'],report=digest(log),
           primary=diagnoses(home,log),probes=probes,sources=sources_seen,taxBackup=taxes,
           archive=note,comparison=detail,weekly=issue,officialRelease=False)
    if detail and match:
        from . import fts_alignment
        report['ftsMatch']=match
        print(fts_alignment.describe(match),flush=True)
    extra=ettcheck.build(home,log)
    if extra is not None:report['tariff']=extra
    watch=advisories.observe(home,log,fetch,pause,now)
    if watch is not None:report['watch']=watch
    books=fts_scope.evidence(home,log)
    if books is not None:report['ftsScope']=books
    clock=registry_time.evidence(home,log)
    if clock is not None:report['nsiTime']=clock
    comparison=portal.evidence(home,log)
    if comparison is not None:report['portal']=comparison
    report['levels']=public.levels(report,log)
    return public.check(report,log)

def previous_sources(history,journal):
    """Compare with each last successful observation, even if one day was unavailable."""
    result={}
    for row in reversed(history):
        src=row.get('reserve') or {}
        if (row.get('action')!='update' or src.get('format')!=public.VERSION or
            src.get('report')!=(row.get('cloud',{}).get('checked')or{}).get('stamp')
            or not isinstance(src.get('sources'),dict)):continue
        for k,val in src['sources'].items():
            if (k in public.SOURCES and k not in result and val.get('state')in ('same','first','changed')
                and public.stamp(val.get('content')) and val['at']<=journal['started']):
                result[k]={'content':val['content']}
        if len(result)==len(public.SOURCES):break
    return result

def verify_comparison(home,report,claimed,rows=None):
    """Do this before upload on the full runner. No office software or online checks here."""
    from .release import Store
    base=Store(home).active()
    require(base and digest(base)==report['head'],'Нет редакции для сравнения практики')
    match={} if rows is not None else None
    derived=practice(home,report,base['classification'],cross.reference(),match=match)
    require(match==rows,'Не совпадает построчная сверка российского раздела ЕАЭС')
    require(derived is not None and derived==claimed,'Сверка ФТС не совпала с подтверждёнными страницами ЕЭК')

def validate_entry(home,entry,report,history,began):
    """The public report must be explainable by this run or an unchanged prior deployment."""
    details=public.check(entry['reserve'],report)
    require(all(x['at']<=entry['at'] for x in details['sources'].values()) and
            all(x['at']<=entry['at'] for x in details['probes']),'Наблюдение из будущего')
    if 'watch' in details:
        require(details['watch']['at']<=entry['at'],'Наблюдение документов из будущего')
    if 'portal' in details:
        require(details['portal']['at']<=entry['at'],'Сверка портала из будущего')
    if 'readingWatch' in details:
        require(details['readingWatch']['at']<=entry['at'],'Сверка подборки из будущего')
    if entry['action']=='redeploy':
        archived=next((v.get('reserve')for v in reversed(history)
                       if (v.get('reserve')or{}).get('report')==details['report']),None)
        require(archived==details,'Повторная публикация изменила исходное наблюдение')
    else:
        ettcheck.validate(home,report,details.get('tariff'))
        advisories.validate(home,report,details.get('watch'))
        require(fts_scope.evidence(home,report)==details.get('ftsScope'),fts_scope.BAD)
        require(registry_time.evidence(home,report)==details.get('nsiTime'),'Изменилась отметка даты реестра ЕАЭС')
        require(portal.evidence(home,report)==details.get('portal'),'Не совпадает сверка открытых публикаций')
        from . import bulletin_watch
        require(bulletin_watch.evidence(home,report,details.get('portal'))==details.get('readingWatch'),bulletin_watch.BAD)
        if 'portal' in details:
            require(began<=details['portal']['begin'],'Сверка публикаций из другого запуска')
        if 'watch' in details:
            require(began<=details['watch']['at'],'Свидетельство предыдущего запуска')
        case=(details.get('tariff') or {}).get('case150') or {}
        if case.get('at'):
            require(began<=case['at']<=entry['at'],'Решение ЕЭК проверено за пределами запуска')
        previous=previous_sources(history,report)
        for k,v in details['sources'].items():
            if v['state']=='noData':continue
            old=previous.get(k,{}).get('content')
            require(v['state']==('first' if old is None else 'same' if old==v['content'] else 'changed'),
                    'Метка изменения не соответствует предыдущему наблюдению')
        last=entry.get('attempt',report['attempt'])
        require(public.number(last,report['attempt'],4),'Неверная попытка оператора')
        rest=set(range(report['attempt']+1,last+1))
        for item in details['probes']:
            i=item['attempt']
            require(began<=item['at']<=report['at'] and i<=last,'Повторный запрос относится к другой попытке')
            if i<=report['attempt']:
                require(item['at']<=report['started'],'Повторный запрос сделан после старта новой сверки')
                continue
            public.check_outage(report, item)
            rest.discard(i)
        require(not rest,'Неполная история повторов')
    if details['comparison'] is not None:
        verify_comparison(home,report,details['comparison'],details.get('ftsMatch'))
