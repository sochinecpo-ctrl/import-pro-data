"""Pin every trade-defense case to the official card, Russian text and attachments.

A verified document can still require interpretation. No rates or applicability
are inferred from titles, file names or the dates on these cards.
"""
from __future__ import annotations
from collections import defaultdict
import datetime as dt
import re
import urllib.parse
from .core import ROOT, P, day, digest, official, read, require, Refuse
from .sources import dom,label
from .tariff import check_pdf

PATH = ROOT / 'data/remedies271.json.gz'
PIN = '489f4e836e7e861d0360b8c58e53a1f54f75338cfa701dc32f35b400b05578d2'
SITE = 'https://docs.eaeunion.org/'
KEYS = {
    'Вид документа':'kind', 'Короткий заголовок документа':'short',
    'Полный заголовок документа':'subject','Номер документа':'number',
    'Дата принятия документа':'adopted','Дата опубликования':'published',
    'Дата вступления в силу':'start','Дата окончания действия документа':'end',
    'Комментарий':'condition',
}
def _fact(b):
    require(b and len(b)<=3500,'Пустой или неожиданный реквизит решения ЕЭК')
    return b

def card(url,body):
    """Compare stable visible fields, not counters, scripts or an anonymous page ID."""
    require(re.fullmatch(r'https://docs\.eaeunion\.org/documents/\d+/\d+/',official(url)),'Карточка расположена вне раздела решений ЕЭК')
    tree=dom(body)
    data={}
    for n in tree.xpath('//div[contains(concat(" ",normalize-space(@class)," ")," _title ")]'):
        name=label(n)
        if name not in KEYS:continue
        field=KEYS[name]
        text=label(n.getparent())
        require(field not in data and text.startswith(name),'Повтор или ошибка реквизита ЕЭК · '+name)
        value=_fact(text[len(name):].strip())
        if field in ('adopted','published','start','end'):
            try:value=dt.datetime.strptime(value,'%d.%m.%Y').date().isoformat()
            except ValueError as exc:raise Refuse('Не читается дата · '+name)from exc
        data[field]=value
    require({'kind','short','number','subject','adopted','published'}<=set(data),'Нет реквизитов акта на карточке ЕЭК')
    require(day(data['adopted'])<=day(data['published']) and data['number']in data['short'],'Сверьте номер и дату акта')
    docs=[]
    for a in tree.xpath('//a[@href]'):
        if label(a)!='Рус':continue
        u=urllib.parse.urljoin(url,a.attrib['href'])
        path=urllib.parse.urlsplit(u)
        if not path.path.startswith('/upload/'):continue
        if not path.path.lower().endswith(('.pdf','.html','.htm')):continue
        require(official(u).startswith(SITE+'upload/') and not path.query and u not in docs,'Подмена или дубль русского файла ЕЭК')
        docs.append(u)
    require(docs,'В карточке меры защиты нет официального русского файла')
    return data,sorted(docs)

def mapping(db):
    inverse=defaultdict(list)
    for k,m in db['measures'].items():
        if m['kind']!='trade-defense':continue
        for key in m['docs']:
            if key=='registry':continue
            require(key.startswith('remedy')and key in db['documents'],'Утерян документ меры '+k)
            inverse[key].append(k)
    return {k:sorted(v)for k,v in inverse.items()}

def lock(db):
    data=read(PATH)
    require(digest(data)==PIN,'Контрольный перечень документов по защитным мерам изменён. Проверьте обновление программы.')
    records=data['decisions']
    require({k:v['cases'] for k,v in records.items()}==mapping(db),'Состав решений не соответствует карточкам мер защиты')
    require(all(v['original']==db['documents'][k]['url'] for k,v in records.items()),'В карточке заменена ссылка на решение')
    return data

def check_file(f):
    if f.url.lower().endswith('.pdf'):check_pdf(f.path)
    else:
        body=f.read()
        require(len(body)>900 and b'<html' in body[:2000].lower() and b'</html>' in body[-2000:].lower(),'Повреждён HTML решения')
        require(b'<script'not in body.lower(),'Нужна новая проверка формата решения ЕЭК')

def expected(data):
    ids=data['decisions']
    return {'cards':len(ids),'files':sum(len(v['files'])for v in ids.values()),'digest':digest(data)}
def inspect(client,db,alert):
    """Do not claim a match after a missing, substituted or structurally changed document."""
    pinned=lock(db)
    entries=pinned['decisions']
    pages=client.batch([item['url'] for item in entries.values()])
    pending={}
    changed=set()
    for k,entry in entries.items():
        url=entry['url']
        page=pages[url]
        require(page.url==url,'Вместо карточки получен другой адрес')
        props,bodies=card(url,page.read())
        if entry['fields']!=props or sorted(f['url']for f in entry['files'])!=bodies:
            alert('remedy-card-'+k,'Изменилась карточка или список приложений ЕЭК',entry['fields']['short'],[k])
            changed.add(k)
        # Recheck the approved files only. A new arbitrary href is never followed.
        for f in entry['files']:
            require(f['url']not in pending,'Повтор ссылки на тексты мер защиты')
            pending[f['url']]=(k,f)
    material=client.batch(list(pending))
    for url,(k,meta) in pending.items():
        f=material[url]
        require(f.url==url,'Вместо решения получен другой адрес')
        check_file(f)
        if f.sha!=meta['sha'] or f.size!=meta['bytes']:
            alert('remedy-file-'+k,'Изменены байты решения или приложения',entries[k]['fields']['short'],[k])
            changed.add(k)
    return {**expected(pinned),'changed':sorted(changed)}

def cross_check(db,lookup):
    """At publication time, bind each required URL and each pinned file to a receipt."""
    data=lock(db)
    section=db['sourceIndex']['sources']['defense'].get('remedies')
    require(section=={**expected(data),'changed':[]},'Нет полной сверки защитных мер или есть изменения')
    for key,item in data['decisions'].items():
        require(item['url']in lookup,'Не получена карточка ЕЭК · '+key)
        for node in item['files']:
            require(lookup.get(node['url'])==node['sha'],'Не подтверждён файл меры защиты · '+key)
    return True

# Kept separate because the new measure is not in the dated list of active cases.
FUTURE_PIN = '780e418481ea831cf31e01b952c1746e0d952af22b9add46c906a6185b548313'
def forthcoming():
    notice=read(ROOT/'data/tyres271.json')
    require(digest(notice)==FUTURE_PIN,'Изменены данные дополнительного решения о шинах')
    return notice

def scheduled(client):
    rec=forthcoming()
    page=client.get(rec['url'])
    props,links=card(page.url,page.read())
    require(page.url==rec['url'] and props==rec['fields'] and links==[f['url']for f in rec['files']],'Проверьте обновление решения № 167')
    for f in rec['files']:
        value=client.get(f['url'])
        check_file(value)
        require(value.url==f['url'] and value.sha==f['sha'] and value.size==f['bytes'],'Файл решения № 167 изменился')
    return FUTURE_PIN

def fill_dates(db):
    """Update a NEW draft only. Do not recast historical publication dates as adoption dates."""
    for ident,row in lock(db)['decisions'].items():
        fields=row['fields']
        db['documents'][ident].update(adopted=fields['adopted'],published=fields['published'])

def dates_match(db):
    for ident,row in lock(db)['decisions'].items():
        doc=db['documents'][ident]
        require(all(doc.get(k)==row['fields'][k] for k in ('adopted','published')),'Не подтверждено принятие или публикация акта · '+ident)
    return True

def schedule_confirm(db,lookup):
    x=forthcoming()
    require(db['sourceIndex']['sources']['defense'].get('futureAct')==FUTURE_PIN and x['url']in lookup and all(lookup.get(f['url'])==f['sha'] for f in x['files']),'Отсутствует источник по грузовым шинам')
    return dates_match(db)

