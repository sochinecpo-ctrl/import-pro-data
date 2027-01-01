"""Bind UI and API eligibility to the same verified Moscow-day receipt.

All transformations have an exact inverse. No approved tariff, exchange record,
document or calculation formula is overwritten in the build.
"""
from .core import P, ROOT, raw, read, require
from .dailylog import TITLES
from . import tariff_notes_ui

def script(name):
    p=P(__file__).with_name(name)
    require(p.is_file() and not p.is_symlink() and 0 < p.stat().st_size < 50000,
            'Не удалось проверить компонент поставки')
    body=p.read_bytes().decode()
    require(all(x not in body.lower() for x in ('</script','</style','\x00','\r')),
            'Недопустимая разметка в компоненте поставки')
    return body

def register():
    reg=read(P(__file__).with_name('registry.json'))
    require(reg['format']=='ipro-policy/1' and len(TITLES)==15,'Проверьте словарь статусов')
    reg['sources']=list(map(list,TITLES.items()))
    # The post-deploy reader checks out only libipro. Carry the exact
    # reviewed list in the package. The full build checks it against the
    # repository before it can produce any deployable artifact.
    origins=ROOT/'data/origins.json'
    require(reg['links'] and all(k in reg['links'] for k in reg['linksBySource'].values()),
            'Проверьте ссылки на источники')
    if origins.exists():
        require(read(origins)==reg['links'],'Адреса источников изменились')
    return reg

LIB=script('contract.js')+'\nconst Contract98=createContract98('+raw(register()).decode()+')\n'
CLOCK=script('authority.js')
def before(a,b): return (a,b+a)

TRACK=script('records.js')+'\n'+script('shipment.js')+'\n'
CORE=tariff_notes_ui.CORE+(
    before("function tariffHold13(c,dt){",tariff_notes_ui.NOTE_JS+'\n'),
    before(" const hasHome=()=>!!$('start19')&&!trial19",script('quick.js')+'\n'),
    before('let S=base(),tab=0,page=0,plan=null,list=[],patch={},saved={},timer,errors=[],result,job=0;',TRACK),
    before('const DayRates34=(()=>{',LIB),
    before(' function status36(){',CLOCK),
    (" function todayReady36(){\n  const z=Feed27.live,m=z.remote,t=today()",
     " function todayReady36(){return verifiedAt98(today())}\n function verifiedAt98(t){\n  const z=Feed27.live,m=z.remote"),
    (' return Object.freeze({guard,ready36,todayReady36,',
     ' return Object.freeze({status98,sections98,code98,block98,reference98,guard,ready36,todayReady36,'),
    (" function reason(d){\n  if(!day(d))",
     " function reason(d){\n  const denied=block98(d)\n  if(denied)return denied\n  if(!day(d))"),
    ("  const problem=reason(d)\n  if(problem)return problem",
     "  const problem=reason(d)||block98(d,s?.pin27)\n  if(problem)return problem"),
    ("  if(restriction272())return restriction272()\n  const clock=live.cloud.log",
     "  if(restriction272())return restriction272()\n  if(s?.date){const why98=DayRates34.block98(s.date,s.pin27);if(why98)return why98}\n  const clock=live.cloud.log"),
)
DISPLAY=(
    before("    if(x.base===today()&&(DayRates34.reason(x.base)||Editions27.block({date:x.base,pin27:x.edition27})))",
           "    const hold98=DayRates34.block98(x.base,x.edition27)\n    if(hold98)return hold98\n"),
)

def compose(existing, additions):
    """Keep an invertible, one-to-one pair for each original source segment.

    Edit an earlier inserted block at its point of origin. Every resulting
    fragment must still be uniquely identifiable in the final page. The page
    verifier checks this in both directions against the pinned byte hashes.
    """
    result=list(existing)
    for src, dest in additions:
        hits=[i for i,(_,block) in enumerate(result) if src in block]
        if not hits:
            # The caller may replace a paragraph spanning earlier small
            # wording edits. Fold those into one anchored original paragraph
            # so both the forward and inverse payload each occur once.
            for i in reversed(range(len(result))):
                original, fragment = result[i]
                if fragment and fragment in src:
                    require(src.count(fragment)==1,'Неоднозначное поле страницы')
                    src=src.replace(fragment,original,1)
                    result.pop(i)
            result.append((src,dest))
            continue
        require(len(hits)==1,'Неоднозначный источник исправления')
        i=hits[0]
        original,block=result[i]
        require(block.count(src)==1,'Неоднозначный участок страницы')
        result[i]=(original,block.replace(src,dest,1))
    return tuple(result)

CORE+=(
    (" function bank(d){return pick(d).row}",
     " function bank(d){return block98(d)?null:pick(d).row}"),
    ("if(!row)return source==='conflict'?",
     "if(source!=='conflict'&&block98(d))return reference98(d)?label(reference98(d),d)+' · только для справки':'Курс не применён.'\n  if(!row)return source==='conflict'?"),
    ("  const row=bank(d)\n  return gap8('<b>Дата ДТ",
     "  const row=bank(d)||reference98(d)\n  return gap8('<b>Дата ДТ"),
    ("   const text=f+(m&&r?' Курс ЦБ есть.':'')",
     "   const text=f"),
    ("function currency53(S,force=false){\n let bank=DayRates34.bank(S.date)",
     "function currency53(S,force=false){\n if(DayRates34.block98(S.date,S.pin27))return false\n let bank=DayRates34.bank(S.date)"),
    ("function defaultHigh8(p,s=S){\n let v=match6(p,s)",
     "function defaultHigh8(p,s=S){\n if(DayRates34.block98(s.date,s.pin27))return\n let v=match6(p,s)"),
    ("function choose6(i){\n let p=S.goods[i],r=match6(p,S)",
     "function choose6(i){\n const warning98=DayRates34.block98(S.date,S.pin27)\n if(warning98)return msg(warning98)\n let p=S.goods[i],r=match6(p,S)"),
    ("function fxLabel8(){let a=DayRates34.bank(S.date),x=S.rateDate",
     "function fxLabel8(){\n if(DayRates34.block98(S.date,S.pin27))return 'Курс для расчёта не применён'\n let a=DayRates34.bank(S.date),x=S.rateDate"),
    (" function valid(s,d=official){\n  const files=d.checks17?.files||{}",
     " function valid(s,d=official){\n  if(!s||d!==official||DayRates34.guard(s)||Editions27.block(s))return false\n  const files=d.checks17?.files||{}"),
    ("    hint8(e8(reason(d)||'Дата ставок и курса совпадает с датой ДТ. Проверьте условия ввоза.')),\n    hint8('Расчётная редакция · '+fmtDate8(official.date)+'. Для архива укажите дату регистрации ДТ в форме.'))",
     "    hint8(e8(reason(d)||'Ставки проверены на дату регистрации ДТ. Сверьте условия ввоза.')))"),
    ("btn19(pic19('db')+'Ставки на '+fmtDate8(official.date),\"dialog8('sources')\",'','id=\"dateBook19\"')",
     "btn19(pic19('db')+'Открыть источники ставок',\"dialog8('sources')\",'','id=\"dateBook19\"')"),
    ("const notice=$('speak19'),newText=title+' · '+(summary||msg)+(active?' · '+external20(z.r,z.s,true):'')",
     "const notice=$('speak19'),newText=(!active&&String(msg).toLowerCase().includes('итог закрыт')?'':title+' · ')+(summary||msg)+(active?' · '+external20(z.r,z.s,true):'')"),
    (" if(v.calculationUnavailable||!s?.goods?.length||DayRates34.guard(s)||Editions27.block(s))return true",
     " if(v.calculationUnavailable||!s?.goods?.length||DayRates34.guard(s)||Editions27.block(s))return true\n if(v.r&&!Chain99.knownProjection(v))return true"),
    ("  if(v.calculationUnavailable||oldBlocked13(t))return {...t,r:{},calculationUnavailable:true}",
     "  if(v.calculationUnavailable||oldBlocked13(t)||!Chain99.knownProjection({...t,r:v.r}))return {...t,r:{},calculationUnavailable:true}"),
    ("function state(){return {v:4,tariffDate:",
     "function state(){return {v:4,trace99:Chain99.form(S),tariffDate:"),
    (" if(v.dataEdition17||v.tariffDate)Editions27.apply(Editions27.exact(v.dataEdition17,v.tariffDate))",
     " Chain99.check(v.trace99)\n if(v.trace99&&v.trace99.lines.length!==next.goods.length)fail('Проверьте строки в копии поставки.')\n if(v.dataEdition17||v.tariffDate)Editions27.apply(Editions27.exact(v.dataEdition17,v.tariffDate))"),
    ("editionRestore17(v,next,p,l);S=next;S.pin27=edition17;draftConflict27=''",
     "editionRestore17(v,next,p,l);S=next;S.pin27=edition17;Chain99.recover(S,v.trace99,S);draftConflict27=''"),
    (" function load(){\n   try{\n     const s=sessionStorage.getItem(slot)\n     if(!s||s.length>2800)return null\n     const o=JSON.parse(s)\n     if(!o||o.version!==1||o.book!==edition17||o.dateKey!==official.date||typeof o.inputs!=='object'||!o.inputs)return null\n     const d=o.inputs\n     for(const k of fields)if(typeof d[k]!=='string'||d[k].length>(k==='code'?160:60))return null\n     if(d.origin&&!origin8.includes(d.origin)||d.date&&!date18(d.date))return null\n     if(typeof o.count!=='string'||o.count.length>24||typeof o.demo!=='boolean')return null\n     return o\n   }catch{return null}\n }\n const first=()=>{try{return !!load()&&sessionStorage.getItem(modeKey)==='quick'}catch{return false}}\n const mode=v=>{if(!trial19)try{sessionStorage.setItem(modeKey,v)}catch{}}\n function render(){\n    const node=$('draft29')\n    if(!node||!hasHome())return\n    const dirty=!!qDirty19()\n    node.classList.toggle('warn29',!!unsafe)\n    node.classList.toggle('renew29',restored)\n    node.hidden=!(dirty||unsafe)\n    node.textContent=unsafe?'Браузер запретил автосохранение. Скачайте справку или запишите ввод до обновления страницы.':\n     restored?'Ввод восстановлен. Проверьте дату и подтвердите условия заново.':'Основные поля сохранены в этой вкладке. После обновления подтвердите условия заново.'\n }\n function store(){\n    if(!hasHome()||busy)return\n    if(pendingCount){\n      const same=main.every(k=>pendingCount.inputs[k]===qread18(k))\n      if(!same)pendingCount=null\n      else if($('tsCount23')){\n        $('tsCount23').value=pendingCount.count\n        Tech23.update($('tsCount23'));pendingCount=null\n      }else if(integrity17==='проверен')pendingCount=null\n    }\n    const snapshot={version:1,book:edition17,dateKey:official.date,inputs:qinput18(),count:$('tsCount23')?.value||pendingCount?.count||'',demo:$('fast18').dataset.example23==='1'}\n    // Save incomplete input as text. It is validated again by the normal calculator.\n    const s=qDirty19()?JSON.stringify(snapshot):''\n    if(raw!==null&&raw!==s)restored=false\n    try{\n       if(s){\n         if(raw!==s||unsafe)sessionStorage.setItem(slot,s)\n         unsafe=sessionStorage.getItem(slot)!==s\n       }else{sessionStorage.removeItem(slot);unsafe=false}\n    }catch{unsafe=!!s}\n    raw=s\n    render()\n }\n function recover(){\n   if(readOnce||!hasHome())return false\n   readOnce=true\n   const o=load()\n   if(!o)return false\n   busy=true\n   try{\n      for(const field of main)$('q18_'+field).value=o.inputs[field]\n      if(o.demo&&o.inputs.code==='8517130000')$('fast18').dataset.example23='1'\n      quickList18('')\n      refreshQuick18()\n      for(const field of fields.slice(4)){\n         const input=$('q18_'+field)\n         if(input)input.value=o.inputs[field]\n      }\n      refreshQuick18()\n      if(o.count&&!$('tsCount23'))pendingCount=o\n      if(o.count&&$('tsCount23')){\n        $('tsCount23').value=o.count\n        Tech23.update($('tsCount23'))\n      }\n      restored=true\n   }finally{busy=false}\n   return true\n }\n const start=()=>{if(!hasHome())return;mode('quick');recover();refreshQuick18()}\n const full=()=>mode('shipment')\n const clear=()=>{\n   if(!hasHome())return\n   restored=false;raw=null;pendingCount=null\n   try{sessionStorage.removeItem(slot);sessionStorage.removeItem(key+'checkQuick27')}catch{}\n   DocReview27.clearQuick?.()\n }\n window.addEventListener('beforeunload',event=>{\n   if(unsafe&&raw&&!trial19){event.preventDefault();event.returnValue=''}\n })\n return {first,start,store,full,clear}",
     " function load(){return ledger99.loadDraft()}\n const first=()=>{try{return !!ledger99.before()&&sessionStorage.getItem(modeKey)==='quick'}catch{return false}}\n const mode=v=>{if(!trial19)try{sessionStorage.setItem(modeKey,v)}catch{}}\n function render(){\n    const node=$('draft29')\n    if(!node||!hasHome())return\n    const dirty=!!qDirty19()\n    node.classList.toggle('warn29',!!unsafe)\n    node.classList.toggle('renew29',restored)\n    node.hidden=!(dirty||unsafe)\n    ledger99.render()\n    node.textContent=unsafe?'Ввод не сохранён. Запишите его до закрытия вкладки.':\n     restored?'Ввод восстановлен. Проверьте дату и подтвердите условия заново.':'Основные поля сохранены в этой вкладке. После обновления подтвердите условия заново.'\n }\n function store(z){\n    if(!hasHome()||busy)return\n    if(pendingCount){\n      const same=main.every(k=>pendingCount.inputs[k]===qread18(k))\n      if(!same)pendingCount=null\n      else if($('tsCount23')){\n        $('tsCount23').value=pendingCount.count\n        Tech23.update($('tsCount23'));pendingCount=null\n      }else if(integrity17==='проверен')pendingCount=null\n    }\n    const snapshot={version:1,book:edition17,dateKey:official.date,inputs:qinput18(),count:$('tsCount23')?.value||pendingCount?.count||'',demo:$('fast18').dataset.example23==='1'}\n    // Save incomplete input as text. It is validated again by the normal calculator.\n    let s=''\n    try{if(qDirty19())s=ledger99.update(z,snapshot)}\n    catch{unsafe=true;raw=JSON.stringify(snapshot);render();return}\n    if(raw!==null&&raw!==s)restored=false\n    try{\n       if(s){\n         if(raw!==s||unsafe)sessionStorage.setItem(slot,s)\n         unsafe=sessionStorage.getItem(slot)!==s\n       }else{if(!ledger99.saveOld())sessionStorage.removeItem(slot);unsafe=false}\n    }catch{unsafe=!!s}\n    raw=s\n    render()\n }\n function apply99(o){\n      ledger99.start(o)\n      for(const field of main)$('q18_'+field).value=o.inputs[field]\n      quickList18('')\n      refreshQuick18()\n      for(const field of fields.slice(4)){\n         const input=$('q18_'+field)\n         if(input)input.value=o.inputs[field]\n      }\n      refreshQuick18()\n      if(o.count&&!$('tsCount23'))pendingCount=o\n      if(o.count&&$('tsCount23')){\n        $('tsCount23').value=o.count\n        Tech23.update($('tsCount23'))\n      }\n      restored=true\n }\n function recover(){\n   if(!hasHome()||readOnce&&$('start19').dataset.draft99==='set')return false\n   readOnce=true\n   $('start19').dataset.draft99='set'\n   const o=load()\n   if(!o)return false\n   busy=true\n   try{apply99(o)}finally{busy=false}\n   return true\n }\n const start=()=>{if(!hasHome())return;mode('quick');recover();refreshQuick18()}\n const full=()=>mode('shipment')\n const clear=()=>{\n   if(!hasHome())return\n   if(!ledger99.protect()){unsafe=true;render();return}\n   ledger99.reset();restored=false;raw=null;pendingCount=null\n   try{sessionStorage.removeItem(slot);sessionStorage.removeItem(key+'checkQuick27')}catch{}\n   DocReview27.clearQuick?.()\n }\n window.addEventListener('beforeunload',event=>{\n   if(unsafe&&raw&&!trial19){event.preventDefault();event.returnValue=''}\n })\n return {first,start,store,full,clear,transfer99:ledger99.transfer,report99:ledger99.report}"),
    ("  if($('start19')){QuickDraft29.store();requestAnimationFrame(quickNav19)}",
     "  if($('start19')){QuickDraft29.store(z);requestAnimationFrame(quickNav19)}"),
    (" const title='Расчёт платежей · '+z.c",
     " QuickDraft29.report99(z,asPrint)\n const title='Расчёт платежей · '+z.c"),
    ("S={...start,date:v.date,custom:fromInvoice?'':num18(v.cv)??'',goods:[p]}",
     "S={...start,date:v.date,custom:fromInvoice?'':num18(v.cv)??'',goods:[p]}\n QuickDraft29.transfer99(S)"),
    (" return {state:'ok',msg:'Арифметика и данные выбранного сценария.",
     " const proof99=Chain99.project(s,z.r)\n if(!proof99.amounts)return {state:'ask',msg:proof99.context.cause+' Итог закрыт. '+proof99.context.next,stop:true}\n return {state:'ok',msg:'Арифметика и данные выбранного сценария."),
    ("'Внешняя сверка неполная'",
     "'Код и документы проверьте отдельно'"),
    ("const none='Для этого расчёта нет полной внешней сверки.'",
     "const none='Для этих условий нет контрольного примера ТКС.'"),
    ("const top='<div class=\"summary19\"><h2>'+pic19(active?",
     "const used99=active?Chain99.project(s,z.r,false).rates.map(a=>a.currency).join(' '):''\n  const top='<div class=\"summary19\" data-applied99=\"'+e8(used99)+'\"><h2>'+pic19(active?"),
    ("function snapshot(r){return {s:copy(S),r:Object.fromEntries",
     "function snapshot(r){Chain99.requireProof(S,r);return {s:copy(S),trace99:Chain99.keep(S,S),r:Object.fromEntries"),
    ("  const t={s:check(v.s),title:String(v.title)}",
     "  const t={s:check(v.s),title:String(v.title)}\n  if(v.trace99){\n   Chain99.check(v.trace99)\n   if(v.trace99.lines.length!==t.s.goods.length)fail('Проверьте строки в варианте поставки.')\n   t.trace99=copy(v.trace99)\n  }"),
    ("function pin(p){if(!result)return msg('Сначала исправьте данные');",
     "function pin(p){if(!result)return msg('Сначала исправьте данные');if(!Chain99.project(S,result).amounts)return msg(safeFail20);"),
    (";plan=snapshot(result)}else list.push(snapshot(result));refresh();",
     ";Chain99.audit(S,S,'plan');plan=snapshot(result)}else{Chain99.audit(S,S,'comparison');list.push(snapshot(result))}refresh();"),
    ("{S=copy(list[i].s);page=0;openTab(0)}",
     "{S=Chain99.scenario(list[i],'variant');page=0;openTab(0)}"),
    ("{S=copy(plan.s);page=0;openTab(0)}",
     "{S=Chain99.scenario(plan,'returnPlan');page=0;openTab(0)}"),
    ("function copyTotals(){if(!result)return;let t=",
     "function copyTotals(){if(!result)return;if(!Chain99.project(S,result).amounts)return msg(safeFail20);Chain99.audit(S,S,'download');let t="),
    ("let sets=isR?sheets(result):kind==='invoice'?",
     "const verify99=isR?Chain99.startSave(S,result):null\n let sets=isR?sheets(result):kind==='invoice'?"),
    (" download(isR?'Импорт '+today()+'.xlsx':kind==='invoice'?'Инвойс.xlsx':'Ставки.xlsx',await book.xlsx.writeBuffer(),",
     " const file99=await book.xlsx.writeBuffer()\n if(verify99){verify99();Chain99.audit(S,S,'excel')}\n download(isR?'Импорт '+today()+'.xlsx':kind==='invoice'?'Инвойс.xlsx':'Ставки.xlsx',file99,"),
    ("   const sets=sheets(r),data=Object.fromEntries(",
     "   if(!Chain99.project(S,result).amounts)return stop(safeFail20)\n   Chain99.audit(S,S,'print')\n   const sets=sheets(r),data=Object.fromEntries("),
    ("function backup(){download('Поставка '",
     "function backup(){Chain99.audit(S,S,'copy');download('Поставка '"),
    (" if(r&&!matchPayments20(r,S)){r=result=null;",
     " if(r&&(!matchPayments20(r,S)||!Chain99.project(S,r,false).amounts)){r=result=null;"),
    (" errors=bad8;result=res8&&!gateQuestions19(S)?res8:null",
     " if(res8&&!gateQuestions19(S)){\n  const view99=Chain99.project(S,res8,false)\n  if(!view99.amounts){bad8=[[1,key8('code'),view99.context.cause+' '+view99.context.next]];res8=null}\n }\n errors=bad8;result=res8&&!gateQuestions19(S)?res8:null"),
    (" return feeHold39(c,dt)||annexIssue13(c,dt,record(c)?.[2])||Price41.warning(c)",
     " return feeHold39(c,dt)||annexIssue13(c,dt,record(c)?.[2])||Price41.warning(c)||noteReason91(Feed27.currentDB(),c)"),
    ("  if(annexIssue13(c,d,x?.notes)||Price41.warning(c,db))return null",
     "  if(annexIssue13(c,d,x?.notes)||Price41.warning(c,db)||noteReason91(db,c))return null"),
    ("  const hold13=feeHold39(c,d.asOf)||annexIssue13(c,d.asOf,d.items[c]?.notes)||Price41.warning(c,d)",
     "  const hold13=feeHold39(c,d.asOf)||annexIssue13(c,d.asOf,d.items[c]?.notes)||Price41.warning(c,d)||noteReason91(d,c)"),
    ("words,spell,control,phrase,reason,linkTo,view,draw,roubles,panel,retry})",
     "words,spell,control,phrase,reason,linkTo,view,draw,roubles,panel,retry,dateOfPanel})"),
    ("  const view99=Chain99.project(S,res8,false)",
     "  const view99=Chain99.project(S,res8,false)\n  if(view99.amounts&&$('stage8'))$('stage8').dataset.valid99='1'"),
    (" const units=[\n  ['Сбор за декларацию','В одной обычной ДТ 100 товаров. Из них 12 попали в перечень электроники. Действует фиксированная ставка 73 860 ₽. Какую сумму включить в платежи?',\n   [['886 320 ₽','12 позиций × 73 860 ₽'],['73 860 ₽','Один сбор за декларацию']],1,\n   'В этом примере сбор начислен один раз. При повторном начислении на каждую из 12 позиций платежи выросли бы на 812 460 ₽.',\n   'В книге 03 сложите доли сбора по всем строкам. Полученное число должно совпасть со сбором в сводке.'],\n  ['Документы и нулевая ставка','В учебном инвойсе четыре строки требуют уточнений. В одной неизвестно происхождение, в другой не указан нужный для расчёта изготовитель. Что делать?',\n   [['Открыть список вопросов','Запросить недостающие данные'],['Оставить нули','Рассчитать оставшиеся строки как готовую партию']],0,\n   'Пустое поле не подтверждает нулевую ставку. Суммы по готовым строкам могут быть существенно ниже итога всей партии.',\n   'Загрузите файл 02. Для этой партии есть девять вопросов. Нажмите «Разобрать по одной» или «Запросить сведения».'],\n  ['Сортировка и копейки','В двух учебных инвойсах U36 те же 100 строк в обратном порядке. В прежней версии платежи отличались на девять копеек. Чего ожидать при распределении «По артикулу»?',\n   [['Двух разных сумм','Остаток получит первая строка'],['Одинаковых сумм','Решает артикул при равных остатках']],1,\n   'В обоих файлах получилось 28 746 588,83 ₽. Если дробные остатки равны, программа учитывает артикул, затем код и другие поля товара.',\n   'В папке «Проверка сортировки» сравните результаты U36 по артикулам. Для старого сохранённого расчёта проверьте настройку распределения.'],",
     " const units=[\n  ['Сбор за декларацию','В сводке один сбор за декларацию. В таблице его распределили между товарами. Как проверить итог?',\n   [['Умножить сбор','На число товаров в перечне'],['Сложить доли','Сравнить сумму со сводкой']],1,\n   'Доли показывают, какая часть одного сбора приходится на каждый товар. Повторное начисление завысит бюджет.',\n   'Сложите доли по всем строкам и сравните результат со сбором в сводке.'],\n  ['Данные о товаре','В строке неизвестно происхождение. По другой позиции нужен изготовитель. Что делать?',\n   [['Проверить строки','Запросить недостающие сведения'],['Оставить нули','Принять частичную сумму за итог']],0,\n   'Пустая ячейка не подтверждает право на нулевую ставку. Без части платежей итог может оказаться заниженным.',\n   'Сверьте страну и изготовителя с документами поставки.'],\n  ['Порядок строк','В двух файлах одни и те же товары. Поменялся лишь порядок строк. Что ожидать при распределении по уникальному артикулу?',\n   [['Разных сумм','Остаток получит первая строка'],['Одинаковых сумм','При равных остатках важен артикул']],1,\n   'Когда остатки равны, программа сравнивает артикулы. Перестановка строк не меняет идентификатор товара.',\n   'Сопоставляйте строки по артикулу и модели. Сохраните ведущие нули.'],"),
    ("Учебные данные. Черновик и результаты испытания с таймером не меняются.",
     "Упражнение не меняет вашу поставку."),
    ("warn.push('Сбор 73 860 ₽ за всю ДТ по перечню радиоэлектроники.')",
     "warn.push('Проверьте сбор за декларацию по перечню радиоэлектроники.')"),
    ("(validFee17(s)?'':'Сверьте актуальный перечень. ')+'Для стандартного ввоза по п. 4 ПП РФ № 1637 код попадает в перечень. Базовый сбор 73 860 ₽ за всю декларацию, даже если в ней есть другие товары.'",
     "'Проверьте код и условия ввоза по перечню на дату ДТ. Основание — п. 4 ПП РФ № 1637.'"),
    ("В файле 01 нужна игла для швейной машины.",
     "В инвойсе нужна игла для швейной машины."),
    (" const rate='Курс ЦБ с '+fmtDate8(eff)",
     " const rate=s?.goods?.length&&Chain99.applied(s)===false?'Без пересчёта валют':'Курс ЦБ с '+fmtDate8(eff)"),
    (" a[0][2].push(['Проверка условий',count?'Требуют уточнения · '+count+' поз.':'Предварительный расчёт по указанным условиям'],['Справочник ЕТТ',official.date],['Курсы',fxLabel8()])",
     " const usage102=Chain99.usage(S),table102=a.find(x=>x[0]==='Курсы')\n if(table102){\n  table102[1].push('Роль валюты')\n  for(const row of table102[2])row.push(usage102(row[0]))\n }\n a[0][2].push(['Проверка условий',count?'Требуют уточнения · '+count+' поз.':'Предварительный расчёт по указанным условиям'],['Справочник ЕТТ',official.date],['Курсы',Chain99.applied(S)===false?'Без пересчёта валют. Курсы на отдельном листе приведены для справки.':fxLabel8()])"),
    ("const note='База '+fmtDate8(official.date)+' · SHA-256 '+edition17.slice(0,12)+'…'",
     "const note='База '+[fmtDate8(official.date),Chain99.release()].filter(Boolean).join(' · ')"),
    ("row('Закупка по курсу оплаты',view(r.buy,true))",
     "row(Contract98.rateLabel(S,'buy'),view(r.buy,true))"),
    ("['Закупка по курсу оплаты',F(r.buy)]",
     "[Contract98.rateLabel(S,'buy'),F(r.buy)]"),
    ("row('Товары по курсу ЦБ',F(r.ref))+row('Перевозка и страхование по ЦБ',F(r.customPre))",
     "row(Contract98.rateLabel(S,'ref'),F(r.ref))+row(Contract98.rateLabel(S,'customPre'),F(r.customPre))"),
    ("'<div id=\"cvHint19\">Сумма в рублях из графы 45 декларации ('+Meaning29.button('ДТ')+').</div></div>'",
     "'<div id=\"cvHint19\">Сумма из графы 45&#160;'+Meaning29.button('ДТ')+'</div></div>'"),
    (" return Object.freeze({main,mainId,current,exact,pinInvoice,awaitingInvoice35,apply,block,verifyBatch,install,seed,listen:fn=>listeners.add(fn),",
     " // Compare only two explicitly dated code lists. The active bundle and all\n // calculation inputs stay untouched. Never expose a reference to either bundle.\n function catalogue109(d){\n  if(!date18(d)||d>today())throw Error('Проверьте дату документа.')\n  const v=exact(null,d)\n  if(v.hold||v.legacyTest||v.runtime&&!v.validated)throw Error('Редакция требует проверки.')\n  const p=deltas[v.id]\n  if(v.id!==mainId&&!p&&!backups.has(v.id))throw Error('Нет выпуска за выбранную дату.')\n  const pack={...(backups.get(v.id)||seed)}\n  if(!backups.has(v.id)){\n   Object.assign(pack,p?.patch||{})\n   for(const key of p?.remove||[])delete pack[key]\n  }\n  if(pack.date!==d||!validBundle18(pack)||!pack.fx8?.[d])throw Error('Состав редакции не подтверждён.')\n  const codes=new Map()\n  for(const g of Object.values(pack.groups))for(const [code,cell]of Object.entries(g.rows)){\n   if(!/^\\d{10}$/.test(code)||codes.has(code)||!Array.isArray(cell))throw Error('Нарушен состав справочника.')\n   codes.set(code,JSON.stringify(cell))\n  }\n  return codes\n }\n function inspect109(d,keys){\n  if(!Array.isArray(keys)||keys.length>1000||keys.some(k=>k!==null&&(typeof k!=='string'||!/^\\d{10}$/.test(k))))\n   throw Error('Проверьте коды товаров.')\n  const index=catalogue109(d)\n  return Object.freeze(keys.map(k=>{\n   if(k===null)return Object.freeze({found:false,held:false})\n   const cell=index.get(k)\n   return Object.freeze({found:!!cell,held:!!(feeHold39(k,d)||annexIssue13(k,d,cell&&JSON.parse(cell)[2]))})\n  }))\n }\n function compare109(a,b){\n  if(!(a<b))throw Error('Первая дата должна быть раньше второй.')\n  const left=catalogue109(a),right=catalogue109(b)\n  const added=[],removed=[],edited=[]\n  for(const [k,v]of left)if(!right.has(k))removed.push(k);else if(right.get(k)!==v)edited.push(k)\n  for(const k of right.keys())if(!left.has(k))added.push(k)\n  return Object.freeze({from:left.size,to:right.size,added:Object.freeze(added.sort()),\n    removed:Object.freeze(removed.sort()),edited:Object.freeze(edited.sort())})\n }\n return Object.freeze({inspect109,compare109,main,mainId,current,exact,pinInvoice,awaitingInvoice35,apply,block,verifyBatch,install,seed,listen:fn=>listeners.add(fn),"),
)

DISPLAY+=(
    ("flag(c.foot?'yes':'wait',c.foot?'Итог совпал':own.changed58?'Итог пересчитан':'Нет итога в файле')",
     "flag(c.foot?'yes':'wait',c.foot?'Сумма инвойса совпадает':own.changed58?'Строки пересчитаны':'В файле нет общей суммы')"),
    ("ent(DayRates34.guard(own.q).replace(/ Итог закрыт[.]$/,'')+whyDate39(own.q.date)+rest)",
     "ent(DayRates34.guard(own.q)+rest)"),
    ("const text='Дата ДТ · '+dateLabel(iso)+' · '+fxDay61(iso)",
     "const text='Дата ДТ · '+dateLabel(iso)+(DayRates34.guard(v.q)?'':' · '+(Chain99.applied(v.q)===false?'Без пересчёта валют':fxDay61(iso)))"),
    ("dateLabel(x.asOf)+time+(expert?' · '+x.id.slice(0,10):'')",
     "dateLabel(x.asOf)+time"),
    ("'Редакция базы на '+dateLabel(target27.asOf)+' · '+target27.id.slice(0,12)+'. Курсы и условия проверьте повторно.'",
     "'Копия открыта с редакцией от '+dateLabel(target27.asOf)+'. Повторно сверьте курсы и условия поставки.'"),
    ("    const row=DayRates34.bank(d)\n    const block=DayRates34.reason(d)",
     "    const row=DayRates34.bank(d)||DayRates34.reference98(d)\n    const block=DayRates34.reason(d)"),
    ("    return (row?'<div class=\"gridRates34\">",
     "    return notice+tiny58(DayRates34.phrase(d))+(row?'<div class=\"gridRates34\">"),
    ("      tiny58(DayRates34.phrase(d))+(d<=today()?'<a class=\"bankLink34\" href=\"'+ent(DayRates34.linkTo(d))+'\" target=\"_blank\" rel=\"noopener noreferrer\" referrerpolicy=\"no-referrer\">Таблица Банка России ↗</a>':'')+notice",
     "      (d<=today()?'<a class=\"bankLink34\" href=\"'+ent(DayRates34.linkTo(d))+'\" target=\"_blank\" rel=\"noopener noreferrer\" referrerpolicy=\"no-referrer\">Таблица Банка России ↗</a>':'')"),
    ("function regionPage(){",
     "// The regional catalogue has a separately dated set of examples. It\n// cannot lend its fixed bank table to a delivery, including a saved one.\nfunction regionalHold98(){\n const hold=DayRates34.block98(st.date)\n if(hold)return hold\n return st.date===stamp?'':'Справочник относится к другой дате. Итог закрыт. Сверьте дату и документы поставки.'\n}\nfunction regionPage(){"),
    (" if(tariffHold13(c,stamp))return need(tariffHold13(c,stamp))",
     " if(tariffHold13(c,stamp))return need(tariffHold13(c,stamp))\n const blocked98=regionalHold98()\n if(blocked98)return need(blocked98)"),
    (" const right=calcOff?inactive:!sampleIsOpen43(o)?samplePanel43(o):",
     " const blocked98=regionalHold98()\n const right=calcOff?inactive:blocked98?alertBox(ent(blocked98),'Проверка даты','warn'):!sampleIsOpen43(o)?samplePanel43(o):"),
    ("  case 'example43':{\n   if(st.tab!=='region')break",
     "  case 'example43':{\n   if(st.tab!=='region')break\n   const gate98=regionalHold98()\n   if(gate98)throw Error(gate98)"),
    ("    if(stage===3&&a.r)meta.history=historyFields53(a.r)",
     "    if(stage===3&&a.r)meta.history=historyFields53(a.r)\n    const source99=selected().q\n    meta.trace99=Chain99.keep(own,source99,!a.r&&DayRates34.status98(source99).confirmed?['input']:[])"),
    ("    if(x.count!==count||!v.eq(x.value))no()\n    return x",
     "    if(x.count!==count||!v.eq(x.value))no()\n    Chain99.check(x.trace99,x.rows.map(v=>Number(v[0])))\n    return x"),
    ("     undoInvoice264=own\n     close58(false);own=revived;stage=1;active=null;warning='';accepted27=true;reset58()",
     "     Chain99.recover(revived,x.trace99,revived.q)\n     undoInvoice264=own\n     close58(false);own=revived;stage=1;active=null;warning='';accepted27=true;reset58()"),
    ("if(!own||ask||loading||warning||!active?.a?.r||stage!==3||!still58()||!matchPayments20(active.a.r,active.q))throw Error('Параметры изменились. Вернитесь к инвойсу и проверьте его заново.')\n    return active",
     "if(!own||ask||loading||warning||!active?.a?.r||stage!==3||!still58()||!matchPayments20(active.a.r,active.q))throw Error('Параметры изменились. Вернитесь к инвойсу и проверьте его заново.')\n    Chain99.requireProof(active.q,active.a.r)\n    return active"),
    ("    if(!own)return\n    const stamp=new Date().toLocaleTimeString('ru-RU',{hour:'2-digit',minute:'2-digit',second:'2-digit'})",
     "    if(!own)return\n    journal99.action(line)\n    const stamp=new Date().toLocaleTimeString('ru-RU',{hour:'2-digit',minute:'2-digit',second:'2-digit'})"),
    ("    autosave58()\n    if(stage===3&&active?.a.r&&!ask&&!warning&&!loading){billActions58();onResult58()}",
     "    journal99.page()\n    autosave58()\n    if(stage===3&&active?.a.r&&!ask&&!warning&&!loading){billActions58();onResult58()}"),
    ("   function doCmd(k,b){\n    if(['marksSearch23'",
     "   function doCmd(k,b){\n    if(k==='origins99')return journal99.open()\n    journal99.command(k,b)\n    if(['marksSearch23'"),
    ("     own=fresh;editStack=[]",
     "     Chain99.link(owner,fresh)\n     own=fresh;editStack=[]"),
    ("     own={...prev.owner,data:copy(own.data),method:own.method,q,a}",
     "     Chain99.link(own,prev.owner)\n     own={...prev.owner,data:copy(own.data),method:own.method,q,a}"),
    ("     if(!canTab58)write58('sessionStorage','draft',null)\n     draftWarn58=canTab58?'':'Черновик остаётся в памяти. Скачайте JSON до закрытия страницы.'",
     "     // A quota error must leave the previous persisted draft intact.\n     draftWarn58=canTab58?'':'Новый ввод остался в памяти. Вкладка может хранить прежнюю копию. Скачайте JSON до закрытия страницы.'"),
    ("Черновик содержит только данные позиций и расходы в этой вкладке.",
     "В этой вкладке хранятся позиции, расходы и история действий."),
    ("     const file=JSON.stringify({format:'Импорт PRO · данные поставки',data:x,sha256},null,1)",
     "     const file=JSON.stringify({format:'Импорт PRO · данные поставки',data:x,sha256})\n     if(new Blob([file]).size>8000000)throw Error('Размер копии превышает ограничение открытия.')"),
    ("   function recheckInvoice272(){",
     "   document.addEventListener('ipro:authority',()=>{\n    if(!own||isRestoring58||loading)return\n    const q=own.q\n    if(Feed27.restriction272())return recheckInvoice272()\n    if((active?.a?.r||own.a?.r)&&DayRates34.block98(q.date,q.pin27)){\n     if(dialog.open)close58(false)\n     active=null;stage=1;own.agreed=false;own.pageOk263=false;own.dateOk264=''\n     own.a=checked(q)\n     if(current==='issues')current='invoice'\n     if(root.open)paint(false)\n    }\n   })\n   function recheckInvoice272(){"),
    ("   function tutorial58(){\n    const n=++filmKey58",
     "   function tutorial58(){\n    // The old video reproduces fixed payments from a particular workbook.\n    // Use a text-only walkthrough on every other or unconfirmed release.\n    if(DayRates34.block98(today())||today()!=='2026-12-21'){\n     modal58('Как проверить поставку','<div class=\"stack58 tour100\">'+\n      '<ol class=\"steps100\"><li><strong>Проверьте инвойс</strong>Сверьте валюту, количество и стоимость каждой позиции с файлом.</li>'+\n      '<li><strong>Уточните данные</strong>Проверьте дату декларации, код и страну происхождения. Если нет документа, оставьте строку на проверке.</li>'+\n      '<li><strong>Добавьте расходы</strong>Отдельно укажите расходы до границы и после неё. Исключите то, что уже вошло в цену.</li>'+\n      '<li><strong>Сверьте результат</strong>Откройте «Почему такая сумма» и проверьте составляющие бюджета. Если итог закрыт, откройте причину перед выгрузкой.</li></ol>'+\n      '<div class=\"row58\">'+b58('backHelp','К помощи','text58')+b58('dismiss','Закрыть инструкцию','primary58')+'</div></div>')\n     return\n    }\n    const n=++filmKey58"),
    ("'Расчёт за минуту','Посмотреть путь от файла до себестоимости'",
     "'Как проверить поставку','От инвойса до результата'"),
    ("video:['Расчёт за минуту','Путь от файла до себестоимости']",
     "video:['Как проверить поставку','Инвойс, расходы и итог']"),
    ("b58('video',ic('play',18)+' Смотреть 1 минуту'",
     "b58('video',ic('play',18)+' Открыть инструкцию'"),
    ("'73 860 ₽ за ДТ'",
     "'Сверьте перечень на дату ДТ'"),
    ("'73 860 ₽ за обычную ДТ по п. 4 ПП № 1637, приложение 1. Проверьте специальные случаи.'",
     "'Сверьте код и условия по п. 4 ПП № 1637, приложение 1 на дату ДТ.'"),
    ("Для радиоэлектроники из перечня действует фиксированный сбор. Сумма указана один раз для обычной декларации. ",
     "Проверьте вид сбора и исключения в постановлении. "),
    ("    function briefState46(){\n     const z=l(),waiting=awaiting46(),late=waiting||notice()||!z\n     const msg=waiting?'Получаем справочники…':!z?'Журнал ещё не загружен':!h().offline&&z.day<msDay()?'За сегодня пока нет отчёта':status()\n     const info=z?'Проверка '+when(z.at)+' МСК':'Уточните состояние публикации на сайте'\n     return {late,msg,info,at:z?z.day+' '+z.at:''}",
     "    function briefState46(){\n     const z=l(),waiting=awaiting46()\n     const d=today(),c=DayRates34.status98({date:d})\n     const late=waiting||notice()||!z||!c.confirmed\n     const msg=waiting?'Проверяем источники…':c.confirmed?'Расчёт на '+dateLabel(d)+' доступен':'Расчёт на '+dateLabel(d)+' закрыт'\n     const info=waiting?'Итог откроется после подтверждения данных.':c.confirmed?\n      'Ставки проверены. Курс ЦБ действует с '+dateLabel(c.bankDay)+'.':c.cause+' '+c.next\n     return {late,msg,info,at:z?z.day+' '+z.at:''}"),
    ("       noteLedger('База для расчёта',dateLabel(official.date)+(expert?' · '+Feed27.version():'')))+\n      noteLedger('Курс ЦБ с',basisLabels46().bank)+",
     "       '<details class=\"detailData58 history100\"><summary>Даты проверки и редакции</summary>'+\n       noteLedger('Дата сверки',z.cloud?.log?.day?dateLabel(z.cloud.log.day):'Не установлена')+\n       noteLedger('Редакция ставок',dateLabel(official.date))+\n       (DayRates34.block98(today())?tiny58('Время сверки не продлевает срок действия редакции. Курс в расчёте не применён.'):\n        noteLedger('Курс ЦБ действует с',basisLabels46().bank))+'</details>')+"),
    ("(back&&!z.fault&&z.storage!=='off'?'':",
     "((back||/^Нового выпуска нет[.]/.test(z.message||''))&&!z.fault&&z.storage!=='off'?'':"),
    ("    modal58('О данных',pageAdvice27()+updatePanel27()+noteLedger('Программа',appName58)+noteLedger('Карточки защитных мер',stamps.cards)+noteLedger('Перечни РФ № 778, 1716-83 и 1444',stamps.national)+noteLedger('Справочные направления',stamps.guide)+noteLedger('Позиции по маркировке',stamps.marks)+noteLedger('Целостность базы',ok?'Сверена':'Нужна проверка')+\n     (old?note58('Сегодня другая дата. Для поставки на другую дату проверьте новую редакцию и курс.','caution'):'')+\n     tiny58('Результат по инвойсу относится к обычному ввозу в Россию. Суммы проверяются арифметически. Льготы, описание товара, происхождение, разрешения и исключения нужно обосновать документами.')+\n     tiny58('В расчёте нового дня заново проверьте контрольные условия. Сверка стоимости, документы и пример в инструкции относятся к редакции от 20.12.2026.')+tiny58('Код в перечне помогает найти условия. Нужен также текст меры. Личные ориентиры цен не являются таможенной статистикой. Для вывоза и других стран откройте «Направления».')+\n     '<details class=\"detailData58\"><summary>Версия и состав базы</summary>'+tiny58('Кодов · '+fmt(tariffCodes58.length,0)+'. Групп · '+Object.keys(chapters58).length+'. Контрольная сумма справочника SHA-256 — '+edition17)+",
     "    modal58('О данных',pageAdvice27()+updatePanel27()+\n     '<details class=\"detailData58\"><summary>Как пользоваться результатом</summary>'+\n     tiny58('Результат по инвойсу относится к обычному ввозу в Россию. Суммы проверяются арифметически. Льготы, описание товара, происхождение, разрешения и исключения нужно обосновать документами.')+\n     tiny58('Проверяйте документы, происхождение и описания для своей поставки. Личные цены служат ориентиром.')+'</details>'+\n     '<details class=\"detailData58\"><summary>Версия и состав базы</summary>'+noteLedger('Программа',appName58)+noteLedger('Карточки защитных мер',stamps.cards)+noteLedger('Перечни РФ № 778, 1716-83 и 1444',stamps.national)+noteLedger('Справочные направления',stamps.guide)+noteLedger('Позиции по маркировке',stamps.marks)+noteLedger('Целостность базы',ok?'Сверена':'Нужна проверка')+\n     tiny58('Кодов · '+fmt(tariffCodes58.length,0)+'. Групп · '+Object.keys(chapters58).length+'. Контрольная сумма справочника SHA-256 — '+edition17)+"),
    ("    document.addEventListener('ipro:roll-day',refreshBrief46)",
     "    document.addEventListener('ipro:roll-day',refreshBrief46)\n    document.addEventListener('ipro:authority',refreshBrief46)"),
    ("    const current=s=>!!s&&s===view&&s.at===Feed27.active()&&s.when===official.date&&!!id('body')&&dialog.open",
     "    // Never let a reference-only comparison authorise a payment or workbook.\n    // Keep the editable filter, code list and unit inputs after a revocation.\n    const archive100=s=>!!(s.archived100||s.historic||DayRates34.block98(s.when))\n    function protect100(){\n     const s=view,root=id('body')\n     if(!s||!dialog.open||!root||!archive100(s))return\n     if(s.computed)return guard(s)\n     s.archived100=true\n     root.classList.add('archive100')\n     const caption=id('base')?.querySelector('[data-caption100]')\n     if(caption)caption.textContent='Архив ЕТТ · '+dateLabel(s.when)\n     const info=id('note100')\n     if(info)info.hidden=false\n     const d=s.probe272\n     if(!d||d.sealed100)return\n     d.sealed100=true\n     if(!d.trial||!document.getElementById('math272Single'))return Measure272.clear(s,true)\n     d.lastInput=null;d.out=[]\n     const body=document.getElementById('math272Body')\n     if(body){\n      const form=body.querySelector('.m-parameters')\n      const note=document.createElement('p')\n      note.setAttribute('role','status')\n      note.textContent=DayRates34.block98(s.when)||'Проверка изменилась. Сверьте дату и источник.'\n      body.replaceChildren(note)\n      if(form){\n       for(const field of form.querySelectorAll('select,button,input'))field.disabled=true\n       body.append(form)\n      }\n      document.getElementById('math272Back')?.focus({preventScroll:true})\n     }\n    }\n    document.addEventListener('ipro:authority',protect100)\n    const current=s=>!!s&&s===view&&s.at===Feed27.active()&&s.when===official.date&&!!id('body')&&dialog.open"),
    ("      (!s.computed||stage===3&&!!active?.a?.r&&s.confirmation===staleKey27()&&(today()===s.when||own?.dateOk264===today())&&!Editions27.block(s.lot.q))))",
     "      (!s.computed||!archive100(s)&&stage===3&&!!active?.a?.r&&s.confirmation===staleKey27()&&(today()===s.when||own?.dateOk264===today())&&!Editions27.block(s.lot.q))))"),
    ("     const s={at:Feed27.active(),when:official.date,confirmation:staleKey27(),db,ev:Feed27.witness(),historic:legacy,lot,stamp:lot?.a?.stamp43,",
     "     const s={at:Feed27.active(),when:official.date,confirmation:staleKey27(),db,ev:Feed27.witness(),historic:legacy,archived100:!!DayRates34.block98(official.date),lot,stamp:lot?.a?.stamp43,"),
    ("     return '<section id=\"v271body\" class=\"'+(s.invoice?'is-lot':'is-all')+'\"><div class=\"v271bar\">'+banner+'<div class=\"v271actions\">'+actions+'</div></div>'+",
     "     return '<section id=\"v271body\" class=\"'+(s.invoice?'is-lot':'is-all')+(archive100(s)?' archive100':'')+'\"><div class=\"v271bar\">'+banner+'<div class=\"v271actions\">'+actions+'</div></div>'+"),
    ("      '<div class=\"v271summary\" id=\"v271base\">'+ic('date',17)+'<span><span class=\"long272\">База на </span><span class=\"short272\">База </span><b>'+dateLabel(s.when)+'</b> · '+ent(Feed27.version())+'</span>'+\n      '<span>'+(byEdition?'Сверка PDF<span class=\"long272\"> ЕЭК</span> ':'<span class=\"long272\">Исходные </span>Файлы ЕЭК ')+dateLabel(s.ev.date)+'</span>'+papers.button(s)+'</div>'+papers.panel(s)+",
     "      '<div class=\"v271summary\" id=\"v271base\">'+ic('date',17)+'<strong data-caption100>'+(archive100(s)?'Архив ЕТТ · ':'Ставки на ')+dateLabel(s.when)+'</strong>'+\n      '<details class=\"v100doc\"><summary>Файлы ЕЭК</summary><p>'+(byEdition?'Сравнение с PDF от ':'Исходный файл от ')+dateLabel(s.ev.date)+'. Дата файла не подтверждает ставку на дату ДТ.</p></details>'+papers.button(s)+'</div>'+papers.panel(s)+\n      '<p id=\"v271note100\" class=\"note100\" role=\"status\"'+(archive100(s)?'':' hidden')+'>Ставки приведены для сверки. Для расчёта проверьте редакцию на дату ДТ.</p>'+"),
    ("     const ready=s=>!s.historic&&s.at===Feed27.base&&s.when===Feed27.initial().asOf",
     "     const ready=s=>!s.historic&&s.at===Feed27.base&&s.when===Feed27.initial().asOf&&!archive100(s)"),
    ("     const one=(s,r)=>ready(s)&&r.t.x?cmd('example',bull+' Проверить формулу','text58 m272-one','data-n=\"'+ent(r.n)+'\"'):''",
     "     const one=(s,r)=>ready(s)&&r.t.x&&!tariffHold13(r.k,s.when)?cmd('example',bull+' Проверить формулу','text58 m272-one','data-n=\"'+ent(r.n)+'\"'):''"),
    ("      check(ready(s),'edition')",
     "      check(ready(s),'edition')\n      check(!tariffHold13(k,s.when),'different')"),
    ("      if(key==='back')return clear(s,true)",
     "      if(key==='back')return clear(s,true)\n      if(!ready(s))return protect100()"),
    ("      if(!now(d)||!guard(d.s)||!d.trial)return",
     "      if(!now(d)||!ready(d.s)||!guard(d.s)||!d.trial)return"),
    ("    function exportNow(s,sample,full=false){",
     "    function exportNow(s,sample,full=false){\n     if(!sample&&archive100(s))return notice(s,'Нет подтверждения на дату ДТ. Сверьте редакцию перед выгрузкой.')"),
    ("      if(!isLive())return\n      dl((sample?'Шаблон сверки ставок':full?'Вся сверка':s.invoice?'Сверка поставки':'Сверка с ЕТТ')+' · '+list.length+' · '+s.when+'.xlsx',bytes,excelMime)",
     "      if(!isLive()||!sample&&archive100(s))return\n      dl((sample?'Шаблон сверки ставок':full?'Вся сверка':s.invoice?'Сверка поставки':'Сверка с ЕТТ')+' · '+list.length+' · '+s.when+'.xlsx',bytes,excelMime)"),
    ("function nationInfo(m,flow,c){",
     "function nationInfo(m,flow,c){\n if(regionalHold98())return tip('Сверьте условия в официальных источниках по стране ввоза.')+refsPanel48(m,flow)"),
    ("editionBox272()+'</div>'",
     "'<details class=\"detailData58 stock101\" id=\"stock101\"><summary>Другие редакции</summary>'+\n      tiny58('Здесь можно открыть архив. Для расчёта нужна редакция, подтверждённая на дату ДТ.')+\n      editionBox272()+'</details></div>'"),
    ("    q.value=m.head;refreshEdition272('select')",
     "    q.closest('details').open=true\n    q.value=m.head;refreshEdition272('select')"),
    ("Выберите другую дату для пересчёта. Если даты совпадают, сверьте номер редакции.",
     "Выберите дату в списке. Выпуски за один день различаются номером."),
    ("b('showIssuer','Орган и дата выдачи','secondary58')",
     "b('showIssuer','Открыть реквизиты','secondary58')"),
    ("      action('expand','Свернуть ↑','text58',key)+action('top','К поиску','text58')+'</div><p id=\"v271watchMessage\" role=\"status\"></p>'",
     "      action('expand','Свернуть ↑','text58',key)+'</div><p id=\"v271watchMessage\" role=\"status\"></p>'"),
    ("     return '<div class=\"v271end\">'+(valid(r.k)?action('calculate','Рассчитать товар '+ic('arrow',17),'primary58',key)+",
     "     return '<div class=\"v271end\">'+(valid(r.k)?action('calculate',(archive100(s)||DayRates34.code98(r.k,s.when)?'Открыть форму ':'Рассчитать товар ')+ic('arrow',17),'primary58',key)+"),
    ("     const title=(x.offline?'Сохранённая сверка':'Файлы ЕЭК')+' · '+dateLabel(x.day)",
     "     const title=x.offline?'Сохранённая сверка файлов':'Сверка файлов группы'"),
    ("     return '<details class=\"v271fold\" id=\"r272files\"><summary>'+ent(title)+'</summary><p>'+ent(msg)+' Совпадение файлов не подтверждает право на ставку. Расчётная редакция от '+dateLabel(s.when)+'.</p><ul>'+",
     "     return '<details class=\"v271fold\" id=\"r272files\"><summary>'+ent(title)+'</summary><p>'+'Проверка от '+dateLabel(x.day)+'. '+ent(msg)+' Совпадение файлов не подтверждает право на ставку. Расчётная редакция от '+dateLabel(s.when)+'.</p><ul>'+"),
    ("'. Версия базы · '+ent(s.at.slice(0,12))+'. Если просмотрщик",
     "'. Если просмотрщик"),
    ("'<code>'+ent(t.doc?.sha256?'SHA-256 · '+t.doc.sha256:'Контрольная сумма недоступна')+'</code></details>'",
     "'<details><summary>Сведения для проверки файла</summary><p>Редакция '+ent(s.at.slice(0,12))+'</p><code>'+ent(t.doc?.sha256?'SHA-256 · '+t.doc.sha256:'Контрольная сумма недоступна')+'</code></details></details>'"),
    ("     const t=r.t\n     const method={percent:'Таможенная стоимость × процент.',zero:'В базовой колонке указано 0%. Проверьте условия и дополнительные платежи.',specific:'Количество в единицах тарифа × сумма за единицу × курс.',",
     "     const t=r.t\n     const why=DayRates34.code98(r.k,s.when)||(!r.dateRate?'notes':'')\n     const hold=why&&Contract98.reason(why,s.when)\n     const method={percent:'Таможенная стоимость × процент.',zero:'В базовой колонке указано 0%. Проверьте условия и дополнительные платежи.',specific:'Количество в единицах тарифа × сумма за единицу × курс.',"),
    ("      '<div class=\"v271metrics\">'+rateLine('База программы',t.raw)+rateLine('Базовая колонка PDF',t.proof?.[1])+rateLine('ЕТТ на '+dateLabel(s.when),r.dateRate)+(r.g&&s.computed?rateLine('В расчёте до льгот',r.calc):'')+'</div>'+",
     "      (hold?'<div class=\"v271warn reason101\"><strong>Итог по коду закрыт</strong><p>'+ent(hold.cause+' '+hold.next)+'</p>'+aTag(hold.href,hold.label)+'</div>':'')+\n      (hold?'<details class=\"v271fold\"><summary>Базовые ставки для сверки</summary>':'')+\n      '<div class=\"v271metrics\">'+rateLine('База программы',t.raw)+rateLine('Базовая колонка PDF',t.proof?.[1])+(hold?'':rateLine('ЕТТ на '+dateLabel(s.when),r.dateRate))+(r.g&&s.computed?rateLine('В расчёте до льгот',r.calc):'')+'</div>'+"),
    ("      basisHint(s,r)+'<p>'+ent(hint)+(context?' Условие в расчёте · '+ent(context)+'.':'')+'</p>'+",
     "      (hold?'</details>':'')+\n      basisHint(s,r)+(hold?'':'<p>'+ent(hint)+(context?' Условие в расчёте · '+ent(context)+'.':'')+'</p>')+"),
    ("        '<span class=\"v271muted\">Сверены код, страница, базовая ставка и ссылки на примечания</span></div>':",
     "        (hold?'':'<span class=\"v271muted\">Код, страница, базовая ставка и ссылки на примечания совпали с PDF</span>')+'</div>':"),
    ("        '<p class=\"v271warn\">Нет подтверждения этой строки по второму чтению PDF. '+(t.ref?aTag(t.ref,'Открыть файл редакции'):'Проверьте редакцию и код.')+'</p>')+\n      (!r.dateRate?'<p class=\"v271warn\">Нет подтверждённого периода ставки на выбранную дату. Проверьте условия вручную.</p>':'')",
     "        '<p class=\"v271warn\">Нет подтверждения этой строки по второму чтению PDF. '+(t.ref?aTag(t.ref,'Открыть файл редакции'):'Проверьте редакцию и код.')+'</p>')"),
    ("   const rates=[['Валюта','Курс для ДТ','Оплата вручную','Покупка вручную','Дата для ДТ','Курс оплаты в расчёте','Курс покупки в расчёте','Как выбран курс оплаты','Использование','Курс ЦБ с'],\n   ...Object.keys(S.rates).filter(k=>S.rates[k].cb!==''||S.goods.some(x=>x.cur===k)).map(k=>{\n    const a=S.rates[k],trade=S.goods.some(x=>x.cur===k),freight=S.fc===k&&Number(S.freight)>0&&S.include==='Добавить'\n    const selected=a.pay||a.buy||a.cb,purchase=a.buy||a.cb\n    return [k,...['cb','pay','buy'].map(v=>a[v]??''),dateLabel(S.date),selected||'',purchase||'',selected?(a.pay?'Ручной курс оплаты':a.buy?'По курсу покупки':'По курсу для ДТ'):'Курс не выбран',trade&&freight?'Товары и доставка':trade?'Товары':freight?'Доставка':'Справочно',bankDate45(S,k,dateLabel)]",
     "   const usage102=Chain99.usage(S)\n   const rates=[['Валюта','Курс для ДТ','Оплата вручную','Покупка вручную','Дата для ДТ','Курс оплаты в расчёте','Курс покупки в расчёте','Как выбран курс оплаты','Использование','Курс ЦБ с'],\n   ...Object.keys(S.rates).filter(k=>S.rates[k].cb!==''||S.goods.some(x=>x.cur===k)).map(k=>{\n    const a=S.rates[k],trade=S.goods.some(x=>x.cur===k),freight=S.fc===k&&Number(S.freight)>0&&S.include==='Добавить'\n    const selected=trade||freight?a.pay||a.buy||a.cb:null,purchase=trade||freight?a.buy||a.cb:null\n    return [k,...['cb','pay','buy'].map(v=>a[v]??''),dateLabel(S.date),selected||'',purchase||'',selected?(a.pay?'Ручной курс оплаты':a.buy?'По курсу покупки':'По курсу для ДТ'):trade||freight?'Курс не выбран':'Не используется',usage102(k),bankDate45(S,k,dateLabel)]"),
    ("<span>База '+dateLabel(official.date)+' · '+Feed27.version()+'</span></div>'",
     "<span>База '+[dateLabel(official.date),Chain99.release()].filter(Boolean).join(' · ')+'</span></div>'"),
    ("'<span>Расчёты на '+dateLabel(official.date)+' · '+Feed27.version()+'</span></div>'",
     "'<span data-edition98=\"'+ent(Feed27.active())+'\">Редакция базы от '+[dateLabel(official.date),Chain99.release()].filter(Boolean).join(' · ')+'</span></div>'"),
    ("    doc.setCreator(appName58);doc.setProducer(appName58);doc.setLanguage('ru-RU')",
     "    doc.setCreator(appName58);doc.setProducer(appName58);doc.setLanguage('ru-RU')\n    doc.setSubject('Импорт PRO · редакция '+Feed27.active())"),
    ("     put(Feed27.version(),R,819,8.5,false,gray,true,68)",
     "     if(Chain99.release())put(Chain99.release(),R,819,8.5,false,gray,true,68)"),
    ("    put('SHA-256 редакции · '+Feed27.active(),L,775,7.8,false,gray,false,R-L)\n    if(brief)return await doc.save({useObjectStreams:false,objectsPerTick:50})",
     "    if(brief)return await doc.save({useObjectStreams:false,objectsPerTick:50})"),
    ("    page('Стоимость поставки',[a.n+' поз.',q.term,q.mode,'Для ДТ '+dateLabel(q.date),header61()].filter(Boolean).join('   /   '))",
     "    page('Стоимость поставки',[a.n+' поз.',q.term,q.mode,header61()].filter(Boolean).join('   /   '))"),
    ("     put(stamp45.text,L,819,8.8,false,gray,false,R-L-74)",
     "     put(demo&&q.date===today()?stamp45.disclaimer:stamp45.text,L,819,8.8,false,gray,false,R-L-74)"),
    ("     else if(z.status!=='published'&&z.status!=='unchanged')note='Ставки для расчёта остаются на '+dateLabel(official.date)+'. Справочники обновляются отдельно.'",
     "     else if(z.status!=='published'&&z.status!=='unchanged')note='Справочные сведения не подтверждают ставку для расчёта.'"),
    ("if(r.type==='number')return 'Номер совпал. Откройте запись и сверьте товары.'",
     "if(r.type==='number')return 'Срок и перечень товаров — в карточке знака.'"),
    ("return '<div class=\"ipDate23\"><b>'+ent(dated)+'</b>'+(t?'<span>'+ent(t)+'</span>':'')+'</div>'",
     "return '<div class=\"ipDate23\"'+(!t&&info.status==='observed'?' data-observed104':'')+'><b>'+ent(dated)+'</b>'+(t?'<span>'+ent(t)+'</span>':'')+'</div>'"),
    ("noteLedger(own?.demo||own?.learn58?'Учебный пример':'Дата ДТ в поставке',dateLabel(d))",
     "noteLedger(own?.demo||own?.learn58?'Дата примера':'Дата ДТ в поставке',dateLabel(d))"),
)
