"""Public side report. Strict schema, no remote text, no financial authority.
This file is also imported in the clean Pages job, where only Python is present.
"""
from __future__ import annotations
from .core import digest, require, re, day, raw
from . import dailylog as dl, federal, weekly

VERSION = 'rf-control/1'
# Generated only from the original XLS and 34 PDFs. The Pages verifier uses
# a sparse checkout and cannot rely on the extraction machine's cache.
ARCHIVE_RECEIPT = '802fbef2efb83d0fcea7e516cc5a4c49e0af62083d7073bd7f778803f69ee83f'
XLS_RECEIPTS = {'2026-09': 'ee3c6a37cd214face94b9a78145a01e85c17f152036759d5f2922567c3bc7037', '2026-10': 'a56e368b98a1bca853b097f268480b977fdb6fea83132a8cc065fc91bbce006b', '2026-11': '8c5f6b6719aa055f6175f85e49cc60eb3898fe9ced266010df52894a86f24905'}
PRIMARY = ('classification','tax','gov','documents')
SOURCES = {
    'laws': ('Федеральные законы · «Парламентская газета»', 'https://www.pnp.ru/law/'),
    'vat': ('НДС · ФНС России','https://www.nalog.gov.ru/rn77/taxation/taxes/nds/'),
    'excise': ('Акцизы · ФНС России','https://www.nalog.gov.ru/rn77/taxation/taxes/akciz/'),
    'decrees': ('Постановления в подборке Минфина', 'https://minfin.gov.ru/ru/document/?TYPE_ID_4%5B%5D=11'),
    'orders': ('Распоряжения в подборке Минфина', 'https://minfin.gov.ru/ru/document/?TYPE_ID_4%5B%5D=43')
}
CHANNELS = ('noData','changed','same','first')
FAULTS = ('timeout','dns','tls','http','format','connection','other','budget')
def number(n, low=0, high=100000):
    return type(n) is int and low<=n<=high

def stamp(h):
    return type(h) is str and bool(dl.HEX.fullmatch(h))

def fields(row, names):
    require(type(row) is dict and set(row)==set(names.split()),'Состав контрольного сообщения РФ')

def levels(row,log):
    """The issuing authority stays mandatory. Levels label the evidence, not its legal force."""
    items=row['taxBackup']['files'];law425=items.get(federal.LAW_425)
    aux=row['comparison']
    def value(k):
        outcome=log['steps'][k]['state']
        if outcome=='ok':return 'primary'
        if outcome=='review':return 'review'
        if k=='classification':return 'archive' if aux is None else 'partial' if aux['equal'] else 'review'
        supplement=row.get('portal',{}).get('sections',{}).get(k)
        if supplement:
            if k=='documents':
                if supplement['changed']:return 'review'
                if supplement['equal']:return 'partial'
            elif supplement['missing'] or supplement['added'] or supplement['modified']:
                return 'review'
        if k=='gov':return 'partial' if (row['weekly']or{}).get('total') else 'archive'
        if k=='documents':
            if not law425 or law425['fault']:return 'archive'
            return 'partial' if law425['sha256']==federal.ANCHORS[federal.LAW_425][4]else'review'
        if k=='tax':
            if 'subset'in row['taxBackup']:return 'review'
            if not row['taxBackup']['index']:return 'archive'
            counts=federal.counts(row['taxBackup'])
            changed=any(v['sha256'] and v['sha256']!=federal.ANCHORS[j][4] for j,v in items.items()if j!=federal.LAW_425)
            if counts['titles']!=counts['known'] or counts['other']or changed:return 'review'
            return 'partial'
        raise ValueError('Неизвестный раздел')
    return {k:value(k)for k in PRIMARY}

def check_outage(log, probe):
    """A narrow probe is not evidence of a successful full data scan."""
    failed = {k for k, step in log['steps'].items() if step['state']=='error'}
    require(probe['at'] >= log['started'] and log['status']=='error'
            and set(probe['outcomes']) == failed and failed <= set(PRIMARY)
            and all(log['steps'][k]['reason']=='network' and not log['steps'][k]['seen']
                    and outcome in ('dns','timeout','connection')
                    for k, outcome in probe['outcomes'].items()),
            'После ответа необходимо заново проверить все источники')


def check(row, log):
    dl.valid(log)
    keys='format head day report primary probes sources comparison archive officialRelease taxBackup weekly levels'
    if type(row)is dict and 'tariff'in row:
        from . import ettcheck
        ettcheck.check(row['tariff'],log)
        keys+=' tariff'
    if type(row)is dict and 'watch'in row:
        from . import advisories
        advisories.check(row['watch'],log)
        keys+=' watch'
    if type(row)is dict and 'portal'in row:
        from . import portal
        portal.check(row['portal'],log)
        keys+=' portal'
    if type(row)is dict and 'readingWatch'in row:
        from . import bulletin_watch
        bulletin_watch.check(row['readingWatch'],log,row.get('portal'))
        keys+=' readingWatch'
    if type(row)is dict and 'ftsMatch'in row:
        from . import fts_alignment
        fts_alignment.check(row['ftsMatch'],log,row.get('comparison'))
        keys+=' ftsMatch'
    if type(row)is dict and 'ftsScope'in row:
        from . import fts_scope
        fts_scope.validate(row['ftsScope'],log)
        keys+=' ftsScope'
    if type(row)is dict and 'nsiTime'in row:
        from . import registry_time
        registry_time.check(row['nsiTime'],log)
        keys+=' nsiTime'
    fields(row,keys)
    require(row['format']==VERSION and row['officialRelease'] is False and row['report']==digest(log)
            and row['head']==log['head'] and row['day']==log['day'] and len(raw(row))<24000,
            'Сообщение относится к другой проверке')
    defects = {k for k in PRIMARY if log['steps'][k]['state']=='error'}
    require(type(row['primary']) is dict and set(row['primary'])==defects and
            all(z in FAULTS for z in row['primary'].values()),'Неверный список недоступных разделов')
    arch=row['archive']
    fields(arch,'date pin books pdf pages rows tax gov')
    from .crosscheck import PIN
    require(digest(arch)==ARCHIVE_RECEIPT and arch['pin']==PIN and day(arch['date'])<=row['day'] and all(number(arch[k],1) for k in
            ('pdf','pages','rows','tax','gov','books')),'Неполная опись архива')
    probes=row['probes']
    require(type(probes)is list and len(probes)<=3,'Превышено число повторных проверок')
    prev=1;last=None
    for p in probes:
        fields(p,'attempt at outcomes')
        require(number(p['attempt'],prev+1,4) and dl.at_day(p['at'])==row['day'] and
                (last is None or p['at']>last) and type(p['outcomes'])is dict and
                1<=len(p['outcomes'])<=len(PRIMARY) and set(p['outcomes'])<=set(PRIMARY) and
                all(t in (*FAULTS,'response') for t in p['outcomes'].values()),
                'Неверная квитанция повторного запроса')
        if last:
            require((dl.canonical_time(p['at'])-dl.canonical_time(last)).total_seconds()>=3600,
                    'Между повторными проверками прошло меньше часа')
        if p['attempt']>log['attempt']:
            for k,reason in p['outcomes'].items():
                require((dl.canonical_time(p['at'])-dl.canonical_time(log['steps'][k]['checked'])).total_seconds()>=3600,
                        'Слишком ранний повторный запрос')
        prev=p['attempt'];last=p['at']
    comp=row['comparison']
    if comp is not None:
        fields(comp,'month rows distinct codes missingBasis fingerprint held equal')
        require(log['steps']['practice']['state']=='ok' and log['layers']['practice']['asOf']==row['day']
                and re.fullmatch('20[0-9]{2}-(0[1-9]|1[0-2])',comp['month']) and comp['month']<=row['day'][:7]
                and stamp(comp['fingerprint']) and number(comp['held']) and number(comp['rows'],1)
                and number(comp['distinct'],1,comp['rows']) and number(comp['codes'],1,comp['distinct'])
                and number(comp['missingBasis'],0,comp['rows']) and type(comp['equal'])is bool and
                (not comp['equal'] or not comp['held']),'Несогласованное сравнение решений')
        pieces={k:comp[k]for k in ('rows','distinct','codes','missingBasis','fingerprint')}
        require(comp['rows']<=log['steps']['practice']['count'] and
                comp['month'] in XLS_RECEIPTS and
                comp['equal']==(comp['held']==0 and
                    digest([comp['month'],pieces])==XLS_RECEIPTS[comp['month']]),
                'Состав российской практики не подтверждён сборником ФТС')
    if 'nsiTime'in row:
        from .registry_rows import check_comparison
        check_comparison(row['nsiTime'],comp)
    require(type(row['sources'])is dict and set(row['sources'])==set(SOURCES),'Нет всех резервных наблюдений')
    for k,s in row['sources'].items():
        fields(s,'state at fault raw content rows latest')
        require(s['state'] in CHANNELS and dl.at_day(s['at'])==row['day'] and log['started']<=s['at'],
                'Контроль ведомства от другой даты')
        if s['state']=='noData':
            require(s['fault'] in FAULTS and all(s[t]is None for t in ('content','raw','rows','latest')),
                    'Нет ответа, а данные заполнены')
        else:
            require(s['fault'] is None and stamp(s['raw']) and stamp(s['content']) and number(s['rows'],1,500)
                    and (s['latest'] is None if k in ('vat','excise') else day(s['latest'])<=row['day']),
                    'Некорректная квитанция наблюдения')
    federal.check(row['taxBackup'],log,row['sources']['laws']['raw'],FAULTS)
    weekly.validate(row['weekly'],log)
    require(row['levels']==levels(row,log),'Не совпадает вид подтверждения РФ')
    return row

def summary(row, log):
    check(row, log)
    from . import ettcheck
    c=row['comparison'];f=row['archive']
    header=ettcheck.summary(row.get('tariff'))
    lines=['','### Резервные сведения по России','',
        'Справочные данные. Они не дают разрешения на обновление ставок.','']
    if 'ftsMatch'in row:
        from . import fts_alignment
        lines+=['',fts_alignment.describe(row['ftsMatch']),'']
    if 'ftsScope'in row:
        from . import fts_scope
        lines.extend(fts_scope.lines(row['ftsScope']))
    if 'nsiTime'in row:
        clock=row['nsiTime']
        lines.append(f"Сборник предварительных решений ЕАЭС · до и после чтения {clock['pages']} страниц "
                     f"источник указывал дату {clock['updated']}. Это метка всего сборника, включая другие страны. "
                     "Срок действия решения и месяц публикации ФТС проверяются отдельно.")
        if 'countries' in clock:
            z=clock['countries']['RU']
            lines.append(f"Российская часть реестра ЕАЭС · сопоставлено {z['matched']}, "
                         f"кодов {z['codes']}, без сопоставления {z['held']}. "
                         f"Метки изменений записей с {z['oldest']} по {z['newest']} (UTC).")
    if header:lines[:0]=['','### Состав ТН ВЭД в источнике','',header]
    if c:
        status='состав совпал' if c['equal'] else '**есть расхождения**'
        lines.append(f"НСИ ЕЭК за {row['day']} · российские записи — {c['rows']}, кодов — {c['codes']}. "
                     f"Сравнение с XLS ФТС за {c['month']} · {status}. Не включено в сравнение — {c['held']}. "
                     f"Без обоснования — {c['missingBasis']}.")
    else:lines.append('Сравнение действующей выгрузки НСИ ЕЭК с XLS ФТС не состоялось.')
    lines += ['',f"Опись от {f['date']} · PDF — {f['pdf']}, страниц — {f['pages']}. "
              f"В исходных указателях {f['tax']} законов по НК и {f['gov']} актов Правительства. "
              "Архив не подтверждает новых публикаций.",'',
              '| Открытый источник | Результат сверки | Дата в подборке | Объём |','|---|---|---|---|']
    for k,(title,url) in SOURCES.items():
        s=row['sources'][k]; state={'same':'без изменений','changed':'изменения, проверить','noData':'нет ответа или изменён формат','first':'первое наблюдение'}[s['state']]
        unit='разд.' if k in ('vat','excise') else 'поз.'
        n=f"{s['rows']} {unit}" if s['rows'] else 'нет данных'
        lines.append(f"| [{title}]({url}) | {state} | {s['latest'] or 'нет данных'} | {n} |")
    lines+=['','Для законов показана дата акта, для Минфина — дата размещения в его подборке. '
            'Сравнивается доступная часть выдачи. Полноту публикаций подтверждает только основной портал.','']
    views={'primary':'основной источник','partial':'резерв подтверждён частично',
           'archive':'архив, нужна ручная проверка','review':'расхождение, нужна сверка'}
    names={'classification':'ФТС','tax':'Налоги','gov':'Акты Правительства','documents':'Документы по платежам'}
    for k in PRIMARY:lines+=['- '+names[k]+' · '+views[row['levels'][k]]]
    if 'portal'in row:
        from . import portal
        lines+=['','### Сопоставление каталога правового портала','']+['- '+z for z in portal.lines(row['portal'])]+['']
        if 'taxCopies'in row['portal']:
            from . import tax_watch
            lines+=['- '+z for z in tax_watch.details(row['portal'],row['taxBackup'])]+['']
        if 'readingWatch'in row:
            from . import bulletin_watch
            lines+=['- '+z for z in bulletin_watch.lines(row['readingWatch'],row['portal'])]+['']
    notice=weekly.summary(row['weekly'])
    if notice:lines+=['',notice,'']
    detail=federal.summary(row['taxBackup'])
    if detail:lines+=['',detail,'']
    for p in row['probes']:
        found=sum(v=='response'for v in p['outcomes'].values())
        lines.append(f"• Повтор {p['attempt']-1} · {p['at'][:16].replace('T',' ')} UTC · "
                     f"ответов {found} из {len(p['outcomes'])}.")
    if row.get('watch'):
        from . import advisories
        lines.extend(advisories.summary(row['watch']))
    return '\n'.join(lines)+'\n'
