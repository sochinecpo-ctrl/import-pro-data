"""Hierarchical labels from the description column. Each new dash level scopes all descendants."""
from .columns import left_col
import re,collections
from .row_titles import BOUNDARY
def heading9(k,q):
 labels={y:c for c,y,z,x in left_col(k,q)}
 div=[y for t,x,y,z in q if t.endswith('США)') and x>=422]
 if not div:
  if any(len(c)==10 for c in labels.values()):raise ValueError((k,'граница описания'))
  return
 limit=min(div)
 content=collections.defaultdict(list)
 for t,x,y,z in q:
  if y<limit-3 and 180<=x<396 and z>=10:
   b=next((v for v in content if abs(y-v)<1),y)
   content[b].append((x,t))
 # Keep chemical indices and exponents; tariff footnote markers belong in a separate field.
 for t,x,y,z in q:
  if 180<=x<396 and z<10 and y<limit+4:
   base=next((v for v in content if 0.3<=v-y<3.6),None)
   if base is not None:
    content[base].append((x,'~'+t))
   elif re.fullmatch(r'[−–-]\d*',t):
    # A raised sign after the mantissa belongs to the exponent, never to a footnote.
    v=next((v for v in content if 4.0<y-v<6.9),None)
    before='' if v is None else ''.join(b for a,b in sorted(content[v])if a<x).rstrip()
    if not re.search(r'\d$',before):raise ValueError((k,'Уточните знак степени'))
    power=t[1:]
    if not power:
     rest=sorted((a,b)for b,a,h,f in q if 0<a-x<=12 and 180<a<396 and f<10 and abs(h-y)<0.85)
     if not rest or any(not b.isascii() or not b.isdigit() for a,b in rest):
      raise ValueError((k,'Не хватает показателя степени'))
     power=''.join(b for a,b in rest)
    if not re.fullmatch('[0-9]{1,3}',power):raise ValueError((k,'Показатель степени не распознан'))
    content[v].append((x,'~⁻'+power.translate(str.maketrans('0123456789','⁰¹²³⁴⁵⁶⁷⁸⁹'))))
   elif t in ('2','3') and not any(u==')' and abs(b-y)<1 and 0<a-x<14 for u,a,b,f in q):
    v=next((v for v in content if 4.0<y-v<6.9),None)
    if v is not None and any(a<x and re.search(r'[мm]$',r)for a,r in content[v]):
     content[v].append((x,'~'+('²' if t=='2' else '³')))
 for y,vals in sorted(content.items(),reverse=True):
  c=next((v for b,v in labels.items() if abs(b-y)<1),'')
  row=' '.join(t for a,t in sorted(vals)).replace(' ~','')
  leader=re.match(r'(?:–\s*)+',row)
  depth=leader.group().count('–')if leader and (c or min(vals)[0]<194)else 0
  txt=row[leader.end():] if depth else row
  yield c,depth,txt

def phrases9(parts):
 text=' '.join(parts).strip()
 text=re.sub(r' +([,.;:)])',r'\1',text)
 text=re.sub(r'([а-яА-Я])-\s+([а-я])',r'\1-\2',text)
 text=re.sub(r'([а-яА-Я])\s+-\s+([а-я])',r'\1-\2',text)
 text=text.replace('покр ытой','покрытой').replace('покры тием','покрытием')
 return re.sub(r'\(\s+','(',text).strip().rstrip(':')
def names9(k,pages,db):
 events=[];section=False
 for j,q in enumerate(pages,1):
  for c,level,title in heading9(k,q):
   if c or level:
    section=False
    events.append([j,c,level,[title]])
   # A standalone roman numeral and an uppercase caption introduce a
   # new section. Its continuation lines can cross a PDF page break.
   elif BOUNDARY.match(title)and title.isupper():
    section=True
   elif events and not section:events[-1][3].append(title)
 idx={};stack={};missing=[];nok=collections.Counter();paths={};labels=[];tab={}
 for j,c,level,t in events:
  t=phrases9(t)
  if not t:continue
  if t not in idx:idx[t]=len(labels);labels.append(t)
  stack={d:v for d,v in stack.items() if d<level}
  stack[level]=idx[t]
  if len(c)==4:tab[c]=idx[t]
  if c in db:
   if c in paths:raise ValueError(('Повтор позиции',c))
   if len(stack)!=level+1:nok[level]+=1;missing.append((c,str(stack)))
   route=list(stack.values())
   if c[:4]in tab and (not route or tab[c[:4]]!=route[0]):route.insert(0,tab[c[:4]])
   paths[c]=route
 return dict(labels=labels,paths=paths),missing,tab
def extract9(k,pages,db):
 out,missing,tab=names9(k,pages,db)
 if missing:raise ValueError((k,'уровни наименований',missing[:2]))
 if set(db)!=set(out['paths']):raise ValueError(('Названия',k,len(set(db)-set(out['paths']))))
 return out
