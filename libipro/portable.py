"""One-file supplement for an already verified release. The file never checks the network or installs a tariff.
All compressed parts still pass the ordinary browser validators. The reverse pass must recover the pinned HTML."""
from __future__ import annotations
import re,base64
from . import core as c,sitebadge as sb
from .core import require
from . import printed as pt, fts_guide as fg, trois as t, conformity as ec
import io,zipfile,struct,zlib
FAIL='Не совпали файлы автономной копии'
FILE='import-pro.zip'
MEMBER='Import-PRO.html'
MAX_ZIP=48_000_000
MAX_HTML=85_000_000

def supplements(site,manifest):
    m=c.decode(manifest);log=m['sync']
    require(log and log['head']==m['head']and log['day']>=m['date']and len(manifest)<900000,FAIL)
    files={'manifest':('data/manifest.json',manifest)}
    for t in [log['trace'],*log['layers'].values()]:
        k=t['kind'];f=t['path'];h=t['sha256']
        require(k in ('checks','exchange','sugar','quotas','acts','practice') and k not in files
            and re.fullmatch('[0-9a-f]{64}',h) and f=='supplements/'+k+'-'+h+'.json.gz',FAIL)
        q=site/'data'/f
        require(q.resolve()==q and not q.is_symlink() and q.is_file() and 0<t['bytes']<14000000 and q.stat().st_size==t['bytes'],FAIL)
        data=q.read_bytes()
        require(c.sha(data)==h,FAIL)
        files[k]=('data/'+f,data)
    require('checks'in files,FAIL)
    return files
def edits(m):
    check=c.sha(m)
    # Only the two known modules. Retain the directional check for every replacement.
    day=(
     ("""const web=location.protocol==='https:'||location.protocol==='http:'&&['127.0.0.1','localhost','[::1]'].includes(location.hostname)""",
      """const web=false /* isolated file */"""),
     ("""  async function receive(q,fromDisk,batch52){
   const rec=q.kind==='checks'?mem.trace:mem.aux[q.kind]""",
      """  async function receive(q,fromDisk,batch52){
   if(!web&&fromDisk){
    const encoded=document.getElementById('refLocal30_'+q.kind)?.textContent
    legal(typeof encoded==='string'&&encoded.length===4*Math.ceil(q.bytes/3))
    const buf=un64(encoded)
    return {meta:q,data:await decodeLayer(q,buf)}
   }
   const rec=q.kind==='checks'?mem.trace:mem.aux[q.kind]"""),
     ("""   if(web&&!live.blocked)await cloud272.restore()
   live.loading=false;notify()""",
      """   if(!web&&!live.blocked)try{
    must(location.protocol==='file:','Скачайте файл на устройство перед открытием.')
    const word=document.getElementById('refLocal30_manifest')?.textContent
    must(word&&word.length==="""+str(4*((len(m)+2)//3))+""")
    const raw30=un64(word)
    must(await hash(raw30)==='"""+check+"""')
    const data30=await manifest(parse(raw30))
    must(data30.sync&&data30.head===BASE)
    await cloud272.refresh(data30,true)
    document.documentElement.dataset.iprLocalJournal='matched'
   }catch{
    live.fault=live.message='Не удалось подтвердить журнал в файле. Скачайте его заново и проверьте дату на устройстве.'
   }
   live.loading=false;notify()"""),
    )
    view=(
     ("""const z=l(),warn=waiting||notice()||!z,b=z?bad().length:0""",
      """const z=l(),warn=true,b=z?bad().length:0"""),
     ("""     if(h().offline||log.day<msDay()||offered())return status()
     if(h().failures.length)return 'Часть справочников недоступна'""",
      """     if(h().failures.length)return 'Часть справочников недоступна'
     if(h().offline||log.day<msDay()||offered())return status()"""),
     ("""const notice=()=>!!l()&&!h().reading&&(!clean(l())""","""const notice=()=>!!l()&&!h().reading&&h().failures.length>0&&(!clean(l())"""),
     ("""     if(!feedState27.web)return '<div class="cloud-note272">Эта копия работает без сети. Для смены редакции загрузите файл базы. На сайте журнал показывает дату последней проверки источников.</div>'""",
      """     if(!feedState27.web)return '<section class="cloud-brief272 is-late" id="cloudBrief272"><div><strong>'+(h().failures.length?'Проверьте файл':'Автономная копия')+'</strong><span>'+(l()?'Проверка от '+dateLabel(l().day):'Нет проверенного журнала')+'</span></div>'+(l()?route('Источники'):feedState27.fault?'<span>Скачайте файл заново.</span>':'')+'</section>'"""),
     ("""     const recheck=b58('cloudRead272',waiting?'Проверяем…':'Проверить выпуск','secondary58',waiting?'disabled':'')""",
      """     const recheck='<a class="secondary58" style="display:inline-flex;align-items:center;min-height:44px" href="https://sochinecpo-ctrl.github.io/import-pro-data/" target="_blank" rel="noopener noreferrer" referrerpolicy="no-referrer">Открыть сайт ↗</a>'"""),
     ("""Можно проверить новый выпуск на сайте. Инвойсы и ответы остаются на устройстве.""",
      """Этот файл сам не обновляется. Скачайте свежую копию с сайта. Инвойсы и ответы остаются на устройстве."""),
     ("""'. Проверьте подключение и повторите.'),'caution'):''""",
      """'. Скачайте файл заново.'),'caution'):''"""),
     ("""    if(!feedState27.web||z.status!=='error'||pageChanged27()||""",
      """    if(z.status!=='error'||pageChanged27()||"""),
     ("""document.documentElement.dataset.iprEdition!=='valid'||z.day>today()""",
      """document.documentElement.dataset.iprLocalJournal!=='matched'||z.day>today()"""),
     ("""meta.outcome!==log.status||document.documentElement.dataset.iprEdition!=='valid'||""",
      """meta.outcome!==log.status||document.documentElement.dataset.iprLocalJournal!=='matched'||"""),
     ("""if(q.format!=='ipro-display/1'||q.day!==z.day||q.at!==z.at""",
      """if(q.format!=='ipro-frozen/1'||q.day!==z.day||q.at!==z.at"""),
    )
    from .code_holds import EDITS
    from . import period_watch, price_proof
    return ((2,sb.DAY_START,sb.DAY_NEW,day+sb.efficiency.CORE+price_proof.EDITS+sb.efficiency.SEARCH_132+sb.search_feedback.CORE+period_watch.EDITS+EDITS),(5,sb.START,sb.DISPLAY_NEW,view))
def rewrite(html,m,reverse=False):
    hits=sb.PIN.findall(html)
    require(len(hits)==1,FAIL)
    pins=c.decode(hits[0])
    require(len(pins)==6,FAIL)
    def pin(b):return [len(b.decode('utf-8').encode('utf-16-le'))//2,c.sha(b)]
    for i,marker,prior,rules in edits(m):
        require(html.count(marker)==1,FAIL)
        start=html.index(marker)+len(b'<script>')
        stop=html.index(b'</script>',start)
        before=after=html[start:stop]
        require(pin(before)==pins[i]and(reverse or pins[i]==prior),FAIL)
        for a,b in (reversed(rules)if reverse else rules):
            x,y=(b.encode(),a.encode())if reverse else(a.encode(),b.encode())
            require(after.count(x)==1 and y not in after,FAIL+' · '+str(i)+' · '+x[:51].decode('utf-8','ignore'))
            after=after.replace(x,y,1)
        pins[i]=pin(after)
        require(not reverse or pins[i]==prior,FAIL)
        html=html[:start]+after+html[stop:]
    return html.replace(b'const expected='+hits[0]+b'\n',b'const expected='+c.raw(pins)+b'\n',1)

def _display(table,guide,files):
    source=sb.display_source(with_table=bool(table),with_guide=bool(guide)).decode('utf8')
    def sub(x,y):
     nonlocal source
     require(source.count(x)==1,FAIL)
     source=source.replace(x,y,1)
    def cut(a,b,x):
     nonlocal source
     require(source.count(a)==1 and source.count(b)==1,FAIL)
     i=source.index(a);j=source.index(b,i+len(a));source=source[:i]+x+source[j:]
    sub('!/^https?:$/.test(location.protocol)',"location.protocol!=='file:'")
    sub("if(receipt.format!=='ipro-display/1')return","if(receipt.format!=='ipro-frozen/1')return")
    sub("let state='loading',checked=0,busy=false","const state='valid'")
    sub("p('На сайте — расчётная база от '+d(r.date)+', редакция № '+r.release+'. Для сохранённой поставки проверьте её собственную дату.')",
    """p('База в этом файле от '+d(r.date)+', редакция № '+r.release+'. Для сохранённой поставки проверьте её собственную дату.')
    p('Снимок для работы без сети. Откройте сайт, чтобы проверить новые выпуски.',true)""")
    sub("el('summary','Журнал сайта')","el('summary','Проверка базы в файле')")
    sub("r.passed<15?'Сверено '+r.passed","r.passed<15?'В копии сверено '+r.passed")
    sub("'. Файлы сайта сверены '+stamp(checked)+'.'", "'. Проверка сохранена в файле.'")
    cut("const btn=el('button',busy?",'const focus=document.activeElement\nconst previous=body.contains',"""const link=outdoor('https://sochinecpo-ctrl.github.io/import-pro-data/','Открыть сайт')
    tools.append(link,outdoor(tasks+r.source.run,'Запуск на GitHub'))
    list.append(tools)
    """)
    sub("(next||(previous==='BUTTON'?btn:link))","(next||link)")
    source=source[:source.index('const validate=async(path')]
    if table:
     require(pt.FILE in files,FAIL)
     sub("База сайта от ","База в файле от ")
     sub("const compressed=await validate('ett-table.json.gz?v='+t.sha256,t,ctrl.signal)","const compressed=await frozenPrinted(t)")
     sub("await validate('ett-table.json',receipt.printedMeta,ctrl.signal)","ensure(receipt.printed.table.sha256===t.sha256)")
    if guide:
     require(fg.FILE in files,FAIL)
     sub("const buf=await validate('fts-guide.json.gz?v='+m.sha256,m,ctrl.signal)", "const buf=await frozenPrinted(m,'ftsLocal29')")
    if table or guide:
     source+="""
    async function frozenPrinted(pin,element='printedLocal29'){
     const raw=document.getElementById(element)?.textContent
     if(!raw||raw.length!==4*Math.ceil(pin.bytes/3))throw Error('bad')
     const bytes=Uint8Array.from(atob(raw),x=>x.charCodeAt(0))
     if(bytes.length!==pin.bytes||btoa(atob(raw))!==raw)throw Error('bad')
     const sha=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),v=>v.toString(16).padStart(2,'0')).join('')
     if(pin.sha256!==sha)throw Error('bad')
     return bytes
    }
    """
    source+="""let last=nowDay()
    const onReturn=()=>{const day=nowDay();if(last!==day){last=day;draw()}}
    document.addEventListener('ipro:roll-day',onReturn)
    document.addEventListener('visibilitychange',()=>{if(!document.hidden)onReturn()})
    window.addEventListener('pageshow',onReturn)
    })
    """
    require(all(x not in source for x in ['validate(\'fts-guide.json','fetch(','XMLHttpRequest','navigator.sendBeacon','</script','stamp(checked)','busy?','./status.html']),FAIL)
    return source.encode()

def scope(m,original):
    # A rollback or a new release may not match the base inside this HTML.
    # Never label a different built-in tariff as the current calculation version.
    obj=c.decode(m)
    require(obj.get('simulation',False)is False,FAIL)
    key=re.findall(rb"const SCHEMA='importpro/27[.]1', BASE='([0-9a-f]{64})', PACK=",original)
    return bool(obj.get('sync')and len(key)==1 and key[0].decode()==obj.get('head')
                and obj.get('sync',{}).get('head')==obj['head'])

def inputs(site,m,ip,eac,table,guide):
    # Every input name comes from an explicit schema. Do not walk the workspace.
    files={'refLocal30_'+k:v for k,v in supplements(site,m).items()}
    def attach(slot,key,pin):
        require(slot not in files and type(pin)is dict and type(pin.get('bytes'))is int and
                0<pin['bytes']<14_000_000 and re.fullmatch('[a-f0-9]{64}',pin.get('sha256','')),FAIL)
        p=site/key
        require(not p.is_symlink()and p.resolve()==p and p.is_file()and p.stat().st_size==pin['bytes'],FAIL)
        x=p.read_bytes()
        require(len(x)==pin['bytes']and c.sha(x)==pin['sha256'],FAIL)
        files[slot]=(key,x)
    if guide:attach('ftsLocal29',fg.FILE,guide)
    if table:attach('printedLocal29',pt.FILE,table['table'])
    if ip:attach('troisLocal23',t.FILE,ip['stats'])
    if eac:
        for q in eac['days']:
            key=ec.path(q['stamp'])
            attach('eacLocal24_'+key[4],key,q)
        if eac.get('org'):attach('eacLocal24_7','eac-7.json.gz',eac['org'])
        for key,pin in sorted(ec.daily_history.listing(eac).items()):
            attach('eacPast29_'+str(int(key[8:10])),key,pin)
    require(len(files)==len({k for k,_ in files.values()}),FAIL)
    return files

def frozen(site,original,event,m,backup,ip=None,eac=None,table=None,guide=None):
    """Construct only from an already checked base and the official public manifest.
    Failure to fit is explicit. No silent substitution of yesterday's file."""
    if not scope(m,original):return None
    info=sb.payload(event,m,backup,ip=ip,eac=eac,table=table,guide=guide)
    info['format']='ipro-frozen/1'
    plain=c.raw(info)
    require(b'<' not in plain and b'>' not in plain and len(plain)<sb.receipt_limit(eac,backup),FAIL)
    files=inputs(c.P(site).resolve(),m,ip,eac,table,guide)
    if len(original)+sum(4*((2+len(x))//3)for k,x in files.values())>=MAX_HTML:return None
    source=_display(table,guide,{f for f,x in files.values()})
    additions=[]
    for tag,(name,value)in files.items():
        marker=tag.encode()+b'"'
        require(marker not in original and re.fullmatch('[a-zA-Z0-9_]{3,36}',tag),FAIL)
        part=b'<div hidden aria-hidden="true" inert style="display:none" id="'+marker+b'>'+base64.b64encode(value)+b'</div>'
        require(base64.b64decode(part.partition(b'>')[2].partition(b'<')[0],validate=True)==value,FAIL)
        additions.append(part)
    marker=sb.OPEN+plain+sb.LOAD+source+sb.CLOSE
    patched=rewrite(sb.display_units(sb.local_day(original)),m)
    if sb.START in original:
        from . import workpack
        require(b'id="kit127"' not in original,FAIL)
        additions.append(workpack.embedded())
    suffix=b''.join(additions)+marker
    require(patched.count(sb.END)==1 and patched.rstrip(b'\n').endswith(sb.END) and suffix not in patched,FAIL)
    html=sb.boot(patched,marker).replace(sb.END,suffix+sb.END)
    require(html.count(suffix)==1 and html.rstrip(b'\n').endswith(suffix+sb.END),FAIL)
    # Reverse both the content insertion and each bounded script edit.
    base=sb.boot(html.replace(suffix,b''),marker,reverse=True)
    require(sb.local_day(sb.display_units(rewrite(base,m,True),reverse=True),reverse=True)==original,FAIL)
    return html if len(html)<MAX_HTML else None

def as_zip(html):
    require(type(html)is bytes and 0<len(html)<MAX_HTML,FAIL)
    out=io.BytesIO()
    entry=zipfile.ZipInfo(MEMBER,(1980,1,1,0,0,0))
    entry.create_system=3
    entry.external_attr=0o100644 << 16
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,allowZip64=False)as z:
        z.writestr(entry,html,compress_type=zipfile.ZIP_DEFLATED,compresslevel=3)
    value=out.getvalue()
    if len(value)>=MAX_ZIP:return None
    with zipfile.ZipFile(io.BytesIO(value))as z:
        require(z.namelist()==[MEMBER]and z.read(MEMBER)==html,FAIL)
    return value

def prepare(site,original,event,m,backup,**opts):
    html=frozen(site,original,event,m,backup,**opts)
    return as_zip(html) if html is not None else None

def info(data):
    if data is None:return None
    require(type(data)is bytes and 0<len(data)<MAX_ZIP,FAIL)
    return sb.file_info(data)

def local(folder):
    p=c.P(folder)/FILE
    require(not p.is_symlink()and(not p.exists()or p.is_file()and 0<p.stat().st_size<MAX_ZIP),FAIL)
    return info(p.read_bytes())if p.exists()else None

def verify_member(data,html):
    """Require precisely one regular file, no comments or extensions.
    The archive digest is independently pinned by both the site manifest and status page.
    A different zlib version may encode identical bytes differently. Comparing two
    recompressions would therefore reject a legitimate download on another platform."""
    require(type(data)is bytes and 0<len(data)<MAX_ZIP and
            type(html)is bytes and 0<len(html)<MAX_HTML,FAIL)
    name=MEMBER.encode('ascii')
    # Sizes below exclude both filenames. The expected plain size comes only from
    # rebuilding the known public inputs. Never allocate according to the zip header.
    n=len(data)-30-46-22-2*len(name)
    require(n>0,FAIL)
    body=struct.pack('<HHHHHIIIHH',20,0,8,0,33,zlib.crc32(html),n,len(html),len(name),0)
    local=struct.pack('<I',0x04034b50)+body+name
    central=(struct.pack('<IH',0x02014b50,0x0314)+body+
             struct.pack('<HHHII',0,0,0,0o100644<<16,0)+name)
    tail=struct.pack('<IHHHHIIH',0x06054b50,0,0,1,1,len(central),len(local)+n,0)
    require(data.startswith(local)and data.endswith(central+tail),FAIL)
    reader=zlib.decompressobj(-15)
    try:
        result=reader.decompress(memoryview(data)[len(local):len(local)+n],len(html)+1)
    except zlib.error:
        raise c.Refuse(FAIL)from None
    require(reader.eof and not reader.unused_data and not reader.unconsumed_tail and result==html,FAIL)

def verify(folder,original,doc):
    p=c.P(folder)/FILE
    if not p.exists():
        require(not p.is_symlink(),FAIL)
        return
    # No extraction. Rebuild first, then verify metadata and every byte of the HTML.
    require(sb.OPEN in doc and not p.is_symlink()and p.is_file()and 0<p.stat().st_size<MAX_ZIP,FAIL)
    event=c.decode(doc.split(sb.OPEN,1)[1].split(sb.LOAD,1)[0])['source']
    m,backup=sb.read_files(folder)
    expected=frozen(folder,original,event,m,backup,ip=t.check_pair(*t.local_files(folder)),
                     eac=ec.local(folder),table=pt.local(folder),guide=fg.local(folder))
    verify_member(p.read_bytes(),expected)
