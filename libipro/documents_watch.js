   // The private list is kept separately from the invoice and from the public cache.
   // No saved number is appended to an address or a network request.
   const Watch24=(()=>{
    const key='ipro.private.register.watch.1',fmt=1,max=200
    const {validDay}=Marks23,{norm,ownKey,states,types,statuses,span,number,lookup,tag}=Eac24
    const russian={'unknown':'Не проверено','active':'Действует','paused':'Приостановлен','ended':'Прекращён',
       'expired':'Истёк срок','missing':'Не найден','limited':'Есть ограничение'}
    const fit=(v,n)=>typeof v==='string'&&v.length<=n&&!/[\u0000-\u001f\u007f\u202a-\u202e\u2066-\u2069]/u.test(v)
    const strDay=d=>d===''||validDay(d)
    const checksum=k=>typeof k==='string'&&/^[\w-]{43}$/.test(k)
    const bad=()=>{throw Error('Список недоступен или повреждён. Старые записи сохранены без изменений.')}
    function checked(s){
     if(!s||s.v!==fmt||!Array.isArray(s.rows)||s.rows.length>max||!Number.isSafeInteger(s.revision)||s.revision<0)bad()
     const all=new Set()
     for(const d of s.rows){
      if(!fit(d.number,180)||norm(d.number).length<6||all.has(norm(d.number))||!strDay(d.until)||
       !strDay(d.issued)||!fit(d.cert,160)||!fit(d.label,64)||!validDay(d.saved)||
       d.scope!==''&&!checksum(d.scope)||d.country!==''&&!ownKey(states,d.country)||d.kind!==''&&!ownKey(types,d.kind)||
       !Array.isArray(d.log)||d.log.length>32||!strDay(d.rfDay)||!ownKey(russian,d.rf)||!strDay(d.informed))bad()
      all.add(norm(d.number))
      for(const t of d.log){
       if(!t||!validDay(t.at)||!strDay(t.end))bad()
       if(t.via==='eu'){
        if((t.country!==undefined||t.kind!==undefined)&&(!ownKey(states,t.country)||!ownKey(types,t.kind)))bad()
        if(!validDay(t.day)||!ownKey(statuses,t.state)||!fit(t.sha,64)||!/^[a-f0-9]{64}$/.test(t.sha)||
          !strDay(t.since)||!strDay(t.to)||!Number.isSafeInteger(t.line)||t.line<1||t.line>48000)bad()
       }else if(t.via==='rf'){
        if(!ownKey(russian,t.state)||!validDay(t.day))bad()
       }else if(t.via!=='user')bad()
      }
     }
     return s
    }
    const read=()=>{
     try{
      const raw=localStorage.getItem(key)
      return raw===null?{v:fmt,revision:0,rows:[]}:checked(JSON.parse(raw))
     }catch{bad()}
    }
    const index=(s,no)=>s.rows.findIndex(d=>norm(no)===norm(d.number))
    const update=async fn=>{
     const change=()=>{
      const s=read(),revision=s.revision
      const result=fn(s)
      if(result===false)return false
      if(s.rows.length>max)throw Error('Лимит списка — 200 документов. Удалите ненужный документ.')
      if(read().revision!==revision)throw Error('Список изменился в другой вкладке. Откройте его заново.')
      s.revision++
      const data=JSON.stringify(checked(s))
      try{localStorage.setItem(key,data)}catch{throw Error('Запись не сохранена. Проверьте свободное место и доступ к памяти браузера.')}
      if(localStorage.getItem(key)!==data)throw Error('Не удалось подтвердить сохранение. Проверьте список.')
      return result
     }
     if(!navigator.locks?.request)return change()
     // Raise the validation error to our caller only after the lock is released.
     const result=await navigator.locks.request(key,()=>{
      try{return {value:change()}}catch(error){return {error}}
     })
     if('error' in result)throw result.error
     return result.value
    }
    const append=(d,t)=>{d.log.push(t);if(d.log.length>32)d.log.shift()}
    const aligns=(d,t)=>t.via==='eu'&&(!d.country||d.country===t.country)&&(!d.kind||d.kind===t.kind)
    const latest=d=>d?.log?.filter(t=>aligns(d,t)).at(-1)
    function importEvents(d,hits){
     if(Marks23.conflict())return false
     let changed=false
     for(const hit of hits.slice().reverse()){
      if(hit.ambiguous||hit.s.stamp>today())continue
      const {s,r,line}=hit
      if((d.country&&d.country!==r[1])||(d.kind&&d.kind!==r[2]))continue
      const last=latest(d)
      if(last&&last.day>s.stamp)continue
      if(last&&last.day===s.stamp&&last.sha===s.archive&&last.line===line&&last.country===r[1]&&last.kind===r[2])continue
      if(last&&last.country===r[1]&&last.kind===r[2]&&last.state===r[3]&&last.end===r[5]&&last.since===r[6]&&last.to===r[7])continue
      // A legacy entry for the exact same file and line can be bound without inventing a new event.
      const legacy=d.log.find(t=>t.via==='eu'&&t.day===s.stamp&&t.sha===s.archive&&t.line===line&&!t.country&&
        t.state===r[3]&&t.end===r[5]&&t.since===r[6]&&t.to===r[7])
      if(legacy){legacy.country=r[1];legacy.kind=r[2];changed=true;continue}
      append(d,{via:'eu',country:r[1],kind:r[2],day:s.stamp,state:r[3],end:r[5],since:r[6],to:r[7],sha:s.archive,line,at:today()})
      changed=true
     }
     return changed
    }
    async function persist(f,hits,unchanged=()=>true){
     const no=norm(f.no)
     await number(no)
     if(!strDay(f.until)||!strDay(f.issued)||!strDay(f.rfDay))throw Error('Укажите календарную дату.')
     if(f.issued>today()||f.rfDay>today())throw Error('Дата выдачи и дата ручной сверки не могут быть в будущем.')
     if(f.issued&&f.until&&f.issued>f.until)throw Error('Дата окончания раньше даты выдачи. Уточните срок.')
     if(!ownKey(russian,f.rf)||f.rf!=='unknown'&&!f.rfDay||f.rf==='unknown'&&f.rfDay)
      throw Error('Выберите результат ручной сверки и её дату либо оставьте оба поля пустыми.')
     return update(s=>{
      // Check the live form when this tab actually has the lock, after any async waits.
      if(!unchanged())throw Error('Поля изменились. Запись не сохранена.')
      const at=index(s,no),old=at>=0?s.rows[at]:null
      if(JSON.stringify(old)!==JSON.stringify(f.previous||null))throw Error('Запись изменилась. Откройте список заново.')
      if(old&&old.rfDay&&f.rfDay&&old.rfDay>f.rfDay)throw Error('В списке уже есть более свежая сверка в России.')
      const d={number:f.no.trim(),label:f.label.trim(),scope:f.scope,country:f.country,kind:f.kind,cert:f.cert.trim(),
       until:f.until,issued:f.issued,saved:today(),rf:f.rf,rfDay:f.rfDay,informed:today(),log:old?.log||[]}
      if(!old||old.until!==f.until)append(d,{via:'user',end:f.until,at:today()})
      if(f.rfDay&&(!old||old.rfDay!==f.rfDay||old.rf!==f.rf))
       append(d,{via:'rf',state:f.rf,end:'',day:f.rfDay,at:today()})
      importEvents(d,hits)
      if(at>=0)s.rows.splice(at,1,d)
      else s.rows.unshift(d)
      return d
     })
    }
    const remove=(number,expected)=>update(s=>{
     const i=index(s,number)
     if(i<0)throw Error('Запись уже удалена.')
     if(!expected||JSON.stringify(s.rows[i])!==JSON.stringify(expected))throw Error('Документ изменился в другой вкладке. Откройте его заново перед удалением.')
     return s.rows.splice(i,1)[0]
    })
    const restore=d=>update(s=>{
     if(index(s,d.number)>=0)throw Error('Этот номер уже есть в списке.')
     s.rows.unshift(d)
     return d
    })
    function rfCaution(d){
     if(!d)return ''
     if(d.rfDay>today()||!!d.rfDay===(d.rf==='unknown'))return 'Уточните дату и результат вашей проверки в России.'
     return ['paused','ended','expired','limited','missing'].includes(d.rf)?
      'РФ · ваша отметка от '+dateLabel(d.rfDay)+' — '+russian[d.rf].toLocaleLowerCase('ru')+'.':''
    }
    function due(d){
     // A device may come back from a wrong clock. Never borrow a future
     // registry event for a present reminder, even when its end is earlier.
     const recent=latest(d),future=recent?.day>today()
     const previous=future?null:recent,manual=d.until,official=previous?.end||''
     const outside=[manual,official,d.issued,previous?.since,previous?.to].some(Eac24.outside)
     const date=[manual,official].filter(v=>v&&!Eac24.outside(v)).sort()[0]||''
     const days=date?span(date):null
     const caution=!!(manual&&official&&manual!==official)
     const title=!date?(outside?'Сверьте срок по оригиналу':'Срок не указан'):days<0?'Срок прошёл':days===0?'Срок истекает сегодня':days===1?'Срок истекает завтра':
         days<=30?'До окончания '+days+' дн.':'Срок до '+dateLabel(date)
     const alert=[]
     const warning=rfCaution(d)
     if(warning)alert.push(warning)
     if(future)alert.push('Выпуск ЕАЭС датирован будущим числом. Сверьте дату устройства.')
     if(d.issued>today())alert.push('Дата выдачи ещё не наступила. Проверьте документ.')
     if(outside)alert.push('Дата за пределами диапазона программы.')
     if(previous&&['02','03','09'].includes(previous.state))
      alert.push('ЕАЭС · в изменениях за '+dateLabel(Eac24.shifted(previous.day,-1))+' — '+statuses[previous.state].toLocaleLowerCase('ru')+'.')
     if(!outside&&previous&&['01','04','05'].includes(previous.state)&&Eac24.checkPeriod('',previous.end,previous.since,previous.to))
      alert.push('Сверьте даты с записью ЕАЭС.')
     if(!recent&&d.log.some(t=>t.via==='eu'))alert.push('Сверьте страну и вид документа с историей ЕАЭС.')
     if(caution)alert.push('Сроки различаются.')
     if(!d.informed&&!alert.length)alert.push('Есть изменения в реестре.')
     const notice=alert.length>0||days!==null&&days<=30
     return {title,date,caution,days,notice,reason:alert.join(' ')}
    }
    async function refresh(db){
     const input=read()
     if(!input.rows.length||!db?.received?.length||Marks23.conflict())return 0
     const found=new Map()
     for(const d of input.rows)found.set(norm(d.number),lookup(db,await number(d.number)))
     return await update(s=>{
      let n=0
      for(const d of s.rows)if(importEvents(d,found.get(norm(d.number))||[])){
       d.informed=''
       n++
      }
      return n||false
     })||0
    }
    function collection(){
     try{
      if(!own?.q||ask||warning||loading||!still58())return null
      const rows=pack58().rows
      if(!rows?.length)return null
      // Stable across cost edits. A changed product or file requires a fresh link.
      return JSON.stringify(['ship1',own.file||'',own.sheetName||'',rows])
     }catch{return null}
    }
    async function signature(){
     const data=collection()
     if(!data)return ''
     const v=await tag(data)
     return collection()===data?v:''
    }
    function notices(){
     try{return read().rows.filter(d=>due(d).notice).length}catch{return 0}
    }
    return {read,persist,index,remove,restore,refresh,due,latest,signature,notices,russian,key,max,rfCaution}
   })()
