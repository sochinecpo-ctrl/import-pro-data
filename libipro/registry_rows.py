"""Dated EAEU rows. Keep dates of the entries, the global clock and the last FTS book separate.

The public note only contains aggregates. It is rebuilt from the same verified
page receipts and the immutable catalogue on the preparing runner. No
classification, rate or privilege may be inferred from this summary.
"""
from __future__ import annotations

import gzip
import re
from . import dailylog as dl, nsi
from .core import P, day, decode, require, sha

BAD = 'Не совпали даты или состав записей в реестре ЕАЭС'
MEMBERS = frozenset(nsi.LANG)
FIELDS = {'matched', 'held', 'codes', 'oldest', 'newest'}


def validate(countries, log, marker, pages):
    require(type(countries) is dict and set(countries) == MEMBERS, BAD)
    size = accepted = 0
    for row in countries.values():
        require(type(row) is dict and set(row) == FIELDS, BAD)
        require(all(type(row[k]) is int for k in ('matched', 'held', 'codes')), BAD)
        require(0 < row['codes'] <= row['matched'] <= 100_500 and 0 <= row['held'] <= 100_500, BAD)
        require(day(row['oldest']) <= day(row['newest']) <= day(marker) <= day(log['day']), BAD)
        accepted += row['matched']
        size += row['matched'] + row['held']
    require(type(pages) is int and pages == size // nsi.SIZE + 1 and 1 <= pages <= 201, BAD)
    require(accepted == log['steps']['practice']['count'], BAD)
    return countries


def check_comparison(clock, comparison):
    rows = (clock or {}).get('countries')
    if rows is not None and comparison is not None:
        ru = rows['RU']
        require((ru['matched'], ru['codes'], ru['held']) ==
                (comparison['rows'], comparison['codes'], comparison['held']), BAD)


def summarize(rows, nations, book, when):
    view = book['editions'][when]
    cases = book['cases']
    accepted = {}
    for i in view['records']:
        require(type(i) is int and 0 <= i < len(cases) and cases[i][0] not in accepted, BAD)
        accepted[cases[i][0]] = cases[i][1:]
    pending = {i: (src, who, why) for i, src, who, why in view['quarantine']}
    require(len(pending) == len(view['quarantine']) and accepted.keys().isdisjoint(pending), BAD)
    dates = {k: [] for k in MEMBERS}
    codes = {k: set() for k in MEMBERS}
    held = dict.fromkeys(MEMBERS, 0)
    for row in rows:
        data = row['data']
        k = nsi.place(data['Country'], nations)
        require(k in MEMBERS, BAD)
        uid, orig = row['id'], data['CodeTNVED']
        stamp = row['dateTimeUpdated']
        require(stamp.endswith('Z') and day(stamp[:10]) <= when, BAD)
        dates[k].append(stamp[:10])
        if uid in pending:
            a, who, reason = pending.pop(uid)
            require((a, who) == (orig, k) and reason in ('length', 'missing'), BAD)
            held[k] += 1
            continue
        require(uid in accepted, BAD)
        code, src, who, pos, start, end = accepted.pop(uid)
        require((who, src, code) == (k, orig, re.sub(r'\s', '', orig)) and
                re.fullmatch('[0-9]{10}', code) and type(pos) is int and 0 <= pos < len(book['texts']), BAD)
        require([nsi.clean(data['Description']), nsi.clean(data.get('Justification'), True)] == book['texts'][pos], BAD)
        require((start, end) == (row['dateTimeFrom'][:10], row['dateTimeTo'][:10]) and
                start <= when <= end, BAD)
        codes[k].add(code)
    require(not accepted and not pending and all(dates.values()), BAD)
    result = {k: dict(matched=len(v) - held[k], held=held[k], codes=len(codes[k]),
                      oldest=min(v), newest=max(v)) for k, v in sorted(dates.items())}
    require({k: v['matched'] for k, v in result.items()} == book['scope'][when]['scope'], BAD)
    return result


def rowset(home, receipts, date, pages):
    # Page files never go into the published directory. Only use a bound digest.
    entries = {u: h for u, h, status, stamp in receipts}
    require(type(pages) is int and 1 <= pages <= 201 and len(entries) == len(receipts), BAD)
    base = P(home) / 'cache' / 'objects'
    require(not base.is_symlink() and base.resolve() == P(home).resolve() / 'cache' / 'objects', BAD)

    def read(n, offset):
        u = nsi.endpoint(n, date, offset=offset)
        h = entries.get(u)
        require(type(h) is str and re.fullmatch('[a-f0-9]{64}', h), BAD)
        f = base / h
        require(not f.is_symlink() and f.is_file() and 0 < f.stat().st_size <= 9_000_000, BAD)
        raw = f.read_bytes()
        require(sha(raw) == h, BAD)
        return nsi.checked_page(decode(raw), n, date, offset, 'elements')

    nations = nsi.countries(read('2021', 0))
    rows = []
    for index in range(pages):
        page = read('1999', index * nsi.SIZE)
        require((len(page) < nsi.SIZE) == (index + 1 == pages), BAD)
        rows.extend(page)
    require(len(rows) == len({x['id'] for x in rows}) and rows, BAD)
    return rows, nations


def inspect(home, log, receipts, pages):
    # Heavy readers stay local to this function. Pages validation needs only
    # the standard library and the compact checks at the top of this file.
    from . import practice_delta, supplement
    detail = log['layers']['practice']
    at = log['day']
    require(detail['asOf'] == at, BAD)
    delta = decode(gzip.decompress(dl.read_layer(home, detail, 'practice')))
    require(delta['sha256'] == detail['content'], BAD)
    book = practice_delta.restore(supplement.nsi_base(), delta)
    require(book['days'][-1] == at, BAD)
    expected = sorted((nsi.endpoint(n, d, method, pos), h, t)
                      for n, d, method, pos, h, t in book['proof'] if d == at)
    require(expected and expected == sorted((u, h, t) for u, h, status, t in receipts), BAD)
    raw, nations = rowset(home, receipts, at, pages)
    return summarize(raw, nations, book, at)


def cache_pins(home, log):
    """Hold the exact objects needed by the independent pre-upload check."""
    trace = decode(gzip.decompress(dl.read_layer(home,log['trace'],'checks')))
    records = dl.check_trace(trace,log)['sources']['practice']
    urls = {nsi.endpoint('2021', log['day'])}
    urls.update(nsi.endpoint('1999', log['day'], offset=i*nsi.SIZE) for i in range(201))
    pins = {h for u,h,status,stamp in records if u in urls}
    require(1 <= len(pins) <= 202, BAD)
    return pins
