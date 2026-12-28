
"""Cross-check published classification decisions against the department index.

A publication in the baseline bulletin need not be in the sector index yet.
Check the independently reviewed card and bytes even on an unchanged day.
No mapping to a full commodity code or rate is inferred from a subheading.
"""
from __future__ import annotations
from .core import day,shift,require,digest,sha,read
from . import commission

ID='11121'
ENTRY='6d34bc1dce35011ee64b43abb3618d5432c0f5495962c401eff346f08b16a65f'
CARD='59d7d5b6111c891afc5ed3fa5ee5430351dba89d96633fd6bdd120a5fcb57f98'
PDF='94853dc627851739e053a99798dac38832768229e93a841065b658819844fa25'
SIZE=189719
FIRST='2027-01-17'
PREFIX='851822000'
BAD='Сверьте отдельную публикацию и перечень решений ЕЭК о классификации'

def gap(known,table):
    require(digest(table)==commission.PIN,BAD)
    seen={x['url'] for x in table['list']}
    ids={k for k,v in known.items()
         if v['title'].startswith('Решение ') and v['name'].casefold().startswith('о классификации ')
         and v['url']not in seen}
    require(ids=={ID} and digest(known[ID])==ENTRY,BAD)
    return known[ID]

def dated(a,fields,links,other):
    require(digest([fields,links,other])==CARD and len(links)==1 and links[0].endswith('.pdf'),BAD)
    require(digest(a)==ENTRY and all(a[k]==fields[n]for k,n in (
        ('title','short'),('name','subject'),('published','published'),('number','number'),('adopted','adopted'))),BAD)
    # Section 2 on page 2 of this decision only. No general calendar rule.
    require(shift(a['published'],30)==fields['start']==FIRST,BAD)
    return links[0]

def obtain(client,url,limit):
    r=client.get(url,limit=limit)
    require(r.url==url and r.status in (200,304) and 0<r.size<=limit,BAD)
    data=r.read()
    require(type(data)is bytes and r.size==len(data) and sha(data)==r.sha,BAD)
    return data

def inspect(job,entries):
    a=gap(job.known['acts'],read(commission.FILE))
    when=day(job.date)
    if when<a['published']:return
    if day(job.law_start)<a['published']:
        require(entries.get(ID)==a,BAD)
    data=obtain(job.client,a['url'],2_000_000)
    facts,links,extra,_=commission.details(a['url'],data)
    source=dated(a,facts,links,extra)
    pdf=obtain(job.client,source,SIZE)
    require(len(pdf)==SIZE and pdf.startswith(b'%PDF-')and b'%%EOF'in pdf[-4096:]and sha(pdf)==PDF,BAD)
    active=when>=FIRST
    if active:
        job.alert('unlisted-'+ID,BAD,'Решение № 164 · комплект «саундбар». Требуется сверка с перечнем и условиями решения.')
    if not getattr(job.client,'custom',True):
        text='нужна повторная проверка применимости' if active else 'дата по карточке 17.01.2027'
        print('ЕЭК · решение № 164 вне отраслевого списка. Проверены карточка и PDF, '+text+'. Код не присваивается.',flush=True)
    return 'review' if active else 'pending'
