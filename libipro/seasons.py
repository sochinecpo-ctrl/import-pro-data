"""Pin dated EEC ranges and the individual issue of the sugar monitoring sheet.
The documents are evidence, not a way of switching to a new code or rate.
"""
from __future__ import annotations
from .core import *

PIN='993d893860564247b0e5cb9e2ed7c7cf42347fff908297093975510ef428b57f'

def observed_month(when):
    # Reference month -> month of notification -> month of application.
    prev=shift(day(when)[:8]+'01',-1)
    return shift(prev[:8]+'01',-1)[:7]

def index():
    data=read(ROOT/'data/calendar272.json.gz')
    require(digest(data)==PIN,'Календарь тарифных условий изменился. Нужна повторная сверка.')
    months,files,codes=data['months'],data['files'],data['codes']
    require(len(months)==len(files)==len({r[1] for r in files})==len({r[4][0] for r in files})==14,
            'Сверьте перечень ежемесячных публикаций.')
    require(len(codes)==120 and sum(len(r)==5 for r in codes.values())==85,
            'Перепроверьте сезонные позиции.')
    require(set(data['outcomes'])==set(codes) and set(months)=={r[-1] for r in files},'Условия не полны.')
    for file,h,n,pages,urls,kind,key in files:
        x=months[key];obs=observed_month(key+'-01')
        require(kind=='calendar' and n>0 and pages==1 and file=='calendar/'+obs+'.pdf' and len(urls)==1
                and official(urls[0]).startswith('https://eec.eaeunion.org/') and urls[0].lower().endswith('.pdf')
                and x['link']==urls[0] and x['sha']==h and x['forMonth']==obs and x['ok'] is True
                and type(x['usd']) is int and x['usd']>0,'Неверный месяц или цена публикации ЕЭК.')
    return data

def _report(data,when):
    key=day(when)[:7]
    item=data['months'].get(key)
    require(item is not None,'Для месяца расчёта не подтверждена публикация ЕЭК о сахаре-сырце.')
    return {'month':key,'reference':item['forMonth'],'cents':item['usd'],'document':item['sha'],'digest':PIN,'changed':[]}

def expected(when):
    return _report(index(),when)

def inspect(client,alert,when):
    data=index();key=day(when)[:7]
    if key not in data['months']:
        alert('sugar-'+key,'Нужна новая публикация ЕЭК о сахаре-сырце',
              'Нет подтверждённой цены за '+observed_month(when)+'. '+data['monitor'])
        return {'month':key,'reference':observed_month(when),'changed':['missing']}
    out=_report(data,when)
    paper=next(x for x in data['files'] if x[-1]==key)
    url=paper[4][0]
    row=client.get(url)
    require(row.url==url and row.status in (200,304),'Не получен документ о цене сахара-сырца.')
    model=row.read()
    require(len(model)==row.size and sha(model)==row.sha and model.startswith(b'%PDF-') and b'%%EOF' in model[-4096:],
            'Повреждён документ о цене сахара-сырца за '+out['reference'])
    if row.sha!=out['document'] or row.size!=paper[2]:
        out['changed'].append(key)
        alert('sugar-'+key,'Изменилась публикация ЕЭК о цене сахара-сырца',
              'Проверьте данные за '+out['reference']+' и месяц применения. '+url)
    return out

def confirm(db,lookup):
    data=index()
    out=_report(data,db['asOf'])
    require(db.get('sourceIndex',{}).get('sources',{}).get('sugar')==out,
            'Не подтверждены месяц применения, цена или публикация ЕЭК.')
    require(lookup.get(data['months'][out['month']]['link'])==out['document'],
            'Нет проверенной копии ЕЭК за '+out['reference'])
    return True

