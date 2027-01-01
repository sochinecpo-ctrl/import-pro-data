"""Small public, read-only receipt derived only from the release manifest.
Dates refer to the checked day in Moscow, never to page build time.
No tariff amount, customer input, unpublished proposal or approval authority.
"""
from __future__ import annotations
from pathlib import Path
import sys

from .core import Refuse, day, decode, raw, require, sha, shift, today
from . import dailylog as dl, sitebadge, code_holds

FILE = 'status.json'
FORMAT = 'importpro-source-status/1'
BAD = 'Сведения о разделах не соответствуют журналу выпуска'
# A grouping for display, not a second financial eligibility policy.
BLOCKS = (
    ('tariff','Тариф и примечания',('tariff',)),
    ('conditions','Льготы, сезоны, сахар и квоты',('preferences','seasons','monthly','quota')),
    ('measures','Защита рынка',('register','trade')),
    ('restrictions','Ограничения',('restrictions',)),
    ('rates','Курсы Банка России',('fx',)),
    ('russia','Законодательство и платежи РФ',('tax','gov','documents')),
    ('classification','Справки по классификации',('classification','practice')),
    ('decisions','Решения ЕЭК',('acts',)),
)


# A missing classification source never marks a monetary source unverified.
# A specific conflict about classification must still block the product.
REFERENCE=('classification','practice')
RUSSIAN=('tax','gov','documents')
DUTY=('tariff','register','trade','preferences','seasons','monthly','quota','fx','acts')
COVERAGE={
    'duty':DUTY,
    'vat':DUTY+RUSSIAN,
    'excise':('tariff','fx','acts')+RUSSIAN,
    'fee':('tariff','fx','acts')+RUSSIAN,
    'shipment':DUTY+RUSSIAN+('restrictions',),
}

def role(key):
    return ('reference' if key in REFERENCE else 'domestic-payments' if key in RUSSIAN
            else 'clearance' if key=='restrictions' else 'assessment')

def groups(sections,stamp):
    rows=[]
    used=[]
    for key,label,keys in BLOCKS:
        used.extend(keys)
        pending=[k for k in keys if not sections[k]['confirmedFor']]
        rows.append(dict(id=key,name=label,sources=list(keys),pending=pending,
                         confirmedFor=None if pending else stamp))
    require(sorted(used)==sorted(dl.STEPS),BAD)
    return rows

def coverage(sections,stamp):
    """A list of evidence gaps only. No branch returns a monetary permit."""
    output={}
    require(sorted(COVERAGE['shipment']+REFERENCE)==sorted(dl.STEPS),BAD)
    for field,keys in COVERAGE.items():
        pending=[k for k in keys if sections[k]['confirmedFor']!=stamp or not stamp]
        output[field]=dict(required=list(keys),pending=pending,
                           checkedFor=None if pending else stamp)
    return output

def source(key, log):
    row=log['steps'][key] if log else None
    layer=log['layers'].get(dl.LAYERS.get(key)) if log else None
    current=bool(row and row['state']=='ok' and row['last'] and
                 dl.at_day(row['last'])==dl.at_day(row['checked'])==log['day'])
    view=dict(id=key,name=dl.TITLES[key],role=role(key),state=row['state'] if row else 'missing',
              reason=row['reason'] if row else 'missing',
              checkedAt=row['checked'] if row else None,
              lastSuccessAt=row['last'] if row else None,
              confirmedFor=log['day'] if current else None,
              evidenceSha256=row['evidence'] if row else None)
    if layer:
        # Keep the date of a retained reference, even when another source
        # succeeded today. No data from a failed attempt is copied here.
        view['reference']=dict(day=layer['asOf'],sha256=layer['sha256'],
                               path='data/'+layer['path'],archived=not current)
    return view


def build(who, manifest):
    badge=sitebadge.payload(who,manifest,None)
    edition=decode(manifest)
    log=edition.get('sync')
    stamp=badge['day']
    sections={k:source(k,log) for k in dl.STEPS}
    pending=[k for k,r in sections.items() if not r['confirmedFor']]
    complete=bool(log and not pending and stamp==badge['date'] and
                  log['status'] in ('published','unchanged'))
    # Never represent a replay, re-deployment or an old edition as today's
    # calculation. Clients must compare confirmedFor with their own date.
    output=dict(format=FORMAT,usage='reference-only',timeZone='Europe/Moscow',
                publication=badge['source'],manifestSha256=sha(manifest),
                edition=dict(date=badge['date'],id=badge['edition'],release=badge['release'],
                             alarmAfter=shift(badge['date'])+'T02:00:00+03:00'),
                check=dict(day=stamp,finishedAt=badge['at'],result=badge['outcome'],
                           pending=pending,confirmedFor=stamp if complete else None,
                           expiresAt=shift(stamp)+'T00:00:00+03:00' if stamp else None),
                blocks=groups(sections,stamp),sections=sections,
                coverage=coverage(sections,stamp),codeHolds=code_holds.holds_for(stamp),
                termCalendar=code_holds.period_watch.calendar(stamp),
                deadlines=code_holds.period_watch.dated_rules(stamp))
    if log:
        output['evidence']=dict(path='data/'+log['trace']['path'],
                                sha256=log['trace']['sha256'])
    return raw(output)


def verify(data, html, manifest, expected=None):
    if sitebadge.OPEN not in html:
        require(data is None and expected is None,BAD)
        return
    origin=decode(html.split(sitebadge.OPEN,1)[1].split(sitebadge.LOAD,1)[0])['source']
    if expected is not None:
        require(sitebadge.origin(expected)==origin,BAD)
    require(type(data) is bytes and len(data)<65536 and data==build(origin,manifest),BAD)


def local(root, html, expected=None):
    path=Path(root)/FILE
    require(not path.is_symlink() and
            (not path.exists() or path.is_file() and path.stat().st_size<65536),BAD)
    verify(path.read_bytes() if path.exists() else None,html,
           (Path(root)/'data/manifest.json').read_bytes() if sitebadge.OPEN in html else None,expected)


def report_for(data, asof):
    item=decode(data)
    require(item['format']==FORMAT and item['usage']=='reference-only',BAD)
    check=item['check']
    match=check['day']==day(asof)
    if not match:
        return dict(asOf=asof,verified=False,confirmedFor=check['confirmedFor'],
                    reason='Для выбранной даты нет проверки',sections=[])
    complete=bool(check['confirmedFor']==asof==item['edition']['date'] and not check['pending'])
    return dict(asOf=asof,verified=complete,confirmedFor=check['confirmedFor'],
                reason='Сверка разделов завершена' if complete else 'Расчётная редакция не подтверждена',
                sections=[item['sections'][k] for k in check['pending']])


def main(args):
    if len(args) not in (2,3) or args[0]!='--site':
        raise Refuse('Используйте --site <каталог опубликованного сайта> [ГГГГ-ММ-ДД]')
    from .distribute import seal_files
    root=Path(args[1])
    seal_files(root,verify=True)
    html=(root/'index.html').read_bytes()
    # Verify one immutable byte string, then use that same copy.
    data=(root/FILE).read_bytes()
    verify(data,html,(root/'data/manifest.json').read_bytes())
    result=report_for(data,args[2] if len(args)==3 else today())
    print(raw(result).decode())
    return 0 if result['verified'] else 2


if __name__=='__main__':
    try:
        raise SystemExit(main(sys.argv[1:]))
    except (ValueError,KeyError,IndexError,TypeError,OSError):
        print(BAD,file=sys.stderr)
        raise SystemExit(1)
