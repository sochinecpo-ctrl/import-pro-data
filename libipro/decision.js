   // A compact decision for the selected date. Dates of unsuccessful checks
   // remain evidence, not a second date offered as an alternative calculation.
   const basis98=(()=>{
    const get=(s,root=document)=>root?.querySelector(s)
    const tag=(name,cls='',text='')=>{
     const t=document.createElement(name)
     if(cls)t.className=cls
     if(text)t.textContent=text
     return t
    }
    const date=d=>Contract98.iso(d)?dateLabel(d):''
    const words=(el,value)=>{if(el&&el.textContent!==value)el.textContent=value}
    const off=(el,b)=>{if(el)el.classList.toggle('covered98',!!b)}
    function link(a,label=a.label){
     const t=tag('a','out98',label)
     t.setAttribute('target','_blank')
     t.rel='noreferrer noopener'
     t.href=a.href
     t.setAttribute('aria-label',label+'. Откроется в новой вкладке')
     return t
    }
    const mark=(q,extra)=>DayRates34.status98(q,extra)
    const key=c=>[c.day,c.base,c.checked,c.checkId,c.revisionId,c.blockerId,c.cause,c.bankDay].join('|')
    function trail(c){
     const panel=tag('span','facts98')
     const base=date(c.base)
     const match=base&&c.checked===c.base&&c.base===c.day
     const head=match&&c.confirmed?'Ставки проверены на '+base:
       base?'Последняя редакция базы от '+base:'Дату базы подтвердить не удалось'
     panel.append(tag('span','',head+'.'))
     if(!match||!c.confirmed)panel.append(tag('span','',
       c.checked?'Проверка от '+date(c.checked)+(c.checked===c.base?' совпадает по дате с базой.':' не подтверждает эту редакцию.'):
       'Нет подтверждения проверки на сайте.'))
     if(c.bankDay)panel.append(tag('span','','Курс ЦБ действует с '+date(c.bankDay)+'.'))
     else if(!c.confirmed)panel.append(tag('span','','Курс для расчёта не применён.'))
     return panel
    }
    function more(c){
     const b=tag('details','history98')
     b.append(tag('summary','',c.blockers.length>1?'Другие причины':'Даты проверки'),trail(c))
     for(const id of c.blockers.slice(1)){
      const secondary=tag('div','secondary98')
      secondary.append(tag('span','',id.cause+' '+id.next),link(id))
      b.append(secondary)
     }
     return b
    }
    function place(host,c,kind,replace=false){
     const main=c.blockers[0]
     if(!host||!main)return
     let view=get(':scope > .decision98',host)
     const signature=kind+'|'+key(c)+'|'+c.blockers.map(a=>a.blockerId).join()
     if(view?.dataset.receipt98===signature)return
     const node=tag('div','decision98')
     node.dataset.receipt98=signature
     node.dataset.blocker98=main.blockerId
     node.dataset.signal96=main.status==='ERROR'?'error':'closed'
     const stamp=date(c.day)
     const lead=kind==='vehicle'?'Утильсбор':kind==='sample'?'Итог примера':'Итог'
     const state=kind==='vehicle'?'недоступен':'закрыт'
     const title=lead+(stamp?' на '+stamp:'')+' '+state
     const line=tag('div','answer98')
     line.append(tag('b','state98',title),tag('span','cause98',main.cause+' '+main.next))
     const actions=tag('div','options98')
     actions.append(link(main),more(c))
     node.append(line,actions)
     const focused=view?.contains(document.activeElement)
     const expanded=get('details',view)?.open
     if(expanded)get('details',node).open=true
     if(view)view.replaceWith(node)
     else if(replace)host.replaceChildren(node)
     else host.prepend(node)
     if(focused)get('summary',node).focus({preventScroll:true})
    }
    function clear(host){get(':scope > .decision98',host)?.remove()}
    function home(message){
     const c=mark({date:today()})
     if(!message||!c.blockerId)return
     const a=c.blockers[0]
     const p=get(':scope>p',message)
     if(p&&p.dataset.receipt98!==key(c)){
      p.replaceChildren(tag('span','',a.cause+' '+a.next),trail(c),link(a))
      p.dataset.receipt98=key(c)
     }
    }
    function invoice(){
     if(!own||!root.open)return
     const shell=get('.callout58[data-hold13],.callout58[data-day-hold35]',root)
     const c=mark(own.q)
     const blocked=!!(shell&&c.blockerId)
     const hint=get('.iprHintMobile',root)
     if(hint)off(hint,blocked&&/итог закрыт|Учебный пример|Архив ·/i.test(hint.textContent))
     if(!blocked)return
     const wrap=get(':scope > div:first-child',shell)
     if(!wrap)return
     const type=shell.hasAttribute('data-hold13')
     const sample=!!(own.demo||own.learn58)
     if(type)words(get('button[data-w58="toIssue"]',shell),'Разобрать позицию')
     const t=type?get(':scope > b',wrap):null
     const row=t?.textContent.split(' · ').slice(1).join(' · ')
     // Position and code remain attached to the original line.
     if(type&&row&&!wrap.dataset.line98)wrap.dataset.line98=row
     if(type&&c.blockerId==='notes'){
      const original=get(':scope > p',wrap)
      if(original&&!wrap.dataset.note98)wrap.dataset.note98=original.textContent
     }
     place(wrap,c,sample?'sample':'invoice',true)
     const header=get('.state98',wrap)
     if(wrap.dataset.line98&&header&&!get('.position98',wrap))
       header.after(tag('span','position98',wrap.dataset.line98))
     if(wrap.dataset.note98&&!get('.note98',wrap))get('.history98',wrap)?.append(tag('span','note98',wrap.dataset.note98))
     const f=get('#dates61',root)
     const old=f?.closest('.fileDates96')
     if(old)off(old,f.childElementCount===1&&/^Дата ДТ /.test(f.textContent))
     const action=get('[data-w58="settings"]',shell)
     if(action)words(action,'Курсы и параметры')
     const basis=get('#basis26',root)
     if(basis)off(basis,!!date(c.day)&&basis.textContent.trim()==='На '+date(c.day)+' итог закрыт')
    }
    function sameIssue(s,c){
     const text=(s||'').trim()
     return text===c.cause+' Итог закрыт. '+c.next||
      c.blockers.some(a=>text===a.cause+' Итог закрыт. '+a.next)
    }
    function jump(el,target,caption){
     let b=get(':scope > .return98',el)
     if(!b){
      b=tag('button','return98')
      b.type='button'
      b.addEventListener('click',()=>{
       const focus=document.getElementById(b.dataset.at98)
       if(!focus)return
       focus.tabIndex=-1
       focus.focus({preventScroll:true})
       focus.scrollIntoView({block:'center',behavior:'instant'})
      })
      el.prepend(b)
     }
     if(b.dataset.at98!==target.id){
      b.dataset.at98=target.id
      b.setAttribute('aria-controls',target.id)
     }
     words(b,caption)
    }
    function fields(quick){
     const base=quick?get('#start19'):get('#stage8')
     const band=get(quick?'[data-date-line34=quick]':'[data-date-line34=full]',base)
     if(!base||!band)return
     const q=quick?{date:get('#q18_date')?.value,goods:[{code:get('#q18_code')?.value}]}:S
     const c=mark(q)
     const name=quick?'quick':'full'
     const raw=get(':scope > span',band)
     const preview=get('#q18_result .summary19',base)
     const danger=get('p.reason19',preview)
     const why=danger?.textContent
     const specific=['ink','tariff','cable','split','notes'].includes(c.blockerId)
     const details=get(quick?'#fast18 .iprChoice[data-ipro-route]':'#stage8 .iprChoice[data-ipro-route]')
     const detailsMatch=!!(specific&&details&&q.goods?.some(g=>String(g.code||'').replace(/\s+/g,'')===details.dataset.iproRoute))
     const current=!!(!band.hidden&&raw&&c.blockerId&&!draftConflict27&&
       (sameIssue(raw.textContent,c)||raw.textContent===DayRates34.reason(q.date)))
     const ownCause=get(':scope > .decision98',band)
     // Retain the original pending / recall control whenever it differs.
     off(raw,current)
     if(current){
      if(!band.id)band.id='basis98-'+name
      place(band,c,name)
     }else if(ownCause)clear(band)
     if(quick){
      if(preview&&danger){
       const same=current&&(sameIssue(why,c)||specific&&tariffHold13(q.goods[0].code,q.date)===why)
       preview.classList.toggle('repeat98',!!same)
       if(same)jump(preview,band,'Почему нет итога')
       else get(':scope > .return98',preview)?.remove()
      }
      if(detailsMatch&&current){
       // The legal text by the code is retained. The duplicate heading in the
       // second area becomes a local jump, keeping both links and focus order.
       if(!details.id)details.id='notice98-quick'
       const x=get('.options98',band)
       if(x)jump(x,details,'К пояснению у кода')
      }
      else get('.options98 > .return98',band)?.remove()
      return
     }
     for(const box of document.querySelectorAll('#alert8 > .notice8,#side8 .notice8')){
      const first=get(':scope > div',box)
      const text=first&&[...first.childNodes].filter(n=>n.nodeType===3).map(n=>n.nodeValue).join('').trim()
      const same=current&&!!text&&(sameIssue(text,c)||text===DayRates34.reason(q.date))
      off(box,same)
     }
     const side=get('#side8 > .pane8')
     const same=current&&get('.notice8.covered98',side)
     side?.classList.toggle('empty98',!!same)
     if(same)jump(side,band,'Почему нет расчёта')
     else get(':scope > .return98',side)?.remove()
     const when=get('#fxhint8 .hint8')
     if(when&&current&&get('#fx8 input[data-w$=".cb"]')&&
      [...document.querySelectorAll('#fx8 input[data-w$=".cb"]')].some(e=>e.value)&&!get('.info98',when)){
       when.prepend(tag('span','info98','Значения из черновика. Проверьте их перед использованием. '))
     }
    }
    function vehicle(){
     const d=get('#carD22[open]')
     if(!d)return
     const dateField=get('#v22_date',d)
     const box=get('#carDay56',d)
     const score=get('#carReport22 .carScore22',d)
     if(!box||!score||!dateField)return
     const c=mark({date:dateField.value})
     const original=get('p',score)?.textContent
     const old=value=>sameIssue(value,c)||value?.trim()==='На '+date(c.day)+' утильсбор не подтверждён. Сумма закрыта.'
     const same=c.blockerId&&old(original)&&
      (old(box.textContent)||get('.decision98',box))
     if(same){
      place(box,c,'vehicle',true)
      score.classList.add('repeat98')
      jump(score,box,'Почему нет суммы')
     }else{
      score.classList.remove('repeat98')
      get('.return98',score)?.remove()
     }
    }
    function compactNote(){
     // Keep the actual letter and every source link. Show the decision next
     // to the code, leave the two full citations in an accessible disclosure.
     for(const box of document.querySelectorAll('#fast18 .iprChoice[data-ipro-period="3912398500"],#stage8 .iprChoice[data-ipro-period="3912398500"]')){
      if(get('.clarify98',box))continue
      const title=get(':scope > strong.iprh',box)
      const facts=box.querySelectorAll(':scope > p.iprt')
      const links=get(':scope > .iprLinks',box)
      if(!title||facts.length!==2||!links||!links.querySelector('a'))continue
      const area=tag('details','clarify98')
      area.append(tag('summary','','Условия и разъяснение ФТС'))
      box.append(area)
      area.append(...facts,links)
     }
    }
    function show(){
     compactNote()
     invoice()
     journal99.attach()
     fields(true)
     fields(false)
     vehicle()
    }
    return {home,show,mark,trail}
   })()
