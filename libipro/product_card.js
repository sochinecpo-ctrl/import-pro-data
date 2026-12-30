   // An explanatory document helps classification only. It is not the tariff.
   const psnIndex23='https://eec.eaeunion.org/comission/department/catr/psn/'
   const vatFNS23='https://www.nalog.gov.ru/rn77/taxation/taxes/nds/'
   const excFNS23='https://www.nalog.gov.ru/rn77/taxation/taxes/akciz/'
   function published23(key){
    const u=Feed27.initial()?.documents?.[key]?.url
    return u==='https://publication.pravo.gov.ru/document/'+key&&Feed27.link(u)?u:''
   }
   const feeDoc23=()=>published23('0001202411290098')
   const feeRev23=()=>published23('0001202510250001')
   function tariffNote23(c){
    const g=c.slice(0,2),psn='https://eec.eaeunion.org/upload/files/catr/psn/psn'+g+'.pdf'
    return /^\d{10}$/.test(c)&&g!=='77'&&+g>0&&+g<=97&&Feed27.link(psn)?(psn+({'72':'#page=5','84':'#page=9'}[g]||'')):psnIndex23
   }
   function sourceCard23(c){
    const date=official.date,g=c.slice(0,2)
    const d=Feed27.currentDB()
    if(!d||date!==d.asOf||!integrityGood58()||!d.items[c])return null
    const r=d.measures['vat-standard'],national=d.documents[r?.docs?.[0]]
    const present=r&&r.kind==='vat'&&r.codes?.includes('*')&&Feed27.inside(r,date)&&
     national?.verification==='file'&&Feed27.link(national.url)&&official.sources.vat?.ok&&
     Number.isFinite(official.sources.vat.rate)&&official.sources.vat.rate>0&&r.value===official.sources.vat.rate+'%'
    const fixed=elec({code:c}),fee=d.measures[fixed?'fee-radio':'fee']
    const knownFee=fee?.kind==='fee'&&Feed27.inside(fee,date)&&fee.docs?.length>0&&
     fee.docs.every(id=>d.documents[id]?.verification==='file'&&Feed27.link(d.documents[id]?.url))&&
     (fixed?fee.codes?.some(prefix=>c.startsWith(prefix))&&Number.isFinite(fee.value)&&fee.value>0:fee.codes?.includes('*'))
    const product={...item(),code:c,name:shortName8(c)}
    const same=Feed27.active()===Feed27.base
    const exc=same?[...new Set(categories8(product))]:null
    const conditions=same?vatRoutes9(product).length:null
    const rate=tariffBase58(c),entry=d.items[c],group=d.documents['gr'+g],raw=record(c)
    const base=entry.rates.filter(k=>k.kind==='duty'&&k.priority===0&&k.scope==='observation'&&k.codes?.includes(c))
    const reference=base.length===1?base[0]:null
    const equal=raw&&reference&&reference.value&&(raw[4]||raw[0])===reference.value&&
     reference.docs?.includes('gr'+g)&&reference.page===entry.page&&entry.page===raw[1]&&
     (raw[2]||[]).join(',')===(entry.notes||[]).join(',')&&
     group?.verification==='file'&&/^[a-f0-9]{64}$/.test(group.sha256)&&
     Feed27.link(group.url)&&urlFor(c)===group.url+'#page='+entry.page
    const choice=equal&&Feed27.findRate(d,c,date)
    const checked=choice&&rate&&showRate58(choice.value)===rate
    const russian=checked&&choice.priority>0&&entry.notes.includes(choice.note)?{
     text:rate,note:choice.note,from:choice.start,through:choice.end,asOf:date,condition:choice.condition
    }:null
    const feeIssue=feeHold39(c,date),priceIssue=Price41.warning(c,d)
    const held13=feeIssue||annexIssue13(c,date,entry.notes)||priceIssue
    const notes=(held13?[]:entry.notes).map(n=>{
     const a=d.notes[n],doc=d.documents.ett
     const good=a&&doc?.verification==='file'&&Feed27.link(doc.url)&&Number.isInteger(a.page)&&a.page>0
     const refs=(a?.docs||[]).filter(k=>k!=='ett').map(k=>d.documents[k])
      .filter(x=>x?.verification==='file'&&Feed27.link(x.url)).map(({title,url,adopted})=>({title,url,adopted}))
     return {id:n,description:good?a.description:null,href:good?doc.url+'#page='+a.page:null,refs}
    })
    const examples=d.classification.rows.filter(row=>row[0]===c).map(row=>ftsRow23(row,d))
    const decisions=actsFor(c,true).map(({a})=>decision23(a))
    return {
     format:'import-pro-code/1',code:c,name:shortName8(c),asOf:date,edition:Feed27.active(),
     ...(held13?{status:'hold',declarationRate:null,total:null,advisory:{reason:held13,automatic:false,...(feeIssue?{decision:scope39.decision,feeReference:scope39.source}:priceIssue&&held13===priceIssue?{source:group?.url,check:'price'}:{decision:proof13.law,annex:4})}}:{}),
     scope:held13?'Итог закрыт. Данные таблицы ЕЭК приведены только для сверки.':'Справка по выбранной базе. Условия ввоза, происхождение и документы требуют проверки.',
     duty:equal?{text:showRate58(reference.value),page:entry.page,url:group.url,sha256:group.sha256,notes:held13?[]:entry.notes,...(held13?{asPrinted:entry.notes}:{} )}:null,
     rateGuide:{country:'RU',asOf:date,noteRate:held13?null:russian,notes,corroborated:!held13&&!!checked,final:false},
     classification:{examples,decisions,scope:'Похожие описания и коды. Сверьте характеристики товара и применимость.'},
     vat:present?{general:r.value,checkConditions:conditions,source:national.url}:null,
     excise:{possibleCategories:exc,source:excFNS23},
     fee:knownFee&&!feeIssue?{perDeclaration:true,fixed:fixed?fee.value:null,documents:fee.docs.map(id=>d.documents[id].url)}:null,
     explanations:tariffNote23(c),directory:psnIndex23
    }
   }
   function cardTags23(info){
    if(!info)return note58('Для выбранной даты условия налогов не подтверждены.','caution')
    const vat=info.vat?.general?('НДС · общая ставка '+info.vat.general):'НДС · уточнить'
    const exc=info.excise.possibleCategories
    const options=info.vat?.checkConditions
    const warn=options>0?'Проверьте особые условия НДС. ':''
    const alcohol=exc?.length?'Возможен акциз':exc?'Акциз · нет совпадений по коду':'Акциз · уточнить'
    return '<div class="tags23"><span>'+ent(vat)+'</span><span>'+ent(alcohol)+'</span></div>'+
     (warn?'<small class="vat23">'+ent(warn)+'</small>':'')
   }
   function supportCard23(info){
    if(!info)return ''
    const vat=info.vat,exc=info.excise.possibleCategories
    const v=!vat?'Недостаточно сведений о ставке.':(vat.checkConditions?'По коду возможны особые условия. ':'')+
      'Подтвердите назначение и право на льготу документами.'
    const x=exc?.length?'Сверьте категорию и единицу расчёта. '+exc.join(', ')+'.':
     'Уточните вид и характеристики товара. Одного кода недостаточно, чтобы исключить акциз.'
    const fee=info.fee?.fixed
    const f=info.advisory?.feeReference?info.advisory.reason:!info.fee?'Проверьте условия сбора.':fee?'В перечне радиоэлектроники. По правилам этой базы один сбор за декларацию — '+rub(fee)+'. Проверьте исключения.':
     'Один сбор за декларацию. Размер зависит от общей стоимости и состава партии.'
    return '<details class="roll58 refs23"><summary>НДС, акциз и сбор</summary>'+
     '<p><b>НДС</b> · '+ent(v)+'</p>'+link(vatFNS23,'НДС · ФНС')+
     (vat?link(vat.source,'Основание ставки'):'')+
     '<p><b>Акциз</b> · '+ent(x)+'</p>'+link(excFNS23,'Акцизы · ФНС')+
     '<p><b>Сбор</b> · '+ent(f)+'</p>'+link(feeDoc23(),'Постановление № 1637')+link(feeRev23(),'Изменения № 1638')+'</details>'
   }
   function noteLinks23(info){
    const id=info?.code
    if(!id)return ''
    return '<div class="docs23">'+link(info.explanations,'Пояснения ЕЭК · группа '+id.slice(0,2))+b58('docCode24','Техрегламенты по коду','text58 checksStart24','data-code="'+id+'"')+'</div>'+
     (id.startsWith('72')?tiny58('В файле ЕЭК после стр. 1307 идёт стр. 1311. Сверьте общие пояснения к разделу XV.'):'')
   }
   function copyCard23(c){
    const data=jsonCard49(sourceCard23(c)),title=$d('codeTitle'),input=$d('lookup')
    if(!data||c!==book58.code||data.code!==c||!title||cleanTN40(title.textContent)!==c||
       !input||(input.value!==book58.text&&cleanTN40(input.value)!==c)||
       data.edition!==Feed27.active()||data.asOf!==official.date||Feed27.live.busy||Feed27.live.blocked||Feed27.live.loading){
     flash('Справка не выгружена. Сверьте код, ставку и выбранную базу.')
     return
    }
    dl('Справка '+c+' на '+data.asOf+'.json',JSON.stringify(data,null,2),'application/json;charset=utf-8')
   }
   function ftsRow23([code,title,month,row,office,basis,hash,amb],db){
    const s=db.classification.sources[month]
    const source=s&&/^\d{4}-\d\d$/.test(month)&&s.status===200&&Feed27.link(s.url)&&
     s.url.startsWith('https://customs.gov.ru/storage/document/document_file/')&&/^[0-9a-f]{64}$/.test(s.sha)
    return {code,excerpt:title,book:month,row,decisionDate:null,ambiguous:!!amb,hasBasis:!!basis,
     url:source?s.url:null,sha256:source?s.sha:null}
   }
   function ftsViews23(rows,d){
    if(!rows.length)return tiny58('По этому коду в загруженных выпусках нет примеров. Проверьте другие выпуски ФТС.')
    const one=x=>{
     const a=ftsRow23(x,d),label='Сборник ФТС · '+a.book.slice(5)+'.'+a.book.slice(0,4)
     return '<div class="subcard58 dossier23">'+ent(a.excerpt)+'…'+
      '<div>'+(a.url?link(a.url,label):ent(label+' · ссылка не проверена'))+'</div>'+
      tiny58('Строка '+a.row+' · дата решения не указана'+(a.ambiguous?' · есть неоднозначность':'')+
       (!a.hasBasis?' · основание не указано':''))+'</div>'
    }
    return rows.slice(0,5).map(one).join('')+(rows.length>5?
     '<details class="roll58"><summary>Другие примеры · '+(rows.length-5)+'</summary>'+rows.slice(5).map(one).join('')+'</details>':'')
   }
   function decision23(a){
    const url=[a[7],a[8]].find(x=>x&&Feed27.link(x))||null
    const day=/^\d{4}-\d\d-\d\d$/.test(a[2])?a[2]:null
    return {number:a[1],title:a[4],decisionDate:day,url}
   }
   function decisionsView23(acts){
    const one=({a})=>{
     const d=decision23(a)
     const name='№ '+d.number+(d.decisionDate?' от '+dateLabel(d.decisionDate):' · дата не указана')+' · '+d.title
     return '<div class="decision23">'+(d.url?link(d.url,name):ent(name+' · проверьте источник'))+'</div>'
    }
    return acts.slice(0,5).map(one).join('')+(acts.length>5?
     '<details class="roll58"><summary>Другие решения · '+(acts.length-5)+'</summary>'+acts.slice(5).map(one).join('')+'</details>':'')
   }
   function cardAge49(d,now=today()){
    if(!date18(d)||!date18(now)||d>now)return null
    const past=d<now
    return {past,now,label:(past?'Архив · ':'')+'Базовый тариф ЕАЭС · '+dateLabel(d)}
   }
   function jsonCard49(info){
    const a=cardAge49(info?.asOf)
    if(!a||!info?.duty)return null
    const scope=(a.past?'Архив. На дату выгрузки ставки и условия не подтверждены. ':'')+info.scope
    if(info.code===scope39.old&&a.now>=scope39.since){
     const advisory={...info.advisory,reason:scope39.oldText,oldCode:scope39.old,options:[...scope39.new],
      effective:scope39.since,decision:scope39.decision,feeReference:scope39.source,automatic:false}
     return {...info,status:'hold',exportedOn:a.now,scope:scope+' '+advisory.reason,advisory,
      duty:{...info.duty,historicalOnly:true},rateGuide:{...info.rateGuide,final:false,noteRate:null},
      declarationRate:null,total:null}
    }
    return {...info,exportedOn:a.now,scope,declarationRate:null,total:null}
   }
   function dutyBlock23(info){
    if(!info?.duty)return note58('Не удалось сверить ставку по коду. Проверьте источник и редакцию.','caution')
    const d=info.duty,g=info.rateGuide,a=g.noteRate
    if(info.status==='hold'){
     return '<div class="tar58 hold47" data-code="'+ent(info.code)+'"><strong>Итог закрыт</strong>'+
      '<p>'+ent(info.advisory.reason.replace(/ Итог закрыт\.$/,''))+'</p>'+
      '<p>В таблице на '+ent(dateLabel(info.asOf))+' · '+ent(d.text)+'. Только для сверки.</p>'+
      link(d.url+'#page='+d.page,'Тариф ЕЭК · стр. '+d.page)+'</div>'
    }
    const age=cardAge49(info.asOf)
    if(!age)return note58('Не удалось подтвердить дату базы. Проверьте дату устройства.','caution')
    const hint=!g.corroborated?tiny58('Проверьте условия ставки для ввоза в Россию.'):
     a?'<div class="rateRU23">По примечанию '+ent(a.note)+' для РФ · <b>'+ent(a.text)+'</b></div>':''
    const notes=g.notes.map(n=>'<details class="tarNote23"><summary>Примечание '+ent(n.id)+'</summary>'+
     '<p>'+ent(n.description||'Сверьте текст с оригиналом.')+'</p>'+
     (n.href?link(n.href,'Текст примечания'):'')+n.refs.map(r=>link(r.url,r.title+(r.adopted?' от '+dateLabel(r.adopted):''))).join('')+
     '</details>').join('')
    return '<div class="tar58'+(age.past?' past49':'')+'" data-basis49="'+ent(info.asOf)+'"><small>'+ent(age.label)+'</small>'+
     '<div class="rate58">'+ent(d.text)+'</div>'+hint+link(d.url+'#page='+d.page,'Страница тарифа')+notes+'</div>'
   }

   function redrawRate49(){
    const view=document.querySelector('#directory58 .tar58[data-basis49]')
    if(!view)return
    const a=cardAge49(view.dataset.basis49),label=view.querySelector('small')
    if(!a||!label){
     view.replaceChildren('Проверьте дату устройства. Ставка скрыта.')
     view.classList.add('past49')
     return
    }
    view.classList.toggle('past49',a.past)
    if(label.textContent!==a.label)label.textContent=a.label
   }
   document.addEventListener('ipro:roll-day',redrawRate49)

   // Only a ten-digit tariff number is shared. Never derive links from the active URL.
   const shareBase27='https://sochinecpo-ctrl.github.io/import-pro-data/#code='
   function showLink27(c){
    if(!valid(c)||book58.code!==c)return
    const url=shareBase27+c
    modal58('Ссылка на код '+fmt58(c),
     '<div class="stack58">'+
     '<p>По ссылке откроется код в справочнике на сайте. Страна, цены и данные поставки в ссылку не входят.</p>'+
     '<label class="field58">Ссылка на карточку<textarea class="codeLink27" id="publicUrl58" rows="3" readonly spellcheck="false">'+ent(url)+'</textarea></label>'+
     b58('copyLink27','Скопировать ссылку','primary58')+
     '<div role="status" id="linkState58"></div>'+
     tiny58('У получателя может быть другая редакция базы. Сверьте дату и условия ввоза отдельно.')+'</div>')
    const input=$d('publicUrl')
    const select=()=>{input.focus();input.select();input.setSelectionRange(0,url.length)}
    const copy=dialog.querySelector('[data-w58=copyLink27]')
    copy.addEventListener('click',async ev=>{
     ev.stopPropagation()
     const note=$d('linkState')
     try{
      await navigator.clipboard.writeText(url)
      if(note?.isConnected)note.textContent='Ссылка на код скопирована.'
     }catch{
      if(note?.isConnected&&input.isConnected&&dialog.open){
       select()
       note.textContent='Ссылка выделена. Нажмите «Копировать» в меню устройства.'
      }
     }
    })
   }
   function linked27(tab){
    if(!/^code=[0-9]{10}$/.test(tab)||tab.length!==15)return ''
    return tab.slice(5)
   }
   function openLink27(code){
    if(!code||document.querySelector('dialog:modal')||current!=='product'||location.hash!=='#code='+code)return
    // The card is a local view. Keep the browser URL in sync on subsequent searches.
    try{history.replaceState(history.state,'','#product')}catch{}
    clearTimeout(catalogDelay58)
    book58.origin=''
    changeQuery58(code)
    if(valid(code)){
     cardFor58(code,'')
    }else{
     const output=$d('directory')
     if(output)output.innerHTML=note58('Код '+code+' отсутствует в выбранной редакции. Уточните номер и дату.','caution')
     const message=output?.firstElementChild
     if(message){message.tabIndex=-1;focus58(message,'center')}
    }
   }
