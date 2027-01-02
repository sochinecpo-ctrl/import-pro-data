"""Additional comparison on an open publication channel. Never a financial input.

Only fixed public searches and registered PDF numbers may be read. The reader is
independent of Download, has no credentials, follows no redirect and cannot put
anything in the HTTPS cache. A matching archive proves identity of old bytes,
not completeness of a search. An unexpected document is never parsed as PDF.
"""
from __future__ import annotations
import time,urllib.request,urllib.parse,urllib.error
from .core import P,day,read,put,now,sha,digest,raw,dt,re,require,Refuse
from .dailylog import at_day,canonical_time,HEX
from .federal import national_window

BASE='http://publication.pravo.gov.ru'
TLS='https://publication.pravo.gov.ru'
DOC='/file/pdf?eoNumber='
FORMAT='ru-publication-watch/1'
KEYS=('tax','gov','documents')
BAD='Неполное или несогласованное наблюдение за публикациями РФ'
AMENDMENTS=40
UNNAMED=100
LIMIT=4_000_000
HARD=32_000_000
SAMPLE=6
def num(n,lo,hi):return type(n)is int and lo<=n<=hi
def valid_hash(h):return type(h)is str and HEX.fullmatch(h) is not None
def fields(d,names):require(type(d)is dict and set(d)==set(names.split()),BAD)
def start(k,d):return national_window(d)[int(k=='tax')]
def stamp(q):
    require(type(q)is str and re.fullmatch('0001[0-9]{12}',q),BAD)
    return day(q[4:8]+'-'+q[8:10]+'-'+q[10:12])
def identity(log):
    return digest({k:log[k]for k in ('started','attempt','day','steps','trace','head')})
def file(home,log):return P(home)/'runs'/('publication-'+identity(log)+'.json.gz')
def scope(log):
    return [k for k in KEYS if log['steps'][k]['state']=='error'and log['steps'][k]['reason']=='network'
            and log['steps'][k]['seen']==0]
def eligible(log,events,anchor):
    """Use the optional reference only for transport timeouts. Never for a TLS/auth error."""
    from .sources import russian_index_url
    result=[]
    for key in scope(log):
        if key=='documents':allowed={TLS+DOC+k for k in anchor['pdf']}
        else:allowed={russian_index_url(key,start(key,log['day']),log['day'],1)}
        matching=[x for x in events if x.get('url')in allowed and x.get('error')]
        if len(matching)==1 and not matching[0].get('mixedFailure') and re.fullmatch(r'(?:URLError <urlopen error (?:timed out|\[Errno (?:60|110)\] (?:Operation|Connection) timed out)>|(?:socket\.timeout|TimeoutError) timed out)',matching[0]['error']):
            result.append(key)
    return result

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):return None

def addresses(k,d,p=1):
    from .sources import russian_index_url
    require(k in ('gov','tax') and num(p,1,32),BAD)
    q=russian_index_url(k,start(k,d),d,p)
    require(q.startswith(TLS+'/search/'),BAD)
    return q

def wait_for_entry(path,limit):
    # Full-text search can spend much longer preparing headers than a PDF.
    return min(32 if path.startswith('/api/Documents?') else 27 if path.startswith('/search/') else 12,limit)

def issue(ex):
    """Use a fixed vocabulary. Never log a URL, body or server message."""
    if isinstance(ex,urllib.error.HTTPError):
        return ('HTTP '+str(ex.code) if num(ex.code,400,599) else 'HTTP'),False
    cause=ex.reason if isinstance(ex,urllib.error.URLError) else ex
    if isinstance(cause,TimeoutError):return 'время ожидания',True
    if isinstance(cause,ConnectionResetError):return 'соединение сброшено',True
    if isinstance(cause,OSError):return 'нет соединения',False
    if isinstance(ex,(ValueError,KeyError,TypeError)):return 'содержание ответа не прошло проверку',False
    return 'не удалось получить список',False

def get(path,cap,end):
    """No redirects, proxy, cookies, referrer, dynamic host or file content execution."""
    from .crosscheck import reference
    require(type(path)is str and 2<len(path)<650 and path.isascii()and not re.search(r'[\s#\\]',path),BAD)
    if path.startswith(DOC):
        key=path[len(DOC):]
        pin=reference()['pdf'].get(key)
        if pin:
            expected=pin['bytes']
        else:
            # The pinned reading list belongs to a separate observation. It
            # cannot extend the mandatory 34-file payment inventory.
            from .bulletin_watch import locked
            other=locked(extended=key.startswith(('000120261229','000120261230','000120261231'))).get(key)
            if other:
                expected=other[2]
            else:
                from . import tax_watch
                law=tax_watch.locked().get(key)
                require(law,BAD)
                expected=law[1]
        require(cap==expected and num(cap,1,HARD),BAD)
    elif path.startswith('/api/Documents?'):
        from . import portal_json as channel
        require(cap==LIMIT, BAD)
        channel.allowed(path)
    else:
        require(cap==LIMIT and path.startswith('/search/'),BAD)
        params=urllib.parse.parse_qs(urllib.parse.urlsplit(path).query,keep_blank_values=True,strict_parsing=True,max_num_fields=12)
        k='gov'if path.startswith('/search/government?')else'tax'
        z=params['PublishDateTo'][0].split('.')
        d=day('-'.join(reversed(z)))
        require(addresses(k,d,int(params['index'][0]))==TLS+path,BAD)
    url=BASE+path
    require(urllib.parse.urlsplit(url).netloc=='publication.pravo.gov.ru',BAD)
    op=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    q=urllib.request.Request(url,headers={'Accept-Encoding':'identity','User-Agent':'ImportPRO/2.7 (public document comparison)'})
    limit=transfer_window(cap if path.startswith(DOC) else 0,end-time.monotonic())
    require(limit>1,BAD)
    deadline=time.monotonic()+limit
    with op.open(q,timeout=wait_for_entry(path,limit)) as rx:
        require(rx.status==200 and rx.url==url and rx.headers.get('Content-Encoding','identity').lower()=='identity',BAD)
        rawsize=rx.headers.get_all('Content-Length')or[]
        require(not rawsize or len(rawsize)==1 and rawsize[0].isdigit()and num(int(rawsize[0]),1,cap),BAD)
        body=bytearray()
        sock=getattr(getattr(getattr(rx,'fp',None),'raw',None),'_sock',None)
        while time.monotonic()<deadline:
            left=deadline-time.monotonic()
            if left<=0:raise TimeoutError()
            if sock is not None and getattr(rx,'fp',None)is not None:sock.settimeout(min(30,left))
            block=rx.read1(min(131072,cap+1-len(body)))
            if time.monotonic()>deadline:raise TimeoutError()
            if not block:
                require(body and(not rawsize or len(body)==int(rawsize[0])),BAD)
                return bytes(body)
            body.extend(block)
            require(len(body)<=cap,BAD)
    raise TimeoutError('Истекло время сверки')

def catalogue(k,d,obtain):
    from .sources import russian_publications,domestic_topic
    pages=[]
    class Search:
        def get(self,url):
            require(url==addresses(k,d,len(pages)+1),BAD)
            data=obtain(url[len(TLS):],LIMIT)
            require(type(data)is bytes and 0<len(data)<=LIMIT,BAD)
            pages.append(sha(data))
            class Batch:
                def read(self):return data
            return Batch()
    names=russian_publications(Search(),start(k,d),d,k)
    require(0<len(names)<=6400 and (len(names)+199)//200==len(pages),BAD)
    for num1,name in names.items():
        require(start(k,d)<=stamp(num1)<=d and 1<=len(name)<=4000 and '<'not in name and '>'not in name,BAD)
    return {'pages':pages,'titles':{n:[sha(s.encode()),domestic_topic(k,s)]for n,s in names.items()}}

def section(k,d,part,old):
    fields(part,'pages titles')
    ids=part['titles'];pages=part['pages']
    require(type(pages)is list and type(ids)is dict and num(len(ids),1,6400)
            and len(pages)==(len(ids)+199)//200 and all(valid_hash(z)for z in pages)and len(set(pages))==len(pages),BAD)
    key=start(k,d)
    before={n:v for n,v in old[k].items()if key<=stamp(n)<=d}
    for n,v in ids.items():
        require(key<=stamp(n)<=d and type(v)is list and len(v)==2 and valid_hash(v[0]) and num(v[1],int(k=='tax'),1 if k=='tax'else 3),BAD)
    extra=set(ids)-before.keys()
    gone=set(before)-ids.keys()
    changed={n for n in before.keys() & ids.keys()if before[n]!=ids[n][0]}
    flags=sorted(n for n in extra|changed if ids[n][1]==1)
    changes=sorted(n for n in extra|changed if ids[n][1]==2)
    unnamed=sorted(n for n in extra|changed if ids[n][1]==3)
    same=len(before)-len(gone)-len(changed)
    return dict(count=len(ids),fromDay=key,lastDay=max(map(stamp,ids)),pages=len(pages),
                same=same,added=len(extra),modified=len(changed),missing=len(gone),alerts=len(flags),
                amendments=len(changes),checkIds=changes[:AMENDMENTS],
                untitled=len(unnamed),untitledIds=unnamed[:UNNAMED],
                sample=flags[:SAMPLE],listing=digest({n:v[0]for n,v in ids.items()}))

def archive_budget(attempt,seconds):
    """Borrow time only from the first pending retry. Leave three minutes free.

    Never add a minute to a scan that is not already waiting for the
    domestic retry. A missing receipt, late scan or clock jump keeps the
    original 12 minute limit. Only the pinned files may use the spare time.
    """
    if type(attempt)is not int or attempt!=1 or type(seconds)is not int or not 0<=seconds<3600:
        return 720
    return min(1200,max(720,seconds-180))


def transfer_window(cap,remaining):
    """At most four minutes for a large pinned file, inside the shared deadline."""
    # A fixed 100 s limit could stop healthy 17 and 21 MB responses at
    # roughly 170 KiB/s, then skip all twelve following publications.
    window=min(240,max(45 if cap<=LIMIT else 100,20+(cap+95999)//96000))
    return min(window,remaining)


def documents(obtain,ref,announce,*,can_repeat=lambda:False,pause=time.sleep):
    """Verify the small publications first and repeat transient misses only.

    Once we have bytes for a number they are final for this observation,
    including a mismatch. No late response can replace an earlier digest.
    """
    out={};misses=0;retry=[]
    numbers=sorted(ref['pdf'],key=lambda n:(ref['pdf'][n]['bytes'],n))
    def read_one(n):
        stamp(n)
        size=ref['pdf'][n]['bytes']
        require(num(size,1,HARD) and n not in out,BAD)
        data=obtain(DOC+n,size)
        require(type(data)is bytes and 0<len(data)<=size,BAD)
        out[n]=[len(data),sha(data)]
    for i,n in enumerate(numbers,1):
        try:
            read_one(n)
            misses=0
        except Exception as exc:
            why,temporary=issue(exc)
            announce('Сверка архива РФ · файл '+str(i)+' из '+str(len(numbers))+' · '+why)
            if temporary:retry.append(n)
            misses+=1
            if misses>=2:break
        if i%10==0:announce('Сверка архива РФ · просмотрено '+str(i)+' из '+str(len(numbers)))
    if retry and out and misses<2 and can_repeat():
        pause(5)
        announce('Сверка архива РФ · повторяем только прерванные загрузки')
        for n in retry:
            if not can_repeat():break
            try:
                read_one(n)
                misses=0
            except Exception as exc:
                announce('Сверка архива РФ · повтор · '+issue(exc)[0])
                misses+=1
                if misses>=2:break
    return out

def inventory(rows,ref):
    pins=ref['pdf']
    require(type(rows)is dict and set(rows)<=set(pins) and len(pins)==34,BAD)
    same=pages=bytes_ok=0
    for n,v in rows.items():
        pin=pins[n]
        require(type(v)is list and len(v)==2 and num(v[0],1,pin['bytes']) and valid_hash(v[1]),BAD)
        if v==[pin['bytes'],pin['sha256']]:
            same+=1;pages+=pin['pages'];bytes_ok+=pin['bytes']
    return dict(total=len(pins),equal=same,changed=len(rows)-same,unread=len(pins)-len(rows),
                pages=pages,bytes=bytes_ok,body=digest(rows))

def stable_read(k,d,first,obtain):
    """Require a matching pair of complete observations. Never mix pages or titles."""
    prior=first
    for n in (2,3):
        current=catalogue(k,d,obtain)
        if prior['titles']==current['titles']:
            return current,dict(scans=n,previous=prior['pages'],matched=digest(prior['titles']))
        prior=current
    raise Refuse('Список публикаций меняется во время чтения')

def valid_path(path):
    # Start with HTML. A timeout permits only one switch to the remaining
    # format, on the first or second pass, never after two unequal lists.
    return type(path)is list and path in (['html','json'],['json','json'],['html','html'],
                                          ['html','json','html'],['html']*3,['json']*3)


def check_pairs(record):
    # Older privately archived observations have one scan. They can still be
    # checked against their original receipt, never described as a double read.
    if 'pairs' not in record:return
    pairs=record['pairs']
    ok={k for k,v in record['sections'].items() if k in ('tax','gov') and v is not None}
    require(type(pairs)is dict and set(pairs)==ok,BAD)
    for k,stamp in pairs.items():
        fields(stamp,'scans previous matched'+(' formats' if 'formats' in stamp else ''))
        if 'formats' in stamp:
            formats=stamp['formats']
            require(valid_path(formats) and len(formats)==stamp['scans'], BAD)
        item=record['sections'][k]
        proof=stamp['previous']
        require(num(stamp['scans'],2,3) and type(proof)is list
                and len(proof)==len(item['pages'])==len(set(proof))
                and all(valid_hash(z)for z in proof) and stamp['matched']==digest(item['titles']),BAD)

def reconcile(record,log,ref,old):
    fields(record,'link begin at sections'+(' pairs'if 'pairs'in record else '')+(' taxCopies'if 'taxCopies'in record else ''))
    require(record['link']==identity(log),BAD)
    sections=record['sections']
    require(type(sections)is dict and sections and set(sections)<=set(scope(log)),BAD)
    view={}
    for k,v in sections.items():
        if k=='documents':view[k]=inventory(v,ref)
        elif v is None:view[k]=None
        else:
            rule=ref['titles'][k]
            require(digest(old[k])==rule['fingerprint']and len(old[k])==rule['rows'],BAD)
            view[k]=section(k,log['day'],v,old)
    check_pairs(record)
    obj=dict(format=FORMAT,method='http',authority=False,link=record['link'],begin=record['begin'],at=record['at'],
             sections=view,receipt=digest(record))
    channels={k:proof['formats'] for k,proof in record.get('pairs',{}).items() if 'formats' in proof}
    if channels:obj['formats']=channels
    if 'taxCopies' in record:
        from . import tax_watch as tw
        require('tax' in record.get('pairs',{}) and view.get('tax'),BAD)
        tw.compare(record['taxCopies'],view['tax'],sections['tax']['titles'])
        obj['taxCopies']=record['taxCopies']
    check(obj,log)
    return obj

def check(obj,log):
    """Validate only a bounded display receipt. Also runs on the standard-library-only Pages job."""
    fields(obj,'format method authority link begin at sections receipt'+(' taxCopies'if 'taxCopies'in obj else '')+(' formats'if 'formats'in obj else ''))
    require(obj['method']=='http' and obj['format']==FORMAT and obj['authority']is False
            and obj['link']==identity(log) and valid_hash(obj['receipt']) and log['status']=='error'
            and at_day(obj['begin'])==at_day(obj['at'])==log['day']
            and canonical_time(log['started'])<=canonical_time(obj['begin'])<=canonical_time(obj['at']),BAD)
    view=obj['sections']
    require(type(view)is dict and view and set(view)<=set(scope(log)),BAD)
    if 'formats' in obj:
        paths=obj['formats']
        require(type(paths)is dict and paths and set(paths)=={k for k in ('gov','tax') if view.get(k)},BAD)
        require(all(valid_path(v) for v in paths.values()),BAD)
    for k,v in view.items():
        if k=='documents':
            fields(v,'total equal changed unread pages bytes body')
            require(num(v['total'],34,34) and all(num(v[q],0,34)for q in ('equal','changed','unread'))
                    and v['equal']+v['changed']+v['unread']==34 and num(v['pages'],v['equal'],656)
                    and num(v['bytes'],v['equal'],83865818) and valid_hash(v['body']),BAD)
            require((v['equal']==0)==(v['pages']==0)==(v['bytes']==0)and
                    (v['equal']==34)==(v['pages']==656)==(v['bytes']==83865818),BAD)
            continue
        if v is None:continue
        fields(v,'count fromDay lastDay pages same added modified missing alerts sample listing amendments checkIds untitled untitledIds')
        cap={'gov':1093,'tax':9}[k]
        require(valid_hash(v['listing']) and num(v['count'],1,6400)and num(v['pages'],1,32)
                and v['pages']==(v['count']+199)//200 and v['fromDay']==start(k,log['day'])
                and v['fromDay']<=day(v['lastDay'])<=log['day'] and num(v['same'],0,cap)and num(v['missing'],0,cap)
                and num(v['added'],0,v['count'])and num(v['modified'],0,cap) and num(v['alerts'],0,v['added']+v['modified'])
                and v['count']==v['same']+v['added']+v['modified'] and v['same']+v['modified']+v['missing']<=cap
                and (k!='tax'or v['alerts']==v['added']+v['modified']),BAD)
        require(num(v['amendments'],0,v['added']+v['modified']-v['alerts']),BAD)
        changes=v['checkIds']
        require(type(changes)is list and len(changes)==min(AMENDMENTS,v['amendments']) and all(
               v['fromDay']<=stamp(q)<=v['lastDay']for q in changes)and changes==sorted(set(changes)),BAD)
        require(num(v['untitled'],0,v['added']+v['modified']-v['alerts']-v['amendments']),BAD)
        unnamed=v['untitledIds']
        require(type(unnamed)is list and len(unnamed)==min(UNNAMED,v['untitled']) and all(
               v['fromDay']<=stamp(q)<=v['lastDay'] for q in unnamed)and unnamed==sorted(set(unnamed))
               and not set(unnamed)&set(changes),BAD)
        ids=v['sample']
        require(type(ids)is list and len(ids)==min(SAMPLE,v['alerts']) and all(
               v['fromDay']<=stamp(q)<=v['lastDay']for q in ids) and ids==sorted(set(ids))and not set(ids)&(set(changes)|set(unnamed)),BAD)
    if 'taxCopies' in obj:
        from . import tax_watch as tw
        require(view.get('tax') and view['tax']['fromDay']<=tw.SIGNED<=view['tax']['lastDay'],BAD)
        tw.compare(obj['taxCopies'],view['tax'])
    return obj

def capture(home,log,events,*,reader=get,clock=time.monotonic,pause=time.sleep,current=now,announce=None,budget=720,spare=0,dual=False):
    from .crosscheck import reference
    if log['status']!='error' or not scope(log):return None
    ref=reference()
    which=eligible(log,events,ref)
    if not which:return None
    require(num(spare,0,480) and (not spare or (budget==720 and log['attempt']==1)),BAD)
    end=clock()+budget
    if announce is None:announce=lambda msg:print(msg,flush=True)
    pieces={}
    record=dict(link=identity(log),begin=current(),sections=pieces)
    require(at_day(record['begin'])==log['day'],BAD)
    failures=0
    def obtain(path,cap):
        nonlocal failures
        require(clock()+2<end and failures<3,BAD)
        pause(1.1)
        require(clock()<end,BAD)
        try:
            result=reader(path,cap,end)
            require(type(result)is bytes and 0<len(result)<=cap and clock()<=end,BAD)
        except Exception:
            failures+=1
            raise
        failures=0
        return result
    announce('Портал РФ · HTTPS не ответил. Сверяем открытые указатели и ранее подтверждённые файлы отдельно от расчёта.')
    if dual:
        from . import portal_json
        record['pairs']={}
    for k in which:
        if k=='documents':pieces[k]={}
        elif dual:
            label=portal_json.LABEL[k]
            try:
                part,pair=portal_json.compare(k, log['day'], obtain, announce,
                    lambda:failures<3 and clock()+70<end)
            except Exception as exc:
                pieces[k]=None
                why,_=issue(exc)
                announce(label+' · '+why+'. Не получены два совпадающих списка.')
            else:
                pieces[k]=part
                record['pairs'][k]=pair
                modes=' + '.join(a.upper()for a in pair['formats'][-2:])
                announce(label+' · '+modes+' · совпали номера и заголовки, записей '+
                         str(len(part['titles']))+'. Только для сверки по HTTP.')
        else:
            label='Налоговые законы'if k=='tax'else'Акты Правительства'
            pieces[k]=None
            for n in (1,2):
                try:
                    pieces[k]=catalogue(k,log['day'],obtain)
                    break
                except Exception as exc:
                    why,transient=issue(exc)
                    again=n==1 and transient and failures<3 and clock()+65<end
                    announce(label+' · первое чтение, попытка '+str(n)+' · '+why+
                             ('. Через 5 секунд читаем заново с первой страницы.' if again
                              else '. Раздел оставлен непроверенным.'))
                    if not again:break
                    pause(5)
    if not dual:record['pairs']={}
    for k in (() if dual else ('tax','gov')):
        first=pieces.get(k)
        if first is None:continue
        label='Налоговые законы'if k=='tax'else'Акты Правительства'
        try:
            second,pair=stable_read(k,log['day'],first,obtain)
        except Exception as exc:
            pieces[k]=None
            why,_=issue(exc)
            announce(label+' · повторное чтение · '+why+'. Нет двух совпадающих списков. Раздел оставлен непроверенным.')
        else:
            record['pairs'][k]=pair
            pieces[k]=second
            announce(label+' · совпали два последовательных списка, чтений '+str(pair['scans'])+
                     ', записей '+str(len(second['titles']))+'. Без переноса в расчёт.')
    if pieces.get('tax'):
        from . import tax_watch as tw
        part=pieces['tax']
        expected=section('tax',log['day'],part,read_locks())
        if tw.selected(expected):
            copies=tw.observe(part['titles'],expected,obtain)
            record['taxCopies']=copies
            results=tw.compare(copies,expected,part['titles'])
            announce('Новые налоговые публикации · файлы совпали с архивными копиями по HTTP — '+
                     str(list(results.values()).count('same'))+' из '+str(len(results))+'. Без изменения ставок.')
    # Complete both list reads and the tax comparison before the heavy
    # transfers. A slow PDF cannot consume the budget for those checks.
    if 'documents' in pieces:
        if spare and clock()<end:
            end+=spare
            announce('Сверка архива РФ · используем до '+str(spare)+' с из паузы перед повтором. Срок следующего обращения не меняется.')
        pieces['documents']=documents(obtain,ref,announce,
            can_repeat=lambda:failures<2 and clock()+12<end,pause=pause)
    record['at']=current()
    if at_day(record['at'])!=log['day']:return None
    obj=reconcile(record,log,ref,read_locks())
    put(file(home,log),record,immutable=True,private=True)
    for line in lines(obj):announce(line)
    return obj

def read_locks():
    from .core import ROOT
    return read(ROOT/'data/published-locks.json.gz')['rf']
def evidence(home,log):
    from .crosscheck import reference
    path=file(home,log)
    if not path.exists():return None
    require(path.is_file()and not path.is_symlink() and 1<=path.stat().st_size<=2_000_000,BAD)
    return reconcile(read(path),log,reference(),read_locks())

def lines(obj):
    result=['Сверка по HTTP. Подтверждаем только совпадение с архивом. Новые записи требуют проверки по защищённому каналу.']
    for k,z in obj['sections'].items():
        label={'gov':'Акты Правительства','tax':'Налоговые законы','documents':'Документы по платежам'}[k]
        formats=obj.get('formats',{}).get(k)
        if formats:
            label+=' ('+' + '.join(v.upper()for v in formats[-2:])+')'
        if z is None:
            result.append(label+' · не удалось прочитать весь список.')
        elif k=='documents':
            result.append(f"{label} · совпали с описью {z['equal']} из {z['total']} PDF, страниц {z['pages']}. Отличаются {z['changed']}, без ответа или не прошли проверку {z['unread']}.")
        else:
            result.append(f"{label} · получено {z['count']}, совпало {z['same']}, новых {z['added']}, изменённых {z['modified']}, пропусков {z['missing']}. По фильтру {z['alerts']}.")
            for n in z['sample']:
                result.append('Проверить публикацию '+str(n)+' · '+TLS+'/document/'+n)
            if z['untitled']:
                result.append('Указаны только реквизиты · '+str(z['untitled'])+'. Тема не определена. Откройте сами документы для проверки.')
            if z['amendments']:
                result.append('Отдельно сверить поправки и приостановления · '+str(z['amendments'])+'. Сравнивайте вид акта, дату и номер. Список есть на странице калькулятора.')
    return result
