"""Read the actual tariff column, superscripts and row spans from EEC PDFs."""
import re,collections,hashlib
import pypdf
def page_tokens(path):
 for page in pypdf.PdfReader(path).pages:
  result=[]
  def add(t,cm,m,font,size):
   val=' '.join(t.strip().split())
   if val:result.append([val,round(m[4],2),round(m[5],2),round(size,3)])
  page.extract_text(visitor_text=add)
  yield result
def left_col(k,q):
 col={}
 for t,x,y,z in q:
  if x<182 and re.fullmatch(r'[\d ]+',t)and z>=10:
   y0=next((v for v in col if abs(v-y)<1),y)
   col.setdefault(y0,[]).append((t,x,z))
 for y,v in sorted(col.items(),reverse=True):
  a=sorted(v,key=lambda e:e[1]);c=''.join(z[0]for z in a).replace(' ','')
  if len(c) in (4,6,8,9,10) and 92<=a[0][1]<=104 and c.startswith(k):yield c,y,a[0][2],a[0][1]
def sections(k,pages):
 nodes=[];refs=[]
 for j,q in enumerate(pages,1):
  headings=list(left_col(k,q))
  codes=[z for z in headings if len(z[0])==10]
  for n,(c,y,z,x) in enumerate(codes):
   lim=max(y-150,codes[n+1][1]+7 if n+1<len(codes)else 36)
   ss=[(t,x,round(b-y,1),f)for t,x,b,f in q if b>lim and b<=y+7 and x>=179]
   if not any(x>431 and abs(oy)<1.9 and re.match(r'\d',s)for s,x,oy,f in ss):continue
   yield ('row',c,j,ss,z)
  supers=[]
  for t,x,y,z in q:
   if z<10 and 180<=x<431:
    a=re.fullmatch(r'(\d{1,2})\)',t)
    if a or t==')':
     if t==')':
      matches=[(u,a0)for u,a0,b0,f in q if abs(b0-y)<1 and 0<x-a0<13 and f<10 and u.isdigit()]
      if not matches:continue
      num=''.join(r[0]for r in sorted(matches,key=lambda r:r[1]))
     else:num=a[1]
     supers.append((num,y))
  # Unnumbered subheadings, including those continued on the next page, have
  # their own scope. The next sibling closes it, regardless of the HS prefix.
  ys={b:[c,0] for c,b,f,a in headings}
  for t,x,y,z in q:
   if 180<=x<195 and t.startswith('–') and z>10:
    row=sorted((a,u)for u,a,v,f in q if 180<=a<=390 and abs(y-v)<1)
    prefix=''.join(v for _,v in row).replace(' ','')
    key=next((b for b in ys if abs(b-y)<1),y)
    ys.setdefault(key,['',0])[1]=len(prefix)-len(prefix.lstrip('–'))
  offset=len(nodes)
  for b in sorted(ys,reverse=True):nodes.append(ys[b])
  for num,y in supers:
   i=offset+sum(b>=y-7 for b in ys)-1
   if i<0:raise ValueError(('Условие до первой строки',k,j,num))
   refs.append((i,j,num,y))
 for i,j,num,y in refs:
  owner,level=nodes[i]
  if owner:
   yield ('note',owner,j,num,y)
  else:
   count=0
   for c,n in nodes[i+1:]:
    if n<=level:break
    if len(c)==10:
     yield ('note',c,j,num,y)
     count+=1
   if not count:raise ValueError(('Пустое поддерево ТН ВЭД',k,j,num))
def decode(c,items,z):
 notes=''.join(t for t,x,y,f in items if x>=431 and f<z*.86).replace('C)','С)')
 lines=collections.defaultdict(list)
 for t,x,y,f in items:
  if x>=431:lines[round(y/15)].append((t,x,y,f))
 content=''.join(t for bucket,li in sorted(lines.items(),reverse=True) for t,x,y,f in sorted(li,key=lambda a:a[1]))
 raw=content.replace(' ','').replace('C)','С)').replace('³','3')
 ref=[]
 if raw.endswith('С)'):
  if not re.fullmatch(r'\d+С\)',notes)or not raw.endswith(notes):raise ValueError((c,'сноска ЕТТ',notes))
  ref=[notes[:-2]];raw=raw[:-len(notes)]
 if re.fullmatch(r'\d{1,3}(?:,\d+)?',raw):return raw.replace(',','.')+'%',ref
 m=re.fullmatch(r'(\d+)доллар(?:ов|а)?СШАза1000кг',raw)
 if m:return m[1]+' USD за 1 т',ref
 m=re.fullmatch(r'15,либо12,5,нонеменее(0,6|0,79)евроза1см3объемадвигателя,взависимостиоттого,какаяизисчисленныхсуммтаможеннойпошлиныниже',raw)
 if m:return '15% либо 12.5%, но не менее '+m[1].replace(',','.')+' EUR за 1 см3, мл',ref
 m=re.fullmatch(r'(?:(\d+(?:,\d+)?)(,нонеменее|плюс))?(\d+(?:,\d+)?)евроза(1000шт|1шт|1кг|1л|1см3объемадвигателя|1пару|1м2|1т)',raw)
 if not m:raise ValueError((c,'неизвестная формула',raw[:110]))
 unit={'1см3объемадвигателя':'см3, мл','1пару':'пар','1000шт':'1000 шт'}.get(m[4],m[4][1:])
 # The additional reporting unit is kept separate from the unit printed in the duty formula.
 p=(m[1].replace(',','.')+('% плюс 'if m[2]=='плюс'else'%, но не менее '))if m[1]else''
 return p+m[3].replace(',','.')+' EUR за 1 '+unit,ref
def parse_rows(k,pages,strict=True):
 rates={};comments=collections.defaultdict(list)
 for tag,c,j,a,z in sections(k,pages):
  if tag=='note':
   if c:comments[c].append(a)
  else:
   rate,ref=decode(c,a,z)
   if c in rates:raise ValueError('Повтор кода '+c)
   rates[c]=[rate,j,ref]
 out={}
 for c,(rate,j,fn)in rates.items():
  com=list(dict.fromkeys([n for n in (4,6,8,9,10) for n in comments.get(c[:n],[])]))
  out[c]=[''if fn else rate,j,fn,com,rate]if fn or com else[rate,j]
 if strict:
  for c,v in comments.items():
   if not any(q.startswith(c)for q in out):raise ValueError('Сноска вне строки '+c)
 return out
def compare_layout(k,txt,found):
 left=set()
 for page in txt:
  for line in page.splitlines():
   m=re.match(r'^[*+ ]{0,14}(\d{4} +\d{2} +\d{3} +\d)(?=\s)',line)
   if m and m[1].startswith(k):left.add(m[1].replace(' ',''))
 if not left or left!=set(found):raise ValueError(('Несовпадение колонок в группе '+k,sorted(left^set(found))[:8]))
def extract_group(k,path,txt):
 out=parse_rows(k,page_tokens(path))
 compare_layout(k,txt,out)
 return out

