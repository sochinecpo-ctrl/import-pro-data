"""GET only, public HTTPS with strict redirect validation. Zero API keys, cookies or forms."""
from __future__ import annotations
from .core import *
from . import connection, service_health
import concurrent.futures as cf
import zlib
import dataclasses, threading, time, urllib.error, urllib.request, email.utils, random, io, http.client, ssl
MAX=50_000_000
UA='ImportPRO-OpenData/2.7 (public tariff synchronization; polite conditional GET)'
def headersafe(v):
    return isinstance(v,str)and len(v)<512 and not re.search(r'[\r\n\x00]',v)
class Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        official(newurl)
        require(urllib.parse.urlsplit(req.full_url).hostname==urllib.parse.urlsplit(newurl).hostname,'Редирект на другой узел')
        return super().redirect_request(req,fp,code,msg,headers,newurl)
@dataclasses.dataclass(frozen=True)
class Fetch:
    url:str
    path:P
    sha:str
    receivedAt:str
    checkedAt:str
    status:int=200
    changed:bool=True
    size:int=0
    def read(self):
        require(checksum(self.path)==self.sha,'Кэш не совпадает с SHA-256')
        return self.path.read_bytes()
    def proof(self):
        return {k:v for k,v in dataclasses.asdict(self).items()if k!='path'}
class HostPause(ConnectionError):
    """Several failed transfers have stopped this host until the next scan."""

class Download:
    def __init__(self,cache,*,workers=3,delay=.65,retries=2,timeout=34,transport=None):
        require(1<=workers<=6 and retries in range(4) and timeout>0,'Лимиты загрузчика')
        self.dir=P(cache)
        self.workers=workers;self.lock=threading.Lock()
        self.delay=max(.35,delay)if not transport else delay
        self.timeout=timeout;self.retries=retries
        self.timing={};self.seen={};self.events=[]
        self.transport=transport or self._open
        self.custom=transport is not None
        self.until=None
        self.sessions=None
        self.only_host=None
    def one_run(self,seconds=1920,failures=4):
        # Bound one scan, not its publication. No cached receipt is reused
        # across attempts or calendar days, including after hourly retries.
        require(self.until is None and not self.events and 0<seconds<=2040 and 1<=failures<=8,
                'Повторное использование попытки')
        self.until=time.monotonic()+seconds
        self.max_fail=failures;self.misses={};self.gates={};self.stopped=set()
        # The early classification reader and the main scan share this cap.
        # Per-host spacing and the failed-host stop remain shared too.
        self.slots={}
        return self
    def reserve(self,url,seconds=0):
        if self.until is None:return
        host=urllib.parse.urlsplit(url).netloc
        if time.monotonic()+seconds>=self.until:
            raise TimeoutError('Исчерпано время попытки. Публикация остановлена.')
        with self.lock:
            if host in self.stopped:raise HostPause('Источник не отвечает. Повтор при следующей попытке.')
    def _read(self,fp,url,limit,budget=None):
        status=fp.getcode()
        # Both HTTPMessage and local stream mappings expose items().
        # Preserve every occurrence, including mixed-case duplicates.
        fields={}
        for name,value in fp.headers.items():
            fields.setdefault(name.lower(),[]).append(value)
        lengths=fields.get('content-length',[])
        transfer=fields.get('transfer-encoding',[])
        encoding=fields.get('content-encoding',[])
        require(len(lengths)<=1 and (not transfer or
                (not lengths and len(transfer)==1 and transfer[0].lower()=='chunked')),
                'Неоднозначный размер ответа')
        require(len(encoding)<=1,'Неоднозначное сжатие ответа')
        l=lengths[0]if lengths else None
        if l is not None:require(l.isascii()and l.isdigit()and len(l)<20 and 0<int(l)<=limit,'Неожиданный размер ответа')
        data=bytearray()
        while len(data)<=limit:
            self.reserve(url)
            if budget is not None:budget()
            chunk=fp.read1(min(limit+1-len(data),256*1024))
            if not chunk:break
            data.extend(chunk)
        b=bytes(data)
        # A short response is a transport failure, not a valid file.
        # Discard it and retry the entire GET within the original budget.
        # Hard size errors must not trigger a second oversized transfer.
        require(len(b)<=limit and (l is None or len(b)<=int(l)),'Превышение размера ответа')
        if l is not None and len(b)<int(l):
            raise ConnectionError('Передача документа оборвалась до указанного размера')
        enc=encoding[0].lower()if encoding else 'identity'
        if enc=='gzip':
            try:
                with gzip.GzipFile(fileobj=io.BytesIO(b)) as reader:
                    b=reader.read(limit+1)
            except (OSError,EOFError,zlib.error) as exc:
                raise ConnectionError('Не удалось проверить сжатый документ')from exc
            require(0<len(b)<=limit,'Превышение размера распакованного ответа')
        else:require(enc=='identity','Неподдерживаемое сжатие ответа')
        self.reserve(url)
        return status,fp.headers,b
    def _open(self,url,headers,limit):
        if self.sessions is not None:
            try:
                result=self.sessions.get(url,headers,limit)
            except ssl.SSLCertVerificationError:
                if os.environ.get('IMPORT_PRO_NO_CURL'):raise
                self.reserve(url)
                return self._system_tls(url,headers,limit)
            if result is not None:return result
        return self._standard(url,headers,limit)
    def _standard(self,url,headers,limit,*,timeout=None):
        # TLS is verified using the system trust store. Never retry with certificate checks disabled.
        request=urllib.request.Request(official(url),headers=headers,method='GET')
        op=connection.opener(url,Redirect())
        try:
            with op.open(request,timeout=timeout if timeout is not None else self.timeout)as fp:
                official(fp.geturl())
                try:
                    return self._read(fp,url,limit)
                except ValueError:
                    if not self.custom:service_health.note(url,'content')
                    raise
                except (OSError,http.client.HTTPException,EOFError) as exc:
                    exc.importpro_health=service_health.classify(exc,reading=True)
                    raise
        except urllib.error.HTTPError as ex:
            ex.close()
            return ex.code,ex.headers,b''
        except urllib.error.URLError as ex:
            if isinstance(ex.reason,ssl.SSLCertVerificationError) and not os.environ.get('IMPORT_PRO_NO_CURL'):
                return self._system_tls(url,headers,limit)
            raise
    def _system_tls(self,url,headers,limit):
        # curl uses e.g. SecureTransport on macOS, where Python/OpenSSL may lack an intermediate CA.
        # No shell, no config file, no auth, no -k or following redirects. Validate the response as before.
        import subprocess,shutil,email.parser
        exe=shutil.which("curl")
        require(exe,"Для системного TLS нужен curl")
        with tempfile.TemporaryDirectory() as d:
            body=P(d)/'data';head=P(d)/'headers'
            args=[exe,'-q','--silent','--show-error','--proto','=https','--connect-timeout','12',
                  '--max-time',str(self.timeout),'--max-filesize',str(limit),
                  '--dump-header',str(head),'--output',str(body),'--write-out','%{http_code}']
            for k,v in headers.items():
                require(headersafe(v),'Ошибка условного заголовка')
                args.extend(['--header',k+': '+v])
            proc=subprocess.run([*args,'--url',official(url)],capture_output=True,timeout=self.timeout+4)
            if proc.returncode:
                error=OSError('TLS curl · код '+str(proc.returncode))
                error.importpro_health=service_health.CURL_CODES.get(proc.returncode,'internal')
                raise error
            st=int(proc.stdout);packet=head.read_bytes().strip().split(b'HTTP/')[-1].split(b'\n',1)
            rsp=email.parser.BytesHeaderParser().parsebytes(packet[-1])
            require(not body.exists()or body.stat().st_size<=limit,'Размер ответа')
            return st,rsp,body.read_bytes()if body.exists()else b''
    def _pause(self,url):
        key=urllib.parse.urlsplit(url).netloc
        with self.lock:
            nowt=time.monotonic();due=max(self.timing.get(key,nowt),nowt)
            self.timing[key]=due+self.delay
        if due>nowt:time.sleep(due-nowt)
    def get(self,url,*,limit=MAX):
        return self._recorded(url,limit,self.events)
    def _recorded(self,url,limit,events):
        official(url);require(type(limit)is int and 1<=limit<=MAX,'Предельный размер документа')
        if self.only_host is not None:
            require(urllib.parse.urlsplit(url).netloc==self.only_host,'Смешаны источники проверки')
        if self.until is None:return self._fetch(url,limit,events)
        # Multiple sections may cite the same live card. Read once and use
        # exactly those bytes in every calculation during the current attempt.
        with self.lock:guard=self.gates.setdefault(url,threading.Lock())
        with guard:
            host=urllib.parse.urlsplit(url).netloc
            if url in self.seen:
                row=self.seen[url]
                require(row.size<=limit and row.path.stat().st_size==row.size and checksum(row.path)==row.sha,
                        'Изменился документ в пределах одной проверки')
                with self.lock:events.append({**row.proof(),'attempts':0,'sameRun':True})
                return row
            self.reserve(url)
            with self.lock:
                if host not in self.slots:self.slots[host]=threading.BoundedSemaphore(self.workers)
                slot=self.slots[host]
            with slot:
                self.reserve(url)
                try:row=self._fetch(url,limit,events)
                except Exception:
                    with self.lock:
                        n=self.misses.get(host,0)+1
                        self.misses[host]=n
                        if n>=self.max_fail:self.stopped.add(host)
                    raise
                with self.lock:
                    self.seen[url]=row
                    self.misses[host]=0
            return row
    def _fetch(self,url,limit,events):
        meta=self.dir/'urls'/(sha(url.encode())+'.json')
        prev=read(meta)if meta.exists()else {}
        h={'User-Agent':UA,'Accept-Encoding':'identity','Accept':'*/*'}
        cached=None
        if prev.get('url')==url and re.fullmatch('[a-f0-9]{64}',prev.get('sha','')):
            f=self.dir/'objects'/prev['sha']
            if f.is_file()and f.stat().st_size<=limit and checksum(f)==prev['sha']:
                cached=f
                for field,head in (('etag','If-None-Match'),('modified','If-Modified-Since')):
                    if prev.get(field)and headersafe(prev[field]):h[head]=prev[field]
        reason='';opening=False;other_failure=False;slow=False
        for attempt in range(self.retries+1):
            self.reserve(url)
            self._pause(url);self.reserve(url);retrieved=now()
            try:
                timeout=None
                if (slow and attempt==self.retries==1 and self.sessions is not None
                        and not self.custom and self.transport==self._open):
                    timeout=self.sessions.last_timeout(url)
                if timeout is not None:
                    status,resp,b=self._standard(url,dict(h),limit,timeout=timeout)
                else:
                    status,resp,b=self.transport(url,dict(h),limit)
                if status==304:
                    if cached is None or not(h.get('If-None-Match')or h.get('If-Modified-Since')):
                        raise Refuse('304 без проверенного предыдущего файла')
                    # A conditional response must never bless a different
                    # representation. Re-read without validators on conflict.
                    returned=resp.get('ETag')
                    dates=resp.get('Last-Modified')
                    conditions=(('If-None-Match',returned),('If-Modified-Since',dates))
                    conflict=any(k in h and v is not None and v!=h[k] for k,v in conditions)
                    if b or conflict or ('checkedAt' not in prev and returned!=h.get('If-None-Match')):
                        if attempt>=self.retries:
                            raise Refuse('Ответ 304 не подтверждает сохранённую версию')
                        h.pop('If-None-Match',None);h.pop('If-Modified-Since',None)
                        continue
                    require(checksum(cached)==prev['sha'],'Искажение кэша 304')
                    row=Fetch(url,cached,prev['sha'],prev['receivedAt'],now(),304,False,cached.stat().st_size)
                elif status==200:
                    if not self.custom and not (isinstance(b,bytes) and 0<len(b)<=limit):
                        service_health.note(url,'content')
                    require(isinstance(b,bytes)and 0<len(b)<=limit,'Пустой или слишком длинный документ')
                    key=sha(b);f=self.dir/'objects'/key
                    if f.exists():
                        require(checksum(f)==key,'Кэш повреждён · повторная загрузка нужна в чистый каталог')
                    else:put(f,b,immutable=True)
                    changed=cached is None or prev['sha']!=key
                    row=Fetch(url,f,key,retrieved if changed else prev['receivedAt'],now(),200,changed,len(b))
                    prev={'url':url,'sha':key,'receivedAt':row.receivedAt}
                    # A compressed wire ETag cannot validate a later identity GET.
                    if (resp.get('Content-Encoding')or'identity').lower()=='identity':
                        prev.update(etag=resp.get('ETag'),modified=resp.get('Last-Modified'))
                else:
                    if not self.custom:service_health.note(url,'http',status)
                    reason='HTTP '+str(status)
                    other_failure=True
                    if status not in (408,425,429,500,502,503,504):break
                    if attempt<self.retries:
                        retry=resp.get('Retry-After','')
                        wait=int(retry)if str(retry).isdigit() else 2**attempt
                        if wait>75:break # let the hourly job handle a long Retry-After
                        self.reserve(url,max(1,wait))
                        if not self.custom:time.sleep(max(1,wait))
                    continue
                prev['checkedAt']=row.checkedAt
                put(meta,prev)
                with self.lock:events.append({**row.proof(),'attempts':attempt+1})
                return row
            except (TimeoutError,ConnectionError,OSError,http.client.HTTPException,urllib.error.URLError,EOFError) as exc:
                if not self.custom:
                    service_health.note(url,getattr(exc,'importpro_health',None) or service_health.classify(exc))
                reason=type(exc).__name__+' '+str(exc)[:155]
                slow=isinstance(getattr(exc,'reason',exc),TimeoutError)
                if not slow:other_failure=True
                if self.until is not None and not self.custom and connection.preconnect(exc):
                    # All resolved addresses have just failed. The other endpoints
                    # and the hourly full retries still run. Never reuse an old body.
                    opening=True
                    break
                if attempt<self.retries and not self.custom:time.sleep(2**attempt)
        event={'url':url,'error':reason,'attempts':attempt+1,'checkedAt':now()}
        if opening:event['phase']='connect'
        # A response or TLS error before the last TCP timeout is not proof
        # of a pure connection outage. Do not start the optional HTTP check.
        if attempt and other_failure:event['mixedFailure']=True
        with self.lock:events.append(event)
        raise Refuse('Нет ответа источника · '+url[:128]+' · '+reason)
    def batch(self,urls):
        unique=list(dict.fromkeys(urls))
        for url in unique: official(url)
        with cf.ThreadPoolExecutor(self.workers)as pool:
            jobs={u:pool.submit(self.get,u) for u in unique}
            return {u:f.result()for u,f in jobs.items()}
class Replay:
    """Strict reader of previously saved public bytes. Never represents a live request."""
    def __init__(self,rows):
        self.rows=rows
        self.events=[]
        self.custom=True
    def get(self,url,*,limit=MAX):
        official(url)
        v=self.rows.get(url)
        require(v is not None,'Нет архивных байтов '+url)
        require(v.path.is_file()and v.path.stat().st_size<=limit and checksum(v.path)==v.sha,'Источник повреждён')
        self.events.append(v.proof())
        return v
    def batch(self,urls):return {u:self.get(u)for u in dict.fromkeys(urls)}
