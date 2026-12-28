 // The dated reading list is data reviewed before packaging. It never uses an invoice,
 // a later server response or any rule engine. All external navigation is intentional.
 function readingGuide(body){
  const previous=body.querySelector('.iprReading')
  const box=el('details',null,'iprPortal iprReading')
  const field=(tag,t,token,extra)=>{
   const x=el(tag,t,extra)
   x.dataset.iprNode='reading-'+token
   if(tag==='button')x.type='button'
   return x
  }
  const heading=field('summary','Поиск акта по товару','heading')
  box.append(heading)
  function build(){
   if(box.childElementCount>1||!box.open)return
   const archive=readingSource
   const watch=receipt.reserve?.readingWatch
   const codes=refStates
   const marks={S:'PDF совпал с сохранённой копией.',D:'Полученный файл отличается. Проверьте оригинал PDF.',T:'Реквизиты изменились. Сверьте акт заново.',M:'В новом указателе записи нет. Проверьте номер акта.',U:'Не удалось заново подтвердить PDF.'}
   const labels=[
    ['P','Сначала проверить'],['all','Все публикации'],['new','Январь 2027 в тексте'],
    ['none','Ранее без темы'],['edit','Поправки']
   ]
   if(watch&&watch.equal<archive.length)labels.splice(1,0,['open','Без совпадения PDF'])
   const fmtDate=v=>v.slice(8,10)+'.'+v.slice(5,7)+'.'+v.slice(0,4)
   const nrm=s=>String(s).toLowerCase().replace(/ё/g,'е').replace(/№|no\.?\s*/igu,' ').replace(/[^\p{L}\d]+/gu,' ').trim()
   const order={P:0,C:1,I:2}
   const topics={P:'Сначала проверить',C:'По ситуации',I:'Справочно'}
   const normNo=t=>t.toLowerCase().replace(/[\s–—-]/g,'').replace(/p/g,'р')
   const entries=archive.map(([id,num,at,group,page,level,topic,why,notice,alias,jan])=>{
    const title=(num.endsWith('-р')?'Распоряжение':'Постановление')+' № '+num+' от '+fmtDate(at)
    const date=id.slice(4,8)+'-'+id.slice(8,10)+'-'+id.slice(10,12)
    const key=nrm([title,at,date,fmtDate(date),id,topic,why,notice,alias,refNames.get(num)||''].join(' '))
    const prefixes=Array.from(topic.matchAll(/\b\d{4} \d{2}\b/g),m=>m[0].replace(' ',''))
    return {id,num,title,page,group,level,topic,why,notice,jan,at,date,key,prefixes}
   }).sort((a,b)=>order[a.level]-order[b.level]||a.id.localeCompare(b.id))
   const text=x=>el('p',x,'iprLine')
   const wrap=el('div',null,'iprReadForm')
   const input=field('input',null,'query')
   input.type='search';input.autocomplete='off';input.maxLength=140;input.spellcheck=false
   input.placeholder='Код, поддоны или 1757'
   const select=field('select',null,'section')
   function labeled(t,control){
    const label=el('label',t)
    label.append(control);wrap.append(label)
   }
   const group=(k,x)=>k==='all'||k==='open'&&codes.get(x.id)!=='S'||k==='P'&&x.level==='P'||k==='none'&&x.group===3||k==='edit'&&x.group===2||k==='new'&&x.jan===1
   for(const [id,name]of labels){
    const option=el('option',name+' · '+entries.filter(r=>group(id,r)).length)
    option.value=id;select.append(option)
   }
   select.value='all'
   labeled('Номер, тема или дата',input)
   labeled('Показать',select)
   select.setAttribute('aria-label','Показать группу документов')
   const clear=field('button','Сбросить','clear','iprReadBtn')
   const count=el('p',null,'iprLine')
   count.setAttribute('role','status')
   count.setAttribute('aria-live','polite')
   count.tabIndex=-1
   const list=el('div')
   count.classList.add('iprReadCount')
   const nav=el('div',null,'iprReadControls')
   const back=field('button','Назад','prev','iprReadBtn'),next=field('button','Далее','next','iprReadBtn')
   back.setAttribute('aria-label','Предыдущие документы')
   next.setAttribute('aria-label','Следующие документы')
   nav.append(back,next)
   const old=previous?.querySelector('.iprReadForm')
   let start=0
   if(old){
    input.value=old.querySelector('input').value
    select.value=old.querySelector('select').value
    start=Number(old.dataset.offset)||0
   }
   const per=4
   const intro=text('Правительство РФ · 21–28.12.2026. '+entries.length+' копий по HTTP. Ставки не изменены.')
   let more
   if(watch){
    intro.textContent='Правительство РФ · 21–28.12.2026. По HTTP совпало '+watch.equal+' из '+entries.length+' PDF. Ставки не изменены.'
    more=el('details',null,'iprAmend')
    more.dataset.iprCheck='files'
    const label=field('summary','Как проверены документы','proof')
    more.append(label,text('Сверка '+stamp(watch.at)+'. Совпало приоритетных файлов · '+watch.priority+' из '+entries.filter(r=>r.level==='P').length+'. Всего совпало страниц · '+fmt(watch.pages)+'.'),
      text('Изменились реквизиты · '+watch.modified+'. Нет в указателе · '+watch.missing+'. Отличаются файлы · '+watch.changed+'. Не завершена загрузка · '+watch.unread+'.'),
      text('Дополнительно, за пределами исходного указателя и подборки · '+watch.other+'. Они не включены в этот поиск.'),
      text('Проверка выявляет изменения. Перед расчётом нужен официальный акт с подтверждёнными сроками и условиями.'))
    if(previous?.querySelector('[data-ipr-check="files"]')?.open)more.open=true
   }
   box.append(intro)
   const warning=text('Темы составлены по распознанному тексту, возможны ошибки. Сверьте оригинал акта, дату действия и условия для вашей поставки.')
   wrap.append(clear)
   box.append(wrap,count,list,nav)
   if(more)box.append(more)
   box.append(warning)
   function show(land=false){
    const raw=input.value.trim()
    const number=/^(?:№\s*|no\.?\s*)(\d{1,5}(?:\s*[-–—]?\s*[рp])?)$/iu.exec(raw)
    const tokens=nrm(raw).split(' ').filter(Boolean)
    const dotted=/^\d{4}\.\d{2}\.\d{3}\.\d$/.test(raw)
    const digits=raw.replace(dotted?/\./g:/\s/g,'')
    const code=/^\d{6,10}$/.test(digits)
    const ref=refIndex.get(digits)
    function match(x){
     if(!group(select.value,x))return false
     if(!raw)return true
     if(!tokens.length)return false
     if(number)return normNo(x.num)===normNo(number[1])
     if(/^\d{16}$/.test(digits))return x.id===digits
     if(code)return ref&&x.id===ref.id||x.prefixes.some(p=>digits.startsWith(p))
     if(/^(?:\d\d\.\d\d\.\d{4}|\d{4}-\d\d-\d\d)$/.test(raw))return [x.date,x.at,fmtDate(x.at),fmtDate(x.date)].includes(raw)
     return tokens.every(s=>{
      if(/^\d+$/.test(s))return (' '+x.key+' ').includes(' '+s+' ')
      if(s==='p'||s==='р')return x.num.endsWith('-р')
      return x.key.includes(s.replace(/^([а-я]{5,})(?:ами|ями|ия|ие|ий|ая|ые|ое|ой|ых|ов|ы|у|а|е|и|я)$/u,'$1'))
     })
    }
    const matches=entries.filter(match)
    const n=matches.length
    if(!Number.isInteger(start)||start<0||start>=n)start=0
    wrap.dataset.offset=String(start)
    count.textContent=n?'Документы '+(start+1)+'–'+Math.min(start+per,n)+' из '+n:'Совпадений нет. Сбросьте фильтры или измените запрос. Здесь собраны публикации с 21 по 28 декабря 2026 года.'
    list.replaceChildren()
    if(!ref&&code&&n)list.append(text('Совпали первые цифры кода. Проверьте полный код, описание и область применения.'))
    for(const x of matches.slice(start,start+per)){
     const card=el('article',null,'iprReadCard')
     card.dataset.iprRef=x.id
     card.append(el('b',x.title),text(topics[x.level]+' · опубликовано '+fmtDate(x.date)))
     const value=codes.get(x.id)
     if(watch&&value!=='S'){
      const flag=el('b',marks[value]||'Не подтверждено')
      flag.style.color='#743600'
      flag.dataset.iprResult=value||'U'
      card.append(flag,text('Далее приведена архивная тема, прочитайте первоисточник.'))
     }
     if(ref&&x.id===ref.id){
      card.append(el('b',ref.name),text(pointerMessage(ref)))
     }
     card.append(text(x.topic))
     for(const hint of [x.why,x.notice])if(hint)card.append(text(hint))
     const base='https://publication.pravo.gov.ru/'
     const where=ref&&x.id===ref.id?ref.page:x.page
     const pdf=outdoor(base+'file/pdf?eoNumber='+x.id+'#page='+where,'PDF · стр. '+where)
     const url=outdoor(base+'document/'+x.id,'Публикация '+x.id)
     pdf.dataset.iprNode='reading-pdf-'+x.id
     url.dataset.iprNode='reading-page-'+x.id
     pdf.setAttribute('aria-label',x.title+' · PDF на странице '+where+' в новой вкладке')
     url.setAttribute('aria-label',x.title+' · публикация '+x.id+' в новой вкладке')
     if(value==='S'){
      const flag=text(marks.S)
      flag.dataset.iprResult='S'
      card.append(flag)
     }
     card.append(pdf,url);list.append(card)
    }
    back.disabled=start===0;next.disabled=start+per>=n;nav.hidden=n<=per
    if(land){count.focus({preventScroll:true});count.scrollIntoView({block:'start'})}
   }
   function filter(){start=0;show()}
   input.addEventListener('input',filter)
   input.addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();e.stopPropagation();show(true)}})
   select.addEventListener('change',filter)
   clear.onclick=()=>{select.value='all';input.value='';filter();input.focus()}
   back.onclick=()=>{start=Math.max(0,start-per);show(true)}
   next.onclick=()=>{start+=per;show(true)}
   show()
  }
  box.addEventListener('toggle',build)
  box.addEventListener('keydown',event=>{
   if(event.key==='Escape'&&box.open){
    event.preventDefault();event.stopPropagation();box.open=false;heading.focus()
   }
  })
  if(previous?.open){box.open=true;build()}
  return box
 }
