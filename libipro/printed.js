 // Printed common tariff column, independent of the duties used in a shipment.
 // All visitors fetch the same immutable object on demand. Terms stay in memory.
 const printedUI=(()=>{
  const meta=receipt.printed, t=meta?.table
  if(!t||!receipt.printedMeta)return ()=>{}
  const style=el('style',null)
  style.textContent=[
   ':is(#window58,#hub58,body) details.iprTariff{display:block!important;min-width:0;max-width:100%;color:#163946;background:#f5f9fa;border:1px solid #bacecf;border-radius:12px;padding:0 12px;margin:2px 0;line-height:1.46;font-size:14px;text-align:left;overflow-wrap:anywhere;scroll-margin-block:86px}',
   ':is(#window58,#hub58,body) details.iprTariff summary{display:flex;gap:6px;align-items:center;min-height:46px;list-style:none;padding:8px 0;font-size:14px;line-height:1.35;font-weight:650;color:#164d59;cursor:pointer;white-space:normal;background:transparent;letter-spacing:normal;text-transform:none}',
   ':is(#window58,#hub58,body) details.iprTariff summary::-webkit-details-marker{display:none}',
   ':is(#window58,#hub58,body) details.iprTariff summary:after{content:"＋";height:auto!important;width:auto!important;transform:none!important;border:0!important;margin:0 0 0 auto!important;flex:0 0 18px!important;font-size:18px;line-height:1.1}',
   ':is(#window58,#hub58,body) details.iprTariff[open]>summary:after,:is(#window58,#hub58,body) details.iprTariff details[open]>summary:after{content:"−"}',
   ':is(#window58,#hub58,body) .iprTariff label{font-size:14px;font-weight:600;display:block;text-align:left;color:#153944;margin-bottom:4px}',
   ':is(#window58,#hub58,body) .iprTariff input{appearance:auto;display:block;min-width:0;max-width:100%;width:100%;box-sizing:border-box;border-radius:9px;background:white;border:1px solid #728f9b;padding:9px 8px;font-size:16px;height:46px;color:#0e303e;margin:4px 0 0}',
   ':is(#window58,#hub58,body) .iprTariff :is(summary,button,input,a):focus-visible{outline:3px solid #13569f!important;outline-offset:2px!important}',
   ':is(#window58,#hub58,body) .iprTariff :is(button,a){display:flex!important;align-items:center;justify-content:center;gap:5px;min-height:44px;line-height:1.4;box-sizing:border-box;border:1px solid #95b3ba!important;color:#125166!important;border-radius:9px;padding:8px 10px!important;font-size:14px!important;background:#fff!important;white-space:normal;max-width:100%;text-align:center;text-decoration:none;cursor:pointer;overflow-wrap:anywhere;font-weight:620}',
   ':is(#window58,#hub58,body) .iprTariff button.iprPtFind{background:#125666!important;color:white!important;border-color:#125666!important}',
   ':is(#window58,#hub58,body) .iprTariff .iprPtInfo{margin:0 0 10px;color:#405b68;font-size:13px;line-height:1.45}',
   '.iprPtControls,.iprPtList,.iprPtResult,.iprPtNav{display:grid;gap:8px;grid-template-columns:minmax(0,1fr);margin:4px 0 12px}',
   '.iprPtNav{grid-template-columns:repeat(auto-fit,minmax(min(105px,100%),1fr))}',
   '.iprPtResult,.iprPtEmpty{border-top:1px solid #cddddd;padding:10px 0 0;scroll-margin-block:130px}',
   '.iprPtResult details{margin:0;padding:0;color:#284652;background:none;font-size:14px;letter-spacing:normal;line-height:1.48}',
   '.iprPtResult strong{font-size:17px;line-height:1.36;white-space:normal;overflow-wrap:anywhere;color:#133348}',
   '.iprPtResult .iprPtRate{display:block;font-weight:680;color:#174653;font-size:16px;line-height:1.42;background:none;font-variant-numeric:tabular-nums}',
   '.iprPtEmpty{margin-bottom:10px;color:#773c08;font-weight:560}',
   ':is(#window58,#hub58,body) .iprTariff button[data-pt-open]{display:grid!important;text-align:left;justify-content:stretch;gap:3px;line-height:1.38;grid-template-columns:minmax(0,1fr)}',
   '.iprTariff button[data-pt-open] small{font-size:13px;line-height:1.42;font-weight:450;color:#294b5b}',
   '@media(min-width:700px){.iprPtControls{grid-template-columns:minmax(0,1fr) max-content;align-items:end}.iprPtControls label{margin:0!important}.iprPtControls .iprPtFind{min-height:46px!important}.iprPtList{grid-template-columns:repeat(auto-fit,minmax(min(260px,100%),1fr))}}'
  ].join('\n')
  document.head.append(style)
  const ensure=ok=>{if(!ok)throw Error('different')}
  const fixRate=v=>v.replace('за 1 1000 шт','за 1 000 шт.').replace(/(\d)\.(\d)/g,'$1,$2').replace('1 м2','1 м²').replace('1 см3','1 см³').replace('1 пар','1 пару').replace('EUR','евро')
  const folder='https://eec.eaeunion.org/'
  const link=(data,id)=>{
   const ref=data.docs[id],a=ref?.[0]
   ensure(Array.isArray(ref)&&/^[0-9a-f]{64}$/.test(ref[1])&&typeof a==='string'&&a.length<420&&
     /^https:\/\/eec\.eaeunion\.org\/(?:comission\/department|upload\/files)\/catr\/ett\/(?:ru\.20\d\d\/)?(?:ru\.\d{2}_20\d{2}|(?:%[A-F0-9]{2})+)(?:_\d{2}\.\d{2}\.20\d\d)?\.pdf$/.test(a))
   const name=decodeURIComponent(a.split('/').pop())
   const prefix=id==='ett'?'Примечания к ЕТТ':id==='tn'?'Примечания к ТН ВЭД':'ru.'+id.slice(2)+'_20'
   ensure(name.startsWith(prefix)&&new URL(a).href===a&&a.startsWith(folder))
   return a
  }
  const read=async()=>{
   const ctrl=new AbortController(),timer=setTimeout(()=>ctrl.abort(),20000)
   try{
    ensure(meta.format==='ipro-printed-ett/1'&&['read','review','retained','unavailable'].includes(meta.status)&&
     Number.isInteger(t.bytes)&&t.bytes>0&&t.bytes<=1800000&&Number.isInteger(t.rawBytes)&&t.rawBytes>0&&t.rawBytes<=14000000&&
     Number.isInteger(t.rows)&&t.rows>=10000&&t.rows<=18000&&/^[a-f0-9]{64}$/.test(t.sha256))
    if(!globalThis.DecompressionStream)throw Error('reader')
    const compressed=await validate('ett-table.json.gz?v='+t.sha256,t,ctrl.signal)
    const stream=new Blob([compressed]).stream().pipeThrough(new DecompressionStream('gzip'))
    const reader=stream.getReader(),raw=new Uint8Array(t.rawBytes)
    let n=0
    try{
     for(;;){
      const part=await reader.read()
      if(part.done)break
      ensure(part.value.length<=raw.length-n&&!ctrl.signal.aborted)
      raw.set(part.value,n);n+=part.value.length
     }
    }finally{if(n!==raw.length)await reader.cancel().catch(()=>{})}
    ensure(n===raw.length)
    const data=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(raw))
    const keys=Object.keys(data.rows).sort()
    ensure(data.format===meta.format&&keys.length===t.rows&&Object.keys(data.docs).length===98)
    for(let i=1;i<=97;i++)if(i!==77)link(data,'gr'+String(i).padStart(2,'0'))
    link(data,'tn');link(data,'ett')
    for(const k of keys){
     const row=data.rows[k]
     ensure(/^[0-9]{10}$/.test(k)&&data.docs['gr'+k.slice(0,2)]&&Array.isArray(row)&&row.length===5&&
      typeof row[0]==='string'&&row[0].length&&row[0].length<=2300&&typeof row[1]==='string'&&row[1].length&&row[1].length<320&&
      Number.isInteger(row[2])&&row[2]>=1&&row[2]<=750&&row.slice(3).every(ns=>Array.isArray(ns)&&ns.length<=16&&ns.every(x=>typeof x==='string'&&/^[1-9]\d{0,3}$/.test(x))))
    }
    await validate('ett-table.json',receipt.printedMeta,ctrl.signal)
    return {data,keys}
   }finally{clearTimeout(timer)}
  }
  let cache
  const get=()=>cache||(cache=read().catch(err=>{cache=null;throw err}))
  const btn=(txt,action,kind)=>{
   const x=el('button',txt,kind)
   x.type='button';x.addEventListener('click',action)
   return x
  }
  const normalize=s=>s.toLocaleLowerCase('ru-RU').replace(/ё/g,'е').replace(/[^а-яa-z0-9]+/g,' ').trim()
  const label=(name,short=false)=>{
   const chain=name.split(' › ')
   let x=chain.pop()
   while(chain.length&&(/^проч/i.test(x)||/^встроенные в /i.test(x)||x.length<6&&chain.at(-1).length<76))x=chain.pop()+' › '+x
   return short&&x.length>150?x.slice(0,149)+'…':x
  }
  const record=(data,k)=>{
   const card=el('div',null,'iprPtResult'),[name,rate,page,notes,checks]=data.rows[k]
   card.dataset.code=k
   if(k==='3912398500'){
    card.append(el('strong',proof13.brief),el('div',proof13.flag),el('small',proof13.letter),outdoor(proof13.law,proof13.number))
   }
   const sub=el('details',null)
   sub.append(el('summary','Полное описание'),el('div',name))
   card.append(el('strong',showCode(k)),el('span',label(name)),el('span','В таблице ЕЭК · '+fixRate(rate),'iprPtRate'),sub)
   card.append(outdoor(link(data,'gr'+k.slice(0,2))+'#page='+page,'Группа '+k.slice(0,2)+' · стр. '+page+' в PDF'))
   for(const [list,id,title] of [[notes,'ett','Примечания к ЕТТ'],[checks,'tn','Примечания к ТН ВЭД']])
    if(list.length)card.append(outdoor(link(data,id),title+' · № '+list.join(', ')))
   return card
  }
  const hook=new WeakMap()
  const mount=(host,code,after)=>{
   if(!host)return
   const last=hook.get(host)
   const allowed=current()==='valid'&&Date.parse(t.observed)<=Date.now()+300000
   const day=nowDay()
   if(allowed&&last?.box.parentNode===host&&last.code===code&&last.day===day)return
   if(last){last.box.remove();hook.delete(host)}
   if(!allowed)return
   const box=el('details',null,'iprTariff')
   hook.set(host,{box,code,day})
   const one=/^[0-9]{10}$/.test(code)
   const header=el('summary',one?'Сверить с таблицей ЕЭК':'Открыть таблицу ЕЭК')
   const prior=meta.status==='read'?'':meta.status==='unavailable'?'ЕЭК не ответила. Сохранена таблица от ':meta.status==='review'?'Новый файл требует проверки. Таблица от ':'Сохранена таблица от '
   const observed=new Date(Date.parse(t.observed)+10800000).toISOString().slice(0,10)
   const info=el('div',prior+stamp(t.observed)+' · '+fmt(t.rows)+' кодов. '+(observed<day?'За сегодня нет подтверждения. ':'')+'База сайта от '+d(receipt.date)+'. Сверка не меняет расчёт.','iprPtInfo')
   const area=el('div',null)
   area.setAttribute('aria-live','polite')
   const empty=txt=>area.replaceChildren(el('div',txt,'iprPtEmpty'))
   box.append(header,info)
   let cycle=0,field
   function focusPart(x){
    x.tabIndex=-1;x.focus({preventScroll:true})
    x.scrollIntoView({block:'nearest',behavior:'instant'})
   }
   const show=async(word,offset=0,chosen='',jump=false)=>{
    const batch=++cycle,query=String(word).trim(),a=turnCode(query),tokens=normalize(query).split(' ')
    const numeric=/^\d+$/.test(a)
    if(!query||query.length>120||numeric&&(a.length<2||a.length>10)||!numeric&&(!/[а-яa-z]{2}/i.test(normalize(query))||tokens.length>10)){
     empty('Введите от 2 до 10 цифр кода или название товара.');return
    }
    const live=()=>batch===cycle&&box.isConnected&&box.open&&current()==='valid'&&nowDay()===day
    area.replaceChildren(el('div','Сверяем файл ЕЭК…','iprPtInfo'))
    try{
     const {data,keys}=await get()
     if(!live())return
     if(numeric&&a.length===10){
      if(!data.rows[a]){
       empty('Кода '+showCode(a)+' в этой таблице нет. Уточните код и дату действия в документах ЕЭК.')
       return
      }
      area.replaceChildren(record(data,a));return
     }
     const matches=keys.filter(k=>{
      if(numeric)return k.startsWith(a)
      const name=normalize(data.rows[k][0])
      return tokens.every(w=>name.includes(w))
     })
     if(!matches.length){empty('Совпадений нет. Сократите название или введите первые цифры кода.');return}
     if(chosen&&matches.includes(chosen)){
      const back=btn('К найденным кодам',()=>show(query,offset,'',true),'iprPtBack')
      const result=record(data,chosen)
      area.replaceChildren(back,result)
      if(jump)focusPart(back)
      return
     }
     const count=12,list=el('div',null,'iprPtList'),nav=el('div',null,'iprPtNav')
     for(const k of matches.slice(offset,offset+count)){
      const x=btn(null,()=>show(query,offset,k,true))
      x.dataset.ptOpen=k
      x.append(el('span',showCode(k)),el('small',label(data.rows[k][0],true)))
      list.append(x)
     }
     const line=el('div','Показано '+fmt(offset+1)+'–'+fmt(Math.min(matches.length,offset+count))+' из '+fmt(matches.length)+'. Выберите код для сверки.','iprPtInfo')
     if(offset>0)nav.append(btn('Назад',()=>show(query,offset-count,'',true),'iprPtPrev'))
     if(offset+count<matches.length)nav.append(btn('Дальше',()=>show(query,offset+count,'',true),'iprPtNext'))
     area.replaceChildren(line,list,nav)
     if(jump)focusPart(line)
    }catch(err){
     if(!live())return
     const why=err?.message==='reader'?'Для открытия таблицы обновите браузер.':'Не удалось проверить файл таблицы. Сведения из него не показаны.'
     empty(why)
     if(err?.message!=='reader')area.append(btn('Повторить загрузку',()=>show(word,offset,chosen,jump),'iprPtAgain'))
    }
   }
   if(!one){
    const form=el('div',null,'iprPtControls'),lab=el('label','Код ТН ВЭД или название товара')
    field=el('input',null)
    field.type='search';field.autocomplete='off';field.spellcheck=false;field.maxLength=120
    const search=()=>show(field.value)
    field.addEventListener('input',()=>{cycle++;area.replaceChildren()})
    field.addEventListener('keydown',e=>{
     if(e.key==='Enter'&&!e.isComposing){e.preventDefault();e.stopPropagation();search()}
    })
    lab.append(field)
    form.append(lab,btn('Найти',search,'iprPtFind'))
    box.append(form)
   }
   box.append(area,el('div','В таблице указана базовая ставка. Проверьте примечания, даты и условия ввоза.','iprPtInfo'))
   box.addEventListener('toggle',()=>{
    if(!box.open){cycle++;area.replaceChildren()}
    else if(one||field?.value)show(one?code:field.value)
   })
   if(after?.parentNode===host)after.after(box)
   else host.append(box)
  }
  return ()=>{
   const directory=document.getElementById('directory58')
   if(directory){
    const title=directory.querySelector('#codeTitle58'),term=document.getElementById('lookup58')?.value
    const code=turnCode(title?.textContent||term)
    const absent=directory.querySelector(':scope>.notice58')
    if(absent&&current()==='valid'&&absent.textContent.includes('Такого кода нет в этой редакции.')){
     const tree=document.createTreeWalker(absent,NodeFilter.SHOW_TEXT)
     let node
     while((node=tree.nextNode()))node.nodeValue=node.nodeValue.replace('Такого кода нет в этой редакции. Для другой даты сверьте архив тарифа.','В выбранной расчётной базе кода нет. Сверьте дату и редакцию.')
    }
    mount(directory,code,directory.querySelector(':scope>.tar58')||directory.querySelector(':scope>.iprChoice')||directory.querySelector(':scope>.notice58'))
   }
   const journal=document.getElementById('cloudPanel272')
   if(journal)mount(journal,'',journal.querySelector('.iprShortcuts')||journal.querySelector('.cloud-hero272'))
   for(const card of document.querySelectorAll('#v271body .v271card')){
    const key=card.closest('.v271open')?.previousElementSibling?.querySelector('.v271code>span:last-child')
    mount(card,turnCode(key?.textContent||card.id.slice(8)))
   }
  }
 })()
