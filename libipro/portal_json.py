"""Compare two representations of the publication catalogue. This is never a trusted release channel.

The public read-only interface is documented at http://publication.pravo.gov.ru/help .
Use fixed filters. No data from a response ever becomes a URL, command, HTML or rate.
Both representations use the same publisher and the same unencrypted transport.
"""
import re
import urllib.parse
from . import core as c
from . import portal as p

API = '/api/Documents?'
LAW = '82a8bf1c-3bc7-47ed-827f-7affd43a7f27'
AUTHOR = {'tax':'225698f1-cfbc-4e42-9caa-32f9f7403211', 'gov':'8005d8c9-4b6d-48d3-861a-2a37e69fccb3'}
KINDS = {'gov': {'fd5a8766-f6fd-4ac2-8fd9-66f414d314ac':'Постановление Правительства Российской Федерации',
                 '7ff5b3b5-3757-44f1-bb76-3766cabe3593':'Распоряжение Правительства Российской Федерации'},
         'tax': {LAW:'Федеральный закон'}}
GUID = re.compile('[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}')
LABEL = {'tax':'Налоговые законы', 'gov':'Акты Правительства'}
BAD = 'Не подтверждены состав или страницы указателя публикаций'
FORMATS = ('html','json')


def address(kind, d, page):
    c.require(kind in AUTHOR and p.num(page,1,32), BAD)
    prefix = 'Block=government' if kind=='gov' else 'DocumentTypes='+LAW
    term = '&Name='+urllib.parse.quote('Налогового кодекса') if kind=='tax' else ''
    return (API+prefix+'&PublishDateFrom='+c.ru(p.start(kind,c.day(d)))+'&PublishDateTo='+c.ru(d)
            +term+'&PageSize=200&Index='+str(page))


def allowed(path):
    c.require(path.startswith(API),BAD)
    query = urllib.parse.parse_qs(path[len(API):],keep_blank_values=True,strict_parsing=True,max_num_fields=6)
    kind = 'gov' if 'Block' in query else 'tax'
    d = c.day('-'.join(reversed(query['PublishDateTo'][0].split('.'))))
    c.require(path==address(kind,d,int(query['Index'][0])), BAD)


def iso(value):
    c.require(type(value)is str and value[10:]=='T00:00:00',BAD)
    return c.day(value[:10])


def row(item, kind, start, d):
    from .sources import domestic_topic
    c.require(type(item)is dict, BAD)
    n = item['eoNumber']
    published = iso(item['publishDateShort'])
    signed = iso(item['documentDate'])
    key = item['id']
    t = item['complexName']
    number = item['number']
    c.require(type(n)is str and start <= p.stamp(n)==published <= d and signed<=published
              and item['viewDate']==c.ru(published) and type(key)is str and GUID.fullmatch(key)
              and item['signatoryAuthorityId']==AUTHOR[kind] and item['documentTypeId'] in KINDS[kind]
              and p.num(item['pagesCount'],1,50000) and p.num(item['pdfFileLength'],1,2147483647)
              and type(number)is str and 0<len(number)<=64 and number.strip()==number
              and type(t)is str and 0<len(t)<=4050 and not re.search(r'[<>\x00-\x08\x0b\x0c\x0e-\x1f]',t)
              and type(item['title'])is str and len(item['title'])<=4100, BAD)
    name = ' '.join(t.split())
    head = KINDS[kind][item['documentTypeId']]+' от '+c.ru(signed)+' № '+number
    c.require(0<len(name)<=4000 and (name==head or name.startswith(head+' ')) and
              ' '.join(item['title'].replace('<br />',' ').split())==name and
              (kind!='tax' or 'налогового кодекса' in name.lower()),BAD)
    return n, key, [c.sha(name.encode()),domestic_topic(kind,name)]


def catalogue(kind,d,obtain):
    pages, titles, keys = [], {}, set()
    total = None
    start = p.start(kind,d)
    for page in range(1,33):
        raw = obtain(address(kind,d,page),p.LIMIT)
        c.require(type(raw)is bytes and 0<len(raw)<=p.LIMIT,BAD)
        data = c.decode(raw.decode('utf-8-sig'))
        p.fields(data,'items itemsTotalCount itemsPerPage currentPage pagesTotalCount')
        if total is None:
            total = data['itemsTotalCount']
        c.require(p.num(total,1,6400) and p.num(data['itemsTotalCount'],total,total)
                  and p.num(data['itemsPerPage'],200,200) and p.num(data['currentPage'],page,page)
                  and p.num(data['pagesTotalCount'],(total+199)//200,(total+199)//200)
                  and type(data['items'])is list and len(data['items'])==min(200,total-len(titles)),BAD)
        pages.append(c.sha(raw))
        for v in data['items']:
            n,key,proof = row(v,kind,start,d)
            c.require(n not in titles and key not in keys,BAD)
            titles[n]=proof
            keys.add(key)
        if len(titles)==total:
            return dict(pages=pages,titles=titles)
    raise c.Refuse(BAD)


def compare(kind,d,obtain,announce,room):
    """Require two *complete* matching lists. Allow at most one failed transport.
    On changed lists do not erase the conflict by reading just the last format twice.
    """
    label=LABEL[kind]
    prev=None
    formats=[]
    preferred='html'
    retried=False
    while len(formats)<3:
        try:
            load = catalogue if preferred=='json' else p.catalogue
            current=load(kind,d,obtain)
        except Exception as exc:
            why,transient=p.issue(exc)
            # An invalid date, a changed identity, a bad GUID or an HTTP refusal is
            # evidence, not an excuse to turn a rejected list into a successful one.
            if retried or not transient or not room() or len(formats)>1:
                raise
            retried=True
            preferred='json' if preferred=='html' else 'html'
            announce(label+' · '+why+'. Читаем весь список заново в формате '+preferred.upper()+'.')
            continue
        formats.append(preferred)
        if prev is not None and prev['titles']==current['titles']:
            pair=dict(scans=len(formats),previous=prev['pages'],matched=c.digest(current['titles']),formats=formats)
            return current,pair
        prev=current
        # If one format timed out, use a second full read of the surviving format.
        if not retried:
            preferred='json' if preferred=='html' else 'html'
    raise c.Refuse('Списки публикаций не совпадают')
