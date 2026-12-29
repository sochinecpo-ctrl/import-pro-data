"""Keep the deadline for opening a public RF connection separate from reading a file.

The standard library still resolves the hostname and tries its normal addresses.
Only the per-address TCP timeout changes. TLS, hostname checks, redirects and
file validation use the same path. Never change a proxy, DNS, port or URL.
"""
from __future__ import annotations
import http.client
import urllib.error
import urllib.parse
import urllib.request

PRIMARY = frozenset(('customs.gov.ru','publication.pravo.gov.ru'))
CONNECT = 6


class NoConnection(TimeoutError):
    """No TCP connection. HTTP, TLS and response timeouts are not this failure."""


class _PrimaryHTTPS(http.client.HTTPSConnection):
    def connect(self):
        # Preserve proxy configuration and use its normal connection policy.
        if (self.host not in PRIMARY or self.port != 443 or self._tunnel_host or
                not isinstance(self.timeout,(int,float)) or self.timeout <= 0):
            return super().connect()
        # HTTPConnection uses this hook before tunnelling or TLS. Retain the
        # standard resolver, IPv4/IPv6 selection and connection error handling.
        dial = getattr(self, '_create_connection', None)
        if dial is None:
            return super().connect()

        def bounded(address, timeout, *args, **kw):
            try:
                sock = dial(address, min(CONNECT,timeout), *args, **kw)
            except TimeoutError as exc:
                raise NoConnection('timed out') from exc
            try:
                sock.settimeout(timeout)
            except OSError:
                sock.close()
                raise
            return sock
        try:
            self._create_connection = bounded
            return super().connect()
        finally:
            self._create_connection = dial


class _Handler(urllib.request.HTTPSHandler):
    def https_open(self, req):
        return self.do_open(_PrimaryHTTPS, req, context=self._context)


def opener(url, redirect):
    if urllib.parse.urlsplit(url).netloc in PRIMARY:
        return urllib.request.build_opener(redirect, _Handler())
    return urllib.request.build_opener(redirect)


def preconnect(exc):
    return isinstance(exc, urllib.error.URLError) and isinstance(exc.reason, NoConnection)
