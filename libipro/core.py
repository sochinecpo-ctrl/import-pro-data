"""Stable JSON, dates, provenance and atomic local files. No third-party data services."""
from __future__ import annotations
import datetime as dt
import decimal
import gzip
import hashlib
import json
import os
import pathlib
import re
import tempfile
import urllib.parse
from typing import Any

P = pathlib.Path
ROOT = P(__file__).resolve().parents[1]
MSK = dt.timezone(dt.timedelta(hours=3))
SCHEMA = "importpro/27.1"
APP = "2.7.2-rc"
ORIGINS = frozenset({
    "docs.eaeunion.org", "eec.eaeunion.org", "remedies.eaeunion.org",
    "portal.eaeunion.org", "publication.pravo.gov.ru", "pravo.gov.ru",
    "www.cbr.ru", "cbr.ru", "customs.gov.ru", "www.customs.gov.ru",
    "www.nalog.gov.ru", "government.ru", "minfin.gov.ru", "www.economy.gov.ru",
    "eaeunion.org", "www.gost.ru", "eec.eaeunion.org",
})
class Refuse(ValueError):
    """Incomplete, inconsistent or untrusted input. Never turn this into a zero."""
def require(condition, msg):
    if not condition:
        raise Refuse(msg)

def text(x) -> str:
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
def raw(x) -> bytes:
    return text(x).encode()
def sha(x: bytes) -> str:
    return hashlib.sha256(x).hexdigest()
def digest(x) -> str:
    return sha(raw(x))
def checksum(path) -> str:
    with P(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()
def unique(pairs):
    out = {}
    for k, v in pairs:
        require(k not in out and k not in ("__proto__", "constructor", "prototype"), "Повтор или запретный ключ JSON")
        out[k] = v
    return out
def invalid_num(_):
    raise Refuse("Недопустимое число")
def decode(b):
    return json.loads(b, object_pairs_hook=unique, parse_constant=invalid_num)
def read(path):
    b = P(path).read_bytes()
    return decode(gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b)
def compressed(b):
    return gzip.compress(b, compresslevel=8, mtime=0)
def put(path, data, immutable=False, private=False):
    """No truncation in place. Immutable objects cannot be overwritten even by a competing process."""
    p = P(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    b = data if isinstance(data, bytes) else data.encode() if isinstance(data, str) else raw(data)
    if p.suffix == ".gz" and b[:2] != b"\x1f\x8b":
        b = compressed(b)
    fd, temp = tempfile.mkstemp(dir=p.parent, prefix=".new-")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(b)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(temp, 0o600 if private else 0o644)
        if immutable:
            try:
                os.link(temp, p)
            except FileExistsError:
                require(p.read_bytes()==b, "Запрещена перезапись версии " + p.name)
        else:
            os.replace(temp,p)
    finally:
        P(temp).unlink(missing_ok=True)
    return sha(b)
def day(v):
    require(isinstance(v, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}",v), "Ожидается дата ГГГГ-ММ-ДД")
    try:
        dt.date.fromisoformat(v)
    except ValueError as exc:
        raise Refuse("Несуществующая календарная дата") from exc
    return v
def today():
    return dt.datetime.now(MSK).date().isoformat()
def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
def shift(v, n=1):
    return (dt.date.fromisoformat(day(v)) + dt.timedelta(days=n)).isoformat()
def ru(v):
    return ".".join(day(v).split("-")[::-1]) if v else "нет данных"
def official(url):
    require(isinstance(url,str) and not re.search(r"[\x00-\x20\\\x7f]",url), "Недопустимый адрес")
    a=urllib.parse.urlsplit(url)
    if a.netloc=="nsi.eaeunion.org":
        # Strictly read-only, paginated public NSI queries. Nothing else on this host.
        from . import nsi
        m=re.fullmatch(r"https://nsi\.eaeunion\.org/api/v1/dictionaries/([0-9]+)/((?:elements|groups))\?offset=([0-9]{1,6})&limit=500&dateActual=([0-9-]{10})",url)
        require(m and nsi.endpoint(m[1],m[4],m[2],int(m[3]))==url,"Адрес вне разрешённых страниц НСИ")
        return url
    require(a.scheme == "https" and a.netloc in ORIGINS and not a.fragment, "Разрешены только открытые официальные источники HTTPS")
    require(not any(x==".." for x in urllib.parse.unquote(a.path).split("/")),"Недопустимый путь")
    return url
def number(x):
    require(not isinstance(x,bool), "Ожидается число")
    try:
        n = decimal.Decimal(str(x).replace(",","."))
    except decimal.InvalidOperation as exc:
        raise Refuse("Не хватает числового значения") from exc
    require(n.is_finite(), "Не число")
    return n
def money(n):
    return number(n).quantize(decimal.Decimal(".01"),rounding=decimal.ROUND_HALF_UP)
def code(v):
    require(isinstance(v,str) and re.fullmatch("[0-9]{10}",v), "Нужны десять цифр кода")
    return v
def one(items, msg):
    found = list(items)
    require(len(found)==1,msg)
    return found[0]

