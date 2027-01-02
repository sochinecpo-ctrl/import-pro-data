"""One read-only receipt for the site. Reversible, tied to the actual files.
No input from the calculator. No rule, rate, approval or external response text.
"""
from .core import P, decode, raw, sha, require, day, re, Refuse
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

def filter_rows(log,reserve):
    """Bind filter flags to the digest, status and minute in each public list row."""
    from .core import MSK
    panel={}
    for k,r in log['steps'].items():
        local=dl.canonical_time(r['checked']).astimezone(MSK)
        level=(reserve or {}).get('levels',{}).get(k,'') if r['state']=='error' else ''
        panel[k]=[r['evidence'],local.strftime('%d.%m.%Y в %H:%M'),r['state']=='ok',r['reason']=='network',level]
    return panel

def retry_rounds(log,probes):
    """Last full sweep and the later, narrower requests share a public timestamp."""
    full=log['attempt']
    later=[v for v in probes if v['attempt']>full]
    if not later:
        return None
    # Never infer missing attempts from the hour or the state of the website.
    last=later[-1]['attempt']
    require([v['attempt'] for v in later]==list(range(full+1,last+1)) and last<=4,BAD)
    last_step=max(v['checked'] for v in log['steps'].values())
    require(last_step<=later[0]['at']<=later[-1]['at']<=log['at'] and log['status']=='error',BAD)
    return dict(full=full,last=last,finished=last_step,at=later[-1]['at'],
                trace=log['trace']['sha256'])

def payload(who,manifest,backup,ip=None,eac=None,table=None,guide=None):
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
        dl.against_release(log,m)
        issues=[dict(key=k,title=dl.TITLES[k],state=log['steps'][k]['state'],reason=dl.REASONS[log['steps'][k]['reason']])
                for k in dl.STEPS if log['steps'][k]['state']!='ok']
        out.update(day=log['day'],at=log['at'],outcome=log['status'],passed=len(dl.STEPS)-len(issues),issues=issues)
        from .period_watch import deadline_alert
        warning=deadline_alert(log['day'])
        if warning:out['deadlineAlert']=warning
    if backup is not None:
        require(type(backup)is bytes and 0<len(backup)<=24000 and log and
                who['operation']in ('update','redeploy'),BAD)
        try:
            parsed=decode(backup)
        except (ValueError,RecursionError):
            raise Refuse(BAD) from None
        record=standby.check(parsed,log)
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
        detail=retry_rounds(log,record['probes'])
        if detail:out['reserve']['rounds']=detail
        if 'tariff'in record:out['reserve']['tariff']=record['tariff']
        if 'ftsMatch'in record:
            out['reserve']['ftsMatch']=pick(record['ftsMatch'],'same eecOnly ftsOnly affected exampleCodes gaps excluded month')
        if 'ftsScope'in record:
            out['reserve']['ftsScope']=pick(record['ftsScope'],'cards files rows month newestRows newestCards codes')
        if 'nsiTime'in record:
            data=record['nsiTime']
            out['reserve']['nsiTime']=pick(data,'updated pages')
            if 'countries'in data:out['reserve']['nsiTime']['ru']=data['countries']['RU']
        if 'portal'in record:
            out['reserve']['portal']=record['portal']['sections']
            if 'formats'in record['portal']:
                out['reserve']['portalFormats']=record['portal']['formats']
            if 'taxCopies'in record['portal']:
                from . import tax_watch
                out['reserve']['taxCopies']=tax_watch.summary(record['portal'],record['taxBackup'])
        if 'readingWatch'in record:
            from .bulletin_watch import counts
            view=record['readingWatch']
            results=counts(view['results'])
            extra=record['portal']['sections']['gov']['added']-len(view['results'])+results['missing']
            out['reserve']['readingWatch']=dict(results,other=extra,at=view['at'],results=view['results'])
        if 'watch'in record:
            w=record['watch']
            out['reserve']['watch']=dict(group=w['group'],at=w['at'],results={k:v['state']for k,v in w['results'].items()})
            from .advisories import captions
            extra=captions(w)
            if extra:out['reserve']['watch']['more']=extra
    if ip is not None:
        from .trois import evidence
        out['trois']=evidence(ip)
        out['troisMeta']=file_info(raw(ip))
    if eac is not None:
        from .conformity import verify
        out['eac']=verify(eac)
        out['eacMeta']=file_info(raw(eac))
    if table is not None:
        from . import printed
        x=printed.evidence(table)
        printed.bound(x,log)
        require(x['status']!='read' or who['operation']=='update',BAD)
        if x['status']=='read'and (out.get('reserve')or{}).get('tariff'):
            t=out['reserve']['tariff']
            require(t['listHash']==x['table']['catalogue']and t['observed']==x['table']['rows'],BAD)
        out['printed']=x
        out['printedMeta']=file_info(raw(x))
    if guide is not None:
        from . import fts_guide as fg
        out['guide']=fg.evidence(guide)
        out['guideMeta']=file_info(raw(guide))
    if log is not None:out['panel']=filter_rows(log,out['reserve'])
    return out

READING_PIN='b6c3c41cfe973bd3a50cad3c3d1bdf939ce41d6697a9a9fcb7e0c8fb7e910ff0'

def reading_rows(data):
    """Dated editorial text only. No titles from the network can enter a script."""
    require(type(data)is bytes and 0<len(data)<37000 and sha(data)==READING_PIN and
            not any(t in data for t in (b'<',b'>',b'@',b'\\',b'http:',b'https:')),BAD)
    rows=decode(data)
    require(type(rows)is list and len(rows)==154,BAD)
    used=set()
    for r in rows:
        require(type(r)is list and len(r)==11 and all(type(r[i])is str for i in (0,1,2,5,6,7,8,9)),BAD)
        key,no,at,kind,page,level,topic,why,extra,alias,jan=r
        require(re.fullmatch('00012026122[1-68][0-9]{4}',key) and key not in used and
                re.fullmatch('[1-9][0-9]{0,4}(-р)?',no) and day(at).replace('-','')<=key[4:12] and
                type(page)is int and 0<page<=700 and type(kind)is int and 0<=kind<=3 and
                type(jan)is int and jan in (0,1) and level in ('P','C','I') and
                (level=='P')==bool(why) and 12<=len(topic)<=168 and max(map(len,(why,extra,alias)))<=300,BAD)
        used.add(key)
    return raw(rows)

PERIOD_PIN='2c96ef9e2f0d0a6ec0dae95a89ee2852b0eb58a949ccdd29098b9cd9a3ac6f28'

def period_rows(data):
    """Index of 39 time-limited notes. Only dates, codes and official card IDs."""
    require(type(data)is bytes and 0<len(data)<8000 and sha(data)==PERIOD_PIN and
            not any(t in data for t in (b'<',b'>',b'@',b'\\',b'http:',b'https:')),BAD)
    obj=decode(data)
    require(set(obj)=={'acts','notes'} and len(obj['acts'])==37 and len(obj['notes'])==39,BAD)
    for key,items in obj['acts'].items():
        url,num,adopted,published,effective,qualifier=items
        require(re.fullmatch('[0-9]{4,5}',key) and re.fullmatch('[0-9]{3}/'+key,url)
                and re.fullmatch('[1-9][0-9]{0,2}',num) and day(adopted)<=day(published)<=day(effective)
                and type(qualifier)is int and qualifier in (0,1),BAD)
    used=set();codes=set();refs={'11058','11088','11124','11125','11059','11089','11121'}
    for note,page,start,end,keys,listed in obj['notes']:
        require(re.fullmatch('[1-9][0-9]{1,2}',note) and note not in used and type(page)is int and 1<=page<=9
                and day(start)<='2026-12-21'<=day(end) and 1<=len(keys)==len(set(keys))<=2
                and len(listed)>0 and all(re.fullmatch('[0-9]{10}',x) for x in listed)
                and not codes.intersection(listed) and len(set(listed))==len(listed),BAD)
        used.add(note);refs.update(keys);codes.update(listed)
    require(refs==obj['acts'].keys() and len(codes)==102,BAD)
    return raw(obj)

def compact_source(data):
    """Drop code indentation only. Keep CSS, line breaks and source literals intact."""
    parts=data.split(b'`')
    # The only template string is the mobile stylesheet. If another literal
    # or multiline escape appears, review it before changing the packer.
    require(len(parts)==3 and parts[0].endswith(b'handStyle.textContent=') and
            parts[1].startswith(b'.iprHintMobile,') and b'\x24{' not in parts[1] and
            b'\\\n' not in data and b'\r' not in data and
            not re.search(rb'\\(?:\xe2\x80\xa8|\xe2\x80\xa9)',data),BAD)
    indent=re.compile(rb'(?m)^[ \t]+')
    return b'`'.join((indent.sub(b'',parts[0]),parts[1],indent.sub(b'',parts[2])))

def without_notes(data):
    """Remove whole-line JS comments, preserving line breaks and literals."""
    parts=data.split(b'`')
    require(len(parts)==3 and b'\\\n' not in data and b'\r' not in data and
            b'\xe2\x80\xa8' not in data and b'\xe2\x80\xa9' not in data and
            parts[0].endswith(b'handStyle.textContent=') and parts[1].startswith(b'.iprHintMobile,'),BAD)
    for i in (0,2):
        parts[i]=re.sub(rb'(?m)^[ \t]*//[^\n]*$',b'',parts[i])
    return b'`'.join(parts)

# Repeated selectors and properties in four static, local stylesheets.
# Compression is reversible. It is never run over payloads, text or remote URLs.
STYLE_BLOCKS=(
    (b'css',b'[',b"].join('\\n')",(b'.iprBox.iprBox',b'.iprBody ',b'.iprPortal',b'.iprRead',b'padding:',b'display:',b'line-height:',b'summary',
        b'font-size:',b'overflow-wrap:anywhere',b'text-align:left',b'min-height:44px',b'align-items:center',
        b'font-weight:',b'border-radius:',b'background:',b'margin:',b'color:',b'border:1px',b'14px',b'px ')),
    (b'handStyle', b'`', b'`', (b' #flow53.embedded58', b'!important', b'.f-body:has(#thumb264) .f-fact', b'font-size:', b'line-height:1', b'media screen and (max-width:640px)', b'.bill58 .money58', b'.f-titleline', b'{display:', b'padding', b'margin:0', b'.landing58 ', b'height:', b'grid-template-columns:minmax(0,', b'grid-column:', b'max-width:100%', b';overflow-wrap:anywhere', b'.iprOneLabel', b'#thumb264:not([open]) ', b'[data-f53=edit]>span', b';grid-row:')),
    (b'shortcutStyle',b'[',b"].join('\\n')",(b'#window58 #cloudPanel272 ',b'.iprShortcuts')),
    (b'compactVersion',b'[',b"].join('')",(b'#window58 #cloudPanel272 ',b'.iprVersion')),
)

def pack_css(js):
    for name,left,right,words in STYLE_BLOCKS:
        start=b' '+name+b'.textContent='+left
        stop=right+b'\n document.head.append('+name+b')'
        require(js.count(start)==1 and js.count(stop)==1,BAD)
        before,_,rest=js.partition(start)
        css,_,tail=rest.partition(stop)
        require(css and tail,BAD)
        code=css
        suffix=b''
        markers=(b'~',b'|',b'^',b'?',b'&',b'Q',b'X',b'Z',b'J',b'D',b'E',b'G',b'H',b'K',b'M',b'O',b'S',b'U',b'V',b'W',b'Y')
        if name==b'handStyle':
            markers=tuple(bytes([t])for t in b'~|^?&QXZJDEGAKBCSUVFY')
        require(len(words)<=len(markers)==len(set(markers)),BAD)
        for token,word in zip(markers,words):
            require(token not in css and word in css,BAD)
            code=code.replace(word,token)
            suffix+=b".replaceAll('"+token+b"','"+word+b"')"
        check=code
        for token,word in zip(markers,words):
            check=check.replace(token,word)
        require(check==css,BAD)
        js=before+start+code+right+suffix+stop[len(right):]+tail
    return js

def display_source(*,with_table=False,with_guide=False,with_december=False):
    def file(name,limit):
        path=P(__file__).with_name(name)
        require(path.is_file()and not path.is_symlink()and 0<path.stat().st_size<limit,BAD)
        return path.read_bytes()
    source=file('sitebadge.js',52000)
    guide=file('commodity_review.js',12500)+file('bulletins.js',14500)+file('period_help.js',14000)+file('panel_state.js',5000)+file('quick_sources.js',10000)+file('freshness.js',4200)
    # Only a site with an independently checked table can offer this drawer.
    if with_table: guide+=file('printed.js',16500)
    else: guide+=b'\n const printedUI=()=>{}\n'
    if with_guide:
        require(source.count(b'  printedUI()\n')==1,BAD)
        source=source.replace(b'  printedUI()\n',b'  printedUI()\n  guideUI()\n')
        guide+=file('fts_guide.js',16500)
    dates=period_rows(file('period-index.json',8000))
    marker=b'/*PERIOD-INDEX*/'
    require(guide.count(marker)==1,BAD)
    guide=guide.replace(marker,dates)
    static=reading_rows(file('bulletins.json',37000))
    a=b'/*PUBLIC-READING-GUIDE*/';b=b'/*PUBLIC-READING-ROWS*/'
    require(source.count(a)==guide.count(b)==1,BAD)
    # Keep the two vintages separate. The original 154 positions remain
    # byte-identical, including when replaying a receipt from December.
    supplement = b'/*DECEMBER-PAGES*/'
    hints = b'/*DECEMBER-NOTES*/'
    require(guide.count(supplement)==guide.count(hints)==1,BAD)
    if with_december:
        from .december_publications import navigation
        rows=navigation(decode(static))
        static+=b'.concat(late.rows)'
        more=b'const late='+rows+b'\n'+file('december_routes.js',3000)
        notes=b"if(r.no==='1807')return originNote(r)"
    else:
        more=notes=b''
    guide=guide.replace(supplement,more).replace(hints,notes)
    joined=source.replace(a,guide.replace(b,static))
    require(b'</script' not in joined.lower() and END not in joined and b'\r'not in joined,BAD)
    return compact_source(without_notes(pack_css(joined)))

def receipt_limit(eac,backup=None):
    # Keep the fixed allowance for the page. Authorize extra bytes only
    # from separately supplied, size-bounded inputs, never a claimed size
    # inside the rendered page. payload() validates backup with standby.check
    # before rendering. strip() re-creates and compares the whole marker.
    rows=eac.get('past') if type(eac)is dict else None
    history=min(len(raw(rows)),36000) if type(rows)is list and len(rows)<=60 else 0
    reserve=len(backup) if type(backup)is bytes and 0<len(backup)<=24000 else 0
    return 16000+history+reserve

def marker(who,manifest,backup,ip=None,eac=None,table=None,guide=None):
    from .december_publications import FIRST_DAY
    record=payload(who,manifest,backup,ip=ip,eac=eac,table=table,guide=guide)
    info=raw(record)
    require(b'<' not in info and b'>' not in info and len(info)<receipt_limit(eac,backup),BAD)
    late=(record.get('day') or '') >= FIRST_DAY
    return OPEN+info+LOAD+display_source(with_table=table is not None,with_guide=guide is not None,with_december=late)+CLOSE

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
DISPLAY_NEW=[1892134,'f2bb4af783f7a4b021d5fd53b37d1f52c1812e2d4238a99007cb64aa0a2f01c2']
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

from .plain_view import LABELS as VIEW
from .annex13_ui import DISPLAY as ANNEX_LABELS, CORE as ANNEX_CORE
from .dates_ui import DISPLAY as CALENDAR_LABELS, CORE as CALENDAR_CORE
LABELS+=VIEW+ANNEX_LABELS+CALENDAR_LABELS
ANNEX_CORE+=CALENDAR_CORE
from .invoice_day import DISPLAY as INVOICE_LABELS, CORE as INVOICE_CORE
LABELS+=INVOICE_LABELS
ANNEX_CORE+=INVOICE_CORE
from .invoice_clarity import DISPLAY as CLARITY_LABELS, CORE as CLARITY_CORE
LABELS+=CLARITY_LABELS
ANNEX_CORE+=CLARITY_CORE
from .price_terms import DISPLAY as PRICE_LABELS, CORE as PRICE_CORE
LABELS+=PRICE_LABELS
ANNEX_CORE+=PRICE_CORE
from .desk_labels import DISPLAY as DESK_LABELS, CORE as DESK_CORE
LABELS+=DESK_LABELS
ANNEX_CORE+=DESK_CORE
from .lookup_entry import CORE as LOOKUP_CORE, DISPLAY as LOOKUP_DISPLAY
LABELS+=LOOKUP_DISPLAY
ANNEX_CORE+=LOOKUP_CORE
from .lookup_events import DISPLAY as FIND_LABELS
LABELS+=FIND_LABELS
from .regional_day import DISPLAY as REGION_LABELS
LABELS+=REGION_LABELS
from .payment_dates import DISPLAY as PAYMENT_LABELS, CORE as PAYMENT_CORE
LABELS+=PAYMENT_LABELS
ANNEX_CORE+=PAYMENT_CORE
from .basis_dates import DISPLAY as BASIS_LABELS, CORE as BASIS_CORE
LABELS+=BASIS_LABELS
ANNEX_CORE+=BASIS_CORE
from .page_reader import CORE as READER_CORE
ANNEX_CORE+=READER_CORE
from .open_day import CORE as VISIT_CORE, DISPLAY as VISIT_LABELS
ANNEX_CORE+=VISIT_CORE
LABELS+=VISIT_LABELS
from .vehicle_day import CORE as VEHICLE_CORE
ANNEX_CORE+=VEHICLE_CORE
from .day_check import DISPLAY as DATE_DESK
LABELS+=DATE_DESK
from .note_help import DISPLAY as NOTE_UI, CORE as NOTE_HELP
LABELS+=NOTE_UI
ANNEX_CORE+=NOTE_HELP
from .row_titles import CORE as ROW_TITLES
ANNEX_CORE+=ROW_TITLES
from .declaration_mass import DISPLAY as WEIGHT_LABELS, CORE as WEIGHT_CORE
LABELS+=WEIGHT_LABELS
ANNEX_CORE+=WEIGHT_CORE
# Keep scope and sensitive fields visible before the user chooses a file.
LABELS+=(
 ("Все позиции · '+a.n+'. Поиск и фильтры не ограничивают выгрузку.",
  "Все позиции · '+a.n+'. Фильтры не меняют состав файла."),
 ('Полный расчёт по позициям, курсы, ставки и основания',
  'Все товары, артикулы и марки, ставки и курсы'),
 ('Одна страница. Три суммы, допущения и дата базы',
  'Одна страница. Суммы, условия и даты без списка товаров'),
 ('Три суммы, состав платежей и таблица товаров',
  'Платежи и список товаров с артикулами и марками'),
 ('Восстановление ввода с повторной проверкой условий',
  'Ввод и цены. Для Excel также имена файла и листа'),
)

from .presentation import RULES as PRESENTATION
from .evidence import CORE as CHECK_98, DISPLAY as PROOF_98, compose
# A review-only reader is inserted within the previously sealed trade-mark
# viewer. Compose the nested anchor before testing that every pair is unique.
LABELS=compose(LABELS,PRESENTATION)
ORIGINAL_LABELS_98=LABELS
ANNEX_CORE=compose(ANNEX_CORE,CHECK_98)
LABELS=compose(LABELS,PROOF_98)
from . import efficiency

# Only abbreviate repetitive directory names in the original list of PDF
# attachments. Both the source and inverse are checked byte for byte. No
# DOM, JavaScript imports, expressions, network inputs or invoice data.
REF_START=b'     const inventory='
REF_HASH='99575f64612bec90e6c77464550f4bca71727faee11492c332cd8e2adb2f6a2d'
REF_WORDS=(b'https://docs.eaeunion.org/upload/iblock/',b'origin/cache/objects/',
           b'https://eec.eaeunion.org/',b'https://docs.eaeunion.org/',b'/catr/ett/',
           b'eec-acts/',b'https://')
def local_index(script,reverse=False):
    require(script.count(REF_START)==1,BAD)
    first,_,body=script.partition(REF_START)
    value,sep,last=body.partition(b'\n')
    require(sep and first and last,BAD)
    words=list(zip((bytes([m])for m in b'~!*^|{}'),REF_WORDS))
    suffix=b''.join(b".replaceAll('"+k+b"','"+v+b"')"for k,v in words)
    sep1=b'.concat('
    start=b"JSON.parse('"
    tail=b"'"+suffix+b').flat(1)'
    if reverse:
        require(value.startswith(start)and value.endswith(tail),BAD)
        short=value[len(start):-len(tail)]
        for k,v in words:short=short.replace(k,v)
        require(short.count(b'\n')==0 and short.count(b'\\n')==0,BAD)
        two=decode(short)
        require(type(two)is list and all(type(z)is list for z in two)and [len(z)for z in two]==[357,20,14,240],BAD)
        expanded=raw(two[0])+sep1+b','.join(raw(z)for z in two[1:])+b')'
        require(sha(expanded)==REF_HASH,BAD)
    else:
        require(sha(value)==REF_HASH and value.count(sep1)==1 and value.endswith(b')'),BAD)
        left,right=value[:-1].split(sep1)
        # The dictionary changes string content in JSON data only.
        short=b'['+left+b','+right+b']'
        require(raw(decode(short))==short,BAD)
        require(not any(t in short for t in (b"'",b'\\',b'<',b'\n',b'\r',b'\xe2\x80\xa8',b'\xe2\x80\xa9')),BAD)
        for k,v in words:
            require(k not in short and v in short,BAD)
            short=short.replace(v,k)
        expanded=start+short+tail
    return first+REF_START+expanded+sep+last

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
    after=local_index(before,True) if reverse else before
    for a,b in (reversed(LABELS) if reverse else LABELS):
        a,b=(b.encode(),a.encode()) if reverse else (a.encode(),b.encode())
        require(after.count(a)==1,BAD)
        after=after.replace(a,b,1)
    if not reverse:after=local_index(after)
    require(receipt(after)==new,BAD)
    pins=PIN.findall(html)
    require(len(pins)==1 and len(decode(pins[0]))==6 and decode(pins[0])[-1]==old,BAD)
    result=html[:start]+after+html[end:]
    return result.replace(b'const expected='+pins[0]+b'\n',b'const expected='+raw(decode(pins[0])[:-1]+[new])+b'\n',1)

# Use a single civil day for the daily report, calendar and date confirmation.
# Pinned input, reversible clock change and bounded selection of the starting edition.
DAY_OLD=[6515560,'ea979d3a7217f4caeaaa2f6b456a3860202d5c798cbc46309b7d7618a10fe7db']
DAY_NEW=[6628902,'5334f0ecb4c2b8be14a5d0218fa9b95ee2c85b533c06de215c726212f5167877']
DAY_FROM=b"today=()=>new Date().toLocaleDateString('sv-SE')"
DAY_TO=b"today=()=>Feed27.cloud.dayMSK(Date.now())"
PATH_FROM="  let j=i\n  while(j>0&&m.versions[j].delta&&!dbs.has(m.versions[j].id)){\n   const x=m.versions[j]\n   if(x.full&&i-j>=6)break\n   j--\n  }".encode()
PATH_TO="  // Reuse a verified in-memory edition if at most six deltas cost less than a full image.\n  // When there is no such edition, use the closest full file, including on legacy chains.\n  let j=i,anchor=-1,saved=-1,cost=0,limit=Infinity\n  while(j>=0){\n   const x=m.versions[j]\n   if(anchor<0&&x.full){anchor=j;limit=cost+x.full.bytes}\n   if(i-j<=6&&dbs.has(x.id)&&cost<limit){saved=j;break}\n   if(!j||!x.delta||(anchor>=0&&(i-j>=6||cost>=limit)))break\n   cost+=x.delta.bytes\n   j--\n  }\n  j=saved>=0?saved:anchor\n  must(j>=0,'В истории не найден полный снимок. Сохранена прежняя база.')".encode()
DAY_START=b"<script>\n'use strict';\nconst tnvedLookup = {};"
LOADING_OLD='<strong>Проверяю программу и справочники</strong><p>Если экран остаётся на месте, откройте исходный HTML в браузере с включённым JavaScript. Файл можно восстановить из архива.</p>'.encode()
LOADING_NEW="""<style>
#boot58{overflow:auto;box-sizing:border-box;overscroll-behavior:contain;overflow-wrap:anywhere}
#boot58 .start26{display:block;max-width:490px;margin:10vh auto 0;padding:24px;background:white;border:1px solid #d9e4e9;border-radius:20px}
#boot58 .start26 b{display:block;font-size:19px;color:#006c56;margin-bottom:14px}
#boot58 .start26 strong{display:block;font-size:clamp(19px,4vw,26px);line-height:1.25;letter-spacing:-.02em}
#boot58 .start26 p{font-size:15px;line-height:1.45;margin:12px 0 0;color:#435969}
#boot58 .start26 .later26{visibility:hidden;max-height:0;overflow:hidden;margin-top:0;animation:show26 0s step-end 9s forwards}
@keyframes show26{to{visibility:visible;max-height:none;overflow:visible;margin-top:10px}}
@media(max-height:500px),(max-width:359px){
 #boot58{padding:16px!important}
 #boot58 .start26{padding:16px;margin:3vh auto 0}
 #boot58 .start26 p{margin-top:8px}
 #boot58 .start26 b{margin-bottom:8px}
 #boot58 .start26 strong{font-size:19px}
}
</style><div class="start26"><b>Импорт PRO</b><strong>Загружаем и проверяем справочники…</strong>
<p>Файл поставки останется на вашем устройстве.</p>
<p class="later26">Загрузка занимает больше времени, чем обычно. Если экран не меняется, проверьте соединение и обновите страницу.</p>
<noscript><style>
body>#boot58~*,#boot58 .start26>strong,#boot58 .start26>p{display:none!important}
#boot58 noscript{display:block!important}
</style><strong>Для расчёта нужен JavaScript</strong>
<p>Включите JavaScript в настройках браузера и обновите страницу. Если вы просматриваете файл в почте, откройте его в браузере.</p></noscript></div>""".encode()

# Unique, reversible UI literals in the companion screens. No effect on amounts.
COMPACT_SEARCH=(
    ("productField8('sku43','Артикул','Код товара у продавца'", "productField8('sku43','Артикул','A-125'",1),
    ('placeholder="Например, смартфон или 8517130000"', 'placeholder="Смартфон" aria-description="Укажите название товара или код ТН ВЭД."',1),
    ("window.innerWidth<520?'Смартфон или 8517130000'", "window.innerWidth<520?'Смартфон или код'",2),
)

def local_day(html,reverse=False):
    """Restore the original script and its exact checksum on unpack."""
    if DAY_START not in html and b'id="check58"'not in html and START not in html:
        return html
    pins=PIN.findall(html)
    require(len(pins)==1 and html.count(DAY_START)==1,BAD)
    expected=decode(pins[0])
    old,new,x,y=(DAY_NEW,DAY_OLD,DAY_TO,DAY_FROM) if reverse else (DAY_OLD,DAY_NEW,DAY_FROM,DAY_TO)
    require(len(expected)==6 and expected[2]==old,BAD)
    start=html.index(DAY_START)+len(b'<script>')
    end=html.find(b'</script>',start)
    require(end>start,BAD)
    a=html[start:end]
    require(a.count(x)==1 and y not in a,BAD)
    before,after=(PATH_TO,PATH_FROM)if reverse else(PATH_FROM,PATH_TO)
    require(a.count(before)==1 and after not in a,BAD)
    b=a.replace(x,y,1).replace(before,after,1)
    for old_hint,new_hint,count in COMPACT_SEARCH:
        left,right=(new_hint,old_hint) if reverse else (old_hint,new_hint)
        require(b.count(left.encode())==count and right.encode()not in b,BAD)
        b=b.replace(left.encode(),right.encode(),count)
    for x13,y13 in (reversed(ANNEX_CORE) if reverse else ANNEX_CORE):
        left,right=(y13,x13) if reverse else (x13,y13)
        require(b.count(left.encode())==1,BAD)
        b=b.replace(left.encode(),right.encode(),1)
    for buf,spec in ((a,old),(b,new)):
        require(sha(buf)==spec[1] and len(buf.decode().encode('utf-16-le'))==spec[0]*2,BAD)
    expected[2]=new
    replaced=(html[:start]+b+html[end:]).replace(b'const expected='+pins[0]+b'\n',b'const expected='+raw(expected)+b'\n',1)
    old_note,new_note=(LOADING_NEW,LOADING_OLD) if reverse else (LOADING_OLD,LOADING_NEW)
    require(replaced.count(old_note)==1 and new_note not in replaced,BAD)
    return replaced.replace(old_note,new_note,1)

# A separately pinned, reversible restriction. DAY_OLD and DAY_NEW remain
# mandatory on the way to and from this additional stop. A changed formula
# or modified warning in either script must abort the build.
PERIOD_STOP=[6629153,'8526f250364dd20e45e375c2e14178beaa6880b9c7c3fe22518c1f00ce2dbbfd']

ALL_EXPIRIES=[6637214,'475ecd390fa5ba989c1de65c87143518e7209a7315ac62c260788b82c19283dd']

SHARE_128=[6646081,'8f9685f534a0e85f82d22bef104e89692f67cf472de6d3bc9c6c828ed9ade75e']

INPUT_129=[6648125,'d7772880f2252b7c680f38db7003722d1b3398c7c7bc5e8ab6751c5be4c23543']

# The search prompts have their own pin. Both original calculation
# intermediates, SHARE_128 and INPUT_129, still have to match in both directions.
SEARCH_132=[6649869,'efc2510094dba83c9896033ab03138167eb1fcd6cb6bee3b3fea6c098ec99371']

from . import search_feedback

FEEDBACK_133=[6650302,'5c269488c991aae86534ddf9edac2eff2ff01f2b522ec5d44eb8f8755f02daaa']

def field_feedback(html,reverse=False):
    return _apply_periods(html,reverse,search_feedback.CORE,SEARCH_132,FEEDBACK_133)

def search_prompts(html,reverse=False):
    return _apply_periods(html,reverse,efficiency.SEARCH_132,INPUT_129,SEARCH_132)

def price_proof(html,reverse=False):
    from .price_proof import EDITS
    return _apply_periods(html,reverse,EDITS,SHARE_128,INPUT_129)

def fast_share(html,reverse=False):
    return _apply_periods(html,reverse,efficiency.CORE,ALL_EXPIRIES,SHARE_128)

def restrict_periods(html,reverse=False):
    from .code_holds import EDITS
    return _apply_periods(html,reverse,EDITS,DAY_NEW,PERIOD_STOP)

def restrict_calendar(html,reverse=False):
    from .period_watch import EDITS
    return _apply_periods(html,reverse,EDITS,PERIOD_STOP,ALL_EXPIRIES)

def _apply_periods(html,reverse,edits,prior,target):
    if DAY_START not in html and b'id="check58"' not in html and START not in html:
        return html
    matches=PIN.findall(html)
    require(len(matches)==1 and html.count(DAY_START)==1,BAD)
    pins=decode(matches[0])
    old,new=(target,prior) if reverse else (prior,target)
    require(len(pins)==6 and pins[2]==old,BAD)
    start=html.index(DAY_START)+len(b'<script>')
    end=html.find(b'</script>',start)
    require(end>start,BAD)
    before=after=html[start:end]
    for a,b in (reversed(edits) if reverse else edits):
        x,y=(b.encode(),a.encode()) if reverse else (a.encode(),b.encode())
        require(after.count(x)==1 and y not in after,BAD)
        after=after.replace(x,y,1)
    for code,expected in ((before,old),(after,new)):
        require(sha(code)==expected[1] and len(code.decode().encode('utf-16-le'))==expected[0]*2,BAD)
    pins[2]=new
    return (html[:start]+after+html[end:]).replace(b'const expected='+matches[0]+b'\n',
                                                   b'const expected='+raw(pins)+b'\n',1)

def insert(html,who,manifest,backup,ip=None,eac=None,table=None,guide=None):
    require(html.count(END)==1 and not html.split(END)[1].strip() and
            OPEN not in html and CLOSE not in html and LOAD not in html,BAD)
    addition=marker(who,manifest,backup,ip=ip,eac=eac,table=table,guide=guide)
    base=price_proof(fast_share(restrict_calendar(restrict_periods(local_day(html)))))
    return boot(display_units(field_feedback(search_prompts(base))),addition).replace(END,addition+END)

def strip(html,manifest,backup,who=None,ip=None,eac=None,table=None,guide=None):
    """Restore the original core after verifying both web display adjustments."""
    if OPEN not in html:
        require(who is None and ip is None and guide is None and CLOSE not in html and LOAD not in html,BAD)
        return html
    require(html.count(OPEN)==html.count(LOAD)==html.count(CLOSE)==1,BAD)
    prefix,_,tail=html.partition(OPEN)
    info,_,after=tail.partition(LOAD)
    require(len(info)<receipt_limit(eac,backup) and LOAD in html and after.endswith((CLOSE+END,CLOSE+END+b'\n',CLOSE+END+b'\r\n')),BAD)
    r=decode(info)
    require(type(r)is dict and 'source'in r,BAD)
    original=marker(who if who is not None else r['source'],manifest,backup,ip=ip,eac=eac,table=table,guide=guide)
    core=display_units(boot(prefix+tail.partition(CLOSE)[2],original,reverse=True),reverse=True)
    core=search_prompts(field_feedback(core,reverse=True),reverse=True)
    core=local_day(restrict_periods(restrict_calendar(fast_share(price_proof(core,True),True),reverse=True),reverse=True),reverse=True)
    require(insert(core,who if who is not None else r['source'],manifest,backup,ip=ip,eac=eac,table=table,guide=guide)==html,BAD)
    return core

def read_files(root):
    def get(path,limit):
        f=root/path
        require(not f.is_symlink() and f.resolve()==root.resolve()/path and f.is_file() and 0<f.stat().st_size<=limit,BAD)
        return f.read_bytes()
    return get('data/manifest.json',900000),get('reserve.json',24000) if (root/'reserve.json').exists() else None
