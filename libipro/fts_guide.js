 // Lookup only. No document number is saved or sent to a service.
 const guideUI=(()=>{
  const m=receipt.guide
  if(!m||!receipt.guideMeta)return ()=>{}
  const fields={
   svh:['Свидетельства СВХ','Склад временного хранения · номер свидетельства или таможенный орган','Например, 10311100','23fd8580-5a41-4ea7-bc83-f0b84e415aad'],
   port:['Порты и станции','Номер разрешения на хранение, код таможни или поста','Например, 10229080','57902246-0a7e-485a-9cd8-c44a83a1bb0d'],
   doc:['Документы в графе 44','Код вида документа или его название','01404 или декларация','34c348f4-8116-4e82-873d-8af66e756894']
  }
  const guideStyle=el('style',null)
  guideStyle.textContent=[
   '#window58 .docPanel24 .ftsRef{display:grid;gap:10px;min-width:0;padding:6px 0 12px;text-align:left;scroll-margin-block-start:72px}',
   '#window58 .ftsRef :is(label,select,input,button){margin:0!important;width:100%;min-width:0;white-space:normal}',
   '#window58 .ftsRef :is(select,input,button,a){min-height:44px;box-sizing:border-box;align-items:center}',
   '#window58 .ftsRef a{display:flex;color:#07586a;text-decoration:underline;text-underline-offset:3px}',
   '#window58 .ftsRef :is(input,select){display:block;font-size:16px;border:1px solid #7993a1;color:#112f44;background:white;border-radius:9px;padding:8px;margin-top:5px!important}',
   '#window58 .docPanel24 .ftsRef select{-webkit-appearance:none;appearance:none;min-height:46px!important;height:46px!important;padding-right:31px!important;text-overflow:ellipsis;background-image:linear-gradient(45deg,transparent 50%,#21465a 50%),linear-gradient(135deg,#21465a 50%,transparent 50%);background-position:right 17px top 20px,right 11px top 20px;background-size:6px 6px;background-repeat:no-repeat}',
   '#window58 .ftsRef label{display:block;font-size:14px;color:#193950;font-weight:650}',
   '#window58 .ftsRef :is(article,p,code){display:block;text-align:left;margin:0 0 5px;overflow-wrap:anywhere;white-space:normal;line-height:1.45;font-size:14px}',
   '#window58 .ftsRef article{background:#f4f8f9;border:1px solid #c8d9df;border-radius:12px;padding:12px;margin-top:9px;display:grid;gap:5px;color:#113245;scroll-margin:72px}',
   '#window58 .ftsRef :is(.ftsHint,.ftsSmall){color:#385568;font-size:14px}',
   '#window58 .ftsRef .ftsWarn{color:#743d06;font-weight:610}',
   '#window58 .ftsRef strong{font-size:16px;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}',
   '#window58 .ftsRef .ftsGrid{display:grid;gap:8px;min-width:0}',
   '#window58 .ftsRef .ftsGrid button{color:white!important;background:#075561;border:0;border-radius:9px;font-weight:640;text-align:center;justify-content:center;padding:10px}',
   '#window58 .ftsRef .ftsList{min-width:0;scroll-margin:65px}',
   '#window58 .ftsRef .ftsGrid button:disabled{opacity:.7}',
   '#window58 .ftsRef :focus-visible{outline:3px solid #0165aa;outline-offset:2px}',
   '@media(min-width:701px){#window58 .ftsRef .ftsGrid{grid-template-columns:minmax(0,1fr) auto;align-items:end}#window58 .ftsRef .ftsGrid button{padding:10px 21px}}'
  ].join('\n')
  document.head.append(guideStyle)
  const ok=b=>{if(!b)throw Error('different')}
  const clean=s=>s.toLowerCase().replace(/ё/g,'е').replace(/[^а-яa-z0-9]/g,'')
  const read=async()=>{
   const ctrl=new AbortController(),timeout=setTimeout(()=>ctrl.abort(),16000)
   try{
    ok(m.format==='ipro-fts-guide/1'&&/^[0-9a-f]{64}$/.test(m.sha256)&&
       Number.isInteger(m.bytes)&&m.bytes>0&&m.bytes<=320000&&Number.isInteger(m.rawBytes)&&m.rawBytes>0&&m.rawBytes<=1400000)
    const buf=await validate('fts-guide.json.gz?v='+m.sha256,m,ctrl.signal)
    const pipe=new Blob([buf]).stream().pipeThrough(new DecompressionStream('gzip')).getReader()
    const raw=new Uint8Array(m.rawBytes)
    let n=0
    try{
     for(;;){
      const part=await pipe.read()
      if(part.done)break
      ok(n+part.value.length<=raw.length&&!ctrl.signal.aborted)
      raw.set(part.value,n);n+=part.value.length
     }
    }finally{if(n!==raw.length)await pipe.cancel().catch(()=>{})}
    ok(n===raw.length)
    const info=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(raw))
    ok(info.format===m.format)
    for(const key of Object.keys(fields)){
     const z=info.parts[key],p=m.parts[key],v=key==='svh'?7:key==='port'?6:12
     ok(z.date===p.date&&z.bytes===p.bytes&&z.sha256===p.source&&z.rows.length===p.rows&&z.rows.length<=5000)
     ok(z.rows.every(r=>Array.isArray(r)&&r.length===v&&typeof r[0]==='string'&&typeof r[1]==='string'))
     ok(new Set(z.rows.map(r=>r[0])).size===p.unique)
    }
    return info
   }finally{clearTimeout(timeout)}
  }
  let cache
  const get=()=>cache||(cache=read().catch(e=>{cache=null;throw e}))
  const card=(k,r,i,w,same,today)=>{
   const box=el('article',null)
   box.dataset.ftsRecord=String(i+2)
   const text=(s,cls='')=>box.append(el('p',s,cls))
   const note=s=>text(s,'ftsWarn')
   const word=(f,j)=>w[f][r[j]]||'нет данных'
   const doc=k==='doc',port=k==='port'
   box.append(el('strong',doc?r[0]+' · вариант '+r[1]:r[0]))
   if(doc){
    text(word('title',2))
    text(['Направление не указано','Вывоз','Ввоз','Ввоз и вывоз'][Number(r[5])])
    if(r[6]==='1')note('Есть условие по коду ТН ВЭД. Сверьте его отдельно.')
    if(r[6]==='2')note('Условие «2» не пояснено в описании ФТС. Проверьте исходную запись.')
   }else if(port){
    text(word('kind',5))
    text('Таможня · '+r[1])
    if(r[2])text('Пост · '+r[2])
    else note('Код поста не указан.')
    if(same)note('Номер повторяется. Сверьте все записи и адрес в источнике.')
   }else{
    text('Таможенный орган · '+r[1]+' · '+word('agency',2))
    text(r[6]==='0'?'Тип склада · открытый':'Тип склада · закрытый')
    if(r[5]!=='9')note('Статус «'+r[5]+'». Сверьте свидетельство в реестре.')
   }
   const caption=doc?word('title',2):port?'':word('agency',2)
   if(caption.length>=(doc?255:30)||caption.split('(').length!==caption.split(')').length)text('Название в файле ФТС может быть сокращено.','ftsSmall')
   if(r.includes(-1))note('Часть описания требует сверки по ссылке ФТС.')
   if(r[3]>today)note(doc||port?'Начало срока ещё не наступило.':'Дата выдачи или изменения ещё не наступила.')
   if(r[4]&&r[4]<today)note('Указанный срок истёк.')
   text((doc?'Срок для этого формата':port?'Срок разрешения':'Выдача или изменение')+' · '+d(r[3])+(r[4]?' — '+d(r[4]):'. Дата окончания не указана.'),'ftsSmall')
   if(doc){
    const info=el('details',null)
    info.append(el('summary','Формат и основание'))
    info.append(el('code',word('shape',7)))
    for(const [no,date,name,label] of [[8,9,'basis','Начало'],[10,11,'closure','Окончание']])
     if(no===8||r[4]||r[date]||w[name][r[no]])info.append(el('p',label+' · документ '+word(name,no)+' · '+d(r[date])))
    box.append(info)
   }
   text('Запись '+(i+2)+' в файле ФТС','ftsSmall')
   return box
  }
  function mount(root){
   const shell=el('details',null,'ftsOpen')
   shell.setAttribute('data-ipro-route','')
   const heading=el('summary','Склады и графа 44')
   const content=el('div',null,'ftsRef')
   content.hidden=true
   shell.append(heading,content)
   const prior=root.querySelector('.docCover24')?.closest('details')
   if(prior)prior.after(shell)
   else root.append(shell)
   const source=k=>outdoor('https://data.gov.ru/datasets/'+fields[k][3],'Файл и описание ФТС')
   const area=el('div',null,'ftsList'),count=el('p','','ftsHint')
   count.setAttribute('role','status')
   const hint=el('p','','ftsHint')
   const label=el('label','Справочник ФТС'),list=el('select',null)
   for(const [key,entry]of Object.entries(fields)){
    const opt=el('option',entry[0])
    opt.value=key;list.append(opt)
   }
   label.append(list)
   const wrap=el('div',null,'ftsGrid')
   const search=el('input',null),cap=el('label',null),title=el('span',null)
   search.type='search';search.autocomplete='off';search.spellcheck=false;search.maxLength=90
   cap.append(title,search)
   const submit=el('button','Найти')
   submit.type='button'
   wrap.append(cap,submit)
   const foot=el('div',null)
   content.append(label,hint,wrap,count,area,foot)
   let generation=0,last=''
   const busy=on=>{submit.setAttribute('aria-busy',String(on));area.setAttribute('aria-busy',String(on))}
   const clear=()=>{generation++;busy(false);submit.disabled=search.disabled;count.textContent='';area.replaceChildren()}
   const refresh=(reset=false)=>{
    const k=list.value,p=m.parts[k],date=nowDay()
    const pending=p.status==='moderation'
    const enabled=current()==='valid'&&Date.parse(m.at)<=Date.now()+300000&&p.date<=date&&
      (pending?/^\d{4}-\d\d-\d\d$/.test(p.pending)&&p.pending>=p.date&&p.pending<=date:p.pending===undefined)
    const tag=[k,date,enabled].join('-')
    if(!reset&&tag===last)return
    last=tag;clear()
    if(reset)search.value=''
    title.textContent=fields[k][1];search.placeholder=fields[k][2]
    submit.disabled=search.disabled=!enabled
    const retained=pending&&enabled?'При проверке выпуск от '+d(p.pending)+' был на модерации. ':p.status==='unavailable'?'Источник не ответил. ':p.status==='review'?'Новая версия требует сверки. ':p.status==='retained'?'Сохранённая копия. ':''
    hint.className=enabled&&p.status==='read'?'ftsHint':'ftsWarn'
    hint.textContent=enabled?'Файл ФТС от '+d(p.date)+'. '+retained:
       'Сверить выпуск не удалось. Обновите страницу или откройте источник.'
    foot.replaceChildren(...(enabled?[el('p','Записей · '+fmt(p.rows)+'. Последняя сверка файла — '+stamp(p.checked)+'.','ftsSmall')]:[]),el('p',(k==='doc'?'Формат номера не подтверждает действительность документа.':'Наличие записи не подтверждает право на хранение.')+' Запрос остаётся на устройстве.','ftsSmall'),source(k))
   }
   async function find(){
    refresh()
    if(search.disabled||submit.getAttribute('aria-busy')==='true')return
    clear()
    const n=generation,k=list.value,val=search.value.trim(),q=clean(val),date=nowDay()
    if(q.length<2||val.length>90||/[^\sа-яА-ЯёЁa-zA-Z0-9/№.()-]/.test(val)){
     count.textContent='Введите не менее двух цифр или букв. '+fields[k][2]+'.';return
    }
    const live=()=>n===generation&&shell.open&&shell.isConnected&&current()==='valid'&&nowDay()===date
    count.textContent='Сверяем данные ФТС…'
    busy(true)
    try{
     const b=await get()
     if(!live()){if(n===generation)refresh();return}
     const w=b.words,records=b.parts[k].rows
     const tokens=val.split(/\s+/).map(clean).filter(Boolean)
     const found=[]
     const byNumber=/^[0-9]+$/.test(q)
     const totals=new Map()
     records.forEach((r,i)=>{
      totals.set(r[0],(totals.get(r[0])||0)+1)
      const doc=k==='doc',port=k==='port'
      const number=[clean(r[0])]
      if(!doc)number.push(r[1])
      if(port&&r[2])number.push(r[2])
      const name=clean((port?w.kind[r[5]]:doc?w.title[r[2]]:w.agency[r[2]])||'')
      if(byNumber?number.some(v=>v.startsWith(q)):tokens.every(x=>name.includes(x)||number.some(v=>v.startsWith(x))))found.push([r,i])
     })
     if(!found.length){count.textContent='В этой выгрузке совпадений нет. Проверьте написание и официальный реестр.';return}
     const order=r=>r[3]>date?1:r[4]&&r[4]<date?2:0
     found.sort(([a],[b])=>order(a)-order(b)||b[3].localeCompare(a[3]))
     const ended=found.filter(([r])=>order(r)===2).length
     count.textContent='Найдено записей · '+fmt(found.length)+(ended?'. С истёкшим сроком · '+fmt(ended)+'.':'')
     let pos=0
     const more=el('button','Показать ещё','secondary58')
     more.type='button'
     function extend(){
      if(!live())return
      const first=pos
      more.remove()
      for(;pos<Math.min(found.length,first+8);pos++){
       const [r,i]=found[pos],row=card(k,r,i,w,totals.get(r[0])>1,date)
       row.tabIndex=-1;area.append(row)
       if(first&&pos===first){row.focus({preventScroll:true});row.scrollIntoView({block:'nearest'})}
      }
      if(pos<found.length)area.append(more)
     }
     more.addEventListener('click',extend);extend()
     count.scrollIntoView({block:'nearest'})
    }catch{
     if(live()){cache=null;area.replaceChildren();count.textContent='Не удалось сверить справочник. Повторите поиск или откройте файл ФТС.'}
    }finally{if(n===generation)busy(false)}
   }
   list.addEventListener('change',()=>refresh(true))
   search.addEventListener('input',clear)
   search.addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.isComposing){e.preventDefault();e.stopPropagation();find()}})
   submit.addEventListener('click',find)
   shell.addEventListener('toggle',()=>{
    content.hidden=!shell.open
    if(shell.open){refresh();content.scrollIntoView({block:'nearest'})}
    else{clear();last=''}
   })
   shell.ftsRefresh=()=>{if(shell.open)refresh()}
  }
  function show(){
   const host=document.getElementById('docNumber58')?.closest('.docPanel24')
   if(!host)return
   const a=host.querySelector('.ftsOpen')
   if(a)a.ftsRefresh?.()
   else mount(host)
  }
  for(const e of ['ipro:edition','ipro:roll-day'])document.addEventListener(e,show)
  return show
 })()
