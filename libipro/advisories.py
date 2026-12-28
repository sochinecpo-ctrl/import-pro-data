"""Read-only references for public notices. No ownership of money, approvals or source status.
Only fixed official URLs may be opened. No text from a remote page goes into the report.
"""
from __future__ import annotations
from .core import P,read,put,digest,sha,re,require,urllib
from . import dailylog as dl
DOCS='https://docs.eaeunion.org'
ERR='Нет подтверждения контрольных документов'
FNS='https://www.nalog.gov.ru/rn77/taxation/technological_collection/'
PRAVO='https://publication.pravo.gov.ru/document/0001202610150037'
FINGER='7de4a3425e41191a9a26e8482c91621573ca4972484c206324842b174858644d'
# Numeric IDs refer to one publication. Digest of each complete API row, and of
# the trade directory entry where applicable. New IDs are never classified by keyword.
REFERENCE={
 '11066':('209e666d7461eec65202965486e90a3a394c988b7a1821741c6e697ce1e2caa2','e53ea59d2d5a725411178bef4912b99375b604a29e68344e238c7cf375b8e3b6'),
 '11142':('61cdbcc9259b33edebef8b59c627d503584af5e8af6115d68daa9b6deea0ea24','0784f1677e59d81df9632822395357e8aa7d5fbed0e500a187de8ae59c80d600'),
 '11136':('a6a479e298cd21448db23c2f6416b4d95b415ecdbf53a0feb1ce3f47f3663ff5',None)
}
# Card URL, document URL, complete labelled field digest, byte digest.
CARDS={
 '11066':(DOCS+'/documents/166/11066/',DOCS+'/upload/iblock/e30/i3f2oe3btgnx40cmk3fbp8ekgeqbln4i/AD32R1_notice_publication.pdf',
          '5ec1d40ae774cb45ab260b5421f7db68e80da970e6fd04749e4da7cbe90df2b1',
          '98e5d902e422e3d1dae336e1d3015a3a57c64ba74302edb2ee1dfffb97cb0189'),
 '11142':(DOCS+'/documents/166/11142/',DOCS+'/upload/iblock/353/npmk91b300hyfutjwyhq483d7nlcvseu/AD34R1_notice_initiation.pdf',
          '1442d2432861ef829cd6a25481791e708b7fe59050a9b3fbde3595854531c19a',
          'd903f641dc3f50c08fe2b06a3cf5c9c81d61ae9d099479e9978ea3ec3be2a8c5'),
 '11136':(DOCS+'/documents/456/11136/',DOCS+'/upload/iblock/23d/dvujbitgw51eyr43a42benyvmfocw491/resh-21-kop.pdf',
          '79f0dd3745d5c8d40b45663a3429885bb922e1e2155d9c7d32a74f86396efd3e',
          '89927d7690a54a3f409c1af24811ced49403034d2099a6f4cb4666c1e5d86cf6')
}
LABELS={'11066':'АД-32 · алюминиевая посуда из Китая, опубликован доклад',
        '11142':'АД-34 · меламин из Китая, начато повторное расследование',
        '11136':'Суд ЕАЭС · плата за обращение в суд, к сумме ввоза не относится',
        'tech':'ФНС · ссылка на приказ Минпромторга № 5366 от 13.10.2026'}
ALLOWED=('same','noData','review')

def select(rows,acts):
    result={}
    for key,(meta,bulletin) in REFERENCE.items():
        if key in acts and digest(acts[key])==meta:result['eec-'+key]=key
        if bulletin and key in rows and digest(rows[key])==bulletin:result['protect-'+key]=key
    return result

def projection(flags,related):
    pairs={}
    for name in sorted(flags):
        if name not in related:continue
        key=related[name]
        if key in CARDS and name in ('eec-'+key,'protect-'+key) and (name.startswith('eec-')or REFERENCE[key][1]):
            pairs.setdefault(key,[]).append(name.split('-')[0])
    return dict(count=len(flags),pairs=pairs)

def file(home,log):
    return P(home)/'runs'/('topics-'+digest(log['steps']['trade'])+'.json')

def validate_map(found,log):
    mark=log['steps']['trade']
    require(type(found)is dict and set(found)=={'count','pairs'} and type(found['count'])is int
            and 0<=found['count']<=100000 and type(found['pairs'])is dict and
            set(found['pairs'])<=set(CARDS),ERR)
    if mark['state']=='review':require(found['count']>0,ERR)
    else:require(found['count']==0,ERR)
    for k,flags in found['pairs'].items():
        require(flags==['eec']or REFERENCE[k][1] and flags in (['protect'],['eec','protect']),ERR)
    require(sum(map(len,found['pairs'].values()))<=found['count'],ERR)
    return found

def remember(home,job,log):
    if log['steps']['trade']['state']=='review':
        found=projection(job.trade_alerts,job.trade_references)
    else:found=projection([], {})
    record=dict(evidence=log['steps']['trade']['evidence'],day=log['day'],group=validate_map(found,log))
    put(file(home,log),record,immutable=True,private=True)

def previous(home,log):
    fp=file(home,log)
    if not fp.exists():return None
    require(fp.is_file()and not fp.is_symlink()and 0<fp.stat().st_size<=1600,ERR)
    row=read(fp)
    require(type(row)is dict and set(row)=={'evidence','day','group'}and row['day']==log['day']
            and row['evidence']==log['steps']['trade']['evidence'],ERR)
    return validate_map(row['group'],log)

def fns(raw):
    from .sources import dom,label
    page=dom(raw)
    titles=page.xpath('//h1')
    root=page.xpath('//div[contains(concat(" ",normalize-space(@class)," ")," page-content__center ")]')
    require(len(titles)==len(root)==1,ERR)
    urls=root[0].xpath('.//a[contains(@href,"publication.pravo.gov.ru")]')
    require(len(urls)==1,ERR)
    href=urls[0].get('href')
    # The tax service links to HTTP. Only check the displayed identifier.
    # Never follow a received href or perform an insecure request.
    require(href in (PRAVO,PRAVO.replace('https://','http://')),ERR)
    require(digest([label(titles[0]),label(urls[0]),PRAVO])==FINGER,ERR)

def card(k,raw):
    from .sources import dom,label
    page=dom(raw);url,pdf,expected,_=CARDS[k]
    props={}
    for e in page.xpath('//div[contains(concat(" ",normalize-space(@class)," ")," _title ")]'):
        title=label(e);row=label(e.getparent())
        require(title and title not in props and row.startswith(title+' '),ERR)
        props[title]=row[len(title):].strip()
    links={urllib.parse.urljoin(url,s)for s in page.xpath('//a/@href')
            if '/upload/'in s or '.pdf'in s.lower()}
    require(digest(props)==expected and links=={pdf},ERR)

def compare(k,fetch,pause):
    if k=='tech':
        fns(fetch(FNS,12,1_000_000))
        return FINGER
    url,pdf,_,expected=CARDS[k]
    card(k,fetch(url,12,1_000_000))
    pause(0.8)
    data=fetch(pdf,18,2_000_000)
    require(data.startswith(b'%PDF') and sha(data)==expected,ERR)
    return expected

def check(item,log):
    require(type(item)is dict and set(item)=={'applied','group','at','steps','evidence','results'}and
            item['applied']is False and item['evidence']==log['steps']['trade']['evidence'] and
            item['steps']==digest(log['steps']) and dl.at_day(item['at'])==log['day'] and
            item['at']>=log['steps']['trade']['checked'],ERR)
    validate_map(item['group'],log)
    results=item['results']
    require(type(results)is dict and set(results)==set(LABELS),ERR)
    for key,result in results.items():
        require(type(result)is dict and set(result)=={'state','digest'}and result['state'] in ALLOWED,ERR)
        expected=FINGER if key=='tech'else CARDS[key][3]
        require(result['digest']==(expected if result['state']=='same'else None),ERR)
    return item

def proof_file(home,log):
    return P(home)/'runs'/('notice-check-'+digest(log)+'.json')

def observe(home,log,fetch,pause,now):
    group=previous(home,log)
    if group is None:return None
    results={};receipts={}
    base=P(home)/'runs'/'notice-bytes'
    base.mkdir(parents=True,exist_ok=True)
    for k in LABELS:
        captured={}
        def record(u,seconds,limit):
            body=fetch(u,seconds,limit)
            require(type(body)is bytes and 0<len(body)<=limit,ERR)
            captured[u]=body
            return body
        if results:pause(0.8)
        try:
            answer=compare(k,record,pause)
            state='same'
        except (ValueError,KeyError,TypeError,IndexError,AttributeError):
            answer=None;state='review'
        except Exception:
            answer=None;state='noData'
        results[k]=dict(state=state,digest=answer)
        if state=='same':
            receipts[k]={}
            for i,(u,body) in enumerate(captured.items()):
                fp=base/sha(body)
                if not fp.exists():put(fp,body,immutable=True,private=True)
                require(fp.is_file()and not fp.is_symlink()and fp.stat().st_size==len(body)and sha(fp.read_bytes())==sha(body),ERR)
                receipts[k][str(i)]=[sha(u.encode()),sha(body)]
    item=dict(applied=False,group=group,at=now(),steps=digest(log['steps']),
              evidence=log['steps']['trade']['evidence'],results=results)
    check(item,log)
    put(proof_file(home,log),{'summary':item,'receipts':receipts},immutable=True,private=True)
    return item

def validate(home,log,claim):
    group=previous(home,log)
    if group is None:
        require(claim is None and not proof_file(home,log).exists(),ERR)
        return
    check(claim,log)
    fp=proof_file(home,log)
    require(fp.is_file()and not fp.is_symlink()and 0<fp.stat().st_size<=6300,ERR)
    saved=read(fp)
    require(type(saved)is dict and set(saved)=={'summary','receipts'}and claim['group']==group
            and saved['summary']==claim and type(saved['receipts'])is dict,ERR)
    expected={k for k,r in claim['results'].items()if r['state']=='same'}
    require(set(saved['receipts'])==expected,ERR)
    for k in sorted(expected):
        receipts=saved['receipts'][k]
        require(type(receipts)is dict and set(receipts)==({'0'}if k=='tech'else{'0','1'}),ERR)
        pos=[]
        def replay(url,seconds,limit):
            entry=receipts[str(len(pos))];pos.append(url)
            require(type(entry)is list and len(entry)==2 and entry[0]==sha(url.encode())
                and type(entry[1])is str and dl.HEX.fullmatch(entry[1]),ERR)
            loc=P(home)/'runs'/'notice-bytes'/entry[1]
            require(loc.is_file()and not loc.is_symlink()and 0<loc.stat().st_size<=limit,ERR)
            raw=loc.read_bytes()
            require(sha(raw)==entry[1],ERR)
            return raw
        require(compare(k,replay,lambda *_:None)==claim['results'][k]['digest']and len(pos)==len(receipts),ERR)

def summary(item):
    found=item['group'];n=found['count'];keys=found['pairs']
    m=sum(map(len,keys.values()))
    out=['','### Проверьте документы ЕАЭС и ссылку ФНС','',
         'Это дополнительная проверка. Ставки в калькуляторе от неё не меняются.']
    if n:out.append(f'Защита рынка · отметок {n}, из них {m} связаны с контрольными карточками ({len(keys)}). Прочих отметок {n-m}.')
    status={'same':'ссылка совпала','noData':'не получено','review':'перепроверить источник'}
    for k,result in item['results'].items():
        label='карточка и PDF совпали' if k!='tech'and result['state']=='same'else status[result['state']]
        url=FNS if k=='tech' else CARDS[k][0]
        out.append(f'- [{LABELS[k]}]({url}) · {label}.')
    return out
