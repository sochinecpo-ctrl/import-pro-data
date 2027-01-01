// Read-only state of the public release. Never read the invoice or change the active edition.
;globalThis.assetCheck27.then(verified => {
 'use strict'
 const sourceNode=document.getElementById('iproSourceReceipt')
 if(!verified || !sourceNode || !/^https?:$/.test(location.protocol))return
 const receipt=JSON.parse(sourceNode.textContent)
 if(receipt.format!=='ipro-display/1')return
 const el=(tag,txt,cls)=>{
  const x=document.createElement(tag)
  if(txt!==null)x.textContent=txt
  if(cls)x.className=cls
  return x
 }
 const css=el('style',null)
 css.textContent=[
 '.iprBox.iprBox .iprNotices{font-size:14px;text-align:left;background:#f6f9fa;border:1px solid #c9d8de;border-radius:9px;padding:0 10px;margin:10px 0}',
  ':is(#hub58,#window58,body) .iprBox.iprBox .iprReading .iprReadForm{display:grid;grid-template-columns:minmax(0,1fr);gap:6px;margin:10px 0 8px}',
 ':is(#hub58,#window58,body) .iprBox.iprBox .iprReading .iprReadForm label{margin:0;font-weight:620;font-size:14px;text-align:left}',
 ':is(#hub58,#window58,body) .iprBox.iprBox .iprReading button.iprReadBtn{border:1px solid #7193a0!important;background:#eef6f7!important;color:#15465b!important;display:inline-flex;align-items:center;justify-content:center;font-size:14px;border-radius:10px;min-height:44px}',
 ':is(#hub58,#window58,body) .iprBox.iprBox .iprReading .iprReadCount{scroll-margin-top:100px!important;margin:9px 0 5px;font-weight:700;color:#105565}',
 '@media(min-width:600px){.iprBox.iprBox .iprReading .iprReadForm .iprReadBtn{justify-self:flex-start}}',
 '.iprBox.iprBox .iprReading{padding-inline:1px;text-align:left;overflow-wrap:anywhere;line-height:1.45}',
 '.iprBox.iprBox .iprReadForm label{display:block;font-size:14px;font-weight:670;color:#234656;margin:8px 0}',
 '.iprBox.iprBox .iprReadForm :is(input,select){display:block;box-sizing:border-box;width:100%;max-width:100%;min-width:0;height:46px;font-size:16px;padding:6px 7px;border:1px solid #75909f;background:#fff;color:#153c4d;border-radius:9px;margin-top:4px}',
 '.iprBox.iprBox .iprReadForm input::placeholder{font-size:14px;color:#526979}',
 '.iprBox.iprBox .iprReadBtn{font-size:14px;min-height:44px;background:#ecf4f7;color:#163d54;border:1px solid #7796a6;border-radius:9px;padding:7px 11px;font-weight:650}',
 '.iprBox.iprBox .iprReadControls:not([hidden]){display:flex;gap:8px;flex-wrap:wrap;justify-content:space-between;margin-block:10px}',
 '.iprBox.iprBox .iprReadCard{display:block;min-width:0;color:#183e54;background:#f0f6f8;padding:10px;margin:8px 0;border-radius:8px;text-align:left;overflow-wrap:anywhere;font-size:14px}',
 '.iprBox.iprBox .iprReading :is(input,select,button,p):focus-visible{outline:3px solid #ae5000;outline-offset:1px}',
 '.iprBox.iprBox .iprReading .iprReadBtn:disabled{opacity:.65;cursor:default}',
 '.iprBox.iprBox .iprPortal{margin:6px 0;padding:0 2px;border-block:1px solid #d5e3e7}',
 '.iprBox.iprBox .iprAmend{margin:9px 0;padding:7px 9px;background:#f2f6f9;border-radius:8px;color:#193e53}',
 '.iprBox.iprBox .iprAmend>summary,.iprBox.iprBox .iprPortal>summary{display:list-item;font-weight:650;color:#184967;line-height:1.45;cursor:pointer;padding:12px 0;min-height:44px}',
 '.iprBox.iprBox .iprPortal a,.iprBox.iprBox a[data-ipr-node="ru-practice"]{display:block;min-height:44px;line-height:1.5;padding:10px 0;overflow-wrap:anywhere;color:#065675;text-decoration:underline}',
 '.iprBox.iprBox .iprPortal>summary:focus-visible,.iprBox.iprBox .iprPortal a:focus-visible,.iprBox.iprBox .iprAmend>summary:focus-visible,.iprBox.iprBox a[data-ipr-node="ru-practice"]:focus-visible{outline:3px solid #ae5000;outline-offset:2px}',
 '.iprBox.iprBox .iprNotices>summary{display:list-item;font-weight:650;color:#184967;line-height:1.45;cursor:pointer;padding:12px 0;min-height:44px}',
 '.iprBox.iprBox .iprNotices>a{display:inline-flex;align-items:center;max-width:100%;min-height:44px;letter-spacing:0;white-space:normal;color:#135374;text-decoration:underline}',
 '.iprBox.iprBox .iprNotices>summary:focus-visible,.iprBox.iprBox .iprNotices>a:focus-visible{outline:3px solid #ae5000;outline-offset:2px}',
 '.iprBox.iprBox{box-sizing:border-box;width:100%;min-width:0;max-width:100%;margin:10px 0 14px;padding:0;color:#193241;background:#fff;border:1px solid #c5d4dc;border-radius:14px;overflow:hidden;font:500 14px/1.45 system-ui,sans-serif;overflow-wrap:anywhere;text-align:left;letter-spacing:normal}',
 '.iprBox.iprBox *{box-sizing:border-box;min-width:0;line-height:1.45;overflow-wrap:anywhere}',
 '.iprBox.iprFront{max-width:690px;margin:12px auto;text-align:left}',
 '.iprBox.iprBox>summary{display:flex;align-items:center;justify-content:space-between;gap:8px;list-style:none;padding:10px 14px;font-weight:640;font-size:14px;min-height:46px;background:#edf5f6;color:#104854;cursor:pointer}',
 '.iprBox.iprBox>summary::-webkit-details-marker{display:none}',
 '.iprBox.iprBox[data-tone="hold"]>summary{background:#fff5e0;color:#703d00}',
 '.iprBox.iprBox[data-tone="lost"]>summary{background:#fff0eb;color:#882e1a}',
 '.iprBox.iprBox>summary:after{content:"+";flex:none;font-size:20px;font-weight:500;line-height:1}',
 '.iprBox.iprBox[open]>summary:after{content:"−"}',
 '.iprBox.iprBox>summary:focus-visible,.iprBox.iprBox .iprBody button:focus-visible,.iprBox.iprBox .iprBody a:focus-visible{outline:3px solid #056497;outline-offset:-4px}',
 '.iprBox.iprBox .iprBody{display:grid;gap:10px;padding:13px 14px;line-height:1.45}',
 '.iprBox.iprBox .iprBody .iprLine{margin:0;padding:0;font-size:14px;line-height:1.5;color:#294658;text-align:left}',
 '.iprBox.iprBox .iprBody .iprLine.iprFine{color:#435d6a;font-size:13px}',
 '.iprBox.iprBox .iprBody .iprList{display:grid;gap:7px;margin:0;padding:0;list-style:none}',
 '.iprBox.iprBox .iprBody .iprList li{display:block;font-size:14px;margin:0;border:0;border-top:1px solid #dce5ea;padding:7px 0 0;background:none;white-space:normal}',
 '.iprBox.iprBox .iprList b,.iprBox.iprBox .iprList span{display:block;line-height:1.5;font-size:inherit;color:inherit}',
 '.iprBox.iprBox .iprList span{color:#795015}',
 '.iprBox.iprBox .iprTools{display:flex;gap:8px 14px;align-items:center;flex-wrap:wrap}',
 '.iprBox.iprBox .iprBody a,.iprBox.iprBox .iprBody button{color:#07544e;min-height:44px;font:600 14px/1.35 system-ui,sans-serif;display:inline-flex;align-items:center;background:none;border:0;white-space:normal;border-radius:9px;padding:6px 2px;cursor:pointer;text-decoration:underline;text-underline-offset:3px}',
 '.iprBox.iprBox .iprBody button{border:1px solid #97bdb8;padding:7px 12px;text-decoration:none}',
 '@media print{.iprBox.iprBox{display:none!important}}'
 ].join('\n')
 document.head.append(css)
 const d=v=>v?v.split('-').reverse().join('.'):'нет данных'
 const stamp=v=>new Date(v).toLocaleString('ru-RU',{day:'2-digit',month:'2-digit',year:'numeric',hour:'2-digit',minute:'2-digit',timeZone:'Europe/Moscow'})+' МСК'
 const fmt=n=>new Intl.NumberFormat('ru-RU').format(n)
 const level={primary:'основной источник проверен',partial:'резерв подтверждён частично',archive:'есть только архив',review:'нужна сверка'}
 const names={classification:'Решения ФТС',tax:'Налоговые законы',gov:'Акты Правительства РФ',documents:'Документы по платежам'}
 const modes={update:'проверка источников',review:'рассмотрение изменений',redeploy:'повторная публикация',rollback:'откат'}
 const decision={published:'опубликована редакция',unchanged:'без смены редакции',review:'материалы на проверке',invalid:'публикация отклонена',blocked:'выпуск заблокирован',error:'проверка неполная',rollback:'возвращена прежняя редакция'}
 const tasks='https://github.com/sochinecpo-ctrl/import-pro-data/actions/runs/'
 let state='loading',checked=0,busy=false
 const nowDay=()=>new Date(Date.now()+10800000).toISOString().slice(0,10)

 const handStyle=el('style',null)
 handStyle.textContent=`.iprHintMobile,.iprOneLabel{display:none}
@media screen and (max-width:640px){
 #flow53.embedded58 .f-steps {padding-block:2px!important}
 #flow53.embedded58 .f-steps li>:is(button,span){flex-direction:row!important;gap:4px!important;font-size:12px!important;min-height:44px!important;padding:3px 1px!important;height:auto!important}
 #flow53.embedded58 .f-steps li>:is(button,span)>b{width:20px!important;height:20px!important;font-size:12px!important;flex:none}
 #flow53.embedded58 .f-body{padding-block-start:6px!important}
 #flow53.embedded58 .f-titleline {display:grid!important;grid-template-columns:minmax(0,1fr) auto!important;gap:4px!important;align-items:start!important;margin:0!important}
 #flow53.embedded58 .f-titleline>div {display:contents!important}
 #flow53.embedded58 .f-titleline h3{font-size:19px!important;line-height:1.16!important;grid-column:1;grid-row:1;align-self:center;margin:0!important}
 #flow53.embedded58 .f-titleline>button{grid-column:2;grid-row:1;align-self:center;font-size:14px!important;min-height:44px!important;margin:0!important}
 #flow53.embedded58 .f-titleline .v271hidemob {display:none!important}
 #flow53.embedded58 .f-titleline p{margin:0!important;line-height:1.32!important;font-size:14px!important;grid-column:1/-1;grid-row:2;}
 #flow53.embedded58.bill58 .policy27{margin:0!important}
 #flow53.embedded58.bill58 .three58{gap:5px!important}
 #flow53.embedded58.bill58 .money58 {display:grid!important;grid-template-columns:minmax(0,1fr) auto!important;align-items:center!important;align-content:start!important;gap:2px 4px!important;min-height:0!important;padding:6px 10px!important;position:relative;text-align:left}
 #flow53.embedded58.bill58 .money58>.see58{grid-column:2;grid-row:1;position:static!important;font-size:12px!important;line-height:1.2!important;padding:0!important;margin:0!important}
 #flow53.embedded58.bill58 .money58>.rLabel58{grid-column:1;grid-row:1;font-size:14px!important;line-height:1.23!important;padding:0!important;margin:0!important}
 #flow53.embedded58.bill58 .money58>:is(strong,.definition58){grid-column:1/-1;line-height:1.23!important;max-width:100%!important;margin:0!important}
 #flow53.embedded58.bill58 .money58>.definition58{font-size:13.5px!important}
 #flow53.embedded58.bill58 .money58>strong{font-size:clamp(22px,6.7vw,26px)!important}

 #flow53.embedded58 .f-body{row-gap:6px!important}
 #flow53.embedded58 .iprHintMobile{display:block;margin:0;padding:5px 7px;font-size:13px;line-height:1.2;font-weight:650;background:#fff4df;color:#734200;text-align:center;overflow-wrap:anywhere}
 #flow53.embedded58 #thumb264:not([open]) .iprOneLabel{display:block;line-height:1.25;font-size:14px;font-weight:700;color:#063d33;max-width:100%;overflow-wrap:anywhere}
 #flow53.embedded58 #thumb264:not([open]) summary:has(.iprOneLabel){flex-flow:row wrap!important;gap:3px!important;padding:8px 10px!important;font-size:13px!important;line-height:1.3}
 #flow53.embedded58 #thumb264:not([open]) .iprOneLabel{flex:0 0 100%;order:-1;text-align:left}
 #flow53.embedded58 .f-body:has(#thumb264) .f-facts{gap:4px!important}
 #flow53.embedded58 .f-body:has(#thumb264) .f-fact{padding:6px 8px!important;display:flex!important;align-items:center;flex-wrap:wrap;gap:2px 5px;justify-content:space-between}
 #flow53.embedded58 .f-body:has(#thumb264) .f-fact>*{line-height:1.32!important;white-space:normal;overflow-wrap:anywhere;min-width:0;margin:0!important}
 #flow53.embedded58 .f-body:has(#thumb264) .f-fact span{font-size:13px!important}
 #flow53.embedded58 .f-body:has(#thumb264) .f-fact:not(.big) b{font-size:15px!important}
 #flow53.embedded58 .f-body:has(#thumb264) #meta264{line-height:1.25;padding:3px 0!important;gap:3px!important;font-size:13px!important}
}

.iprNarrowTitle{display:none}
@media screen and (max-width:640px){
 #flow53.embedded58 #first58>.iprWideTitle{display:none}
 #flow53.embedded58 #first58>.iprNarrowTitle{display:inline}
 #flow53.embedded58 .landing58 #drop53{min-height:0!important;gap:6px!important;padding:14px 9px!important}
 #flow53.embedded58 .landing58 .drawing58 {width:auto!important;height:56px!important;min-height:0!important;max-width:100%!important;margin:0 0 3px!important}
 #flow53.embedded58 .landing58 #first58{font-size:clamp(20px,5.8vw,24px)!important;line-height:1.2!important}
 #flow53.embedded58 .landing58 #drop53 .f-main{margin-top:6px!important;max-width:100%}
 #flow53.embedded58 .landing58 #drop53 p{line-height:1.32!important;font-size:13.5px!important}
 #flow53.embedded58 .landing58 #startLimit272{margin-top:3px!important}
 #flow53.embedded58.bill58 .f-titleline [data-f53=edit]>span{display:block}
 #flow53.embedded58.bill58 .f-titleline [data-f53=edit]>span::first-letter{text-transform:uppercase}
 #flow53.embedded58 .f-body:has(#thumb264) .f-facts:has(>.f-fact:nth-child(5):last-child){grid-template-columns:minmax(0,.88fr) minmax(0,1.12fr)!important}
 #flow53.embedded58 .f-body:has(#thumb264) .f-fact{padding:6px!important;column-gap:3px!important}
 #flow53.embedded58 .f-body:has(#thumb264) .f-fact:not(.big) b{font-variant-numeric:tabular-nums}
 #flow53.embedded58 .money58 strong{font-variant-numeric:tabular-nums}
 #flow53.embedded58 .iprHintMobile.iprNeutral{background-color:#eef5f5;color:#284953}
}
@media screen and (max-width:640px) and (max-height:670px){
 #flow53.embedded58 .landing58 .drawing58{height:42px!important}
 #flow53.embedded58 .landing58 #drop53{padding:9px!important}
 #flow53.embedded58.bill58 .three58{gap:4px!important}
 #flow53.embedded58.bill58 .money58{padding-block:5px!important}
}

@media screen and (max-width:640px){
 #flow53.embedded58 :is(input,select,textarea,summary,button,[tabindex]){scroll-margin-block:12px 82px}
 #flow53.embedded58 #thumb264 .iprOneLabel{unicode-bidi:plaintext}
 #flow53.embedded58 .f-steps li{min-width:0}
 #flow53.embedded58 .f-titleline [data-f53=edit]>span{max-width:100%}
}
@media screen and (max-height:425px){
 #flow53.embedded58 .f-controls{position:static!important}
}
`
 document.head.append(handStyle)
 ;(()=>{
 const handheld=matchMedia('screen and (max-width:640px)')
 function title(head){
  if(head&&head.childElementCount===0&&head.textContent.trim()==='Перетащите инвойс сюда'){
   const large=document.createElement('span'),small=document.createElement('span')
   large.className='iprWideTitle'
   large.textContent=head.textContent
   small.className='iprNarrowTitle'
   small.textContent='Расчёт поставки'
   head.replaceChildren(large,small)
  }
 }
 function updateForm(){
  const form=document.querySelector('#flow53.embedded58[open]')
  if(!form)return
  const intro=form.querySelector('.landing58 #first58')
  if(intro){title(intro);return}
  const strip=form.querySelector('.f-steps')
  if(!strip||!handheld.matches)return
  const warning=document.querySelector('#status58 [data-w58="data"]')
  const label=warning?.querySelector('.summaryDay26')?.textContent
  const value=document.getElementById('status58')?.dataset?.day36||(label?[warning.querySelector(':scope > span')?.firstChild?.textContent,label].filter(Boolean).join(' · '):
    warning?.innerText.split(/\s*·\s*[a-f0-9]{7,64}\s*$/i)[0].replace(/\s+/g,' ').trim())
  let banner=form.querySelector('.iprHintMobile')
  if(!value){banner?.remove()}
  else{
   if(!banner){
    banner=document.createElement('small')
    banner.className='iprHintMobile'
    strip.after(banner)
   }
   const hide='false'
   if(banner.getAttribute('aria-hidden')!==hide)banner.setAttribute('aria-hidden',hide)
   if(banner.textContent!==value)banner.textContent=value
   banner.classList.toggle('iprNeutral',!warning.classList.contains('accent58'))
  }
  const list=form.querySelector('#thumb264')
  if(list){
   const title=list.querySelector('.sample264 strong')?.textContent.trim(),target=list.querySelector('summary')
   if(!target)return
   let one=target.querySelector('.iprOneLabel')
   if(!title){one?.remove();return}
   if(!one){
    one=document.createElement('span')
    one.className='iprOneLabel'
    one.dir='auto'
    target.append(one)
   }
   if(one.textContent!==title)one.textContent=title
  }
 }
 let frame=0
 const later=()=>{if(!frame)frame=requestAnimationFrame(()=>{frame=0;updateForm()})}
 const watch=new MutationObserver(changes=>{
  if(changes.some(m=>m.target.nodeType===1&&!m.target.closest('.iprHintMobile,.iprOneLabel')&&
      (m.target.closest('#status58,#flow53,#stage58')||m.target.matches('#hub58,#paper58,body'))))later()
 })
 watch.observe(document.body,{subtree:true,childList:true,attributes:true,attributeFilter:['data-day36']})
 handheld.addEventListener('change',later)
 updateForm()
 document.addEventListener('focusin',e=>{
  const el=e.target
  if(!(el instanceof HTMLElement)||!handheld.matches||!el.matches('#flow53.embedded58[open] .f-titleline h3'))return
  const form=el.closest('#flow53')
  updateForm()
  const offset=scrollY
  requestAnimationFrame(()=>requestAnimationFrame(()=>{
   if(el.isConnected&&document.activeElement===el&&handheld.matches&&Math.abs(scrollY-offset)<3&&!document.querySelector('dialog:modal')){
    const tip=form.querySelector('.f-steps')
    if(tip&&tip.getBoundingClientRect().top>40)tip.scrollIntoView({block:'start',behavior:'instant'})
   }
  }))
 })
})()
 function current(){
  if(state!=='valid')return state
  if(receipt.day&&(receipt.day>nowDay()||!(Date.parse(receipt.at)<=Date.now()+300000)))return 'clock'
  return receipt.date>nowDay()?'clock':'valid'
 }
 // Catalogue choices never edit shipments.
 const routeCss=el('style',null)
 routeCss.textContent=[
  ':is(#hub58,#window58,#v271body) details.iprBox[data-ipro-watch]>summary{display:flex!important;align-items:center;justify-content:space-between;gap:8px;list-style:none!important;padding:10px 13px!important;line-height:1.42;min-height:46px;font-size:14px;white-space:normal;letter-spacing:normal}',
  'details.iprBox[data-ipro-watch]>summary::-webkit-details-marker{display:none!important}',
  'details.iprBox[data-ipro-watch]>summary::marker{content:""!important}',
  'details.iprBox[data-ipro-watch]>summary::before{content:none!important}',
  ':is(#hub58,#window58,#v271body) .iprBox.iprBox .iprBody .iprLine{font-size:14px;line-height:1.5;text-align:left;letter-spacing:normal}',
  ':is(#hub58,#window58,#v271body) .iprBox.iprBox .iprBody .iprLine.iprFine{font-size:13px}',
  '[data-ipro-route].iprChoice{position:relative;min-width:0;width:100%;max-width:100%;margin:10px 0;box-sizing:border-box;padding:14px 15px 9px;border:1px solid #ecc77f;border-left:4px solid #ae5f07;border-radius:12px;grid-column:1/-1;background:#fffaef;text-align:left;color:#412d16;overflow-wrap:anywhere}',
  '[data-ipro-route].iprChoice *{box-sizing:border-box;min-width:0;text-align:left;letter-spacing:normal;white-space:normal;line-height:1.5;overflow-wrap:anywhere}',
  '[data-ipro-route].iprChoice .iprh,[data-ipro-route].iprChoice .iprt,[data-ipro-route].iprChoice .ipra,[data-ipro-route].iprChoice .iprl{display:block;padding:0;margin:0 0 7px;font:500 14px/1.5 system-ui,sans-serif;color:#4a341e;text-align:left}',
  '[data-ipro-route].iprChoice .iprh{font-weight:740;font-size:16px;color:#743d00}',
  '[data-ipro-route].iprChoice .iprl{margin-top:12px;font-weight:660}',
  '[data-ipro-route].iprChoice .ipra{font-size:14px;margin:8px 0 0;padding:8px 11px;border-radius:9px;background:#fff;border:1px solid #ead6ab;color:#402b10}',
  '[data-ipro-route].iprChoice .ipra b{display:block;color:#134c49;letter-spacing:.025em;font-size:17px;font-weight:700}',
  '[data-ipro-route].iprChoice .iprOptions{display:block;width:100%;max-width:100%;height:46px;padding:7px 26px 7px 10px;background-color:white;border:1px solid #a18356;border-radius:9px;font:500 16px/1.4 system-ui,sans-serif;color:#193241;text-overflow:ellipsis;white-space:nowrap}',
  '[data-ipro-route].iprChoice .iprLinks{display:flex;flex-wrap:wrap;gap:3px 16px;align-items:center;margin-top:4px}',
  '[data-ipro-route].iprChoice .iprLinks a{display:inline-flex;align-items:center;min-height:44px;color:#07544e;padding:6px 0;text-decoration:underline;text-underline-offset:3px;font:600 14px/1.4 system-ui,sans-serif}',
  '[data-ipro-route].iprChoice :focus-visible{outline:3px solid #056497;outline-offset:1px}',
  '#v271body:has(.v271finder>[data-ipro-route]) #v271empty>h3,#v271body:has(.v271finder>[data-ipro-route]) #v271emptycopy{display:none}',
  ':is(#hub58,#window58,#v271body) [data-ipro-route].iprChoice .iprt{margin:6px 0!important;color:#4b3a24!important;font-size:14px!important;line-height:1.47!important;font-weight:480}',
  ':is(#hub58,#window58,#v271body) [data-ipro-route].iprChoice .iprl{margin-top:10px!important;color:#403017!important;font-weight:670;font-size:14px}',
  '[data-ipro-route].iprChoice .iprOptions{margin-top:5px!important}',
  '[data-ipro-route].iprChoice .ipra+.iprt{margin-top:9px!important}',
  '#q18_name:has(+[data-ipro-route])>span{display:none}',
  '@media(max-width:420px){#hub58 .grid58 button.action58[data-w58="searchActs"]{gap:9px;padding:14px}#hub58 .grid58 button.action58[data-w58="searchActs"] .tile58{display:none}}',
  '@media print{[data-ipro-route].iprChoice{display:none!important}}'
 ].join('\n')
 document.head.append(routeCss)
 const act='https://docs.eaeunion.org/documents/463/11033/'
 const gr85='https://eec.eaeunion.org/comission/department/catr/ett/ru.2022/ru.85_2022_27.12.2026.pdf#page=123'
 const turnCode=x=>String(x||'').trim().replace(/[\s.,/-]/g,'')
 const showCode=s=>s.slice(0,4)+' '+s.slice(4,6)+' '+s.slice(6,9)+' '+s.slice(9)
 const outdoor=(url,t)=>{
  const a=el('a',t+' ↗')
  a.href=url;a.target='_blank';a.rel='noreferrer noopener';a.referrerPolicy='no-referrer'
  return a
 }
 // Match explicit queries only.
 const topic='fiber-cable'
 const displayed=new WeakMap()
 function lookupKey(input){
  const s=String(input?.value||'').slice(0,240).toLowerCase().replace(/ё/g,'е')
  if(/^(саунд[ ‑–-]?бар|sound[ -]?bar)$/.test(s.trim()))return 'soundbar'
  const code=turnCode(s)
  if(!s||/\d/.test(s)||!receipt.reserve?.tariff?.case150)return code
  const words=s.replace(/[‐‑–—-]/gu,' ').trim().replace(/\s+/g,' ').replace(/волоконно оптическ/g,'волоконнооптическ').split(' ')
  if(words.length!==2)return code
  const noun=/^кабел(ь|я|ю|и|ем|е|ей|ям|ями|ях)$/
  const kind=/^((оптоволоконн|грозозащитн)(ый|ые|ого|ых|ыми)|волоконнооптическ(ий|ие|ого|их|ими))$/
  return words.some(x=>noun.test(x))&&words.some(x=>kind.test(x))?topic:code
 }
 function condition(c){
  if(current()!=='valid')return ''
  const t=receipt.reserve?.tariff
  if(t?.case150&&(c===topic||/^854470000[019]$/.test(c)))return 'cable'
  if(t?.removed.includes(c))return 'removed'
  if(t?.added.includes(c))return 'added'
  if(t?.changed.includes(c))return 'changed'
  if(watchEdition()){
   if(refIndex.has(c))return 'reference'
   if(c===rod||isBar(c)||periodMap.has(c)||tyreCodes.has(c))return 'period'
  }
  return ''
 }
 function renderNotice(c,how){
  if(how==='reference')return pointerBox(c)
  if(how==='period')return periodBox(c)
  const q=receipt.reserve.tariff
  const box=el('section',null,'iprChoice')
  box.dataset.iproRoute=c
  const byName=c===topic
  const title=el('strong',byName?'Волоконно-оптические кабели':showCode(c),'iprh')
  box.setAttribute('aria-label',byName?'Справка об изменении кода для кабелей':'Изменения по коду '+c)
  const p=t=>box.append(el('p',t,'iprt'))
  box.append(title)
  if(how!=='cable'){
   const msg={added:'Код появился в документах ЕЭК.',removed:'В проверенных документах код отсутствует.',changed:'Изменилась запись ЕЭК.'}
   p(msg[how]+' Проверка за '+d(receipt.day)+'. Сверьте решение и дату его действия. Для нового расчёта нужна проверенная редакция.')
   box.append(outdoor('https://eec.eaeunion.org/comission/department/catr/ett/','Тариф ЕАЭС'))
   return box
  }
  const info=q.case150
  if(info.status==='disputed'){
   title.textContent='Требуется сверка документа'
   p('Решение ЕЭК № 150 не подтверждено. Сверьте документ и описание товара. Итог закрыт.')
  }else{
   if(byName){
    p('С 27.12.2026 код 8544 70 000 0 разделён. Сначала проверьте, относится ли товар к позиции 8544 70. Одного названия недостаточно.')
   }else{
    title.textContent=c.endsWith('0')?'С 27.12.2026 код разделён':'Новый код с 27.12.2026'
    p(c.endsWith('0')?'Уточните конструкцию кабеля.':'Вместо 8544 70 000 0 теперь два кода. Проверьте, подходит ли '+showCode(c)+'.')
   }
   const label=el('label','Кабель встроен в металлический грозозащитный трос или в фазный провод?','iprl')
   const opts=el('select',null,'iprOptions')
   for(const [val,label] of [['','Нужно уточнить'],['yes','Да, встроен'],['no','Нет, другой кабель']]){
    const x=el('option',label);x.value=val;opts.append(x)
   }
   label.append(opts)
   const answer=el('div',null,'ipra')
   answer.setAttribute('role','status');answer.setAttribute('aria-live','polite')
   const reply=()=>{
    answer.replaceChildren()
    if(!opts.value){
     answer.append('Попросите у поставщика описание или схему кабеля.')
     return
    }
    const number=opts.value==='yes'?'8544700001':'8544700009'
    answer.append(el('b',showCode(number)))
    answer.append((!byName&&!c.endsWith('0')&&number!==c?'Ответ расходится с запросом. ':'')+'Проверьте вариант. Поставка и расчёт не изменены.')
   }
   opts.addEventListener('change',reply)
   reply();box.append(label,answer)
   p('В перечне к постановлению № 1637 старый код. Сбор за ДТ по новым кодам требует сверки.')
   if(receipt.day!==nowDay())p('Это архивная сверка за '+d(receipt.day)+'. Проверьте изменения на нужную дату.')
   else p(info.status==='verified'?'Сверено с ЕЭК '+d(receipt.day)+'. База для расчёта от '+d(receipt.date)+'.':
                         'Показана сохранённая копия решения. Перед применением сверьте действующую редакцию.')
  }
  const refs=el('div',null,'iprLinks')
  refs.append(outdoor(act,'Решение № 150'),outdoor(gr85,'ЕТТ, стр. 123'))
  box.append(refs)
  return box
 }
 function placement(parent,code,atStart=false,after=null,term=''){
  if(!parent)return
  const how=condition(code)
  // Keep the choice only for the same query, panel and day.
  const old=displayed.get(parent)
  const same=old&&how&&old.code===code&&old.day===nowDay()&&old.term===term
  if(same&&old.view.parentNode===parent)return
  if(old&&!how&&current()!=='valid'&&old.code===code&&old.day===nowDay()&&old.term===term){
   old.view.remove()
   return
  }
  if(old){
   old.view.remove()
   displayed.delete(parent)
  }
  if(how){
   const view=same?old.view:renderNotice(code,how)
   displayed.set(parent,{code,term,day:nowDay(),view})
   if(after)after.after(view)
   else if(atStart)parent.prepend(view)
   else parent.append(view)
  }
 }
 function match(){
  for(const el of document.querySelectorAll('span[data-saved22]')){
   const signal=current()==='valid'?condition(el.dataset.saved22):current()==='loading'?'checking':'offline'
   el.dispatchEvent(new CustomEvent('ipro:check-saved',{bubbles:true,detail:[signal,receipt.reserve?.tariff?.case150?.status]}))
  }
  const by=id=>document.getElementById(id)
  const input=by('v271q')
  const key=lookupKey(input)
  const c=condition(key)
  const entry=by('codeTitle58')?.textContent
  const finder=by('lookup58')
  placement(by('directory58'),entry?turnCode(entry):lookupKey(finder),true,by('codeTitle58')?.closest('.cardname58'),finder?.value)
  if(input)placement(input.closest('.v271finder'),key,false,null,input.value)
  const resultCount=by('v271count'),message='В базе от '+d(receipt.date)+' совпадений нет'
  if(resultCount&&c&&resultCount.textContent==='Совпадений нет')resultCount.textContent=message
  else if(resultCount&&!c&&resultCount.textContent===message)resultCount.textContent='Совпадений нет'
  const quick=by('q18_name')
  if(quick)placement(quick.parentElement,turnCode(by('q18_code')?.value),false,quick)
  for(const card of document.querySelectorAll('#v271body .v271card')){
   const result=card.closest('.v271open')?.previousElementSibling?.querySelector('.v271code>span:last-child')
   const k=turnCode(result?.textContent||card.id.slice(8))
   placement(card,c&&(key===k||key===topic&&/^854470000[019]$/.test(k))?'':k,true)
  }
  const desk=by('dayDesk27')
  if(desk){
   const date=by('dayDate2758')?.value
   const k=turnCode(by('dayCode2758')?.value)
   const relevant=k===rod&&date>='2026-08-16'||audioCodes.includes(k)&&date>='2026-12-18'
   placement(desk,relevant?k:'',false,desk.querySelector('.row58'))
  }
  const heading=by('caption58')
  for(const k of [rod,...audioCodes])if(heading?.textContent==='История ставки · '+showCode(k))
   placement(heading.closest('dialog')?.querySelector('.body58>.stack58'),k,true)
  const fix=by('code56')
  if(fix)placement(fix.closest('.correct56'),turnCode(fix.value))
  printedUI()
 }
 document.addEventListener('input',e=>{
  if(['v271q','lookup58','code56','q18_code','dayDate2758','dayCode2758'].includes(e.target.id))match()
 },{passive:true})
 // Keep the printed row separate.
 /*PUBLIC-READING-GUIDE*/
 function showPublications(body,sections){
  const view=el('details',null,'iprPortal iprPrimary')
  if(body.querySelector('.iprPrimary')?.open)view.open=true
  const title=el('summary','Что удалось сверить на правовом портале')
  title.dataset.iprNode='portal'
  view.append(title)
  const p=t=>view.append(el('p',t,'iprLine'))
  p('HTTP — только для сверки архива. Новые акты требуют проверки. Ставки прежние.')
  const attach=(where,id)=>{
   if(typeof id!=='string'||!/^0001[0-9]{12}$/.test(id))return
   const a=outdoor('https://publication.pravo.gov.ru/document/'+id,'Публикация '+id)
   a.dataset.iprNode='act-'+id
   where.append(a)
  }
  const q=sections.documents
  if(q)p('Документы по платежам · совпало '+q.equal+' из '+q.total+' PDF. Отличаются '+q.changed+', не проверено '+q.unread+'.')
  for(const [key,name] of [['tax','Налоговые законы'],['gov','Акты Правительства']]){
   if(!(key in sections))continue
   const s=sections[key]
   if(!s){p(name+' · не удалось прочитать весь список.');continue}
   p(name+' · '+fmt(s.count)+' записей. Новых — '+fmt(s.added)+', с новым заголовком — '+fmt(s.modified)+', не найдено — '+fmt(s.missing)+'. Последняя публикация — '+d(s.lastDay)+'.')
   if(s.alerts){
    p('По заголовку требуют сверки — '+fmt(s.alerts)+'.'+(s.alerts>s.sample.length?' Ниже первые '+s.sample.length+'.':''))
    for(const id of s.sample)attach(view,id)
    if(key==='tax'&&watchEdition())taxGuide(view,body,s.sample)
   }
   if(s.amendments){
    const box=el('details',null,'iprAmend iprChanges')
    if(body.querySelector('.iprChanges')?.open)box.open=true
    const summary=el('summary','Поправки и приостановления · '+fmt(s.amendments))
    summary.dataset.iprNode='amend-'+key
    box.append(summary)
    box.append(el('p','Сверьте вид, дату и номер акта. По заголовку нельзя судить о применимости.'+(s.amendments>s.checkIds.length?' Показаны первые '+s.checkIds.length+'.':''),'iprLine'))
    for(const id of s.checkIds)attach(box,id)
    view.append(box)
   }
   if(s.untitled){
    const box=el('details',null,'iprAmend iprNoTitle')
    if(body.querySelector('.iprNoTitle')?.open)box.open=true
    const summary=el('summary','Тема не проверена · '+fmt(s.untitled))
    summary.dataset.iprNode='no-title-'+key
    box.append(summary)
    box.append(el('p','Есть только дата и номер. Проверьте тему по тексту акта.'+(s.untitled>s.untitledIds.length?' Показаны первые '+s.untitledIds.length+'.':''),'iprLine'))
    for(const id of s.untitledIds)attach(box,id)
    view.append(box)
   }
  }
  return view
 }
 function showNotices(body,record){
  const old=body.querySelector('.iprNotices')
  const view=el('details',null,'iprNotices')
  if(old?.open)view.open=true
  const links={...record.more,
   '11066':['АД-32 · алюминиевая посуда из Китая. Объявлено о публикации версии доклада.','https://docs.eaeunion.org/documents/166/11066/','Открыть уведомление АД-32'],
   '11142':['АД-34 · меламин из Китая. Объявлено о начале повторного расследования.','https://docs.eaeunion.org/documents/166/11142/','Открыть уведомление АД-34'],
   '11136':['Решение № 21 касается платы за обращение в Суд ЕАЭС. Она не входит в платежи за ввоз.','https://docs.eaeunion.org/documents/456/11136/','Открыть решение № 21'],
   tech:['Технологический сбор. Ссылка ФНС на приказ Минпромторга от 13.10.2026 № 5366.','https://www.nalog.gov.ru/rn77/taxation/technological_collection/','Открыть разъяснение ФНС']
  }
  const title=el('summary','Проверить документы ЕАЭС и ссылку ФНС')
  title.dataset.iprNode='control'
  view.append(title)
  const line=(s)=>view.append(el('p',s,'iprLine'))
  const count=record.group.count,topics=Object.keys(record.group.pairs),paired=topics.reduce((a,v)=>a+record.group.pairs[v].length,0)
  if(count)line('Защита рынка · отметок '+fmt(count)+'. Связано с контрольными документами — '+fmt(paired)+'. Разных документов — '+topics.length+'. Других отметок — '+fmt(count-paired)+'.')
  line('Проверка '+stamp(record.at)+'. Названия приведены по сохранённым документам. Новая ставка из этих сведений не назначается.')
  for(const [k,triple]of Object.entries(links)){
   const [text,url,name]=triple,result=record.results[k]
   const state=result==='same'?(k==='tech'?'Реквизиты на странице ФНС совпали. Текст приказа по ссылке не проверен.':'Совпали поля карточки и файл PDF.'):
      result==='cardUpdated'?'Карточка дополнена. PDF акта совпал.':
      result==='cardReview'?'Сверьте карточку. Файл акта не проверен.':
      result==='fileReview'?'PDF изменился. Сверьте текст и дату действия.':
      result==='noData'?'Источник не ответил. Требуется проверка.':'Подтвердить совпадение не удалось. Откройте источник для сверки.'
   const annotation=topics.includes(k)?' Отметок в указателях — '+record.group.pairs[k].length+'.':''
   line(text+annotation+' '+state)
   const link=outdoor(url,name)
   link.dataset.iprNode=k
   view.append(link)
  }
  return view
 }
 function details(box){
  const summary=box.firstElementChild,body=box.lastElementChild,r=receipt,kind=current(),v=r.reserve
  const snapshot=remembered(body,kind)
  const source=snapshot?.copy||body
  const list=document.createDocumentFragment()
  const p=(msg,small=false)=>list.append(el('p',msg,'iprLine'+(small?' iprFine':'')))
  const mismatch=kind==='mismatch',fresh=r.day===nowDay()&&r.date===nowDay()
  const complete=(r.outcome==='published'||r.outcome==='unchanged')&&r.passed===15
  const tone=kind==='loading'?'loading':kind!=='valid'?'lost':!fresh||!complete?'hold':'seen'
  const head=kind==='loading'?'Сверяем журнал сайта…':mismatch?'Публикация изменилась · сверить версию':
    kind==='clock'?'Проверьте дату и время устройства':kind!=='valid'?'Журнал сайта сейчас недоступен':
    r.passed===null?'Отчёт о проверке не получен':
    box.classList.contains('iprCode')?'Изменения в выпусках сайта':
    box.classList.contains('iprFront')?
     (v?.tariff?.case150?.status==='verified'&&v.tariff.gone&&v.tariff.new?'Тариф изменился. Что проверить?':
      complete&&fresh?'Какие данные проверены?':'Что проверить перед расчётом?'):
    r.passed<15?'Сверено '+r.passed+' из 15 разделов':!complete?'Требуется сверка':fresh?'Проверены все 15 разделов':'Архив проверок'
  if(summary.textContent!==head)summary.textContent=head
  box.dataset.tone=tone
  if(kind==='valid'){
   p('На сайте — расчётная база от '+d(r.date)+', редакция № '+r.release+'. Для сохранённой поставки проверьте её собственную дату.')
   if(r.day){
    if(r.deadlineAlert)p(r.deadlineAlert,true)
    p('Проверка источников · '+stamp(r.at)+' · '+decision[r.outcome]+'.'+(fresh?'':' Данные за сегодня не подтверждены.'))
    if(v?.tariff){
     const a=v.tariff
     p('По документам ЕЭК — '+fmt(a.observed)+' кодов. В расчётной базе на сайте — '+fmt(r.codes)+'.')
     if(a.new||a.gone||a.edited||a.pages){
      p('Добавлено '+fmt(a.new)+', исключено '+fmt(a.gone)+'. Других изменений в строках — '+fmt(a.edited)+'. Сменили страницу — '+fmt(a.pages)+'.',true)
      if(a.case150){
       p('Код 8544 70 000 0 разделён. Введите его в разделе «Товар и код», чтобы проверить конструкцию кабеля.')
       if(a.case150.status!=='verified')p('Решение № 150 требует отдельной сверки с ЕЭК.',true)
      }
     }
    }
    if(r.issues.length){
     const ul=el('ul',null,'iprList')
     for(const issue of r.issues){
      const li=el('li',null),extra=v?.levels[issue.key]
      li.append(el('b',issue.title),el('span',issue.reason+(extra?' · '+level[extra]:'')))
      ul.append(li)
     }
     list.append(ul)
    }
   }else p('Для этой редакции нет связанного отчёта о проверке.')
   if(v){
    const a=v.archive,c=v.comparison,f=v.federal,w=v.weekly
    if(v.watch)list.append(showNotices(source,v.watch))
    if(watchEdition())list.append(january(source))
    if(r.day>='2026-12-28')list.append(readingGuide(source))
    if(v.portal)list.append(showPublications(source,v.portal))
    list.append(el('b','Дополнительные источники по России'))
    p('Резервные сведения помогают найти изменения. Они не устанавливают ставку или льготу для конкретного товара.')
    if(v.ftsScope){
     const z=v.ftsScope
     const part=el('details',null,'iprPortal iprFTS')
     if(source.querySelector('.iprFTS')?.open)part.open=true
     const title=el('summary','ФТС · '+fmt(z.cards)+' карточек по трём сборникам')
     title.dataset.iprNode='fts-months'
     part.append(title)
     const line=t=>part.append(el('p',t,'iprLine'))
     line('ФТС · '+d(r.day)+'. Три файла без изменений, '+fmt(z.rows)+' строк. Одна пара «код и описание» — одна карточка.')
     line('Последний сборник · '+z.month.slice(5)+'.'+z.month.slice(0,4)+'. Строк — '+fmt(z.newestRows)+', кодов — '+fmt(z.codes)+', пар — '+fmt(z.newestCards)+'.')
     line('Только в более ранних файлах · '+fmt(z.cards-z.newestCards)+' карточки. По карточке нельзя установить право на ставку.')
     list.append(part)
    }
    if(c){
     const period=c.month.slice(5)+'.'+c.month.slice(0,4)
     const label='Архив ФТС за '+period+' и сборник ЕАЭС на '+d(r.day)+'. '
     p(label+(c.equal?'Совпало строк — '+fmt(c.rows)+' по '+fmt(c.codes)+' кодам. Без обоснования — '+fmt(c.missingBasis)+'.':'Выявлены расхождения. Нужна сверка оригиналов.')+' Более поздние решения эта сверка не подтверждает.')
    }
    else p('Сопоставление решений ФТС и ЕЭК пока не подтверждено.')
    if(v.nsiTime){
     const z=v.nsiTime
     if(z.ru){
      const u=z.ru,span=u.oldest===u.newest?d(u.newest):'с '+d(u.oldest)+' по '+d(u.newest)
      p('Российские записи в ЕАЭС · проверены '+d(r.day)+'. Метки изменения записей (UTC) · '+span+'.',true)
      p('Связано с кодами исходной базы · '+fmt(u.matched)+'. Разных кодов · '+fmt(u.codes)+'. Без сопоставления · '+fmt(u.held)+'. Дата изменения строки не определяет срок действия решения.')
     }
     p('Дата обновления общего сборника ЕАЭС — '+d(z.updated)+'. До и после чтения всех страниц ('+z.pages+') дата совпала. Она относится ко всем странам вместе.')
    }
    const issue=r.issues.find(z=>z.key==='classification')
    if((c||v.nsiTime?.ru)&&issue){
     const a=outdoor('https://nsi.eaeunion.org/portal/1999/passport','Российские решения в реестре ЕАЭС')
     a.dataset.iprNode='ru-practice'
     const direct=issue.state==='error'?'Новый сборник ФТС напрямую не проверен.':'Сборник ФТС требует сверки.'
     p(direct+' Перед выбором кода сверьте более поздние решения.',true)
     list.append(a)
    }
    p('Архив от '+d(a.date)+' · '+fmt(a.pdf)+' документов, '+fmt(a.pages)+' страниц. Сравнение с архивом не подтверждает полноту последующих изменений.')
    if(w)p('«Собрание законодательства РФ» № '+w.number+' от '+d(w.date)+' · совпало по реквизитам '+fmt(w.paired)+' из '+fmt(w.total)+' актов раздела IV. Заголовков с отличиями — '+fmt(w.review)+'.')
    if(f.gaps?.length)p('В списке «Парламентской газеты» есть пропуск — '+f.gaps.join(', ')+'. Сверка отдельных файлов не подтверждает полноту списка.')
    if(f.pdf)p('С архивом «Парламентской газеты» совпало '+f.same+' из '+f.pdf+' PDF.'+(v.newest?' Последняя дата в списке — '+d(v.newest)+'.':''))
    const copies=Object.values(v.taxCopies||{})
    if(copies.length)p('Законы от 28.12.2026 · в двух изданиях совпало '+copies.filter(q=>q[0]==='same'&&q[2]==='same').length+' из '+copies.length+' PDF. Сроки и условия проверьте отдельно.')
    p('Ответили дополнительные источники — '+v.signals+' из '+v.signalsTotal+'.'+(v.repeats.length?' Повторные запросы · '+v.repeats.map(stamp).join(', ')+'.':''),true)
   }
   p('Предварительный расчёт, не окончательное обязательство по ДТ. Сверьте применимость правил на дату подачи декларации.',true)
   const g=r.source
   p((g.event==='schedule'?'По расписанию':'По запросу')+' · '+modes[g.operation]+' · начало '+stamp(g.start)+'. Файлы сайта сверены '+stamp(checked)+'.',true)
  }else{
   p(kind==='loading'?'Читаем только открытые файлы программы.':
    mismatch?'Журнал и страница относятся к разным публикациям. Сохраните поставку и откройте сайт заново.':
    kind==='clock'?'Время проверки позже времени на устройстве. Проверьте часы и часовой пояс.':
    'Сведения с сайта не удалось проверить. Сохранённая поставка не изменена. Проверьте подключение и повторите сверку.')
  }
  const tools=el('div',null,'iprTools')
  const btn=el('button',busy?'Проверяем…':'Сверить журнал')
  btn.type='button'
  btn.setAttribute('aria-disabled',String(busy))
  btn.addEventListener('click',e=>{e.stopPropagation();if(!busy)check()})
  const link=outdoor(tasks+r.source.run,'Запуск страницы на GitHub')
  const health=outdoor('./status.html','Состояние источников')
  health.dataset.iprNode='status'
  tools.append(btn,link,health);list.append(tools)
  const focus=document.activeElement
  const previous=body.contains(focus)?focus?.tagName:null
  const restore=previous&&kind==='valid'&&snapshot&&focus.hasAttribute('data-ipr-waiting')
  const node=restore?snapshot.node:previous&&focus.dataset?.iprNode
  if(kind==='valid')suspendedPanels.delete(body)
  const wait=previous&&kind!=='valid'&&snapshot?.node&&(focus.dataset?.iprNode===snapshot.node||focus.hasAttribute('data-ipr-waiting'))
  body.replaceChildren(list)
  jumper(box)
  if(previous){
   const next=wait?tools.firstElementChild:node&&Array.from(body.querySelectorAll('[data-ipr-node]')).find(t=>t.dataset.iprNode===node)
   if(wait)next.setAttribute('data-ipr-waiting','')
   ;(next||(previous==='BUTTON'?btn:link)).focus({preventScroll:true})
   if(restore&&next?.type==='search'&&snapshot.range)next.setSelectionRange(...snapshot.range)
  }
 }
 function draw(){
  match()
  for(const x of document.querySelectorAll('[data-ipro-watch]'))details(x)
 }
 function mount(){
  match()
  for(const x of document.querySelectorAll('#hub58 .landing58,#window58 .v271card,#cloudBrief272,.cloud-list272')){
   const inline=x.matches('#cloudBrief272,.cloud-list272')
   if(inline&&x.matches('.cloud-list272')&&x.parentElement.querySelector('#cloudBrief272'))continue
   if(inline?x.nextElementSibling?.hasAttribute('data-ipro-watch'):x.querySelector(':scope > [data-ipro-watch]'))continue
   const box=el('details',null,'iprBox'+(x.matches('.landing58')?' iprFront':''))
   if(x.matches('.v271card'))box.classList.add('iprCode')
   if(x.id==='cloudBrief272'){
    box.dataset.when46=x.dataset.when46||''
    box.addEventListener('ipro:moment',()=>details(box))
   }
   box.setAttribute('data-ipro-watch','')
   const s=el('summary','Журнал сайта'),body=el('div',null,'iprBody')
   body.setAttribute('role','group')
   box.append(s,body)
   details(box)
   if(inline)x.after(box)
   else if(x.matches('.v271card')&&x.firstElementChild)x.firstElementChild.after(box)
   else x.append(box)
   jumper(box)
  }
 }
 const pending=new MutationObserver(mutations=>{
  if(mutations.some(m=>m.addedNodes.length&&m.target.nodeType===1&&!m.target.closest('[data-ipro-watch],[data-ipro-route]')))mount()
 })
 pending.observe(document.body,{childList:true,subtree:true})
 mount()
 const validate=async(path,expected,signal)=>{
  const url=new URL('./'+path,location.href)
  if(url.origin!==location.origin)throw Error('stop')
  const response=await fetch(url,{credentials:'omit',cache:'no-store',referrerPolicy:'no-referrer',mode:'same-origin',redirect:'error',signal})
  if(!response.ok||response.status!==200||!response.body)throw Error('offline')
  const reader=response.body.getReader(),contents=new Uint8Array(expected.bytes)
  let offset=0
  try{
   for(;;){
    const part=await reader.read()
    if(part.done)break
    if(part.value.length>contents.length-offset)throw Error('different')
    contents.set(part.value,offset);offset+=part.value.length
   }
  }finally{if(offset!==expected.bytes)await reader.cancel().catch(()=>{})}
  if(offset!==expected.bytes)throw Error('different')
  const sha=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',contents)),n=>n.toString(16).padStart(2,'0')).join('')
  if(sha!==expected.sha256)throw Error('different')
  return contents
 }
 // A manifest may match byte for byte while the device clock predates the receipt.
 function clockStatus(force=false){
  const d=document.documentElement.dataset,next=current()
  if(!force&&d.iprEdition===next)return
  d.iprEdition=next
  document.dispatchEvent(new Event('ipro:edition'))
  draw()
 }
 function checkClock(){
  if(state==='valid'&&!document.hidden)clockStatus()
 }
 async function check(quiet=false,retry=true){
  if(busy)return
  busy=true
  if(!quiet){state='loading';draw()}
  const ctrl=new AbortController(),timer=setTimeout(()=>ctrl.abort(),16000)
  try{
   const get=(path,pin)=>validate(path,pin,ctrl.signal)
   const manifest=()=>get('data/manifest.json',receipt.manifest)
   await manifest()
   const parts=[['reserve',receipt.backup],['trois',receipt.troisMeta],['eac',receipt.eacMeta],['ett-table',receipt.printedMeta],['fts-guide',receipt.guideMeta]].filter(x=>x[1])
   if(parts.length){
    await Promise.all(parts.map(([path,pin])=>get(path+'.json',pin)))
    await manifest()
   }
   if(ctrl.signal.aborted)throw Error()
   state='valid';checked=Date.now()
  }catch(err){
   state=err?.message==='different'?'mismatch':'offline'
   if(retry&&ctrl.signal.aborted)setTimeout(()=>{if(state==='offline'&&!document.hidden)check(true,false)},1200)
   ctrl.abort()
  }finally{
   clearTimeout(timer);busy=false
   clockStatus(true)
  }
 }
 document.addEventListener('ipro:poll',()=>check(true))
 document.addEventListener('ipro:roll-day',()=>clockStatus(true))
 document.addEventListener('visibilitychange',checkClock)
 window.addEventListener('focus',checkClock)
 window.setInterval(checkClock,30000)
 document.addEventListener('visibilitychange',()=>{if(!document.hidden&&Date.now()-checked>300000)check(true)})
 window.addEventListener('pageshow',e=>{if(e.persisted)check()})
 check()
})
