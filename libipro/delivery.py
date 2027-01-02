"""One-shot public delivery check, suitable for a reader outside GitHub.

A working timer and an updated journal are separate signals. Only count the
first scheduled attempt if Pages, the main-branch receipt and Actions agree.
Read-only, no tokens, writes, message delivery, rates or release authority.
"""
from __future__ import annotations
import datetime as dt
from http.client import HTTPException
import re
import sys
from urllib import request

from . import daily_guard as guard, dailylog, edition_guard, hosted, pulse, sitebadge, source_status
from .core import MSK, decode, raw, require, sha

JOURNAL = 'https://raw.githubusercontent.com/' + pulse.REPO + '/main/state/joblog.json'
INVALID = 'Не совпали сведения о доставке редакции'
ERRORS = (ValueError, TypeError, KeyError, IndexError, OverflowError, AttributeError,
          OSError, HTTPException, RecursionError)
TABLE = 'SHA256SUMS.txt'
MANIFEST = 'data/manifest.json'


def public_journal():
    client = request.build_opener(request.ProxyHandler({}), pulse.Direct())
    headers = {'User-Agent': 'Import-PRO-Delivery', 'Cache-Control': 'no-cache',
               'Accept-Encoding': 'identity'}
    with client.open(request.Request(JOURNAL, headers=headers), timeout=15) as response:
        data = response.read(16_000_001)
        require(response.status == 200 and response.url == JOURNAL and 0 < len(data) <= 16_000_000, INVALID)
        return decode(data)


def ordinary(key):
    if key == 'index.html':
        # Use the address the visitor opens. No query string or cached local file.
        return hosted.public_file(key, hosted.LIMIT, '')
    if key == 'status.html':
        return hosted.public_file(key, 2_000_000, '')
    return guard.public(key)


def published(journal, get):
    """Read the two entry pages, status and manifest under one stable receipt."""
    require(type(journal) is list and 0 < len(journal) <= 180, INVALID)
    row = journal[-1]
    cloud = row['cloud']
    require(row['exported'] is True and row['action'] == cloud['operation'], INVALID)
    who = sitebadge.origin(cloud)
    require(cloud['version'] == hosted.IDENTITY and re.fullmatch('[a-f0-9]{40}', cloud['revision']), INVALID)
    hosted.ident(cloud['workflow'])
    assets = {}

    def read(key):
        if key == TABLE or key not in assets:
            assets[key] = get(key)
        return assets[key]

    site = edition_guard.inspect(read, cloud['site'], who['run'], who['attempt'],
                                 who['event'], who['operation'])
    hashes = hosted.remote_map(assets[TABLE], cloud['site'])
    for key in ('index.html', 'status.html'):
        require(hashes[key] == sha(read(key)), INVALID)
    html = read('index.html')
    source_status.verify(read(source_status.FILE), html, read(MANIFEST), who)
    require(all(html.count(marker) == 1 for marker in
                (sitebadge.OPEN, sitebadge.LOAD, sitebadge.CLOSE)), INVALID)
    visible = decode(html.split(sitebadge.OPEN, 1)[1].split(sitebadge.LOAD, 1)[0])
    expected = sitebadge.payload(who, read(MANIFEST), None)
    keys = ('format', 'source', 'date', 'edition', 'release', 'codes', 'manifest',
            'day', 'at', 'outcome', 'passed', 'issues')
    require(raw([visible[k] for k in keys]) == raw([expected[k] for k in keys]), INVALID)
    manifest = decode(read(MANIFEST))
    before = cloud['before']
    require(raw(before) == raw(hosted.point(dict(head=before['id'], date=before['date'],
                                                release=before['release'], codes=before['codes']))), INVALID)
    proof = hosted.compare(before, cloud['after'], who['operation'], row['state'],
                           manifest.get('sync'), who['start'], cloud['finished'])
    require(raw(proof) == raw({k: cloud[k] for k in proof}) and
            (who['operation'] != 'update' or proof['checked'] is not None) and
            site['publication'] == who and row['active'] == manifest['head'] and
            raw(cloud['after']) == raw(hosted.point(manifest)) and sha(read(TABLE)) == cloud['site'], INVALID)
    return site, manifest, assets


def report(site, when):
    current, message = edition_guard.assess(site, when)
    edition = site['edition']
    check = site['check']
    require(dailylog.canonical_time(site['publication']['start']) <= when and
            (not check['finishedAt'] or dailylog.canonical_time(check['finishedAt']) <= when), INVALID)
    return dict(run=site['publication']['run'], attempt=site['publication']['attempt'],
                operation=site['publication']['operation'], event=site['publication']['event'],
                editionDate=edition['date'], editionId=edition['id'], checkDate=check['day'],
                ageSeconds=int(edition_guard.elapsed(edition['date'], when).total_seconds()),
                current=current, detail=message,
                pending=check['pending'],
                sections={k: dict(state=r['state'], checkedFor=r['confirmedFor'], reason=r['reason'])
                          for k, r in site['sections'].items()})


def check(*, get=ordinary, history=public_journal, github=pulse.public_json,
          clock=lambda: dt.datetime.now(dt.timezone.utc)):
    """Keep verified observations if just one channel is unavailable."""
    problems = []
    try:
        journal = history()
        site, manifest, files = published(journal, get)
    except ERRORS:
        problems.append('publication')
    try:
        meta, recent = github(pulse.API), github(pulse.SCHEDULE)
    except ERRORS:
        problems.append('schedule')
    now = clock()
    require(now.tzinfo is not None and now.utcoffset() is not None, INVALID)
    now = now.astimezone(dt.timezone.utc)
    today = now.astimezone(MSK).date().isoformat()
    result = dict(format='importpro-delivery/1', usage='monitor-only', moscowDay=today,
                  checkedAt=now.isoformat(timespec='seconds'), problems=problems,
                  scheduledDelivery=False, publication=None, schedule=None)
    if 'publication' not in problems:
        try:
            require(dailylog.canonical_time(journal[-1]['cloud']['finished']) <= now, INVALID)
            result['publication'] = report(site, now)
        except ERRORS:
            problems.append('publication')
    if 'schedule' not in problems:
        try:
            timer = pulse.inspection(meta, recent, now)
            run = next((v for v in recent['workflow_runs'] if v['id'] == timer['run']), None)
            number = run.get('run_number') if run else None
            require(number is None or pulse.pos(number), INVALID)
            result['schedule'] = dict(number=number, **{k: timer.get(k) for k in
                                      ('alert', 'run', 'attempt', 'created', 'conclusion', 'url')})
        except ERRORS:
            problems.append('schedule')
    if not problems and result['publication']['current'] and timer['alert'] == 'success':
        try:
            row = journal[-1]
            start = pulse.exact(run['run_started_at'])
            finished = dailylog.canonical_time(row['cloud']['finished'])
            complete = (run['run_attempt'] == 1 and pulse.exact(run['created_at']).astimezone(MSK).date().isoformat() == today and
                        start <= dailylog.canonical_time(row['cloud']['start']) <=
                        dailylog.canonical_time(site['check']['finishedAt']) <= finished <= now and
                        guard.delivered(row, manifest['sync'], manifest, today, run, files.__getitem__))
            result['scheduledDelivery'] = bool(complete)
        except ERRORS:
            problems.append('binding')
    return result


def main(args):
    if args:
        print('Запустите python3 -B -S -m libipro.delivery без параметров.', file=sys.stderr)
        return 2
    result = check()
    print(raw(result).decode())
    return 2 if result['problems'] else 0 if result['scheduledDelivery'] else 1


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
