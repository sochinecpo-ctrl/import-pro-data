"""Produce a candidate in quarantine. No network request is made unless --live is selected."""
from __future__ import annotations
from .core import *
from .ledger import *
from .collect import Collector,seed
from .fetch import Download,Replay,Fetch
import argparse,sys, traceback
def fstore(out):
    return P(out).resolve()
def stage_candidate(out,db,previous=None,*,channel,proofs=(),parent=None):
    """Staging and publication are explicitly separated."""
    require(channel in ('open-data','archive','test','seed'),'Канал сборки')
    entry,files,rows=meta_pack(db,previous)
    parent=parent or (entry['parent'] or 'initial')
    name=entry['id']+'-'+sha((channel+parent).encode())[:12]
    dst=fstore(out)/'candidates'/name
    for ref,b in files.items():put(safe_file(dst,ref),b,immutable=True)
    m=manifest(public_history([entry]),issued=db['asOf']+'T00:00:00+03:00')
    # A candidate is not a public feed. Mark it to prevent accidental client installation.
    m['staging']=True
    put(dst/'manifest.json',m,immutable=True);put(dst/'changelog.md',changelog(m),immutable=True)
    proof=[p for p in sorted(proofs,key=lambda x:(x.get('url',''),x.get('sha',''))) if 'url'in p]
    audit={'key':name,'entry':entry,'parent':parent,'channel':channel,'sourceDigest':digest([{'url':p['url'],'sha':p.get('sha')}for p in proof])}
    put(dst/'candidate.json',audit,immutable=True)
    put(dst/'checks'/(digest(proof)+'.json.gz'),proof,immutable=True)
    require(materialize(dst,entry['full'])==db,'Нельзя повторно прочитать снимок')
    if previous:
        require(apply(previous,materialize(dst,entry['delta']))==db,'Повторная сборка не удалась')
    require(materialize(dst,entry['diff'])==rows,'Расхождение diff')
    return dst
def inputs(folder,*,live=False):
    if live:return Download(fstore(folder)/'cache')
    ref=read(P(folder)/'receipts.json')
    data={}
    for url,x in ref.items():
        official(url)
        path=(P(folder)/x['file']).resolve()
        require(path.is_relative_to(P(folder).resolve()),'Путь образца')
        data[url]=Fetch(url,path,x['sha'],x['receivedAt'],x['checkedAt'],200,False,x['size'])
    return Replay(data)
def archive_export(client,folder):
    """Freeze only the bytes actually read, to reproduce the run without network."""
    refs={}
    for p in client.events:
        url=official(p['url'])
        key=p.get('sha')
        require(type(key) is str and re.fullmatch('[0-9a-f]{64}',key),'Нет квитанции к файлу')
        if url in refs:
            require(refs[url]['sha']==key,'Два разных ответа по одному адресу')
            continue
        if isinstance(client,Download):
            row=Fetch(url,client.dir/'objects'/key,key,p['receivedAt'],p['checkedAt'],p['status'],p['changed'],p['size'])
        else:row=client.rows[url]
        require(row.url==url and row.sha==key and row.size==row.path.stat().st_size,'Расхождение исходного файла с квитанцией')
        ref='objects/'+row.sha
        put(P(folder)/ref,row.read(),immutable=True)
        refs[url]={**row.proof(),'file':ref}
    require(refs,'Нет полученных файлов для архива')
    put(P(folder)/'receipts.json',refs,immutable=True)
def prepare(store,asof,client,prior=None,*,replay=False,cb_start=None,channel=None):
    prior=prior or seed()
    if not replay:require(asof==today(),'Для дат из истории нужен зафиксированный архив источников')
    job=Collector(client,prior,asof,cb_start=cb_start)
    result=job.run()
    if not replay:
        require(all(dt.datetime.fromisoformat(x['checkedAt']).astimezone(MSK).date().isoformat()==asof and not x.get('error')
                        for x in client.events),'Сверка пересекла границу календарного дня. Запустите ещё раз.')
    channel=channel or ('archive' if replay else 'open-data')
    dest=stage_candidate(store,result,prior,channel=channel,proofs=client.events)
    return dest,job.stats
def cli():
    p=argparse.ArgumentParser(description='Импорт PRO. Сборка данных до проверки допуска.')
    p.add_argument('--date',type=day,default=today())
    g=p.add_mutually_exclusive_group(required=True);g.add_argument('--live',action='store_true');g.add_argument('--replay',type=P)
    p.add_argument('--store',type=P,default=P('var'))
    p.add_argument('--fx-from',type=day,help='Начало ряда ЦБ для воспроизведения старой сверки')
    opt=p.parse_args()
    client=inputs(opt.store if opt.live else opt.replay,live=opt.live)
    try:
        folder,stats=prepare(opt.store,opt.date,client,replay=not opt.live,cb_start=opt.fx_from)
        print(text({'staged':folder.name,'stats':stats}))
    except Exception as e:
        print('Снимок не опубликован. '+str(e)[:238],file=sys.stderr)
        put(opt.store/'errors'/(now().replace(':','-')+'.json'),{'at':now(),'error':str(e)[:300],'events':client.events},private=True)
        return 2
    return 0
if __name__=='__main__':sys.exit(cli())

