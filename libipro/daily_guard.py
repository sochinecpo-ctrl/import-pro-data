"""Read-only monitor for the dedicated repository. No tokens, writes to state or downloads of invoices.

A separate Actions job may request the normal update, never a promotion or a rerun
of an old revision. Only static checks and the data on Pages can prove delivery.
"""
from __future__ import annotations
import datetime as dt
import os
from pathlib import Path
import re
import sys
from typing import NamedTuple
from urllib import request

from . import dailylog
from .core import MSK, ROOT, day, decode, digest, read, require, sha

REPO = 'sochinecpo-ctrl/import-pro-data'
PATH = '.github/workflows/daily.yml'
SITE = 'https://sochinecpo-ctrl.github.io/import-pro-data/'
UTC = dt.timezone.utc
LIMIT = dt.timedelta(hours=26)
RUN_LIMIT = dt.timedelta(hours=6, minutes=15)
FULL = frozenset(('published', 'unchanged'))
TRIGGER = frozenset(('schedule', 'workflow_dispatch'))
NOT_READY = 'Откройте журнал основного задания. Расчётная редакция на сегодня не подтверждена.'


class Decision(NamedTuple):
    alert: bool
    recover: bool
    message: str
    latest: int


def timestamp(value):
    require(type(value) is str and re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ', value),
            'Не получено время события GitHub')
    return dt.datetime.fromisoformat(value.replace('Z', '+00:00'))


def number(n):
    require(type(n) is int and 0 < n < 10**19, 'Не получен номер события GitHub')
    return n


def history(workflow, page, now):
    """A short, unordered, or unrelated page cannot prove the absence of a run."""
    require(workflow['path'] == PATH and workflow['state'] == 'active', 'Основное задание неактивно')
    wid = number(workflow['id'])
    rows = page['workflow_runs']
    require(type(rows) is list and len(rows) <= 100 and type(page['total_count']) is int
            and page['total_count'] >= len(rows), 'Ответ GitHub неполон')
    dates = {}
    for r in rows:
        rid = number(r['id'])
        require(rid not in dates and r['workflow_id'] == wid and r['path'] == PATH and
                r['head_branch'] == 'main' and r['repository']['full_name'] == REPO and
                r['head_repository']['full_name'] == REPO and r['event'] in TRIGGER and
                re.fullmatch('[0-9a-f]{40}', r['head_sha']) and number(r['run_attempt']),
                'Запуск из другого задания или другой ветки')
        dates[rid] = timestamp(r['created_at'])
        require(dates[rid] <= now and (r['status'] in ('queued','waiting','requested','pending','in_progress','completed'))
                and ((r['status']=='completed' and bool(r['conclusion'])) or
                     (r['status']!='completed' and r['conclusion'] is None)), 'Некорректный статус события GitHub')
    rows = sorted(rows, key=lambda r:(dates[r['id']],r['id']), reverse=True)
    require(len(rows) == page['total_count'] or (len(rows) == 100 and dates[rows[-1]['id']] < now-LIMIT),
            'Нет полной истории за 26 часов')
    return rows, dates


def delivered(row, log, manifest, today, run, get):
    """Validate the actual ordinary URL and its receipt, independently of a green deploy job."""
    c = row['cloud']
    report = dailylog.valid(log, manifest['head'])
    seen = c.get('checked')
    wanted = dict(id=manifest['head'], date=manifest['date'], release=manifest['release'], codes=manifest['codes'])
    if not (row['action'] == c['operation'] == 'update' and row['exported'] is True
            and run['conclusion'] == 'success' and run['id'] == c['run'] and run['event'] == c['event']
            and run['run_attempt'] == c['attempt'] and c['revision'] == run['head_sha']
            and c['after'] == wanted and c['full'] is True and row['active'] == wanted['id']
            and seen and seen['stamp'] == digest(report)
            and seen['counts'] == dict(ok=len(dailylog.STEPS),review=0,error=0)
            and seen['date'] == day(wanted['date']) == report['day'] == today
            and seen['result'] == row['state'] == report['status'] and report['status'] in FULL):
        return False
    checks = get('SHA256SUMS.txt')
    if sha(checks) != c['site']:
        return False
    payload = get('data/manifest.json')
    pair = [x for x in checks.decode('utf8').splitlines() if x.endswith('  data/manifest.json')]
    return (pair == [sha(payload)+'  data/manifest.json'] and decode(payload) == {**manifest, 'sync':report}
            and checks == get('SHA256SUMS.txt'))


def placement_only(runs, journal, manifest, dates, now):
    """A verified redeploy leaves the source scan outstanding. No other dispatch is ignored."""
    if not runs or not manifest or len(runs)>len(journal):
        return False
    point = dict(id=manifest['head'], date=manifest['date'], release=manifest['release'], codes=manifest['codes'])
    for run,entry in zip(runs,reversed(journal)):
        c=entry.get('cloud',{})
        if not (run['event']==c.get('event')=='workflow_dispatch'
                and run['conclusion'] in ('success','failure')
                and c.get('version')=='importpro-hosted/1'
                and run['id']==c.get('run') and run['head_sha']==c.get('revision')
                and run['run_attempt']==c.get('attempt')==1
                and entry.get('action')==c.get('operation')=='redeploy'
                and entry.get('state')=='unchanged' and entry.get('exported') is True
                and entry.get('active')==point['id'] and c.get('before')==c.get('after')==point
                and c.get('checked',False) is None and c.get('changed') is False and c.get('full') is False
                and re.fullmatch('[a-f0-9]{64}',c.get('site',''))
                and dates[run['id']]<=dailylog.canonical_time(c['start'])<=dailylog.canonical_time(c['finished'])<=now):
            return False
    return True


def assess(workflow, page, journal, log, manifest, now, get, *, scheduled=False):
    """Fail closed on partial history. The recovery window leaves time for all normal gates before midnight."""
    require(now.tzinfo is not None and type(scheduled) is bool, 'Требуется точное время')
    now = now.astimezone(UTC)
    rows, dates = history(workflow, page, now)
    local = now.astimezone(MSK)
    today = local.date().isoformat()
    last = rows[0]['id'] if rows else 0
    def outcome(alert, message, retry=False):
        allowed = (retry and scheduled and last > 0 and 6 <= now.hour < 13)
        return Decision(alert, allowed, message, last)
    def on_date(r):
        return dates[r['id']].astimezone(MSK).date().isoformat() == today

    timer = next((r for r in rows if r['event']=='schedule'), None)
    missed = timer is None or now-dates[timer['id']] >= LIMIT
    if any(r['status'] != 'completed' for r in rows):
        stuck = any(r['status']!='completed' and now-timestamp(r['run_started_at'] or r['created_at']) >= RUN_LIMIT
                    for r in rows)
        warn = missed or stuck
        return outcome(warn, ('Проверьте расписание и длительность. ' if warn else '')+
                       'Проверка уже идёт или стоит в очереди. Второй запуск не нужен.')
    # Re-runs keep the original created_at. Ignore neither a manual pause nor a fresh retry.
    manual = any(r['event']=='workflow_dispatch' and on_date(r) for r in rows)
    retried = any(r['run_attempt']>1 and timestamp(r['run_started_at']).astimezone(MSK).date()==local.date() for r in rows)
    recent = next((r for r in rows if on_date(r)), None)
    current = bool(timer and on_date(timer))
    failed = bool(current and timer['conclusion'] != 'success')
    if not current and not missed and not recent:
        return outcome(True, 'Сегодня плановый запуск ещё не найден. С предыдущего прошло меньше 26 часов.')
    if recent and recent['conclusion'] == 'success' and journal:
        # A redeploy or rollback can never stand in for today's update.
        entry = next((e for e in reversed(journal) if e.get('action')=='update'), None)
        if entry and entry is journal[-1] and delivered(entry,log,manifest,today,recent,get):
            if failed or not current:
                return outcome(True, 'Плановая проверка не завершена успешно. Отдельный запуск подтвердил все разделы и выпуск на сайте.')
            return outcome(False, 'Плановая проверка и опубликованный выпуск за сегодня подтверждены.')
    if missed:
        problem = 'За 26 часов не найден плановый запуск.'
    elif failed:
        problem = 'Плановый запуск не завершился успешно.'
    else:
        problem = 'Журнал и выпуск сайта не подтверждают актуальную базу.'
    if rows and rows[0]['conclusion'] == 'cancelled':
        return outcome(True, problem+' Отменённое задание не перезапускается.')
    if manual and missed and not current and not retried and (not log or log.get('day')!=today):
        # Ignore only a contiguous, fully matched sequence of today's site placements.
        # A missing timer can then be recovered once. Never replay an intervening cancellation.
        placements=[r for r in rows if on_date(r)]
        earlier=rows[len(placements):]
        if (earlier and earlier[0]['conclusion']!='cancelled'
                and placement_only(placements,journal,manifest,dates,now)):
            return outcome(True,problem+' Повторное размещение сайта не проверяет источники. '+NOT_READY,True)
    if manual or retried:
        return outcome(True, problem+' Сегодня уже был отдельный запуск. '+NOT_READY)
    # Do not auto-repeat an explicit cancellation, a legal hold or an invalid release.
    repeat = missed or bool(failed and timer['conclusion'] in ('failure','timed_out'))
    if repeat and journal and recent and journal[-1].get('cloud',{}).get('run') == recent['id']:
        entry = journal[-1]
        repeat = repeat and entry['action']=='update' and entry['state']=='error'
        if log and log['day']==today:
            report = dailylog.valid(log, manifest['head'])
            require(entry['cloud']['checked']['stamp']==digest(report), 'Другой журнал источников')
            repeat = repeat and any(v['state']=='error' and v['reason']=='network' for v in report['steps'].values())
    return outcome(True, problem+' '+NOT_READY,repeat)


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def public(key):
    require(key in ('SHA256SUMS.txt','data/manifest.json','status.json'), 'Неизвестный файл')
    url = SITE+key
    with request.build_opener(request.ProxyHandler({}), NoRedirect()).open(
            request.Request(url,headers={'Cache-Control':'no-cache','User-Agent':'Import-PRO-status'}),
            timeout=20) as f:
        b=f.read(1_000_001)
        require(f.status==200 and f.url==url and 0<len(b)<=1_000_000, 'Сайт не подтвердил выпуск')
        return b


def monitor_site(decision, journal, get, now):
    """Observe a silent or stale publication even if a job is still running.
    A broken public endpoint never grants a new dispatch permission.
    """
    from .edition_guard import inspect, assess as assess_edition
    try:
        latest=next(r for r in reversed(journal) if r['exported'] is True)
        c=latest['cloud']
        value=inspect(get,c['site'],c['run'],c['attempt'],c['event'],c['operation'])
        ready, message=assess_edition(value,now)
    except (StopIteration, OSError, ValueError, KeyError, IndexError, TypeError, AttributeError):
        ready=False
        message='Не удалось подтвердить выпуск на обычном адресе сайта.'
    if not ready:
        lead=decision.message+' ' if decision.alert else ''
        return decision._replace(alert=True,message=lead+message)
    return decision


def main(folder, out, event):
    from . import retry_clock
    require(event in TRIGGER, 'Неподходящее событие')
    state = ROOT/'state'
    journal=read(state/'joblog.json')
    clock=dt.datetime.now(UTC)
    workflow, page=read(folder/'workflow.json'),read(folder/'runs.json')
    log, manifest=read(state/'health.json'),read(state/'public/manifest.json')
    tick=event=='schedule' and os.environ.get('IMPORTPRO_SCHEDULE')==retry_clock.CRON
    reference=''
    if tick:
        reference=retry_clock.scheduled(workflow,page,journal,log,manifest,clock) or ''
        if reference:
            decision=Decision(False,True,'Нужна повторная проверка всех источников. Попытка '+reference[-1]+' из 4.',
                              journal[-1]['cloud']['run'])
        else:
            decision=Decision(False,False,'Срок повтора не наступил или новый обход не требуется.',0)
    else:
        decision = assess(workflow,page,journal,log,manifest,clock,public,scheduled=event=='schedule')
        decision = monitor_site(decision,journal,public,dt.datetime.now(UTC))
        if (decision.recover and journal and journal[-1].get('action')=='update'
                and journal[-1].get('cloud',{}).get('run')==decision.latest
                and log.get('day')==clock.astimezone(MSK).date().isoformat()
                and journal[-1].get('attempt') in (1,2,3,4)):
            # The normal 12:17 watchdog must not race the network retry queue or reset its limit.
            reference=retry_clock.scheduled(workflow,page,journal,log,manifest,clock) or ''
            decision=decision._replace(recover=bool(reference))
    print(('::error::' if decision.alert else '::notice::')+decision.message,flush=True)
    with out.open('a',encoding='utf-8') as f:
        f.write('retry='+('yes' if decision.recover else 'no')+'\n')
        f.write('alert='+('yes' if decision.alert else 'no')+'\n')
        f.write('last='+str(decision.latest)+'\n')
        f.write('reference='+reference+'\n')


if __name__=='__main__':
    try:
        main(Path(sys.argv[1]),Path(os.environ['GITHUB_OUTPUT']),os.environ['GITHUB_EVENT_NAME'])
    except (ValueError, OSError, KeyError, TypeError, IndexError, AttributeError):
        print('::error::Не удалось сверить расписание и выпуск. Проверьте GitHub Actions. Повтор не назначен.')
        raise SystemExit(1)
