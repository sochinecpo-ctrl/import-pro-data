"""Watch the dated reading list, without certifying any act or changing a financial input.

Only after the official portal has timed out and the separate indicator has
parsed a complete index for this period. No outbound URL comes from that index.
Never execute or extract text from incoming PDFs. Keep digests and sizes only.
"""
from __future__ import annotations

import time
import urllib.error
from .core import P, decode, digest, now, put, read, require, sha
from . import dailylog as dl, portal as p

LOCK = '8af370ce77d02fe6a537ffd675376d7513ca33c65dc624533fa951b59c8c2c60'
TOTAL = 154
READ_SECONDS = 26 * 60
CRITICAL = 12
START = '2026-12-21'
AS_OF = '2026-12-28'
BAD = 'Контроль подборки Правительства не связан с указателем'
# One character per publication in ascending publication ID order.
# S=same bytes, D=different, T=title changed, M=missing from the listing,
# U=unread. None of these is evidence of a rate or authority to apply it.
CODES = 'SDTMU'


def locked():
    file = P(__file__).with_name('reading-lock.json')
    require(file.is_file() and not file.is_symlink() and 0 < file.stat().st_size < 29000, BAD)
    data = file.read_bytes()
    require(sha(data) == LOCK, BAD)
    return decode(data)


def path(home, log):
    return P(home)/'runs'/('gov-reading-' + p.identity(log) + '.json')


def eligible(log, issue):
    gov = (issue or {}).get('sections', {}).get('gov')
    return bool(gov and AS_OF <= log['day'] and gov['fromDay'] <= START and
                log['status'] == 'error' and 'gov' in p.scope(log))


def checked_titles(home, log, issue):
    require(eligible(log, issue) and p.evidence(home, log) == issue, BAD)
    original = read(p.file(home,log))
    require(digest(original) == issue['receipt'], BAD)
    return original['sections']['gov']['titles']


def order(titles, pins):
    wanted = (key for key,item in pins.items() if key in titles and titles[key][0] == item[0])
    # Check every priority file first. Within each tier, do the smaller files
    # first to retain maximum coverage on a slow connection.
    return sorted(wanted, key=lambda key: (-pins[key][4], pins[key][2], key))


def scan(titles, end, *, reader=p.get, clock=time.monotonic, pause=time.sleep, announce=None):
    pins = locked()
    result = {}
    misses = 0
    for key in order(titles, pins):
        if misses >= 2 or clock() + 4 >= end:
            break
        size = pins[key][2]
        pause(1.15)
        if clock() + 2 >= end:
            break
        try:
            body = reader(p.DOC + key, size, end)
            require(type(body) is bytes and 0 < len(body) <= size and clock() <= end, BAD)
            result[key] = [len(body),sha(body)]
            del body
            misses = 0
        except urllib.error.HTTPError as e:
            e.close()
            if e.code in (401,403,429,503):
                break
            misses += 1
        except Exception:
            misses += 1
        if announce and (len(result) in (4,CRITICAL) or (len(result) and len(result) % 20 == 0)) and not misses:
            announce('Подборка Правительства · получено файлов ' + str(len(result)))
    return result


def states(titles, pins, responses):
    require(type(responses) is dict and set(responses) <= set(order(titles,pins)),BAD)
    summary = []
    for key in sorted(pins):
        head, expected, size, pages, important = pins[key]
        if key not in titles:
            state = 'M'
        elif head != titles[key][0]:
            state = 'T'
        elif key not in responses:
            state = 'U'
        else:
            data = responses[key]
            require(type(data) is list and len(data)==2 and p.num(data[0],1,size) and p.valid_hash(data[1]), BAD)
            require(data[1] != expected or data[0] == size, BAD)
            state = 'S' if data[1] == expected else 'D'
        summary.append(state)
    return ''.join(summary)


def counts(vector):
    pins = locked()
    require(type(vector) is str and len(vector) == TOTAL and set(vector) <= set(CODES), BAD)
    pairs = list(zip(sorted(pins), vector, strict=True))
    same = [pins[key] for key,value in pairs if value == 'S']
    return dict(index=TOTAL-vector.count('T')-vector.count('M'), missing=vector.count('M'),
                modified=vector.count('T'), equal=len(same), changed=vector.count('D'),
                unread=vector.count('U'), priority=sum(x[4] for x in same),
                pages=sum(x[3] for x in same), bytes=sum(x[2] for x in same))


def check(obj, log, issue):
    require(eligible(log, issue), BAD)
    p.fields(obj,'lock source begin at results method authority receipt')
    require(obj['lock']==LOCK and obj['source']==issue['receipt'] and p.valid_hash(obj['receipt']) and
            obj['method']=='http' and obj['authority'] is False, BAD)
    require(dl.at_day(obj['begin']) == dl.at_day(obj['at']) == log['day'] and
            dl.canonical_time(issue['at']) <= dl.canonical_time(obj['begin']) <= dl.canonical_time(obj['at']), BAD)
    values = counts(obj['results'])
    require(TOTAL - values['missing'] <= issue['sections']['gov']['added'], BAD)
    return obj


def rebuild(original, log, issue, titles):
    p.fields(original, 'begin at source bodies')
    require(original['source'] == issue['receipt'], BAD)
    vector = states(titles,locked(),original['bodies'])
    return check(dict(lock=LOCK, source=original['source'], begin=original['begin'], at=original['at'],
                      results=vector, method='http', authority=False, receipt=digest(original)), log, issue)


def evidence(home, log, issue):
    f = path(home, log)
    if not f.exists():
        return None
    require(not f.is_symlink() and f.is_file() and 1 <= f.stat().st_size <= 20000, BAD)
    return rebuild(read(f),log,issue,checked_titles(home,log,issue))


def capture(home, log, issue, until, *, reader=p.get, clock=time.monotonic, pause=time.sleep, current=now, announce=None):
    if until is None or not eligible(log,issue):
        return None
    if announce is None:
        announce = lambda msg: print(msg,flush=True)
    titles = checked_titles(home,log,issue)
    end = min(until, clock()+READ_SECONDS)
    begin = current()
    if dl.at_day(begin) != log['day']:
        return None
    announce(f'Подборка Правительства · всего документов {TOTAL}. Сначала проверяем приоритетные файлы ({CRITICAL}). Только наблюдение.')
    bodies = scan(titles,end,reader=reader,clock=clock,pause=pause,announce=announce)
    finish = current()
    if dl.at_day(finish) != log['day']:
        return None
    original = dict(source=issue['receipt'],begin=begin,at=finish,bodies=bodies)
    verified = rebuild(original,log,issue,titles)
    put(path(home,log),original,immutable=True,private=True)
    for line in lines(verified,issue):
        announce(line)
    return verified


def finish(home,log,issue,deadline,*,clock=time.monotonic):
    """Never spend time reserved for uploading the verified site. Reuse only this exact scan."""
    import math
    checked=evidence(home,log,issue)
    if checked is not None or not eligible(log,issue):
        return checked
    t=clock()
    require(all(type(n) in (int,float) and math.isfinite(n) for n in (t,deadline)),BAD)
    if deadline-t<60:
        return None
    return capture(home,log,issue,min(deadline,t+READ_SECONDS))


def lines(view,issue):
    v = counts(view['results'])
    other = issue['sections']['gov']['added'] - TOTAL + v['missing']
    return [f"Подборка Правительства за 21–26 декабря 2026 · совпало записей {v['index']} из {TOTAL}, "
            f"изменились реквизиты {v['modified']}, отсутствуют {v['missing']}. "
            f"Ещё записей сверх исходного указателя и этой подборки · {other}.",
            f"По HTTP совпало {v['equal']} из {TOTAL} файлов ({v['pages']} стр.), "
            f"из них приоритетных {v['priority']} из {CRITICAL}. "
            f"Отличаются {v['changed']}, не прочитано при совпавших реквизитах {v['unread']}. "
            "Сходство с архивом не устанавливает действие нормы."]


def use_pause(home, began, when, attempt, seconds, *, clock=time.monotonic, perform=capture):
    """Do auxiliary work within the existing hourly wait, without starting a retry early.

    A claim is bound to just one full scan. If a primary recovers, the next
    scan replaces that reference, and no observation is spliced into it.
    """
    import math
    from .standby import PRIMARY
    started=clock()
    if seconds < 180:
        return seconds
    log=dl.last_report(home)
    if (not log or log['started'] < began or log['day'] != when or log['attempt']!=attempt or
            log['status']!='error' or path(home,log).exists()):
        return seconds
    missing = {k for k,s in log['steps'].items() if s['state']=='error'}
    if 'gov' not in missing or not missing.issubset(PRIMARY):
        return seconds
    if any(log['steps'][k]['reason']!='network' or log['steps'][k]['seen'] for k in missing):
        return seconds
    issue=p.evidence(home,log)
    if not eligible(log,issue):
        return seconds
    # Leave at least 45 seconds for a pending read and the local file checks.
    perform(home,log,issue,started + min(seconds-45,READ_SECONDS))
    elapsed=clock()-started
    return max(0, math.ceil(seconds-elapsed)) if 0<=elapsed<float('inf') else seconds
