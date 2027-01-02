"""Presentation-only transformations of the pinned sixth script. No values in the ledger are set here."""
from .core import P, require, raw, sha, decode
from . import workpack
from .annex13 import INK_DOC

def asset(name, cap):
    path=P(__file__).with_name(name)
    require(path.is_file() and not path.is_symlink() and 0<path.stat().st_size<cap,
            'Файл интерфейса отсутствует или слишком велик')
    s=path.read_bytes().decode('utf-8')
    require('</script' not in s.lower() and '</style' not in s.lower() and '\r' not in s and '\x00' not in s,
            'Проверьте формат файла интерфейса')
    return s

THEME=asset('theme.css',7500)
STYLE=THEME+asset('layout.css',40000)+asset('extras.css',12000)+asset('decision.css',18000)+asset('source.css',9000)
STYLE+=asset('work.css',28000)
ENTRY=asset('presentation.js',34000)
require(ENTRY.count('/*THEME*/')==1,'Проверьте подключение стилей')
ENTRY=ENTRY.replace('/*THEME*/',raw(STYLE).decode('utf-8'))
require(ENTRY.count('/*INK*/')==1,'Проверьте ссылку на решение')
ENTRY=ENTRY.replace('/*INK*/',raw(INK_DOC).decode('utf-8'))

from .evidence import register
MODEL=asset('review.js',15000)
require(MODEL.count('/*CATALOGUE99*/')==1,'Проверьте формат открытого справочника')
MODEL=MODEL.replace('/*CATALOGUE99*/',raw(register()['directory']).decode('utf-8'))
EXTRA=asset('studio.js',54000)
require(EXTRA.count('/*SURVEY109*/')==1,'Проверьте подключение сверки XML')
EXTRA=EXTRA.replace('/*SURVEY109*/',asset('customs_audit.js',30000))
require(EXTRA.count('/*MODEL97*/')==1,'Проверьте загрузку инструментов')
def local_review():
    group=('model','boot','extract','compare','rank','ref','analogues','freight','marks','match','finance',
           'xml','files','risk','history','ui')
    panels=('documents','review','opinion','ledger','monitor')
    def collect(names):
        return '\n'.join(asset('work_'+key+'.js',43000) for key in names)
    javascript=collect(group)
    code=sha(asset('work_rank.js',14000).encode())
    inserts={'/*PANELS127*/':collect(panels),'/*READER_PIN*/null':raw(workpack.meta()).decode(),
             '/*INK127*/null':raw(INK_DOC).decode()}
    for name in ('pairs','trials'):
        index=decode(asset('work_'+name+'.json',34000))
        require(index['algorithm']==code,'Указатель практики собран другим алгоритмом')
        inserts['/*'+name.upper()+'127*/null']=raw(index).decode()
    for marker,value in inserts.items():
        require(javascript.count(marker)==1 and '</script' not in value.lower(),
                'Проверьте структуру модуля сверки')
        javascript=javascript.replace(marker,value)
    return javascript

WORK=local_review()
ENTRY+='\n'+WORK+'\n'+EXTRA.replace('/*MODEL97*/',MODEL)+'\n'+asset('decision.js',30000)+'\n'+asset('journal.js',18000)

# Insert at unique anchors inside the desk. display_units checks both
# directions, the script boundaries and the exact bytes in both builds.
def before(anchor, prefix):
    return anchor,prefix+anchor

def after(anchor, suffix):
    return anchor,anchor+suffix

RULES=(
    ("     b.hidden=false;focus58(b)\n",
     "     b.hidden=false\n     const review96=\u0024d('matrixPreview')\n"
     "     review96.tabIndex=-1;focus58(review96,'start')\n"),
    before('   function entry(){',ENTRY+'\n'),
    after('    const selectedArea=current\n',
          "    host.classList.toggle('start96',current==='invoice'&&stage===0&&!warning&&!loading&&!ask&&!own)\n"),
    ('<h1 tabindex="-1" id="first58">Перетащите инвойс сюда</h1>',
     '<h1 tabindex="-1" id="first58">Расчёт импорта</h1>'),
    before("     button('choose',ic('load')+' Загрузить инвойс'",
           "     '<div class=\"startActions96\">'+\n"),
    before("     '<div class=\"trust58\">'+ic('shield',16)",
           "     b58('old',ic('bill',19)+' Быстрый расчёт','quick96','aria-describedby=\"quickHelp96\"')+'</div><span id=\"quickHelp96\" class=\"screenreader58\">Один товар без инвойса</span>'+\n"),
    ('     z.innerHTML= current===\'issues\'?questions58():current===\'product\'?catalog58():current===\'mine\'?mine58():more58()',
     '     z.innerHTML= current===\'issues\'?questions58():current===\'product\'?catalog58():current===\'mine\'?mine58():more58()\n'
     "     if(current==='more')surface96.tools(z)"),
    before("    if(k==='skip27'){keyboardStart27();return}",
           "    if(k==='studio97'){studio97.open(b.dataset.tool97);return}\n    if(k==='example96'||k==='template96'){surface96.openExample(k);return}\n"),
    before("    if(current==='issues'){view58(focus);return}",
           "    surface96.present()\n"),
    ("    if(k==='seeTax')modal58('Платежи по декларации','<div>'+tax",
     "    if(k==='seeTax')modal58('Платежи по декларации',surface96.context(q)+'<div>'+tax"),
    ("    else if(k==='seeBudget')modal58('Бюджет поставки','<div>'+budget",
     "    else if(k==='seeBudget')modal58('Бюджет поставки',surface96.context(q)+'<div>'+budget"),
    ("    else modal58('Себестоимость','<div>'+ex",
     "    else modal58('Себестоимость',surface96.context(q)+'<div>'+ex"),
    ("    modal58('№ '+n+' · '+p.name,caption+'<div>'+fees",
     "    modal58('№ '+n+' · '+p.name,caption+surface96.context(q,true)+'<div>'+fees"),
)

# Keep both adapters reversible along with the view that consumes them. The original
# trademark UI and the independent pre-design checksum remain byte-for-byte intact.
from . import efficiency, file_labels, tariff_disclosure, search_feedback
_MARKS='    return {open,action,bytesFor,bounded,linkOut,validDay,nfmt,notice,conflict}'
RULES+=((_MARKS,asset('work_brand.js',1800)+_MARKS[:-1]+',review127}'),)+efficiency.DISPLAY + tariff_disclosure.DISPLAY + file_labels.DISPLAY + search_feedback.DISPLAY

STATUS=THEME+"""
@media screen {
 body {--ink:var(--ink96);--soft:var(--muted96);--green:var(--brand96);--paper:var(--paper96);--line:var(--line96)}
 body :is(button,a[href],summary):not(.skip,[hidden]) {min-width:var(--tap96);min-height:var(--tap96);max-width:100%;overflow-wrap:anywhere}
 body a[href]:not(.skip,[hidden]) {display:inline-flex;align-items:center;line-height:1.45}
 .update96 {border-inline-start:4px solid var(--tone96);border-radius:var(--r2);
  color:var(--ink96);background:var(--wash96);padding:var(--u4) var(--u6);margin:var(--u4) 0}
 .update96 h2 {margin:0;font-size:1.125rem;line-height:1.35;color:var(--tone96)}
 .update96 p {margin:var(--u2) 0 0;line-height:1.5}
 .update96 .next96 {display:inline-flex;min-height:44px;align-items:center;text-decoration:underline}
 .update96 .tip96{color:var(--tone96);font-weight:650}
 .update96 a {color:var(--brand96);font-weight:650}
 body .block,body .metric {border-radius:var(--r2)}
 body .tag,body .flag {font-variant-numeric:tabular-nums}
 body .update96[data-signal96="ok"]:not(.verified104) {--tone96:var(--ink96);--wash96:var(--paper96);border-color:var(--line96)}
 body .update96 .sections104 summary {display:flex;justify-content:space-between;padding:var(--u2) 0;gap:var(--u3);line-height:1.45;font-weight:600;color:var(--ink96)}
 body .update96 .sections104 summary:hover {color:var(--brand96);text-decoration:underline;background:transparent}
 body .update96 .sections104[open] p {margin:0 0 var(--u2)}
 body .detail .official104 {display:inline-flex;min-height:var(--tap96);font-weight:600;color:var(--brand96);justify-self:start}
 body .snapshot104 {margin:0 0 var(--u3);min-width:0;max-width:100%}
 #scan-age{border-radius:var(--r2);padding:var(--u3) var(--u4);line-height:1.5}
 #scan-age:not([hidden])~.notice #schedule:not([data-state])+#schedule-note{display:none}
 body .snapshot104>summary {display:flex;align-items:center;justify-content:space-between;gap:var(--u3);
  padding:var(--u3) var(--u4);font-weight:650;color:var(--brand96);line-height:1.4;background:var(--paper96);border:1px solid var(--line96);border-radius:var(--r2)}
 body .snapshot104>summary:hover {background:var(--okbg96)}
 body .snapshot104>.metrics{border-radius:var(--r2)}
 body .snapshot104>.metrics .metric:first-of-type strong{font-size:1.125rem;color:var(--ink96)}
 body #items .receipt summary {color:var(--brand96)}
 body #items .receipt summary:after {flex-shrink:0}
 body #items summary[id]{scroll-margin-block:72px}
 body #items summary:target {outline:3px solid var(--brand96);outline-offset:-3px;border-radius:var(--r2)}
 body #items .ok .flag {color:var(--ok96);background:var(--okbg96)}
 body #items .review .flag {color:var(--warn96);background:var(--warnbg96)}
 body #items .error .flag {color:var(--fail96);background:var(--failbg96)}
 @media(max-width:640px) {.update96{padding:var(--u3) var(--u4)}.update96 p{font-size:.9375rem}}
}
"""

def sections_ok(sync, date, titles):
    return bool(sync and date=='.'.join(reversed(sync['day'].split('-'))) and
                sync['status'] in ('published','unchanged') and set(sync['steps'])==set(titles) and
                all(row['state']=='ok' for row in sync['steps'].values()))


def summary(sync, date, titles):
    """The check and calculation edition are independent. Never relabel an older edition."""
    import html
    if not sync:
        return ('<section class="update96" data-signal96="attention"><h2>Нет журнала проверки</h2>'
                '<p>Расчётная база от '+html.escape(date)+'. Проверка на эту дату не подтверждена. '
                'Перед расчётом сверьте выпуск с сайтом.</p></section>')
    day='.'.join(reversed(sync['day'].split('-')))
    def names(state, reason=None):
        return ', '.join(html.escape(title) for key,title in titles.items()
                        if sync['steps'].get(key,{}).get('state')==state and
                        (reason is None or sync['steps'][key].get('reason')==reason))
    failed, pending=names('error'),names('review')
    checked=sections_ok(sync,date,titles)
    signal='error' if failed else 'ok' if checked else 'attention'
    day_label=html.escape(day)
    if date!=day:
        heading='Сверка за '+day_label
        advice='Дата базы отличается. Итог закрыт до проверки на дату декларации.'
    elif not checked:
        heading='Сверка за '+day_label
        advice='Сверка не завершена. Итог закрыт. Откройте журнал.'
    else:
        heading='Проверка за '+day_label
        advice='Все разделы сверены на эту дату. В калькуляторе проверьте дату декларации и курс.'
    items=[]
    changed=names('review','change')
    if changed:items.append('<b>Есть изменения.</b> '+changed+'.')
    if pending and pending!=changed:
        other=', '.join(html.escape(title) for k,title in titles.items()
                        if sync['steps'].get(k,{}).get('state')=='review' and sync['steps'][k].get('reason')!='change')
        if other:items.append('<b>Нужна сверка.</b> '+other+'.')
    if failed:items.append('<b>Не проверены.</b> '+failed+'.')
    rows=tuple(sync['steps'].values())
    counts=[label+str(len([r for r in rows if r['state']==state]))
            for label,state in [('Не проверено — ', 'error'),('На сверке — ', 'review')]
            if any(r['state']==state for r in rows)]
    more=('<details class="sections104"><summary>'+' · '.join(counts)+'</summary>'+
          '<p>Проверка за '+day_label+'</p>'+
          ''.join('<p>'+x+'</p>' for x in items)+'</details>') if items else ''
    return ('<section class="update96" data-signal96="'+signal+'" aria-labelledby="daily96">'
            '<h2 id="daily96" aria-live="polite" aria-atomic="true">'+heading+'</h2>'
            '<p class="tip96">'+advice+'</p>'+more+
            '<a class="next96" href="#sources">Открыть журнал по разделам</a></section>')
