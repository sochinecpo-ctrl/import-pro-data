"""Bounded diagnostic vocabulary. Never log remote strings or make a release decision."""
from collections import Counter
import re

# Only complete, known transport exceptions can establish an unavailable initial entry.
# In particular, a 403, a certificate error or a partially received page cannot.
TIMEOUT = re.compile(
    r'(?:URLError <urlopen error (?:timed out|\[Errno (?:60|110)\] (?:Operation|Connection) timed out)>|'
    r'(?:socket\.timeout|TimeoutError) timed out)')


def category(s):
    fallback = 'сбой загрузки'
    if type(s) is not str or len(s) > 240 or '\r' in s or '\n' in s:
        return fallback
    if re.fullmatch(r'HTTP [45][0-9]{2}', s):
        return 'HTTP ' + str(int(s[-3:]))
    v = s.lower()
    if 'certificate' in v or v == 'oserror tls curl · код 60':
        return 'сертификат'
    if 'timed out' in v or v.startswith('timeouterror') or v == 'oserror tls curl · код 28':
        return 'время ожидания'
    if any(x in v for x in ('name resolution','name or service not known','nodename','gaierror')):
        return 'DNS'
    if 'connection refused' in v or v.startswith('connectionrefusederror'):
        return 'отказ в соединении'
    if 'connection reset' in v or v.startswith('connectionreseterror'):
        return 'соединение сброшено'
    if v.startswith('incompleteread') or 'оборвалась до указанного размера' in v:
        return 'неполный ответ'
    if v.startswith(('remotedisconnected','connectionerror','eoferror','brokenpipeerror')):
        return 'соединение прервано'
    if 'tls' in v or 'ssl' in v:
        return 'TLS'
    return fallback


def note(events):
    counts = Counter('не удалось подключиться' if e.get('phase')=='connect' else category(e['error'])
                     for e in events if e.get('error'))
    if not counts:
        return None
    labels = [f'{name} × {n}' for name,n in sorted(counts.items())[:5]]
    if len(counts) > 5:
        labels.append('другие причины × ' + str(sum(counts.values()) - sum(counts[n] for n in sorted(counts)[:5])))
    return 'Неполученные файлы · ' + ', '.join(labels)


def unreachable(events, when):
    from . import nsi
    starts = {nsi.endpoint(n,when) for n in nsi.ALL}
    return bool(events) and all(e.get('url') in starts and 'status' not in e and
           type(e.get('error')) is str and TIMEOUT.fullmatch(e['error']) for e in events)
