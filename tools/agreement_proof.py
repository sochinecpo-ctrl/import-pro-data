"""Reconcile pre-existing preferential rate cells with PDFium's independent readings at build time."""
from libipro.core import ROOT,read,require,digest
from libipro.preferences import index

CONTROL='0ddbbbf120ed978505ad65c086d048805559ec091686367474aedf7fd76dc6bb'

def publication(v):
    # The PDF heading supplies the % unit to the plain numbers. Keep the actual amount and denominator exact.
    return {'=':'ставкаетт','x0.5':'скидка50%отставкиеттеаэс','x0.75':'скидка25%отставкиеттеаэс'}.get(v,
        v.replace('%','').replace(' ','').replace('EUR','евро').replace('.',',').replace('за11000шт','за1000шт'))

def units(v):
    return v.rstrip('*').replace('евроза1000шт.','евроза1000шт').replace('пару','пар').replace('см3объемадвигателя','см3,мл')

def cross(data):
    a=data['original']; observed=data['observed']
    require(set(observed)==set(a['fta'])=={'IR','AE','RS','MN','VN'},'Неполный комплект соглашений')
    for _,h,_,pages,(url,),kind,k in index():
        if k in a['links']:require(a['links'][k]==url,'Ссылка на документы происхождения изменилась')
        elif k in a['ref']:require(a['ref'][k]['sha']==h and a['ref'][k]['url']==url,'Подмена перечня '+k)
        else:
            require(observed[k]['sha']==h and observed[k]['doc']==a['fta'][k]['sheet']==url and
                    all(1<=row[1]<=pages for row in observed[k]['entries']),'Изменился исходный файл '+k)
    checks=0
    for k,o in observed.items():
        keys=set()
        target=a['fta'][k]['rows']
        for c,page,*cells in o['entries']:
            require(c not in keys and c in target,'Дубликат или нет кода в соглашении '+c)
            keys.add(c)
            row=target[c]
            require(row[0]==page and len(cells)==(8 if k=='AE' else 1),'Изменилась страница или состав колонок '+c)
            rates=a['years'].get(c,['=']*8) if k=='AE' else row[1:2]
            require(row[1]==rates[0] and len(cells)==len(rates) and all(units(x)==publication(y) for x,y in zip(cells,rates)),
                    'Не совпала ставка по соглашению '+k+' / '+c)
            checks+=len(cells)
        require(len(keys)==o['rows']==len(target) and o['checks']==len(keys)*(8 if k=='AE'else 1),'Подтверждена только часть перечня')
    require(checks==67039 and set(a['years']).issubset(a['fta']['AE']['rows']),'Неполная проверка значений')
    require(digest(data)==CONTROL,'Изменилось содержание контрольных материалов')
    return digest(a)

def read_proof():
    return cross(read(ROOT/'data/agreements271.json.gz'))

