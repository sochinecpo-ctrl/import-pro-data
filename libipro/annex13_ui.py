"""Exact, reversible insertions in the two verified scripts. No rate edits."""
from . import annex13 as law, fee_scope as fee
from .core import raw
from .price_terms import JS as PRICE_JS

# Feed27 uses the as-received value for evidence verification only. All
# customer-facing lookups, overrides, previews and calculations use the gate.
CONTENT = raw(dict(keys=sorted(law.REMOVED), day=law.EFFECTIVE, key=law.CELLULOSE,
                   message=law.WARNING, review=law.REVIEW, ink=law.INK,
                   inkDate=law.INK_DATE, change=law.CHANGE)).decode()
CABLE = raw(dict(old=fee.OLD, new=list(fee.NEW), since=fee.SINCE, oldText=fee.RETIRED,
                 early=fee.EARLY, pending=fee.PENDING, decision=fee.ettcheck.CARD,
                 source=fee.LIST_PAGE)).decode()
JS = PRICE_JS+"""
const scope39=Object.freeze("""+CABLE+""")
Object.freeze(scope39.new)
function feeHold39(c,d){
 if(c!==scope39.old&&!scope39.new.includes(c))return ''
 const before=typeof d==='string'&&date18(d)&&d<scope39.since
 if(c===scope39.old)return before?'':scope39.oldText
 return before?scope39.early:scope39.pending
}
const proof13=Object.freeze({
 brief:'Пошлина требует сверки',
 letter:'Письмо ФТС России от 05.06.2026 № 05-19/34544',
 details:'Итог закрыт. В таблице ЕЭК указаны 5% и примечание 108С. С 08.03.2026 решение № 13 исключило ссылку на это примечание.',
 app:'https://docs.eaeunion.org/upload/iblock/239/bibsq83msnz2upyzhjcfgifcphya6uz8/Reshenie-Soveta-_-13-ot-30-yanvarya-2026-g.pdf#page=9',
 tariff:'https://eec.eaeunion.org/comission/department/catr/ett/ru.2022/ru.39_2022_08.03.2026.pdf#page=16',
 law:'https://docs.eaeunion.org/documents/461/10520/',
 flag:'С 08.03.2026 ссылка на примечание 108С исключена. Итог закрыт.',
 limits:'У четырёх позиций срок по 31.12.2026 включительно. Для следующей даты сверьте условия заново.',
 caption:'Приложение № 4 · стр. 9',group:'Группа 39 · стр. 16', number:'Решение № 13'
})
const annexIssue13=(()=>{
 const a="""+CONTENT+"""
 const removed=new Set(a.keys)
 return (c,day,notes)=>{
  if(!removed.has(c))c=cleanTN40(c)
  if(!removed.has(c))return ''
  if(typeof day!=='string'||!date18(day))day=''
  if(c===a.ink&&(!day||day>=a.inkDate))return a.change
  if(day&&day<a.day)return ''
  if(c===a.key)return a.message
  return notes?.length?a.review:''
 }
})()
function tariffHold13(c,dt){
 if(typeof c!=='string'||c.length!==10)c=cleanTN40(c)
 return feeHold39(c,dt)||annexIssue13(c,dt,record(c)?.[2])||Price41.warning(c)
}
"""
CORE = (
 ("const Editions27=(()=>{", JS+"const Editions27=(()=>{"),
 ("const at=findRate(z,code,z.asOf),read=p.onDate[code]",
  "const at=observedEntry13(z,code,z.asOf),read=p.onDate[code]"),
 (" function findRate(db,c,d){",
  """ function findRate(db,c,d){
  const x=db?.items?.[c]
  if(annexIssue13(c,d,x?.notes)||Price41.warning(c,db))return null
  return observedEntry13(db,c,d)
 }
 function observedEntry13(db,c,d){"""),
 (" function problemByCode(d,c,origin){",
  """ function problemByCode(d,c,origin){
  const hold13=feeHold39(c,d.asOf)||annexIssue13(c,d.asOf,d.items[c]?.notes)||Price41.warning(c,d)
  if(hold13)return hold13"""),
 ("function sourceIssue8(p,s){", """function sourceIssue8(p,s){
 const hold13=tariffHold13(p?.code,s?.date)
 if(hold13)return hold13"""),
 ("function tariff(p,s=S){", """function tariff(p,s=S){
 if(tariffHold13(p?.code,s?.date))return ''"""),
 ("function validate(s){", """function validate(s){
 const held13=[]
 s?.goods?.forEach((p,i)=>{
  const why=tariffHold13(p?.code,s.date)
  if(why)held13.push([1,'goods.'+i+'.code','№ '+(i+1)+' · '+why])
 })
 if(held13.length)return held13"""),
 ("function compute22(s,shock,mode){", """function compute22(s,shock,mode){
 for(const position of s.goods){
  const hold13=tariffHold13(position.code,s.date)
  if(hold13)throw new Error(hold13)
 }"""),
 ("if(!validBundle18()||integrity17==='искажён')return stop(badData18,true)",
  """if(!validBundle18()||integrity17==='искажён')return stop(badData18,true)
 const hold13=tariffHold13(c,v.date)
 if(hold13){z.held13=true;z.title=record(c)?shortName8(c):'';return stop(hold13,false)}"""),
 (" $('moveWhy29').hidden=!moving29||!!trial19", """ $('moveWhy29').hidden=!moving29||!!trial19||!!z.held13
 $('transfer19').hidden=!!z.held13||!!trial19"""),
 (" let title=active?'Арифметика проверена':amber?'Нужна проверка':'Недостаточно данных'",
  " let title=z.held13?'Итог закрыт':active?'Арифметика проверена':amber?'Нужна проверка':'Недостаточно данных'"),
 ("  let unfinished=z.unconfirmed?.filter(t=>t!==msg)||[]",
  """  if(z.held13)return top+'<p class="reason19">'+e8(z.info)+'</p>'+(z.c==='3912398500'?'<small>'+e8(proof13.letter)+'</small>':'')+'</div>'
  let unfinished=z.unconfirmed?.filter(t=>t!==msg)||[]""")
)
DISPLAY = (
 ("function ett(c,nation=st.market){", """function ett(c,nation=st.market){
 if(tariffHold13(c,stamp))return ''"""),
 (" const z=[],t=D.rates[c],base=ett(c,m),notes=record(c)?.[3]||[]",
  """ const unverified13=flow!=='out'&&tariffHold13(c,stamp)
 if(unverified13)return [{name:'Общая ставка ЕТТ',raw:'',text:'Нужна сверка',ref:urlFor(c),note:unverified13,manual:true,f:null}]
 const z=[],t=D.rates[c],base=ett(c,m),notes=record(c)?.[3]||[]"""),
 (" const need=msg=>({ready:false,msg}),amt=v=>decimal(v,2,true)",
  """ const need=msg=>({ready:false,msg}),amt=v=>decimal(v,2,true)
 if(tariffHold13(c,stamp))return need(tariffHold13(c,stamp))
 if(!sampleIsOpen43(opt)||model!==st.calc||c!==st.code||m!==st.market||flow!==st.flow||cross!==st.cross||
    sampleId43(scenarioOption())!==model.example43)return need('Расчёт на выбранную дату не подтверждён. Доступен только архивный пример.')
 const limit41=needsBorder17({code:c})
 if(limit41)return need('Сначала сверьте цену для кода по документам. '+borderLabel17(limit41)+'. Сумма не показана.')"""),
 ("    const r=Feed27.findRate(d,c,dt),high=candidates6(p),same=matchingHigh8(p)",
  """    const disputed13=feeHold39(c,dt)||annexIssue13(c,dt,found.notes)||Price41.warning(c,d)
    if(disputed13)return fail58(disputed13,'dayCode27')
    const r=Feed27.findRate(d,c,dt),high=candidates6(p),same=matchingHigh8(p)""")
)

CORE += (
 ("function issues9(p,s=S){", """function issues9(p,s=S){
 const hold13=tariffHold13(p.code,s.date)
 if(hold13)return [['annex13',hold13]]"""),
)
DISPLAY += (
 ("const qname58=k=>({code:", "const qname58=k=>({annex13:'Итог закрыт до сверки тарифа',code:"),
 ("const qreason58=k=>({code:", "const qreason58=k=>({annex13:'Ручной ввод ставки не снимет блокировку.',code:"),
 ("const place=g?(e.k==='basis'?", """const place=e.k==='borderMass17'||e.k==='borderEUR17'?borderHint39(p):e.k==='annex13'?(Price41.warning(p.code)?'Ценовой порог и единицу в строке ЕТТ.':feeHold39(p.code,own.q.date)?'Решение ЕЭК № 150 и перечень к постановлению № 1637.':p.code==='3215110000'?'Решение ЕЭК № 43 и описание краски.':'Решение ЕЭК № 13, приложение № 4 и таблицу группы '+p.code.slice(0,2)+'.'):g?(e.k==='basis'?"""),
 ("const fallback=note58('Нужны дополнительные условия.",
  """const fallback=e.k==='annex13'?(Price41.warning(p.code)?link(urlFor(p.code),'Сверить по ЕТТ'):feeHold39(p.code,own.q.date)?link(scope39.decision,'Решение № 150')+link(scope39.source,'Сбор за декларацию'):p.code==='3215110000'?link('https://docs.eaeunion.org/documents/463/10608/','Решение № 43'):link(proof13.law,proof13.number)+(p.code==='3912398500'?link(proof13.app,proof13.caption)+link(proof13.tariff,proof13.group)+tiny58(proof13.letter):'')):note58('Нужны дополнительные условия."""),
 ("     if(shell)shell.outerHTML=",
  """     const blocked13=a.lines.filter(g=>tariffHold13(g.p.code,own.q.date))
     if(shell&&blocked13.length){
      const g=blocked13[0],extra13=blocked13.length>1?' · ещё '+(blocked13.length-1):''
      shell.outerHTML='<div class="callout58" role="status" data-hold13><div><b>Итог закрыт · позиция '+g.pos+extra13+'</b><p>'+ent(tariffHold13(g.p.code,own.q.date).replace(/ Итог закрыт[.]$/,''))+'</p></div>'+b58('toIssue','Почему расчёт закрыт','secondary58','data-line="'+g.pos+'"')+'</div>'
      const title=root.querySelector('.f-titleline'),card=root.querySelector('[data-hold13]')
      if(title&&card){
       const clocks=root.querySelector('#dates61'),stop=DayRates34.guard(own.q)
       if(stop&&clocks){
        card.dataset.dayHold35='both'
        const note=document.createElement('p')
        note.textContent=stop.replace(/ Итог закрыт[.]$/,'')
        card.firstElementChild.append(note)
        const edit=clocks.querySelector('button[data-f53="chooseDay35"]')
        if(edit){edit.className='secondary58';card.append(edit)}
        title.after(card,clocks)
       }else title.after(card)
      }
     }else if(shell)shell.outerHTML="""),
)

# Users can reopen their original inputs. Never display old calculated values
# for the affected rows, or carry them over into comparisons or exports.
CORE += (
 ("function snapshot(r){", """function oldBlocked13(v){
 if(!v)return false
 const s=v.s
 if(v.calculationUnavailable||!s?.goods?.length||DayRates34.guard(s)||Editions27.block(s))return true
 return s.goods.some(p=>{
  try{return !p||!!tariffHold13(p.code,s.date)||!!required39(p,s,parseDutyText(tariff(p,s)))}catch{return true}
 })
}
function inputCopy13(){
 const state13=state()
 const safe=v=>oldBlocked13(v)?{...v,r:{},calculationUnavailable:true}:v
 return {...state13,plan:safe(state13.plan),list:state13.list.map(safe)}
}
function snapshot(r){"""),
 ("variance=r=>Object.entries(all).map", "variance=r=>oldBlocked13(plan)?[]:Object.entries(all).map"),
 ("scenarioRows=r=>[...list,snapshot(r)].map(", "scenarioRows=r=>[...list,snapshot(r)].filter(v=>!oldBlocked13(v)).map("),
 (" actual:()=>plan?panel(E(plan.title),", " actual:()=>oldBlocked13(plan)?note('Сверьте дату, ставки и количество в плане. Сравнение закрыто.'):plan?panel(E(plan.title),"),
 ("+table(scenarioHeads,scenarioRows(r).map(",
  "+(list.some(oldBlocked13)?note('Варианты с неподтверждённой датой, ставкой или количеством скрыты. Исходные данные можно открыть для проверки.'):'')+table(scenarioHeads,scenarioRows(r).map("),
 ("if(plan)a.push(['План и факт',","if(plan&&!oldBlocked13(plan))a.push(['План и факт',"),
 ("JSON.stringify(state()),'application/json'", "JSON.stringify(inputCopy13()),'application/json'"),
 ("const snap=v=>({s:check(v.s),title:String(v.title),r:Object.fromEntries(Object.keys(all).map(k=>[k,Number(v.r[k])]))});",
  """const snap=v=>{
  const t={s:check(v.s),title:String(v.title)}
  if(v.calculationUnavailable||oldBlocked13(t))return {...t,r:{},calculationUnavailable:true}
  return {...t,r:Object.fromEntries(Object.keys(all).map(k=>[k,Number(v.r[k])]))}
 };""")
)
DISPLAY += (
 ("   function recorded58(q,full=false){", """   // A balanced total can still belong to a different tariff or exchange rate.
   // Rebuild from primitive invoice fields. Never import a rate, exemption or
   // calculated amount from the saved totals into the fresh computation.
   const verifiedBills53=new WeakMap()
   function historyFields53(r){
    return {tax:r.tax,cash:r.cash,net:r.net,vat:r.vat,pre:r.pre,post:r.post,fee:r.fee,
     duty:r.duty,goods:r.buy,extra:r.guard,exc:r.exc,recycle:r.recycle??0,bank:r.bank??0,fin:r.fin??0}
   }
   function historyMatches53(saved,r){
    if(!saved||!r)return false
    return Object.entries(historyFields53(r)).every(([k,v])=>Number.isFinite(v)&&saved[k]===v)
   }
   function repeatBill53(x){
    const reason='Сохранённые суммы не подтверждены. Откройте исходные данные и выполните расчёт заново.'
    try{
     // Do not cache a verdict across changes to a document or a browser task.
     const cached=verifiedBills53.get(x)
     const fingerprint=JSON.stringify(x)
     if(cached===fingerprint)return ''
     const items=x.rows.map(row=>({p:Object.assign(item(),Object.fromEntries(fields58.map((k,i)=>[k,row[i]])))}))
     const q=prepared(items,x.base)
     for(const k of keepKey58)q[k]=x.data[k]
     for(const k of flags){
      const str=x.method==='add'?x.data[k].trim():''
      const value=str===''?0:num18(str,2,true)
      if(!Number.isFinite(value)||value<0)return reason
      q[k]=value
     }
     if(x.demo&&q.term===sample.term)q.place=sample.place
     if(!historyMatches53(x.history,checked(q).r))return reason
     verifiedBills53.set(x,fingerprint)
     queueMicrotask(()=>verifiedBills53.delete(x))
     return ''
    }catch{return reason}
   }
   // Receipts can finish after navigation. Repaint only previously bound
   // numeric areas. A late response must never replace an input or a draft.
   const panels53=new WeakMap()
   let amountId53=0
   function savedMarkup53(x){
    const hold=pastHold13(x)
    if(!hold)return '<small>Себестоимость</small><b>'+ent(money(x.history.net))+'</b>'
    return '<small>'+(Feed27.live.loading?'Сверяем данные':'Нужна сверка')+'</small><b>Итог закрыт</b>'
   }
   function savedAmount53(x){
    const id='pastMoney53-'+(++amountId53)
    queueMicrotask(()=>{
     const amount=document.getElementById(id)
     if(!amount)return
     panels53.set(amount,()=>{
      const html=savedMarkup53(x)
      if(amount.innerHTML!==html)amount.innerHTML=html
     })
    })
    return '<span class="savedMoney58" id="'+id+'">'+savedMarkup53(x)+'</span>'
   }
   function keepDialog53(refresh){
    const node=$d('caption')
    if(dialog.open&&node)panels53.set(node,refresh)
   }
   function refreshHistory53(){
    for(const area of document.querySelectorAll('[id^="pastMoney53-"],#caption58')){
     const update=panels53.get(area)
     if(update)update()
    }
   }
   function moneyOrNote53(x){
    const why=pastHold13(x)
    return why?note58(ent(why),'caution'):amountLedger('Себестоимость',x.history.net)
   }
   function watchOne53(x,prior){
    keepDialog53(()=>{
     if(pastHold13(x)!==prior)detailSet58(x)
    })
   }
   Feed27.on(()=>queueMicrotask(refreshHistory53))
   document.addEventListener('ipro:edition',()=>queueMicrotask(refreshHistory53))
   document.addEventListener('ipro:roll-day',()=>queueMicrotask(refreshHistory53))
   window.addEventListener('pageshow',()=>queueMicrotask(refreshHistory53))
   function pastHold13(x){
    if(!x?.rows)return ''
    const i=fields58.indexOf('code')
    for(const row of x.rows){
     const warning=tariffHold13(cleanTN40(String(row[i]??'')),x.base)
     if(warning)return warning
    }
    if(!date18(x.base)||x.base>today()||x.awaitingDate35||x.asOf27!==x.base||
       !Editions27.versions().some(e=>e.id===x.edition27&&e.asOf===x.base&&!e.hold))
     return 'Дата ДТ или редакция сохранённого расчёта не подтверждена. Суммы скрыты. Откройте исходные данные.'
    if(x.base===today()&&(DayRates34.reason(x.base)||Editions27.block({date:x.base,pin27:x.edition27})))
     return 'Расчёт на сегодня требует повторной проверки. Откройте сохранённые данные.'
    if(x.history){
     if(Feed27.live.loading)return 'Сверяем базу. Суммы появятся после проверки.'
     if(x.edition27!==edition17||x.base!==official.date)return 'Откройте редакцию на дату ДТ и сверьте расчёт.'
     const s={date:x.base,allocation:x.data?.allocation,pin27:x.edition27}
     try{
      for(const row of x.rows){
       const p=Object.assign(item(),Object.fromEntries(fields58.map((k,i)=>[k,row[i]])))
       const reason=required39(p,s,parseDutyText(tariff(p,s)))
       if(reason)return reason+' Сверьте исходные данные.'
      }
     }catch{return 'Сверьте количество и единицы измерения в сохранённом инвойсе.'}
     return repeatBill53(x)
    }
    return ''
   }
   function recorded58(q,full=false){"""),
 ("<span class=\"savedMoney58\"><small>Себестоимость</small><b>'+ent(money(q.history.net))+'</b></span>'",
  "'+savedAmount53(q)"),
 ("amountLedger('Себестоимость',curr.history.net)",
  "'<div id=\"savedSum53\">'+moneyOrNote53(curr)+'</div>'"),
 ("    $d('sTitle').select()",
  "    $d('sTitle').select()\n    keepDialog53(()=>{const el=document.getElementById('savedSum53');if(el)el.innerHTML=moneyOrNote53(curr)})"),
 ("   }\n   function signed58(v)",
  "    watchOne53(x,'')\n   }\n   function signed58(v)"),
 ("    $d('compareA').onchange=refresh;$d('compareB').onchange=refresh",
  "    $d('compareA').onchange=refresh;$d('compareB').onchange=refresh\n    keepDialog53(()=>{\n     all.forEach((x,i)=>{\n      const text=variantLabel76(x,i)\n      for(const k of ['compareA','compareB']){\n       const option=$d(k)?.options[i]\n       if(option&&option.textContent!==text)option.textContent=text\n      }\n     })\n     refresh()\n    })"),
 ("   function detailSet58(x){",
  """   function detailSet58(x){
    const reason13=pastHold13(x)
    if(reason13){
     modal58(x.title,note58(ent(reason13),'caution')+b58('restoreSet','Открыть исходные данные','primary58','data-id="'+x.id+'"'))
     watchOne53(x,reason13)
     return
    }"""),
 ("   function compareTables58(x,y){",
  """   function variantDay76(x){
    return date18(x?.base)&&x.base<=today()&&!x.awaitingDate35&&x.asOf27===x.base?dateLabel(x.base):''
   }
   function variantLabel76(x,i){
    const day=variantDay76(x),title=String(x.title||'')
    const name=day&&title.startsWith(day+' · ')?title.slice(day.length+3):title
    return [i+1,day||'Уточните дату',pastHold13(x)?'Закрыт':name].filter(Boolean).join(' · ')
   }
   function compareTables58(x,y){
    const a76=pastHold13(x),reason13=a76||pastHold13(y)
    if(reason13){
     const day=variantDay76(a76?x:y)
     return note58(ent('Вариант '+(a76?'А':'Б')+(day?' на '+day:'')+'. Итог закрыт. '+reason13),'caution')
    }"""),
 ("[x.id,(i+1)+' · '+x.title+' · '+money(x.history.net)]", "[x.id,variantLabel76(x,i)]")
)
