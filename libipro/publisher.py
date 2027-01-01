"""Short-lived connections for repeated public EEC reads during ONE scan.

This is not a response cache. Never share a socket across hosts, concurrent
reads or runs. The downloader owns the URL allowlist, pacing, retries, proof
of the bytes, size limits, TLS fallback and per-attempt circuit breaker.
"""
from __future__ import annotations
import contextlib
import http.client
import ssl
import threading
import time
import urllib.parse
import urllib.request
from .core import official, require

SITES = frozenset(('nsi.eaeunion.org', 'eec.eaeunion.org', 'docs.eaeunion.org'))
FIELDS = frozenset(('User-Agent', 'Accept', 'Accept-Encoding',
                    'If-None-Match', 'If-Modified-Since'))
IDLE = 12


def request_headers(host, route, original):
    # Accept compressed HTML only on the two verified page families.
    # Keep conditionals bound to a single representation. All binary
    # attachments, JSON, proxies and redirects retain their original headers.
    page = ((host == 'eec.eaeunion.org' and route.startswith('/comission/')
             and route.endswith(('/', '.php'))) or
            (host == 'docs.eaeunion.org' and route.startswith('/documents/')
             and route.endswith('/')))
    result = {**original, 'Cache-Control':'no-cache'}
    if page and not ('If-None-Match' in original or 'If-Modified-Since' in original):
        result['Accept-Encoding'] = 'gzip, identity'
    return result


class Sessions:
    def __init__(self, client):
        self.client = client
        self.lock = threading.Lock()
        self.available = {}
        self.disabled = set()
        self.closed = False
        self.context = ssl.create_default_context()
        self.context.set_alpn_protocols(['http/1.1'])
        require(self.context.check_hostname and self.context.verify_mode == ssl.CERT_REQUIRED,
                'Не удалось включить проверку TLS')

    def close(self):
        with self.lock:
            self.closed = True
            prior, self.available = self.available, {}
        for rows in prior.values():
            for stamp, link in rows:
                link.close()

    def take(self, host, timeout):
        with self.lock:
            require(not self.closed, 'Сеанс проверки завершён')
            if host in self.disabled:
                return None
            rows = self.available.setdefault(host, [])
            while rows:
                stamp, link = rows.pop()
                if link.sock is not None and 0 <= time.monotonic() - stamp < IDLE:
                    return link
                link.close()
        return http.client.HTTPSConnection(host, port=443, context=self.context, timeout=timeout)

    def keep(self, host, link):
        with self.lock:
            pool = self.available.get(host)
            if (not self.closed and host not in self.disabled and pool is not None
                    and len(pool) < self.client.workers and link.sock is not None):
                pool.append((time.monotonic(), link))
                return True
        return False

    def last_timeout(self, url):
        # Only after an idle read and only for the final, ordinary transport
        # retry of a scheduled EEC request. Do not alter the shared client.
        parts = urllib.parse.urlsplit(url)
        if parts.netloc not in SITES or self.client.timeout != 20:
            return None
        self.client.reserve(url)
        seconds = min(40, self.client.until - time.monotonic())
        if seconds <= 0:
            raise TimeoutError('Время проверки истекло')
        return seconds

    def remaining(self, url):
        self.client.reserve(url)
        seconds = min(self.client.timeout, self.client.until - time.monotonic())
        if seconds <= 0:
            raise TimeoutError('Время проверки истекло')
        return seconds

    def get(self, url, headers, limit):
        """None delegates to the existing urllib transport, before a request."""
        from .fetch import headersafe
        parts = urllib.parse.urlsplit(official(url))
        host = parts.netloc
        if host not in SITES:
            return None
        require(headers.keys() <= FIELDS and all(headersafe(v) for v in headers.values()),
                'Недопустимые заголовки чтения')
        link = self.take(host, self.remaining(url))
        if link is None:
            return None
        try:
            path = urllib.parse.urlunsplit(('', '', parts.path or '/', parts.query, ''))
            require(path.startswith('/') and not path.startswith('//'), 'Путь источника не подтверждён')
            if link.sock is not None:
                link.sock.settimeout(self.remaining(url))
            link.request('GET', path, headers=request_headers(host, parts.path, headers))
            if link.sock is not None:
                link.sock.settimeout(self.remaining(url))
            with link.getresponse() as response:
                status = response.status
                if status in (301, 302, 303, 307, 308) and response.getheader('Location'):
                    target = official(urllib.parse.urljoin(url, response.getheader('Location')))
                    require(urllib.parse.urlsplit(target).netloc == host and target != url,
                            'Переадресация источника не подтверждена')
                    # Hand the validated public URL to the original redirect handler.
                    link.close()
                    self.client._pause(target)
                    self.client.reserve(target)
                    return self.client._standard(target, headers, limit)
                if status != 200:
                    return status, response.headers, b''
                lengths = response.headers.get_all('Content-Length', [])
                transfer = response.headers.get_all('Transfer-Encoding', [])
                def budget():
                    if link.sock is not None:
                        link.sock.settimeout(self.remaining(url))
                result = self.client._read(response, url, limit, budget)
                reusable = (not response.will_close and response.isclosed()
                            and bool(lengths or transfer))
            if reusable and self.keep(host, link):
                link = None
            return result
        except (OSError, http.client.HTTPException, EOFError):
            # A stale socket consumes a normal GET attempt. Subsequent attempts
            # use the original transport, without bypassing a single check.
            with self.lock:
                self.disabled.add(host)
            raise
        finally:
            if link is not None:
                link.close()


@contextlib.contextmanager
def for_scan(client):
    from .fetch import Download
    require(type(client) is Download and not client.custom and client.until is not None
            and not client.events and client.sessions is None,
            'Сеанс доступен только для новой проверки')
    # Keep configured proxies and their policies under the standard library.
    if any(v for k, v in urllib.request.getproxies().items() if k != 'no'):
        yield
        return
    with contextlib.closing(Sessions(client)) as session:
        client.sessions = session
        try:
            yield
        finally:
            client.sessions = None
