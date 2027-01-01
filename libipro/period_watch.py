"""Read the verified ETT periods, even when no file changed overnight.

The calendar describes the references that were present at the last reviewed
cut. It cannot establish a new rate. In particular disappearance of a note,
re-dating it or silently substituting the general column is not clearance.
"""
from collections import Counter
from .core import ROOT, day, decode, require, ru, shift, text
from .sitebadge import period_rows

CUT='2026-12-21'
INDEX=decode(period_rows((ROOT/'libipro/period-index.json').read_bytes()))
WINDOWS={k:(note,page,begin,end,refs)
         for note,page,begin,end,refs,keys in INDEX['notes'] for k in keys}
GAP='Срок ставки изменился. Итог закрыт. Сверьте решение ЕЭК и примечание к тарифу.'
def expired(end):
    return 'Условие закончилось '+ru(end)+'. Итог закрыт. Для новой даты нужен документ о ставке.'

def source(key):
    note,page,start,end,refs=WINDOWS[key]
    decisions=[]
    for ref in refs:
        path,number,adopted,*_=INDEX['acts'][ref]
        decisions.append(dict(number=number,adopted=adopted,url='https://docs.eaeunion.org/documents/'+path+'/'))
    return dict(code=key,note=note,page=page,start=start,through=end,decisions=decisions)

def changed(key,item):
    """Only check the reviewed forward calendar here. Full shape validation
    (including earlier, open-ended and split periods) stays in tariff_notes."""
    expected=WINDOWS.get(key)
    dates=[(r.get('note'),r.get('start'),r['end']) for r in item['rates']
           if r.get('end') is not None and day(r['end'])>=CUT]
    return dates!=([(expected[0],expected[2],expected[3])] if expected else [])

def calendar(stamp):
    if not stamp:return None
    last=shift(stamp,90)
    ends=Counter(row[3] for row in WINDOWS.values())
    upcoming=[dict(through=d,codes=sorted(k for k,v in WINDOWS.items() if v[3]==d))
              for d in sorted(ends) if stamp<=d<=last]
    return dict(referenceDate=CUT,asOf=stamp,horizon=last,
                scope='reviewed-ett-terms-only',automatic=False,
                periods=len(WINDOWS),past=sum(v for d,v in ends.items() if d<stamp),
                deadlines=[dict(through=d,count=ends[d]) for d in sorted(ends)],
                upcoming=upcoming)

# Only binding acts establish the current end of a measure. An investigation
# or the publication of a report is a prompt for review, never an extension.
NOTICES={
    'AD-33':('Полиэтилен высокой плотности из Узбекистана','17','399/6391',
             'Начало пересмотра','166/10978'),
    'AD-17':('Гусеничные бульдозеры из Китая','63','463/10706',
             'Публикация доклада','166/10979'),
}
LABEL={'duty':'ЕТТ','trade-defense':'защита рынка','excise':'акциз','recycling':'утильсбор'}
def dated_rules(stamp):
    """Reviewed schedule, kept separate from automatically fetched prices."""
    if not stamp:return None
    from .note_text import FILES
    last=shift(stamp,90)
    horizon=shift(stamp,14)
    events=[]
    for row in calendar(stamp)['upcoming']:
        events.append(dict(kind='duty',count=len(row['codes']),**row))
    for key,(end,codes,card) in FILES['defense'].items():
        if stamp<=end<=last:
            row=dict(kind='trade-defense',through=end,codes=codes,count=1,case=key)
            if key in NOTICES:
                label,no,path,caption,notice=NOTICES[key]
                root='https://docs.eaeunion.org/documents/'
                row.update(name=label,number=no,decision=root+path+'/',procedure=caption,
                           notice=root+notice+'/',changesDeadline=False)
            events.append(row)
    for end,kind,count in FILES['other']:
        if stamp<=end<=last:events.append(dict(kind=kind,count=count,through=end))
    events.sort(key=lambda x:(x['through'],x['kind'],x.get('case','')))
    for row in events:row['warn']=row['through']<=horizon
    return dict(referenceDate=CUT,asOf=stamp,horizon=last,warnThrough=horizon,automatic=False,events=events)

def deadline_alert(stamp):
    if not stamp:return ''
    rows=[r for r in dated_rules(stamp)['events'] if r['warn']]
    if not rows:return ''
    parts=[]
    for row in rows[:4]:
        name=row.get('case') or LABEL[row['kind']]
        codes=row.get('codes',[])
        if len(codes)==1:name+=' ('+codes[0]+')'
        parts.append(name+' — '+ru(row['through']))
    if len(rows)>4:parts.append('ещё '+str(len(rows)-4))
    return ('По журналу за '+ru(stamp)+' до окончания условий осталось не более 14 дней. '+
            ' · '.join(parts)+'. Для более поздней даты проверьте новые решения.')

def phase(start,end,stamp):
    if start:day(start)
    day(end)
    require(not start or start<=end,'Дата окончания условия раньше начала')
    return 'past' if end<stamp else 'future' if start and start>stamp else 'within'

def inventory(db,stamp):
    """All bounded tariff entries plus all separately dated measures.
    One code may have two successive periods. Keep both rows. No extrapolation.
    Never treat an end of a measure as proof the measure has been lifted.
    """
    day(stamp)
    from . import tariff_notes
    entries=[]
    for code,item in sorted(db['items'].items()):
        tariff_notes.verify(code,item,db)
        for rule in item['rates']:
            if rule['end'] is None:continue
            entries.append(dict(kind='duty',code=code,key=rule['note'],page=rule['page'],
                                start=rule['start'],end=rule['end'],
                                phase=phase(rule['start'],rule['end'],stamp)))
    for key,rule in sorted(db['measures'].items()):
        if rule.get('end') is None:continue
        entries.append(dict(kind=rule['kind'],key=key,codes=rule['codes'],
                            start=rule.get('start'),end=rule['end'],
                            phase=phase(rule.get('start'),rule['end'],stamp)))
    return sorted(entries,key=lambda r:(r['end'],r['kind'],r['key'],r.get('code','')))

def summary(db,stamp):
    rows=inventory(db,stamp)
    duty=[r for r in rows if r['kind']=='duty']
    rest=len(rows)-len(duty)
    last=shift(stamp,90)
    output=['### Сроки на '+ru(stamp),
            'Расчётная редакция от '+ru(db['asOf'])+'. Проверено кодов — '+str(len(db['items']))+'.',
            'Условий ЕТТ с конечной датой — '+str(len(duty))+' по '+str(len({r['code'] for r in duty}))+
            ' кодам. Отдельных мер с датой окончания — '+str(rest)+'.',
            'Сроки до '+ru(last)+' включительно. Перед применением проверьте продление или новое решение.']
    from .note_text import verify
    proof=verify(db,{k:(x['description'],x['page']) for k,x in db['notes'].items()})
    output.append('По тексту примечаний в этой редакции начало связано с решением в '+
                  str(proof.get('decision',0))+' случаях. Без конечной даты — '+
                  str(proof['openCodes'])+' кодов. Право на квоту здесь не проверяется.')
    warning=deadline_alert(stamp)
    if warning:output.append('**'+warning+'**')
    counts=Counter((r['end'],r['kind']) for r in rows if stamp<=r['end']<=last)
    for (end,kind),n in sorted(counts.items()):
        label=LABEL.get(kind,'прочие меры')
        codes=sorted({k for r in rows if r['end']==end and r['kind']==kind
                      for k in ([r['code']] if kind=='duty' else r['codes'])
                      if isinstance(k,str) and k.isascii() and k.isdigit() and 2<=len(k)<=10})
        output.append('- '+ru(end)+' · '+label+' · условий '+str(n)+
                      ('. Коды '+', '.join(codes[:12])+('…' if len(codes)>12 else '') if codes else ''))
    if not counts:output.append('В этой редакции нет окончаний в указанном промежутке.')
    return '\n\n'.join(output)+'\n\n'

# Additional independent, reversible protection for all rolling deadlines.
# Standalone downloads receive precisely the same rules as the website.
MAP={k:[x[0],x[2],x[3]] for k,x in WINDOWS.items()}
BEFORE=" const removed=new Set(a.keys)\n return (c,day,notes)=>{"
AFTER=""" const removed=new Set(a.keys)
 const limits=Object.freeze("""+text({k:v[-1] for k,v in MAP.items()})+""")
 return (c,day,notes)=>{
  const k=typeof c==='string'&&/^[0-9]{10}$/.test(c)?c:cleanTN40(c),last=limits[k]
  if(k!==a.key&&typeof last==='string'&&(typeof day!=='string'||!date18(day)||day>last)){
   return 'Условие закончилось '+last.split('-').reverse().join('.')+'. Итог закрыт. Для новой даты нужен документ о ставке.'
  }"""
NOTE=" const marks=item.notes,rows=item.rates,base=rows?.[0],group='gr'+k.slice(0,2)"
TABLE="function noteReason91(db,k){"
# Keep the table outside the validation loop over thousands of rows.
RULE="const termIndex117=Object.freeze("+text(MAP)+")\nfunction noteReason91(db, k){"
CHECK=NOTE.replace('rows=item.rates','rows = item.rates')+"""
 if(db.asOf>='"""+CUT+"""'&&Array.isArray(rows)){
  const known=termIndex117[k],dated=rows.filter(r=>r?.end>='"""+CUT+"""')
  if(known?(dated.length!==1||known[0]!==dated[0].note||known[1]!==dated[0].start||known[2]!==dated[0].end):dated.length!==0)return bad
 }"""
EDITS=((BEFORE,AFTER),(TABLE,RULE),(NOTE,CHECK))
