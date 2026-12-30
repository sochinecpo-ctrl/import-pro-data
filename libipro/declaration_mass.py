"""Show differences already present in an imported declaration and invoice.

Decision 90 (07.10.2025), table 3, 19.18.4-5, PDF pp. 142-143.
Decision 22 (26.02.2026) amends version data and a container field.
No conversion, inference of weight from a payment base, or assignment to a lot.
"""
MASS = r"""function massFrom75(item,tag){
     const cells=field18(item,tag)
     if(!cells.length)return {why:'нет в XML'}
     if(cells.length!==1)return {why:'повтор в XML'}
     const x=cells[0],ns=x.namespaceURI||''
     if(ns!==(item.namespaceURI||'')&&!/^urn:EEC:M:SimpleDataObjects:v\d+\.\d+\.\d+$/.test(ns))
      return {why:'неизвестный формат XML'}
     if(x.getAttribute('measurementUnitCode')!=='166'||x.getAttribute('measurementUnitCodeListId')!=='2016')
      return {why:'единица в XML не подтверждена'}
     const v=x.textContent.trim()
     if(x.children.length||!/^\d{1,15}(?:\.\d{1,6})?$/.test(v)||!dec(v).gt(0))
      return {why:'проверьте число в XML'}
     return {kg:dec(v).toFixed()}
    }
    function compareMass75(rows,refs,byNumber,entries){
     let same=0,gaps=0,different=0
     for(const r of rows){
      const n=refs.get(r.k),item=byNumber.get(n),e=entries.get(stateKey(r))
      const net=massFrom75(item,'UnifiedNetMassMeasure'),gross=massFrom75(item,'UnifiedGrossMassMeasure')
      if(net.kg&&gross.kg&&dec(net.kg).gt(gross.kg)){
       net.why=gross.why='брутто меньше нетто в XML'
      }
      let missing=false,diff=false,checked=false
      const row=Number(r.p.row43)
      const origin=Number.isSafeInteger(row)&&row>0?'строка '+row+' в Excel':'позиция '+r.n+' в инвойсе'
      for(const [label,key,m]of [['Нетто','kg',net],['Брутто','gross8',gross]]){
       const v=r.p[key]
       const has=v!=null&&v!==''&&v!==0&&v!=='0'
       if(!has&&m.why==='нет в XML')continue
       const valid=has&&/^\d{1,15}(?:\.\d{1,6})?$/.test(String(v))&&dec(v).gt(0)
       const reasons=[]
       if(!valid)reasons.push(has?'проверьте число в инвойсе':'нет в инвойсе')
       if(m.why)reasons.push(m.why)
       const at=origin+' ↔ товар '+n+' в XML'+(reasons.length?' · '+reasons.join(', '):'')
       compareCell(e,label+', кг',valid?v:'',m.why?'':m.kg,at,'number')
       const a=e.items.at(-1)
       a.mass75=true
       if(valid)a.netFrom75=dec(v).toFixed()
       if(!m.why)a.netTo75=m.kg
       if(!a.missing){
        checked=true
        if(!a.equal){
         diff=true
         const delta=dec(a.b).minus(a.a)
         a.massKg75=delta.toFixed()
         a.massDelta75=(delta.gt(0)?'+':'')+delta.toFixed().replace('.',',')+' кг'
        }
       }else missing=true
       if(valid)a.a=String(a.a).replace('.',',')
       if(!m.why)a.b=String(a.b).replace('.',',')
      }
      if(diff)different++
      if(missing||!checked)gaps++
      else if(!diff)same++
     }
     return (different?'Вес различается · '+num(different)+'. ':'')+
      (gaps?'Вес требует сверки · '+num(gaps)+'. ':'')+
      (same?'Вес по указанным полям совпал · '+num(same)+'. ':'')
    }
    """
DISPLAY = (
    ("function declaration(s,bytes){", MASS+"function declaration(s,bytes){"),
    ("const hint='Сверка по уникальным кодам на '+dateLabel(s.when)+'. Сбор 1010 сверяется один раз за ДТ. '+(moved?'Порядок отличается у '+num(moved)+' позиций. ':'')+",
     """const mass75=compareMass75(s.rows,refs,byNumber,entries)+(moved?'Порядок отличается у '+num(moved)+' позиций. Сопоставили по коду.':'')
     const hint='Сверка по уникальным кодам на '+dateLabel(s.when)+'. Сбор 1010 сверяется один раз за ДТ. '+"""),
    ("Сверим графу 47 и итог по видам. Пустое начисление останется пропуском.",
     "Сверим платежи, нетто и брутто в кг. Пропуски отмечаем отдельно."),
    ("<small>В программе</small><span>'+ent(v.a)", "<small>'+(v.mass75?'Инвойс':'В программе')+'</small><span>'+ent(v.a)"),
    ("<small>Для сверки</small><span>'+ent(v.b)", "<small>'+(v.mass75?'XML':'Для сверки')+'</small><span>'+ent(v.b)"),
)
CORE = (
    ("Суммы с текущим расчётом совпали. Проверьте, что сравниваете одну поставку.",
     "Платежи совпали. Вес здесь не сверяется. Проверьте, что сравниваете одну поставку."),
)

DISPLAY += (
    ("entries,total,hint,xml:true}", "entries,total,hint,xml:true,mass75}"),
    ("(!subset&&row?.hint?'<p>'+ent(row.hint)+'</p>':'')",
     """(!subset&&row?.xml?'<p>'+ent(row.mass75)+'</p><details><summary>Что сверено</summary><p>'+ent(row.hint)+'</p></details>':
       !subset&&row?.hint?'<p>'+ent(row.hint)+'</p>':'')"""),
    ("'<p>Разница = контрольное значение − значение программы. Расчёт поставки остаётся прежним. При закрытии окна данные сверки удалятся.</p></section>'",
     """(row?.xml?'<p>Разница = XML − расчёт. Сверка не меняет поставку и удаляется при закрытии окна.</p>':
       '<p>Разница = контрольное значение − значение программы. Расчёт поставки остаётся прежним. При закрытии окна данные сверки удалятся.</p>')+'</section>'"""),
    ("return Atlas272.actions(s,r)+proofOfDay(s,r)+Season272.card(s,r.k)",
     """const incoming75=external(s,r),early75=!!(incoming75?.locked&&(incoming75.empty||incoming75.diff.length))
     return (early75?'<div class="v271early75">'+walkthrough(s,r)+manualPanel(s,r)+'</div>':'')+Atlas272.actions(s,r)+proofOfDay(s,r)+Season272.card(s,r.k)"""),
    ("walkthrough(s,r)+manualPanel(s,r)+(r.flags.issues?",
     "(early75?'':walkthrough(s,r)+manualPanel(s,r))+(r.flags.issues?"),
    ("v.equal?'Совпало':v.delta||'Различается'",
     "v.equal?'Совпало':v.massDelta75||v.delta||'Различается'"),
)

DISPLAY += (
    ("if(e.empty)return 'В источнике или расчёте пустое поле.",
     """if(e.items.some(v=>v.mass75&&!v.equal))return ''
     if(e.empty)return 'В источнике или расчёте пустое поле."""),
)

DISPLAY += (
    ("const alerts=[['Код ТН ВЭД','Позиция','Поле','В программе','Мои данные',",
     """const weights75=list.some(r=>external(s,r)?.items?.some(v=>v.mass75&&!v.equal))
       const forBook75=v=>v==null?'':v.replace(/[^0-9]/g,'').length<=15&&dec(Number(v)).eq(v)?Number(v):v
       const alerts=[['Код ТН ВЭД','Позиция','Поле','В программе',weights75?'XML':'Мои данные',"""),
    ("const diff=(e,k='',n='')=>{if(e)for(const d of e.items)if(!d.equal)alerts.push([k,n,d.label,...(d.rub||[d.a,d.b,'']),d.missing?'Нет значения':'Разница',d.address,d.points??''])}",
     """if(weights75)alerts[0].push('Разница, кг')
       const diff=(e,k='',n='')=>{if(e)for(const d of e.items)if(!d.equal){
        const pair=d.mass75?[forBook75(d.netFrom75),forBook75(d.netTo75),'']:(d.rub||[d.a,d.b,''])
        const cell=[k,n,d.label,...pair,d.missing?'Нет значения':'Разница',d.address,d.points??'']
        if(weights75)cell.push(forBook75(d.massKg75))
        alerts.push(cell)
       }}"""),
    ("['Различия',alerts,[20,14,34,32,32,20,23,31,26]]",
     "['Различия',alerts,[20,14,34,32,32,20,23,weights75?42:31,26,...(weights75?[22]:[])]]"),
)

DISPLAY += (
    ("const nav=picked&&rows.length>1?", "const advice75=reviewHint(external(s,r)),nav=picked&&rows.length>1?"),
    ("+who+'<p>'+ent(reviewHint(external(s,r)))+'</p></section>'",
     """+who+(advice75?'<p>'+ent(advice75)+'</p>':'')+'</section>'"""),
)
