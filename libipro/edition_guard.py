"""Check the published calculation edition *after* deployment. No approval or writes.
Only standard-library modules are available on the independent Actions job.
"""
from __future__ import annotations
import datetime as dt
import os
import sys
from . import dailylog, source_status
from .core import MSK, day, decode, require, sha, ru
from .daily_guard import public, number, TRIGGER, LIMIT


def elapsed(edition, now):
    """The authoritative value is a civil date. Use its Moscow midnight.
    Packaging, rollback, retrieval and any later status checks cannot renew it.
    """
    require(now.tzinfo is not None and now.utcoffset() is not None, 'Нет часового пояса')
    start=dt.datetime.combine(dt.date.fromisoformat(day(edition)),dt.time(),MSK)
    require(now>=start,'Дата базы ещё не наступила')
    return now-start


def assess(status, now):
    edition=status['edition']['date']
    age=elapsed(edition,now)
    current=now.astimezone(MSK).date().isoformat()
    label='Расчётная база от '+ru(edition)+'. '
    if age>LIMIT:
        hours=int(age.total_seconds()//3600)
        return False, label+f'Прошло больше 26 часов с начала расчётной даты по Москве ({hours} ч). Откройте журнал источников и проверьте выпуск.'
    if edition!=current:
        return False, label+'На '+ru(current)+' новой расчётной редакции нет. Откройте журнал источников.'
    check=status['check']
    if not (check['day']==check['confirmedFor']==current and not check['pending']
            and check['result'] in ('published','unchanged') and check['finishedAt']
            and dailylog.canonical_time(check['finishedAt'])<=now):
        return False,label+'Сверка за расчётную дату не завершена. Откройте журнал источников.'
    return True,label+'Дата редакции и проверка на сайте совпадают с сегодняшним днём по Москве.'


def inspect(get, expected, run, attempt, event, operation):
    """Check ordinary URLs bound to the exact deployed files and this job."""
    require(dailylog.HEX.fullmatch(expected) and number(run) and number(attempt) and event in TRIGGER,
            'Не определён выпуск')
    table=get('SHA256SUMS.txt')
    require(sha(table)==expected,'Сайт отдал другую редакцию')
    def bound(path):
        value=get(path)
        matches=[row for row in table.decode('utf8').splitlines() if row.endswith('  '+path)]
        require(matches==[sha(value)+'  '+path],'Не совпала контрольная сумма публикации')
        return value
    manifest=bound('data/manifest.json')
    payload=bound(source_status.FILE)
    status=decode(payload)
    who=status['publication']
    require((who['run'],who['attempt'],who['event'],who['operation'])==(run,attempt,event,operation)
            and payload==source_status.build(who,manifest) and get('SHA256SUMS.txt')==table,
            'Статус и манифест относятся к разным публикациям')
    return status


def main(env,get=public,clock=lambda:dt.datetime.now(dt.timezone.utc)):
    status=inspect(get,env['EXPECTED_SITE'],int(env['GITHUB_RUN_ID']),int(env['GITHUB_RUN_ATTEMPT']),
                   env['GITHUB_EVENT_NAME'],env['REQUEST'])
    ok,detail=assess(status,clock())
    print(('::notice::' if ok else '::error::')+detail,flush=True)
    with open(env['GITHUB_STEP_SUMMARY'],'a',encoding='utf-8') as f:
        f.write('## Актуальность расчётной базы\n\n'+detail+'\n')
    return 0 if ok else 1


if __name__=='__main__':
    try:
        raise SystemExit(main(os.environ))
    except (ValueError,OSError,KeyError,IndexError,TypeError,OverflowError,AttributeError):
        print('::error::Не удалось подтвердить расчётную базу на сайте. Сверьте файлы публикации и запуск GitHub.')
        raise SystemExit(1)
