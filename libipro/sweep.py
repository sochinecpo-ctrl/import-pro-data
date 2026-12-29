"""One cloud run. Evaluate every independent family even on partial outage.
Only a complete production run can create a financial release candidate.
"""
from __future__ import annotations
from .core import *
from . import dailylog as status,supplement as sx,sources,register
from .collect import Collector
from .fetch import Download
from .pipeline import stage_candidate
from .standby import PRIMARY
from time import monotonic as tick

class SourceHold(Refuse):
    """Time since the last failed connection can include other checks, never another release."""
    def __init__(self, steps, elapsed, *, nsi_outage=False):
        failed=[k for k in steps if steps[k]['state']=='error']
        super().__init__('Пропуск источников · '+', '.join(failed))
        self.end=None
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
        g,t=sources.national_window(day)
        batch=sources.steady_publications(client,t if which=='tax'else g,day,which)
        require(batch,'Не получен раздел опубликованных документов')
        items[which]=batch
        job.domestic_titles({which:batch})
        return len(batch),None
    def monthly():
        d=sx.monthly(client,day,job.alert)
        return len(d['months']),d
    def practice():
        # This catalogue is explicitly mapped to the original ETT edition. It
        # must not silently shift when a different release is selected.
        anchor=read(ROOT/'data/embedded.json.gz')['items']
        d=sx.practice(client,day,anchor)
        return sx.attach(client,day,d)['records'],d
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
    def cards():
        data=sx.read_cards(client,day,read(ROOT/'data/embedded.json.gz'))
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
def process(j,job,steps,*,elapsed=None,early_nsi=False):
    require(tuple(steps)==status.STEPS,'Нарушена полнота плана проверки')
    results={}
    # On the runner, start with four independent domestic entry points. Keep
    # tax and government ahead of documents. No earlier report can skip the other eleven.
    # The aggregate registry has independent public URLs. An initial timeout can
    # start its one-hour clock while the remaining sections finish. Unlike a
    # domestic-only timeout it still requires a fresh full scan on every retry.
    first=(*PRIMARY,'practice') if early_nsi else PRIMARY
    sequence=(*first,*(k for k in status.STEPS if k not in first)) if elapsed is not None else status.STEPS
    require(len(set(sequence))==len(sequence)==len(steps),'Нарушен порядок разделов')
    for index,k in enumerate(sequence,1):
        if not getattr(job.client,'custom',True):
            start=dt.datetime.now(MSK).strftime('%H:%M:%S МСК')
            print(f'{start} · {index} из {len(sequence)} · {status.TITLES[k]}',flush=True)
        fn=steps[k]
        client=job.client;pos=len(client.events)
        before=set(job.issues)
        try:
            if k=='practice' and type(client)is Download and not client.custom:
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
            j.record(k,'error',events,why=status.reason(events,exc))
            if elapsed is not None:elapsed[k]=tick()
            if k=='practice' and early_nsi:
                from .availability import unreachable
                job.nsi_outage=unreachable(events,j.body['day'])
            results[k]={'type':type(exc).__name__,'note':str(exc)[:280]}
        if not getattr(client,'custom',True):
            v=j.body['steps'][k]
            line=' · '.join([k,v['state'],str(v['seen']),str(v['count'])])
            if v['reason']:line+=' · '+v['reason']
            print(line,flush=True)
            if v['state']=='error':
                from .availability import note
                summary=note(events)
                if summary:print(summary,flush=True)
            if k=='tariff' and v['state']=='review' and job.stats.get(k):
                print(f"В источнике {job.stats[k]['codes']} кодов. Изменения ожидают сверки, ставки не заменены.",flush=True)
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
    failures=process(j,job,inspect_steps(job,when),elapsed=elapsed,early_nsi=True)
    key=None
    hold=None
    try:
        # Keep audit results for the healthy sections, but never stage or publish an
        # incomplete financial release. Only the current accepted manifest is exported.
        if j.faults:
            hold=SourceHold(j.body['steps'],elapsed,nsi_outage=getattr(job,'nsi_outage',False))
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
                # Only an observed domestic network interruption has a known
                # wait. Delivery, review and all later attempts keep their limits.
                pause=retry_interval(hold) if hold is not None and hold.end is not None else 0
                portal.capture(store.home,log,client.events,
                               spare=portal.archive_budget(attempt,pause)-720)
        put(store.home/'runs'/('sources-'+digest(log)+'.json.gz'),
            {'progress':log,'failures':failures,'issues':job.issues,'evidence':j.events},private=True)
