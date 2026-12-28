"""One read-only receipt for the site. Reversible, tied to the actual files.
No input from the calculator. No rule, rate, approval or external response text.
"""
from .core import P, decode, raw, sha, require, day, re
from . import dailylog as dl, standby, federal

OPEN=b'<!--ipro-public-start--><script type="application/json" id="iproSourceReceipt">'
LOAD=b'</script><script id="iproSourceDisplay">'
CLOSE=b'</script><!--ipro-public-end-->'
END=b'\n</body></html>'
BAD='Не удалось связать сведения о проверке с сайтом'
KEYS=('run','attempt','event','operation','start')

def origin(who):
    require(type(who)is dict and all(k in who for k in KEYS),BAD)
    require(all(type(who[k])is int and 0<who[k]<=9007199254740991 for k in ('run','attempt')),BAD)
    require(who['operation'] in ('update','rollback','review','redeploy') and
            (who['event']=='workflow_dispatch' or who['event']=='schedule' and who['operation']=='update'),BAD)
    dl.canonical_time(who['start'])
    return {k:who[k] for k in KEYS}

def file_info(b):
    return dict(bytes=len(b),sha256=sha(b))

def payload(who,manifest,backup):
    require(type(manifest)is bytes and 0<len(manifest)<=900000,BAD)
    m=decode(manifest)
    require(type(m)is dict and m.get('simulation',False)is False and day(m.get('date')) and
            all(type(m.get(k))is int and 0<m[k]<=10000000 for k in ('release','codes')) and
            type(m.get('head'))is str and dl.HEX.fullmatch(m['head']),BAD)
    out=dict(format='ipro-display/1',source=origin(who),date=m['date'],edition=m['head'],
             release=m['release'],codes=m['codes'],manifest=file_info(manifest),backup=None,
             reserve=None,passed=None,issues=[],day=None,at=None,outcome=None)
    log=m.get('sync')
    if log is not None:
        dl.valid(log,m['head'])
        issues=[dict(key=k,title=dl.TITLES[k],reason=dl.REASONS[log['steps'][k]['reason']])
                for k in dl.STEPS if log['steps'][k]['state']!='ok']
        out.update(day=log['day'],at=log['at'],outcome=log['status'],passed=len(dl.STEPS)-len(issues),issues=issues)
    if backup is not None:
        require(type(backup)is bytes and 0<len(backup)<=24000 and log and
                who['operation']in ('update','redeploy'),BAD)
        record=standby.check(decode(backup),log)
        def pick(q,names):
            return {k:q[k] for k in names.split()} if q else None
        out['backup']=file_info(backup)
        out['reserve']=dict(levels=record['levels'],archive=pick(record['archive'],'date pages pdf books'),
            comparison=pick(record['comparison'],'equal month codes rows distinct missingBasis'),
            weekly=pick(record['weekly'],'date number total paired review') if (record['weekly']or{}).get('total') else None,
            federal=federal.counts(record['taxBackup']),
            newest=(record['taxBackup']['index']or{}).get('newest'),
            repeats=[v['at'] for v in record['probes']],
            signals=sum(1 for v in record['sources'].values() if v['state']!='noData'),
            signalsTotal=len(standby.SOURCES))
        if 'tariff'in record:out['reserve']['tariff']=record['tariff']
        if 'nsiTime'in record:out['reserve']['nsiTime']=pick(record['nsiTime'],'updated pages')
        if 'portal'in record:out['reserve']['portal']=record['portal']['sections']
        if 'watch'in record:
            w=record['watch']
            out['reserve']['watch']=dict(group=w['group'],at=w['at'],results={k:v['state']for k,v in w['results'].items()})
    return out

def marker(who,manifest,backup):
    info=raw(payload(who,manifest,backup))
    source=P(__file__).with_name('sitebadge.js').read_bytes()
    require(b'<' not in info and b'>' not in info and len(info)<16000 and
            0<len(source)<50000 and b'</script' not in source.lower() and END not in source,BAD)
    return OPEN+info+LOAD+source+CLOSE

PIN=re.compile(rb'const expected=(\[\[[0-9]+,"[0-9a-f]{64}"\](?:,\[[0-9]+,"[0-9a-f]{64}"\]){5,7}\])\n')

def boot(html,addition,reverse=False):
    """Add two required script receipts without changing any prior hash or the verifier."""
    hits=PIN.findall(html)
    require(len(hits)==1,BAD)
    expected=decode(hits[0])
    content=addition[len(OPEN):-len(CLOSE)].split(LOAD)
    require(len(content)==2 and all(b'\r'not in x for x in content),BAD)
    pair=[[len(item.decode('utf8').encode('utf-16-le'))//2,sha(item)] for item in content]
    if reverse:
        require(len(expected)==8 and expected[-2:]==pair,BAD)
        amended=expected[:-2]
    else:
        require(len(expected)==6,BAD)
        amended=expected+pair
    return html.replace(b'const expected='+hits[0]+b'\n',b'const expected='+raw(amended)+b'\n',1)

# A reversible display correction in the sixth script. The tariff parser and
# proof compare the original source; never replace text in a user's sheet.
DISPLAY_OLD=[1179869,'e84370748d4217b6096eb44f375e3dafb3658196bf30c0714a9f7112ea402e08']
DISPLAY_NEW=[1180171,'3d28e3a9898b3f59b914cce2bec65ce4f67cb7bc78facd012d4af9d5af4616b5']
START=b'<script>\n/* Local catalogue'
STOP=b'</script><span hidden id="complete58">'
LABELS=(
    ('const Book31=(()=>{',"""const reportUnit28=v=>typeof v==='string'?v.replace(/за 1 1000 шт(?![а-яё.])/gi,'за 1 000 шт.'):v
const Book31=(()=>{"""),
    ("text:f?.text||shownRate(raw)||'Уточните ставку',ref,note,manual",
     "text:reportUnit28(f?.text||shownRate(raw)||'Уточните ставку'),ref,note,manual"),
    ("const rateData=(p,S)=>[tariff(p,S),p.pref","const rateData=(p,S)=>[reportUnit28(tariff(p,S)),p.pref"),
    ("'До преференции '+tariff(p,S),p.pref","'До преференции '+reportUnit28(tariff(p,S)),p.pref"),
    ("a.k,a.source,Control272.forms[a.rule.mode],a.rule.unit||''",
     "a.k,reportUnit28(a.source),Control272.forms[a.rule.mode],a.rule.unit==='1000 шт'?'1 000 шт.':a.rule.unit||''"),
    ("r.t.raw,r.dateRate,at.note+'С',whenShort","reportUnit28(r.t.raw),reportUnit28(r.dateRate),at.note+'С',whenShort"),
    ("ids.length-1,r.t.raw,r.dateRate,r.t.at","ids.length-1,reportUnit28(r.t.raw),reportUnit28(r.dateRate),r.t.at"),
    ("r.k,r.name,t.raw,t.proof?.[1]||'',r.dateRate,label(s,r)",
     "r.k,r.name,reportUnit28(t.raw),reportUnit28(t.proof?.[1]||''),reportUnit28(r.dateRate),label(s,r)"),
    ("r.p.origin,r.p.maker17,r.calc)","r.p.origin,r.p.maker17,reportUnit28(r.calc))")
)

def display_units(html,reverse=False):
    """Apply specific UI edits only to a known build. Verify both directions."""
    if b'id="check58"' not in html and START not in html and STOP not in html:
        return html
    require(html.count(START)==html.count(STOP)==1 and html.count(b'id="check58"')==1,BAD)
    start=html.index(START)+len(b'<script>')
    end=html.index(STOP)
    require(0<start<end,BAD)
    before=html[start:end]
    old,new=(DISPLAY_NEW,DISPLAY_OLD) if reverse else (DISPLAY_OLD,DISPLAY_NEW)
    def receipt(b):return [len(b.decode('utf8').encode('utf-16-le'))//2,sha(b)]
    require(receipt(before)==old,BAD)
    after=before
    for a,b in (reversed(LABELS) if reverse else LABELS):
        a,b=(b.encode(),a.encode()) if reverse else (a.encode(),b.encode())
        require(after.count(a)==1,BAD)
        after=after.replace(a,b,1)
    require(receipt(after)==new,BAD)
    pins=PIN.findall(html)
    require(len(pins)==1 and len(decode(pins[0]))==6 and decode(pins[0])[-1]==old,BAD)
    result=html[:start]+after+html[end:]
    return result.replace(b'const expected='+pins[0]+b'\n',b'const expected='+raw(decode(pins[0])[:-1]+[new])+b'\n',1)

def insert(html,who,manifest,backup):
    require(html.count(END)==1 and not html.split(END)[1].strip() and
            OPEN not in html and CLOSE not in html and LOAD not in html,BAD)
    addition=marker(who,manifest,backup)
    return boot(display_units(html),addition).replace(END,addition+END)

def strip(html,manifest,backup,who=None):
    """Restore the original core after verifying both web display adjustments."""
    if OPEN not in html:
        require(who is None and CLOSE not in html and LOAD not in html,BAD)
        return html
    require(html.count(OPEN)==html.count(LOAD)==html.count(CLOSE)==1,BAD)
    prefix,_,tail=html.partition(OPEN)
    info,_,after=tail.partition(LOAD)
    require(len(info)<16000 and LOAD in html and after.endswith((CLOSE+END,CLOSE+END+b'\n',CLOSE+END+b'\r\n')),BAD)
    r=decode(info)
    require(type(r)is dict and 'source'in r,BAD)
    original=marker(who if who is not None else r['source'],manifest,backup)
    core=display_units(boot(prefix+tail.partition(CLOSE)[2],original,reverse=True),reverse=True)
    require(insert(core,who if who is not None else r['source'],manifest,backup)==html,BAD)
    return core

def read_files(root):
    def get(path,limit):
        f=root/path
        require(not f.is_symlink() and f.resolve()==root.resolve()/path and f.is_file() and 0<f.stat().st_size<=limit,BAD)
        return f.read_bytes()
    return get('data/manifest.json',900000),get('reserve.json',24000) if (root/'reserve.json').exists() else None
