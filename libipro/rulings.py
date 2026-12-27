"""Second-source verification for independently reviewed unconditional ETT rate changes."""
from __future__ import annotations
from .core import *
from .model import document
from .tariff import layout,clean
from .sources import api,dom,eec_page,iso,label
import argparse,sys
HASH=r'[a-f0-9]{64}'
RATE=r'(?:0|[1-9][0-9]?|100)(?:\.[0-9]{1,6})?%'
BOOK=ROOT/'data/duty-reviews.json'
LINK=r'https://docs\.eaeunion\.org/upload/iblock/[a-zA-Z0-9_/.%~-]+\.pdf'
METAFIELDS={'id','file','fileHash','metaHash','published','scope','reviewer','reviewed','through','lines'}
FIELDS={'code','from','to','chapterHash','page'}
def plan():
    x=read(BOOK)
    require(set(x)=={'schema','decisions'}and x['schema']==SCHEMA and isinstance(x['decisions'],list)and len(x['decisions'])<=150,'Формат проверок решений')
    for decision in x['decisions']:
        shape(decision)
        require(not decision['reviewer'].startswith(('TEST','DRAFT'))and decision['id']!='999999999','Учебное решение не публикуется')
    return x['decisions']
def shape(p):
    require(isinstance(p,dict)and set(p)==METAFIELDS,'Неполная проверка решения')
    require(re.fullmatch(r'[1-9][0-9]{0,14}',str(p['id']))and type(p['id'])is str,'Номер карточки')
    require(re.fullmatch(LINK,official(p['file']),re.I)and not any(x in urllib.parse.unquote(p['file']) for x in ('?', '#','\\','..')),'Требуется исходный PDF ЕЭК')
    require(all(re.fullmatch(HASH,p[k])for k in ('fileHash','metaHash')),'Нет отпечатка решения')
    require(p['scope']=='only-listed-base-duties'and isinstance(p['reviewer'],str) and re.fullmatch(r'[A-Z0-9][A-Z0-9_-]{2,36}',p['reviewer'])and p['reviewer']not in ('AUTO','NONE','SYSTEM','UNKNOWN','PLACEHOLDER'),'Нет явного правового заключения о составе изменения')
    require(0<len(p['lines'])<=200 and isinstance(p['lines'],list),'Не перечислены строки решения')
    seen=set()
    for l in p['lines']:
        require(isinstance(l,dict)and set(l)==FIELDS,'Формат строки проверки')
        k=code(l['code']);require(k not in seen,'Код повторяется в решении');seen.add(k)
        require(re.fullmatch(HASH,l['chapterHash'])and type(l['page'])is int and 1<=l['page']<=550,'Проверьте главу и страницу приложения')
        require(all(re.fullmatch(RATE,l[x])and number(l[x][:-1])<=100 for x in ('from','to'))and number(l['from'][:-1])!=number(l['to'][:-1]),'Поддерживается только изменение простой процентной ставки')
    return seen
def check_rows(p,pages):
    """Only explicit two-column rows, never guess which number belongs to which code."""
    shape(p)
    found=extract_pairs(pages)
    desired={v['code']:(v['page'],number(v['to'][:-1]))for v in p['lines']}
    require(found==desired,'В решении ЕЭК другие коды, ставки или номера страниц')
    return True
def extract_pairs(pages):
    found={}
    for i,block in enumerate(pages,1):
        for line in block.splitlines():
            s=clean(line)
            # If a ten-digit code occurs outside a simple code/rate pair, no automatic match.
            codes=re.findall(r'(?<![0-9])([0-9]{4} ?[0-9]{2} ?[0-9]{3} ?[0-9])(?![0-9])',s)
            if not codes:continue
            hit=re.fullmatch(r'([0-9]{4} ?[0-9]{2} ?[0-9]{3} ?[0-9]) ([0-9]{1,3}(?:[.,][0-9]+)?) ?%?',s)
            require(hit and len(codes)==1,'В решении есть неоднозначная строка или условная ставка')
            k=hit[1].replace(' ',''); require(k not in found,'Код встречается больше одного раза в акте')
            found[k]=(i,number(hit[2]))
    require(found,'В документе нет однозначных строк с кодом и ставкой')
    return found
def previous_proofs(db):
    s=db.get('sourceIndex',{}).get('sources',{})
    return s.get('duties',{})if isinstance(s,dict)else{}
def verify(db,prior,a,p,card_hash,index_hash):
    """Do not modify a rate. Require exact agreement of the legal text, index, edition, prior row and current tariff."""
    shape(p);d=day(db['asOf']);key=p['id']
    require(digest(a)==p['metaHash']and re.fullmatch(HASH,card_hash)and re.fullmatch(HASH,index_hash),'Карточка, индекс или реквизиты решения отличаются от согласованных')
    require(re.fullmatch('https://docs[.]eaeunion[.]org/documents/[0-9]+/'+key+'/',official(a['url'])),'Чужая карточка')
    require(re.fullmatch(r'Решение (?:Коллегии|Совета) ЕЭК № [0-9]+',a['title']) and a['number']==a['title'].split()[-1],'Несогласованные вид и номер акта')
    subject=a['name'].lower()
    require('ставк'in subject and 'ввозн'in subject and 'пошлин'in subject and 'тариф'in subject and
        not re.search('антидемп|защит|специал|компенсац|преференц|квот|льгот|исключен|изъят|времен|сноск|ограничен|классификац|номенклатур|происхожден|запрет|тарифн.{0,4} регул',subject),'Акт затрагивает дополнительные условия')
    require(day(a['adopted'])<=day(a['published'])==day(p['published'])<=day(a['start'])<=d,'Нет достоверной даты действия')
    require(a['published']<=day(p['reviewed'])<=d<=day(p['through']),'Проверка вне своего интервала')
    for line in p['lines']:
        k=line['code'];g='gr'+k[:2]
        x=prior['items'].get(k);y=db['items'].get(k)
        require(x and y and x['name']==y['name']and all(len(t['rates'])==1 and not t.get('notes')and not t.get('checks')and not t.get('hold') for t in (x,y)),'Код изменился или требует условий '+k)
        old=x['rates'][0];new=y['rates'][0]
        require(all(z['scope']=='observation'and z['priority']==0 and z['origin']==['*'] and z['kind']=='duty' for z in (old,new)),'Ожидалась базовая ставка')
        require(new['value']==line['to']and db['documents'][g]['sha256']==line['chapterHash'],'ЕТТ расходится с решением '+k)
        if old['value']!=new['value']:
            require(prior['asOf']<a['start']and old['value']==line['from']and prior['documents'][g]['sha256']!=line['chapterHash'],'Изменение не подтверждено новой группой и датой')
        else:
            prev=previous_proofs(prior).get(key)
            require(prev and prev['decision']==a and prev['plan']['fileHash']==p['fileHash'] and 'duty'+key in old['docs'],'Неизвестный ранее переход ставки')
    return {'plan':p,'decision':a,'cardHash':card_hash,'indexHash':index_hash}
def source_index(client,p):
    start=day(p['published'])
    r=client.get(api(start,start,1))
    total,rows=eec_page(r.read(),1)
    # One verified day, one exact response, no assumptions about pagination.
    require(1<=total<=100 and len(rows)==total and p['id']in rows,'Требуется ручная сверка дневного списка ЕЭК')
    require(all(row.get('published')==start for row in rows.values()),'Индекс содержит другую дату публикации. Подтверждение остановлено.')
    return rows[p['id']],r
def card_date(index,raw):
    """Match the public card even if the publication feed has no start field.
    Only the same unqualified decision may be sent to a reviewer. No inference
    from publication dates or comments and no implicit elevation to approved."""
    required={
        'Полный заголовок документа':index.get('name'),
        'Номер документа':index.get('number'),
        'Короткий заголовок документа':index.get('title'),
        'Дата принятия документа':ru(day(index.get('adopted'))),
        'Дата опубликования':ru(day(index.get('published'))),
    }
    fields={}
    for el in dom(raw).xpath('//div[contains(concat(" ",normalize-space(@class)," ")," _title ")]'):
        k=label(el); text=label(el.getparent())
        if k not in required and k not in ('Дата вступления в силу','Комментарий'):continue
        require(k not in fields and text.startswith(k),'Повторные или нераспознанные реквизиты решения')
        fields[k]=text[len(k):].strip()
    require(all(v and fields.get(k)==clean(v) for k,v in required.items()),'Карточка не соответствует официальному указателю ЕЭК')
    require(not index.get('startText') and not fields.get('Комментарий'),'Особые условия действия решения требуют проверки специалиста')
    start=iso(fields.get('Дата вступления в силу'))
    require(index['adopted']<=index['published']<=start and index.get('start') in (start,None),'Сроки решения не согласованы с карточкой')
    return dict(index,start=start)
def link_present(card,url,pdf):
    links={urllib.parse.urljoin(url,v)for v in dom(card).xpath('//a/@href') if v}
    require(pdf in links,'Подтверждённый PDF не найден в карточке решения')
def apply(client,prior,db,issues,plans=None):
    """Collect independently for each approval and re-check it every day. Empty book = no bypass."""
    plans=plan() if plans is None else plans
    proofs={};claimed=set();pending=[]
    for p in plans:
        keys=shape(p);k=p['id']
        require(not keys.intersection(claimed)and k not in proofs,'Повторное заключение')
        claimed.update(keys)
        a,index=source_index(client,p)
        card=client.get(official(a['url']))
        a=card_date(a,card.read())
        require(digest(a)==p['metaHash'],'Метаданные решения изменились')
        link_present(card.read(),a['url'],p['file'])
        file=client.get(p['file']);require(file.sha==p['fileHash'] and checksum(file.path)==file.sha,'Иная редакция акта')
        check_rows(p,layout(file.path))
        proofs[k]=verify(db,prior,a,p,card.sha,index.sha)
        pending.append((p,a,file))
    # Never discard effective support simply by removing an entry from the list.
    for old in previous_proofs(prior).values():
        require({v['code']for v in old['plan']['lines']}<=claimed,'Нельзя снять контроль ранее подтверждённых ставок')
    for p,a,file in pending:
        k=p['id'];ref='duty'+k
        db['documents'][ref]=document(a['title']+' · действует с '+ru(a['start']),a['url'],adopted=a['adopted'],published=a['published'],received=file.receivedAt,checked=db['asOf'],evidence=p['file'],sha256=file.sha,locator='Страницы '+', '.join(map(str,sorted({v['page']for v in p['lines']}))))
        for l in p['lines']:
            code_id=l['code'];r=db['items'][code_id]['rates'][0]
            r['docs']=[ref,'gr'+code_id[:2]]
            issues.pop('tariff-'+code_id,None)
        issues.pop('eec-'+k,None)
    return proofs
def cross_check(db,prior,receipts):
    """The publishing process checks the authorized book separately from candidate metadata."""
    ps=previous_proofs(db);book=plan()
    require(len(book)==len(ps)and {p['id']:p for p in book}=={k:v['plan']for k,v in ps.items()},'Реестр решений отличается от действующего файла допуска')
    found=set()
    for i,t in ps.items():
        a=t['decision'];p=t['plan']
        require(t==verify(db,prior,a,p,t['cardHash'],t['indexHash']),'Изменена проверка решения')
        for u,h in ((a['url'],t['cardHash']),(p['file'],p['fileHash']),(api(p['published'],p['published'],1),t['indexHash'])):
            require(receipts.get(u)==h,'Нет квитанции для решения ЕЭК')
        d=db['documents']['duty'+i]
        require(d['url']==a['url'] and d['published']==a['published'] and d['adopted']==a['adopted'] and d['evidence']==p['file']and d['sha256']==p['fileHash'] and d['verification']=='file' and d['checkedOn']==db['asOf'],'Изменён документ в снимке')
        for row in p['lines']:
            k=row['code'];require(k not in found and db['items'][k]['rates'][0]['docs']==['duty'+i,'gr'+k[:2]],'Ссылка не соответствует акту')
            found.add(k)
    for old in previous_proofs(prior).values():require({x['code']for x in old['plan']['lines']}<=found,'Снято обязательное подтверждение')
    return found

def make_draft(client,db,prior,uid,published,pdf):
    """Build an *unsigned* proposal; this command never changes the allow-list or the data."""
    require(isinstance(uid,str)and re.fullmatch('[1-9][0-9]{0,14}',uid)and re.fullmatch(LINK,official(pdf),re.I),'Укажите ссылку на PDF из карточки ЕЭК')
    a,index=source_index(client,dict(id=uid,published=published))
    card=client.get(a['url']);a=card_date(a,card.read());link_present(card.read(),a['url'],pdf)
    f=client.get(pdf);pages=layout(f.path);pairs=extract_pairs(pages)
    drafts=[]
    for k,(page,rate)in sorted(pairs.items()):
        g='gr'+k[:2]
        require(k in prior['items'] and k in db['items'],'Решение содержит новый или удалённый код')
        value=db['items'][k]['rates'][0]['value']
        require(re.fullmatch(RATE,value)and number(value[:-1])==rate,'ЕТТ и публикация дают разные ставки '+k)
        old=prior['items'][k]['rates'][0]['value']
        if old==value:
            prev=previous_proofs(prior).get(uid,{})
            old=one((v['from']for v in prev.get('plan',{}).get('lines',[])if v['code']==k),'Нет предшествующего перехода ставки')
        drafts.append({'code':k,'from':old,'to':value,'chapterHash':db['documents'][g]['sha256'],'page':page})
    x=dict(id=uid,metaHash=digest(a),published=published,file=pdf,fileHash=f.sha,reviewer='DRAFT',reviewed=db['asOf'],
           through=db['asOf'],scope='only-listed-base-duties',lines=drafts)
    verify(db,prior,a,x,card.sha,index.sha)
    check_rows(x,pages)
    for k in ('reviewer','reviewed','through','scope'):x[k]=None
    return {'state':'unsigned','official':a,'decision':x}
def cli():
    p=argparse.ArgumentParser(description='Проект проверки изменения ставки из официального решения ЕЭК. Только чтение.')
    p.add_argument('--store',type=P,default=P('var'))
    p.add_argument('--candidate',required=True)
    p.add_argument('--act',required=True)
    p.add_argument('--published',required=True,type=day)
    p.add_argument('--pdf',required=True)
    p.add_argument('--out',required=True,type=P)
    a=p.parse_args()
    from .release import Store
    from .fetch import Download
    from .ledger import materialize
    require(a.out.resolve()!=BOOK.resolve()and not a.out.exists() and a.out.suffix=='.json','Нужен новый файл вне реестра проверки')
    s=Store(a.store)
    d,entry,current=s.examine(a.candidate)
    require(d['channel']=='open-data' and d['state']=='blocked' and d['date']==today(),'Для подготовки нужен заблокированный кандидат текущего дня из открытых источников')
    candidate=materialize(s.folder(a.candidate),entry['full'])
    result=make_draft(Download(a.store/'cache'),candidate,s.active(),a.act,a.published,a.pdf)
    require(s.current()==current,'Во время проверки активная редакция сменилась')
    put(a.out,json.dumps(result,ensure_ascii=False,indent=2)+'\n',immutable=True,private=True)
    print('Черновик без допуска. Сопоставьте все пункты решения и даты с исходным документом.')
if __name__=='__main__':
    try:cli()
    except (OSError,ValueError,TypeError,KeyError)as e:
        print('Черновик не создан. '+str(e)[:190],file=sys.stderr);sys.exit(2)
