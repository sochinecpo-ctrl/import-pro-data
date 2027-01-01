"""Additional *negative* decisions. No amount, rule or later rate is inferred.
Dates concern the import declaration in Moscow. The old publications below
explain a stop, never eligibility for a subsequent declaration.
"""
from . import annex13, fee_scope, ettcheck, period_watch
from .core import text

THROUGH='2026-12-31'
# Official EEC Council publications. PDF pages 1 and 2 contain the scope,
# the term and the note number. No local override accepts the next period.
TERMS={
    '2830100000':('107','447/10181','64','2e2a5a10129e3b31a1f4ba6007c31a2f7eff17fed5886694d066c698dd4e7b90'),
    '3906909003':('82','418/7873','158','1534d55800be33c08b516cefe5aac6c8494ee35a5c98e43d71f3552c653ed6d7'),
    '3912398500':('108','447/10182','65','d7514b0fb67d9a2d995c97663fe92a5e5d67bdd09388eec87f4448c55cec1f09'),
    '6302210000':('105','447/10026','43','5e72ad1f274dd1c6460d370bb2ced8d0523aad11d09fb708483c1b7b3769324a'),
    '8408209904':('118','461/10626','39','20cbc1a897fc54c1e7e06b9e9d72079dfb5229aee9340673e4c9f03973fb8711'),
}
EXPIRED=period_watch.expired(THROUGH)
INITIAL_MESSAGE='Срок временного условия истёк 31.12.2026. Итог закрыт. Сверьте новое основание ставки на дату ДТ.'
# The more restrictive annex 4 exclusion for cellulose applies independently.
ADDITIONAL=tuple(k for k in TERMS if k!=annex13.CELLULOSE)

def term_hold(key,when):
    if key not in period_watch.WINDOWS:
        if isinstance(key,str) and key.isascii() and key.isdigit():return ''
        key,_=annex13.identity(key,when)
        if key not in period_watch.WINDOWS:return ''
    if key==annex13.CELLULOSE:
        return annex13.reason(key,when)
    key,stamp=annex13.identity(key,when)
    end=period_watch.WINDOWS[key][3]
    return period_watch.expired(end) if not stamp or stamp>end else ''

def reason(key,when,item=None):
    return annex13.reason(key,when,item) or fee_scope.hold(key,when) or term_hold(key,when)

def term_record(key):
    if key not in TERMS:
        entry=period_watch.source(key)
        ref=entry['decisions'][0]
        return dict(entry,decision=ref['url'],number=ref['number'],
                    reason='expired-condition',automatic=False,status='hold')
    mark,path,number,fp=TERMS[key]
    obj=dict(code=key,note=mark,through=THROUGH,decision='https://docs.eaeunion.org/documents/'+path+'/',
             number=number,sha256=fp,reason='expired-condition',automatic=False,status='hold')
    if key==annex13.CELLULOSE:
        obj.update(reason='annex-conflict',conflict=annex13.DOC,conflictSha256=annex13.FILE_HASH)
    return obj

def holds_for(stamp):
    if not stamp:return []
    rows=[term_record(k) for k in period_watch.WINDOWS if term_hold(k,stamp)]
    if stamp>=fee_scope.SINCE:
        rows.extend(dict(code=k,reason='declaration-fee',decision=ettcheck.CARD,
                         sha256=ettcheck.DOC_HASH,feeReference=fee_scope.LIST_PAGE,
                         effective=fee_scope.SINCE,automatic=False,status='hold') for k in fee_scope.NEW)
    return sorted(rows,key=lambda r:r['code'])

# Use the exact same delta for the online script and the offline copy. Keep
# original conflict and fee checks intact. The edit only adds early returns.
BEFORE="""  if(!removed.has(c))c=cleanTN40(c)
  if(!removed.has(c))return ''"""
AFTER="""  if(!removed.has(c))c=cleanTN40(c)
  if("""+text(ADDITIONAL)+""".includes(c)&&(typeof day!=='string'||!date18(day)||day>'"""+THROUGH+"""'))return """+text(INITIAL_MESSAGE)+"""
  if(!removed.has(c))return ''"""
FIND="if(annexIssue13(c,d,x?.notes)||Price41.warning(c,db)||noteReason91(db,c))return null"
PROTECT=FIND.replace("if(annexIssue13","if(feeHold39(c,d)||annexIssue13")
EDITS=((BEFORE,AFTER),(FIND,PROTECT))
