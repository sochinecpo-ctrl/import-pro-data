 // These views own only temporary copies. The main ledger and its exports are never edited here.
 const roleOrder='invoice packing dt spec contract china carriage freight technical permit originCert kdt dts bank payment control catalog history list foreign marks other'.split(' ')
 const roleMenu=roleOrder.map(k=>[k,roles[k]])
 const taskDocs=docs=>docs.filter(d=>!['history','foreign','list','other','marks'].includes(d.role)&&(!d.xml||d.xml.known))
 const learn='Учебные данные. Перед работой со своими файлами закройте пример.'
 const langList=[['ru','Русский'],['en','English'],['zh','中文']]
 function letters(ctx,title,textFor,slug,language=true){
  const {state,button,guard,inspect}=ctx
  const {box}=inspect(title)
  const langs=select(langList,'ru'),draft=area('','',13)
  let name
  function change(){
   name=slug+'-'+langs.value
   const t=state.drafts[name]??textFor(langs.value)
   draft.value=t||'';draft.lang=langs.value
   draft.placeholder='Нет вопросов по сопоставленным полям. Проверьте записи без пары и комплект документов.'
  }
  draft.oninput=()=>{state.drafts[name]=draft.value}
  langs.onchange=guard(change);change()
  const reset=button('Восстановить текст',()=>{delete state.drafts[name];change()})
  const download=button('Скачать текст',()=>plain((state.example?'Пример-':'')+name,(state.example?'Учебный пример\n\n':'')+draft.value),'solid127','save')
  const copy=button('Выделить текст',()=>{draft.focus();draft.select()},'flat127')
  box.append(panel('',text('Сверьте содержание и удалите лишние сведения. Текст никуда не отправляется.'),
   ...(language?[field('Язык',langs)]:[]),field('Черновик',draft),toolbar(download,copy,reset)))
 }
 function invalidate(ctx){
  ctx.state.revision++
  ctx.state.drafts={};ctx.state.previous=null
 }
 function relevantDocs(state){
  return state.docs.filter(d=>d.role!=='history'&&d.role!=='foreign'&&d.role!=='list'&&d.role!=='marks')
 }
 function actionLink(ctx,name,label='К документам'){
  return ctx.button(label,()=>ctx.navigate(name),'flat127','arrow')
 }
 function demo(ctx,n){
  const {state}=ctx,d=dossier127
  if(state.docs.length&&!state.example||state.fileFailures.length)fail('Сначала уберите свои документы из сверки. Учебные и рабочие строки хранятся отдельно.')
  const make=(role,rows,name=roles[role])=>extract127.grid(d.dossier(name,role,'пример'),rows)
  const docs=[]
  if(n===1){
   const h=['Модель','Количество','Единица','Нетто, кг','Брутто, кг','Стоимость','Валюта','Страна происхождения','Условия поставки']
   for(const [role,q,w,p,s] of [['invoice','1000','4100','25000','CIP Moscow'],['packing','1000','4150','',''],['dt','980','4100','25000','FOB Qingdao']])
    docs.push(make(role,[h,['DX118C',q,'шт','3500',w,p,p?'USD':'','CN',s]]))
  }else if(n===6){
   docs.push(make('china',[['制造商','型号','功率(W)','数量','单位'],['Deerma','DEM-TJ700S','1600 W','1200','pcs']]))
   docs.push(make('dt',[['Изготовитель','Модель','Мощность, Вт','Количество','Единица'],['Deerma','DEM-TJ700S','1500 Вт','1200','шт']]))
  }else{
   const h=['SKU','PO','Carton no','Qty','Unit','Net weight (kg)']
   const line=([p,b,q,w])=>['A-100',p,b,String(q),'pcs',String(w)]
   const a=n===4?[[50,100],[50,100]]:[[60,120],[40,80]]
   docs.push(make('invoice',[h,line(['PO-17','',...a[0]]),line(['PO-24','',...a[1]])]))
   const boxes=n===2?[['PO-17','BX-1',30,58],['PO-17','BX-2',30,60],['PO-24','BX-3',40,82]]:
    n===3?[['','BX-1',40,80],['','BX-2',28,54],['','BX-3',32,66]]:
    n===4?[['','BX-1',50,100],['','BX-2',50,100]]:
    [['','BX-1',20,40],['','BX-2',30,60],['','BX-3',50,100]]
   docs.push(make('packing',[h,...boxes.map(line)]))
  }
  state.docs=docs;state.example=true;state.sample=n;state.all=false
  invalidate(ctx);ctx.navigate('docs')
 }
 function samples(ctx){
  const {state,button,guard}=ctx
  const ex=select([['1','Модель и условия поставки'],['2','Одинаковый итог, разный вес по заказам'],
    ['3','Одна разбивка по коробкам'],['4','Несколько разбивок'],['5','Нет допустимой разбивки'],['6','Мощность в китайских документах']],String(state.sample||1))
  const run=button(state.example?'Сбросить правки':'Открыть пример',()=>demo(ctx,+ex.value))
  if(!state.example)return fold('Попробовать на примере',field('Ситуация',ex),run)
  ex.onchange=guard(()=>demo(ctx,+ex.value))
  return block('example127',field('Ситуация',ex),toolbar(run,button('Закрыть пример',()=>ctx.reset(),'flat127')))
 }
 async function addFiles(ctx,files,role,next='docs'){
  const {busy,state,navigate,tell}=ctx
  if(state.example)fail(learn)
  if(!files.length)return
  if(state.docs.length+files.length>40||[...files,...state.docs].reduce((a,f)=>a+f.size,0)>65000000)
   fail('Выберите не больше 40 файлов общим объёмом до 65 МБ. Разделите крупную сверку на части.')
  const pending=[],missed=[]
  await busy('Читаю документы…',async op=>{
   let count=state.docs.reduce((n,d)=>n+d.rows.length,0)
   for(const [i,file] of files.entries()){
    op.assert()
    op.status('Файл '+(i+1)+' из '+files.length+' · '+file.name)
    try{
     if([...pending,...state.docs].some(d=>d.name===file.name))
      fail('Файл с таким именем уже в комплекте. Переименуйте разные редакции.')
     const doc=await sources127.read(file,op,role)
     if(role&&doc.role!==role)fail('Содержимое не соответствует выбранному виду документа. Добавьте файл в разделе «Документы».')
     if(count+doc.rows.length>20000)fail('В комплекте больше 20 000 строк. Разделите сверку на части.')
     count+=doc.rows.length
     pending.push(doc)
    }catch(e){op.assert();missed.push([file.name,sources127.apiError(e)])}
    await new Promise(r=>setTimeout(r,0))
   }
  })
  state.docs.push(...pending)
  const names=new Set(files.map(f=>f.name))
  state.fileFailures=state.fileFailures.filter(x=>!names.has(x[0])).concat(missed).slice(-40)
  invalidate(ctx)
  navigate(missed.length?'docs':next)
  if(missed.length)tell('Не все документы прочитаны. Исключённые файлы перечислены ниже.','fail')
  else if(pending.length)tell('Добавлено файлов — '+pending.length+'. Сверьте типы и распознанные поля.')
 }
 function pickDocs(ctx,caption='Добавить',role=null,accept=sources127.accept,mode='solid127'){
  return ctx.fileButton(caption,files=>addFiles(ctx,files,role,ctx.state.name),accept,true,mode)
 }
 function library(ctx,info){
  return panel('',text(info),toolbar(actionLink(ctx,'docs'),ctx.state.example?ctx.button('Закрыть пример',ctx.reset):pickDocs(ctx,'Добавить документы')))
 }
 function showDocument(ctx,doc,where){
  const {state,button,guard,busy,inspect}=ctx
  const {box}=inspect(doc.name)
  let number=where?.kind==='Страница'?+where.n:1
  let line=where?.row||(['Строка','Поле XML'].includes(where?.kind)?+where.n:0)
  const choose=input(String(number),'','number'),look=block('preview127'),go=button('Открыть страницу',()=>load(+choose.value,0))
  const pages=doc.pages.length
  choose.min='1';choose.max=String(pages)
  async function load(n,hint){
   if(!Number.isSafeInteger(n)||n<1||n>pages)fail('Введите целую страницу от 1 до '+pages+'.')
   const page=doc.pages[n-1],lines=page.lines||[]
   number=n;choose.value=String(n)
   look.replaceChildren()
   if(doc.file){
    const canvas=await busy('Открываю страницу…',op=>sources127.preview(doc,n,op))
    if(canvas&&look.isConnected){
     canvas.setAttribute('role','img');canvas.setAttribute('aria-label','Оригинал · страница '+n)
     const img=block('sheet127',canvas)
     if(where?.n===n&&Array.isArray(where.box)&&where.box.length===4){
      const [left,top,w,h]=where.box.map((v,i)=>v/(i%2?page.height:page.width))
      if([left,top,w,h].every(x=>Number.isFinite(x)&&x>=0&&x<=1)){
       const mark=block('mark127')
       for(const [k,v] of [['left',left],['top',top],['width',w],['height',h]])mark.style[k]=v*100+'%'
       img.append(mark)
      }
     }
     look.append(img)
    }
   }
   if(lines.length){
    const detail=block('original127')
    const offset=Math.max(0,Math.min(hint-4,lines.length-10))
    function view(start){
     detail.replaceChildren()
     const part=lines.slice(start,start+36)
     if(start>0)detail.append(button('Предыдущие строки',()=>view(Math.max(0,start-36)),'flat127'))
     for(const [i,s] of part.entries()){
      const pos=start+i+1
      const el=block('raw127'+(pos===hint?' focus127':''),strong(pos),create('span','',s||'—'))
      if(pos===hint)el.setAttribute('aria-current','true')
      detail.append(el)
     }
     if(start+part.length<lines.length)detail.append(button('Следующие строки',()=>view(start+part.length),'flat127'))
    }
    view(offset)
    look.append(detail)
   }else if(!doc.file)look.append(text('Подробности доступны в таблице полей.'))
  }
  const pageBlock=panel(where?point(where):roles[doc.role])
  if(pages>1)pageBlock.append(toolbar(field('Страница из '+pages,choose),go))
  if(pages)pageBlock.append(look)
  box.append(pageBlock)
  const records=[]
  for(const r of [doc.base,...doc.rows]){
   for(const [k,c] of Object.entries(r.fields)){
    if(where&&(where.row||where.col)&&c.src.n!==where.n)continue
    if(where?.row&&c.src.row!==where.row)continue
    records.push(()=>[titles[k],display(k,c),point(c.src),c.reason||c.src.manual&&'Введено вручную'||'—'])
   }
  }
  if(records.length)box.append(panel('Поля',mountTable(['Поле','Значение','Где найдено','Проверить'],records,20)))
  box.append(...[...new Set(doc.warnings)].map(t=>notice(t)))
  if(!doc.xml&&!doc.bank&&doc.role!=='bank')box.append(
    toolbar(button(doc.rows.length?'Сверить и уточнить поля':'Внести поля вручную',()=>editRow(ctx,doc,where,number),'solid127')))
  if(pages)return load(number,line)
 }
 function editRow(ctx,doc,where,n=1){
  const {state,button,inspect,guard,navigate}=ctx
  const d=dossier127,{box}=inspect('Уточнить поля')
  const list=[doc.base,...doc.rows]
  const idx=list.findIndex(r=>Object.values(r.fields).some(c=>c.src===where))
  const fallback=idx<0?(doc.rows.length?1:list.length):idx
  const options=list.map((r,i)=>[String(i),i?'Позиция '+i+(id(r)?' · '+id(r):''):'Общие поля'])
  options.push([String(list.length),'Новая позиция'])
  const rowIndex=select(options,String(fallback))
  const entries=block('entry127'),keys=Object.keys(titles)
  let active
  const choice=select(keys.map(k=>[k,titles[k]]))
  function add(k,raw){
   if([...entries.children].some(v=>v.dataset.field===k))fail('Это поле уже есть в списке.')
   const x=input(raw||'')
   x.maxLength=1200
   const wrap=field(titles[k],x);wrap.dataset.field=k;entries.append(wrap)
   return x
  }
  function pick(){
   active=list[+rowIndex.value]
   entries.replaceChildren()
   const fields=active?Object.keys(active.fields):[]
   const cols=fields.length?fields:['sku','model','quantity','unit','net','gross','amount','currency','origin','terms']
   for(const k of cols)add(k,active?.fields[k]?.raw)
  }
  pick();rowIndex.onchange=guard(pick)
  const save=button('Сохранить для сверки',()=>{
   if(!active&&doc.rows.length>=5000)fail('Слишком много строк. Добавьте отдельный файл.')
   const src=source(doc.file?'Страница':'Строка',doc.file?n:(active?.src.n||doc.rows.length+1),{manual:true,path:'Введено вручную'})
   const next=d.row(active?.src||src)
   for(const el of entries.children){
    const k=el.dataset.field,v=el.querySelector('input').value
    if(!clean(v)&&!active?.fields[k])continue
    if(!clean(v))fail('Исходные поля нельзя удалять. Укажите значение или вернитесь к исходному файлу.')
    if(v===active?.fields[k]?.raw){
     if(next.fields[k])d.put(next,k,v,active.fields[k].src,true)
     else next.fields[k]=active.fields[k]
    }else{
     d.put(next,k,v,{...src,path:'Введено вручную'+(active?.fields[k]?' · было '+active.fields[k].raw.slice(0,60):'')},true)
     if(next.fields[k]?.v==null)fail('Проверьте поле «'+titles[k]+'». Укажите число без группировки или дату в формате ГГГГ-ММ-ДД.')
    }
   }
   if(!Object.keys(next.fields).length)fail('Заполните хотя бы одно поле.')
   if(active)active.fields=next.fields
   else doc.rows.push(next)
   doc.manual=true
   invalidate(ctx);navigate('docs')
   ctx.tell('Поля уточнены только в сверке. Исходный файл остался без изменений.')
  },'solid127')
  box.append(panel('',text('Изменения останутся в этом комплекте до его очистки или перезагрузки страницы. Дробную часть отделяйте запятой или точкой, без пробелов между разрядами.'),
   field('Строка документа',rowIndex),entries,toolbar(field('Другое поле',choice),button('Добавить поле',()=>add(choice.value,'').focus())),save))
 }
 function workingExample(ctx){
  const {state}=ctx
  return state.example?notice('Учебные данные. Все файлы в этом примере условные.','info'):null
 }
