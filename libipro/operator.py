"""Entrypoint for an isolated, user-controlled runner. No schedule is installed by this package."""
from __future__ import annotations
from .daily import *
from . import dailylog
from .release import NAME,all_files
import shutil,time
def safe_copy(src,dst,key):
    require(NAME.fullmatch(key),'Ошибка ключа согласования')
    q=src/key
    for f in q.rglob('*'):
        if not f.is_file():continue
        rel=f.relative_to(q)
        require(not f.is_symlink()and re.fullmatch(r'candidate\.json|manifest\.json|changelog\.md|checks/[a-f0-9]{64}\.json\.gz|(?:diff|snapshots|deltas)/[\d-]+[a-f0-9]{64}\.json\.gz',str(rel)),'Посторонний файл в запросе')
        put(dst/key/rel,f.read_bytes(),immutable=True)
def pages(st,path,html,expected_hash):
    require(not st.test,'Пробная база не публикуется')
    require(checksum(html)==expected_hash,'Неверный файл программы')
    dest=P(path);require(not dest.exists()or not any(dest.iterdir()),'Выберите пустой каталог сайта')
    m=st.export(dest/'data');put(dest/'index.html',P(html).read_bytes())
    allowed={'index.html','data/manifest.json','data/changelog.md'}|{'data/'+s for s in all_files(m)}
    supplements=dailylog.for_web(st.home,dest/'data',m)
    allowed.update('data/'+p for p in supplements)
    require({str(f.relative_to(dest))for f in dest.rglob('*')if f.is_file()}==allowed,'В каталог сайта попали лишние файлы')
    require(sum(f.stat().st_size for f in dest.rglob('*')if f.is_file())<400_000_000,'Лимит выпуска сайта')
    return m
def cache_bound(st,max_bytes=450_000_000,*,protect=frozenset()):
    # Compact only the runner's HTTP object cache, never a published or historical folder.
    path=st.home/'cache'
    if not path.exists() and not protect:return
    require(path.is_dir() and not path.is_symlink()and path.resolve().parent==st.home,'Неверная папка кэша')
    for name in ('objects','urls'):
        require(not (path/name).is_symlink(),'Ненадёжное хранилище кэша')
    ids=set();size=0
    for h in protect:
        require(type(h)is str and re.fullmatch(r'[a-f0-9]{64}',h),'Неверная контрольная сумма страницы')
        obj=path/'objects'/h
        require(not obj.is_symlink() and obj.is_file() and 0<obj.stat().st_size<=9_000_000
                and checksum(obj)==h,'Нет проверенного оригинала страницы ЕАЭС')
        if h not in ids:ids.add(h);size+=obj.stat().st_size
    require(size<=max_bytes,'Объём контрольных страниц ЕАЭС превысил лимит кэша')
    for f in sorted((path/'urls').glob('*.json'),key=lambda f:f.stat().st_mtime,reverse=True):
        v=read(f);h=v['sha']
        require(re.fullmatch(r'[a-f0-9]{64}',h)and f.stem==sha(official(v['url']).encode()),'Недоверенный кэш')
        obj=path/'objects'/h
        if not obj.exists()or obj.is_symlink()or (h not in ids and size+obj.stat().st_size>max_bytes):
            f.unlink();continue
        if h not in ids:ids.add(h);size+=obj.stat().st_size
    for obj in (path/'objects').glob('*'):
        if obj.name not in ids and re.fullmatch('[a-f0-9]{64}',obj.name):obj.unlink()
def runner(st,op,ref,html,path,expected_hash,*,bot=None,observe=False,source_ordinal=0):
    require(op in ('rollback','review','update','redeploy'),'Операция недоступна')
    require(not st.test,'Нельзя разместить модельный прогон')
    bot=bot or Messenger()
    require(checksum(html)==expected_hash,'Изменена программа')
    from .staged_refs import staging
    # Reserve the final portion for recording, verification, upload and deployment.
    reading_end=time.monotonic()+312*60
    with staging(st.home,observe and op=='update',reading_end) as references:
        return _run(st,op,ref,html,path,expected_hash,bot,observe,reading_end,references,source_ordinal)


def _run(st,op,ref,html,path,expected_hash,bot,observe,reading_end,references,source_ordinal=0):
    probes=[] if observe else None
    first=not st.current()
    if first:st.initialize()
    original=st.current()
    if op=='rollback':
        require(re.fullmatch(r'\d{4}-\d\d-\d\d|[a-f0-9]{16,64}',ref),'Требуется дата или номер редакции для отката')
        d=tell(st,bot,st.rollback(ref))
    elif op=='review':
        require(re.fullmatch('[0-9a-f]{24,64}',ref),'Неверный номер согласования')
        obj=read(one((st.repo/'pending').glob(ref+'*.json'),'Нет единственного кандидата'))
        safe_copy(st.home/'review',st.home/'candidates',obj['key'])
        d=review_pending(st,bot,ref)
    elif op=='redeploy':
        d={'state':'unchanged','id':st.current()['head']}
    else:
        d=job(st,bot=bot,retries=0 if source_ordinal else 3,wait=300,probes=probes,
              references=references,source_ordinal=source_ordinal)
    # Candidates under review are not part of Pages, nor are temporary source files or logs.
    if d['state']=='review':
        safe_copy(st.home/'candidates',st.home/'review',d['key'])
    failed=d['state']in('invalid','error','blocked')
    deploy=d['state']in('published','rollback')or op=='redeploy'
    journal=dailylog.last_report(st.home)
    if journal and op=='review'and d['state'] in dailylog.OUTCOMES:
        journal=dailylog.reflect(st.home,st.current()['head'],d['state'])
    # On a rejected download, a fresh status/independent references may be
    # published alongside the unchanged, known-good financial manifest.
    status_only=bool(not deploy and op=='update'and journal and journal['day']==today()
                     and journal['head']==st.current()['head']and journal['status']==d['state'])
    if status_only and observe:
        print(dailylog.hold_message(journal,original,st.current()),flush=True)
    if deploy or status_only:pages(st,path,html,expected_hash)
    dailylog.trim(st.home)
    row={k:d[k] for k in ('date','id','changes','request','release','state','telegram','attempt','tags')if k in d}
    log=st.home/'joblog.json'
    prior=read(log) if log.exists() else []
    if observe and journal and (deploy or status_only) and op in ('update','redeploy'):
        from . import observer, standby
        reserve=None
        if op=='update':
            # A missing or changed official summary does not replace the primary report.
            older=observer.previous_sources(prior,journal)
            reserve=observer.build(st.home,journal,st.active(),probes,older,reading_end=reading_end)
            if reserve and 'portal' in reserve:
                from . import bulletin_watch
                checked=bulletin_watch.finish(st.home,journal,reserve['portal'],reading_end)
                if checked is not None:reserve['readingWatch']=checked
        else:
            reserve=next((x['reserve'] for x in reversed(prior) if
                          (x.get('reserve')or{}).get('report')==digest(journal)),None)
        if reserve is not None:
            row['reserve']=standby.check(reserve,journal)
            put(P(path)/'reserve.json',reserve)
            print('Дополнительные наблюдения РФ · получено '+
                   str(sum(x['state']!='noData'for x in reserve['sources'].values()))+
                   ' из '+str(len(standby.SOURCES)),flush=True)
    # The IP reference is an independent layer. It never opens a legal gate
    # for a tariff or converts an unavailable register into an empty list.
    if observe and (deploy or status_only):
        from . import printed, conformity, staged_refs
        table=printed.stage(st.home,path,prior,op,journal)
        if table:
            row['printed']=table
            print('Справочная таблица ЕЭК · '+table['status']+' · '+str(table['table']['rows'])+
                  ' кодов · '+table['table']['observed']+' · не меняет расчёт',flush=True)
        elif op=='update':
            print('::warning::Нет сверенной таблицы ЕЭК для отдельного просмотра.',flush=True)
        if references is not None and references.ready:
            ready=references.install(path,prior)
        else:
            ready=staged_refs.collect(st.home,path,prior,op,reading_end)
        info=ready['trois']
        row['trois']=info
        data=info['stats']
        print('ТРОИС РФ · '+info['status']+' · '+data['ref']['edition']+' · '+
              str(data['rows'])+' строк · '+str(data['numbers'])+' номеров',flush=True)
        if info['status']=='moderation':
            print('::notice::ТРОИС · Выпуск от '+info['latest']+' на модерации. Поиск по предыдущему файлу.',flush=True)
        if info['status'] in ('review','unavailable'):
            print('::warning::Сведения ТРОИС требуют сверки. Оставлена прежняя выгрузка ФТС.',flush=True)
        docs=ready['eac']
        row['eac']=docs
        print('Сертификаты и декларации · последовательных выпусков · '+str(docs['n'])+
              ' · записей об изменениях в сохранённых выпусках · '+str(docs['rows']),flush=True)
        meta=read(P(path)/conformity.META)
        if docs['n']<conformity.WINDOW or any(x!='ok' for x in meta['tried'].values()):
            print('::warning::Изменения ЕАЭС подтверждены не полностью. Проверьте документ по номеру в реестре.',flush=True)
        if op=='update' and meta['orgStatus']!='ok':
            print('::warning::Не подтверждена новая выгрузка реестра органов. Сверьте состояние органа отдельно.',flush=True)
        # Optional, contact-free public reference. A failed registry fetch cannot approve
        # a payment, erase the other two indexes or prolong the mandatory source checks.
        guide=ready['guide']
        row['guide']=guide
        for k,label in [('svh','СВХ'),('port','Места хранения'),('doc','Графа 44')]:
            part=guide['parts'][k]
            print('Справочник ФТС · '+label+' · '+part['status']+' · '+part['date']+' · '+
                  str(part['rows'])+' записей',flush=True)
            if part['status']=='moderation':
                print('::notice::'+label+' · Выпуск от '+part['pending']+' на модерации. Поиск по предыдущему файлу.',flush=True)
            if part['status']in ('review','unavailable')or part['hidden']:
                print('::warning::'+label+' · Сверьте источник. Неподтверждённые описания не используются.',flush=True)
    row.update(at=now(),action=op,active=st.current()['head'],exported=deploy or status_only,healthOnly=status_only)
    put(log,(prior+[row])[-180:])
    protect=frozenset()
    if op=='update' and 'countries' in row.get('reserve',{}).get('nsiTime',{}):
        from .registry_rows import cache_pins
        protect=cache_pins(st.home,journal)
    cache_bound(st,protect=protect)
    return row,failed
def cli():
    ref=os.environ.get('REFERENCE','');op=os.environ.get('REQUEST','update')
    from .distribute import program
    page,pin=program(ROOT/'dist')
    ordinal=0
    if op=='update' and os.environ.get('GITHUB_ACTIONS')=='true':
        from . import hosted, retry_clock
        meta=hosted.verified_runner(os.environ)
        ordinal=retry_clock.attempt(ROOT/'state',ref,meta['event'],dt.datetime.now(dt.timezone.utc))
    row,failed=runner(Store(ROOT/'state'),op,ref,page,ROOT/'site',pin,observe=True,source_ordinal=ordinal)
    print(text(row))
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'],'a')as f:
            f.write('publish='+('yes'if row['exported']else'no')+'\nfailed='+('yes'if failed else 'no')+'\n')
        return 0
    return 2 if failed else 0
if __name__=='__main__':sys.exit(cli())
