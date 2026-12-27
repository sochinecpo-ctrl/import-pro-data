"""Lock the 20 confirmed EEC documents needed by the country/benefits inspector.
A document changing at an existing URL does not imply a legal effective date.
"""
from __future__ import annotations
from .core import *

PIN='e1bca829fd60e554b57169576f3f085a70f7b94e9e0a8505e6110a87e8dbecb3'
def index():
    rows=read(ROOT/'data/benefits271.json.gz')
    require(digest(rows)==PIN and len(rows)==len({r[1] for r in rows})==20,
            'Сверьте контрольный список по соглашениям и льготам.')
    require(len({r[-1] for r in rows})==len(rows) and len({r[4][0] for r in rows})==20,
            'Проверьте повторяющиеся адреса или документы.')
    for file,h,n,pages,urls,kind,k in rows:
        require(kind=='benefit'and n>0 and pages>0 and file=='benefits/'+k+'.pdf'and len(urls)==1 and
                official(urls[0]).startswith('https://eec.eaeunion.org/') and urls[0].lower().endswith('.pdf'),
                'Неверный реквизит перечня.')
    return rows

def expected():
    return {'files':20,'digest':PIN,'changed':[]}

def inspect(client,alert):
    docs=index()
    files=client.batch([item[4][0] for item in docs])
    require(set(files)=={item[4][0] for item in docs},'Нет полного ответа по соглашениям.')
    changed=[]
    for file,h,n,pages,(url,),kind,k in docs:
        row=files[url]
        require(row.url==url and row.status in (200,304),'Источник преференции не подтверждён.')
        payload=row.read()
        require(len(payload)==row.size and sha(payload)==row.sha and payload.startswith(b'%PDF-')and
                b'%%EOF' in payload[-4096:], 'Неполный документ ЕЭК · '+k)
        if row.sha!=h or row.size!=n:
            changed.append(k)
            alert('agreement-'+k,'Изменился документ по льготам или происхождению',
                  'Сверьте редакцию, периоды, коды и условия. '+url)
    return dict(expected(),changed=changed)

def confirm(db,lookup):
    report=db.get('sourceIndex',{}).get('sources',{}).get('agreements')
    require(report==expected(),'Соглашения и преференции требуют новой сверки.')
    for _,h,_,_,(u,),_,k in index():
        require(lookup.get(u)==h,'Не получена контрольная копия ЕЭК · '+k)
    return True
