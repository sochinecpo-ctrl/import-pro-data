"""One cloud run. Evaluate every independent family even on partial outage.
Only a complete production run can create a financial release candidate.
"""
from __future__ import annotations
from .core import *
from . import dailylog as status,supplement as sx,sources,register
from .collect import Collector
from .fetch import Download, HostPause
from .pipeline import stage_candidate
from .standby import PRIMARY
from time import monotonic as tick

class SourceHold(Refuse):
    """Time since the last failed connection can include other checks, never another release."""
    def __init__(self, steps, elapsed, *, nsi_outage=False, finished=None):
        failed=[k for k in steps if steps[k]['state']=='error']
        super().__init__('Пропуск источников · '+', '.join(failed))
        self.end=None
        self.completed=None
        # A mixed outage always requires another complete scan. Auxiliary
        # comparisons may use the wait ONLY after the whole scan is over.
        # An incomplete plan, absent stamp or non-network error does not qualify.
        if (failed and set(steps)==set(status.STEPS) and
            type(finished) in (float,int) and 0 <= finished < float('inf') and
            all(steps[k]['reason']=='network' and type(elapsed.get(k)) in (float,int)
                and 0 <= elapsed[k] <= finished for k in failed)):
            self.completed=finished
        early=(*PRIMARY,'practice') if nsi_outage is True else PRIMARY
        if failed and set(steps)==set(status.STEPS) and all(
                k in early and steps[k]['reason']=='network' and steps[k]['seen']==0 and
                type(elapsed.get(k))in (float,int) and 0<=elapsed[k]<float('inf')for k in failed):
            self.end=max(elapsed[k]for k in failed)


def check_dates(events,when):
    require(events and all(x.get('status') in (200,304) and not x.get('error')
            and status.at_day(x['checkedAt'])==when and status.at_day(x['receivedAt'])<=when for x in events),
            'Источники проверены не за один день или есть пропуски')
def country_documents(job,items):
    # At most one request to a known offline host per document group, before
    # the parallel batch. A failed preflight holds all results in this group.
    anchors=[d for d in job.docs.values() if d.get('verification')=='file'and
             (d.get('evidence')or'').startswith('https://publication.pravo.gov.ru/')]
    require(len(anchors)>=34,'Недостаточно проверяемых актов')
    job.client.get(anchors[0]['evidence'])
    job.domestic_files(items)
    return job.stats['domestic']['documents']
def inspect_steps(job,when):
    """Output counts have fixed units defined in the program, not raw request counts."""
    client=job.client;items={};day=when
    def registry():
        job.independent_table_failed=True
        job.portal_page=client.get(sources.URLS['protect'])
        require(job.portal_page.read(),'Нет оглавления реестра')
        if type(client)is Download:client.reserve(sources.URLS['protect'],380)
        table=register.capture()
        a=register.check(table,job.db,job.known)
        if a['mismatches']:job.alert('registry','Изменены строки реестра','Проверьте сроки и основания',['registry'])
        job.portal_snapshot=table;job.independent_table_failed=False
        return table['total'],None
    def laws(which):
        from .opening import publications
        batch=publications(client,day,which)
        items[which]=batch
        job.domestic_titles({which:batch})
        return len(batch),None
    def monthly():
        d=sx.monthly(client,day,job.alert)
        return len(d['months']),d
    def practice(network=client):
        # This catalogue is explicitly mapped to the original ETT edition. It
        # must not silently shift when a different release is selected.
        anchor=read(ROOT/'data/embedded.json.gz')['items']
        d=sx.practice(network,day,anchor)
        return sx.attach(network,day,d)['records'],d
    def quota():
        info=sx.quotas(client,day,job.alert)
        return sum(len(x)for x in info['years'].values()),info
    def exchange():
        job.fx()
        rate=job.db['fx']
        require(rate['date']==day and all(0<number(rate[c])<=100000 for c in sources.CURRENCY),'Несогласованный курс')
        if any(abs(number(rate[c])/number(job.prior['fx'][c])-1)>decimal.Decimal('.20') for c in sources.CURRENCY):
            job.alert('daily-fx','Резкое изменение курса. Сверьте данные ЦБ.','Проверьте номинал валюты.')
        payload={'version':1,'row':rate,'source':sources.daily_url(day)}
        if getattr(job,'fx_calendar',None):payload['calendar']=job.fx_calendar
        return len(sources.CURRENCY),payload
    def cards(network=client):
        data=sx.read_cards(network,day,read(ROOT/'data/embedded.json.gz'))
        return data['acts'],data
    def existing(attr,field,col):
        def read_stat():
            getattr(job,attr)()
            part=job.stats[field]
            return part[col]if col else len([part]),None
        return read_stat
    return dict(tariff=existing('tariff','tariff','codes'),register=registry,trade=existing('trade','defense','index'),
           preferences=existing('preferences','agreements','files'),seasons=existing('seasons','sugar',None),monthly=monthly,
           classification=existing('classification','fts','cases'),restrictions=existing('restrictions','restrictions','files'),
           quota=quota,fx=exchange,tax=lambda:laws('tax'),gov=lambda:laws('gov'),
           documents=lambda:(country_documents(job,items),None),practice=practice,acts=cards)
def process(j,job,steps,*,elapsed=None,early_nsi=False,independent=None,acts=None,opening=None):
    require(tuple(steps)==status.STEPS,'Нарушена полнота плана проверки')
    results={}
    phases={}
    # On the runner, start with four independent domestic entry points. Keep
    # tax and government ahead of documents. No earlier report can skip the other eleven.
    # The aggregate registry has independent public URLs. An initial timeout can
    # start its one-hour clock while the remaining sections finish. Unlike a
    # domestic-only timeout it still requires a fresh full scan on every retry.
    first=(*PRIMARY,'practice') if early_nsi else PRIMARY
    sequence=(*first,*(k for k in status.STEPS if k not in first)) if elapsed is not None else status.STEPS
    require(acts is None or independent is not None,'Нет основного чтения ЕАЭС')
    if independent is not None:
        # Preserve the four separate RF attempts. Read the four bank queries
        # before the large files. The two heaviest document scans go last,
        # so one slow archive cannot consume the smaller sources' window.
        require(elapsed is not None and early_nsi, 'Не задано время начала проверки')
        sequence=(*PRIMARY,'fx','tariff','register','preferences','seasons','monthly',
                  'restrictions','quota','trade','acts','practice')
    if opening is not None:
        require(independent is not None and acts is not None and opening.job is job,
                'Проверки относятся к разным обходам')
        # Four Russian reads already started. Do useful work while they are
        # in flight. Preserve the dependency between title lists and PDFs.
        sequence=('fx','tariff',*PRIMARY,*(k for k in sequence if k not in (*PRIMARY,'fx','tariff')))
        print('Параллельно проверяем ФТС, три раздела правового портала, Банк России и реестры ЕАЭС.',flush=True)
    require(set(sequence)==set(steps) and len(set(sequence))==len(sequence)==len(steps),'Нарушен порядок разделов')
    for index,k in enumerate(sequence,1):
        # Give the independent catalogue the full tariff download interval.
        # The primary RF and bank requests retain their original priority.
        if independent is not None and k==('fx' if opening is not None else 'tariff'):
            if not getattr(job.client,'custom',True):
                print('Практика классификации ЕАЭС · начинаем отдельное чтение. '
                      'Результат проверим после остальных источников.',flush=True)
            independent.start(steps['practice'])
            if acts is not None:
                acts.start(steps['acts'])
                print('Карточки решений ЕЭК · начали чтение параллельно с тарифом.',flush=True)
        if not getattr(job.client,'custom',True):
            start=dt.datetime.now(MSK).strftime('%H:%M:%S МСК')
            print(f'{start} · {index} из {len(sequence)} · {status.TITLES[k]}',flush=True)
        fn=steps[k]
        client=job.client;pos=len(client.events)
        before=set(job.issues)
        try:
            if k in PRIMARY and opening is not None:
                n,data=opening.consume(k)
            elif k=='acts' and acts is not None:
                n,data=acts.consume()
            elif k=='practice' and independent is not None:
                (n,data),job.nsi_clock=independent.consume()
            elif k=='practice' and type(client)is Download and not client.custom:
                from . import registry_time,observer
                (n,data),job.nsi_clock=registry_time.around(fn,j.body['day'],observer._get)
            else:
                n,data=fn()
            events=client.events[pos:]
            check_dates(events,j.body['day'])
            flag=bool(set(job.issues)-before)
            if k=='trade' and not getattr(client,'custom',True):
                job.trade_alerts=sorted(set(job.issues)-before)
            j.record(k,'review' if flag else 'ok',events,n,'change'if flag else '',data)
        except Exception as exc:
            if k in j.body['steps']:raise
            events=client.events[pos:]
            why=status.reason(events,exc)
            j.record(k,'error',events,why=why)
            if not getattr(client,'custom',True):
                from .service_health import failed_section, network_phase
                failed_section(events,exc,why)
                if why=='network':
                    phases[k]=network_phase(events,isinstance(exc,HostPause))
            if elapsed is not None:
                elapsed[k]=tick()
                if opening is not None and k in PRIMARY:
                    elapsed[k]=opening.failed_at(k,events,elapsed[k])
                if (k=='practice' and independent is not None and
                    type(independent.finished)in(float,int) and 0<=independent.finished<=elapsed[k]):
                    elapsed[k]=independent.finished
            if k=='practice' and early_nsi:
                from .availability import unreachable
                job.nsi_outage=unreachable(events,j.body['day'])
            results[k]={'type':type(exc).__name__,'note':str(exc)[:280]}
            if isinstance(exc,HostPause) and not getattr(client,'custom',True):
                print('Чтение остановлено после нескольких отказов одного узла. '
                      'Новая проверка нужна для всего раздела.',flush=True)
        if not getattr(client,'custom',True):
            v=j.body['steps'][k]
            line=' · '.join([k,v['state'],str(v['seen']),str(v['count'])])
            if v['reason']:line+=' · '+v['reason']
            print(line,flush=True)
            if v['state']=='error':
                from .availability import note
                summary=note(events)
                if summary:print(summary,flush=True)
            if k=='tariff' and (proof:=job.stats.get(k,{}).get('noteText')):
                print(f"Примечания ЕТТ · {proof['notes']} · сроков {proof['periods']} · "
                      f"начало по решениям {proof['decision']} · даты словами {proof['written']} · "
                      f"без даты окончания {proof['openCodes']}",flush=True)
            if k=='tariff' and v['state']=='review' and job.stats.get(k):
                print(f"В источнике {job.stats[k]['codes']} кодов. Изменения ожидают сверки, ставки не заменены.",flush=True)
    if not getattr(job.client,'custom',True):
        from .service_health import report_attempt
        report_attempt(j.body['steps'],phases)
    return results

def execute(store,when,client,attempt):
    """Only invoked by the cloud loader. Never use a fixture or replay transport here."""
    require(not store.test and type(client)is Download and not client.custom,'Выпуск требует проверяемые сетевые данные')
    require(when==today(),'Для расчёта на другую дату выберите редакцию из истории')
    prev=store.current()
    prior=store.active()
    require(digest(prior)==prev['head'],'Изменена предыдущая версия')
    job=Collector(client,prior,when)
    j=status.Journal(store.home,when,prev['head'],attempt)
    elapsed={}
    from .side_reference import RegistryRead, CardRead
    from .opening import Opening
    with Opening(job) as opening, RegistryRead(client,when) as other, CardRead(client) as cards:
        failures=process(j,job,inspect_steps(job,when),elapsed=elapsed,early_nsi=True,
                         independent=other,acts=cards,opening=opening)
    key=None
    hold=None
    try:
        # Keep audit results for the healthy sections, but never stage or publish an
        # incomplete financial release. Only the current accepted manifest is exported.
        if j.faults:
            hold=SourceHold(j.body['steps'],elapsed,nsi_outage=getattr(job,'nsi_outage',False),finished=tick())
            raise hold
        result=job.finish()
        check_dates(client.events,when)
        require(when==today()and store.current()==prev,'Пока шла загрузка, изменился день или редакция')
        require(result['sourceIndex']['alerts'] or all(v['state']=='ok'for v in j.body['steps'].values()),
                'Есть непроверенные изменения или пустые источники')
        key=stage_candidate(store.home,result,prior,channel='open-data',proofs=client.events).name
        return key
    finally:
        # Store only a whitelisted report beside the feed. Keep details in the
        # isolated operator's excluded diagnostics. No documents from invoices.
        state='error' if key is None else 'review'
        log=j.seal(state,prev['head'])
        if not getattr(client,'custom',True):
            from . import ettcheck,advisories,registry_time
            registry_time.remember(store.home,log,getattr(job,'nsi_clock',None),breakdown=True)
            advisories.remember(store.home,job,log)
            ettcheck.remember(store.home,job,log,j.events['tariff'])
            from . import printed
            printed.capture(store.home,job,log,j.events['tariff'])
            # This comparison runs only after the original report is sealed.
            # Its inputs are never returned to Collector, Download or stage_candidate.
            if j.faults:
                from . import portal
                from .daily import retry_interval
                # Longer PDF comparisons remain restricted to the original
                # early outage window. Mixed failures never add reading time.
                pause=retry_interval(hold) if hold is not None and hold.end is not None else 0
                portal.capture(store.home,log,client.events,dual=True,
                               spare=portal.archive_budget(attempt,pause)-720)
        put(store.home/'runs'/('sources-'+digest(log)+'.json.gz'),
            {'progress':log,'failures':failures,'issues':job.issues,'evidence':j.events},private=True)
