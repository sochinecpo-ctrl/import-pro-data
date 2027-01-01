"""Assemble a candidate. No publication or Telegram request from this module."""
from __future__ import annotations
from .core import *
from .model import rule,document
from .tariff import chapter,index,check_pdf,notes,numeric_clause,TARIFF
from .sources import *
from .ledger import wire
from .fetch import Download,Replay
import collections,concurrent.futures as cf, copy
def seed():
    r=read(ROOT/'data/seed.json')
    require(checksum(ROOT/'data/catalogue.json.gz')==r['sha256'],'Изменён исходный каталог')
    d=read(ROOT/'data/catalogue.json.gz')
    require(digest(d)==r['catalogueHash'],'Неверная исходная сумма')
    # Preserve the signed input bytes. Only collapse the known repeated 9503009500 mask.
    masks=d['measures']['vat10-29-1']['codes']
    require(masks.count(['9503009500','9503009500'])==2,'Исходная свёртка маски НДС изменилась')
    masks.remove(['9503009500','9503009500'])
    exc=d['measures']['excise2029-39']
    require(exc['value'] in ('None',None),'Пересмотрите контроль пропущенного акциза')
    exc.update(scope='reference',value=None,hold='Нет подтверждённой ставки на период')
    d['classification']=read(ROOT/'data/fts.json.gz')
    d['documents']['fts-index']=document('ФТС · сборники предварительных решений',URLS['customs'],state='reference')
    d['sourceIndex']={'alerts':{},'sources':'bundled'}
    return wire(d)
def effective_time(f):
    return dt.datetime.fromisoformat(f.checkedAt).astimezone(MSK).date().isoformat()
def note_document(prev,f):
    return {**prev,'sha256':f.sha,'evidence':f.url,'receivedAt':f.receivedAt,'checkedOn':effective_time(f),'verification':'file'}
def stable_document(prev,f):
    if prev.get('sha256')==f.sha and prev.get('evidence')==f.url:return prev
    return note_document(prev,f)
def changed_fields(a,b):
    return sorted(k for k in set(a)|set(b) if a.get(k)!=b.get(k))
def _chapter_pool(client,workers):
    # The live registry reader may be waiting on HTTPS in a different thread.
    # Start clean interpreters rather than inheriting locks or open connections
    # from the current scan. Each PDF worker still receives only a group and path.
    if type(client) is Download and not client.custom and client.until is not None:
        from multiprocessing import get_context
        return cf.ProcessPoolExecutor(workers,mp_context=get_context('spawn'))
    return cf.ProcessPoolExecutor(workers)


def chapter_job(arg):
    g,p=arg
    return g,chapter(g,p)
def _literal_note(old,doc):
    return doc['description']==old[0] and doc['page']==old[1]
def rebuild_group(db,key,result,manual=None):
    """Preserve both base and footnote rules, including effective dates distinct from publication."""
    manual=manual or {}
    doc='gr'+key
    old={k:r for k,r in db['items'].items()if k[:2]==key}
    new={}
    for k,r in result['rows'].items():
        z=code(k)
        require(z[:2]==key and z not in new,'Код повторяется или находится в чужой группе')
        q=result['catalog9']
        name=' › '.join(q['labels'][i] for i in q['paths'].get(k,[])) or manual.get(k)
        require(name,'Нет названия '+k)
        base=r[4] if len(r)>2 else r[0]
        rs=[rule('duty',[k],['*'],base,[doc],scope='observation',page=r[1],condition='Базовая колонка ЕТТ ЕАЭС')]
        marks=r[2] if len(r)>2 else []
        for j in marks:
            n=db['notes'].get(j)
            require(n and n.get('type')in ('time','ru','repealed','split'),'Недостаточно данных о примечании '+j)
            for start,end,rate in n.get('periods',[]):
                rs.append(rule('duty',[k],['*'],rate,n['docs']+[doc],start=start,end=end,
                               priority=2 if n['type']=='time'else 1,scope='explicit'if start else'observation',
                               condition='Ввоз в РФ · примечание '+j+' к ЕТТ',note=j,page=n['page']))
        new[k]={'name':name,'rates':rs,'checks':r[3]if len(r)>2 else [],'notes':marks,'page':r[1]}
    require(new,'Пустая группа '+key)
    for k in old:del db['items'][k]
    db['items'].update(new)
    return changed_fields(old,new)
class Collector:
    def __init__(self,client,prior,asof,*,workers=3,law_start=None,cb_start=None,cache=None):
        require(prior['schema']==SCHEMA,'Версия данных')
        self.prior=prior;self.date=day(asof);self.db=copy.deepcopy(prior);self.db['asOf']=self.date
        require(self.date>=prior['asOf'],'Раннюю дату открывайте из архива')
        self.known=read(ROOT/'data/published-locks.json.gz')
        self.client=client;self.workers=max(1,min(4,workers))
        self.issues={};self.events=[];self.stats={};self.docs=self.db['documents']
        self.cache=cache or getattr(client,'dir',ROOT/'.local/cache')
        self.law_start=law_start or min(shift(self.date[:8]+'01',-1),shift(prior['asOf'],-1))
        self.cb_start=cb_start
    def alert(self,key,reason,description,docs=None):
        self.issues[key]={'reason':reason,'title':description,'docs':docs or []}
    def tariff(self):
        c=self.client
        directory=c.get(TARIFF)
        groups,links=index(directory.read())
        base_docs=self.docs
        pending=[];force=False;manifest={};ett_lines=None
        now=c.batch([*links.values(),*groups.values()])
        for k,u in links.items():
            f=now[u];check_pdf(f.path);before=self.docs[k]
            if before['sha256']!=f.sha:
                new=notes(f.path,k)
                if k=='ett':ett_lines=new
                if k=='tn':
                    self.alert(k,'Новая классификационная сноска','Изменён документ примечаний к ТН ВЭД',[k])
                else:
                    require(set(self.db['notes'])<=set(new),'Исчезли номера сносок ЕТТ')
                    for j,v in new.items():
                        original=self.db['notes'].get(j)
                        if original and _literal_note(v,original):continue
                        if original and v[0]==original['description']:original['page']=v[1];continue
                        self.db['notes'][j]={'page':v[1],'type':'time','docs':['ett'],'description':v[0],
                                            'periods':[numeric_clause(v[0])]}
                        self.alert('note-'+j,'Требуются реквизиты новой нормы','Сноска ЕТТ '+j,[k])
                force=True
            self.docs[k]=dict(stable_document(before,f),url=u)
        for g,u in groups.items():
            f=now[u];check_pdf(f.path);key='gr'+g
            before=self.docs[key]
            if f.sha!=before['sha256'] or force:pending.append((g,f.path))
            self.docs[key]=dict(stable_document(before,f),url=u)
            manifest[g]=f.sha
        changed=[]
        if pending:
            with _chapter_pool(c,self.workers)as pool:
                for g,out in pool.map(chapter_job,pending):
                    keys=rebuild_group(self.db,g,out)
                    changed.extend(keys)
                    for k in keys:
                        current=self.db['items'].get(k)
                        prev=self.prior['items'].get(k)
                        def base(y):return y['rates'][0]['value']if y else None
                        if base(current)!=base(prev)or (current or {}).get('checks')!=(prev or{}).get('checks'):
                            self.alert('tariff-'+k,'Сверить акт и дату изменения','Изменение колонки ЕТТ '+k,['gr'+g])
        from . import annex13, fee_scope
        fees=fee_scope.audit(self.db, self.prior, self.alert)
        held=annex13.audit(self.db['items'], self.date, self.alert)
        # A file that did not change can still cross a deadline. Compare
        # against the reviewed inventory even after a verified HTTP 304.
        from . import period_watch, note_text
        # The same trusted object may be returned with a conditional 304.
        # In either case read the verified PDF and check each code binding.
        if ett_lines is None:ett_lines=notes(now[links['ett']].path,'ett')
        proof=note_text.verify(self.db,ett_lines)
        if self.date>=period_watch.CUT:
            for code,item in self.db['items'].items():
                if period_watch.changed(code,item):
                    self.alert('period-'+code,period_watch.GAP,'Условие ЕТТ для '+code,['ett','gr'+code[:2]])
        self.stats['tariff']={'groups':len(groups),'reparsed':len(pending),'unchanged':len(groups)-len(pending),
            'files':digest(manifest),'codes':len(self.db['items']),'changedRows':len(changed),
            'noteText':proof,'radioFee':fees, 'annex13':{'checked':len(annex13.REMOVED),'hold':held}}
    def trade(self):
        c=self.client
        # The department bulletin and act files are distinct from the portal's visible table.
        resp=getattr(self,'portal_page',None)
        if resp is None and not getattr(self,'independent_table_failed',False):resp=c.get(URLS['protect'])
        if resp is not None:require(resp.read() and resp.size>0,'Пустая страница ЕЭК')
        rendered=None
        if getattr(self,'independent_table_failed',False):
            # Keep checking the bulletin and supporting files even when the table
            # is unavailable. The missing table is an unconditional publication stop.
            self.alert('registry','Нет подтверждения сводной таблицы ЕЭК','Перечень не получен',['registry'])
            portal_state='failed-table'
        elif isinstance(c,Download) and not c.custom:
            from . import register
            captured=getattr(self,'portal_snapshot',None)
            rendered=register.check(captured if captured is not None else register.capture(),self.db,self.known)
            put(self.cache/'register'/(self.date+'-'+digest(rendered['observed'])+'.json.gz'),rendered,immutable=True)
            portal_state='verified-table'
            if rendered['mismatches']:
                self.alert('registry','Изменён реестр ЕЭК. Проверьте сроки и основания.',', '.join(sorted(rendered['mismatches']))[:150],['registry'])
                portal_state='changed-table'
        else:
            # Offline archives can show the source shape but never refresh today's table.
            try:
                seen=registry_table(resp.read())
                portal_state='archived-table'
                known={r['case'] for r in self.db['measures'].values() if r['kind']=='trade-defense'}
                if set(seen)!=known:self.alert('registry','Изменён состав реестра','Проверьте карточки ЕЭК',['registry'])
            except Refuse as err:
                if 'нет читаемых'not in str(err):raise
                portal_state='no-table'
        rows=decisions(c)
        previous=self.known['defense'];ids=changed_fields(previous,rows)
        for i in ids:
            ref=rows.get(i)or previous[i]
            name='bulletin-'+i
            self.docs[name]=document('Защита рынка · '+i,ref[1],state='reference')
            self.alert('protect-'+i,'Изменён указатель мер защиты',ref[0][:170],[name])
        acts=bulletin(c,self.law_start,self.date)
        from . import advisories,unlisted
        self.trade_references=advisories.select(rows,acts)
        unlisted.inspect(self,acts)
        term=re.compile('тариф|номенклатур|ввозн|пошлин|защитн|компенсационн|демпинг|нетарифн|ограничени.{0,48}товар|классификаци|квот|запрет|техническ.{0,8} регламент|лицензир|маркировк|преференц|происхожден|расследован',re.I)
        for i,x in acts.items():
            if not (term.search(x['name']) or 'защиты внутреннего' in x['department'].lower()
                    or advisories.amendment(x)):continue
            if self.known['acts'].get(i)==x:continue
            if x['published']<self.known['asOf'] and i not in self.known['acts'] and x['published']<min(r['published'] for r in self.known['acts'].values()):continue
            name='decision-'+i
            self.docs[name]=document(x['title'][:210],x['url'],adopted=x['adopted'],published=x['published'],state='reference')
            self.alert('eec-'+i,'Сверить условия и дату действия опубликованного акта',x['name'][:165],[name])
        # Watch the source files of every original interim rate and every linked official act card.
        # The tariff decisions used for the ETT notes are a separate group of files.
        from . import remedies
        monitor=remedies.inspect(c,self.db,self.alert)
        external=remedies.scheduled(c)
        if not monitor['changed']:remedies.fill_dates(self.db)
        tracked={k:v for k,v in self.docs.items() if k.startswith('act') and v.get('verification')=='file'}
        documents=c.batch(r['evidence']for r in tracked.values())
        for k,d in tracked.items():
            f=documents[d['evidence']];check_pdf(f.path)
            if f.sha!=d['sha256']:
                self.alert('file-'+k,'Изменён исходный текст решения',d['title'],[k])
        self.stats['defense']={'portal':portal_state,'index':len(rows),'digest':digest(rows),'changes':len(ids),'notices':len(acts),
                               'linkedActs':len(tracked),'tariffDecisions':len(tracked),'remedies':monitor,'futureAct':external,'bulletin':digest(acts)}
        if rendered:self.stats['defense']['publicRegister']=rendered
        self.db['coverage']['registry']='partial'
    def classification(self):
        old=self.prior.get('classification',{})
        idx,records=refs_fts(self.client,asof=self.date,earliest=max(old.get('sources',{}),default=None))
        self.accept_fts(idx,records)
    def accept_fts(self,idx,records):
        old=self.prior.get('classification',{})
        unchanged=all(old.get('sources',{}).get(k,{}).get('sha')==records[u].sha for k,u in idx.items())and set(old.get('sources',{}))==set(idx)
        if not unchanged:
            from .fts_links import locations
            originals={m:fts_xls(records[url].read())for m,url in idx.items()}
            corpus=ft_index(originals)
            corpus['sources']={m:records[u].proof()for m,u in idx.items()}
            corpus['locations']=locations(originals,corpus)
            self.db['classification']=corpus
        stats=self.db['classification']
        self.stats['fts']={'latest':max(idx),'files':len(idx),'reparsed':not unchanged,'months':stats['months'],
                           'cases':len(stats['rows']),'ambiguous':stats['conflicts']}
    def restrictions(self):
        from . import calendar_nt
        index=self.client.get(URLS['nt']);rows=non_tariff(index.read());old=self.known['nt']
        expected=calendar_nt.collect(self,rows)
        for k in changed_fields(old,rows):
            if k in expected:continue
            self.alert('nt-'+k,'Изменена ссылка или раздел единого перечня','Перечень ЕЭК '+k,['nt'+k] if 'nt'+k in self.docs else [])
        files=self.known['sections']
        sources=self.client.batch(v['url']for v in files.values())
        for n,entry in files.items():
            f=sources[entry['url']]
            check_pdf(f.path)
            if f.sha!=entry['sha']:
                k='nt'+n.rstrip('p')
                self.alert('nfile-'+n,'Нужна сверка новой редакции перечня',n,[k]if k in self.docs else [])
        self.stats['restrictions']={'sections':len(rows),'files':len(sources),'digest':digest(rows),'forthcoming':expected,'index':index.sha}
    def domestic(self):
        items=national(self.client,self.date)
        self.domestic_titles(items)
        self.domestic_files(items)
    def domestic_titles(self,items):
        primary,law=national_window(self.date)
        for group,ls in items.items():
            require(group in ('tax','gov'),'Неизвестный раздел правовых актов РФ')
            start=law if group=='tax' else primary
            # A silent deletion in the same search window is different from the quarter rolling over.
            required={k for k in self.known['rf'][group] if start<=rf_registration(k)<=self.date}
            require(required<=set(ls),'Не найдены ранее подтверждённые публикации за этот период')
            unnamed=[]
            for i,name in ls.items():
                if self.known['rf'][group].get(i)==sha(name.encode()):continue
                topic=domestic_topic(group,name)
                if topic:
                    key='law'+i
                    self.docs[key]=document(name[:172],'https://publication.pravo.gov.ru/document/'+i,state='reference')
                    if topic==3:
                        unnamed.append(key)
                        continue
                    reason='Нужна правовая сверка нового документа' if topic==1 else 'Сверьте текст поправки и реквизиты изменяемых актов'
                    self.alert('rf-'+i,reason,name[:172],[key])
            if unnamed:
                self.alert('rf-untitled','Откройте документы, для которых приведены только реквизиты',
                           'По указателю нельзя определить предмет актов. Нужна проверка документов · '+str(len(unnamed)),sorted(unnamed))
    def domestic_files(self,items):
        material={k:r for k,r in self.docs.items() if r.get('verification')=='file'and
                  (r['evidence'] or '').startswith('https://publication.pravo.gov.ru/')}
        docs=self.client.batch(d['evidence']for d in material.values())
        for k,d in material.items():
            f=docs[d['evidence']];check_pdf(f.path)
            if f.sha!=d['sha256']:self.alert('rf-file-'+k,'Изменены байты российского акта',d['title'],[k])
        self.stats['domestic']={k:len(v)for k,v in items.items()}|{'documents':len(docs),'digest':digest(items)}
    def fx(self):
        from . import fxcalendar
        start=self.cb_start or shift(self.date,-fxcalendar.SPAN)
        row,results=currencies(self.client,self.date,start)
        self.fx_calendar=fxcalendar.build(row,results) if not self.cb_start else None
        self.db['fx']=row;fx=results[daily_url(self.date)]
        self.docs['fx']=dict(stable_document(self.docs['fx'],fx),url=fx.url)
        self.stats['fx']={'urls':len(results),'effective':row['effective']}
    def seasons(self):
        from . import seasons
        self.stats['sugar']=seasons.inspect(self.client,self.alert,self.date)
    def preferences(self):
        from . import preferences
        self.stats['agreements']=preferences.inspect(self.client,self.alert)
    def run(self):
        # A local Playwright configuration error must not trigger a complete download.
        if isinstance(self.client,Download) and not self.client.custom:
            from . import register
            self.portal_snapshot=register.capture()
            register.summarize(self.portal_snapshot,self.date)
        for fn in (self.tariff,self.trade,self.preferences,self.seasons,self.classification,self.restrictions,self.fx,self.domestic):
            fn()
        return self.finish()
    def finish(self):
        from . import rulings
        approved=rulings.apply(self.client,self.prior,self.db,self.issues)
        if approved:self.stats['duties']=approved
        if self.date[:4]!=self.known['asOf'][:4]:
            self.alert('year','Сверить новую годовую редакцию',self.date[:4])
        self.db['coverage']['amountDates']=[]if self.issues else [self.date]
        self.db['sourceIndex']={'alerts':self.issues,'sources':self.stats}
        return wire(self.db)
