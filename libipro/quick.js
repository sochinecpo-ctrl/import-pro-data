 // A session draft holds user inputs, never rate data or a grant to use a
 // concession. A change of the edition requires an explicit user action.
 const ledger99=(()=>{
  const prefix=slot+'.history.'
  let owner={},suspended=null,previous=null,last='',current=null,prior=''
  const currentBook=o=>o.book===edition17&&o.dateKey===official.date
  const safeRead=k=>{try{return sessionStorage.getItem(k)}catch{return null}}
  const recorded=o=>{
   if(!o||typeof o!=='object'||Array.isArray(o))return false
   const ok=Object.keys(o).every(k=>['code','country','day','origin','issued','conflict','details'].includes(k))
   return ok&&typeof o.code==='string'&&o.code.length<=160&&typeof o.country==='string'&&o.country.length<=60&&
    (o.day===''||date18(o.day))&&(o.issued===''||o.issued==='!'||date18(o.issued))&&
    (o.origin===''||Object.hasOwn(odWords19,o.origin))&&typeof o.conflict==='boolean'&&
    Array.isArray(o.details)&&o.details.length<=64&&o.details.every(x=>Array.isArray(x)&&x.length===2&&
     x.every(t=>typeof t==='string'&&t.length<=1000))
  }
  function decode(text){
   if(!text||text.length>2100000)return null
   try{
    const o=JSON.parse(text),d=o?.inputs
    if(![1,2].includes(o?.version)||!d||Array.isArray(d)||typeof o.book!=='string'||
       !/^[a-f0-9]{64}$/.test(o.book)||!date18(o.dateKey))return null
    for(const k of fields)if(typeof d[k]!=='string'||d[k].length>(k==='code'?160:60))return null
    if(d.origin&&!origin8.includes(d.origin)||d.date&&!date18(d.date)||typeof o.count!=='string'||
       o.count.length>24||typeof o.demo!=='boolean')return null
    if(o.version===2){
     if(!o.trace99||!recorded(o.answers)||o.reminder!==null&&!recorded(o.reminder))return null
     Chain99.check(o.trace99,[1])
    }
    return o
   }catch{return null}
  }
  function manual(o){return !currentBook(o)||!!DayRates34.block98(o.inputs.date,o.book)}
  function before(){
   return decode(safeRead(slot))
  }
  function archive(text){
   // Copy first. If quota is exhausted, do not overwrite the only copy.
   const o=decode(text)
   if(!o)return false
   if(!o.trace99){
     const prev={}
     const q={date:o.inputs.date,goods:[{code:o.inputs.code}],pin27:o.book}
     Chain99.audit(prev,q,'restore',1,false,['history'])
     o.trace99=Chain99.keep(prev,q)
   }
   const key99=prefix+o.trace99.supplyId
   try{
    const stored=safeRead(key99)
    if(stored===text)return true
    if(stored&&decode(stored)?.trace99?.events?.length>o.trace99.events.length)return false
    sessionStorage.setItem(key99,text)
    return safeRead(key99)===text
   }catch{return false}
  }
  function loadDraft(){
   const stored=safeRead(slot)
   if(!stored)return null
   const obj=decode(stored)
   if(!obj||manual(obj)){
    suspended=stored
    return null
   }
   return obj
  }
  function start(o){
   owner={}
   previous=o.reminder||o.answers||null
   prior='';last=''
   Chain99.recover(owner,o.trace99,{date:o.inputs.date,goods:[{code:o.inputs.code}],pin27:o.book})
   if(o.demo&&o.inputs.code==='8517130000')$('fast18').dataset.example23='1'
  }
  function answer(v){
   const details=[]
   // Only review the user's form, never read numbers from the result panel.
   for(const e of document.querySelectorAll('#q19_extra input,#q19_extra select,#q22_vehicle input,#q22_vehicle select')){
    if(e.type==='hidden'||e.type==='password'||e.type==='file'||e.disabled||!e.value)continue
    if(['radio','checkbox'].includes(e.type)&&!e.checked)continue
    if(e.name==='qod19'||['qod19_ok','qod19_date','qod19_conflict'].includes(e.id))continue
    const desc=e.labels?.[0]?.querySelector('span')||e.labels?.[0]
    const title=e.getAttribute('aria-label')||desc?.textContent?.trim().replace(/\s+/g,' ')
    const value=e.type==='checkbox'?'Выбрано':e.tagName==='SELECT'?e.selectedOptions[0]?.textContent:e.value
    if(title&&value&&title.length<=260&&value.length<=1000)details.push([title,value])
   }
   return {code:v.code,country:v.origin,day:v.date,origin:v.o||'',issued:v.coDt||'',conflict:!!v.conflict,details}
  }
  function update(z,b){
   const v=qData19()
   const q=z?.s||{date:b.inputs.date,goods:[{code:b.inputs.code}],pin27:edition17}
   current=q
   const now=answer(v)
   const intent=JSON.stringify([b.inputs,b.count,now])
   const blockers=v.o==='unknown'?['origin']:!z||quickStatus19(z).stop?['input']:[]
   if(!prior||intent!==prior){
    const kind=!prior?'quick':v.o&&last!==v.o?'origin':'input'
    Chain99.audit(owner,q,kind,1,false,blockers)
    last=v.o||''
   }
   const ctx=Chain99.status(q,blockers)
   const latest=Chain99.trace(owner).at(-1)
   if(!latest||latest.blockerId!==ctx.blockerId||latest.checkId!==ctx.checkId)
     Chain99.audit(owner,q,'expiry',1,true,blockers)
   prior=intent
   // Plain text only. No stored answer is copied into a consent field.
   if(!recorded(now))throw Error('Проверьте длину полей.')
   const payload={...b,version:2,trace99:Chain99.keep(owner,q,[],true),answers:now,reminder:previous}
   const value=JSON.stringify(payload)
   if(value.length>2100000)throw Error('Выгрузите историю перед продолжением.')
   const pending=suspended||(!raw&&safeRead(slot))
   if(pending&&pending!==value&&decode(pending)?.trace99?.supplyId!==payload.trace99.supplyId){
    if(!archive(pending))throw Error('Вкладка хранит предыдущий ввод.')
   }
   suspended=null
   return value
  }
  function recall(text){
   const o=decode(text)
   if(!o)return
   if(qDirty19()&&(!raw||unsafe||!archive(raw))){
    msg('Сохраните текущий ввод. Для двух черновиков во вкладке не хватает места.')
    return
   }
   busy=true
   try{
    for(const k of fields){
     const input=$('q18_'+k)
     if(input)input.value=k==='date'?today():''
    }
    $('fast18').dataset.example23=''
    quickList18('')
    refreshQuick18()
    pendingCount=null;baseline19=null
    apply99(o)
   }finally{busy=false}
   raw=null;suspended=null
   refreshQuick18()
   $('q18_date')?.focus()
  }
  function render(){
   const node=$('draft29')
   if(!node||!hasHome())return
   let group=$('previous99')
   const choices=[],activeId=decode(raw)?.trace99?.supplyId
   const add=text=>{
    const o=decode(text)
    if(!o||choices.some(a=>a.text===text)||o.trace99&&o.trace99.supplyId===activeId)return
    choices.push({o,text})
   }
   add(suspended)
   try{
    for(let i=0;i<sessionStorage.length;i++){
     const k=sessionStorage.key(i)
     if(k?.startsWith(prefix))add(safeRead(k))
    }
   }catch{}
   const old=previous&&(previous.origin||previous.issued||previous.conflict||previous.details.length)
   if(!choices.length&&!old){group?.remove();return}
   if(!group){
    group=document.createElement('details');group.id='previous99';group.className='before99'
    node.after(group)
   }
   const line=(tag,value)=>{
    const e=document.createElement(tag);e.textContent=value;group.append(e);return e
   }
   if(group.contains(document.activeElement))return
   group.replaceChildren()
   line('summary',choices.length?'Черновики в этой вкладке':'Прошлые ответы')
   if(choices.length)line('p','Можно открыть свои поля ввода. Условия, документы и дату ДТ проверьте заново.')
   for(const item of choices){
    const {o,text}=item
    const label=o.inputs.date?fmtDate8(o.inputs.date):'без даты'
    const button=line('button','Открыть ввод · '+label+(o.inputs.code?' · '+o.inputs.code:''))
    button.type='button';button.className='btn19 archived99'
    button.addEventListener('click',()=>recall(text))
   }
   if(old){
    line('p','Для сверки. Прежние ответы не влияют на новый расчёт.')
    if(previous.code)line('p','Ввод · '+previous.code+(previous.day?' · '+fmtDate8(previous.day):''))
    if(previous.origin)line('p','Документ о происхождении · '+odWords19[previous.origin])
    if(previous.issued&&date18(previous.issued))line('p','Дата документа · '+fmtDate8(previous.issued))
    if(previous.conflict)line('p','Обнаружены расхождения в документах.')
    for(const [name,value]of previous.details)line('p',name+' · '+value)
   }
  }
  const reset=()=>{
   previous=null;last='';prior='';owner={};current=null;suspended=null
   $('previous99')?.remove()
  }
  function transfer(next){
   if(hasHome()&&current){
    Chain99.audit(owner,current,'move',1)
    Chain99.link(owner,next)
    Chain99.keep(next,next,[],true)
   }
  }
  function report(z,asPrint){
   if(!hasHome()||!z.s||!current)return
   Chain99.audit(owner,z.s,asPrint?'print':'download',1)
   store(z)
  }
  return {before,loadDraft,start,update,render,reset,transfer,report,protect:()=>!suspended||archive(suspended),saveOld:()=>!!suspended}
 })()
