"""Two verified on-demand scripts for the hosted page only.

The first-load verifier checks the loader, asset descriptors and all call
sites. Decompression is size-bounded. Script hashes are those of the original
calculator. Both the local build and post-deployment read reconstruct the
six original script receipts and then the complete archived application.
"""
from __future__ import annotations
import re
import zlib
from pathlib import Path
from .core import sha, raw, decode, compressed, put, require, Refuse
from . import sitebadge as sb

FAIL='Не удалось проверить компоненты работы с таблицами'
TAG=b'<script>'
END=b'</script>'
ALARM=b'/* Office components on Pages.'
STUB=b'/* SheetJS CE: verified only on an Office operation. */\n'
TARGETS=((0,b'/*The MIT License (MIT)\n\nCopyright (c) 2014-2019 Guyon Roche',
          948752,948752,'12166fd2dbd6826b5402b6109d61f930d94197613d971b90df0637c2ff7edb3a'),
         (4,b'\n/*\nSheetJS CE',811484,1057389,'5eeafebd7f286976db7266fc2457cf3a38117c6e300e62d3e4d3487fa4217a5a'))
LOADER=Path(__file__).with_name('office128.js')
SPEC=re.compile(rb' const spec=(\[\[.*?\]\])\n const ready=new Set\(\),queue=new Map\(\)')
# All import paths have their own pre-existing validation and error handling.
# Emit no synchronous placeholders that return a fake workbook.
CORE=(
 ("async function excel(kind){try{","async function excel(kind){try{\n await Office128.load(0)"),
 ("const bk=new ExcelJS.Workbook()","await Office128.load(0)\n const bk=new ExcelJS.Workbook()"),
)

def delay(handler,predicate=''):
    pre='function '+handler+'{'
    return pre,pre+'\n if('+predicate+'!Office128.spreadsheet())return Office128.later(()=>'+handler+')'

VIEW=(
 # These three outer handlers must not announce success until the download.
 delay("answerOp58(k,b)","k==='questionBook'&&"),
 delay("resultOp58(k,b)","k==='xlsx'&&"),
 delay("valueOp58(k)","(k==='valueGuide'||k==='saveValueReport')&&"),
 delay('downloadOffice(fmt,title,doc,tabs)'),
 delay('exportRows()'),delay('exportBook()'),
 delay('book(name,tabs)'),delay('book(d,one)'),
 delay('workbook(d)'),delay('exportLab(s,lab)'),
 ("function exportNow(s,sample,full=false){",
  "function exportNow(s,sample,full=false){\n if(!Office128.spreadsheet())return Office128.later(()=>exportNow(s,sample,full))"),
 ("const u=office31().readList(b,file.name)","await Office128.load(1)\n  const u=office31().readList(b,file.name)"),
 ("const result=office31().readList(sheet.b,sheet.name,selectedSheet)",
  "await Office128.load(1)\n  const result=office31().readList(sheet.b,sheet.name,selectedSheet)"),
 ("const rows=pastedTable58(text)","await Office128.load(1)\n     if(!currentPaste())return\n     const rows=pastedTable58(text)"),
 ("const rows=file.files.length?await fileRows(file.files[0]):table(text.value)",
  "if(!file.files.length)await Office128.load(1)\n     const rows=file.files.length?await fileRows(file.files[0]):table(text.value)"),
 ("return table(txt,extended)","await Office128.load(1)\n   return table(txt,extended)"),
 ("const parts=z.parts,ccy=z.all.cur,files=[]","await Office128.load(1)\n     const parts=z.parts,ccy=z.all.cur,files=[]"),
 ("async function caseWorkbook31(tabs,alive,report){","async function caseWorkbook31(tabs,alive,report){\n      await Office128.load(1)"),
)
BOTH="const buf=await new Blob([portable58(x)]).arrayBuffer()"
EDITS=((2,sb.DAY_START,CORE),(5,sb.START,VIEW+((BOTH,"await Office128.load(1)\n     "+BOTH),)))

def stamp(b):
    return [len(b.decode('utf-8').encode('utf-16-le'))//2,sha(b)]

def script(html,prefix):
    require(html.count(prefix)==1,FAIL)
    i=html.index(prefix)+len(TAG)
    j=html.index(END,i)
    require(j>i,FAIL)
    return html[i:j]

def pins(html):
    m=sb.PIN.findall(html)
    require(len(m)==1,FAIL)
    rows=decode(m[0])
    require(len(rows)==8 and raw(rows)==m[0],FAIL)
    return m[0],rows

def descriptor(html):
    match=SPEC.findall(html)
    require(len(match)==1 and len(match[0])<500,FAIL)
    spec=decode(match[0])
    require(type(spec)is list and len(spec)==2,FAIL)
    for record,(_,_,_,n,h) in zip(spec,TARGETS):
        require(type(record)is list and len(record)==4 and type(record[0])is int and
                100000<=record[0]<=n and type(record[1])is str and
                re.fullmatch('[0-9a-f]{64}',record[1]) and record[2:]==[n,h],FAIL)
    return spec

def path(row):
    return 'assets/'+row[1]+'.bin'

def paths(html):
    return [path(r) for r in descriptor(html)] if ALARM in html else []

def rewrite(html,original,spec,reverse=False):
    p,rows=pins(html)
    stub=LOADER.read_bytes()
    require(stub.count(b'/*OFFICE-FILES*/')==1 and END not in stub and stub.startswith(ALARM),FAIL)
    bodies=[stub.replace(b'/*OFFICE-FILES*/',raw(spec)),STUB]
    for data,t,body in zip(original,TARGETS,bodies):
        ix,prefix,units,n,h=t
        require(data.startswith(prefix) and len(data)==n and stamp(data)==[units,h],FAIL)
        before,after=(body,data) if reverse else (data,body)
        require(rows[ix]==stamp(before) and html.count(TAG+before+END)==1 and
                TAG+after+END not in html,FAIL)
        html=html.replace(TAG+before+END,TAG+after+END,1)
        rows[ix]=stamp(after)
    for ix,marker,edits in EDITS:
        before=after=script(html,marker)
        require(rows[ix]==stamp(before),FAIL)
        for a,b in (reversed(edits) if reverse else edits):
            x,y=(b.encode(),a.encode()) if reverse else (a.encode(),b.encode())
            require(after.count(x)==(2 if a==BOTH else 1),FAIL)
            if not reverse:require(y not in after,FAIL)
            after=after.replace(x,y)
        require((stamp(after) if reverse else stamp(before))==
                (sb.FEEDBACK_133 if ix==2 else sb.DISPLAY_NEW),FAIL)
        rows[ix]=stamp(after)
        html=html.replace(TAG+before+END,TAG+after+END,1)
    return html.replace(b'const expected='+p+b'\n',b'const expected='+raw(rows)+b'\n',1)

def build(html,root):
    require(ALARM not in html and STUB not in html,FAIL)
    originals=[];spec=[]
    for _,prefix,_,n,h in TARGETS:
        plain=script(html,TAG+prefix)
        require(len(plain)==n and sha(plain)==h,FAIL)
        data=compressed(plain)
        desc=[len(data),sha(data),n,h]
        originals.append(plain);spec.append(desc)
        put(Path(root)/path(desc),data,immutable=True)
    result=rewrite(html,originals,spec)
    require(descriptor(result)==spec and len(result)+1990000<len(html),FAIL)
    return result

def unpack(data,row):
    size,digest,n,h=row
    require(type(data)is bytes and len(data)==size and sha(data)==digest,FAIL)
    try:
        z=zlib.decompressobj(31)
        body=z.decompress(data,n+1)
        require(z.eof and not z.unused_data and not z.unconsumed_tail and len(body)==n and sha(body)==h,FAIL)
        return body
    except zlib.error as exc:raise Refuse(FAIL)from exc

def restore(html,reader):
    if sb.OPEN not in html or sb.START not in html:
        require(ALARM not in html and STUB not in html,FAIL)
        return html
    require(html.count(ALARM)==html.count(STUB)==1,FAIL)
    spec=descriptor(html)
    originals=[unpack(reader(path(row)),row) for row in spec]
    result=rewrite(html,originals,spec,True)
    require(rewrite(result,originals,spec)==html,FAIL)
    return result

def local(folder,html):
    def read(key):
        p=Path(folder)/key
        require(not p.parent.is_symlink()and not p.is_symlink()and p.is_file()and
                p.stat().st_size<=1_057_389,FAIL)
        return p.read_bytes()
    return restore(html,read)
