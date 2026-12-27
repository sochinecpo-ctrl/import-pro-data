"""A newly listed restriction is not automatically an effective one.

Use only reviewed, dated EEC publications with an exact one-to-two change of links.
Until the start day, retain the previous text and separately check all future files.
No new obligation is inferred. Any unrecognised change or first active day closes the gate.
"""
from __future__ import annotations
from .core import *
from .sources import URLS,label,dom,iso,absolute
from .tariff import check_pdf
BOOK=ROOT/'data/announcements.json'
def when(day_of,p):
    return 'pending' if day(day_of)<day(p['from'])else'review'
def new_index(p,locks):
    r=set(locks['nt'][p['section']]);r.remove(locks['sections'][p['section']]['url'])
    return sorted(r|{p['act'],p['sectionURL']})
def verified(day_of,locks,config=None):
    conf=read(BOOK)if config is None else config
    require(set(conf)=={'schema','upcoming'}and conf['schema']==SCHEMA and isinstance(conf['upcoming'],list),'Неизвестный формат календаря')
    result={};ids=set()
    for p in conf['upcoming']:
        require(set(p)=={'id','section','act','sectionURL','oldRow','newRow','seen','from','sectionSHA','pdfSHA'},'Не все поля календаря переданы')
        k=p['section'];uid=p['id']
        require(k in locks['nt']and k in locks['sections'] and k not in result and uid not in ids and uid in locks['acts'],'Нет исходной строки перечня или повтор записи')
        a=locks['acts'][uid]
        require(re.search(r'\bраздел '+re.escape(k)+r' перечня товаров\b',a['name'])and a['title']=='Решение Коллегии ЕЭК № '+a['number'],'Другая мера в решении')
        require(official(p['act']).startswith('https://docs.eaeunion.org/upload/iblock/')and official(p['sectionURL']).startswith('https://eec.eaeunion.org/upload/medialibrary/')and all(p[tag].endswith('.pdf') for tag in ('act','sectionURL')),'Источник будущего решения')
        require(all(re.fullmatch('[a-f0-9]{64}',p[tag])for tag in ('pdfSHA','sectionSHA')),'Неверный отпечаток документа')
        require(digest(locks['nt'][k])==p['oldRow'] and locks['sections'][k]['url']in locks['nt'][k]and len(new_index(p,locks))==len(locks['nt'][k])+1 and digest(new_index(p,locks))==p['newRow'],'Несовпадение строки с перечнем')
        # Only the reviewed clause in §2 ("30 календарных дней"). Never generalise to other acts.
        require(day(a['adopted'])<=day(a['published'])<=day(p['seen'])<day(p['from'])and shift(a['published'],30)==p['from']and a['start'] in (None,p['from']),'Срок решения не соответствует пункту 2')
        result[k]=p;ids.add(uid)
    return {k:p for k,p in result.items() if p['seen']<=day(day_of)}
def card(raw_html,p,locks):
    root=dom(raw_html)
    source=locks['acts'][p['id']]
    fields={
        'Полный заголовок документа':source['name'],'Короткий заголовок документа':source['title'],
        'Номер документа':source['number'],'Дата опубликования':ru(source['published']),
        'Дата принятия документа':ru(source['adopted']),'Дата вступления в силу':ru(p['from'])}
    seen=set()
    for node in root.xpath('//div[contains(concat(" ",normalize-space(@class)," ")," _title ")]'):
        name=label(node)
        if name not in fields:continue
        parent=label(node.getparent())
        require(name not in seen and parent==name+' '+fields[name],'Карточка расходится с решением · '+name)
        seen.add(name)
    require(set(fields)==seen,'Изменены поля карточки нетарифной меры')
    require(any(absolute(a,source['url'])==p['act'] for a in root.xpath('//a/@href') if a.lower().endswith('.pdf')),'В карточке нет подписанного оригинала')
    return iso(fields['Дата вступления в силу'])
def proof(p,locks,day_of,card_sha):
    key=p['id'];a=locks['acts'][key]
    return {**p,'url':a['url'],'number':a['number'],'adopted':a['adopted'],'published':a['published'],'cardSHA':card_sha,'state':when(day_of,p)}
def collect(task,rows):
    day_of=task.date;base=task.known
    plans=verified(day_of,base);proofs={}
    for k,p in plans.items():
        if digest(rows.get(k))!=p['newRow']:
            task.alert('nt-'+k,'Перечень не совпадает с опубликованной редакцией','Перечень ЕЭК '+k,['nt'+k])
            continue
        page=base['acts'][p['id']]['url'];resources=task.client.batch([page,p['act'],p['sectionURL']])
        for url,expected in [(p['act'],p['pdfSHA']),(p['sectionURL'],p['sectionSHA'])]:
            f=resources[url];check_pdf(f.path)
            require(f.sha==expected and checksum(f.path)==expected,'Изменился исходный документ будущей меры '+k)
        src=resources[page]
        card(src.read(),p,base)
        proofs[k]=proof(p,base,day_of,src.sha)
        if proofs[k]['state']!='pending':
            task.alert('nt-'+k,'Наступил срок новой редакции перечня. Подтвердите состав и исключения.','Перечень ЕЭК '+k,['nt'+k])
    return proofs
def validate(db,receipts):
    """Check all six receipts plus the existing text and index before publication."""
    date=db['asOf'];base=read(ROOT/'data/published-locks.json.gz')
    required=verified(date,base)
    s=db['sourceIndex']['sources']['restrictions']
    received=s.get('forthcoming',{})
    known=base['nt'].copy();alerts=db['sourceIndex']['alerts']
    require(s.get('index')==receipts.get(URLS['nt'])and s.get('index'),'Не сверено оглавление нетарифных мер')
    require(set(received)<=set(required),'Внеплановое изменение перечня')
    for k,p in required.items():
        if 'nt-'+k in alerts:continue
        rec=received.get(k)
        require(rec and when(date,p)=='pending'and rec==proof(p,base,date,receipts.get(base['acts'][p['id']]['url']))and rec['cardSHA'],'Не подтверждён календарь раздела '+k)
        before=base['sections'][k]
        require(receipts.get(before['url'])==before['sha'] and receipts.get(p['act'])==p['pdfSHA'] and receipts.get(p['sectionURL'])==p['sectionSHA'],'Не все документы раздела '+k+' проверены')
        known[k]=new_index(p,base)
    require(s['digest']==digest(known)or any(key.startswith('nt-')for key in alerts),'Не подтверждено изменение перечня')
    return received
def brief(db):
    obj=db['sourceIndex']['sources']
    if not isinstance(obj,dict):return []
    return [[k,x['number'],x['from']] for k,x in obj.get('restrictions',{}).get('forthcoming',{}).items()if x['state']=='pending']
