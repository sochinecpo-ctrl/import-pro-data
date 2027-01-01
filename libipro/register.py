"""Check the published register, not just its counters. Never derive a rate from a heading."""
from __future__ import annotations
from .core import *
from .sources import iso,URLS
import subprocess
TARGET=URLS['protect']
CLASSES={'AD':'Антидемпинговая','SG':'Специальная защитная','CV':'Компенсационная','CVD':'Компенсационная'}
STATE={'Применяется':True,'Не применяется':False}
def country_names(values):
    tokens=[v.strip()for col in values for v in col.split(',')]
    names=sorted('Китай'if v=='Китайская Народная Республика'else v for v in tokens)
    require(names and all(names)and len(set(names))==len(names),'Неоднозначный список стран')
    return names
def summarize(snapshot,asof):
    day(asof)
    require(type(snapshot)is dict and set(snapshot)=={'url','readAt','total','active','closed','pages'},'Поля реестра ЕЭК изменились')
    require(snapshot['url']==TARGET,'Нет оригинального адреса реестра')
    ts=dt.datetime.fromisoformat(snapshot['readAt'])
    require(ts.tzinfo and ts.astimezone(MSK).date().isoformat()==asof,'Реестр проверен в другой день')
    require(all(type(snapshot[key])is int and 0<=snapshot[key]<=1000 for key in ('total','active','closed')),'Формат счётчика')
    pages=snapshot['pages']
    require(isinstance(pages,list)and 0<len(pages)<=30,'Нет страниц реестра')
    rows={};num=0
    for i,ls in enumerate(pages):
        require(isinstance(ls,list) and 0<len(ls)<=len(pages[0]) and (i+1==len(pages) or len(ls)==len(pages[0])),'Пропуск в пагинации')
        for r in ls:
            require(type(r) is list and len(r)==8 and all(isinstance(s,str)and 1<=len(s)<=800 and s==' '.join(s.split())and not re.search(r'[\x00-\x1f]',s) for s in r),'Строка не соответствует восьми колонкам')
            sid,name,codes,kind,start,end,countries,status=r
            require(re.fullmatch(r'(?:AD|SG|CV|CVD)-[1-9][0-9]{0,4}',sid)and sid not in rows,'Номер или дубль защитной меры')
            require(CLASSES[sid.split('-')[0]]==kind and status in STATE,'Новый тип или статус меры')
            begin,until=iso(start),iso(end)
            require(begin<=until,'Отрицательный срок меры')
            current=begin<=asof<=until
            require(not STATE[status]or current,'Применяется вне указанного периода. Проверьте продление.')
            num+=int(current)
            groups=sorted(t.strip()for t in codes.split(','))
            require(len(set(groups))==len(groups) and all(re.fullmatch('[0-9]{4}',t)for t in groups),'Группа ТН ВЭД')
            rows[sid]={'name':name,'groups':groups,'kind':kind,'start':begin,'end':until,'countries':country_names([countries]),'applied':STATE[status]}
    require(len(rows)==snapshot['total']==snapshot['closed']+snapshot['active']and num==snapshot['active'],'Число карточек или период не совпадают со счётчиком реестра')
    return rows
def against_catalogue(rows,db,locks):
    known={}
    for m in db['measures'].values():
        if m['kind']!='trade-defense':continue
        sid=m['case']
        require(sid not in known,'Дублированная мера '+sid)
        ref=locks['ad'].get(sid)
        groups=sorted(set(t[:4] for t in m['codes']))
        if ref:
            require(groups==sorted(ref['groups']),'Группы товаров не совпадают с привязкой '+sid)
        known[sid]={'name':m['condition'].removesuffix(' · Не применяется'),'groups':groups,
                 'kind':CLASSES[sid.partition('-')[0]],'start':m['start'],'end':m['end'],
                 'countries':country_names(m['origin']),'applied':m['applicable']}
    mismatches={}
    for k in sorted(known.keys()|rows.keys()):
        if k not in rows:mismatches[k]=['missing']
        elif k not in known:mismatches[k]=['added']
        else:
            diff=[f for f in known[k]if known[k][f]!=rows[k].get(f)]
            if diff:mismatches[k]=diff
    return mismatches
def check(snapshot,db,locks):
    rows=summarize(snapshot,db['asOf'])
    result={'observed':snapshot,'sha256':digest(rows),'mismatches':against_catalogue(rows,db,locks),
            'applied':sum(int(t['applied']) for t in rows.values())}
    return result
def validate(db):
    result=db['sourceIndex']['sources']['defense'].get('publicRegister')
    require(isinstance(result,dict)and result.get('observed'),'Нет контрольной копии таблицы ЕЭК')
    expected=check(result['observed'],db,read(ROOT/'data/published-locks.json.gz'))
    require(result==expected,'Результат сверки ЕЭК изменён')
    if result['mismatches']:
        require('registry'in db['sourceIndex']['alerts'],'Скрыто изменение карточки ЕЭК')
    # A row lists a chapter heading and exporter. It cannot certify manufacturer, origin or exemptions.
    require(db['coverage']['registry']=='partial','Проверка строк не подтверждает полную применимость')
    return True
class BrowserSetup(Refuse):pass
class TableTimeout(TimeoutError):pass

def _single(timeout):
    # An ephemeral profile, no account, token or git variables, no protocol downgrades.
    env={k:os.environ[k]for k in ('PATH','HOME','USER','LANG','TMPDIR','PLAYWRIGHT_BROWSERS_PATH','IMPORT_CHROME','IMPORT_PLAYWRIGHT_CORE','SystemRoot','TEMP')if k in os.environ}
    try:
        job=subprocess.run(['node',str(ROOT/'ci/read-register.cjs')],capture_output=True,env=env,cwd=ROOT,timeout=timeout)
    except OSError as e:
        raise BrowserSetup('Установите Node.js и выполните npm ci --prefix ci --ignore-scripts.')from e
    except subprocess.TimeoutExpired as e:
        raise Refuse('Чтение таблицы ЕЭК не завершено за отведённое время.')from e
    if job.returncode==3:
        raise TableTimeout('Страница реестра ЕЭК не загрузилась за отведённое время.')
    if job.returncode:
        # Never pass local paths, private environment or remote scripting errors to notices.
        log=getattr(job,'stderr',b'')[:2500]
        if any(m in log for m in (b"Executable doesn't exist",b"Cannot find module 'playwright-core'",b"ENOENT",b"executable doesn't exist")):
            raise BrowserSetup('Проверьте PLAYWRIGHT_BROWSERS_PATH и IMPORT_CHROME. Выполните npm ci --prefix ci --ignore-scripts и node ci/node_modules/playwright-core/cli.js install chromium --only-shell.')
    require(job.returncode==0 and 0<len(job.stdout)<1_000_000,'Не получена полная таблица ЕЭК. Проверьте сайт, формат и Chromium.')
    return decode(job.stdout)
def capture():
    import time
    # reserve(...,380) in sweep. Keep the previous two-session budget
    # (185 s each + one 2.5 s pause) even when only one page is slow.
    deadline=time.monotonic()+372.5
    try:return _single(300)
    except BrowserSetup:raise
    except (Refuse,TableTimeout):
        time.sleep(2.5)
        remaining=deadline-time.monotonic()
        if remaining<1:raise
        return _single(min(300,remaining))
if __name__=='__main__':
    import sys
    from .collect import seed
    require(len(sys.argv)==2 and sys.argv[1]=='--check','Используйте python -m libipro.register --check')
    a=check(capture(),{**seed(),'asOf':today()},read(ROOT/'data/published-locks.json.gz'))
    print(text({'summary':{k:v for k,v in a['observed'].items()if k!='pages'},'applied':a['applied'],'differences':a['mismatches'],'sha256':a['sha256']}))
    if a['mismatches']:raise SystemExit(2)
