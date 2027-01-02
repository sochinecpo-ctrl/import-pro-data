"""Read-only evidence of a single GitHub run and an exact Pages deployment.
No job is installed here. Never read secrets or private uploads from an environment.
"""
from __future__ import annotations
import json, os, re, sys, time
from pathlib import Path as P
import urllib.request as request
from http.client import IncompleteRead
from .core import ROOT, SCHEMA, sha, day, digest, put, read, decode, now, require, Refuse
from . import dailylog, standby, sitebadge, pulse
from .distribute import PUBLIC, CHECK, seal_files
from . import source_status

OWNER='sochinecpo-ctrl/import-pro-data'
PAGE='https://sochinecpo-ctrl.github.io/import-pro-data/'
IDENTITY='importpro-hosted/1'
ACTIONS={'update','review','rollback','redeploy'}
RUNS={'schedule','workflow_dispatch'}
FULL={'published','unchanged'}
STATUSES=FULL|{'error','invalid','review','blocked','rollback'}
HASH=re.compile('[0-9a-f]{64}')
POSIT=re.compile(r'[1-9][0-9]{0,18}')
PATH='.github/workflows/daily.yml'
TEMPLATE='ci/daily.yml.example'
CONDITIONAL='ci/daily-conditional.yml.example'
CONDITIONAL_SHA='23b5923d34d2414aaf2f246c7edeedb5f3204d95679ea919bdc152a657748bb3'
SCOPES=('ok','review','error')
RECENT='.local/started.json'
LIMIT=49_000_000
TOTAL=400_000_000
def ident(h):
    require(type(h)is str and HASH.fullmatch(h),'Неверная контрольная сумма')
    return h
def instant(s):
    return dailylog.canonical_time(s)
def verified_runner(env):
    require(all(env.get(k)==s for k,s in {
        'GITHUB_ACTIONS':'true','GITHUB_SERVER_URL':'https://github.com',
        'RUNNER_ENVIRONMENT':'github-hosted','RUNNER_OS':'Linux',
        'GITHUB_REPOSITORY':OWNER,'GITHUB_REF':'refs/heads/main','GITHUB_REF_TYPE':'branch',
        'GITHUB_WORKFLOW_REF':OWNER+'/'+PATH+'@refs/heads/main',
        'IMPORTPRO_VISIBILITY':'public'}.items()),'Нужен открытый основной проект со стандартным исполнителем GitHub')
    event=env.get('GITHUB_EVENT_NAME')
    require(event in RUNS and env.get('GITHUB_SHA')==env.get('GITHUB_WORKFLOW_SHA') and
        re.fullmatch('[0-9a-f]{40}',env.get('GITHUB_SHA','')),'Другой тип запуска или код задания')
    for k in ('GITHUB_RUN_ID','GITHUB_RUN_ATTEMPT'):
        require(POSIT.fullmatch(env.get(k,'')),'Проверьте номер запуска или попытки')
    return dict(version=IDENTITY,run=int(env['GITHUB_RUN_ID']),attempt=int(env['GITHUB_RUN_ATTEMPT']),
                event=event,revision=env['GITHUB_SHA'])
def workflow_digest(root):
    def content(f):
        p=root/f
        require(p.is_file() and p.resolve()==p and p.stat().st_size<=48000,'Проверьте файл задания')
        return p.read_text('utf-8').strip('\n')
    a=content(TEMPLATE);b=content(PATH)
    # Keep the original cold-start workflow available while switching, and
    # for an exact rollback. A second template alone cannot allow a new job.
    tag=sha(b.encode())
    if a!=b:
        require(tag==CONDITIONAL_SHA and b==content(CONDITIONAL),
                'Рабочий файл задания отличается от проверенного образца')
    return tag
def point(m):
    require(type(m)is dict and m.get('simulation')is not True and type(m.get('release'))is int
            and m['release']>0 and type(m.get('codes'))is int and m['codes']>0,'Не опубликованный снимок')
    return dict(id=ident(m['head']),date=day(m['date']),release=m['release'],codes=m['codes'])
def start(root,env,at):
    record=verified_runner(env)
    require(env.get('REQUEST')in ACTIONS and (record['event']!='schedule'or env['REQUEST']=='update'),
            'Неподходящая операция для этого события')
    instant(at)
    m=read(root/'state/public/manifest.json')
    stamp=root/'state/joblog.json'
    prior=read(stamp)if stamp.is_file()else[]
    require(type(prior)is list and len(prior)<=180 and all(type(row)is dict for row in prior),'Изменён журнал предыдущих запусков')
    for row in prior:
        if 'cloud' in row:
            old=row['cloud']
            require(old['version']==IDENTITY and (old['run']!=record['run']or old['attempt']<record['attempt']),
                    'Попытка уже была записана')
    if prior:require(prior[-1].get('active')==m['head'],'Запуск следует за другой редакцией')
    record.update(start=at,operation=env['REQUEST'],before=point(m),workflow=workflow_digest(root),
                  prior=digest(prior[-179:]))
    return record
def compare(before,after,op,state,report,at,finish):
    require(op in ACTIONS and state in STATUSES and instant(at)<=instant(finish),'Противоречивое состояние запуска')
    moved=before['id']!=after['id']
    require((not moved and before==after and state not in {'published','rollback'})or
            (moved and state in {'published','rollback'} and after['release']==before['release']+1),
            'Смена редакции не соответствует операции')
    if op=='rollback':
        require(state=='rollback'and moved,'Откат не переключил базу')
    elif op=='redeploy':
        require(state=='unchanged'and not moved,'Повторная публикация изменила ставки')
    else:
        require(state!='rollback','Непредусмотренный откат')
    if op=='review':require(state in {'review','published','blocked','invalid','error'},'Статус согласования не совпал')
    if moved and op!='rollback':
        require(after['date']>=before['date'],'Выпуск новее, дата базы старее')
    full=False
    fresh=None
    if report is not None:
        dailylog.valid(report,after['id'])
        t=instant(report['at']);a=instant(report['started'])
        require(t<=instant(finish),'Сводка из будущего')
        if op=='update'and a>=instant(at)and report['status']==state:
            counts={k:sum(q['state']==k for q in report['steps'].values()) for k in SCOPES}
            require(report['day']==dailylog.at_day(at)==dailylog.at_day(report['at']),'Переход суток в сводке')
            full=(state in FULL and counts['ok']==len(dailylog.STEPS) and after['date']==report['day'])
            fresh=dict(stamp=digest(report),at=report['at'],started=report['started'],date=report['day'],
                       result=state,counts=counts,attempt=report['attempt'],trace=report['trace']['sha256'])
    if op=='update' and state in FULL:require(full,'Нет полного журнала источников для этой попытки')
    return dict(checked=fresh,full=full,changed=moved)
def finish(root,env,started,at):
    base=verified_runner(env)
    require(all(started[k]==v for k,v in base.items())and started['workflow']==workflow_digest(root),
            'Не тот запуск, повтор или код задания')
    history=read(root/'state/joblog.json')
    require(type(history)is list and 1<=len(history)<=180 and digest(history[:-1][-179:])==started['prior'],
            'Не найдена ровно одна новая запись оператора')
    entry=history[-1]
    op=started['operation']
    require('cloud'not in entry and op==entry['action']==env.get('REQUEST')and
            instant(started['start'])<=instant(entry['at'])<=instant(at),'Ранее использованная запись')
    after=point(read(root/'state/public/manifest.json'))
    require(entry['active']==after['id'],'Другая активная редакция')
    if entry['state'] in {'published','rollback','unchanged'}:
        require(entry.get('id')==after['id'],'Результат оператора относится к другой базе')
    report=dailylog.last_report(root/'state')
    result=compare(started['before'],after,op,entry['state'],report,started['start'],at)
    if result['checked']:
        require(instant(result['checked']['at'])<=instant(entry['at']),'Итог записан раньше проверки его источников')
    expected=None
    require(type(entry['exported'])is bool and type(entry['healthOnly'])is bool,'Неизвестное состояние передачи')
    if result['changed']:
        require(read(root/'state/public/manifest.json').get('previous')==started['before']['id'],
                'Потеряна связь с предыдущей редакцией')
    if result['changed']or result['full']or op=='redeploy':require(entry['exported'],'Нет подготовленных данных')
    if entry['healthOnly']:require(op=='update'and not result['changed']and entry['exported']and result['checked'],
                                   'Не подтверждена свежесть отдельного отчёта')
    if op=='update'and entry['exported']:require(result['checked'],'Источник не проверялся при этом запуске')
    if 'reserve' in entry:
        require(entry['exported'] and op in ('update','redeploy') and report,'Наблюдение не связано с запуском')
        from .observer import validate_entry
        validate_entry(root/'state',entry,report,history[:-1],started['start'])
    if entry['exported']:
        site=root/'site'
        expected=seal_files(site,verify=True)['sha256']
        current=read(site/'data/manifest.json')
        inventory=remote_map((site/CHECK).read_bytes(),expected)
        from . import trois, conformity
        from . import printed, fts_guide
        fts_guide.validate_site(site,root/'state',entry,started['start'],history[:-1])
        printed.validate_site(site,root/'state',entry,started['start'],report,history[:-1])
        conformity.validate_site(site,root/'state',entry,started['start'])
        trois.validate_site(site,root/'state',entry,started['start'],history[:-1])
        require(('reserve.json'in inventory)==('reserve'in entry),'Потеряна связь с резервными сведениями')
        if 'reserve'in entry:
            require(read(site/'reserve.json')==entry['reserve'],'Публикуется другое наблюдение РФ')
        source_status.local(site,(site/'index.html').read_bytes(),started if (root/RECENT).is_file() else None)
        if (root/RECENT).is_file():
            pulse.local(site,(site/'index.html').read_bytes(),started)
            if 'import-pro.zip'in inventory:
                from .distribute import restore_web
                restore_web(site,read(root/'dist/app.json')['sha256'])
        else:require('status.html'not in inventory,pulse.FAIL)
        data=verify_data_files(current,inventory)
        require(all((site/k).stat().st_size==n for k,n in data.items()),'Размер данных отличается от манифеста')
        require(point(current)==after and current.get('sync')==report,'Сайт и журнал содержат разные редакции')
        require({k:v for k,v in current.items()if k!='sync'}==read(root/'state/public/manifest.json'),
                'Публикуемый манифест изменён')
        if result['checked']:require(digest(current['sync'])==result['checked']['stamp'],'Другая проверка')
    entry['cloud']={**{k:v for k,v in started.items() if k!='prior'},**result,
                    'after':after,'finished':at,'site':expected}
    return history
def verify_data_files(m,files):
    """Check the references as well as the inventory, even after a new seal.
    This module must remain standard-library-only on the Pages readback job.
    """
    active=point(m)
    versions=m.get('versions')
    require(m.get('schema')==SCHEMA and m.get('sha256')==active['id'] and
            type(versions)is list and 1<=len(versions)<=60,'Неполная история редакций')
    refs={};known={};prev=None
    def bind(obj):
        require(type(obj)is dict and isinstance(obj.get('path'),str),'Нет ссылки на данные')
        path='data/'+obj['path']
        require(PUBLIC.fullmatch(path) and path not in refs and files.get(path)==ident(obj['sha256']),
                'В публикации нет указанного файла или его содержимое изменилось')
        require(type(obj['bytes'])is int and 0<obj['bytes']<LIMIT,'Размер файла данных вне допуска')
        refs[path]=obj['bytes']
    for row in versions:
        require(type(row)is dict and row.get('chain')==digest({k:v for k,v in row.items()if k!='chain'}),
                'Изменена запись истории')
        identifier=ident(row['id'])
        require(identifier not in known and (row.get('full')or row.get('delta')) and row.get('diff'),
                'Дубль или неполная редакция')
        known[identifier]=row
        if row.get('delta'):
            require(prev and row.get('parent')==prev,'Нет исходной редакции для изменений')
        for field,folder,kind in [('full','snapshots','full'),('delta','deltas','delta'),('diff','diff','changes')]:
            if field not in row:continue
            meta=row[field]
            bind(meta)
            require(meta.get('kind')==kind and meta['path']==folder+'/'+day(row['asOf'])+'-'+identifier+'.json.gz',
                    'Ссылка ведёт к другой редакции')
            if field=='full':require(meta.get('rawSha256')==identifier,'Другая полная редакция')
        prev=identifier
    current=known.get(active['id'])
    require(current and current['asOf']==active['date'] and current['codes']==active['codes']
            and current['diff']==m.get('diff') and current['changes']==m.get('changes'),
            'Сведения об активной редакции расходятся с историей')
    if 'sync'in m:
        sync=dailylog.against_release(m['sync'],m)
        for ref in [sync['trace'],*sync['layers'].values()]:bind(ref)
    listed={path for path in files if path.startswith('data/')and path.endswith('.json.gz')}
    require(set(refs)==listed,'В каталоге данных есть лишние архивы')
    return refs

def public_sources(row,report):
    """Only validated public enumerations and dates, never an upstream message or URI."""
    c=row['cloud']
    if not report or not c['checked']:return []
    dailylog.valid(report,c['after']['id'])
    require(c['checked']['stamp']==digest(report),'Сводка относится к иной проверке')
    names=dailylog.TITLES
    meanings=dailylog.REASONS
    lines=['','### Проверка источников за '+report['day'],'']
    if c['full']:lines+=['Все разделы прошли проверку. Применимость условий к поставке проверяется по документам.','']
    else:lines+=['Новая расчётная база не подтверждена. Смотрите дату в строке «После».','']
    lines+=['| Раздел | Результат | Последняя успешная сверка, МСК | Квитанций |',
            '|---|---|---|---|']
    order={'error':0,'review':1,'ok':2}
    for k in sorted(dailylog.STEPS,key=lambda x:order[report['steps'][x]['state']]):
        v=report['steps'][k]
        answer={'ok':'проверено','review':'нужна проверка','error':'задержка'}[v['state']]
        if v['reason']:answer+=' · '+meanings[v['reason']]
        last=dailylog.at_day(v['last']) if v['last'] else 'нет данных'
        lines.append(f"| {names[k]} | {answer} | {last} | {v['seen']} |")
    return lines+['','Квитанции учитывают полученные материалы, включая повторную проверку. Их количество не равно числу кодов или действующих мер.','']

def edition_age(edition,finished):
    """Count complete 24 h periods since 00:00 MSK of the actual edition.
    Neither the check timestamp nor a redeployment changes its legal date.
    This status accompanies the existing release criteria and cannot relax them.
    """
    from datetime import date
    from .core import ru
    stamp=dailylog.at_day(finished)
    lag=(date.fromisoformat(stamp)-date.fromisoformat(day(edition))).days
    if lag<0:return 'error','Дата редакции позже текущей даты. Проверьте часы и журнал.'
    if not lag:return 'notice',f'Дата базы на момент сверки — {ru(stamp)}. Проверьте результат по источникам.'
    if lag==1:return 'warning',f'База от {ru(edition)}. На {ru(stamp)} требуется новая редакция. Итог закрыт.'
    return 'error',f'База от {ru(edition)} не обновлена за 48 часов. Итог на {ru(stamp)} закрыт. Проверьте журнал источников и решения по ставкам.'

def print_receipt(row,report=None):
    c=row['cloud'];g=c['checked'];f='нет новой проверки источников'
    if g:
        f='прошли {ok} из {all}, на разборе {review}, ошибок {error}'.format(**g['counts'],all=len(dailylog.STEPS))
    kind={'schedule':'по расписанию','workflow_dispatch':'по отдельному запросу'}[c['event']]
    action={'update':'проверка данных','redeploy':'повторное размещение сайта','review':'проверка решения','rollback':'откат'}[c['operation']]
    if not c['site']:msg='Передача на сайт не запрошена.'
    else:msg='Публикацию подтверждает только проверка открытой страницы после размещения.'
    return '\n'.join([
        '## Проверка импорта', '',
        f"[Запуск {c['run']}](https://github.com/{OWNER}/actions/runs/{c['run']}) · попытка {c['attempt']} · {kind} · {action}",
        '', f"Источники — {f}.", '',
        '| База | Дата | Номер | Кодов | SHA-256 |','|---|---|---|---|---|',
        *(f"| {a} | {v['date']} | {v['release']} | {v['codes']} | \x60{v['id']}\x60 |"for a,v in (('До',c['before']),('После',c['after']))),
        *(['','**Переход года.** Требуется правовая сверка новой редакции. '
           'Успешные ответы источников сами по себе не открывают расчёт.']
          if g and g['date'][:4]>day(c['after']['date'])[:4] else []),
        '',msg,'',*public_sources(row,report)])
def remote_map(body,expected):
    require(type(body)is bytes and len(body)<=1_000_000 and sha(body)==ident(expected),'Контрольный список на сайте другой')
    found={}
    for line in body.decode('utf-8').splitlines():
        h,sep,k=line.partition('  ')
        require(sep and PUBLIC.fullmatch(k) and k not in found,'Посторонняя или повторная строка списка')
        found[k]=ident(h)
    require(3<=len(found)<=2000 and {'index.html','data/manifest.json','data/changelog.md'}<=set(found),
            'Нет приложения, манифеста или списка изменений')
    return found
class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self,*args):return None
def public_file(key,limit,tag):
    require((key==CHECK or PUBLIC.fullmatch(key))and (tag==''or re.fullmatch('[0-9-]{3,60}',tag)),'Незапланированный адрес')
    op=request.build_opener(request.ProxyHandler({}),NoRedirect())
    url=PAGE+('' if not tag and key=='index.html'else key)+('?check='+tag if tag else '')
    req=request.Request(url,headers={'User-Agent':'Import-Pro-Pages-Check','Cache-Control':'no-cache','Accept-Encoding':'identity'})
    with op.open(req,timeout=20)as f:
        require(f.status==200 and f.url==url,'Переадресация или ответ с ошибкой')
        b=f.read(limit+1)
        require(0<len(b)<=limit,'Некорректный размер файла')
        return b
def web_read(expected,reader,tag):
    # Check the ordinary path too. A new cache-busted feed alone is insufficient.
    table=reader(CHECK,1_000_000,tag)
    files=remote_map(table,expected)
    from . import officepack
    size=0; desc=None; lengths={}; badge_files={}; offline=None
    modules={}; required_modules=[]
    for k in sorted(files,key=lambda k:(k!='data/manifest.json',k!='index.html',k)):
        b=reader(k,LIMIT,tag)
        require(type(b)is bytes and 0<len(b)<LIMIT and sha(b)==files[k],'На сайте осталась другая версия файла')
        if k in ('index.html','data/manifest.json','reserve.json','status.html',source_status.FILE,'trois.json','trois.json.gz','eac.json','ett-table.json','ett-table.json.gz','fts-guide.json','fts-guide.json.gz')or k.startswith('eac-'):badge_files[k]=b
        if k=='index.html':required_modules=officepack.paths(b)
        if k in required_modules:modules[k]=b
        if k=='import-pro.zip':
            from . import portable
            offline=portable.info(b)
        if k in lengths:require(len(b)==lengths[k],'Размер опубликованных данных не совпал')
        size+=len(b);require(size<TOTAL,'Сайт превысил контрольный размер')
        if k=='reserve.json':
            standby.check(decode(b),m.get('sync'))
        if k=='data/manifest.json':
            m=decode(b);desc=point(m)
            lengths=verify_data_files(m,files)
    html=badge_files['index.html']
    from . import workpack,sitebadge
    if sitebadge.OPEN in html and sitebadge.START in html:
        workpack.check(files)
    from . import trois
    ip=trois.check_pair(badge_files.get('trois.json'),badge_files.get('trois.json.gz'))
    from . import conformity
    packets={k:v for k,v in badge_files.items()if conformity.group(k)}
    eac=conformity.check_files(badge_files.get('eac.json'),packets)
    from . import printed, fts_guide
    guide=fts_guide.check_pair(badge_files.get(fts_guide.META),badge_files.get(fts_guide.FILE))
    table_meta=printed.check_pair(badge_files.get(printed.META),badge_files.get(printed.FILE))
    restored=officepack.restore(html,modules.get)
    pulse.confirm(restored,badge_files.get('status.html'),badge_files['data/manifest.json'],badge_files.get('reserve.json'),
                  ip=ip,eac=eac,table=table_meta,guide=guide,offline=offline)
    source_status.verify(badge_files.get(source_status.FILE),html,badge_files['data/manifest.json'])
    # Query strings and ordinary paths may reach different cache entries.
    # Include tariff snapshots, deltas, supplement blocks and lazy scripts.
    # Use the sealed allowlist, never names supplied by the visitor.
    require(reader(CHECK,1_000_000,'')==table,'По обычному адресу другой список файлов')
    for key in sorted(files,key=lambda k:(k!='data/manifest.json',k!='index.html',k)):
        plain=reader(key,LIMIT,'')
        require(type(plain)is bytes and 0<len(plain)<LIMIT and sha(plain)==files[key],
                'Обычный адрес отдаёт другую версию')
    require(reader(CHECK,1_000_000,'')==table,'При проверке обычных адресов сменился сайт')
    require(reader(CHECK,1_000_000,tag+'-1')==table,'Во время чтения сменился сайт')
    return dict(site=expected,files=len(files),bytes=size,manifest=files['data/manifest.json'],html=files['index.html'],active=desc)
def retries(expected,run,reader=public_file,sleep=time.sleep,waits=(0,10,25,50,90)):
    require(POSIT.fullmatch(str(run)),'Неизвестный номер проверки')
    ident(expected)
    for i,w in enumerate(waits,1):
        if w:sleep(w)
        try:return {**web_read(ident(expected),reader,f'{run}-{i}'),'readAttempt':i}
        except (OSError,ValueError,KeyError,TypeError,IncompleteRead)as e:
            if i==len(waits):raise Refuse('Сайт не подтвердил этот выпуск. Проверьте GitHub Pages и повторите redeploy.')from e
    raise Refuse('Нет попыток сверки')
def write_summary(body):
    with open(os.environ['GITHUB_STEP_SUMMARY'],'a',encoding='utf-8')as f:f.write(body+'\n')
def main(cmd):
    env=os.environ
    if cmd=='begin':
        put(ROOT/RECENT,start(ROOT,env,now()),private=True)
    elif cmd=='record':
        history=finish(ROOT,env,read(ROOT/RECENT),now())
        row=history[-1]
        if row['cloud']['site']:
            from .site_scripts import verify
            message=verify(ROOT,row['cloud']['site'],row['action']=='update')
            print(message,flush=True)
            write_summary(message+'\n\n')
        put(ROOT/'state/joblog.json',history)
        log=dailylog.last_report(ROOT/'state')
        ctx=row['cloud']
        level,details=edition_age(ctx['after']['date'],ctx['finished'])
        if ctx['operation']=='update' and level!='notice':
            print('::'+level+'::'+details,flush=True)
        write_summary('**Срок обновления расчётной базы** · '+details+'\n')
        write_summary(print_receipt(row,log)+(standby.summary(row['reserve'],log)if 'reserve'in row else ''))
        if log and ctx['site']:
            # Always audit the calculation snapshot that will actually be
            # served, independently of any provisional rows in today's scan.
            from . import period_watch
            from .release import Store
            snapshot=Store(ROOT/'state').active()
            require(digest(snapshot)==ctx['after']['id'],'Сроки относятся к другой редакции')
            write_summary(period_watch.summary(snapshot,log['day']))
            warning=period_watch.deadline_alert(log['day'])
            if warning:print('::warning::'+warning,flush=True)
        with open(env['GITHUB_OUTPUT'],'a',encoding='utf-8')as f:
            f.write('site_sha='+(row['cloud']['site']or'')+'\n')
    elif cmd=='readback':
        ident0=verified_runner(env)
        expected=ident(env['EXPECTED_SITE'])
        report=retries(expected,ident0['run'])
        write_summary('## Сайт проверен\n\n'+
            f"[Открыть калькулятор]({PAGE}) · файлов {report['files']} · попытка чтения {report['readAttempt']}\n\n"+
            f"Дата расчётной базы {report['active']['date']} · SHA-256 списка \x60{report['site']}\x60\n")
        print(json.dumps(report,ensure_ascii=False))
    else:raise Refuse('Команда не предусмотрена')
if __name__=='__main__':main(sys.argv[1])
