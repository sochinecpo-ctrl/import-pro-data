   const Docs24=(()=>{
    const {note,warn,text,b,arrow,select,input,wrap,detail,links,timeline,coverage,result,issuer,compare,hints,memory,date}=DocView24
    const {load,norm,number,states,types,checkNames,lookup}=Eac24
    const {read,index,due,persist,signature,restore,remove,notices,refresh,russian}=Watch24
    // Route all three native exit gestures through the same guard as in-panel actions.
    // The panel is replaced on each view. A WeakMap keeps no closed document alive.
    const mayExit=new WeakMap()
    const watchCard=new WeakMap()
    // Each open panel owns one local refresh. A day change must not rerun a search
    // with unsaved values, navigate away, or let yesterday's verdict masquerade as current.
    const rollover55=new WeakMap()
    function onDay55(el,fn){
     let shown=today()
     rollover55.set(el,()=>{
      const day=today()
      if(!dialog.open||!el.isConnected||day===shown)return
      shown=day
      fn(day)
     })
    }
    function redraw55(box,render){
     const active=document.activeElement
     const anchor=box.contains(active)?active:null
     const controls=root=>Array.from(root.querySelectorAll('button,a,summary'))
     const labels=new Set(Array.from(box.querySelectorAll('details[open]'),n=>n.querySelector('summary')?.textContent))
     render()
     for(const d of box.querySelectorAll('details'))if(labels.has(d.querySelector('summary')?.textContent))d.open=true
     if(anchor&&!anchor.isConnected){
      const replacement=controls(box).find(e=>e.tagName===anchor.tagName&&e.textContent===anchor.textContent&&
        e.getAttribute('href')===anchor.getAttribute('href')&&e.dataset.doc24===anchor.dataset.doc24)
      if(replacement)replacement.focus({preventScroll:true})
      else{box.tabIndex=-1;box.focus({preventScroll:true})}
     }
    }
    addEventListener('storage',e=>{
     if(e.key===Watch24.key||e.key===null)watchCard.get(dialog.querySelector('.docPanel24'))?.()
    })
    function guardExit(e){
     const panel=dialog.querySelector('.docPanel24'),leave=panel&&mayExit.get(panel)
     if(!leave||!dialog.open||e.defaultPrevented)return
     if(e.type==='cancel'){
      if(e.target!==dialog)return
     }else if(e.target===dialog){
      const {top,left,right,bottom}=dialog.getBoundingClientRect()
      if(e.clientY>=top&&e.clientY<=bottom&&e.clientX>=left&&e.clientX<=right)return
     }else if(!e.target.closest?.('[data-w58="dismiss"]'))return
     if(!leave()){e.preventDefault();e.stopImmediatePropagation()}
    }
    dialog.addEventListener('cancel',guardExit,true)
    dialog.addEventListener('click',guardExit,true)
    const label=()=>'Документы и марки'
    const action=()=>b58('docHub24',ic('paper',17)+' '+ent(label()),'text58 checksStart24')
    const message=err=>/^[А-ЯЁ]/u.test(err?.message||'')?err.message:'Данные не прочитаны. Сверьте их в реестре.'
    const items=()=>own?.q&&!ask&&!loading&&!warning&&still58()?own.q.goods:[]
    function part(id,content){return '<div class="'+id+'">'+content+'</div>'}
    const notice=()=>'<p class="docMsg24" role="status" tabindex="-1" hidden></p>'
    function focus(el){
     if(!el?.isConnected)return
     el.focus({preventScroll:true})
     if(el.getBoundingClientRect().top<dialog.querySelector('header')?.getBoundingClientRect().bottom||
      el.getBoundingClientRect().bottom>Math.min(innerHeight,dialog.getBoundingClientRect().bottom))
      el.scrollIntoView({block:'center'})
    }
    function alertIn(scope,msg,ref=null){
     const out=scope.querySelector('.docMsg24')
     if(!out?.isConnected)return
     out.textContent=msg
     out.hidden=!msg
     if(msg)focus(ref||out)
    }
    function show(name,html,init=''){
     modal58(name,'<section class="docPanel24">'+html+'</section>',init)
     Marks23.notice()
     return dialog.querySelector('.docPanel24')
    }
    function commands(el,handlers){
     el.addEventListener('click',async e=>{
      const btn=e.target.closest?.('[data-doc24]')
      if(!btn||!el.contains(btn)||btn.disabled||btn.getAttribute('aria-disabled')==='true')return
      const task=handlers[btn.dataset.doc24]
      if(!task)return
      e.preventDefault()
      btn.setAttribute('aria-disabled','true')
      try{await task(btn)}
      catch(err){alertIn(el,message(err))}
      finally{btn.removeAttribute('aria-disabled')}
     })
    }
    const rows=()=>{try{return read().rows}catch{return null}}
    const saved=no=>{const s=read();return s.rows[index(s,no)]||null}
    const listLabel55=(count,n)=>'Мои документы'+(count?' ('+count+')':'')+(n?' · проверить '+n:'')
    function top(ctx,mem,mode='search'){
     const count=mem?.length||0,n=notices()
     return wrap((mode!=='search'?arrow('home','К проверке номера'):'')+
       (mode!=='list'?arrow('list',listLabel55(count,n)):'')+
       (mode==='search'?b58(ctx.line?'marksRow23':ctx.goods?'marksBatch23':'marksSearch23','Товарные знаки · ТРОИС',
         'text58 marksStart23',ctx.line?'data-n="'+ctx.line+'"':''):''))
    }
    function context(k,button){
     const goods=items()
     const line=k==='docRow24'?Number(button?.dataset?.n):0
     const code=k==='docCode24'?button?.dataset?.code:''
     if(line&&(!Number.isSafeInteger(line)||!goods[line-1]))throw Error('Проверьте строку инвойса.')
     return {line,code:line?goods[line-1]?.code||'':code||'',goods:goods.length>0}
    }
    function search(ctx,no=''){
     const mem=rows(),q=items()
     const form='<div class="docSearch24"><label for="docNumber58">Номер сертификата или декларации</label>'+
      '<div><input id="docNumber58" value="'+ent(no)+'" placeholder="Скопируйте номер целиком" autocomplete="off" autocorrect="off" spellcheck="false" maxlength="181" aria-describedby="docWhy24">'+
      b('find','Проверить','primary58')+'</div></div>'
     const desc='<p class="docNote24" id="docWhy24">Поиск по изменениям ЕАЭС за неделю. Номер остаётся в браузере. Для проверки используйте исходное написание, включая «№» или «N».</p>'
     const goods=ctx.line&&q[ctx.line-1]?note('Строка '+ctx.line+' · '+h(q[ctx.line-1].name,120)):''
     const el=show('Документы и марки',goods+form+notice()+desc+top(ctx,mem)+
        (mem?'':warn('Не удалось прочитать личный список. Проверьте настройки хранения данных.'))+
        detail('Техрегламенты по коду ТН ВЭД',wrap(input('hint','Код из 10 цифр',ctx.code,'text','inputmode="numeric" maxlength="14"')+
          b('tips','Посмотреть','secondary58'),'docHint24')+part('docRules24',''),!!ctx.code&&ctx.hint)+
        LocalDocs29.tools()+detail('Официальные реестры',links()+timeline()+part('docCover24',arrow('cover','Какие выпуски загружены')))+
        note('Совпадение номера не подтверждает, что документ подходит для вашего товара.'),'docNumber')
     const field=el.querySelector('#docNumber58'),code=el.querySelector('[data-dv="hint"]')
     LocalDocs29.bind(el,focus)
     let revision=0,hintData=null,coverData=null
     onDay55(el,()=>{
      const part=el.querySelector('.docRules24'),box=el.querySelector('.docCover24')
      if(hintData&&part.childNodes.length&&code.value.replace(/\s/g,'')===hintData.value)
       redraw55(part,()=>{part.innerHTML=hints(hintData.db,hintData.value)})
      if(coverData)redraw55(box,()=>{box.innerHTML=coverage(coverData)})
     })
     const find=async()=>{
      if(el.querySelector('[data-doc24="find"]').getAttribute('aria-busy')==='true')
       return alertIn(el,'Подождите, файл ЕАЭС ещё подключается.',field)
      const raw=field.value,id=revision,active=()=>el.isConnected&&dialog.open&&field.value===raw&&revision===id
      if(norm(raw).length<6||norm(raw).length>180)
       return alertIn(el,'Введите номер целиком, от 6 до 180 символов.',field)
      try{await number(raw)}catch{
       if(active())alertIn(el,'Проверьте номер и уберите служебные символы.',field)
       return
      }
      if(active())await card(ctx,raw.trim())
     }
     const tips=async()=>{
      const value=code.value.replace(/\s/g,'')
      if(!/^\d{10}$/.test(value))return alertIn(el,'Укажите десять цифр кода ТН ВЭД.',code)
      alertIn(el,'')
      const out=el.querySelector('.docRules24')
      out.innerHTML=note('Проверяем загруженные выпуски…')
      const db=await load().catch(()=>null)
      if(el.isConnected&&value===code.value.replace(/\s/g,'')){hintData={db,value};out.innerHTML=hints(db,value)}
     }
     const cover=async()=>{
      const box=el.querySelector('.docCover24')
      box.innerHTML=note('Проверяем выпуски…')
      const db=await load().catch(()=>null)
      if(el.isConnected){coverData=db;box.innerHTML=coverage(db)}
     }
     commands(el,{find,tips,list:()=>list(ctx),cover,retry:btn=>btn.closest('.docRules24')?tips():cover()})
     for(const [input,key]of [[field,'find'],[code,'tips']]){
      input.addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.isComposing){e.preventDefault();el.querySelector('[data-doc24="'+key+'"]').click()}})
      input.addEventListener('input',()=>{alertIn(el,'');if(input===field)revision++;if(input===code)el.querySelector('.docRules24').textContent=''})
     }
     if(ctx.code&&ctx.hint)void tips()
    }
    function saveArea(d,scope){
     const choice=scope?'<label class="docCheck24"><input data-dv="bind" type="checkbox" '+
          (d?.scope===scope?'checked':'')+'> Связать с открытым инвойсом</label>':''
     const explanation=d?.scope&&d.scope!==scope?note('Есть связь с другим инвойсом. Она сохранится, если вы не выберете новый инвойс.'):''
     return detail(d?'Изменить напоминание или сверку в РФ':'В список и напомнить о сроке',
       note('Номер, сроки и отметки останутся в этом браузере. Не сохраняйте их на чужом компьютере.')+
       note('Заявитель, изготовитель, продукция и модель нужны для разовой сверки и не сохраняются в списке.')+
       wrap(input('label','Название для себя',d?.label,'text','maxlength="64"')+
       input('until','Окончание по документу',d?.until,'date'),'docGrid24')+choice+explanation+
       '<h4>Сверка в России вручную</h4>'+links(d?.kind)+
       wrap(select('rf','Ваша отметка',russian,d?.rf||'unknown','')+
        input('rfDay','Дата сверки',d?.rfDay,'date','max="'+today()+'"'),'docGrid24')+
       note('О сроке напомним в программе за 30 дней и позже при открытии списка. Изменения сверяются при открытии программы с доступными выпусками. После перерыва более недели сверьте полный реестр.')+
       wrap(b('save',d?'Сохранить изменения':'Сохранить в браузере','primary58')+(d?arrow('remove','Удалить из списка'):''))+
       notice())
    }
    function compareArea(ctx,d,match){
     const g=ctx.line?items()[ctx.line-1]:null
     const fields=wrap(input('code','Код ТН ВЭД',ctx.code,'text','inputmode="numeric" maxlength="10"')+input('rule','Техрегламент','','text','placeholder="ТР ТС 004/2011" maxlength="40"')+
       select('country','Страна регистрации',states,d?.country,'Не указана')+select('docType','Вид документа',types,d?.kind,'Не указан')+
       input('from','Начало действия','','date')+input('to','Окончание действия',d?.until,'date')+
       Object.entries(checkNames).map(([key,label])=>input(key,label,key==='maker'?g?.maker17||'':key==='item'?g?.name||'':key==='model'?g?.model43||'':'',
         'text','maxlength="2000"')).join(''),'docGrid24')
     return detail('Сопоставить реквизиты и товар',
      note('Заполните нужные поля по своему документу. Страна регистрации может отличаться от страны происхождения.')+
      (g?note('Товар из строки '+ctx.line+'. Для модели используйте полное обозначение позиции приложения.'):'')+
      fields+(match?b('compare','Сопоставить','secondary58'):note('Сопоставление доступно, когда в выпуске есть одна запись с этим номером.'))+
      part('docComparison24',''))
    }
    function orgArea(d){
     return detail('Орган и дата выдачи',
       wrap(input('cert','Номер аккредитации',d?.cert,'text','maxlength="160"')+
       input('issued','Дата выдачи документа',d?.issued,'date','max="'+today()+'"'),'docGrid24')+
       b('organ','Сверить орган','secondary58')+part('docOrg24',''))
    }
    async function card(ctx,no){
     const el=show('Проверка документа',arrow('home','Изменить номер')+
      '<h3 class="docNo24">'+ent(norm(no))+'</h3>'+part('docContent24','<p role="status">Сверяем сведения в реестре…</p>')+notice())
     const section=el.querySelector('.docContent24')
     const exists=()=>el.isConnected&&dialog.open
     const vals=()=>Object.fromEntries(Array.from(el.querySelectorAll('[data-dv]'),n=>[n.dataset.dv,n.type==='checkbox'?n.checked:n.value]))
     const snapshot=()=>JSON.stringify(vals())
     let hits=[],db=null,d=null,local=null,documentKey='',scope='',initial='',token=0
     const dirty=()=>!!initial&&(snapshot()!==initial||Array.from(section.querySelectorAll('input[type="date"]')).some(n=>n.validity.badInput))
     const leave=()=>!dirty()||confirm('Закрыть без сохранения введённых полей?')
     mayExit.set(el,leave)
     const state=msg=>{
      const box=el.querySelector('.docFeedback24')
      if(!box)return
      box.hidden=!msg;box.textContent=msg
      if(msg)focus(box)
     }
     const invalidDate=(...keys)=>keys.some(k=>el.querySelector('[data-dv="'+k+'"]')?.validity.badInput)
     // Move to the answer only after an explicit check. A background lookup must not take focus.
     const response=(node,html,trigger=null,from=null)=>{
      node.innerHTML=html
      for(const key of ['aria-describedby','role','aria-label','tabindex'])node.removeAttribute(key)
      if(!trigger||!exists()||!node.firstElementChild||!node.closest('details')?.open)return
      if(document.activeElement!==from&&document.activeElement!==trigger)return
      const agency=trigger.dataset.doc24==='organ'
      const first=node.querySelector('.docWarn24')||node.firstElementChild
      first.id=agency?'docOrgAnswer24':'docMatchAnswer24'
      node.setAttribute('role','region')
      node.setAttribute('aria-label',agency?'Результат проверки органа':'Результат сопоставления')
      node.setAttribute('aria-describedby',first.id)
      node.tabIndex=-1
      node.focus({preventScroll:true})
      const box=node.getBoundingClientRect()
      const bottom=Math.min(dialog.getBoundingClientRect().bottom,innerHeight)
      const top=dialog.querySelector('header')?.getBoundingClientRect().bottom||0
      if(box.top<top+4||box.bottom>bottom-8)trigger.scrollIntoView({block:'start',inline:'nearest'})
     }
     const drawIssuer=async(trigger=null,from=null)=>{
      const output=el.querySelector('.docOrg24'),v=vals(),revision=++token
      const a=await Eac24.issuer(db,hits[0],v.cert,v.issued,v.country)
      if(revision!==token||!exists()||!output?.isConnected)return
      response(output,issuer(db,a),trigger,from)
      const title=output.closest('details').querySelector('summary')
      const check=!!(!a.org||!a.linked||a.ambiguous||a.difference||a.issues.length||a.s.stamp!==today()||db?.q?.orgStatus!=='ok')
      title.textContent=check?'Орган и дата выдачи · проверьте':'Орган и дата выдачи'
      title.classList.toggle('docDiff24',check)
     }
     const present=async()=>{
      if(!exists())return
      const all=rows()
      d=all?saved(no):null
      const authority=hits.length?await Eac24.issuer(db,hits[0]).catch(()=>null):null
      if(!exists())return
      section.innerHTML='<div data-doc-stale role="alert" hidden tabindex="-1"></div>'+
       part('docTimed55','')+compareArea(ctx,d,hits[0]&&!hits[0].ambiguous)+orgArea(d)+
       (d?part('docMemory55',memory(d)):'')+(all?saveArea(d,scope):warn('Личный список недоступен. Проверьте настройки хранения.'))+
       '<p class="docFeedback24" role="status" hidden tabindex="-1"></p>'+top(ctx,all,'card')
      const stale=section.querySelector('[data-doc-stale]'),facts=section.querySelector('.docTimed55')
      const describe=()=>{
       const caution=stale.hidden&&Watch24.rfCaution(d),hazard=stale.hidden&&LocalDocs29.risk(d,local,hits[0],true)
       facts.innerHTML=(caution?'<p class="docWarn24" data-rf-caution>'+ent(caution)+' Сверьте российский реестр.</p>':'')+
        (hazard?'<p class="docWarn24" data-archive-risk>'+ent(hazard)+'</p>':'')+
        part('docFold24',LocalDocs29.render(local,hits,result(db,hits,local,authority),!!db?.received?.length))+
        part('docPrior29','')
       const prior=facts.querySelector('.docPrior29'),anchor=facts.querySelector('.docLocal29')
       if(anchor&&local?.h?.date<today())anchor.querySelector('h3 + p')?.after(prior)
       DocHistory29.mount(prior,db,local,documentKey,hits[0],focus)
      }
      describe()
      const showChange=()=>{
       if(!exists()||!stale.hidden)return
       try{if(JSON.stringify(saved(no))===JSON.stringify(d))return}catch{}
       section.querySelectorAll('[data-rf-caution],[data-archive-risk],.docMemory55').forEach(p=>p.hidden=true)
       stale.hidden=false
       stale.innerHTML=warn('Запись в другой вкладке изменилась. Уточните отметку по России. Введённые поля пока сохранены на экране.')+
         arrow('retry','Обновить карточку')
      }
      watchCard.set(el,showChange)
      onDay55(el,day=>{
       showChange()
       for(const field of section.querySelectorAll('input[type="date"][max]')){
        field.max=day
        field.setAttribute('aria-invalid',String(!field.validity.valid))
       }
       redraw55(facts,describe)
       const remembered=section.querySelector('.docMemory55')
       if(remembered&&!remembered.hidden)redraw55(remembered,()=>{remembered.innerHTML=memory(d)})
       const output=section.querySelector('.docOrg24')
       if(!output)return
       const title=output.closest('details').querySelector('summary')
       title.textContent='Орган и дата выдачи · проверьте'
       title.classList.add('docDiff24')
       token++
       response(output,note('Дата изменилась. Нажмите «Сверить орган».'))
      })
      for(const input of section.querySelectorAll('[data-dv]')){
       input.addEventListener('input',()=>{
        if(input.type==='date'&&input.parentElement.classList.contains('docDate25')){
         const invalid=input.validity.badInput
         input.nextElementSibling.textContent=invalid?'Уточните дату':input.value?date(input.value):'ДД.ММ.ГГГГ'
         input.setAttribute('aria-invalid',String(invalid||!input.validity.valid))
        }
        if(['cert','issued','country'].includes(input.dataset.dv)){
         token++
         const box=section.querySelector('.docOrg24')
         response(box,note('Данные изменились. Нажмите «Сверить орган».'))
         const title=box.closest('details').querySelector('summary')
         title.textContent='Орган и дата выдачи'
         title.classList.remove('docDiff24')
        }
        response(section.querySelector('.docComparison24'),'')
        state('')
       })
      }
      initial=snapshot()
      await drawIssuer()
     }
     const go=async()=>{
      const id=await number(no)
      const q=await Promise.all([load().catch(()=>null),signature().catch(()=>''),LocalDocs29.query(id)])
      if(!exists())return
      ;[db,scope,local]=q
      documentKey=id
      hits=db?lookup(db,id):[]
      if(db)await refresh(db).catch(()=>{})
      await present()
     }
     commands(el,{
      home:()=>{if(leave())search(ctx,no)},
      list:()=>{if(leave())list(ctx)},
      retry:async()=>{if(leave())await card(ctx,no)},
      showIssuer:()=>{
       const box=section.querySelector('.docOrg24')?.closest('details')
       if(!box)return
       box.open=true
       const label=box.querySelector('summary')
       label.focus({preventScroll:true})
       label.scrollIntoView({block:'start',inline:'nearest'})
      },
      compare:async trigger=>{
       const request=snapshot(),origin=document.activeElement
       const {app,maker,body,bodyId,model,item,code,rule,from,to,docType,country}=vals()
       const output=section.querySelector('.docComparison24')
       const tell=html=>response(output,html,trigger,origin)
       if(code&&!/^\d{10}$/.test(code))return tell(warn('Укажите все десять цифр кода.'))
       if(invalidDate('from','to'))return tell(warn('Проверьте даты начала и окончания.'))
       if(from&&to&&from>to)return tell(warn('Начало срока позже окончания. Сверьте даты.'))
       const r=await Eac24.compare(hits[0],{country,docType,code,rule,from,to,app,maker,item,body,bodyId,model})
       if(exists()&&snapshot()===request)tell(compare(r))
      },
      organ:async trigger=>{
       const x=vals(),origin=document.activeElement
       if(invalidDate('issued')||x.issued>today())return response(el.querySelector('.docOrg24'),warn('Укажите дату выдачи не позже сегодняшней.'),trigger,origin)
       await drawIssuer(trigger,origin)
      },
      save:async()=>{
       const v=vals(),request=snapshot()
       const unchanged=()=>exists()&&snapshot()===request&&!invalidDate('issued','until','rfDay')
       if(invalidDate('issued','until','rfDay')){state('Заполните дату целиком или очистите незаполненное поле.');return}
       if(v.bind&&(!scope||await signature()!==scope)){state('Состав инвойса изменился. Откройте проверку заново.');return}
       if(!exists())return
       try{
        let token=v.bind?scope:d?.scope&&d.scope!==scope?d.scope:''
        if(v.bind&&d?.scope&&d.scope!==scope&&!confirm('Заменить связь с предыдущим инвойсом?'))return
        const val={...v,no,kind:v.docType,scope:token,previous:d}
        await persist(val,hits,unchanged)
        if(!exists())return
        list(ctx,'Документ сохранён.')
        badge()
       }catch(e){
        if(!exists())return
        if(!unchanged()){
         const box=el.querySelector('.docFeedback24')
         box.hidden=false
         box.textContent='Поля изменились. Проверьте их и нажмите «Сохранить» ещё раз.'
        }else{
         watchCard.get(el)?.()
         const changed=section.querySelector('[data-doc-stale]:not([hidden])')
         if(changed)focus(changed)
         else state(message(e))
        }
       }
      },
      remove:()=>{if(confirm('Удалить этот документ и его историю из списка?'))
       return remove(no,d).then(v=>{if(exists())list(ctx,'Документ удалён.',v);badge()})}
     })
     try{await go()}catch{
      if(exists())section.innerHTML=warn('Проверку завершить не удалось. Откройте реестр и сверьте реквизиты.')+links()+arrow('retry','Повторить')
     }
    }
    async function list(ctx,msg='',undo=null){
     const q=items()
     const el=show('Мои документы',top(ctx,rows(),'list')+notice()+
      (msg?wrap(text(msg)+(undo?arrow('undo','Отменить удаление'):'')):'')+
      note('Личный список в этом браузере. Сроки и результаты ручной проверки вводите по документам.')+
      part('docBatch29','')+part('docList24','<p role="status">Открываем список…</p>')+part('docBottom24',''))
     let data=[],filterOnly=false,term='',page=0,scope='',attention=false
     const box=el.querySelector('.docList24')
     function draw(){
      if(!el.isConnected)return
      data=rows()
      if(!data){box.innerHTML=warn('Список недоступен. Старые данные не изменены.');return}
      if(!data.length){box.innerHTML=text('Здесь будут сохранённые номера. Проверьте номер и откройте «В список и напомнить о сроке».')+b('home','Указать номер','secondary58');return}
      const sorted=data.map((d,i)=>({d,i,next:due(d)}))
      sorted.sort((a,b)=>Number(b.next.notice)-Number(a.next.notice)||(a.next.days??99999)-(b.next.days??99999)||a.i-b.i)
      const match=sorted.filter(({d,next})=>(!attention||next.notice)&&(!filterOnly||d.scope&&d.scope===scope)&&
        (!term||norm(d.number+' '+d.label).includes(norm(term))))
      const max=Math.max(0,Math.ceil(match.length/8)-1)
      page=Math.min(max,Math.max(page,0))
      const active=document.activeElement,selection=active?.selectionStart,end=active?.selectionEnd,direction=active?.selectionDirection
      const query=active?.dataset?.dv==='filter',boxActive=active?.dataset?.doc24
      box.innerHTML=(data.length>4||term?input('filter','Найти номер или название',term,'search','maxlength="180"'):'')+
       wrap((scope?arrow('bound',filterOnly?'Все инвойсы':'Этот инвойс','aria-pressed="'+filterOnly+'"'):'')+
       arrow('alarm',attention?'Все сроки':'Нужно проверить ('+notices()+')','aria-pressed="'+attention+'"'))+
       (match.length?'':note('Нет записей по этим условиям.'))+
       match.slice(page*8,page*8+8).map(({d,i,next})=>'<article>'+b('view',d.number,'text58 docOpen24','data-i="'+i+'"')+
        (d.label?text(d.label):'')+(next.notice?warn:note)((next.reason?next.reason+' ':'')+next.title)+(d.scope?note(d.scope===scope?'Открытый инвойс':'Другой или закрытый инвойс'):'')+
        wrap(arrow('delete','Удалить','data-i="'+i+'" aria-label="Удалить документ '+(i+1)+'"'))+'</article>').join('')+
       (max?wrap(arrow('prev','Назад',page?'':'disabled')+note((page+1)+' из '+(max+1))+arrow('next','Далее',page===max?'disabled':'')):'')
      if(query){
       const el=box.querySelector('[data-dv="filter"]')
       el?.focus({preventScroll:true})
       if(el)el.setSelectionRange(selection,end,direction)
      }else if(boxActive&&['bound','alarm','next','prev'].includes(boxActive))box.querySelector('[data-doc24="'+boxActive+'"]')?.focus({preventScroll:true})
     }
     const pick=btn=>data[Number(btn.dataset.i)]
     commands(el,{
      home:()=>search(ctx),view:btn=>card(ctx,pick(btn).number),
      delete:async btn=>{
       if(!confirm('Удалить документ и его историю из списка?'))return
       const entry=pick(btn),d=await remove(entry.number,entry)
       if(el.isConnected)list(ctx,'Документ удалён.',d)
       badge()
      },
      undo:async()=>{await restore(undo);if(el.isConnected)list(ctx,'Запись и история восстановлены.');badge()},
      bound:()=>{filterOnly=!filterOnly;page=0;draw()},
      alarm:()=>{attention=!attention;page=0;draw()},
      next:()=>{page++;draw()},prev:()=>{page--;draw()},
      retry:()=>list(ctx)
     })
     box.addEventListener('input',e=>{if(e.target.dataset.dv==='filter'){term=e.target.value;page=0;draw()}})
     scope=q?.length?await signature().catch(()=>''):''
     if(!el.isConnected)return
     draw()
     if(!data?.length)return
     const bottom=el.querySelector('.docBottom24')
     let report=null
     const period=()=>{bottom.innerHTML=coverage(report)+note('Документ мог измениться вне доступного периода. Перед подачей ДТ проверьте полный реестр и ограничения в России.')}
     onDay55(el,()=>{
      const active=document.activeElement,key=box.contains(active)&&active?.dataset?.doc24
      const target=key&&['view','delete'].includes(key)?pick(active)?.number:null
      draw()
      if(target){
       const same=Array.from(box.querySelectorAll('[data-doc24="'+key+'"]')).find(btn=>pick(btn)?.number===target)
       ;(same||box.querySelector('[data-doc24="alarm"]'))?.focus({preventScroll:true})
      }
      if(report)redraw55(bottom,period)
      LocalDocs29.newDay(el.querySelector('.docBatch29'))
     })
     bottom.innerHTML=note('Сверяем список с загруженными изменениями…')
     const db=await load().catch(()=>null)
     if(!el.isConnected)return
     try{
      const n=db?await refresh(db):0
      if(n){draw();badge()}
      report=db;period()
     }catch{bottom.innerHTML=warn('Журнал не обновлён. Проверьте сохранение в браузере.')}
     if(el.isConnected&&data?.length)LocalDocs29.review(el.querySelector('.docBatch29'),no=>card(ctx,no),focus,db)
    }
    function badge(){
     const n=notices()
     // Keep the same target during pointerdown / pointerup (notably in WebKit).
     const openList=dialog.open&&dialog.querySelector('.docPanel24 [data-doc24="list"]')
     if(openList){
      const label=listLabel55(rows()?.length||0,n)
      if(openList.textContent!==label)openList.textContent=label
     }
     const note=host.querySelector('[data-doc-alert24]')
     if(note){
      const v=n?'Документы · проверить '+n:''
      if(note.hidden!==!n)note.hidden=!n
      if(note.textContent!==v)note.textContent=v
     }
    }
    let lastRead='',reading=false
    async function update(){
     if(reading||document.hidden||Marks23.conflict())return
     badge()
     if(!rows()?.length)return
     let when
     try{when=Eac24.info().attempted+'|'+today()}catch{return}
     if(when===lastRead)return
     reading=true
     try{
      const db=await load()
      await refresh(db)
      if(!db.fail.length&&db.received.length)lastRead=when
      badge()
     }catch{}finally{reading=false}
    }
    function open(k,btn){
     const ctx=context(k,btn)
     ctx.hint=k==='docCode24'
     if(k==='docList24')return list(ctx)
     return search(ctx)
    }
    function mark(){
     const n=notices()
     return b58('docList24',n?'Документы · проверить '+n:'','text58 docAlert24','data-doc-alert24'+(n?'':' hidden'))
    }
    addEventListener('storage',e=>{if(e.key===Watch24.key)badge()})
    document.addEventListener('visibilitychange',()=>{if(!document.hidden)void update()})
    document.addEventListener('ipro:roll-day',()=>{
     try{rollover55.get(dialog.querySelector('.docPanel24'))?.()}finally{void update()}
    })
    document.addEventListener('ipro:edition',()=>{if(Marks23.conflict())lastRead=''})
    setTimeout(update,1800)
    return {open,action,mark,update}
   })()
