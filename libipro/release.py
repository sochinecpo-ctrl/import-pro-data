"""Atomic publication. The manifest is the single activation pointer. Nothing sends messages here."""
from __future__ import annotations
from .core import *
from .ledger import *
from .collect import seed, URLS
from .pipeline import stage_candidate
from .gate import assess,validate,valid_instant,REAL,TEST,STAMP
import argparse,contextlib, shutil,sys,secrets,fcntl,collections
NAME=re.compile('[0-9a-f]{64}-[0-9a-f]{12}')
def certificate(db,proof):
    """Match the immutable wire catalogue against receipts from all mandatory sources."""
    lookup={}
    for p in proof:
        u=official(p['url'])
        require(p.get('status') in (200,304) and not p.get('error') and p.get('size',0)>0,'Нет подтверждения получения '+u[:80])
        require(STAMP.fullmatch(p.get('sha')or '')and p['sha']==lookup.get(u,p['sha']),'Противоречивые квитанции')
        require(valid_instant(p['checkedAt'])==db['asOf'] and valid_instant(p['receivedAt'])<=db['asOf'],'Просроченная квитанция')
        lookup[u]=p['sha']
    counts=collections.Counter(urllib.parse.urlsplit(u).netloc for u in lookup)
    for k,n in [('eec.eaeunion.org',99),('docs.eaeunion.org',53),('www.cbr.ru',4),('customs.gov.ru',4),('publication.pravo.gov.ru',36),('remedies.eaeunion.org',1)]:
        require(counts[k]>=n,'Не все обязательные материалы получены · '+k)
    require({URLS[k]for k in ('tariff','nt','protect','customs')}<=lookup.keys(),'Нет оглавления источника')
    for k,d in db['documents'].items():
        if k.startswith(('gr','act','000','nt'))or k in ('tn','ett','fx'):
            if d['verification']=='file':
                require(d['sha256']==lookup.get(d['evidence']),'Файл из другой редакции '+k)
    for rec in db['classification']['sources'].values():require(lookup.get(rec['url'])==rec['sha'],'Индекс ФТС из другой редакции')
    st=db['sourceIndex']['sources']
    require(st['tariff']['groups']==96 and st['tariff']['codes']==len(db['items']),'Нет полного покрытия ЕТТ')
    from . import remedies
    remedies.cross_check(db,lookup)
    remedies.schedule_confirm(db,lookup)
    from . import preferences
    preferences.confirm(db,lookup)
    from . import seasons
    seasons.confirm(db,lookup)
    require(st['defense'].get('tariffDecisions',0)==st['defense']['linkedActs']>=52 and st['restrictions']['files']>=54 and st['domestic']['documents']>=34,'Потеря источника')
    return len(lookup)
def announce(d):
    state={'green':'Проверки пройдены','published':'База опубликована','unchanged':'Без перемен','blocked':'Нужна правовая сверка',
           'review':'Ждёт подтверждения','invalid':'Сбой проверки','rollback':'Выполнен откат','error':'Источник недоступен'}
    lines=['Импорт PRO · '+state[d['state']],ru(d.get('date'))+' · кодов '+str(d.get('codes','—'))+' · изменений '+str(d.get('changes','—'))]
    if d.get('id'):lines.append('Редакция '+d['id'][:16])
    if d.get('tags'):lines.append('Контроль '+', '.join(d['tags'][:8]))
    for k,s in d.get('brief',[])[:6]:lines.append(str(k)+' · '+str(s)[:110])
    for section,number,date in d.get('upcoming',[])[:6]:lines.append('С '+ru(date)+' · раздел '+section+' · решение ЕЭК № '+number)
    lines.extend(str(v)[:205]for v in d.get('failures',[])[:3])
    if d['state']in ('blocked','review','invalid','error'):lines.append('Прежняя база сохранена.')
    if d.get('request')and d['state']=='review':lines.append('Код проверки '+d['request'][:24])
    return '\n'.join(lines)
def atomic_copy(f,path):
    if path.exists()and checksum(f)==checksum(path):return
    put(path,f.read_bytes(),immutable=True)
def all_files(m):
    return {x[k]['path']for x in m['versions']for k in ('full','diff','delta')if k in x}
class Store:
    def __init__(self,root,*,testing=False):
        self.home=P(root).resolve()
        self.test=bool(testing);self.policy=TEST if self.test else REAL
        self.pub=self.home/('simulation'if self.test else 'public')
        self.repo=self.home/('test-store' if self.test else 'history')
        self.meta=self.pub/'manifest.json'
    @contextlib.contextmanager
    def lock(self):
        self.home.mkdir(parents=True,exist_ok=True)
        with (self.home/'publisher.lock').open('a')as f:
            fcntl.flock(f,fcntl.LOCK_EX)
            try:yield
            finally:fcntl.flock(f,fcntl.LOCK_UN)
    def event(self,data):
        event={**data,'at':now(),'testing':self.test}
        dest=self.home/'runs'/(event['at'][:19].replace(':','-')+'-'+secrets.token_hex(5)+'.json')
        put(dest,event,immutable=True,private=True)
        return event
    def current(self):
        if not self.meta.exists():return None
        m=read(self.meta)
        require(m.get('simulation',False)==self.test and not m.get('staging'),'Чужой канал')
        require(m['schema']==SCHEMA and m['head']==m['sha256']and 1<=len(m['versions'])<=LIMIT,'Манифест повреждён')
        path=self.repo/'releases'/(digest(m)+'.json')
        require(path.is_file()and read(path)==m,'Нет сохранённого выпуска')
        return m
    def active(self):
        m=self.current()
        if m is None:return None
        return reconstruct(self.pub,m)
    def _entries(self,m):
        out=[]
        for r in (m or {}).get('versions',[]):
            rec=read(self.repo/'entries'/(r['id']+'.json'))
            require(all(rec[k]==v for k,v in r.items()if k!='chain') and chain_id(r)==r['chain'],'Повреждение истории')
            out.append(rec)
        return out
    def folder(self,k):
        require(isinstance(k,str)and NAME.fullmatch(k),'Нужен идентификатор кандидата')
        path=(self.home/'candidates'/k).resolve()
        require(path.parent==self.home/'candidates','Выход за границы карантина')
        return path
    def _receipt(self,path,c,db):
        for f in sorted((path/'checks').glob('*.json.gz'),reverse=True):
            ls=read(f);require(digest(ls)==f.name.split('.')[0],'Изменена квитанция')
            sig=digest([{'url':p['url'],'sha':p.get('sha')}for p in ls])
            if sig==c['sourceDigest']:
                if c['channel']in ('archive','open-data'):certificate(db,ls)
                return ls
        raise Refuse('Не найдены контрольные суммы первоисточников')
    def examine(self,k):
        folder=self.folder(k)
        current=self.current();prior=reconstruct(self.pub,current)if current else None
        c=read(folder/'candidate.json');e=c['entry'];channel=c['channel']
        parent=current['head']if current else'initial'
        require(c['key']==k==e['id']+'-'+sha((channel+parent).encode())[:12]and c['parent']==parent,'Изменилась редакция, относительно которой сделан кандидат')
        require(e['parent']==(current or {}).get('head'),'Кандидат от другой редакции')
        require(channel in (('test',)if self.test else('seed','archive','open-data')),'Нельзя публиковать контрольный пример')
        db=materialize(folder,e['full'])
        require(e['id']==digest(db)and e['asOf']==db['asOf']and len(db['items'])==e['codes']and e['fx']==db['fx']['effective'],'Заголовок не соответствует данным')
        if channel=='seed':require(not prior and db==seed(),'Разрешён только проверенный начальный пакет')
        if not prior:require(channel in ('test','seed'),'Сначала требуется исходный снимок')
        checked=self._receipt(folder,c,db)
        if channel=='open-data':
            from . import register
            register.validate(db)
            from . import calendar_nt
            calendar_nt.validate(db,{r['url']:r['sha']for r in checked})
            from .rulings import cross_check
            cross_check(db,prior,{r['url']:r['sha']for r in checked})
            require(db['asOf']==today(),'Для выпуска на новую дату нужна новая загрузка')
        d=assess(db,prior,policy=self.policy)
        val=materialize(folder,e['diff'])
        require(val==(contrast(prior,db) if prior else [])and e['changes']==d['changes']==len(val),'Список изменений расходится с данными')
        if prior:require(apply(prior,materialize(folder,e['delta']))==db,'Публикуемая дельта неверна')
        stage=manifest(public_history([e]),issued=e['asOf']+'T00:00:00+03:00')|{'staging':True}
        require(read(folder/'manifest.json')==stage and (folder/'changelog.md').read_text()==changelog(stage),'Подмена описания черновика')
        if channel=='archive':
            d.update(state='blocked',failures=d['failures']+['Архив не заменяет проверку по сети'])
        if current and current.get('event')=='rollback' and d['state'] in ('review','green'):
            d.update(state='review',tags=d['tags']+['after-rollback'])
        d.update(id=e['id'],key=k,parent=parent,receipts=len(checked),channel=channel,release=(current or {}).get('release',0),
                 brief=[[z['code'],f'{z["before"]} → {z["after"]}']for z in val[:6]])
        if channel=='open-data':d['upcoming']=calendar_nt.brief(db)
        # Bind the review to the content, the source digests AND the current activation sequence.
        d['request']=digest([c,d])
        return d,e,current
    def _install(self,entries,which,prev,kind):
        entries=entries[-LIMIT:]
        m=manifest(public_history(entries),which,seq=(prev or {}).get('release',0)+1)
        if self.test:m['simulation']=True
        m.update(event=kind,previous=(prev or {}).get('head'))
        # Write every immutable artifact before the pointer. The export directory contains only referenced objects.
        for path in all_files(m):
            loc=safe_file(self.pub,path)
            if not loc.exists():atomic_copy(safe_file(self.repo,path),loc)
        self.verify_feed(m)
        put(self.repo/'releases'/(digest(m)+'.json'),m,immutable=True)
        put(self.pub/'changelog.md',changelog(m))
        put(self.meta,m)
        return m
    def verify_feed(self,m=None):
        m=m or self.current()
        require(m and 1<=len(m['versions'])<=60 and len({r['id']for r in m['versions']})==len(m['versions']),'Пустая история или повтор')
        for r in m['versions']:
            require(chain_id(r)==r['chain'],'Неверная запись')
            for k in ('full','delta','diff'):
                if k in r:
                    it=r[k];f=safe_file(self.pub,it['path'])
                    require(f.stat().st_size==it['bytes']and checksum(f)==it['sha256'],'Один из архивных файлов повреждён')
        active=reconstruct(self.pub,m)
        require(active['asOf']==m['date'] and len(active['items'])==m['codes'],'Заголовок манифеста устарел')
        return True
    def _commit(self,k,approved=None,by=None):
        d,e,current=self.examine(k)
        if d['state']=='review' and (self.repo/'declined'/(d['request']+'.json')).exists():
            return self.event({**d,'state':'blocked','failures':['Выпуск отклонён проверяющим']})
        if d['state']=='review' and approved:
            require(approved==d['request']and standard_actor(by),'Согласование не соответствует выпуску')
            d['approval']={'when':now(),'by':by,'request':approved}
        elif d['state']=='review':
            put(self.repo/'pending'/(d['request']+'.json'),d,immutable=True,private=True)
            return self.event(d)
        elif d['state']!='green':return self.event(d)
        entries=self._entries(current)
        if e['id']in {r['id']for r in entries}:
            raise Refuse('Уже известная редакция. Для выбора используйте откат')
        # Do not silently restore a rejected release after a rollback.
        if current and current.get('event')=='rollback'and d.get('approval')is None:
            raise Refuse('После отката сначала подтвердите возобновление выпусков')
        self._retain(k,e)
        m=self._install(entries+[e],e['id'],current,'update'if current else 'initial')
        return self.event({**d,'state':'published','release':m['release']})
    def _retain(self,k,e):
        folder=self.folder(k)
        for tag in ('full','diff','delta'):
            if tag in e:
                path=e[tag]['path'];atomic_copy(safe_file(folder,path),safe_file(self.repo,path))
        put(self.repo/'entries'/(e['id']+'.json'),e,immutable=True)
    def publish(self,k,**kwargs):
        with self.lock():
            try:return self._commit(k,**kwargs)
            except Exception as exc:
                self.event(dict(state='invalid',failures=[str(exc)[:240]]));raise
    def initialize(self,example=None):
        with self.lock():
            if self.current():return self.current()
            require((example is not None)==self.test,'Начальные данные должны соответствовать каналу')
            folder=stage_candidate(self.home,example if self.test else seed(),channel='test'if self.test else'seed')
            d=self._commit(folder.name);require(d['state']=='published','Не удалось записать начальную базу')
            return self.current()
    def rollback(self,identifier):
        with self.lock():
            m=self.current();require(m,'Нет активной редакции')
            old=one((v for v in m['versions']if v['id']==identifier or v['asOf']==identifier or
                    (len(identifier)>=16 and v['id'].startswith(identifier))),'Не найдена единственная редакция. Укажите полный SHA-256 из истории')
            require(old['id']!=m['head'],'Снимок уже активен')
            db=reconstruct(self.pub,m,old['id'])
            validate(db,self.policy)
            from . import dailylog
            current_log=dailylog.last_report(self.home) if not self.test else None
            if current_log:dailylog.valid(current_log,m['head'])
            active=self._install(self._entries(m),old['id'],m,'rollback')
            if current_log:dailylog.reflect(self.home,active['head'],'rollback')
            return self.event(dict(state='rollback',id=active['head'],date=active['date'],codes=active['codes'],
                changes=active['changes'],release=active['release'],parent=m['head']))
    def export(self,dst):
        with self.lock():
            m=self.current();self.verify_feed(m)
            dst=P(dst)
            require(not dst.exists()or not any(dst.iterdir()),'Для экспорта нужен пустой каталог')
            for name in all_files(m):atomic_copy(safe_file(self.pub,name),safe_file(dst,name))
            put(dst/'changelog.md',changelog(m));put(dst/'manifest.json',m)
            require(reconstruct(dst,m)==self.active(),'Опубликованный комплект не воспроизводится')
            return m
    def bundle(self,file):
        import base64
        with self.lock():
            m=self.current();self.verify_feed(m)
            require(not self.test,'Для тестовых пакетов экспорт отключён')
            files={}
            for path in sorted(all_files(m)):
                files[path]=base64.b64encode(safe_file(self.pub,path).read_bytes()).decode('ascii')
            result=raw(dict(format='importpro-update/1',manifest=m,files=files))
            require(len(result)<=60_000_000,'Пакет превысил лимит для браузера')
            require(P(file).suffix=='.json','Нужен файл .json')
            return {'file':P(file).name,'expectedSHA256':put(file,result,immutable=True)}
def standard_actor(who):
    return isinstance(who,str)and re.fullmatch(r'[\w@.-]{1,60}',who)and who.lower()not in ('none','unknown','auto')
def cli(argv=None):
    p=argparse.ArgumentParser(description='Импорт PRO · управление проверенной историей')
    p.add_argument('--store',type=P,default=P('var'));s=p.add_subparsers(dest='op',required=True)
    for a in ('init','status','verify'):s.add_parser(a)
    for a in ('check','publish','approve','rollback','export','bundle'):
        cmd=s.add_parser(a);cmd.add_argument('key')
        if a=='approve':
            cmd.add_argument('--review',required=True);cmd.add_argument('--by',required=True)
    args=p.parse_args(argv);st=Store(args.store)
    if args.op=='init':r=st.initialize()
    if args.op=='status':r=st.current()
    if args.op=='verify':r={'ok':st.verify_feed()}
    if args.op=='check':r=st.examine(args.key)[0]
    if args.op=='publish':r=st.publish(args.key)
    if args.op=='approve':r=st.publish(args.key,approved=args.review,by=args.by)
    if args.op=='rollback':r=st.rollback(args.key)
    if args.op=='bundle':r=st.bundle(args.key)
    if args.op=='export':r=st.export(args.key)
    if isinstance(r,dict)and'head'in r:r={k:r[k]for k in ('head','date','codes','changes','release')}
    print(text(r))
    return 3 if isinstance(r,dict)and r.get('state')in ('blocked','review')else 0
if __name__=='__main__':
    try:sys.exit(cli())
    except (OSError,ValueError,TypeError,KeyError)as e:print('Отказ в выпуске. '+str(e)[:225],file=sys.stderr);sys.exit(2)
