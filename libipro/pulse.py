"""Static, read-only publication status plus an optional, one-shot public Actions check.
Neither network diagnostics nor browser state can activate a tariff edition.
"""
from __future__ import annotations
import base64, datetime as dt, hashlib, html, json, re
from urllib import request
from .core import P, MSK, decode, sha, require, Refuse
from . import sitebadge as sb, dailylog as dl

REPO='sochinecpo-ctrl/import-pro-data'
RID=1513589059
PATH='.github/workflows/daily.yml'
GIT='https://github.com/'+REPO
ACTIONS=GIT+'/actions'
WORKFLOW=ACTIONS+'/workflows/daily.yml'
API='https://api.github.com/repos/'+REPO+'/actions/workflows/daily.yml'
SCHEDULE=API+'/runs?branch=main&event=schedule&per_page=10'
UTC=dt.timezone.utc
LIMIT=26*3600
BAD='Не удалось подтвердить расписание по открытым данным GitHub'
FAIL='Страница состояния и опубликованные данные расходятся'
BASE_LIMIT = 88_000
ANNEX_LIMIT = 6_144
PENDING=('queued','waiting','pending','requested')
RESULTS=('success','failure','timed_out','cancelled','skipped','neutral','stale','action_required','startup_failure')
def exact(s):
    require(type(s)is str and re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{3})?Z',s),BAD)
    try:return dt.datetime.fromisoformat(s.replace('Z','+00:00'))
    except ValueError:raise Refuse(BAD)from None
def pos(n):return type(n)is int and 0<n<=9007199254740991

def daybook(entries,at,first,truncated):
    """Last seven Moscow calendar days. A rerun has no independent proof of its first outcome."""
    today=at.astimezone(MSK).date()
    oldest=min((row[0] for row in entries.values()),default=at)
    rows=[]
    for i in range(7):
        day=today-dt.timedelta(days=i)
        slot=dt.datetime.combine(day,dt.time(6),tzinfo=MSK)
        if slot<first:break
        series=[v for v in entries.values() if v[0].astimezone(MSK).date()==day]
        row=dict(day=day.isoformat(),events=len(series),run=None)
        if series:
            made,_,x=max(series,key=lambda v:(v[0],v[2]['id']))
            row.update(run=x['id'],created=x['created_at'],attempt=x['run_attempt'])
            state=('unscheduled'if made<slot else'waiting'if x['status']in PENDING else
                   'running'if x['status']=='in_progress'else'failure'if x['conclusion']!='success'else
                   'rerun'if x['run_attempt']!=1 else'success')
        elif at<slot:state='upcoming'
        elif at<slot+dt.timedelta(hours=2):state='grace'
        elif truncated and slot<oldest:state='partial'
        else:state='absent'
        rows.append(dict(row,state=state))
    return dict(expected=sum(r['day']<today.isoformat()or at.astimezone(MSK).hour>=6 for r in rows),
                automatic=sum(r['state']=='success'for r in rows),rows=rows)

def inspection(meta,raw,at):
    """Count original scheduled events, never restarts or deployments of the website."""
    require(type(at)is dt.datetime and at.utcoffset()==dt.timedelta(0) and type(meta)is dict and
            meta.get('path')==PATH and meta.get('html_url') in (GIT+'/blob/main/'+PATH,WORKFLOW) and
            pos(meta.get('id'))and meta.get('state')in
            ('active','disabled_inactivity','disabled_manually','disabled_fork','deleted'),BAD)
    born=exact(meta.get('created_at'))
    require(born<=at and type(raw)is dict and type(raw.get('workflow_runs'))is list and
            type(raw.get('total_count'))is int and raw['total_count']>=0 and
            len(raw['workflow_runs'])==min(raw['total_count'],10),BAD)
    d=born.replace(hour=3,minute=0,second=0,microsecond=0)
    if d<=born:d+=dt.timedelta(days=1)
    items={};seen=set()
    for x in raw['workflow_runs']:
        require(type(x)is dict and pos(x.get('id'))and x['id']not in items and
                pos(x.get('run_attempt'))and x.get('workflow_id')==meta['id'] and pos(x.get('workflow_id')) and
                x.get('head_branch')=='main' and x.get('path')==PATH and x.get('event')=='schedule' and
                type(x.get('head_sha'))is str and re.fullmatch('[a-f0-9]{40}',x['head_sha'])and
                x.get('html_url')==ACTIONS+'/runs/'+str(x['id']),BAD)
        for name in ('repository','head_repository'):
            r=x.get(name)
            require(type(r)is dict and r.get('id')==RID and pos(r.get('id'))and r.get('full_name')==REPO,BAD)
        made=exact(x.get('created_at'))
        result=x.get('conclusion')
        state=x.get('status')
        require(born<=made<=at and 'conclusion'in x and
                (state=='completed'and result in RESULTS or state in PENDING+('in_progress',)and result is None),BAD)
        if state not in PENDING or x.get('run_started_at')is not None:
            require(made<=exact(x.get('run_started_at'))<=at,BAD)
        age=int((at-made).total_seconds())
        key=made.astimezone(MSK).date().isoformat()
        if age<LIMIT and state not in PENDING and result not in ('cancelled','skipped','stale','action_required'):
            seen.add(key)
        items[x['id']]=(made,age,x)
    alert='first' if at<d+dt.timedelta(hours=2)else'missing'
    out={'checked':at.isoformat(timespec='seconds'),'state':meta['state'],'count':raw['total_count'],
         'days26':len(seen),'run':None,'firstExpected':d.isoformat(timespec='seconds')}
    out['week']=daybook(items,at,d,raw['total_count']>len(items))
    out['passed26']=sum(1 for row in out['week']['rows'] if row['state']=='success'
                        and items[row['run']][1]<LIMIT)
    # Keep expected and days26 stable for existing readers. Score only days with a
    # known outcome or a confirmed missed slot. The page uses the same denominator.
    out['assessedDays']=sum(
        row['state'] in ('success','failure','rerun','absent','unscheduled') and
        (row['day']<at.astimezone(MSK).date().isoformat() or at.astimezone(MSK).hour>=6)
        for row in out['week']['rows'])
    out['finished26']=sum(row['state'] in ('success','failure','rerun') and items[row['run']][1]<LIMIT
                          for row in out['week']['rows'])
    if items:
        made,age,x=max(items.values(),key=lambda v:(v[0],v[2]['id']))
        state=x['status']
        alert=('late' if age>=LIMIT else 'waiting' if state in PENDING else 'running' if state=='in_progress'
               else 'success' if x['conclusion']=='success'else'failure')
        today=(out['week']['rows']or[{}])[0].get('state')
        if alert in ('waiting','running')and today=='absent':alert='missing'
        if alert=='success'and made.astimezone(MSK).hour<6:alert='unscheduled'
        elif alert=='success'and x['run_attempt']!=1:alert='rerun'
        if alert=='success'and today in ('absent','grace','partial'):
            alert={'absent':'missing','grace':'grace','partial':'partial'}[today]
        out.update(run=x['id'],attempt=x['run_attempt'],created=x['created_at'],ageSeconds=age,
                   status=state,conclusion=x['conclusion'],url=ACTIONS+'/runs/'+str(x['id']))
    out['alert']=alert if meta['state']=='active'else'disabled'
    return out

class Direct(request.HTTPRedirectHandler):
    def redirect_request(self,*a):return None

def public_json(url):
    require(url in (API,SCHEDULE),BAD)
    client=request.build_opener(request.ProxyHandler({}),Direct())
    req=request.Request(url,headers={'User-Agent':'Import-Pro-Status','Accept':'application/vnd.github+json','Cache-Control':'no-cache'})
    with client.open(req,timeout=14)as answer:
        require(answer.status==200 and answer.url==url and answer.headers.get_content_type()=='application/json',BAD)
        b=answer.read(2_000_001)
        require(0<len(b)<=2_000_000,BAD)
    return json.loads(b)

def diagnose(reader=public_json,now=None):
    return inspection(reader(API),reader(SCHEDULE),now or dt.datetime.now(UTC))

def cli():
    try:o=diagnose()
    except Exception:
        print(json.dumps({'alert':'unknown','message':BAD},ensure_ascii=False))
        return 2
    print(json.dumps(o,ensure_ascii=False,sort_keys=True))
    return 0 if o['alert']=='success'else 3 if o['alert']in ('first','running','waiting','grace')else 1

def reading_time(v):
    return dl.canonical_time(v).astimezone(MSK).strftime('%d.%m.%Y в %H:%M')if v else'нет данных'

def number(n):
    require(type(n)is int and n>=0,FAIL)
    return f'{n:,}'.replace(',',' ')

def ru_date(s):return '.'.join(reversed(s.split('-')))
def key_for_code(s):
    return "'sha256-"+base64.b64encode(hashlib.sha256(s.encode('utf-8')).digest()).decode('ascii')+"'"

def bulletin_month(iso):
    year, month = iso.split('-')
    names = ('январь', 'февраль', 'март', 'апрель', 'май', 'июнь',
             'июль', 'август', 'сентябрь', 'октябрь', 'ноябрь', 'декабрь')
    return names[int(month)-1]+' '+year


def classification_dates(v, state):
    """The call time, month of the FTS file and register stamp are independent."""
    if not v or state not in ('ok', 'error'):
        return ''
    scope = v.get('ftsScope') if state == 'ok' else None
    check = v.get('comparison')
    lines = []
    if scope:
        lines.append('Последний полученный файл ФТС — '+bulletin_month(scope['month'])+
                     '. Строк в нём — '+number(scope['newestRows'])+'.')
    if check:
        # A current EEC read is compared with a specific archived FTS inventory.
        # A newer FTS release must never inherit this comparison.
        same_month = scope and scope['month'] == check['month']
        stamp = (v.get('nsiTime') or {}).get('updated')
        if stamp:
            lines.append('Дата обновления общего сборника ЕАЭС — '+ru_date(stamp)+'.')
        if same_month:
            target = 'с этим файлом ФТС'
        else:
            target = 'с архивом ФТС за '+bulletin_month(check['month'])
        lines.append('Российские записи ЕАЭС сверены '+target+'. '+
                     ('Данные совпали.' if check['equal'] else 'Есть расхождения.'))
        lines.append('Новые решения ФТС могут появиться в общем сборнике позже.')
    return ' '.join(lines)


def tax_print_note(v):
    """A pinned copy is only one document. Do not infer a complete current index."""
    prints = v.get('taxCopies')
    if not prints:
        return ''
    matches = sum(x == ['same', 'same', 'same'] for x in prints.values())
    s = ' Сверка с «Парламентской газетой» по HTTPS. Совпали реквизиты и файлы PDF — '+number(matches)+' из '+number(len(prints))+'.'
    if (v.get('federal') or {}).get('gaps'):
        s += ' В перечне законов есть пропуски.'
    return s


def reserve(v,k,state):
    if not v or k not in v['levels'] or state!='error':return '',False
    port=(v.get('portal')or{}).get(k)
    if port:
        if k=='documents':
            body=f"Совпало с архивом {number(port['equal'])} из {number(port['total'])} файлов. Отличаются {number(port['changed'])}, без ответа {number(port['unread'])}."
        else:
            body=f"В указателе {number(port['count'])} записей. Новых {number(port['added'])}, изменено {number(port['modified'])}, отсутствует {number(port['missing'])}."
        if k == 'tax':
            body += tax_print_note(v)
        return 'Резерв по HTTP. '+body+' Используйте для поиска документов. На сумму это не влияет.',True
    if k=='classification'and v.get('comparison'):
        return 'Резерв по HTTPS. '+classification_dates(v, state),True
    if v['levels'][k]=='archive':
        return 'Доступны только архивные сведения. Сегодняшнюю редакцию они не подтверждают.',False
    return 'Есть дополнительные сведения по HTTPS. Они не заменяют проверку основного источника.',True

def contact_notes(sync, backup):
    """Only attribute probes made after the last full scan to the current outage.

    The receipt records completion of a group, not an individual connection.
    payload() already checked the full schema and continuity of the attempts.
    """
    if backup is None:
        return {}
    from .standby import check_outage
    messages = {'dns':'не удалось определить адрес сайта',
                'timeout':'истекло время ожидания', 'connection':'нет соединения'}
    contacts = {}
    for probe in decode(backup)['probes']:
        if probe['attempt'] <= sync['attempt']:
            continue
        check_outage(sync, probe)
        clock = dl.canonical_time(probe['at']).astimezone(MSK).strftime('%H:%M')
        for k, cause in probe['outcomes'].items():
            contacts.setdefault(k, []).append(clock+' — '+messages[cause])
    return contacts


def extra_detail(k,v):
    if not v:return ''
    if k=='classification' and v.get('ftsMatch'):
        from .fts_alignment import describe
        return '<p>'+html.escape(describe(v['ftsMatch']))+'</p>'
    modes=v.get('portalFormats',{}).get(k)
    if modes:
        pair=' + '.join(label.upper() for label in modes[-2:])
        return ('<p>Две полные сверки по HTTP · '+html.escape(pair)+
                '. Обе сверки относятся к одному порталу. В расчёте эти данные не используются.</p>')
    return ''


def source_action(key,row):
    # A calendar, a reserve and an HTTP mirror cannot authorize a calculation.
    from .evidence import register
    sources=register()
    link=sources['links'].get(sources['linksBySource'].get(key))
    label=html.escape(dl.TITLES[key])
    if key=='fx':
        link=sources['bank']+ru_date(dl.at_day(row['checked'])).replace('.','/')
    if link:
        require(link.startswith('https://'),FAIL)
        return ('<a class="official104" target="_blank" rel="noreferrer noopener" '
                'aria-label="Открыть источник · '+label+' (в новой вкладке)" '
                'href="'+html.escape(link,quote=True)+'">Открыть источник ↗</a>')
    if row['state']=='ok':return ''
    return ('<a class="official104" aria-label="Как прошла проверка · '+label+
            '" href="#clock">Как прошла проверка</a>')


def block_dates(sync):
    if not sync:return ''
    from . import source_status as api
    sections={k:api.source(k,sync) for k in dl.STEPS}
    blocks=api.groups(sections,sync['day'])
    rows=[]
    for part in blocks:
        label=html.escape(part['name'])
        stamp=part['confirmedFor']
        value=ru_date(stamp) if stamp else 'Нет полной сверки'
        rows.append(f'<div><dt>{label}</dt><dd>{value}</dd></div>')
    scope=api.coverage(sections,sync['day'])
    reason=('Для НДС не хватает подтверждения налоговых изменений. Полный итог закрыт.'
            if 'tax' in scope['vat']['pending'] else
            'Не все обязательные разделы сверены. Проверьте их ниже.' if scope['shipment']['pending']
            else 'Для суммы дополнительно нужны действующая редакция и проверка товара.')
    return ('<details class="snapshot104" id="source-dates"><summary>Даты сверки по разделам</summary>'
            '<p>'+reason+'</p><dl class="checks-dates">'+''.join(rows)+'</dl>'
            '<p class="muted">Дата означает проверку файлов. Она не меняет дату расчётной базы. '
            'Справки ФТС и практика помогают определить код. При споре по коду расчёт товара закрыт.</p></details>')

def deadlines(sync):
    if not sync:return ''
    from .period_watch import calendar, source, dated_rules, deadline_alert, LABEL
    stamp=sync['day']
    watch=calendar(stamp)
    other=[r for r in dated_rules(stamp)['events'] if r['kind']!='duty']
    if not watch['upcoming'] and not other:return ''
    warning=deadline_alert(stamp)
    alert='<p class="notice" role="status">'+html.escape(warning)+'</p>' if warning else ''
    groups=[]
    for group in watch['upcoming']:
        byNote={}
        for code in group['codes']:
            row=source(code)
            byNote.setdefault(row['note'],[]).append(code)
        for note,codes in byNote.items():
            row=source(codes[0])
            links=' · '.join('<a href="'+ref['url']+'">Решение № '+ref['number']+
                             ' от '+ru_date(ref['adopted'])+'</a>' for ref in row['decisions'])
            groups.append('<p><strong>По '+ru_date(group['through'])+' включительно</strong><br>'+
                          ', '.join(codes)+'<br>Примечание '+note+'С, стр. '+str(row['page'])+'<br>'+links+'</p>')
    for row in other:
        end=ru_date(row['through'])
        sid=row.get('case')
        info=LABEL[row['kind']].capitalize()+' · условий '+str(row['count'])
        if sid:
            codes=row['codes']
            info=sid+' · '+', '.join(codes[:4])+('…' if len(codes)>4 else '')
        if 'decision' in row:
            info+='<br>'+row['name']+'<br><a href="'+row['decision']+'">Решение № '+row['number']+'</a>'
            info+='<br><a href="'+row['notice']+'">'+row['procedure']+'</a>'
        groups.append('<p><strong>По '+end+' включительно</strong><br>'+info+'</p>')
    return (alert+'<details class="snapshot104" id="term-dates"><summary>Сроки на ближайшие 90 дней</summary>'
            '<p>По журналу за '+ru_date(stamp)+'. Для расчёта после указанного срока нужен документ '
            'на новую дату. Уведомление о пересмотре само по себе срок меры не продлевает.</p>'+
            ''.join(groups)+'</details>')

# Pages readback has only libipro and the standard library. Keep section and
# first observation here, and read the dated cards from the same signed-off
# index as the calculator. Tests cross-check against the full source inventory.
RESTRICTION_REFS=(('11058','2.7','2026-12-22'),('11088','2.12','2026-12-22'))

def restriction_cards():
    cards=decode(sb.period_rows(P(__file__).with_name('period-index.json').read_bytes()))['acts']
    result=[]
    for uid,section,seen in RESTRICTION_REFS:
        path,number,_,published,starts,_=cards[uid]
        require(path=='463/'+uid and published<=seen<starts,FAIL)
        result.append((uid,section,seen,starts,number,'https://docs.eaeunion.org/documents/'+path+'/'))
    return sorted(result,key=lambda row:row[3])

def restriction_dates(row):
    """Show the reviewed calendar separately from the result of today's download."""
    from .core import shift
    stamp=dl.at_day(row['checked'])
    notes=[]
    for uid,section,seen,starts,number,url in restriction_cards():
        if stamp<seen or starts>shift(stamp,14) or (starts<=stamp and row['state']=='ok'):
            continue
        topic={'11058':'Дикая фауна и флора (СИТЕС)','11088':'Изменения в списках I и II'}.get(uid,'Разрешительный порядок')
        when=('Предстоят изменения с ' if starts>stamp else 'Изменения с ')+ru_date(starts)
        action=('Сверьте условия перед оформлением.' if starts>stamp else
                'Проверьте новую редакцию и исключения для вашего товара.')
        notes.append('<p><strong>'+html.escape(topic)+'</strong> · раздел '+html.escape(section)+
                     '. '+when+'. '+action+'</p><a class="official104" target="_blank" rel="noreferrer noopener" href="'+
                     html.escape(url,quote=True)+'">Решение ЕЭК № '+html.escape(number)+' ↗</a>')
    if not notes:return ''
    return '<p><strong>Календарь раздела</strong> · даты из опубликованных решений</p>'+''.join(notes)

def origin_reference(row, edition):
    """A dated reading aid. Only the exact reviewed table has these 85 entries."""
    from . import crosscheck, december_publications as supp
    if (edition!=crosscheck.ORIGINAL or row['state']=='ok'
            or dl.at_day(row['checked'])<supp.FIRST_DAY):
        return ''
    return origin_table()


def origin_table():
    from . import crosscheck, december_publications as supp
    _, _, groups=supp.data()
    pages={}
    for page, name, codes in groups:
        pages.setdefault(page,[]).append('<p><strong>'+html.escape(name)+'</strong><br>'+
                                         ', '.join(codes)+'</p>')
    def link(page):
        return ('<a class="official104" target="_blank" rel="noreferrer noopener" href="'+
                crosscheck.FILES+supp.ANNEX+'#page='+str(page)+'">Постановление № 1807 · стр. '+
                str(page)+' ↗</a>')
    return ('<details class="receipt" id="origin-check"><summary>Пошлина по стране происхождения · 85 кодов</summary>'
            '<p>Для ввоза с 02.01.2027 сверьте код, описание товара, страну и исключения в постановлении Правительства РФ от 26.12.2026 № 1807.</p>'
            '<p>Список сопоставлен с кодами из базы от 21.12.2026. По копии документа ставки не меняются. Если кода нет в списке, проверьте другие меры.</p>'+
            ''.join(''.join(block)+link(page) for page,block in sorted(pages.items()))+'</details>')


def record_note(key,row,reserve_data,edition=None):
    if key=='gov':return origin_reference(row,edition)
    if key=='restrictions':return restriction_dates(row)
    if key=='tariff':
        from . import code_holds as policy
        holds=policy.holds_for(dl.at_day(row['checked']))
        split=[d['code'] for d in holds if d['reason']=='declaration-fee']
        expired={}
        for d in holds:
            if d['reason']=='expired-condition':
                expired.setdefault(d['through'],[]).append(d['code'])
        text=''
        if split:text+='<p>'+', '.join(split)+' — нужно подтвердить российский сбор за декларацию.</p>'
        for end,keys in sorted(expired.items()):
            text+='<p>'+', '.join(keys)+' — '+policy.period_watch.expired(end)+'</p>'
        if any(d['reason']=='annex-conflict' for d in holds):
            text+='<p>3912398500 — примечание 108С требует сверки с решением ЕЭК № 13. Расчёт закрыт.</p>'
        return text
    if key!='trade':return ''
    from .period_watch import NOTICES
    from .note_text import FILES
    stamp=dl.at_day(row['checked'])
    closed=[]
    for sid in NOTICES:
        end,codes,_=FILES['defense'][sid]
        if stamp>end:
            closed.append('<p>'+sid+' · '+', '.join(codes)+'. Срок по прежнему решению закончился '+
                          ru_date(end)+'. Сверьте новое решение ЕЭК до расчёта.</p>')
    if not reserve_data or not reserve_data.get('watch'):return ''.join(closed)
    notices=reserve_data['watch']['results']
    from .advisories import LABELS
    blocks=closed.copy()
    for rule,caption in [('cardUpdated','Карточка дополнена, PDF совпал'),
                         ('cardReview','Нужно сверить карточку, PDF не проверен'),
                         ('fileReview','Изменился PDF, сверьте текст и дату действия')]:
        names=[html.escape(LABELS[k].split(' · ')[0]) for k in sorted(notices) if notices[k]==rule]
        if names:blocks.append('<p>'+caption+' — '+', '.join(names)+'.</p>')
    if len(blocks)>len(closed):blocks.append('<p>Проверка файлов не меняет платежи.</p>')
    return ''.join(blocks)

def row_html(k,r,v,retries=(),edition=None):
    state=r['state'];seen=state=='ok'
    status='Файлы сверены' if seen else 'Нет ответа' if r['reason']=='network' else 'На проверке' if state=='review' else 'Сбой проверки'
    more=dl.REASONS.get(r['reason'],'')
    action=source_action(k,r)
    note,extra=reserve(v,k,state)
    label=html.escape(dl.TITLES[k])
    summary=('Записей по журналу — '+number(r['count'])+'.' if seen else
             'Сведений для проверки недостаточно.' if r['reason']=='missing' else
             'Нужно '+more+'.' if more and more!='нет ответа' else 'Источник не ответил.')
    info='Последняя успешная сверка — '+reading_time(r['last'])+'.'
    backup='<p>'+html.escape(note)+'</p>' if note else ''
    if k == 'classification' and seen:
        scope = (v or {}).get('ftsScope')
        if scope:
            # Only published for a verified set of files. The newest file may
            # have repeated rows and does not contain every historical card.
            summary = ('Файлов ФТС — '+number(scope['files'])+'. Разных пар «код и описание» — '+
                       number(r['count'])+'.')
        dates = classification_dates(v, state)
        if dates:
            backup = '<p>'+html.escape(dates)+'</p>'
    caption=reading_time(r['checked'])
    contacts=''
    if retries:
        caption='Общий обход · '+caption
        contacts=('<p><strong>Повторы без ответа</strong><br>'
                  'Время завершения группы запросов по Москве<br>'+
                  '<br>'.join(html.escape(x) for x in retries)+'</p>')
    if extra:caption+=' · '+('резерв HTTP'if 'по HTTP.'in note else'резерв HTTPS')
    elif note:caption+=' · только архив'
    return (f'<li data-key="{k}" data-state="{state}" data-extra="{int(extra)}" class="{state}"><details><summary id="source-{k}">'
            f'<span class="title"><b>{label}</b><small>{caption}</small></span>'
            f'<span class="flag">{status}</span></summary><div class="detail">'
            f'<p>{summary} {info}</p>{record_note(k,r,v,edition)}{backup}{action}{contacts}'
            f'<details class="receipt"><summary aria-label="Технические сведения · {label}">Технические сведения</summary>'
            f'<p>Ответов при общем обходе — {number(r["seen"])}. Повторно подтверждено — {number(r["reused"])}.</p>'
            f'{extra_detail(k,v)}<div>SHA-256 списка квитанций<code>{r["evidence"]}</code></div></details></div></details></li>')

def guide_html(x):
    if not x:return ''
    from . import fts_guide as fg
    rows=[]
    for k,label in [('svh','Свидетельства СВХ'),('port','Места временного хранения'),('doc','Номера для графы 44')]:
        a=x['parts'][k]
        text=('При проверке выпуск от '+ru_date(a['pending'])+' был на модерации') if a['status']=='moderation' else {'read':'Проверено','retained':'Сохранена копия','review':'Требуется сверка',
              'unavailable':'Источник не ответил'}[a['status']]
        ref='https://data.gov.ru/datasets/'+fg.SET[k][1]
        hidden=(' · Без сверенного описания '+str(a['hidden']))if a['hidden']else ''
        rows.append(f'<li><a href="{ref}" rel="noreferrer noopener">{label}</a>'
                    f'<div><strong>Файл от {ru_date(a["date"])}</strong> · Строк в файле — {number(a["rows"])}{hidden}</div>'
                    f'<p>{text}.</p><small>Последняя сверка файла — {reading_time(a["checked"])} МСК.</small></li>')
    return ('<div class="block foot"><details><summary>Справочники ФТС</summary><p>В калькуляторе откройте '
            '«Ещё» → «Документы и марки» → «Склады и графа 44». Эти сведения не меняют платёж.</p><ul>'+
            ''.join(rows)+'</ul></details></div>')

def printed_html(table):
    if table is None:return ''
    t=table['table']
    label={'read':'Получена таблица','review':'Изменения требуют проверки. Сохранена таблица',
           'unavailable':'Обновить таблицу не удалось. Сохранена таблица',
           'retained':'Копия таблицы'}[table['status']]
    return (f'<section class="block" aria-labelledby="ett-head"><h2 id="ett-head">Базовые ставки ЕЭК</h2>'
            f'<p>{label} на {reading_time(t["observed"])}. Кодов — {number(t["rows"])}. '
            'В разделах «Товар и код» и «Ежедневные обновления» можно открыть нужную страницу тарифа.</p>'
            '<p>Таблица служит для сверки. Дата расчётной базы указана вверху страницы.</p>'
            '<div class="bar"><a href="https://eec.eaeunion.org/comission/department/catr/ett/" '
            'target="_blank" rel="noreferrer noopener">Тариф на сайте ЕЭК ↗</a></div></section>')

def register_html(ip):
    if ip is None:return ''
    from .trois import PORTAL, url, evidence
    data=evidence(ip)['stats']
    d=data['ref']['edition']
    observed=reading_time(ip['checked'])
    tried=reading_time(ip['attempted'])
    state=('При проверке выпуск от '+ru_date(ip['latest'])+' был на модерации. В поиске сохранённая копия') if ip['status']=='moderation' else {'observed':'Файл проверен','review':'Проверьте изменения. Показана резервная выгрузка',
           'retained':'Сохранена прежняя выгрузка','unavailable':'Источник не ответил. Показана резервная выгрузка'}[ip['status']]
    return f"""<section class="block foot" aria-labelledby="ip"><h2 id="ip">ТРОИС России</h2>
<p>{state}. Выпуск ФТС от {ru_date(d)}. Номеров в реестре по файлу — {number(data['numbers'])}, строк — {number(data['rows'])}.</p>
<p>Последняя сверка файла — {observed} МСК. Проверка при выпуске сайта — {tried} МСК.</p>
<p>Отдельный справочник. Не входит в 15 проверок расчётной базы. Совпадение не доказывает нарушение. Отсутствие совпадения не разрешает ввоз.</p>
<div class="bar"><a href="{PORTAL}" rel="noreferrer noopener">Паспорт ФТС</a><a href="{url(d)}" rel="noreferrer noopener">Исходный CSV</a><a href="./trois.json">Сведения о сверке</a></div>
<details><summary>Контрольные суммы</summary><div>CSV ФТС<code>{data['sourceHash']}</code></div><div>Поисковый файл<code>{data['sha256']}</code></div></details></section>"""

def inventory_html(eac):
    entry=eac.get('inventory')
    if entry is None:return ''
    from .archive_index import confirm
    confirm(entry,eac['attempted'])
    item=entry['last']
    if entry['result']=='read':
        intro='Сверена опись полной выгрузки ЕАЭС.'
    else:
        intro={'limited':'Для сверки описи ЕАЭС не хватило времени.',
               'review':'Содержимое описи ЕАЭС требует проверки.',
               'unavailable':'Не удалось получить опись ЕАЭС.'}[entry['result']]
    s=f'<p>{reading_time(entry["attempt"])} МСК. {intro}'
    if item:
        s+=(f' Последняя сверенная опись за {ru_date(item["day"])}. '
            f'Заявлено записей — {number(item["records"])}, файлов с записями — {number(item["files"])}.')
    return s+(' Опись показывает объём архива на начало дня. Онлайн-таблица может измениться позже.'
              ' Для проверки номера откройте реестр.</p>')

def conform_html(eac):
    if eac is None:return ''
    from .conformity import CARD,FSA,REG,remote,period,summary,WINDOW
    from .core import shift
    s=summary(eac)
    stamps={row['stamp']for row in eac['days']}
    wanted=[shift(eac['target'],-i)for i in range(WINDOW)]
    covered={stamp for stamp in wanted if stamp in stamps and eac['tried'].get(stamp,'ok')=='ok'}
    months=''
    for o in eac['days']:
        d=o['stamp']
        day0=period(d)['from_date'][:10]
        hint=''if d in covered else ' · архивная копия'
        months+=(f'<li><a href="{remote(d)}" rel="noreferrer noopener">Изменения за {ru_date(day0)}</a>{hint}'
           f' · {number(o["count"])} записей. Получено {reading_time(o["at"])} МСК за {o["ms"]/1000:.1f} с.'
           f' Архив {number(o["size"])} байт.<code>{o["archive"]}</code></li>')
    census=''
    from . import issuers
    reg=eac['org']
    state_org={'review':'нужна сверка','limited':'не хватило времени','unavailable':'нет ответа','skipped':'загрузка не запрашивалась','ok':'файл прочитан'}[eac['orgStatus']]
    rdetail='Нет сохранённой копии.'
    if reg:
        rdetail=(f'Срез на {ru_date(reg["stamp"])}. Записей вместе с лабораториями — {number(reg["count"])}. '
               f'Получено {reading_time(reg["at"])} МСК. '
               f'<a href="{issuers.URL}" rel="noreferrer noopener">Текущий архив ЕАЭС</a>. Сумма прочитанного файла <code>{reg["archive"]}</code>')
    issuer_label=(f'<p><a href="{issuers.CARD}" rel="noreferrer noopener">Реестр органов ЕАЭС</a> — {state_org}. {rdetail}</p>')
    probe=eac.get('observed')
    if probe:
        ui=probe['eaeu']
        msg={'unavailable':'страница не ответила','unverified':'выгрузка не подтверждена',
             'error':'портал сообщил об ошибке','timeout':'превышено время ожидания',
             'sample':'получен пробный файл одной записи'}[ui['csv']]
        count=('В таблице на момент проверки — '+number(ui['count'])+' записей. ')if 'count'in ui else''
        rf={'home':'Раздел реестров','cert':'Сертификаты','declaration':'Декларации','agencies':'Аккредитованные лица'}
        notes={'page':'страница ответила','unavailable':'не удалось открыть','unknown':'ответ не подтверждён'}
        census=f'<p>{count}Проба CSV — {msg}.</p><p>Росаккредитация. Проверена доступность открытых страниц. Российский статус документов проверяйте отдельно.</p><ul>'+''.join(
            f'<li><a href="{FSA[k]}" rel="noreferrer noopener">{v}</a> · {notes[probe["rf"][k]]}</li>'for k,v in rf.items())+'</ul>'
    labels={'review':'нужна сверка архива','limited':'не хватило времени','unavailable':'нет ответа'}
    labels.update(unavailable='выпуск не получен')
    missing=' '.join('За '+ru_date(shift(d,-1))+' — '+labels.get(eac['tried'].get(d),'нет проверенного выпуска')+'.' for d in wanted if d not in covered)
    from . import doc_archive
    extra=[o for o in doc_archive.listing(eac).values() if doc_archive.active(o,eac['target'])]
    earlier=''
    if extra:
        count=sum(row['count'] for row in extra)
        days=len(extra)
        unit='дней'if 11<=days%100<=14 else 'день'if days%10==1 else 'дня'if 2<=days%10<=4 else 'дней'
        items=''.join(f'<li>За {ru_date(shift(r["stamp"],-1))} · записей {number(r["count"])}</li>' for r in extra)
        earlier=(f'<details><summary>Ранние выпуски · {days} {unit}</summary><p>Сохранены изменения за отдельные дни до этой недели. '
                 f'Записей — {number(count)}. В программе откройте нужный номер и нажмите «Проверить ранние выпуски». '
                 f'Исходные архивы за ранние даты могут быть уже недоступны на сайте ЕЭК.</p><ul>{items}</ul></details>')
    return f"""<section class="block foot" aria-labelledby="ec"><h2 id="ec">Сертификаты и декларации</h2>
<p>Изменения ЕАЭС за {ru_date(shift(wanted[-1],-1))} — {ru_date(shift(wanted[0],-1))}. Сверено {len(covered)} из {WINDOW} выпусков. {missing}</p>
<p>Проверка источника — {reading_time(eac['attempted'])} МСК. Записей в сохранённых выпусках — {number(s['rows'])}.</p>
<p>Это только изменения. Документы без недавних изменений ищите в полном реестре. Период отсчитывается до начала указанной даты.</p>
<div class="bar"><a href="{REG}" rel="noreferrer noopener">Полный реестр</a><a href="{CARD}" rel="noreferrer noopener">Карточка ЕЭК</a><a href="./eac.json">Сведения о файлах</a></div>
<details><summary>Доступность источников и даты</summary>{issuer_label}{census}{inventory_html(eac)}<ul>{months}</ul></details>{earlier}</section>"""

def last_contact(sync,reserve):
    if not sync:
        return None,'Журнал не получен'
    rounds=(reserve or {}).get('rounds')
    if rounds:
        return (rounds['at'],f"Повтор · попытка {rounds['last']} из 4. Общий обход № {rounds['full']} завершён {reading_time(rounds['finished'])}.")
    return sync['at'],'Общий обход · попытка '+str(sync['attempt'])+' из 4'

def offline_box(pin,date,stamp):
    from .portable import MAX_ZIP
    require(type(pin)is dict and set(pin)=={'bytes','sha256'}and type(pin['bytes'])is int and
            0<pin['bytes']<MAX_ZIP and type(pin['sha256'])is str and re.fullmatch('[a-f0-9]{64}',pin['sha256']),FAIL)
    size=f"{pin['bytes']/1_000_000:.1f}".replace('.',',')
    src=P(__file__).with_name('portable.js')
    require(not src.is_symlink()and src.is_file()and 0<src.stat().st_size<10000,FAIL)
    section=f"""<section id="offline" class="block run" aria-labelledby="offline-title">
<h2 id="offline-title">Копия для работы без интернета</h2>
<p>База от {date}. Источники проверяли {ru_date(stamp)}. Копия не обновляется сама.</p>
<div class="bar"><button class="primary" id="save-offline" type="button" hidden>Скачать ZIP · {size} МБ</button>
<button id="stop-offline" type="button" hidden>Отменить</button>
<a id="save-again" hidden>Сохранить ещё раз</a></div>
<p id="offline-state" role="status" class="muted">Откройте эту страницу на сайте в браузере с включённым JavaScript.</p>
<p class="muted">В архиве один файл Import-PRO.html. Распакуйте его и откройте в браузере. Ваших инвойсов и расчётов в копии нет.</p>
</section>"""
    return section,'\n'+src.read_text('utf8')

def render(who,manifest,backup,ip=None,eac=None,table=None,guide=None,offline=None):
    from .status_view import STYLE,LOGO
    from . import presentation
    STYLE+=presentation.STATUS
    a=sb.payload(who,manifest,backup,ip=ip,eac=eac,table=table,guide=guide)
    run=a['source']
    issued=run['event']=='schedule'
    m=decode(manifest)
    sync=m.get('sync')
    contact,attempt_text=last_contact(sync,a['reserve'])
    state={'published':'Выпуск опубликован','unchanged':'Без смены редакции','invalid':'Выпуск отклонён',
        'review':'Требуется решение','error':'Проверка неполная','blocked':'Выпуск заблокирован',
        'rollback':'Возврат к прежней базе'}.get(a['outcome'],'Нет журнала')
    op={'update':'проверка источников','rollback':'откат','review':'согласование','redeploy':'повторная публикация'}[run['operation']]
    rows='';meter='';status='Нет данных';summary='К этому выпуску журнал источников не приложен.'
    buttons=''
    if sync:
        seq=sorted(dl.STEPS,key=lambda k:('error','review','ok').index(sync['steps'][k]['state']))
        steps=sync['steps']
        contacts=contact_notes(sync,backup)
        rows=''.join(row_html(k,steps[k],a['reserve'],contacts.get(k),a['edition'])for k in seq)
        meter='<div class="meter" aria-hidden="true">'+''.join('<i class="'+steps[k]['state']+'"></i>' for k in seq)+'</div>'
        n=a['passed']
        errs=sum(steps[k]['state']=='error' for k in seq)
        reviews=len(seq)-n-errs
        extra=rows.count('data-extra="1"')
        status=f'{n} из {len(seq)}'
        summary=f'Сбоев — {errs}, на проверке — {reviews}.'
        if not (errs or reviews):summary='Проверены файлы всех разделов.'
        options=(('all','Все',len(seq)),('error','Сбои',errs),('review','На проверке',reviews),('extra','Резерв',extra),('ok','Сверены',n))
        buttons=''.join(f'<button type="button" data-view="{k}" aria-pressed="{str(k=="all").lower()}" aria-controls="items">{name} · {count}</button>'for k,name,count in options if count)
    date=ru_date(a['date'])
    view=('<div class="filters" role="group" aria-label="Выбрать источники" hidden>'+buttons+'</div>'
         '<p id="display" role="status"></p><ul id="items">'+rows+'</ul>')if rows else '<p>'+summary+'</p>'
    caption='По расписанию'if issued else'<span title="Ручной запуск или автоматический повтор по запросу GitHub">По запросу</span>'
    schedule_hint='План — ежедневно в 06:00 МСК.'
    script=P(__file__).with_name('pulse.js')
    require(script.is_file()and not script.is_symlink()and 0<script.stat().st_size<20000,FAIL)
    pins=dict(manifest=a['manifest'],backup=a['backup'],day=a['day'],edition=a['date'],at=a['at'],origin=run)
    pins['complete']=presentation.sections_ok(sync,date,dl.TITLES)
    # Redeployments, partial probes and view time cannot renew this clock.
    pins['scan']=sync['started'] if sync else None
    reasons=presentation.register()['blockers']
    pins['messages']={key:' '.join(reasons[key][2:]) for key in ('clock','other','missing')}
    pins['messages']['year']='Ставки прошлого года нельзя переносить автоматически. Дождитесь проверки за новый год.'
    for k in ('troisMeta','eacMeta','printedMeta','guideMeta'):
        if k in a:pins[k]=a[k]
    section=extra_js=offline_link=''
    if offline is not None:
        require(a['day'],FAIL)
        section,extra_js=offline_box(offline,date,a['day'])
        STYLE+='\n#offline-state:is(.alarm,.hold){padding:10px 12px;border-radius:10px}#offline [hidden]{display:none}#validation>a{display:inline-flex;align-items:center;padding:7px 4px;min-height:44px;font-size:15px}'
        pins['portable']=offline
        offline_link='<a href="#offline">Копия без сети</a>'
    STYLE+='.checks-dates{margin:12px 0}.checks-dates div{display:flex;justify-content:space-between;gap:4px 16px;flex-wrap:wrap;border-bottom:1px solid var(--line);padding:8px 0}.checks-dates dd{margin:0;font-variant-numeric:tabular-nums;font-weight:630}.checks-dates dt{overflow-wrap:anywhere}'
    STYLE+='\n#edition-age{padding:10px 14px;margin:0 0 12px;border-radius:10px;font-size:16px;line-height:1.4}#edition-age[hidden]{display:none}'
    js=';(()=>{"use strict";const pins='+json.dumps(pins,ensure_ascii=True,sort_keys=True,separators=(',',':'))+'\n'+script.read_text('utf8')+extra_js+'\n})();'
    require('</script'not in js.lower()and '</style'not in STYLE.lower()and '\r'not in STYLE,FAIL)
    csp="default-src 'none'; script-src "+key_for_code(js)+"; style-src "+key_for_code(STYLE)+"; img-src data:; base-uri 'none'; form-action 'none'; connect-src 'self' https://api.github.com"
    page = f"""<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer"><meta http-equiv="Content-Security-Policy" content="{html.escape(csp)}">
<link rel="icon" type="image/svg+xml" href="data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSI0OCIgaGVpZ2h0PSI0OCIgdmlld0JveD0iMCAwIDQ4IDQ4Ij48cmVjdCB3aWR0aD0iNDgiIGhlaWdodD0iNDgiIHJ4PSIxNCIgZmlsbD0iIzAwNmY1ZiIvPjxwYXRoIGQ9Ik0yNCA3IDM5IDE1IDM5IDMyIDI0IDQxIDkgMzIgOSAxNVogTTkgMTUgMjQgMjQgMzkgMTUgTTI0IDI0VjQxIE0xNi41IDExIDMxLjUgMTkuNSIgZmlsbD0ibm9uZSIgc3Ryb2tlPSIjZmZmIiBzdHJva2Utd2lkdGg9IjIuNiIgc3Ryb2tlLWxpbmVqb2luPSJyb3VuZCIgc3Ryb2tlLWxpbmVjYXA9InJvdW5kIi8+PC9zdmc+">
<title>Состояние источников · Импорт PRO</title><style>{STYLE}</style></head>
<body><a class="skip" href="#sources">К источникам</a>
<header><div class="wrap"><div class="brand">{LOGO}Импорт PRO</div><a href="./index.html">К калькулятору →</a></div></header>
<main class="wrap"><h1>Состояние источников</h1>
{presentation.summary(sync,date,dl.TITLES)}
<div id="snapshot"><details class="snapshot104"><summary>Редакция базы и время проверки</summary><p><span class="tag {'hold' if a['outcome']not in ('published','unchanged') else 'info'}">{state}</span></p><p id="edition-age" class="muted" hidden></p><div class="metrics">
<div class="metric"><span id="edition-title" class="meta">{'Архивная база' if sync and a['date']<sync['day'] else 'Редакция базы'}</span><strong>{date}</strong><p class="muted">{number(a['codes'])} кодов · № {a['release']}</p></div>
<div class="metric"><span class="meta">Проверка, МСК</span><strong>{reading_time(contact)}</strong><p class="muted">{attempt_text}</p></div>
<div class="metric"><span class="meta">Сверено разделов</span><strong>{status}</strong>{meter}<p class="muted">{summary}</p></div></div></details>
<div id="validation"><p id="verified" class="hold" role="status">Снимок страницы. Текущий выпуск ещё не подтверждён.</p>
<button type="button" id="reread" hidden>Сверить с сайтом</button>{offline_link}</div></div>
<section class="block run" aria-labelledby="clock"><div class="line"><h2 id="clock">Об этом отчёте</h2><span class="tag info">{caption}</span></div>
<p>{op.capitalize()} · начало {reading_time(run['start'])}.</p>
<div class="bar"><a href="{ACTIONS}/runs/{run['run']}" rel="noreferrer noopener" target="_blank">Запуск № {run['run']} ↗</a>
<span class="muted">Попытка задания № {run['attempt']}</span></div>
<h3>Проверка по расписанию</h3>
<p class="alarm" id="scan-age" role="status" hidden>С начала проверки в этом отчёте прошло не менее 26 часов. Проверьте, был ли новый запуск.</p>
<div class="notice"><p id="schedule" role="status">{schedule_hint}</p><p id="schedule-note">GitHub может задержать запуск. Чтобы увидеть последнее событие, проверьте расписание.</p></div>
<div class="bar"><button type="button" class="primary" id="probe" hidden>Проверить расписание</button>
<a href="{WORKFLOW}?query=event%3Aschedule" target="_blank" rel="noopener noreferrer">Журнал GitHub ↗</a></div>
<details id="run-days" hidden><summary id="day-summary">Плановые запуски</summary>
<p class="muted" id="day-info"></p><ol id="day-list" aria-label="Дни проверки по Москве"></ol></details>
<p class="muted">Проверка разовая. Браузер запрашивает у GitHub только сведения о задании и плановых запусках. Данные поставок не передаются. Если к 08:00 МСК нового события нет, появится предупреждение.</p>
<noscript>Для повторной сверки в браузере включите JavaScript или откройте журнал GitHub.</noscript></section>
<section aria-labelledby="sources"><h2 id="sources" tabindex="-1">Источники по разделам</h2><p class="lead">Откройте раздел, чтобы узнать дату последней успешной сверки. Резервные данные в расчёте не используются.</p>
{block_dates(sync)}{deadlines(sync)}{view}</section>{printed_html(table)}{register_html(ip)}{conform_html(eac)}{guide_html(guide)}
{section}<section class="block foot" aria-labelledby="verify"><h2 id="verify">Как проверить выпуск</h2>
<p>Основные файлы загружаются по HTTPS. Данные резервного канала HTTP требуют сверки с первоисточником. Если основной источник недоступен, новая сумма на основании резерва не появляется.</p>
<div>Идентификатор расчётной базы<code>{a['edition']}</code></div>
<div>Тип события в GitHub<code>{run['event']}</code></div>
<div>SHA-256 манифеста сайта<code>{a['manifest']['sha256']}</code></div>
<div class="bar"><a href="./status.json">Статус разделов в JSON</a><a href="./data/manifest.json">Манифест выпуска</a><a href="./SHA256SUMS.txt">Контрольные суммы файлов</a></div>
<p class="muted">Результат калькулятора предварительный. Проверка файлов не подтверждает применимость ставок, льгот или мер по вашей декларации.</p></section>
</main><script>{js}</script></body></html>""".encode('utf8')
    require(within_budget(page), FAIL)
    return page


def within_budget(page):
    """The existing page budget is unchanged. Only the exact local annex gets extra room."""
    if type(page) is not bytes or not 0 < len(page) < BASE_LIMIT + ANNEX_LIMIT:
        return False
    if len(page) < BASE_LIMIT:
        return True
    annex = origin_table().encode('utf8')
    return len(annex) <= ANNEX_LIMIT and page.count(annex) == 1 and len(page) - len(annex) < BASE_LIMIT


def check(data,who,manifest,backup,ip=None,eac=None,table=None,guide=None,offline=None):
    require(type(data)is bytes and 0<len(data)<BASE_LIMIT + ANNEX_LIMIT and data==render(who,manifest,backup,ip=ip,eac=eac,table=table,guide=guide,offline=offline),FAIL)
    return True

def confirm(doc,view,manifest,backup,expected=None,ip=None,eac=None,table=None,guide=None,offline=None):
    """Validate the home page and the separate status file as a pair."""
    if sb.OPEN not in doc:
        require(offline is None and view is None and expected is None and ip is None and eac is None and table is None and guide is None,FAIL)
        return doc
    bare=sb.strip(doc,manifest,backup,expected,ip=ip,eac=eac,table=table,guide=guide)
    who=decode(doc.split(sb.OPEN,1)[1].split(sb.LOAD,1)[0])['source']
    check(view,who,manifest,backup,ip=ip,eac=eac,table=table,guide=guide,offline=offline)
    return bare

def local(folder,doc,expected=None):
    p=P(folder)/'status.html'
    require(not p.is_symlink()and(not p.exists() or p.is_file()and p.stat().st_size<BASE_LIMIT + ANNEX_LIMIT),FAIL)
    from . import trois, conformity, printed, fts_guide, portable
    offline=portable.local(folder)
    guide=fts_guide.local(folder)
    table=printed.local(folder)
    eac=conformity.local(folder)
    ip=trois.check_pair(*trois.local_files(folder))
    if sb.OPEN not in doc:
        require(offline is None and not p.exists()and expected is None and ip is None and eac is None and table is None and guide is None,FAIL)
        return doc
    from . import officepack
    restored=officepack.local(folder,doc)
    return confirm(restored,p.read_bytes()if p.is_file()else None,*sb.read_files(folder),expected,ip=ip,eac=eac,table=table,guide=guide,offline=offline)

if __name__=='__main__':raise SystemExit(cli())
