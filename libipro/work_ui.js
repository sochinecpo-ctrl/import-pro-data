// Local DOM only. Handles are scoped to one opened dialog. Review state is volatile.
const preflight127=(()=>{
 const {roles,clean,key,get,day,fmt,point,display,titles,source,id,fail}=dossier127
 const panels=[
  ['docs','Документы','doc'],['declaration','ДТ и КДТ','list'],['second','Товар и код','cube'],
  ['prices','Стоимость','coins'],['payments','Оплаты','card'],['calendar','Изменения','arrows'],
  ['permits','Разрешения','shield'],['marks','Маркировка','qr'],['route','Логистика','truck']
 ]
 const symbols={
  doc:'M6 2h8l5 5v15H6zM14 2v6h5M9 13h7M9 17h5',
  list:'M5 2h14v20H5zM9 7h6M9 11h6M9 15h4',
  cube:'M3 7l9-5 9 5v10l-9 5-9-5zM3 7l9 5 9-5M12 12v10M8 4.5l9 5',
  coins:'M4 8v9c0 4 10 4 10 0V8M4 8c0-4 10-4 10 0s-10 4-10 0M4 12c0 4 10 4 10 0M14 7c5 0 6 1 6 3v8c0 1-1 2-3 2M16 13h3',
  card:'M3 5h18v14H3zM3 10h18M7 15h4',
  arrows:'M4 8h16l-4-4M20 16H4l4 4',
  shield:'M12 2 4 5v6q1 7 8 11 7-4 8-11V5zM8 11l3 3 5-6',
  qr:'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h3v3M21 14v4M14 21h2M20 21h1',
  truck:'M3 17V6h11v11H8M14 10h4l3 4v3h-2M8 18a2 2 0 1 0-4 0 2 2 0 1 0 4 0M19 18a2 2 0 1 0-4 0 2 2 0 1 0 4 0',
  lock:'M5 10h14v11H5zM8 10V7a4 4 0 1 1 8 0v3M12 14v3',
  add:'M12 4v16M4 12h16',right:'m9 5 7 7-7 7',
  eye:'M2 12q10-16 20 0-10 16-20 0M15 12a3 3 0 1 0-6 0 3 3 0 1 0 6 0',
  remove:'M4 6h16M7 6l1 15h8l1-15M9 6V3h6v3M10 10v7M14 10v7',
  warn:'M12 3 2 21h20L12 3M12 9v5M12 17v.1',
  save:'M12 3v12m-5-5 5 5 5-5M4 15v6h16v-6',
  arrow:'M5 12h14M11 5l-7 7 7 7',search:'M15 15l6 6M17 10a7 7 0 1 0-14 0 7 7 0 1 0 14 0'
 }
 const create=(tag,cls='',text)=>{
  const e=document.createElement(tag)
  if(cls)e.className=cls
  if(text!==undefined)e.textContent=text
  return e
 }
 function icon(name){
  const make=t=>document.createElementNS('http://www.w3.org/2000/svg',t)
  const svg=make('svg'),p=make('path')
  for(const [k,v] of Object.entries({viewBox:'0 0 24 24',width:'20',height:'20',fill:'none',stroke:'currentColor','stroke-width':'1.8','stroke-linecap':'round','stroke-linejoin':'round','aria-hidden':'true'}))svg.setAttribute(k,v)
  p.setAttribute('d',symbols[name==='download'?'save':name]||symbols.doc);svg.append(p)
  return svg
 }
 const block=(cls,...kids)=>{const e=create('div',cls);e.append(...kids.filter(x=>x!=null));return e}
 const stack=(...kids)=>block('stack127',...kids)
 const toolbar=(...kids)=>block('tools127',...kids)
 const text=t=>create('p','sub127',t)
 const strong=t=>create('b','',t)
 function notice(t,tone='hold'){
  const e=create('p','message127 '+tone,t)
  if(tone==='fail')e.setAttribute('role','alert')
  return e
 }
 const date=s=>day(s)?dateLabel(day(s)):'Не указана'
 const safeSize=n=>n<1000?n+' Б':n<1000000?Math.ceil(n/1000)+' КБ':(n/1000000).toFixed(1).replace('.',',')+' МБ'
 const field=(title,input)=>{
  const el=create('label','field127')
  input.setAttribute('aria-label',title)
  el.append(create('span','',title),input)
  return el
 }
 function input(value='',placeholder='',type='text'){
  const x=create('input')
  x.type=type;x.placeholder=placeholder;x.value=value;x.autocomplete='off';x.spellcheck=false
  return x
 }
 // Long multiline pastes can make the native editor lay out the whole list once per line.
 // Use one replacement, keep the selection and a one-step Undo within this field only.
 function largePaste(x){
  let memory=null,local=false
  function apply(value,from,to){
   x.value=value
   x.setSelectionRange(from,to)
   local=true
   try{x.dispatchEvent(new Event('input',{bubbles:true}))}finally{local=false}
  }
  function restore(e,redo){
   if(!memory||!e.cancelable||memory.undone!==redo)return
   const source=redo?memory.before:memory.after
   if(x.value!==source[0]){memory=null;return}
   e.preventDefault()
   memory.undone=!redo
   apply(...(redo?memory.after:memory.before))
  }
  function insert(e,raw){
   if(!e.cancelable||e.defaultPrevented||e.isComposing||x.disabled||x.readOnly||typeof raw!=='string')return
   const start=x.selectionStart,end=x.selectionEnd,old=x.value
   const text=raw.replace(/\r\n?/g,'\n')
   if(x.maxLength>=0&&old.length-end+start+text.length>x.maxLength){
    e.preventDefault()
    x.setCustomValidity('Текст не помещается целиком. Разделите список и повторите вставку.')
    x.reportValidity()
    x.setCustomValidity('')
    return
   }
   if(text.length<4096||!text.includes('\n'))return
   e.preventDefault()
   const caret=start+text.length
   memory={before:[old,start,end],after:[old.slice(0,start)+text+old.slice(end),caret,caret],undone:false}
   apply(...memory.after)
  }
  x.addEventListener('input',()=>{if(!local)memory=null})
  x.addEventListener('paste',e=>insert(e,e.clipboardData?.getData('text/plain')))
  x.addEventListener('beforeinput',e=>{
   if(e.inputType==='historyUndo'||e.inputType==='historyRedo')restore(e,e.inputType==='historyRedo')
   else if(e.inputType==='insertFromPaste'||e.inputType==='insertText')insert(e,e.data)
  })
  x.addEventListener('keydown',e=>{
   if((e.ctrlKey||e.metaKey)&&!e.altKey&&!e.isComposing&&!e.defaultPrevented){
    if(e.code==='KeyZ')restore(e,e.shiftKey)
    else if(e.code==='KeyY'&&e.ctrlKey)restore(e,true)
   }
  })
 }
 const area=(value='',example='',rows=5)=>{
  const x=create('textarea')
  x.value=value;x.rows=rows;x.placeholder=example;x.autocomplete='off';x.spellcheck=false
  largePaste(x)
  return x
 }
 function select(options,value){
  const x=create('select')
  for(const [k,t] of options)x.add(new Option(t,k))
  if(value!==undefined)x.value=value
  return x
 }
 const fold=(heading,...kids)=>{
  const el=create('details','fold127')
  el.append(create('summary','',heading),stack(...kids))
  return el
 }
 function panel(title,...kids){
  const el=create('section','box127')
  if(title)el.append(create('h3','',title))
  el.append(...kids)
  return el
 }
 const anchor=(url,name)=>{
  if(typeof url!=='string'||!/^https:\/\/(?:[a-z0-9-]+\.)*(?:eaeunion\.org|customs\.gov\.ru|data\.gov\.ru|fsa\.gov\.ru|pravo\.gov\.ru|cbr\.ru|europa\.eu|gs1\.org|bic-code\.org)(?:\/|$)/i.test(url))return text(name+' · откройте первоисточник вручную.')
  const a=create('a','link127',name+' ↗')
  a.href=url;a.target='_blank';a.rel='noreferrer noopener';a.referrerPolicy='no-referrer'
  return a
 }
 function mountTable(headers,records,batch=24,title='Сведения'){
  const container=block('tabular127')
  if(!records.length){container.append(text('Нет строк для отображения.'));return container}
  const t=create('table','grid127')
  t.setAttribute('aria-label',title);t.setAttribute('role','table')
  const th=t.createTHead().insertRow(),body=t.createTBody()
  th.setAttribute('role','row');body.setAttribute('role','rowgroup')
  for(const label of headers){const h=create('th','',label);h.scope='col';h.setAttribute('role','columnheader');th.append(h)}
  let offset=0
  const more=create('button','action127 hollow127')
  more.type='button';more.onclick=()=>draw(true)
  function draw(focus=false){
   const list=records.slice(offset,offset+batch)
   let first
   for(const item of list){
    const r=body.insertRow();r.setAttribute('role','row')
    if(!first)first=r
    const values=typeof item==='function'?item():item
    for(const [j,v] of values.entries()){
     const td=r.insertCell(),num=typeof v==='string'&&/^[+−\-\d][\d., / ₽%+-]*$/.test(v)
     td.setAttribute('role','cell');td.dataset.header=headers[j]||''
     td.append(v==null||v===''?'—':v)
     if(num)td.classList.add('num127')
    }
   }
   offset+=list.length
   more.hidden=records.length<=offset
   more.textContent='Показать ещё · осталось '+(records.length-offset)
   if(focus&&first){first.tabIndex=-1;first.focus()}
  }
  container.append(t,more);draw()
  return container
 }
 const asText=x=>String(x??'').replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f\u202a-\u202e\u2066-\u2069]/gu,' ')
 function book(name,tabs){
  const checked=tabs.map(([title,rows,sizes])=>{
   if(!rows.length||rows.length>80001)fail('Разделите сверку на несколько комплектов. В отчёте более 80 000 строк.')
   const cells=rows.map(r=>r.map(x=>{
    const s=asText(x)
    if(s.length>32000)fail('Текст одного поля превышает ограничение Excel. Сохраните его отдельно.')
    return /^\s*[=+@-]/u.test(s)&&!/^[-+]\d{1,18}([.,]\d{1,10})?$/.test(s)?"'"+s:s
   }))
   return [title,cells,sizes||cells[0].map(()=>25)]
  })
  const bytes=office31().workbook(checked,'xlsx')
  dl(name+'.xlsx',bytes,'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
 }
 function plain(name,t){
  if(!t)fail('Текст пока не подготовлен.')
  dl(name+'.txt','\ufeff'+t,'text/plain;charset=utf-8')
 }
 function model(){
  return {revision:0,docs:[],marks:'',name:'docs',all:false,example:false,personal:'',query:'',power:'',capacity:'',sample:0,
   when:'',search:'',last:'',sites:{},fileFailures:[],drafts:{},previous:null}
 }
 let state=model(),pass=0,active=null
 function cleanUp(){if(active)active.cancel?.();active=null;pass++}
 function open(context){
  cleanUp()
  const {body,live,dataReady,currentDay}=context
  body.className='workspace127'
  const status=dialog.querySelector('#messages97');status.hidden=true
  const bar=dialog.querySelector('header'),caption=bar.querySelector('#caption58')
  const back=bar.querySelector('button')
  bar.className='brand127'
  caption.replaceChildren(icon('cube'),document.createTextNode('Импорт PRO'))
  back.className='action127 flat127';back.replaceChildren(document.createTextNode('К расчёту'),icon('right'))
  back.setAttribute('aria-label','Закрыть проверку и вернуться к расчёту')
  const nav=create('nav','nav127')
  nav.setAttribute('aria-label','Разделы проверки')
  const menu=select(panels)
  menu.setAttribute('aria-label','Раздел проверки')
  menu.className='mobile127'
  const top=create('h2','title127','Проверка поставки')
  top.id='work-title127'
  top.tabIndex=-1;dialog.setAttribute('aria-labelledby',top.id)
  const sub=block('local127',icon('lock'),create('span','','Файлы остаются на устройстве'))
  const statusbar=block('status127')
  statusbar.setAttribute('role','status');statusbar.setAttribute('aria-live','polite')
  const stage=block('stage127')
  let detail=null
  const layout=block('main127',top,sub,menu,statusbar,stage)
  body.append(nav,layout)
  function tell(s,tone){
   if(!live())return
   statusbar.replaceChildren()
   if(s)statusbar.append(notice(s,tone||'info'))
  }
  function message(e){
   if(!live()||e?.name==='AbortError')return
   const s=sources127.apiError(e)
   if(active){
    // A second click must not remove the running operation's Cancel button.
    statusbar.querySelector('.message127')?.remove()
    statusbar.append(notice(s,'fail'))
    return
   }
   tell(s,'fail')
   statusbar.tabIndex=-1;statusbar.focus()
  }
  function guard(fn){
   return async e=>{
    if(!live())return
    try{await fn(e)}catch(err){message(err)}
   }
  }
  function button(label,fn,style='hollow127',symbol=''){
   const el=create('button','action127 '+style)
   el.type='button';el.addEventListener('click',guard(fn))
   if(symbol)el.append(icon(symbol))
   el.append(document.createTextNode(label))
   return el
  }
  function begin(label,current){
   if(active)fail('Дождитесь окончания текущей проверки или отмените её.')
   const serial=++pass
   const op={...context,assert:()=>{if(!live()||serial!==pass||!current())throw new DOMException('Отменено','AbortError')},
    status:t=>{if(live()&&serial===pass)progress.textContent=t}}
   const progress=strong(label)
   const stop=button('Отменить',()=>{
    cleanUp();tell('Операция отменена. Уже добавленные документы сохранены.')
    top.focus()
   },'flat127')
   active=op
   statusbar.replaceChildren(toolbar(progress,stop))
   return Object.assign(op,{end:()=>{if(active===op){active=null;tell('')}}})
  }
  async function busy(s,action,current=()=>true){
   const op=begin(s,current)
   try{const result=await action(op);op.assert();return result}
   catch(e){if(pass&&live()&&active===op&&current())throw e;throw new DOMException('Отменено','AbortError')}
   finally{op.end()}
  }
  function navigate(k,focus=true){
   detail?.close(false)
   if(!live())return
   cleanUp()
   if(!panels.some(x=>x[0]===k))k='docs'
   state.name=k
   for(const el of nav.children){
    if(el.dataset.view===k)el.setAttribute('aria-current','page')
    else el.removeAttribute('aria-current')
   }
   menu.value=k;tell('')
   stage.replaceChildren()
   try{
    render[k](ctx)
   }catch(e){message(e)}
   if(focus){
    layout.scrollTop=0;body.parentElement.scrollTop=0;dialog.scrollTop=0
    top.focus({preventScroll:true})
   }
  }
  for(const [k,t,g] of panels){
   const b=button(t,()=>navigate(k),'flat127',g);b.dataset.view=k;nav.append(b)
  }
  menu.onchange=guard(()=>navigate(menu.value))
  function fileButton(caption,callback,accept=sources127.accept,multiple=true,mode='solid127',camera=false){
   const file=input('','','file');file.hidden=true;file.multiple=multiple;file.accept=accept
   if(camera)file.setAttribute('capture','environment')
   file.setAttribute('aria-label',caption)
   const btn=button(caption,()=>{file.value='';file.click()},mode,'add')
   file.addEventListener('change',guard(()=>{const files=[...file.files];file.value='';if(files.length)return callback(files)}))
   return block('picker127',file,btn)
  }
  function sourceButton(doc,where,label){
   const el=button(label||point(where),()=>showDocument(ctx,doc,where),'flat127')
   el.setAttribute('aria-label',(label||point(where))+' · Открыть источник · '+doc.name+(label?' · '+point(where):''))
   return el
  }
  const refresh=()=>navigate(state.name,false)
  const when=()=>state.when||today()
  function dayField(){
   const el=input(when(),'','date')
   el.onchange=guard(()=>{
    if(!day(el.value)){el.value=when();fail('Укажите существующую дату.')}
    state.when=el.value;refresh()
   })
   return field('Дата сверки документов',el)
  }
  function inspect(title){
   if(active)fail('Завершите текущее действие перед открытием документа.')
   const prior=document.activeElement,under=detail?.el||stage,parent=detail
   const box=block('stage127 inspect127')
   const h=create('h3','',title)
   h.tabIndex=-1
   const close=(restore=true)=>{
    if(detail?.el!==box)return
    cleanUp()
    detail=parent;box.remove();under.hidden=false;tell('')
    if(restore&&prior?.isConnected)prior.focus()
    if(!restore&&parent)parent.close(false)
   }
   detail={el:box,close}
   const back=button('Назад',()=>close(),'flat127','arrow')
   box.append(toolbar(back,h))
   under.hidden=true;layout.append(box);tell('')
   h.focus()
   return {box,close}
  }
  const cancel=e=>{
   if(!live()||!detail)return
   e.preventDefault();e.stopImmediatePropagation()
   detail.close()
  }
  // A second native cancel can be non-cancelable. Close only the open
  // layer on a key press, leaving native dismissal to the outer dialog.
  const escape=e=>{
   if(e.key!=='Escape'||e.isComposing||!live())return
   if(e.repeat){e.preventDefault();e.stopImmediatePropagation();return}
   cancel(e)
  }
  dialog.addEventListener('keydown',escape,true)
  dialog.addEventListener('cancel',cancel,true)
  const ctx={body,state,stage,top,guard,button,busy,navigate,tell,live,refresh,fileButton,sourceButton,inspect,
   dataReady,currentDay,when,dayField,reset(){
    cleanUp()
    for(const k of Object.keys(state))delete state[k]
    Object.assign(state,model());navigate('docs')
   }}
  dialog.addEventListener('close',function dismiss(){
   if(body.isConnected&&dialog.open)return
   dialog.removeEventListener('keydown',escape,true)
   dialog.removeEventListener('cancel',cancel,true)
   if(!dialog.open)cleanUp()
   dialog.removeEventListener('close',dismiss)
   if(!dialog.open)dialog.setAttribute('aria-labelledby','caption58')
  })
  navigate(state.name)
 }
 /*PANELS127*/
 const render={docs:reviewDocuments,declaration:reviewDeclaration,second:secondOpinion,prices:reviewPrices,
  payments:reviewPayments,calendar:reviewCalendar,permits:reviewPermits,marks:reviewMarks,route:reviewRoute}
 return Object.freeze({open})
})()
