"""Sanitized daily evidence. Health of a source never upgrades the legal state of a snapshot."""
from __future__ import annotations
from .core import *
import shutil
FORMAT='importpro-daily/2'
STEPS=('tariff','register','trade','preferences','seasons','monthly','classification',
       'restrictions','quota','fx','tax','gov','documents','practice','acts')
TITLES={'tariff':'Тариф и коды ТН ВЭД','register':'Реестр защитных мер','trade':'Решения о защите рынка',
       'preferences':'Соглашения и преференции','seasons':'Сезонные ставки','monthly':'Сведения по сахару',
       'classification':'Сборники решений ФТС','restrictions':'Нетарифные ограничения','quota':'Квоты',
       'fx':'Курсы Банка России','tax':'Изменения налогового законодательства','gov':'Акты Правительства РФ',
       'documents':'Документы по платежам','practice':'Практика классификации','acts':'Карточки решений ЕЭК'}
REASONS={'network':'нет ответа','format':'проверить формат','change':'сверить изменения',
              'clock':'проверить время','missing':'не хватает сведений','other':'проверить источник'}
LAYERS={'practice':'practice','fx':'exchange','quota':'quotas','monthly':'sugar','acts':'acts'}
RESULTS={'ok','review','error'}
OUTCOMES={'published','unchanged','error','invalid','blocked','review','rollback'}
HEX=re.compile(r'[a-f0-9]{64}')
def canonical_time(s):
    require(type(s)is str and re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\+00:00',s),'Укажите точное время проверки в UTC')
    return dt.datetime.fromisoformat(s)
def at_day(s):return canonical_time(s).astimezone(MSK).date().isoformat()
def resource_path(meta,name):
    require(set(meta)=={'kind','asOf','sha256','rawSha256','bytes','rawBytes','content','path'}
            and meta['kind']==name and (name in LAYERS.values()or name=='checks') and all(HEX.fullmatch(meta[k]) for k in ('sha256','rawSha256','content'))
            and day(meta['asOf'])and type(meta['bytes'])is int and 0<meta['bytes']<14_000_000 and type(meta['rawBytes'])is int and 0<meta['rawBytes']<=48_000_000,
            'Ссылка на вспомогательные данные не прошла проверку')
    path='supplements/'+name+'-'+meta['sha256']+'.json.gz'
    require(meta['path']==path,'Недопустимый путь к архиву')
    return path
def read_layer(root,meta,name):
    path=P(root)/resource_path(meta,name)
    require(path.is_file()and not path.is_symlink()and path.resolve().parent==P(root).resolve()/'supplements'and
            path.stat().st_size==meta['bytes']and checksum(path)==meta['sha256'],'Повреждён отдельный справочник')
    with gzip.open(path,'rb')as f:body=f.read(meta['rawBytes']+1)
    require(len(body)==meta['rawBytes']and sha(body)==meta['rawSha256'],'Повреждено содержимое справочника')
    return path.read_bytes()
def valid(log,head=None):
    require(type(log)is dict and set(log)=={'format','at','day','started','head','status','attempt','steps','layers','trace'}
            and log['format']==FORMAT and HEX.fullmatch(log['head'])and (head is None or head==log['head'])
            and log['status'] in OUTCOMES and type(log['attempt']) is int and 1<=log['attempt']<=4
            and day(log['day'])==at_day(log['started']) and canonical_time(log['at'])>=canonical_time(log['started']),
            'Не согласованы дата, статус или редакция журнала')
    require(type(log['steps']) is dict and set(log['steps'])==set(STEPS),'Неполный журнал')
    for key,v in log['steps'].items():
        require(set(v)=={'state','checked','last','seen','reused','reason','count','evidence'}
                and v['state']in RESULTS and v['reason'] in ('','network','format','change','clock','missing','other')
                and log['started']<=v['checked']<=log['at']and canonical_time(v['checked'])
                and (v['last'] is None or canonical_time(v['last'])<=canonical_time(v['checked']))
                and all(type(v[k]) is int and 0<=v[k]<=10_000_000 for k in ('seen','reused','count'))
                and v['reused']<=v['seen'] and HEX.fullmatch(v['evidence']),'Непроверенные поля журнала '+key)
        if v['state']=='ok':
            require(v['last']==v['checked']and not v['reason'] and at_day(v['last'])==log['day']and v['count']>0 and v['seen']>0,'Неверная отметка успеха '+key)
        else:
            require(v['reason']and v['count']==0,'Нет причины задержки')
    resource_path(log['trace'],'checks')
    require(log['trace']['asOf']==log['day'] and log['trace']['content']==log['trace']['rawSha256']
            and log['trace']['rawBytes']<=6_000_000,'Связь с квитанциями нарушена')
    require(type(log['layers']) is dict and set(log['layers'])<=set(LAYERS.values()),'Неизвестный источник')
    for k,name in LAYERS.items():
        info=log['layers'].get(name)
        if info:
            resource_path(info,name)
            require(info['asOf']<=log['day'] and log['steps'][k]['last']and info['asOf']==at_day(log['steps'][k]['last']),
                  'Справочник относится к другой дате')
        if log['steps'][k]['state']=='ok':require(info and info['asOf']==log['day'],'Нет принятого справочника')
    if log['status']in ('published','unchanged'):
        require(all(v['state']=='ok'for v in log['steps'].values())and at_day(log['at'])==log['day'],'Нельзя отмечать успех с пробелами')
    return log

def last_report(root):
    p=P(root)/'health.json'
    return valid(read(p)) if p.is_file()else None

def reason(events,exc):
    if any(v.get('error')for v in events)or isinstance(exc,(TimeoutError,OSError,ConnectionError)):return 'network'
    if isinstance(exc,(ValueError,TypeError,KeyError,AttributeError)):return 'format'
    return 'other'

class Journal:
    def __init__(self,home,when,head,attempt,previous=None):
        self.home=P(home);self.prior=previous if previous is not None else last_report(self.home)
        self.now=now()
        self.body={'format':FORMAT,'head':head,'day':day(when),'started':self.now,'at':self.now,'status':'error',
                   'steps':{},'attempt':attempt,'layers':(self.prior or {}).get('layers',{}).copy()}
        require(at_day(self.now)==when,'Начат другой расчётный день')
        self.faults={};self.files={};self.events={}
    def record(self,key,state,events,count=0,why='',value=None):
        require(key in STEPS and key not in self.body['steps'] and state in RESULTS,'Повтор шага')
        stamp=now();date=self.body['day']
        history=(self.prior or {}).get('steps',{}).get(key,{})
        last=history.get('last')
        evidence=[]
        for e in events:
            if e.get('error')or e.get('status')not in (200,304):continue
            u=official(e['url'])
            if at_day(e['checkedAt'])!=date or e['checkedAt']<self.now or e['checkedAt']>stamp or e.get('size',0)<=0 or not HEX.fullmatch(e.get('sha')or ''):
                state,why='error','clock'
                continue
            evidence.append([u,e['sha'],e['status'],e['checkedAt']])
        if state=='ok':
            if not evidence or not count:state,why='error','missing'
            elif at_day(stamp)!=date:state,why='error','clock'
        if state=='ok' and key in LAYERS:
            from .supplement import add_resource
            name=LAYERS[key]
            require(value and isinstance(value,dict),'Пустой справочник')
            meta,content=add_resource(value,date,name)
            resource_path(meta,name)
            put(self.home/meta['path'],content,immutable=True)
            self.body['layers'][name]=meta
        self.events[key]=sorted(evidence)
        self.body['steps'][key]={'state':state,'checked':stamp,'last':stamp if state=='ok'else last,
               'seen':len(evidence),'reused':sum(1 for r in evidence if r[2]==304),'count':count if state=='ok'else 0,
               'reason':why,'evidence':digest(self.events[key])}
        if state=='error':self.faults[key]=why
    def seal(self,state,head):
        from .supplement import add_resource
        self.body.update(at=now(),status=state,head=head)
        trace=dict(version=1,day=self.body['day'],sources=self.events)
        meta,content=add_resource(trace,self.body['day'],'checks')
        self.body['trace']=meta
        checked=valid(self.body,head)
        check_trace(trace,checked)
        put(self.home/meta['path'],content,immutable=True)
        # Keep a rolling series of compact reports only. No raw text, hashes of
        # paid API credentials, invoice fields, bot messages or upstream exceptions.
        b=self.home/'daily-index.json'
        old=read(b)if b.exists()else[]
        summary={k:checked[k]for k in ('at','day','started','status','attempt','head')}
        summary.update(errors=[k for k,x in checked['steps'].items()if x['state']=='error'],
                       alert=[k for k,x in checked['steps'].items()if x['state']=='review'])
        put(b,(old+[summary])[-240:])
        put(self.home/'health.json',checked)
        return checked
def reflect(home,head,state):
    """Align the journal with the current active pointer after publication/rollback."""
    old=last_report(home)
    if not old:return None
    if state=='published'and old['day']!=today():
        state='review'
    out=valid({**old,'status':state,'head':head,'at':now()},head)
    put(P(home)/'health.json',out)
    p=P(home)/'daily-index.json'
    if p.exists():
        rows=read(p)
        if rows and rows[-1]['started']==old['started']and state!='rollback':
            rows[-1].update(status=state,head=head,at=out['at'])
            put(p,rows)
    return out

def check_trace(trace,report):
    require(type(trace)is dict and set(trace)=={'version','day','sources'}and trace['version']==1
            and trace['day']==report['day']and type(trace['sources'])is dict and set(trace['sources'])==set(STEPS),
            'Проверьте состав реестра квитанций')
    known={}
    for k,events in trace['sources'].items():
        mark=report['steps'][k]
        require(type(events)is list and len(events)==mark['seen'] and digest(events)==mark['evidence']
                and sum(r[2]==304 for r in events)==mark['reused'],'Ошибка в количестве, составе или датах квитанций')
        for u,h,code,t in events:
            require(official(u)==u and len(u)<2048 and HEX.fullmatch(h)and code in (200,304)and
                    report['started']<=t<=mark['checked'] and at_day(t)==report['day'],
                    'Квитанция относится к другому запуску')
            if report['status'] in ('published','unchanged'):
                require(known.setdefault(u,h)==h,'Две версии исходного файла в одном расчёте')
    return trace

def against_release(log,manifest):
    """The browser accepts 'published' only for this date and tariff size."""
    valid(log,manifest['head'])
    if 'date' in manifest:
        require(day(manifest['date'])<=log['day'],'Дата проверки предшествует редакции')
    if log['status'] in ('published','unchanged'):
        require(manifest.get('date')==log['day'] and type(manifest.get('codes')) is int and
                manifest['codes']==log['steps']['tariff']['count'],'Дата или число кодов не совпадают с итогами сверки')
    return log

def for_web(home,site,manifest):
    """Never expose the internal store to the static host. Publish only verified public bytes."""
    log=last_report(home)
    if not log:return set()
    against_release(log,manifest);extra=set()
    q=log['trace']
    blob=read_layer(home,q,'checks')
    check_trace(decode(gzip.decompress(blob)),log)
    put(P(site)/q['path'],blob,immutable=True);extra.add(q['path'])
    for name,q in log['layers'].items():
        blob=read_layer(home,q,name)
        put(P(site)/q['path'],blob,immutable=True);extra.add(q['path'])
    put(P(site)/'manifest.json',{**manifest,'sync':log})
    return extra

def trim(home):
    # Only content-addressed supplementary web copies owned by the updater qualify.
    # This never touches any historical financial version.
    log=last_report(home)
    if not log:return
    q=P(home)/'supplements'
    require(not q.is_symlink(),'Небезопасный путь к справочникам')
    current={v['path']for v in log['layers'].values()}|{log['trace']['path']}
    pat=r'(?:checks|'+ '|'.join(LAYERS.values())+r')-[a-f0-9]{64}\.json\.gz'
    for f in q.glob('*.json.gz'):
        if f.is_file()and not f.is_symlink() and re.fullmatch(pat,f.name) and 'supplements/'+f.name not in current:
            f.unlink()


def hold_message(report,before,after):
    """Report only verified section names and reason codes. Do not log external bodies."""
    valid(report,after['head'])
    require(before['head']==after['head'] and day(after['date'])==before['date'],
            'Нельзя подтвердить сохранение расчётной редакции')
    kept=dt.date.fromisoformat(before['date']).strftime('%d.%m.%Y')
    missing=[TITLES[k]+' — '+REASONS[report['steps'][k]['reason']] for k in STEPS
             if report['steps'][k]['state']!='ok']
    return 'Расчётная дата не изменена · '+kept+'. Проверено '+str(len(STEPS)-len(missing))+\
           ' из '+str(len(STEPS))+'. '+' · '.join(missing)
