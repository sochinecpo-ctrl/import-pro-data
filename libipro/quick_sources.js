 // These in-page shortcuts operate only inside the open update dialog.
 // Re-resolve each destination after a manifest refresh. Nothing is sent.
 const shortcutStyle=el('style',null)
 shortcutStyle.textContent=[
  '#window58 #cloudPanel272 .iprShortcuts{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:7px;margin:2px 0 1px;min-width:0}',
  '#window58 #cloudPanel272 .iprShortcuts button,#window58 #cloudPanel272 .iprReturn{box-sizing:border-box;display:flex;align-items:center;gap:8px;min-height:46px;padding:8px 10px;text-align:left;border-radius:10px;background:#f3f8f8;color:#104b50;border:1px solid #bad6d2;white-space:normal;min-width:0;font:650 14px/1.35 system-ui,sans-serif;cursor:pointer;overflow-wrap:anywhere}',
  '#window58 #cloudPanel272 .iprShortcuts :is(button:only-child,button[data-jump="acts"]){grid-column:1/-1}',
  '#window58 #cloudPanel272 .iprShortcuts button[data-jump="acts"]{background:#eaf6f2;color:#005941}',
  '#window58 #cloudPanel272 .iprShortcuts [data-jump="acts"]:after{content:"›";margin-left:auto;font:500 21px/1 system-ui,sans-serif}',
  '#window58 #cloudPanel272 .iprShortcuts svg{flex:0 0 19px;width:19px;height:19px}',
  '#window58 #cloudPanel272 .iprReturn{min-height:44px;padding:8px 0;justify-content:flex-start;background:transparent;color:#00614f;border:0;margin:0;scroll-margin-top:12px}',
  '#window58 #cloudPanel272 :is(.iprShortcuts button,.iprReturn):focus-visible{outline:3px solid #0b6482;outline-offset:1px}',
  '#window58 #cloudPanel272 .iprShortcuts button:hover{background:#dcefeb;border-color:#729f96}',
  '#window58 #cloudPanel272 .iprShortcuts button[aria-disabled=true]{background:#eff2f3;color:#475d68;cursor:wait}',
  '#window58 #cloudPanel272 .iprShortcuts[hidden]{display:none}',
  '@media(min-width:740px){#window58 #cloudPanel272 .iprShortcuts.iprTrio{grid-template-columns:1.6fr 1fr 1fr}#window58 #cloudPanel272 .iprShortcuts.iprTrio button[data-jump="acts"]{grid-column:auto}#window58 #cloudPanel272 .iprShortcuts.iprTrio button[data-jump="acts"]:after{display:none}}'
 ].join('\n')
 document.head.append(shortcutStyle)
 const compactVersion=el('style',null)
 compactVersion.textContent=[
  '#window58 #cloudPanel272 .iprVersion{border:0;padding:0;margin:0;background:transparent;color:#174252;min-width:0;text-align:left;font:500 14px/1.45 system-ui,sans-serif}',
  '#window58 #cloudPanel272 .iprVersion>summary{display:flex;align-items:center;gap:7px;min-height:44px;cursor:pointer;padding:0;margin:0;font:650 14px/1.35 system-ui,sans-serif;border-top:1px solid #d9d7cb;background:none;color:#134759;list-style:none}',
  '#window58 #cloudPanel272 .iprVersion>summary::-webkit-details-marker{display:none}',
  '#window58 #cloudPanel272 :is(.iprVersion,.iprBox,.iprBox details)>summary:after{content:"";transform:rotate(45deg);margin:0 6px 3px auto;border-right:2px solid currentColor;border-bottom:2px solid currentColor;width:8px;height:8px;flex:0 0 8px}',
  '#window58 #cloudPanel272 :is(.iprVersion,.iprBox,.iprBox details)[open]>summary:after{content:"";transform:rotate(225deg);margin:3px 6px 0 auto}',
  '#window58 #cloudPanel272 .iprBox details>summary{display:flex;gap:10px;align-items:center}',
  '#window58 #cloudPanel272 .cloud-hero272>p{text-wrap:balance}',
  '#window58 #cloudPanel272 .iprVersion>summary:focus-visible{outline:3px solid #006183;outline-offset:1px}',
  '#window58 #cloudPanel272 .iprVersion code{box-sizing:border-box;display:block;margin-top:7px;padding:8px;border-radius:7px;white-space:normal;word-break:break-all;font:500 13px/1.45 ui-monospace,monospace;user-select:all;-webkit-user-select:all;background:white;color:#173b49}',
  '#window58 #cloudPanel272 .cloud-hero272>span[hidden]{display:none}'
 ].join('')
 document.head.append(compactVersion)
 const panels=new WeakMap()
 function versionInfo(hero){
  const number=hero.querySelector(':scope >span')
  const r=receipt
  const original='Расчёты на '+d(r.date)+' · '+r.edition.slice(0,10)
  if(!number||number.textContent!==original||!/^[a-f0-9]{64}$/.test(r.edition))return
  const msg=hero.querySelector(':scope>p')
  let keep=panels.get(hero)
  if(current()!=='valid'){
   if(keep){
    keep.view.remove()
    number.hidden=false
    if(msg&&keep.last===msg.textContent)msg.textContent=keep.text
    panels.delete(hero)
   }
   return
  }
  if(keep)return
  const view=el('details',null,'iprVersion')
  const title=el('summary','База от '+d(r.date)+' · № '+r.release)
  title.setAttribute('aria-label',title.textContent+'. Сверить версию базы')
  view.append(title,el('div','Чтобы сравнить две поставки, сверьте полный номер базы. Даже в один день могут выйти разные редакции. Контрольная сумма SHA-256 этой базы на сайте'),el('code',r.edition))
  const info={view,text:msg?.textContent}
  number.hidden=true
  number.after(view)
  const offline=r.issues.filter(i=>i.reason==='нет ответа').length
  const verify=r.issues.filter(i=>i.reason==='сверить изменения').length
  if(msg&&offline+verify===r.issues.length&&r.passed+r.issues.length===15&&
     msg.textContent==='Требуют внимания · '+r.issues.length+' из 15. Проблемные источники показаны первыми.'){
    const p=[r.passed+' из 15 без замечаний.']
    if(offline)p.push('Без ответа — '+offline+'.')
    if(verify)p.push('Сверить изменения — '+verify+'.')
    msg.textContent=info.last=p.join(' ').replace(/— (\d+)/g,'—\u00a0$1')
  }
  panels.set(hero,info)
 }
 const shortcuts=[
  ['acts','.iprReading','Найти акт по товару','M16 16l5 5M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0'],
  ['dates','.iprJanuary','Сроки','M4 5h16v16H4zM4 10h16M8 3v4m8-4v4M8 14h2m4 0h2M8 17h2'],
  ['papers','.iprPrimary','Акты РФ','M5 3h9l5 5v13H5zM14 3v6h5M9 13h6M9 17h5']
 ]
 function symbol(d){
  const icon=document.createElementNS('http://www.w3.org/2000/svg','svg')
  const line=document.createElementNS('http://www.w3.org/2000/svg','path')
  for(const [k,v]of Object.entries({viewBox:'0 0 24 24',fill:'none',stroke:'currentColor','stroke-width':'1.8','stroke-linejoin':'round','stroke-linecap':'round','aria-hidden':'true',focusable:'false'}))icon.setAttribute(k,v)
  line.setAttribute('d',d);icon.append(line)
  return icon
 }
 function revealAt(node,focus){
  const panel=node.closest('.body58'),dialog=node.closest('dialog[open]')
  if(!panel||!dialog||!node.isConnected||!focus.isConnected)return
  const scroll=panel.scrollHeight>panel.clientHeight+1&&/^(auto|scroll)$/.test(getComputedStyle(panel).overflowY)?panel:dialog
  focus.focus({preventScroll:true})
  const rim=Math.max(scroll.getBoundingClientRect().top,dialog.querySelector(':scope>header')?.getBoundingClientRect().bottom||0)
  const y=scroll.scrollTop+node.getBoundingClientRect().top-rim-8
  scroll.scrollTo({top:Math.max(0,y),behavior:'instant'})
 }
 function jumper(box){
  if(!box.isConnected||box.parentElement?.id!=='cloudPanel272')return
  const wrap=box.parentElement,hero=wrap.querySelector(':scope >.cloud-hero272')
  if(!hero)return
  versionInfo(hero)
  filterSources(wrap)
  let nav=wrap.querySelector(':scope >.iprShortcuts')
  if(!nav){
   nav=el('nav',null,'iprShortcuts')
   nav.hidden=true
   nav.setAttribute('aria-label','Разделы журнала')
   hero.after(nav)
  }
  if(current()!=='valid'){
   if(current()!=='loading')nav.hidden=true
   for(const item of nav.children)item.setAttribute('aria-disabled','true')
   return
  }
  const options=shortcuts.filter(([,target])=>box.querySelector(target))
  const key=options.map(v=>v[0]).join('-')
  nav.hidden=!key
  if(!key)return
  const before=nav.querySelector(':focus')?.dataset.jump
  nav.replaceChildren()
  nav.classList.toggle('iprTrio',options.length===3)
  for(const [id,selector,label,icon]of options){
   const trigger=el('button',label)
   trigger.prepend(symbol(icon));trigger.type='button'
   trigger.dataset.jump=id
   if(id==='dates')trigger.setAttribute('aria-label','Сроки и изменения в январе 2027 года')
   if(id==='papers')trigger.setAttribute('aria-label','Акты РФ и проверка на правовом портале')
   trigger.addEventListener('click',event=>{
    event.stopPropagation()
    const part=box.querySelector(selector)
    if(!part||current()!=='valid'||!wrap.closest('dialog[open]'))return
    box.querySelector('.iprReturn')?.remove()
    const opened=box.open
    box.open=true
    part.open=true
    const back=el('button','↑  К разделам','iprReturn')
    back.type='button'
    back.dataset.iprNode='up-'+id
    part.before(back)
    back.addEventListener('click',e=>{
     e.stopPropagation()
     const real=nav.querySelector('[data-jump="'+id+'"]')
     if(!real)return
     if(!opened)box.open=false
     revealAt(nav,real)
     back.remove()
    })
    const summary=part.querySelector(':scope >summary')
    revealAt(back,summary)
   })
   nav.append(trigger)
   if(before===id)trigger.focus({preventScroll:true})
  }
 }
