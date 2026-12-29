   // Optional public search index. Every request uses the fixed, same-origin
   // path below. Queries, marks, invoice rows and search hits stay in this tab.
   const Marks23=(()=>{
    const portal='https://data.gov.ru/datasets/396a74cd-0d93-48c5-898b-7415d05499e1'
    const passport='https://customs.gov.ru/opendata/7730176610-trois'
    const fts='https://customs.gov.ru/registers/objects-intellectual-property'
    const law='https://eec.eaeunion.org/upload/iblock/93c/TK-EAES.pdf#page=1007'
    const format='ipro-trois/1'
    const numberPattern=/^\d{5}\/\d{5}-\d{3}\/(?:ТЗ|НП|АП)-\d{6}$/u
    const sha=/^[a-f0-9]{64}$/
    const validDay=d=>typeof d==='string'&&/^\d{4}-\d\d-\d\d$/.test(d)&&Number.isFinite(Date.parse(d))&&new Date(d).toISOString().slice(0,10)===d
    const need=q=>{if(!q)throw Error('ТРОИС · проверьте файл')}
    const cap=38000000
    const clean=s=>String(s??'').normalize('NFKC').toUpperCase().trim().replace(/\s+/gu,' ')
    const loose=s=>clean(s).replace(/Ё/gu,'Е').replace(/[^\p{L}\p{N}]/gu,'')
    const nfmt=q=>Number(q).toLocaleString('ru-RU')
    const linkOut=(url,name)=>'<a target="_blank" rel="noreferrer noopener" referrerpolicy="no-referrer" href="'+ent(url)+'">'+ent(name)+' ↗</a>'
    const label=k=>({ТЗ:'Товарный знак',АП:'Авторское право',НП:'Наименование места происхождения'})[k.split('/')[2]?.slice(0,2)]||'Объект реестра'
    const source=()=>{
     const receipt=document.getElementById('iproSourceReceipt')
     return receipt?JSON.parse(receipt.textContent).trois:null
    }
    function bytesOK(q,low,top){return Number.isSafeInteger(q)&&q>=low&&q<=top}
    function basic(m){
     const a=m?.stats
     need(a&&bytesOK(a.bytes,1,6000000)&&sha.test(a.sha256)&&sha.test(a.sourceHash)&&validDay(a.ref?.edition)&&
      bytesOK(a.rows,30000,120000)&&bytesOK(a.numbers,7000,a.rows)&&bytesOK(a.unnamed,0,a.numbers-1)&&
      ['observed','retained','review','unavailable','moderation'].includes(m.status)&&['portal','fts','both'].includes(m.channel)&&
      Number.isFinite(Date.parse(m.checked))&&Number.isFinite(Date.parse(m.attempted))&&Date.parse(m.checked)<=Date.parse(m.attempted)&&
      a.ref.edition<=Feed27.cloud.dayMSK(Date.parse(m.checked))&&
      (m.status!=='moderation'||validDay(m.latest)&&m.latest>=a.ref.edition&&m.latest<=Feed27.cloud.dayMSK(Date.parse(m.attempted)))&&
      (m.status!=='observed'||m.latest===a.ref.edition&&m.attempted===m.checked))
     return a
    }
    async function bounded(stream,limit){
     need(stream&&stream.getReader)
     const r=stream.getReader(),chunks=[]
     let n=0
     try{
      for(;;){
       const {done,value}=await r.read()
       if(done)break
       n+=value.byteLength
       if(n>limit){await r.cancel();need(false)}
       chunks.push(value)
      }
     }finally{r.releaseLock()}
     const all=new Uint8Array(n)
     let off=0
     for(const chunk of chunks){all.set(chunk,off);off+=chunk.byteLength}
     return all
    }
    async function bytesFor(a,file='trois.json.gz',id='troisLocal23',cancel=null){
     need(file==='trois.json.gz'||/^eac-[0-7]\.json\.gz$/.test(file)||/^eac-log-[0-5][0-9]\.bin$/.test(file))
     if(location.protocol==='file:'){
      const s=document.getElementById(id)?.textContent||''
      need(s.length===4*Math.ceil(a.bytes/3))
      return Uint8Array.from(atob(s),e=>e.charCodeAt(0))
     }
     need(['https:','http:'].includes(location.protocol))
     const u=new URL('./'+file,location.href)
     need(u.origin===location.origin)
     u.searchParams.set('v',a.sha256)
     const ctrl=new AbortController(),timer=setTimeout(()=>ctrl.abort(),30000)
     const stop=()=>ctrl.abort()
     try{
      if(cancel?.aborted)need(false)
      cancel?.addEventListener('abort',stop,{once:true})
      const response=await fetch(u.href,{credentials:'omit',mode:'same-origin',cache:'no-store',
       redirect:'error',referrerPolicy:'no-referrer',signal:ctrl.signal})
      need(response.status===200&&!response.redirected)
      return await bounded(response.body,a.bytes)
     }finally{cancel?.removeEventListener('abort',stop);clearTimeout(timer)}
    }
    const dayTime=x=>new Date(x).toLocaleString('ru-RU',{timeZone:'Europe/Moscow',day:'2-digit',month:'2-digit',year:'numeric',hour:'2-digit',minute:'2-digit'})+' МСК'
    function build(data,a){
     need(data?.format===format&&data.sourceHash===a.sourceHash&&a.sourceBytes===data.sourceBytes&&
      data.ref?.file===a.ref.file&&data.ref.schema===a.ref.schema&&data.ref.edition===a.ref.edition&&
      Array.isArray(data.rows)&&data.rows.length===a.rows&&Array.isArray(data.goods)&&
      data.goods.length>0&&data.goods.length<=a.rows&&data.goods.every(s=>typeof s==='string'&&s.length<=8000))
     const all=new Map(),strict=new Map(),variants=new Map(),history=new Map()
     for(let i=0;i<data.rows.length;i++){
      const row=data.rows[i]
      need(Array.isArray(row)&&row.length===7)
      const [number,mark,note,cls,ix,end,flags]=row
      need(typeof number==='string'&&numberPattern.test(number)&&typeof mark==='string'&&mark.length<=100&&
       typeof note==='string'&&note.length<=100&&typeof cls==='string'&&/^[0-9 ,.;-]{0,254}$/.test(cls)&&
       bytesOK(ix,0,data.goods.length-1)&&(end===''||validDay(end))&&bytesOK(flags,0,63))
      if(!all.has(number))all.set(number,{number,names:new Set(),variants:new Map(),end:'',count:0})
      const item=all.get(number)
      item.count++
      item.end=item.end>end?item.end:end
      if(mark){
       item.names.add(mark)
       const norm=clean(mark)
       if(!strict.has(norm)){
        strict.set(norm,new Set())
        variants.set(norm,loose(norm))
       }
       strict.get(norm).add(item)
      }
      const k=JSON.stringify(row)
      if(!item.variants.has(k))item.variants.set(k,{mark,note,cls,ix,end,flags,positions:[]})
      item.variants.get(k).positions.push(i+2)
     }
     need(all.size===a.numbers&&[...all.values()].filter(t=>!t.names.size).length===a.unnamed)
     // A display order only. No row has legal precedence by its position in the CSV.
     const priority=v=>/исключ|приостанов/iu.test(v.note)?0:/^срок истек$/iu.test(v.note)?1:v.note?2:3
     for(const item of all.values()){
      item.views=[...item.variants.values()].sort((x,y)=>y.end.localeCompare(x.end)||priority(x)-priority(y)||x.positions[0]-y.positions[0])
      delete item.variants
     }
     return {all,strict,variants,goods:data.goods,unnamed:a.unnamed}
    }
    let cache=null,waiting=null
    async function obtain(report){
     need(await globalThis.assetCheck27)
     const a=basic(report)
     if(cache?.pin===a.sha256)return cache
     if(waiting?.pin===a.sha256)return waiting.job
     const job=(async()=>{
      const packed=await bytesFor(a)
      need(packed.length===a.bytes&&packed[0]===31&&packed[1]===139)
      const digest=await crypto.subtle.digest('SHA-256',packed)
      need(Array.from(new Uint8Array(digest),u=>u.toString(16).padStart(2,'0')).join('')===a.sha256)
      const raw=await bounded(new Blob([packed]).stream().pipeThrough(new DecompressionStream('gzip')),cap)
      const data=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(raw))
      return {pin:a.sha256,...build(data,a)}
     })()
     waiting={job,pin:a.sha256}
     try{cache=await job;return cache}
     finally{if(waiting?.job===job)waiting=null}
    }
    function look(db,q,how='name'){
     const needle=clean(q),match=loose(needle)
     if(!needle)return {type:'blank',items:[]}
     const order=(a,b)=>b.end.localeCompare(a.end)||a.number.localeCompare(b.number)
     const number=needle.replace(/\s/g,'')
     if(how==='number'||(how==='auto'&&number.includes('/')&&/^\d{5}\//.test(number))){
      if(!/^\d{5}(?:\/[0-9A-ZА-Я/-]{0,24})?$/u.test(number))return {type:'format',items:[]}
      const exact=db.all.get(number)
      if(exact)return {type:'number',items:[exact]}
      const items=[...db.all.values()].filter(x=>x.number.startsWith(number)).sort(order)
      // Do not silently substitute letters or report a malformed query as a missing registration.
      if(!items.length&&number.length>5&&!numberPattern.test(number))return {type:/[A-Z]/u.test(number)?'letters':'format',items:[]}
      return {type:'prefix',items}
     }
     const same=[...(db.strict.get(needle)||[])].sort(order)
     const possible=new Set()
     if(match.length>=3)for(const [k,v] of db.variants){
      if(k===needle||!v||!(v.includes(match)||v.length>=4&&match.includes(v)))continue
      for(const x of db.strict.get(k))if(!db.strict.get(needle)?.has(x))possible.add(x)
     }
     return {type:'text',items:same.concat([...possible].sort(order)),strong:same.length}
    }
    function reason(item){
     const v=item.views
     const b=v.some(x=>/исключ/i.test(x.note.toLowerCase()))
     const p=v.some(x=>/приостанов/.test(x.note.toLowerCase()))
     const end=item.end
     if(b||p)return (b?'Есть отметка об исключении':'Есть отметка о приостановке')+
       (b&&p?' и приостановке':'')+'. Сверьте все строки.'
     if(v.some(x=>!x.end))return 'Есть строки без даты. Уточните срок в ФТС.'
     if(end&&end<today())return 'Последний срок в файле прошёл. Проверьте продление.'
     return end?'Позднейшая дата в файле · '+dateLabel(end):'Срок нужно уточнить'
    }
    function viewRow(v,db){
     const list=v.positions.join(', '),goods=db.goods[v.ix]
     const alerts=[]
     if(v.flags&7)alerts.push('Поля в выгрузке могут быть сокращены.')
     if(v.flags&8)alerts.push('В CSV есть комментарий ФТС. Сверьте его в исходной записи.')
     if(v.flags&48)alerts.push('Часть текста скрыта. Откройте первоисточник.')
     return '<article class="ipRow23"><h4>'+ent(v.mark||'Без текстового обозначения')+'</h4>'+
      '<p>Срок в файле · '+(v.end?ent(dateLabel(v.end)):'нет данных')+'</p>'+
      '<p>Отметка ФТС · '+ent(v.note||'не заполнена')+'</p>'+
      '<p>МКТУ · '+ent(v.cls||'нет данных')+'</p><p>Товары · '+ent(goods||'перечень не указан')+'</p>'+
      (alerts.length?'<p class="ipAtt23">'+ent(alerts.join(' '))+'</p>':'')+
      '<small>Записи CSV · '+ent(list)+'</small></article>'
    }
    const title=item=>[...item.names].join(' · ')||'Без текстового обозначения'
    function itemHtml(item,i,kind){
     return '<details class="ipHit23" data-entry23="'+i+'"><summary>'+
      '<span class="ipType23">'+ent(kind)+' · '+ent(label(item.number))+'</span>'+
      '<strong>'+ent(title(item))+'</strong><span class="ipNum23">'+ent(item.number)+'</span>'+
      '<span>'+ent(reason(item))+'</span></summary><div class="ipParts23"></div></details>'
    }
    function showHistory(el,entry,db){
     const dest=el.querySelector('.ipParts23')
     if(dest.children.length)return
     const [a,...rest]=entry.views
     const prior=[]
     for(const key of ['исключ','приостанов']){
      const first=entry.views.find(x=>x.note.toLowerCase().includes(key))
      if(first&&first.end!==entry.end){
       const caption=key==='исключ'?'Отметка об исключении':'Отметка о приостановке'
       prior.push('<p class="ipAtt23 ipPrior23">'+caption+(first.end?' в строке с более ранним сроком до '+ent(dateLabel(first.end)):' в строке без срока')+'. Запись CSV · '+first.positions[0]+'.</p>')
      }
     }
     dest.innerHTML=prior.join('')+'<p class="ipExplain23">Строк в файле · '+entry.count+'. Одинаковые поля объединены. Порядок строк не определяет статус знака.</p>'+
      viewRow(a,db)+(rest.length?'<details class="ipPast23"><summary>Другие варианты записи · '+rest.length+'</summary>'+
      rest.map(v=>viewRow(v,db)).join('')+'</details>':'')
    }
    function sources(info){
     const a=info.stats,ref=a.ref,day=ref.edition
     const exact='https://customs.gov.ru/storage/opendata/7730176610-trois/data-'+day.replace(/-/g,'')+'T0000-structure-20150409T0000.csv'
     const url=ref.file?'https://data.gov.ru/portal-back/api/v1/storage?id='+ref.file:exact
     return '<details class="ipSources23"><summary>Источник, охват и даты</summary>'+
      '<p>Таможенный реестр объектов интеллектуальной собственности России. Открытые данные ФТС.</p>'+
      '<p>Выпуск · '+ent(dateLabel(day))+'<br>Файл получен и сверен · '+ent(dayTime(info.checked))+'</p>'+
      '<p>Строк · '+nfmt(a.rows)+'. Номеров · '+nfmt(a.numbers)+'. Без названия для поиска · '+nfmt(a.unnamed)+'.</p>'+
      '<p>МКТУ — классы товаров и услуг товарного знака. Они отличаются от кодов ТН ВЭД. Нумерация записей CSV начинается с заголовка.</p>'+
      '<div class="ipLinks23">'+linkOut(portal,'Паспорт набора')+linkOut(fts,'Реестр ФТС')+
      linkOut(url,'CSV · '+nfmt(Math.ceil(a.sourceBytes/1000000))+' МБ')+linkOut(law,'ТК ЕАЭС · глава 52')+'</div>'+
      '<small>SHA-256 исходного CSV</small><code>'+ent(a.sourceHash)+'</code></details>'
    }
    function banner(info){
     const a=info.stats
     const dated='Выпуск ФТС от '+dateLabel(a.ref.edition)
     const latest=info.latest&&info.latest>a.ref.edition?' Есть выпуск от '+dateLabel(info.latest)+'.':''
     let t=info.status==='moderation'?'При проверке выпуск от '+dateLabel(info.latest)+' был на модерации. Поиск по сохранённому файлу.':
      info.status==='review'?'Новый файл требует проверки.'+latest+' Показана сохранённая копия.':
      info.status==='unavailable'?'Источник не ответил.'+latest+' Показана сохранённая копия.':
      info.status==='retained'?'Показана сохранённая копия.':''
     if(a.ref.edition>today())t='Проверьте дату устройства. Выгрузка датирована позже.'
     else if(!t&&(a.ref.edition<today()||location.protocol==='file:'))t='Изменения после этой даты не учтены.'
     return '<div class="ipDate23"><b>'+ent(dated)+'</b>'+(t?'<span>'+ent(t)+'</span>':'')+'</div>'
    }
    function perLine(q){
     const goods=q?.goods||[],rows=new Map()
     for(let i=0;i<goods.length&&i<500;i++){
      const item=goods[i],word=String(item.brand43||'').trim()
      const key=clean(word)
      if(!rows.has(key))rows.set(key,{mark:word,positions:[],goods:[]})
      const v=rows.get(key)
      v.positions.push(i+1)
      v.goods.push({position:i+1,code:String(item.code||''),sku:String(item.sku43||''),row:String(item.row43||''),name:String(item.name||'')})
     }
     return [...rows.values()]
    }
    function groupIntro(q){
     const a=perLine(q)
     const count=a.filter(x=>x.mark).length
     return count?'Проверить марки · '+count:'Проверить товарный знак'
    }
    function action(q,kind='list'){
     return b58(kind==='list'?'marksBatch23':'marksSearch23',ic('search',17)+' '+(kind==='list'?groupIntro(q):'Товарные знаки')+' · ТРОИС','text58 marksStart23')
    }
    const advice='<p class="ipExplain23">Сравните знак, товары и документы на ввоз. Совпадение не доказывает нарушение. Отсутствие совпадений не подтверждает право на ввоз.</p>'
    const detailLabel=(result,index)=>result.type==='number'?'Номер совпал':result.type==='prefix'?'Начало номера':
     index<result.strong?'Название совпало':'Похожее написание'
    function summary(r,db){
     if(r.type==='blank')return 'Введите марку с упаковки или номер из реестра.'
     if(r.type==='letters')return 'Проверьте буквы. В номере ТРОИС обозначения ТЗ, АП и НП пишутся кириллицей.'
     if(r.type==='format')return 'Укажите первые 5 цифр или полный номер ФТС. Код ТН ВЭД здесь не подходит.'
     if(!r.items.length)return r.type==='prefix'?'Такого номера в выгрузке нет. Сверьте номер и дату в ФТС.':
      'В этой выгрузке совпадений нет. '+(db.unnamed?'Без названия для поиска · '+nfmt(db.unnamed)+' из '+nfmt(db.all.size)+'. ':'')+'Проверьте изображение и написание в ФТС.'
     if(r.type==='number')return 'Номер совпал. Откройте запись и сверьте товары.'
     if(r.type==='prefix')return 'По началу номера · '+r.items.length
     return 'Совпало по названию · '+r.strong+'   /   Похожее написание · '+(r.items.length-r.strong)
    }
    const guide='<details class="ipGuide23"><summary>Как проверить знак</summary>'+
     '<p>1. Введите надпись с товара или упаковки. Для поиска по номеру ФТС переключите поле на «Номер ТРОИС».</p>'+
     '<p>2. Сверьте знак, перечень товаров, срок и отметки по всем строкам. Проверьте изображение и правообладателя в ФТС.</p>'+
     '<p>3. Уточните основание ввоза у декларанта. Для параллельного импорта нужна отдельная проверка.</p>'+
     '<p>Поиск не учитывает регистр и лишние пробелы. От трёх знаков дополнительно ищем части названий без пробелов, пунктуации и различия е/ё. Рисунки и переводы автоматически не сравниваются.</p></details>'
    function grouped(db,groups){
     // Keep each originating position stable, including after filtering.
     const sets={exact:[],related:[],empty:[],none:[]}
     const labels={exact:'Название совпало',related:'Только похожие',empty:'Без марки',none:'Нет совпадений'}
     let missing=0
     groups.forEach((e,i)=>{
      const match=e.mark?look(db,e.mark):null
      const group=!match?'empty':match.strong?'exact':match.items.length?'related':'none'
      if(!match)missing=e.positions.length
      const count=match?match.items.length-match.strong:0
      const descr=!match?'Не указана марка':match.strong?'По названию '+match.strong+(count?' · Похожие '+count:''):
       count?'Похожие · '+count:'Нет совпадений по тексту'
      const nums=e.positions.slice(0,6).join(', ')+(e.positions.length>6?' и ещё '+(e.positions.length-6):'')
      sets[group].push('<button type="button" data-brand23="'+i+'" data-hit23="'+group+'"><strong>'+ent(e.mark||'Проверить по упаковке')+'</strong>'+
       '<span>'+ent(descr)+'</span><small>Позиции · '+ent(nums)+'</small></button>')
     })
     const names=Object.keys(sets).filter(k=>sets[k].length),count=groups.length-sets.empty.length
     const option=(key,title,n)=>'<option value="'+key+'">'+title+' · '+n+'</option>'
     const filter=groups.length>5&&names.length>1?'<select id="ipFilter23" aria-label="Показать марки из инвойса">'+
      '<option value="all">Все позиции инвойса</option>'+
      names.map(k=>option(k,k==='empty'?'Без марки, строк':labels[k],k==='empty'?missing:sets[k].length)).join('')+'</select>':''
     const last=missing%10
     const unit=missing%100>=11&&missing%100<=14?'позиций':last===1?'позиция':last>=2&&last<=4?'позиции':'позиций'
     const absent=missing?'Без марки · '+missing+' '+unit:''
     const heading=count?'Марки из инвойса · '+count+(missing?' · '+absent:''):absent
     const skip=groups.length>5?'<button type="button" class="ipSkip23">Пропустить список и перейти к поиску</button>':''
     return '<details class="ipGroups23"'+(groups.length>1?' open':'')+'><summary>'+heading+'</summary>'+
      filter+skip+'<div>'+names.map(k=>sets[k].join('')).join('')+'</div></details>'
    }
    function start(scope,db,groups,selected){
     const input=scope.querySelector('#markSearch58'),how=scope.querySelector('#marksMode23')
     const origin=scope.querySelector('#markOrigin23')
     const area=scope.querySelector('.ipResults23'),total=scope.querySelector('.ipCount23')
     const groupEl=scope.querySelector('.ipSet23'),more=scope.querySelector('.ipMore23')
     const tab=scope.querySelector('.ipControl23')
     if(groups.length)groupEl.innerHTML=grouped(db,groups)
     groupEl.querySelector('#ipFilter23')?.addEventListener('change',e=>{
      const key=e.currentTarget.value
      const pane=groupEl.querySelector('.ipGroups23 div')
      for(const row of pane.children)row.hidden=key!=='all'&&row.dataset.hit23!==key
      pane.scrollTop=0
     })
     groupEl.querySelector('.ipSkip23')?.addEventListener('click',()=>{
      groupEl.querySelector('details').open=false
      input.focus()
     })
     let result=null,n=0,debounce
     function paint(first=false){
      const a=n
      n=Math.min(n+8,result.items.length)
      if(first)area.replaceChildren()
      area.insertAdjacentHTML('beforeend',result.items.slice(a,n).map((x,i)=>itemHtml(x,a+i,detailLabel(result,a+i))).join(''))
      more.hidden=n>=result.items.length
      more.textContent='Показать ещё · '+Math.min(8,result.items.length-n)
      if(!first)area.children[a]?.querySelector('summary')?.focus()
      if(first&&result.type==='number')area.firstElementChild.open=true
     }
     function search(){
      clearTimeout(debounce)
      if(!scope.isConnected)return
      result=look(db,input.value,how.value)
      total.textContent=result.type==='blank'&&how.value==='number'?'Укажите первые 5 цифр или весь номер ТРОИС.':summary(result,db)
      n=0
      paint(true)
     }
     function describeInput(){
      const number=how.value==='number'
      tab.classList.toggle('ipByNumber23',number)
      input.placeholder=number?'Первые 5 цифр':'Текст марки'
      input.setAttribute('aria-label',number?'Номер ТРОИС':'Название марки')
     }
     function choose(g,focus){
      if(!g)return
      how.value='name'
      describeInput()
      input.value=g.mark
      origin.innerHTML='<details><summary>Позиции инвойса · '+g.positions.length+'</summary>'+
       g.goods.map(v=>'<p>'+ent([v.position+'.',v.sku,v.name,v.code,v.row?'строка '+v.row:''].filter(Boolean).join(' '))+'</p>').join('')+'</details>'
      groupEl.querySelector('details').open=false
      search()
      if(focus){
       input.focus({preventScroll:true})
       tab.scrollIntoView({block:'nearest'})
      }
     }
     area.addEventListener('toggle',e=>{
      if(e.target?.matches('details.ipHit23[open]')&&area.contains(e.target))
       showHistory(e.target,result.items[Number(e.target.dataset.entry23)],db)
     },true)
     groupEl.addEventListener('click',e=>{
      const button=e.target.closest('[data-brand23]')
      if(button)choose(groups[Number(button.dataset.brand23)],true)
     })
     more.addEventListener('click',()=>paint())
     how.addEventListener('change',()=>{
      describeInput()
      origin.replaceChildren()
      search()
     })
     input.addEventListener('input',()=>{
      clearTimeout(debounce)
      origin.replaceChildren()
      area.replaceChildren()
      more.hidden=true
      total.textContent=''
      debounce=setTimeout(search,120)
     })
     input.addEventListener('keydown',e=>{
      if(e.key==='Enter'&&!e.isComposing){e.preventDefault();search()}
     })
     scope.querySelector('.ipFind23').addEventListener('click',search)
     if(selected)choose(selected,false)
     else search()
    }
    // A dialog can stay open across a publication or a change of day.
    // Keep the status visible without re-rendering the user's input.
    const conflict=()=>location.protocol!=='file:'&&document.documentElement.dataset.iprEdition==='mismatch'
    function notice(){
     const title=dialog.querySelector('#caption58')
     if(!title)return
     let target=title.querySelector('[data-reference-notice]')
     if(!target){
      target=document.createElement('span')
      target.dataset.referenceNotice=today()
      target.setAttribute('aria-live','polite')
      target.setAttribute('aria-atomic','true')
      title.append(target)
     }
     const day=target.dataset.referenceNotice
     const offline=location.protocol!=='file:'&&document.documentElement.dataset.iprEdition==='offline'
     const text=conflict()?'Версии файлов различаются. Сохраните данные и откройте сайт заново.':
      day!==today()?(day<today()?'В Москве новый день. Сверьте дату и откройте проверку заново.':'Проверьте дату устройства.'):
      offline?'Связь с сайтом не подтверждена. Сверьте дату копии.':''
     if(target.textContent!==text)target.textContent=text
     target.style.cssText=text?'display:block;margin-top:5px;color:#7e4000;background:#fff3dd;padding:5px 7px;border-radius:5px;font-weight:600;font-size:14px;line-height:1.35;overflow-wrap:anywhere':'display:none'
    }
    const redraw=()=>{if(dialog.open&&dialog.querySelector('[data-reference-notice]'))notice()}
    for(const event of ['ipro:edition','ipro:roll-day'])document.addEventListener(event,redraw)
    function open(k,b){
     let rows=[],chosen=null
     if(k!=='marksSearch23'){
      if(!own?.q||ask||warning||loading||!still58()||!Array.isArray(own.q.goods)||
         !own.q.goods.length||own.q.goods.length>500){
       flash('Сначала проверьте инвойс. Марку можно найти и в разделе «Товар и код».')
       return
      }
      const line=k==='marksRow23'?Number(b.dataset.n):null
      if(line!==null){
       if(!Number.isSafeInteger(line)||line<1||line>own.q.goods.length)return
       const one=own.q.goods[line-1]
       chosen=perLine({goods:[one]})[0]
       chosen.positions[0]=chosen.goods[0].position=line
       rows=[chosen]
      }else{
       rows=perLine(own.q)
       chosen=rows.length===1?rows[0]:null
      }
     }
     modal58('Товарные знаки · ТРОИС','<section class="ipPanel23" aria-busy="true">'+
      '<p role="status">Сверяем файл ФТС…</p></section>')
     notice()
     const scope=dialog.querySelector('.ipPanel23')
     Promise.resolve().then(async()=>{
      const info=source(),db=await obtain(info)
      if(!scope.isConnected||!dialog.open)return
      scope.innerHTML=banner(info)+'<div class="ipSet23"></div><div class="ipControl23">'+
       '<select id="marksMode23" aria-label="Искать по"><option value="name">Марка</option><option value="number">Номер ТРОИС</option></select>'+
       '<input id="markSearch58" type="search" maxlength="120" placeholder="Текст марки" aria-label="Название марки" autocomplete="off" spellcheck="false">'+
       '<button class="ipFind23" type="button">Найти</button></div>'+
       '<div id="markOrigin23"></div><p class="ipCount23" aria-live="polite" role="status"></p>'+advice+
       '<div class="ipResults23"></div><button type="button" class="ipMore23" hidden>Показать ещё</button>'+
       guide+sources(info)
      start(scope,db,rows,chosen)
      scope.setAttribute('aria-busy','false')
     }).catch(()=>{
      if(!scope.isConnected)return
      scope.setAttribute('aria-busy','false')
      scope.innerHTML='<p role="alert">Файл ТРОИС не удалось получить или проверить. Поиск не выполнен.</p>'+
       '<div class="ipLinks23">'+linkOut(fts,'Реестр ФТС')+linkOut(portal,'Открытые данные ФТС')+'</div>'+
       '<button type="button" class="ipTry23">Попробовать снова</button>'
      scope.querySelector('.ipTry23').addEventListener('click',()=>open(k,b))
     })
    }
    return {open,action,bytesFor,bounded,linkOut,validDay,nfmt,notice,conflict}
   })()
