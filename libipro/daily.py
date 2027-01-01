"""One job only. External trigger not installed here. Retry failed retrieval only; do not retry an activation."""
from __future__ import annotations
from .core import *
from .release import Store
from .pipeline import prepare,inputs
from .notices import Messenger
import time,sys,argparse,traceback
GAP=3600
def retry_interval(exc,*,clock=time.monotonic):
    """Wait an hour from a verified last failure or the end of a full network scan."""
    from .sweep import SourceHold
    from math import ceil
    if not isinstance(exc,SourceHold):return GAP
    stamp=exc.end if exc.end is not None else exc.completed
    if stamp is None:return GAP
    spent=clock()-stamp
    if not 0<=spent<float('inf'):return GAP
    return max(0,ceil(GAP-spent))

def wait_for_retry(seconds,attempt,total,*,sleeper=time.sleep,clock=now):
    """Progress only. The UTC display does not control the interval or release."""
    require(all(type(n)is int for n in (seconds,attempt,total)) and
            0<=seconds<=GAP and 2<=attempt<=total<=4,'Недопустимые параметры повтора')
    def local(z):
        return z.astimezone(MSK).strftime('%d.%m.%Y %H:%M:%S МСК')
    counter=f'попытку {attempt} из {total}'
    remaining=seconds
    while remaining>0:
        stamp=dt.datetime.fromisoformat(clock())
        target=stamp+dt.timedelta(seconds=remaining)
        print(f'{local(stamp)} · Ждём {counter}. До повтора {remaining//60} мин {remaining%60} с. '
              f'Ориентир — {local(target)}. Расчётная база сохранена.',flush=True)
        part=min(600,remaining)
        sleeper(part)
        remaining-=part
    print(f'{local(dt.datetime.fromisoformat(clock()))} · Начинаем {counter}.',flush=True)

def collect(st,when,attempt=1):
    from .sweep import execute
    client=inputs(st.home,live=True).one_run()
    # A bounded request time leaves room for three hourly retries on the hosted runner.
    client.retries=1
    client.timeout=20
    from .publisher import for_scan
    try:
        with for_scan(client):
            return execute(st,when,client,attempt)
    except Exception as e:
        put(st.home/'errors'/(now().replace(':','-')+'.json'),{'timestamp':now(),'error':str(e)[:230],'events':client.events},private=True)
        raise
def tell(st,bot,row,prefix=''):
    # Do not let a notification outage replay the publication.
    try:out=bot.send(row,prefix)
    except Exception:out='ошибка уведомления'
    record=st.event(dict(state='notice',subject=row['state'],id=row.get('id'),status=out))
    return {**row,'telegram':record['status']}
def answer(st,bot,review,seconds,sleeper=time.sleep):
    require(review['state']=='review','Согласование недоступно')
    if not bot.can_approve:return review
    off=0
    for i in range(1+seconds//15):
        if i:sleeper(15)
        try:op,off=bot.read(review,off)
        except Exception:
            st.event(dict(state='notice',subject='review',status='ответ не получен'))
            return review
        if not op:continue
        if op=='no':
            put(st.repo/'declined'/(review['request']+'.json'),{'request':review['request']},immutable=True)
            out=st.event({**review,'state':'blocked','failures':['Выпуск отклонён проверяющим']})
        else:out=st.publish(review['key'],approved=review['request'],by='telegram-reviewer')
        return tell(st,bot,out)
    return review
def job(st,*,bot=None,when=None,retries=3,wait=0,task=None,sleeper=None,probes=None,references=None,source_ordinal=0):
    require(type(source_ordinal) is int and (source_ordinal==0 or
            1<=source_ordinal<=4 and not st.test and retries==0 and task is None),
            'За один запуск GitHub выполняется один полный обход')
    require(0<=retries<=3 and 0<=wait<=1800,'Недопустимый интервал')
    bot=bot or Messenger()
    require(st.test==(task is not None),'Производственный запуск требует настоящего источника')
    task=task or collect
    when=day(when or today())
    if not st.test:require(when==today(),'За прошлый день используйте архив')
    if not st.current():st.initialize()
    previous=st.current()
    began=now()
    st.event({'state':'started','date':when,'parent':previous['head']})
    if not st.test:
        print(f'Проверка за {when} · попытка {source_ordinal or 1} из {4 if source_ordinal else retries+1}. Обход всех разделов.',flush=True)
    for i in range(retries+1):
        try:
            if i and not st.test and probes is not None:
                from .observer import later
                if later(st.home,began,when,i+1,probes,st.active()['documents']):
                    raise Refuse('Обязательные источники РФ по-прежнему не отвечают. Редакция сохранена.')
            # Publication is deliberately outside this retry loop.
            candidate=task(st,when)if st.test else task(st,when,attempt=source_ordinal or i+1)
            d=st.examine(candidate)[0]
            require(d['date']==when,'Источник не соответствует расчётному дню')
            require(st.current()==previous,'За время загрузки уже сменилась редакция')
            break
        except Exception as exc:
            pause=GAP if st.test else retry_interval(exc)
            err=st.event({'state':'error','date':when,'attempt':source_ordinal or i+1,'remaining':retries-i,
                    'retryIn':pause if i<retries else None,'parent':previous['head'],'failures':[str(exc)[:188]]})
            if i==0 or i==retries:err=tell(st,bot,err,'Попытка '+str(source_ordinal or i+1)+' из '+str(4 if source_ordinal else retries+1)+'.\n')
            if i==retries:
                if not st.test:
                    from . import dailylog
                    log=dailylog.last_report(st.home)
                    if log and log['day']==when:dailylog.reflect(st.home,previous['head'],'error')
                return err
            if not st.test and sleeper is None:
                if probes is not None:
                    from . import bulletin_watch
                    pause=bulletin_watch.use_pause(st.home,began,when,i+1,pause)
                    if references is not None and i+1==retries:
                        pause=references.during(when,pause)
                wait_for_retry(pause,i+2,retries+1)
            else:
                (sleeper if sleeper is not None else time.sleep)(pause)
    try:
        d=st.publish(candidate)
    except Exception as exc:
        if not st.test:
            from . import dailylog
            journal=dailylog.last_report(st.home)
            if journal and journal['day']==when:dailylog.reflect(st.home,st.current()['head'],'invalid')
        return tell(st,bot,st.event({'state':'invalid','date':when,'failures':[str(exc)[:180]]}))
    d=tell(st,bot,d)
    out=answer(st,bot,d,wait,sleeper or time.sleep)if d['state']=='review'and wait else d
    if not st.test:
        from . import dailylog
        dailylog.reflect(st.home,st.current()['head'],out['state'])
    return out
def review_pending(st,bot,ref):
    require(re.fullmatch('[a-f0-9]{24,64}',ref),'Код подтверждения')
    f=one((st.repo/'pending').glob(ref+'*.json'),'Нет единственного кандидата')
    d=read(f)
    require(st.examine(d['key'])[0]==d,'Требуется повторный запуск')
    return answer(st,bot,d,0)
def cli():
    p=argparse.ArgumentParser(description='Однократная сверка Импорт PRO')
    p.add_argument('--store',type=P,default=P('var'))
    p.add_argument('--date',type=day);p.add_argument('--retries',type=int,default=3)
    p.add_argument('--wait-review',type=int,default=0,help='Секунды ожидания решения, 0…1800')
    p.add_argument('--read-review',metavar='ЗАПРОС',help='Проверить ответ в Telegram для текущей редакции')
    args=p.parse_args()
    st=Store(args.store);bot=Messenger()
    try:
        d=review_pending(st,bot,args.read_review)if args.read_review else job(st,when=args.date,bot=bot,retries=args.retries,wait=args.wait_review)
        print(text({k:v for k,v in d.items()if k in ('date','id','state','changes','request','release','key','telegram','tags','failures')}))
        return 0 if d['state']in ('published','unchanged')else 3 if d['state']in ('blocked','review')else 2
    except Exception as exc:
        print('Не удалось завершить сверку. '+str(exc)[:200],file=sys.stderr)
        return 2
if __name__=='__main__':sys.exit(cli())

