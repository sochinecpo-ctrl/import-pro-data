"""Read-only catalogue on GitHub Pages. Resolve the code on the caller's machine."""
from __future__ import annotations

import argparse
import copy
import json
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

from . import dailylog, ettcheck, gate, hosted, ledger, model, printed, standby
from .core import Refuse, code, day, decode, official, put, require, sha, today

MANIFEST = 'data/manifest.json'
LIMIT = 96_000_000
SCOPE = 'Справка по опубликованной редакции. Сверьте код, дату, страну, льготы и ограничения. Сумма платежей не определяется.'


def _disk(folder):
    base = Path(folder).resolve(strict=True)
    require(base.is_dir(), 'Выберите папку опубликованного сайта.')

    def read(name, limit, tag):
        require(name == hosted.CHECK or hosted.PUBLIC.fullmatch(name), 'Проверьте путь к файлу.')
        f = base / name
        require(f.is_file() and f.resolve() == f and 0 < f.stat().st_size <= limit,
                'Нет файла нужного размера в папке сайта.')
        with f.open('rb') as stream:
            return stream.read(limit + 1)
    return read


def _path(rows, key):
    """Only the most recent complete anchor and deltas up to the exact pin."""
    pos = next((i for i, r in enumerate(rows) if r['id'] == key), None)
    require(pos is not None, 'Указанной редакции нет в истории.')
    start = max((j for j in range(pos + 1) if 'full' in rows[j]), default=None)
    require(start is not None, 'Нет полного снимка для этой редакции.')
    yield rows[start]['full']
    for j in range(start + 1, pos + 1):
        require('delta' in rows[j], 'История прерывается.')
        yield rows[j]['delta']


def _source(doc, page):
    url = doc.get('evidence') or doc['url']
    official(url)
    return dict(title=doc['title'], url=url, page=page, sha256=doc['sha256'],
                checkedOn=doc.get('checkedOn'), published=doc.get('published'),
                receivedAt=doc.get('receivedAt'))


def _column(data, key):
    item = data['items'][key]
    group = 'gr' + key[:2]
    base = [r for r in item['rates'] if r['kind']=='duty' and r['scope']=='observation'
            and r['priority']==0 and r['origin']==['*'] and group in r['docs']]
    if len(base)!=1 or not item.get('page') or base[0].get('page') != item['page']:
        return None
    doc = data['documents'][group]
    if doc.get('verification') != 'file' or not doc.get('sha256'):
        return None
    return dict(text=base[0]['value'], source=_source(doc, item['page']),
                notes=list(item.get('notes', [])))


def _reference(data, key):
    # Only unconditional ETT rows for the selected snapshot. Never pick an
    # origin or automatically carry an observation into a different day.
    item = data['items'][key]
    if item.get('hold'):
        return None
    found = model.inspect(data, key, data['asOf'], '*')
    if found['status'] != 'component':
        return None
    rule = found['rule']
    if rule['origin'] != ['*'] or rule['kind'] != 'duty':
        return None
    group = 'gr' + key[:2]
    # A group table and a tariff note are different PDFs. A decision can
    # have a third PDF. Do not transplant page numbers between the three.
    pages = {group: item.get('page')}
    if rule.get('note'):
        note = data['notes'].get(rule['note'])
        if not note or rule['note'] not in item['notes'] or not note.get('page'):
            return None
        if 'ett' not in rule['docs'] or note['page'] != rule.get('page'):
            return None
        pages['ett'] = note['page']
    elif rule['scope']=='explicit' or rule.get('page') != pages[group]:
        return None
    docs = [_source(d, pages.get(name)) for name,d in
            zip(rule['docs'], found['documents'], strict=True)]
    if group not in rule['docs'] or not docs or not pages[group]:
        return None
    return dict(asOf=data['asOf'], text=rule['value'], scope=rule['scope'],
                start=rule.get('start'), end=rule.get('end'), note=rule.get('note'), condition=rule['condition'],
                sources=docs)


def _signal(change, key):
    if not change:
        return 'unverified'
    for field in ('removed', 'added', 'changed'):
        if key in change[field]:
            return field
    if any(change[n] != len(change[var]) for n, var in
           [('edited', 'changed'), ('gone', 'removed'), ('new', 'added')]):
        return 'incomplete'
    return 'not_listed'


@dataclass(frozen=True)
class Catalogue:
    data: dict
    release: dict
    difference: dict | None
    observation: tuple | None = None

    def card(self, key):
        """JSON-safe reference for a 10-character ASCII string. Does not issue requests."""
        code(key)
        item = self.data['items'].get(key)
        column = _column(self.data, key) if item else None
        ref = _reference(self.data, key) if column else None
        status = 'absent' if not item else 'reference' if ref else 'hold'
        change = self.difference
        signal = _signal(change, key)
        if signal in ('changed', 'removed', 'added', 'incomplete'):
            status = 'hold'
        from . import annex13
        advisory = annex13.notice(key, self.data['asOf'], item)
        if advisory:
            status, ref = 'hold', None
        if change and change.get('case150') and key in (ettcheck.LEGACY, *ettcheck.NEW):
            info = change['case150']
            advisory = dict(decision=ettcheck.CARD, tariff=ettcheck.PDF, page=123,
                            status=info['status'], published=info['published'],
                            effective=info['effective'], oldCode=ettcheck.LEGACY,
                            options=list(ettcheck.NEW), automatic=False)
        from . import fee_scope, code_holds
        if not advisory and item and code_holds.term_hold(key,self.data['asOf']):
            status,ref='hold',None
            advisory=dict(code_holds.term_record(key),reason=code_holds.term_hold(key,self.data['asOf']))
        fee_issue = fee_scope.hold(key, self.data['asOf'])
        if fee_issue and item:
            status, ref = 'hold', None
            advisory = dict(advisory or {}, decision=ettcheck.CARD, automatic=False,
                            reason=fee_issue, feeReference=fee_scope.LIST_PAGE, fee=None)
        seen = None
        if self.observation:
            meta, table = self.observation
            seen = dict(source='EEC', status=meta['status'], observed=meta['table']['observed'],
                        codes=meta['table']['rows'], applied=False, record=printed.lookup(meta,table,key))
            if meta['status']=='read':
                latest = seen['record']
                if (not latest and item) or (latest and (not item or not column or
                        latest['baseColumn']!=column['text'] or latest['notes']!=column['notes'] or
                        latest['checks']!=item['checks'])):
                    status='hold'
        return dict(format='importpro-public-card/1', code=key, name=item['name'] if item else None,
                    status=status, baseColumn=column, rateAtSnapshot=ref, declarationRate=None, total=None,
                    scope=SCOPE, checks=copy.deepcopy(item['checks']) if item else None,
                    currentComparison=signal, advisory=advisory, release=copy.deepcopy(self.release),
                    **({'printedTariff':seen} if seen is not None else {}))


def _load(read, *, edition=None, pin=None, tag=''):
    used = 0

    def fetch(name, maximum, expected=None):
        nonlocal used
        require(0 < maximum <= LIMIT - used, 'Превышен лимит загрузки справочника.')
        body = read(name, maximum, tag)
        require(type(body) is bytes and 0 < len(body) <= maximum, 'Неверный размер файла сайта.')
        used += len(body)
        if expected is not None:
            require(sha(body) == expected, 'Файл сайта отличается от описи.')
        return body

    listing = fetch(hosted.CHECK, 1_000_000, pin)
    checks = hosted.remote_map(listing, sha(listing))
    manifest = decode(fetch(MANIFEST, 900_000, checks[MANIFEST]))
    require(manifest.get('simulation', False) is False, 'Тестовая редакция не подходит.')
    hosted.verify_data_files(manifest, checks)
    key = hosted.ident(edition) if edition is not None else manifest['head']
    log = manifest.get('sync')
    comparison = None
    if 'reserve.json' in checks:
        require(log, 'Нет отчёта к резервным данным.')
        reserve = decode(fetch('reserve.json', 24_000, checks['reserve.json']))
        standby.check(reserve, log)
        if key == manifest['head']:
            comparison = reserve.get('tariff')
    if log:
        trace = log['trace']
        evidence = ledger.unpack(trace, fetch('data/'+trace['path'], trace['bytes'], trace['sha256']))
        dailylog.check_trace(evidence, log)
    observation = None
    require((printed.META in checks)==(printed.FILE in checks), printed.BAD)
    if printed.META in checks and key==manifest['head']:
        metadata = fetch(printed.META,1200,checks[printed.META])
        packet = fetch(printed.FILE,printed.PACK,checks[printed.FILE])
        meta = printed.check_pair(metadata,packet)
        printed.bound(meta,log)
        table = printed.decode_table(packet)
        require(dailylog.at_day(meta['table']['observed'])<=today(), printed.BAD)
        if meta['status']=='read':
            require(printed.files(table)==ettcheck.file_list(evidence['sources']['tariff'],log), printed.BAD)
        observation = meta,table
    with TemporaryDirectory(prefix='ipro-card-') as directory:
        out = Path(directory)
        for meta in _path(manifest['versions'], key):
            body = fetch('data/'+meta['path'], meta['bytes'], meta['sha256'])
            put(ledger.safe_file(out, meta['path']), body)
        data = ledger.reconstruct(out, manifest, key)
        gate.validate(data)
    require(fetch(hosted.CHECK, 1_000_000) == listing, 'Публикация сменилась. Повторите запрос.')
    require(data['asOf'] <= today() and (not log or day(log['day']) <= today()),
            'Дата публикации опережает часы. Проверьте дату.')
    report = None
    if log:
        states = {k: v['state'] for k, v in log['steps'].items()}
        report = dict(day=log['day'], checkedAt=log['at'], status=log['status'], sections=states,
                      passed=sum(x == 'ok' for x in states.values()), total=len(states))
    details = dict(asOf=data['asOf'], edition=key, codes=len(data['items']),
                   selectedIsPublishedHead=key == manifest['head'], publishedHead=manifest['head'],
                   publishedAsOf=manifest['date'], inventorySha256=sha(listing),
                   pinChecked=pin is not None, latestCheck=report)
    return Catalogue(data, details, comparison, observation)


def open_catalogue(site=None, *, edition=None, pin=None):
    """Load once. With site=... use a local Pages directory without network access."""
    if pin is not None:
        hosted.ident(pin)
    if edition is not None:
        hosted.ident(edition)
    if site is not None:
        return _load(_disk(site), edition=edition, pin=pin)
    return _load(hosted.public_file, edition=edition, pin=pin, tag=str(int(time.time())))


def main(argv=None):
    parser = argparse.ArgumentParser(description='Справка по коду ТН ВЭД из статических файлов Импорт PRO.')
    parser.add_argument('codes', metavar='КОД', nargs='+', help='Десять цифр, в том числе ведущие нули.')
    parser.add_argument('--site', metavar='ПАПКА', help='Копия сайта на диске. Отключает сетевые запросы.')
    parser.add_argument('--edition', metavar='SHA256', help='Нужная редакция. Автозамены нет.')
    parser.add_argument('--pin', metavar='SHA256', help='Ожидаемый SHA-256 файла SHA256SUMS.txt.')
    opt = parser.parse_args(argv)
    try:
        require(1 <= len(opt.codes) <= 500, 'Передайте от одного до 500 кодов.')
        keys = [code(k) for k in opt.codes]
        catalogue = open_catalogue(opt.site, edition=opt.edition, pin=opt.pin)
        result = [catalogue.card(k) for k in keys]
    except Exception as e:
        message = str(e) if isinstance(e, Refuse) else 'Не удалось открыть или сверить данные. Повторите проверку.'
        print(json.dumps(dict(status='blocked', reason=message, total=None), ensure_ascii=False), file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
