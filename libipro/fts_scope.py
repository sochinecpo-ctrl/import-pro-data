"""Explain two different counts, only if the same three public FTS books were observed.

A card joins a normalized description to a code. A worksheet line may
repeat the pair, and a pair may occur in several months. No authority
for an individual consignment is implied.
"""
import gzip
from .core import ROOT, decode, digest, read, require
from . import dailylog as dl

PIN = '2a8357212dcc2635974cd91523301440e0bb48abeddafc47000d502655ffb9cd'
BAD = 'Сверьте первичные файлы, период и число строк ФТС'


def validate(data, log):
    s = log['steps']['classification']
    require(type(data) is dict and digest(data) == PIN, BAD)
    require(s['state'] == 'ok' and s['seen'] == data['files']+1 and
            s['count'] == data['cards'] and data['month'] <= log['day'][:7], BAD)
    return data


def summarize(book, ix, events, index):
    from .fts_links import check_index
    check_index(book, ix)
    files = {book['sources'][k]['url']: h for k, h in ix['months']}
    observed = {u:h for u, h, code, t in events if u != index}
    # Unknown releases are never explained with the previous inventory,
    # even when row counts or filenames happen to be identical.
    if observed != files or len(events) != 1+len(files) or sum(u == index for u, *_ in events) != 1:
        return None
    last = ix['months'][0][0]
    refs = ix['lines']
    data = dict(cards=len(refs), files=len(files), rows=sum(map(len,refs)), month=last,
                newestRows=book['months'][last]['rows'],
                newestCards=sum(row[0][0] == 0 for row in refs),
                codes=book['months'][last]['codes'], source=digest(files))
    require(digest(data)==PIN, BAD)
    return data


def evidence(home, log):
    s = log['steps']['classification']
    if s['state'] != 'ok' or s['seen'] != 4:
        return None
    from .sources import URLS
    proof = decode(gzip.decompress(dl.read_layer(home, log['trace'], 'checks')))
    rows = dl.check_trace(proof, log)['sources']['classification']
    data = summarize(read(ROOT/'data/fts.json.gz'), read(ROOT/'data/fts-lines.json.gz'), rows, URLS['customs'])
    if data is not None:
        return validate(data, log)


def lines(data):
    return [f"ФТС · {data['files']} сборника, {data['rows']} строк, "
            f"{data['cards']} разных пар кода и описания. "
            f"Последний проверенный месяц {data['month']} · {data['newestRows']} строк "
            f"({data['newestCards']} пар, {data['codes']} кодов). "
            f"Только в более ранних файлах · {data['cards'] - data['newestCards']} пар."]
