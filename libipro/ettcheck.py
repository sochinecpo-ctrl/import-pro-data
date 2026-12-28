"""Compare the tariff as read with the calculation edition. Never change a rate.
The public part works in the minimal site verifier. Collectors are imported only
for source requests. No descriptions, rates or user inputs cross this boundary.
"""
from __future__ import annotations
from . import dailylog as dl
from .core import P,Refuse,require,official,code,sha,digest,day,raw,read,put,now,decode,gzip
INDEX='https://eec.eaeunion.org/comission/department/catr/ett/'
CATALOG='1a8a84fd328e6ab3cf5d250b4fb1eb1bac811d351e57bff17835be9b1f43c96c'
CHAPTER='0bf43fb98bcecef5d46293671123f72b9c3bce0cf7e33921628be6f5021760e8'
PREVIOUS='e71d9ac193ab2a03f391f69fe859845a5fe1650d032d70ab9632529a2227571d'
CARD_HASH='88e7ed1ada71d38a6f924ac0eb29159703f3a9ae2af2ac678025fa27b0f55eaa'
DOC_HASH='324eb9958174e8d92990c36f8a5102bd815f540354502fdd21ce316c0ade2c82'
CARD='https://docs.eaeunion.org/documents/463/11033/'
DOCLINK='https://docs.eaeunion.org/upload/iblock/7df/jaoh05zru96lzfmtdv6xj3jbbnpyd1xn/Reshenie-Kollegii-_-150-ot-24-noyabrya-2026-g.pdf'
PDF=INDEX+'ru.2022/ru.85_2022_27.12.2026.pdf'
LEGACY='8544700000'
NEW=['8544700001','8544700009']
ERR='Не совпадает проверка состава ТН ВЭД'
LIMIT=100
def match150(status='saved',at=None):
    return dict(published='2026-11-27',effective='2026-12-27',card=CARD_HASH,
                pdf=DOC_HASH,group=CHAPTER,status=status,at=at)
def compare150(client):
    """Use the exact index, the card and its linked file, both online and on replay."""
    from . import rulings
    info,_=rulings.source_index(client,{'id':'11033','published':'2026-11-27'})
    require(info['url']==CARD,ERR)
    card=client.get(CARD)
    meta=rulings.card_date(info,card.read())
    require(digest(meta)==CARD_HASH,ERR)
    rulings.link_present(card.read(),CARD,DOCLINK)
    f=client.get(DOCLINK)
    require(f.sha==DOC_HASH and sha(f.read())==DOC_HASH,ERR)

def read150(home,events=None):
    from . import fetch
    client=fetch.Download(P(home)/'runs/act150',workers=1,retries=0,timeout=10).one_run(seconds=65)
    try:compare150(client)
    except Refuse as e:
        if any(q.get('error') for q in client.events):raise OSError('Нет ответа ЕЭК')from e
        raise
    today=now()
    require(len(client.events)==3 and all(v['status']in (200,304) and dl.at_day(v['checkedAt'])==dl.at_day(today)
            for v in client.events),ERR)
    if events is not None:events.extend(client.events)
    return match150('verified',today)

def observe150(home,events=None):
    try:return read150(home,events)
    except OSError:return match150()
    except (ValueError,KeyError,IndexError,TypeError):return match150('disputed')

def act_file(home,log):
    return P(home)/'runs'/('ett-act-'+digest(log)+'.json')

def receipts150(home,log,observed,rows):
    from . import fetch,rulings
    status=observed['status'];t=observed['at']
    require(status in ('verified','saved','disputed') and observed==match150(status,t),ERR)
    if status!='verified':
        require(t is None and rows==[],ERR)
        return
    require(dl.at_day(t)==log['day'] and type(rows)is list and len(rows)==3,ERR)
    expected=(rulings.api('2026-11-27','2026-11-27',1),CARD,DOCLINK)
    found={}
    prev=log['steps']['tariff']['checked']
    root=P(home)/'runs/act150/objects'
    for u,row in zip(expected,rows):
        require(type(row)is list and len(row)==4,ERR)
        url,h,http,at=row
        require(url==u and type(h)is str and dl.HEX.fullmatch(h) and type(http)is int
                and http in (200,304) and dl.at_day(at)==log['day'] and prev<=at<=t,ERR)
        path=root/h
        require(not path.is_symlink() and path.is_file() and 0<path.stat().st_size<=16_000_000,ERR)
        found[u]=fetch.Fetch(u,path,h,at,at,http,False,path.stat().st_size)
        prev=at
    compare150(fetch.Replay(found))

def seal150(home,log,observed,events):
    """Keep the three receipts on the runner only. Never store agency pages in git."""
    rows=[[e['url'],e['sha'],e['status'],e['checkedAt']] for e in events] if observed['status']=='verified' else []
    receipts150(home,log,observed,rows)
    note={'log':digest(log),'observed':observed,'sources':rows}
    put(act_file(home,log),note,immutable=True,private=True)

def get150(home,log):
    p=act_file(home,log)
    require(not p.is_symlink() and p.is_file() and 0<p.stat().st_size<=4200,ERR)
    note=decode(p.read_bytes())
    require(type(note)is dict and set(note)=={'log','observed','sources'} and note['log']==digest(log),ERR)
    receipts150(home,log,note['observed'],note['sources'])
    return note['observed']

def file_list(rows,log):
    step=log['steps']['tariff']
    require(type(rows)is list and step['state']in ('ok','review') and
            len(rows)==step['seen']==99 and digest(rows)==step['evidence'],ERR)
    seen={}
    for u,h,status,t in rows:
        require(u==official(u) and u.startswith('https://eec.eaeunion.org/') and u not in seen
                and type(h)is str and dl.HEX.fullmatch(h) and status in (200,304)
                and dl.at_day(t)==log['day']and t<=step['checked'],ERR)
        seen[u]=h
    require(seen.pop(INDEX,None) and len(seen)==98,ERR)
    return seen

def _body(item):
    return {**{k:v for k,v in item.items() if k not in ('rates','page')},
            'rates':[{k:v for k,v in r.items() if k!='page'}for r in item['rates']]}

def measure(old,new,log,rows):
    files=file_list(rows,log)
    require(all(code(k) for k in old.keys()|new.keys()),ERR)
    added=sorted(new.keys()-old.keys())
    removed=sorted(old.keys()-new.keys())
    moved=0;updated=[]
    for k in sorted(old.keys()&new.keys()):
        if old[k]==new[k]:continue
        if _body(old[k])==_body(new[k]):moved+=1
        else:updated.append(k)
    def sample(a):return a if len(a)<=LIMIT else []
    p=dict(evidence=log['steps']['tariff']['evidence'],listHash=digest(files),
           observed=len(new),previous=len(old),new=len(added),gone=len(removed),
           edited=len(updated),pages=moved,added=sample(added),removed=sample(removed),
           changed=sample(updated),case150=None,applied=False)
    if p['listHash']==CATALOG and LEGACY in old and LEGACY not in new and set(NEW)<=new.keys():
        require(files.get(PDF)==CHAPTER and all(new[k]['page']==123 and not new[k]['checks'] and
                not new[k]['notes'] and len(new[k]['rates'])==1 and new[k]['rates'][0]['value']=='0%'for k in NEW),ERR)
        p['case150']=match150()
    return check(p,log)

def check(p,log):
    step=log['steps']['tariff']
    require(type(p)is dict and set(p)==set('evidence listHash observed previous new gone edited pages added removed changed case150 applied'.split())
            and p['applied']is False and step['state']in ('ok','review') and step['seen']==99
            and p['evidence']==step['evidence']and all(type(p[k])is str and dl.HEX.fullmatch(p[k])for k in ('evidence','listHash')),ERR)
    require(all(type(p[k])is int and 0<=p[k]<=999999 for k in ('observed','previous','new','gone','edited','pages'))
            and min(p['observed'],p['previous'])>0 and p['observed']==p['previous']+p['new']-p['gone']
            and p['pages']+p['edited']+p['gone']<=p['previous'],ERR)
    if step['state']=='ok':
        require(step['count']==p['observed']and not(p['gone']or p['new']),ERR)
    else:require(step['count']==0,ERR)
    union=set()
    for key,total in [('added','new'),('removed','gone'),('changed','edited')]:
        group=p[key];n=p[total]
        require(type(group)is list and len(group)==(n if n<=LIMIT else 0)and all(code(k)for k in group)
            and sorted(set(group))==group and not union.intersection(group),ERR)
        union.update(group)
    known=p['listHash']==CATALOG and p['previous']==13294 and p['removed']==[LEGACY]
    case=p['case150']
    if known:
        require(type(case)is dict and p['observed']==13295 and p['added']==NEW and not p['edited'] and
                p['pages']==7 and day(log['day'])>='2026-12-27' and step['state']=='review',ERR)
        status=case.get('status');t=case.get('at')
        require(status in ('verified','saved','disputed') and case==match150(status,t) and
                (type(t)is str and dl.at_day(t)==log['day']if status=='verified' else t is None),ERR)
    else:require(case is None,ERR)
    require(len(raw(p))<6400,ERR)
    return p

def file(home,log):
    receipt=log['steps']['tariff']['evidence']
    require(dl.HEX.fullmatch(receipt),ERR)
    return P(home)/'runs'/('ett-'+receipt+'.json')

def remember(home,job,log,rows):
    """Stays on the isolated runner. Only the allowed summary can be published."""
    mark=log['steps']['tariff']
    if mark['state']=='error' or mark['seen']!=99:return
    old,new=job.prior,job.db
    files=file_list(rows,log)
    keys={'gr'+str(g).zfill(2) for g in range(1,98) if g!=77}|{'tn','ett'}
    require({new['documents'][k]['url']:new['documents'][k]['sha256']for k in keys}==files,ERR)
    data=measure(old['items'],new['items'],log,rows)
    if data['case150']:require(old['documents']['gr85']['sha256']==PREVIOUS,ERR)
    put(file(home,log),data,immutable=True,private=True)

def get(home,log):
    fp=file(home,log)
    if not fp.is_file():return None
    require(not fp.is_symlink()and fp.stat().st_size<=6400,ERR)
    data=check(read(fp),log)
    trace=dl.check_trace(decode(gzip.decompress(dl.read_layer(home,log['trace'],'checks'))),log)
    files=file_list(trace['sources']['tariff'],log)
    require(digest(files)==data['listHash'],ERR)
    if data['case150']:require(files.get(PDF)==CHAPTER and data['case150']==match150(),ERR)
    return data

def build(home,log):
    data=get(home,log)
    if data and data['case150']:
        events=[]
        data['case150']=observe150(home,events)
        seal150(home,log,data['case150'],events)
    return check(data,log) if data else None

def validate(home,log,claim):
    data=get(home,log)
    if data and data['case150']:
        data['case150']=get150(home,log)
    require(claim==data,ERR)
    if claim:check(claim,log)

def summary(p):
    if not p:return ''
    parts=[f"В полученных документах ЕЭК {p['observed']} кодов. До проверки было {p['previous']}.",
           f"Добавлено {p['new']}, исключено {p['gone']}, других изменений {p['edited']}, перенесено на другую страницу {p['pages']}."]
    if p['case150']:
        parts+=['Решение Коллегии ЕЭК № 150 от 24.11.2026. С 27.12.2026 проверьте конструкцию волоконно-оптического кабеля.',
                'Вместо 8544700000 проверьте 8544700001 или 8544700009. '+CARD]
        if p['case150']['status']!='verified':parts+=['Свежая редакция решения требует отдельной сверки.']
    parts+=['Сверка перечня не изменяет расчётную базу или сохранённые товары.']
    return '\n\n'.join(parts)
