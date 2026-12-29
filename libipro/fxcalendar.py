"""A rolling CBR reference, separate from dated financial releases."""
from .core import day, shift, require, number
from . import sources as bank

SPAN=415
DAYS=400
CODES=('USD','EUR','CNY')

def dated(row,stamp):
    require(type(row) is dict and set(row)==set(CODES)|{'effective','date'} and
            row['date']==day(stamp) and shift(stamp,-15)<=day(row['effective'])<=stamp and
            all(type(row[k]) in (float,int) and 0<number(row[k])<100000 for k in CODES),
            'Не совпадают дата или курсы Банка России')
    return row

def check(calendar,row):
    end=day(row['date'])
    dated(row,end)
    first=shift(end,-(DAYS-1))
    require(type(calendar) is dict and set(calendar)=={'first','start','rows','currencies'} and
            calendar['start']==shift(end,-SPAN) and calendar['first']==first and
            calendar['currencies']==list(CODES),'Неверный период курсов ЦБ')
    data=calendar['rows']
    require(type(data) is list and 1<=len(data)<=SPAN+1,'Не получен календарь курсов')
    last=None
    for r in data:
        require(type(r) is list and len(r)==4 and calendar['start']<=day(r[0])<=end and
                (not last or last<r[0]<=shift(last,16)) and
                all(type(v) in (float,int) and 0<number(v)<100000 for v in r[1:]),
                'Пропуск, повтор или неверное значение в календаре ЦБ')
        last=r[0]
    require(data[0][0]<=first and data[-1]==[row['effective'],*[row[key]for key in CODES]],
            'Календарь не совпадает с ежедневной таблицей ЦБ')
    return calendar

def build(row,results):
    """Use the same four public XML receipts, without a request for each date."""
    end=day(row['date'])
    dated(row,end)
    start=shift(end,-SPAN)
    daily=bank.daily_url(end)
    keys={k:bank.series_url(k,start,end)for k in CODES}
    require(set(results)=={daily,*keys.values()} and all(v.url==k for k,v in results.items()) and
            bank.daily(results[daily].read(),end)==row,'Подмена адреса или данных ЦБ')
    series={k:bank.series(results[u].read(),k,start,end)for k,u in keys.items()}
    dates=sorted(series['USD'])
    require(all(sorted(s)==dates for s in series.values()),'Даты трёх валют ЦБ различаются')
    rows=[[dt,*[float(series[k][dt])for k in CODES]]for dt in dates]
    return check(dict(start=start,first=shift(end,-(DAYS-1)),currencies=list(CODES),rows=rows),row)

def quote(calendar,row,asof):
    """Distinct dates: requested trading day and the start of the effective rate."""
    check(calendar,row)
    require(calendar['first']<=day(asof)<=row['date'],'Нет курса на запрошенную дату')
    values=next(v for v in reversed(calendar['rows']) if v[0]<=asof)
    return dated(dict(zip(CODES,values[1:]),date=asof,effective=values[0]),asof)
