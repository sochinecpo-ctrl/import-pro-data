"""Read-only references for public notices. No ownership of money, approvals or source status.
Only fixed official URLs may be opened. No text from a remote page goes into the report.
"""
from __future__ import annotations
from .core import P,read,put,digest,sha,re,require,urllib
from . import dailylog as dl
DOCS='https://docs.eaeunion.org'
ERR='Нет подтверждения контрольных документов'
FNS='https://www.nalog.gov.ru/rn77/taxation/technological_collection/'
PRAVO='https://publication.pravo.gov.ru/document/0001202610150037'
FINGER='7de4a3425e41191a9a26e8482c91621573ca4972484c206324842b174858644d'
# Numeric IDs refer to one publication. Digest of each complete API row, and of
# the trade directory entry where applicable. New IDs are never classified by keyword.
REFERENCE={
 '11131':('c7d1e963ae9c44b98bbb0ed0a31887fc75742215c075f5dcb1f85a7eb5c8418b',None),
 '11132':('3d5e33c75875b50e7bd7b6ed9cd0d87c8bbc874c2221de4061b2499cca5726cd',None),
 '11141':('28e8f2d52b33cf21d66a1a3cb748b5fbac905afc90581c16aa98266e25c40bdf',None),
 '11144':('86bde7f8b3c2ba37671bbe54e73d7f2abc6fc3cad133f88c081e4ffbc10cd122',None),
 '11145':('4cfe4eca2510388d4f54c10f9fb473c211f8a11a3972dc373a8e5ad7d974cc62',None),
 '11146':('c5ba44ff545b257ef7172c65eb7775fc1ed336ba8572cfba52df5146a0a1437b',None),
 '11147':('240bde8b92c8f54b1d470c802ecab2338367890151d43672f6123e8dce2c91d7',None),
 '11148':('5aac95a5c103581530e938b76125f3fd1d468619e9fb7d0a021b545ce687a188',None),
 '11066':('209e666d7461eec65202965486e90a3a394c988b7a1821741c6e697ce1e2caa2','e53ea59d2d5a725411178bef4912b99375b604a29e68344e238c7cf375b8e3b6'),
 '11142':('61cdbcc9259b33edebef8b59c627d503584af5e8af6115d68daa9b6deea0ea24','0784f1677e59d81df9632822395357e8aa7d5fbed0e500a187de8ae59c80d600'),
 '11136':('a6a479e298cd21448db23c2f6416b4d95b415ecdbf53a0feb1ce3f47f3663ff5',None)
}
# Card URL, document URL, complete labelled field digest, byte digest.
CARDS={
 '11131':(DOCS+'/documents/456/11131/',
          DOCS+'/upload/iblock/e0a/ji2388nklv9uu2osejuaz7co595gxkwl/resh-16-kop.pdf',
          '9dc5378e4817cd20ee56eb848e85a9c0df24b5885508f47cfb6253e451b38e5b',
          '5ff0be257f896118422445499a551d22d31fc8ae53430350974a456fd0cf9638'),
 '11132':(DOCS+'/documents/456/11132/',
          DOCS+'/upload/iblock/bd3/es6f4u6gae6k63807h6fnllm0tgcfcf1/resh-17-kop.pdf',
          'a7f318680239dda81a53136ed6f394a89c111c1ebf4e072afdfe59c446fa331f',
          'a1ba7e5dd73092475dcb29615c6c427af3545daaab799e75746ae7d13c50dd5c'),
 '11141':(DOCS+'/documents/236/11141/',
          DOCS+'/upload/iblock/4bc/1yua11wrlel8yi20h7v1o2ko8x5qu2r7/2026-22.12-Protokol_vn-izm-v-TK-EAES-kop.pdf',
          '1234230c2a0cb7098d8e451badc9c4de9ff31eb56a3f9f3c252361fd490e26ec',
          '60251518fc8ab3faecfa1b6166e1d3a41d4767cbcc6f0e43193cfec0028dd2a2'),
 '11144':(DOCS+'/documents/463/11144/',
          DOCS+'/upload/iblock/6cf/0tyzxpko9unlhq6d9avifi1lbgoquqpp/Reshenie-Kollegii-_-169-ot-25-dekabrya-2026-g.pdf',
          'b0e4093c0e166ac1bd41c9a99697d9e63b7fd644a5a6f8932e4068317882c546',
          '973c9b2771e0bfec31e71697a619b4496d0d53b594edcd282a66ddafc12af459'),
 '11145':(DOCS+'/documents/463/11145/',
          DOCS+'/upload/iblock/8a4/12g9keboif8tm69doghjj2gujsdasf5h/Reshenie-Kollegii-_-170-ot-25-dekabrya-2026-g.pdf',
          'b73ec0b8ce0018d4987c894cd9029b414e30dcfe53e14a84c2ddca2b547f41e9',
          'cfb2482bfb939e9aed11cf17e9a2051a3b35bf47bf7d40abb5944a34d48645af'),
 '11146':(DOCS+'/documents/463/11146/',
          DOCS+'/upload/iblock/e9d/yl6q0mxx601uxffvymuvyajd2fq8b04h/Reshenie-Kollegii-_-171-ot-25-dekabrya-2026-g.pdf',
          '71c0c604321b97e42dc7100f63f68f2d0d30ed5bc0bb41330300df694bfca0c7',
          'e717597d890886da39d2b1bffae5a9f36509b311d30fa4aee5ab1cc1d35cc6cb'),
 '11147':(DOCS+'/documents/463/11147/',
          DOCS+'/upload/iblock/085/bjqd6m5bi5ttrn1cishdo0o10rv0p55l/Reshenie-Kollegii-_-172-ot-25-dekabrya-2026-g.pdf',
          '94859febd37ba324116bcbdde406f4806d28737cf31102b1ed06a7a8851d7f53',
          'd729581ebc5b4cd13cfd1f96122e871aa8d0fe344a41714fb5d977f11dcb7aae'),
 '11148':(DOCS+'/documents/463/11148/',
          DOCS+'/upload/iblock/5a3/lne3d1j704g2yeq8ytsynrmffukx5pxc/Reshenie-Kollegii-_-173-ot-25-dekabrya-2026-g.pdf',
          '3292ea6f6cabf68693e80dd775258a448e16649e7e7a02cb47f018d804918fa9',
          'e2c4b1dcf8face30d2b68d836435540ea1bd10199176b6d8fb1a25430e1f7396'),
 '11066':(DOCS+'/documents/166/11066/',DOCS+'/upload/iblock/e30/i3f2oe3btgnx40cmk3fbp8ekgeqbln4i/AD32R1_notice_publication.pdf',
          '5ec1d40ae774cb45ab260b5421f7db68e80da970e6fd04749e4da7cbe90df2b1',
          '98e5d902e422e3d1dae336e1d3015a3a57c64ba74302edb2ee1dfffb97cb0189'),
 '11142':(DOCS+'/documents/166/11142/',DOCS+'/upload/iblock/353/npmk91b300hyfutjwyhq483d7nlcvseu/AD34R1_notice_initiation.pdf',
          '1442d2432861ef829cd6a25481791e708b7fe59050a9b3fbde3595854531c19a',
          'd903f641dc3f50c08fe2b06a3cf5c9c81d61ae9d099479e9978ea3ec3be2a8c5'),
 '11136':(DOCS+'/documents/456/11136/',DOCS+'/upload/iblock/23d/dvujbitgw51eyr43a42benyvmfocw491/resh-21-kop.pdf',
          '79f0dd3745d5c8d40b45663a3429885bb922e1e2155d9c7d32a74f86396efd3e',
          '89927d7690a54a3f409c1af24811ced49403034d2099a6f4cb4666c1e5d86cf6')
}
LABELS={'11066':'АД-32 · алюминиевая посуда из Китая, опубликован доклад',
        '11142':'АД-34 · меламин из Китая, начато повторное расследование',
        '11136':'Суд ЕАЭС · плата за обращение в суд, к сумме ввоза не относится',
        'tech':'ФНС · ссылка на приказ Минпромторга № 5366 от 13.10.2026'}
# These companion links occur on the card. Match the entire set, but do not
# follow links received from HTML and do not fetch an editable file or ZIP.
ALSO={
 '11144':DOCS+'/upload/iblock/9d4/9m6wbvasln4vigz8i9ihm5jvvqf2qdre/Reshenie-Kollegii-_-169-ot-25-dekabrya-2026-g.docx',
 '11145':DOCS+'/upload/iblock/628/g8d2ihafwmoo423fzlb84nprafsjouuc/skachat-v-word.zip',
 '11146':DOCS+'/upload/iblock/9cc/siuwifatyp5p52gro0snu5ywulg332q3/skachat-v-word.zip',
 '11147':DOCS+'/upload/iblock/bc3/zjsfsy8b7jr5n7z5q6s92gbaqmo830u5/skachat-v-word.zip',
 '11148':DOCS+'/upload/iblock/529/xgckpix456ffdoidkf9fyq8tq1zj4gzr/Reshenie-Kollegii-_-173-ot-25-dekabrya-2026-g.docx',
}
# Title, local explanation, accessible link. Only shown for an exact row match.
MORE={
 '11131':('ВЕЭС № 16 · переговоры с Пакистаном',
          'Пакистан. Переговоры о свободной торговле сами по себе льготы не дают.',
          'Решение ВЕЭС № 16'),
 '11132':('ВЕЭС № 17 · проект изменений к соглашению с Сербией',
          'Сербия. Одобрен проект. Сверьте действующие условия прямой поставки.',
          'Решение ВЕЭС № 17'),
 '11141':('Таможенный кодекс · проверьте условия вступления в силу',
          'Таможенный кодекс. По статье 2 важна дата последнего уведомления. У пунктов 11, 12 и 151 есть отдельное условие.',
          'Протокол от 22.12.2026'),
 '11144':('ЕЭК № 169 · перечень продукции по ТР ТС 018/2011',
          'Колёсные транспортные средства. Сверьте перечень документов по ТР ТС 018/2011.',
          'Решение № 169'),
 '11145':('ЕЭК № 170 · сведения о продукции, не отвечающей техрегламентам',
          'Как страны Союза обмениваются сведениями о несоответствии техрегламентам.',
          'Решение № 170'),
 '11146':('ЕЭК № 171 · стандарты и методы испытаний по ТР ТС 034/2013',
          'Мясо и мясная продукция. Сверьте стандарты и методы испытаний по ТР ТС 034/2013.',
          'Решение № 171'),
 '11147':('ЕЭК № 172 · корректировка декларации электронной торговли',
          'Электронная торговля. Изменение порядка корректировки с 01.04.2027 зависит от вступления в силу протокола от 25.12.2023.',
          'Решение № 172'),
 '11148':('ЕЭК № 173 · вывоз отдельных лесоматериалов из Беларуси',
          'Квота на вывоз отдельных лесоматериалов из сосны белорусского происхождения.',
          'Решение № 173'),
}
LABELS.update({k:v[0] for k,v in MORE.items()})

def keys_for(group):
    return [k for k in LABELS if k not in MORE or k in group['pairs']]

def amendment(row):
    """Send changes to review even when a title contains only a decision number."""
    title=' '.join(row['title'].casefold().split())
    subject=' '.join(row['name'].casefold().split())
    if re.search(r'таможенн\w*\s+кодекс\w*|свободн\w+\s+торговл\w*',subject):
        return True
    return (title.startswith(('решение коллегии еэк ','решение совета еэк ',
                              'решение коллегии евразийской экономической комиссии ',
                              'решение совета евразийской экономической комиссии '))
            and re.match(r'о (?:внесении изменени[йя]|признании утративш\w+ силу|приостановлении действия|продлении (?:срока )?действия)\b',subject) is not None)

# Exact metadata-only additions observed on the official EEC cards. The
# original properties, exact related URL, attachments and PDF are still pinned.
RELATED={
 '11144':('3ec069e686488cb3f2aefc2bdb7bd508ca5ba60995c80df5759a064133a33335','/documents/292/1711/'),
 '11146':('1e5c0e363259152a8b2f566b5c30b3734955a4fa6067547c4e1ac3ae5613e5a5','/documents/335/4796/'),
 '11147':('a1cee1fac972ac5f5fdeb1875079d8d13eb6b9cfa4ab12ba3ad10e252e2794f8','/documents/429/9752/'),
 '11148':('e0b6d12332897c4b0c9d96104c461ffaf67add7c654c7a5810b2b214b5ca138e','/documents/379/6344/'),
}
DEPARTMENT_172='b98bc11c9c2fe62d0f7af486ea1ec573c6f63aaf1c67bc9a4221c2844a808f16'
VERIFIED=('same','cardUpdated')
EVIDENCED=VERIFIED+('cardReview','fileReview')
ALLOWED=EVIDENCED+('noData','review')

def listed(key,row):
    original=REFERENCE[key][0]
    fingerprint=digest(row)
    return (fingerprint==original or
            key=='11147' and fingerprint==DEPARTMENT_172 and digest(dict(row,department=''))==original)

def select(rows,acts):
    result={}
    for key,(meta,bulletin) in REFERENCE.items():
        if key in acts and listed(key,acts[key]):result['eec-'+key]=key
        if bulletin and key in rows and digest(rows[key])==bulletin:result['protect-'+key]=key
    return result

def projection(flags,related):
    pairs={}
    for name in sorted(flags):
        if name not in related:continue
        key=related[name]
        if key in CARDS and name in ('eec-'+key,'protect-'+key) and (name.startswith('eec-')or REFERENCE[key][1]):
            pairs.setdefault(key,[]).append(name.split('-')[0])
    return dict(count=len(flags),pairs=pairs)

def file(home,log):
    return P(home)/'runs'/('topics-'+digest(log['steps']['trade'])+'.json')

def validate_map(found,log):
    mark=log['steps']['trade']
    require(type(found)is dict and set(found)=={'count','pairs'} and type(found['count'])is int
            and 0<=found['count']<=100000 and type(found['pairs'])is dict and
            set(found['pairs'])<=set(CARDS),ERR)
    if mark['state']=='review':require(found['count']>0,ERR)
    else:require(found['count']==0,ERR)
    for k,flags in found['pairs'].items():
        require(flags==['eec']or REFERENCE[k][1] and flags in (['protect'],['eec','protect']),ERR)
    require(sum(map(len,found['pairs'].values()))<=found['count'],ERR)
    return found

def remember(home,job,log):
    if log['steps']['trade']['state']=='review':
        found=projection(job.trade_alerts,job.trade_references)
    else:found=projection([], {})
    record=dict(evidence=log['steps']['trade']['evidence'],day=log['day'],group=validate_map(found,log))
    put(file(home,log),record,immutable=True,private=True)

def previous(home,log):
    fp=file(home,log)
    if not fp.exists():return None
    require(fp.is_file()and not fp.is_symlink()and 0<fp.stat().st_size<=1600,ERR)
    row=read(fp)
    require(type(row)is dict and set(row)=={'evidence','day','group'}and row['day']==log['day']
            and row['evidence']==log['steps']['trade']['evidence'],ERR)
    return validate_map(row['group'],log)

def fns(raw):
    from .sources import dom,label
    page=dom(raw)
    titles=page.xpath('//h1')
    root=page.xpath('//div[contains(concat(" ",normalize-space(@class)," ")," page-content__center ")]')
    require(len(titles)==len(root)==1,ERR)
    urls=root[0].xpath('.//a[contains(@href,"publication.pravo.gov.ru")]')
    require(len(urls)==1,ERR)
    href=urls[0].get('href')
    # The tax service links to HTTP. Only check the displayed identifier.
    # Never follow a received href or perform an insecure request.
    require(href in (PRAVO,PRAVO.replace('https://','http://')),ERR)
    require(digest([label(titles[0]),label(urls[0]),PRAVO])==FINGER,ERR)

def card(k,raw):
    from .sources import dom,label
    page=dom(raw);url,pdf,expected,_=CARDS[k]
    props={};related=[]
    for e in page.xpath('//div[contains(concat(" ",normalize-space(@class)," ")," _title ")]'):
        title=label(e);row=label(e.getparent())
        require(title and title not in props and row.startswith(title+' '),ERR)
        props[title]=row[len(title):].strip()
        if title=='Связанные документы':
            related=e.getparent().xpath('.//a/@href')
    links={urllib.parse.urljoin(url,s)for s in page.xpath('//a/@href')
            if '/upload/'in s or '.pdf'in s.lower()}
    expect={pdf}
    if k in ALSO:expect.add(ALSO[k])
    require(links==expect,ERR)
    stamp=digest(props)
    if stamp==expected:
        return 'same'
    require(k in RELATED and stamp==RELATED[k][0] and related==[RELATED[k][1]],ERR)
    extra={'Связанные документы'}
    if k=='11147':extra.update(('Направление деятельности','Ответственный департамент'))
    require(extra<=props.keys() and digest({n:v for n,v in props.items() if n not in extra})==expected,ERR)
    return 'cardUpdated'

def inspect_document(k,fetch,pause):
    if k=='tech':
        fns(fetch(FNS,12,1_000_000))
        return 'same',FINGER
    url,pdf,_,expected=CARDS[k]
    page=fetch(url,12,1_000_000)
    try:
        version=card(k,page)
    except ValueError:
        # Do not follow links on an unexpected card.
        return 'cardReview',None
    pause(0.8)
    # One signed protocol has 213 pages. Keep the tighter bound on the rest.
    data=fetch(pdf,36,5_400_000) if k=='11141' else fetch(pdf,18,2_000_000)
    require(data.startswith(b'%PDF'),ERR)
    if sha(data)!=expected:
        return 'fileReview',None
    return version,expected

def compare(k,fetch,pause):
    state,answer=inspect_document(k,fetch,pause)
    require(state in VERIFIED,ERR)
    return answer

def check(item,log):
    require(type(item)is dict and set(item)=={'applied','group','at','steps','evidence','results'}and
            item['applied']is False and item['evidence']==log['steps']['trade']['evidence'] and
            item['steps']==digest(log['steps']) and dl.at_day(item['at'])==log['day'] and
            item['at']>=log['steps']['trade']['checked'],ERR)
    validate_map(item['group'],log)
    results=item['results']
    require(type(results)is dict and set(results)==set(keys_for(item['group'])),ERR)
    for key,result in results.items():
        require(type(result)is dict and set(result)=={'state','digest'}and result['state'] in ALLOWED,ERR)
        expected=FINGER if key=='tech'else CARDS[key][3]
        state=result['state']
        require(state!='cardUpdated' or key in RELATED,ERR)
        require(key!='tech' or state in ('same','noData','review'),ERR)
        require(result['digest']==(expected if state in VERIFIED else None),ERR)
    return item

def proof_file(home,log):
    return P(home)/'runs'/('notice-check-'+digest(log)+'.json')

def observe(home,log,fetch,pause,now):
    group=previous(home,log)
    if group is None:return None
    results={};receipts={}
    base=P(home)/'runs'/'notice-bytes'
    base.mkdir(parents=True,exist_ok=True)
    for k in keys_for(group):
        captured={}
        def record(u,seconds,limit):
            body=fetch(u,seconds,limit)
            require(type(body)is bytes and 0<len(body)<=limit,ERR)
            captured[u]=body
            return body
        if results:pause(0.8)
        try:
            state,answer=inspect_document(k,record,pause)
        except (ValueError,KeyError,TypeError,IndexError,AttributeError):
            answer=None;state='review'
        except Exception:
            answer=None;state='noData'
        results[k]=dict(state=state,digest=answer)
        if state in EVIDENCED:
            receipts[k]={}
            for i,(u,body) in enumerate(captured.items()):
                fp=base/sha(body)
                if not fp.exists():put(fp,body,immutable=True,private=True)
                require(fp.is_file()and not fp.is_symlink()and fp.stat().st_size==len(body)and sha(fp.read_bytes())==sha(body),ERR)
                receipts[k][str(i)]=[sha(u.encode()),sha(body)]
    item=dict(applied=False,group=group,at=now(),steps=digest(log['steps']),
              evidence=log['steps']['trade']['evidence'],results=results)
    check(item,log)
    put(proof_file(home,log),{'summary':item,'receipts':receipts},immutable=True,private=True)
    return item

def validate(home,log,claim):
    group=previous(home,log)
    if group is None:
        require(claim is None and not proof_file(home,log).exists(),ERR)
        return
    check(claim,log)
    fp=proof_file(home,log)
    require(fp.is_file()and not fp.is_symlink()and 0<fp.stat().st_size<=9600,ERR)
    saved=read(fp)
    require(type(saved)is dict and set(saved)=={'summary','receipts'}and claim['group']==group
            and saved['summary']==claim and type(saved['receipts'])is dict,ERR)
    expected={k for k,r in claim['results'].items()if r['state'] in EVIDENCED}
    require(set(saved['receipts'])==expected,ERR)
    for k in sorted(expected):
        receipts=saved['receipts'][k]
        single=k=='tech' or claim['results'][k]['state']=='cardReview'
        require(type(receipts)is dict and set(receipts)==({'0'}if single else{'0','1'}),ERR)
        pos=[]
        def replay(url,seconds,limit):
            entry=receipts[str(len(pos))];pos.append(url)
            require(type(entry)is list and len(entry)==2 and entry[0]==sha(url.encode())
                and type(entry[1])is str and dl.HEX.fullmatch(entry[1]),ERR)
            loc=P(home)/'runs'/'notice-bytes'/entry[1]
            require(loc.is_file()and not loc.is_symlink()and 0<loc.stat().st_size<=limit,ERR)
            raw=loc.read_bytes()
            require(sha(raw)==entry[1],ERR)
            return raw
        state,h=inspect_document(k,replay,lambda *_:None)
        require(claim['results'][k]==dict(state=state,digest=h) and len(pos)==len(receipts),ERR)

def summary(item):
    found=item['group'];n=found['count'];keys=found['pairs']
    m=sum(map(len,keys.values()))
    out=['','### Проверьте документы ЕАЭС и ссылку ФНС','',
         'Это дополнительная проверка. Ставки в калькуляторе от неё не меняются.']
    if n:out.append(f'Защита рынка · отметок {n}, из них {m} связаны с контрольными карточками ({len(keys)}). Прочих отметок {n-m}.')
    status={'same':'ссылка совпала','noData':'не получено','review':'перепроверить источник',
            'cardUpdated':'дополнена карточка, файл акта совпал',
            'cardReview':'карточка требует сверки, файл акта не проверен',
            'fileReview':'файл акта изменился, сверьте текст и срок действия'}
    for k,result in item['results'].items():
        label='карточка и PDF совпали' if k!='tech'and result['state']=='same'else status[result['state']]
        url=FNS if k=='tech' else CARDS[k][0]
        out.append(f'- [{LABELS[k]}]({url}) · {label}.')
    return out

def captions(watch):
    """A validated list selects only our own text and pinned card URLs."""
    return {k:[v[1],CARDS[k][0],v[2]] for k,v in MORE.items() if k in watch['results']}
