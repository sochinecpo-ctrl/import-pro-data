"""A GitHub retry is a separate, complete source scan, never a wait on a billed runner.

The queue is derived, not stored. A new deployment, cancel, different parent, later calendar
day, user intervention or a successful publication invalidates the previous request.
"""
from __future__ import annotations
import datetime as dt
from pathlib import Path
import re
from . import dailylog
from .core import MSK, digest, read, require

CRON='23,53 4-14 * * *'
GAP=dt.timedelta(hours=1)
UTC=dt.timezone.utc
REFERENCE=re.compile(r'retry-([1-9][0-9]{0,18})-([234])')


def pending(journal,log,manifest,clock):
    """Check a single causal chain within one Moscow day. Only retry a recorded network error."""
    require(isinstance(clock,dt.datetime) and clock.tzinfo is not None, 'Нет времени GitHub')
    today=clock.astimezone(MSK).date().isoformat()
    if not journal or not log or not manifest or log.get('day')!=today:
        return
    row=journal[-1]
    cloud=row.get('cloud',{})
    report=cloud.get('checked')
    n=row.get('attempt')
    if (row.get('action')!='update' or row.get('state')!='error' or not row.get('exported')
            or log.get('status')!='error' or not report or cloud.get('changed') is not False
            or cloud.get('full') is not False or cloud.get('attempt')!=1
            or type(n) is not int or n not in (1,2,3)
            or n!=log.get('attempt') or n!=report.get('attempt')):
        return
    valid=dailylog.valid(log,manifest['head'])
    require(row['active']==manifest['head']==cloud['after']['id']==cloud['before']['id']
            and report['stamp']==digest(valid) and report['date']==today==row['date']
            and report['result']=='error' and cloud['operation']=='update'
            and report['trace']==log['trace']['sha256'] and report['at']==log['at'],
            'Журналы предыдущей попытки не совпали')
    if not any(v['state']=='error' and v['reason']=='network' for v in valid['steps'].values()):
        return
    if len(journal)<n:return
    chain=journal[-n:]
    previous=None
    for i,entry in enumerate(chain,1):
        c=entry.get('cloud',{})
        seen=c.get('checked') or {}
        if (entry.get('state')!='error' or entry.get('action')!='update' or entry.get('attempt')!=i
                or entry.get('active')!=manifest['head'] or seen.get('date')!=today
                or seen.get('attempt')!=i or c.get('attempt')!=1 or c.get('full') is not False
                or c.get('changed') is not False or c.get('event') not in ('workflow_dispatch','schedule')
                or i>1 and c['event']!='workflow_dispatch'):
            return
        start=dailylog.canonical_time(seen['started'])
        stop=dailylog.canonical_time(seen['at'])
        require(start<=stop<=clock and dailylog.at_day(seen['started'])==today
                and (previous is None or start-previous>=GAP),'Сверьте интервалы повторных проверок')
        previous=stop
    if clock-previous<GAP:return
    rid=cloud['run']
    require(type(rid) is int and 0<rid<10**19,'Нет номера предыдущей проверки')
    return f'retry-{rid}-{n+1}'


def scheduled(workflow,page,journal,log,manifest,clock):
    from .daily_guard import history
    runs,dates=history(workflow,page,clock)
    if not runs or any(x['status']!='completed' for x in runs):return
    latest=runs[0]
    if latest['conclusion']!='failure' or latest['run_attempt']!=1 or not journal:return
    if not 4<=clock.astimezone(UTC).hour<15:return
    last=journal[-1].get('cloud',{})
    if (last.get('run')!=latest['id'] or last.get('event')!=latest['event']
            or last.get('revision')!=latest['head_sha']):return
    marker=pending(journal,log,manifest,clock)
    if not marker:return
    # A manual rerun, cancel or rollback between any two attempts supersedes the series.
    n=int(marker[-1])-1
    if len(runs)<n:return
    for github,row in zip(runs[:n],reversed(journal[-n:])):
        c=row['cloud']
        if (github['id']!=c['run'] or github['run_attempt']!=1 or github['event']!=c['event']
                or github['head_sha']!=c['revision'] or github['conclusion']!='failure'
                or dates[github['id']].astimezone(MSK).date()!=clock.astimezone(MSK).date()):
            return
    return marker


def attempt(home,reference,event,clock):
    if not reference:return 1
    match=REFERENCE.fullmatch(reference)
    require(event=='workflow_dispatch' and match and 4<=clock.astimezone(UTC).hour<16,
            'Для обычного обновления оставьте поле номера пустым.')
    path=Path(home)
    prior=pending(read(path/'joblog.json'),read(path/'health.json'),read(path/'public/manifest.json'),clock)
    require(prior==reference,'Предыдущая проверка или редакция изменилась. Повтор не начат.')
    return int(match.group(2))
