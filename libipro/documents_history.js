   // Optional earlier daily releases. Files contain the public search digests only.
   // Fetch the same set of whole days regardless of which number the user enters.
   const DocHistory29=(()=>{
    const {date,note,warn,text,b,arrow,wrap,detail}=DocView24
    const {span,shifted,states,statuses,types,urlDay}=Eac24
    const {nfmt,linkOut,validDay}=Marks23
    const head=86,width=54,cc=['','RU','BY','KZ','KG','AM']
    const received=new Map()
    const ok=c=>{if(!c)throw Error('Проверьте историю выпусков ЕАЭС.')}
    const slot=t=>(Math.round(Date.parse(t)/86400000)+719163)%60
    const issued=t=>date(shifted(t,-1))
    const ask='Выпуски изменились. Откройте программу заново и повторите поиск.'
    const digest=h=>typeof h==='string'&&/^[0-9a-f]{64}$/.test(h)
    function days(db){
     const q=db?.q
     if(!q||!Object.hasOwn(q,'past'))return []
     const list=q.past
     ok(Array.isArray(list)&&list.length&&list.length<=60)
     let limit=q.target
     const used=new Set()
     for(const v of list){
      ok(validDay(v?.stamp)&&v.stamp<limit&&span(q.target,v.stamp)>=7&&
        !q.days.some(x=>x.stamp===v.stamp)&&Number.isSafeInteger(v.count)&&v.count>0&&v.count<=48000&&
        v.bytes===head+v.count*width&&digest(v.sha256)&&digest(v.archive)&&digest(v.from)&&
        new Set([v.sha256,v.archive,v.from]).size===3&&Number.isSafeInteger(v.size)&&v.size>0&&v.size<=55000000&&
        Date.parse(v.at)<=Date.parse(q.attempted)&&v.stamp<=Feed27.cloud.dayMSK(Date.parse(v.at)))
      limit=v.stamp
      const ix=slot(limit)
      ok(!used.has(ix))
      used.add(ix)
     }
     return list.filter(v=>span(q.target,v.stamp)<60&&span(today(),v.stamp)<60&&v.stamp<=today())
    }
    function eligible(db){
     try{return days(db)}catch{return []}
    }
    const countKnown=db=>eligible(db).filter(v=>received.has(v.sha256)).length
    function coverage(db,origin){
     const now=today()
     if(!origin||origin>=now)return ''
     if(Marks23.conflict())return warn(ask)
     const seen=new Set()
     for(const entry of db?.received||[]){
      const d=entry.s.stamp
      if(d>origin&&d<=now&&(db.q.tried?.[d]||'ok')==='ok')seen.add(d)
     }
     for(const v of eligible(db))if(v.stamp>origin&&received.has(v.sha256))seen.add(v.stamp)
     const n=span(now,origin),left=n-seen.size
     if(left===0)return note('Изменения после снимка просмотрены по '+issued(now)+' включительно.')
     if(left===1){
      for(let i=0;i<n;i++){
       const stamp=shifted(now,-i)
       if(!seen.has(stamp))return warn('В снимке не учтены изменения за '+issued(stamp)+'. Этот день не проверен.')
      }
     }
     return warn('После снимка проверено дней — '+seen.size+' из '+n+'. За остальные дни сверьте изменения в реестре.')
    }
    const hex=bytes=>Array.from(bytes,x=>x.toString(16).padStart(2,'0')).join('')
    const scanKey=id=>{
     const key=Uint8Array.from(atob(id.replace(/-/g,'+').replace(/_/g,'/')+'='),c=>c.charCodeAt(0))
     ok(key.length===32)
     return key
    }
    async function get(v,live,cancel){
     if(received.has(v.sha256))return
     const bytes=await Eac24.pastBytes(v,slot(v.stamp),cancel)
     const view=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength)
     ok(bytes.length===v.bytes&&new TextDecoder('ascii').decode(bytes.subarray(0,18))==='IPROEAC1'+v.stamp&&
       hex(bytes.subarray(18,50))===v.archive&&hex(bytes.subarray(50,82))===v.from&&view.getUint32(82)===v.count)
     ok(!Marks23.conflict())
     if(!live())return
     received.set(v.sha256,{bytes,view})
    }
    function readDay(rec,key){
     const item=received.get(rec.sha256)
     if(!item)return []
     const {bytes,view}=item
     const at=i=>head+i*width
     const cmp=i=>{
      const p=at(i)
      for(let j=0;j<32;j++){
       const delta=bytes[p+j]-key[j]
       if(delta)return delta
      }
      return 0
     }
     let left=0,right=rec.count
     while(left<right){
      const mid=(left+right)>>>1
      if(cmp(mid)<0)left=mid+1
      else right=mid
     }
     const result=[]
     const tag=x=>String(x).padStart(2,'0')
     for(;left<rec.count&&!cmp(left);left++){
      // Only the first two are needed to disallow automatic interpretation.
      if(result.length===2)break
      const pos=at(left)+32
      const line=view.getUint16(pos),country=cc[bytes[pos+2]],kind=tag(bytes[pos+3]),status=tag(bytes[pos+4]),flags=bytes[pos+5]
      ok(line>0&&line<=rec.count&&country&&types[kind]&&statuses[status]&&flags<32)
      const dates=[6,10,14,18].map(i=>{
       const x=view.getUint32(pos+i)
       if(!x)return ''
       const s=String(x).padStart(8,'0')
       const value=s.slice(0,4)+'-'+s.slice(4,6)+'-'+s.slice(6)
       ok(validDay(value))
       return value
      })
      result.push({s:rec,line,r:['',country,kind,status,...dates,[],[],flags],ambiguous:false})
     }
     if(result.length>1)for(const entry of result)entry.ambiguous=true
     return result
    }
    function lookup(db,id){
     if(!id||!received.size||Marks23.conflict())return []
     const key=scanKey(id)
     return eligible(db).flatMap(s=>readDay(s,key))
    }
    function latest(db,id){
     const recent=Eac24.lookup(db,id)[0],prior=lookup(db,id)[0]
     return !recent||prior&&prior.s.stamp>recent.s.stamp?prior:recent
    }
    function pastDates(rows){
     // Keep ambiguous events separate. The first release is already shown on the card.
     const events=rows.filter(({s},i)=>i>0&&rows[i-1].s.stamp!==s.stamp)
     if(!events.length)return ''
     const lines=events.map(({s,r,ambiguous})=>{
      const label=ambiguous?'несколько записей':statuses[r[3]].toLocaleLowerCase('ru')+' · '+states[r[1]]+' · '+types[r[2]]
      return '<li>'+ent(issued(s.stamp)+' — '+label)+'</li>'
     })
     return detail('Другие даты · '+events.length,note('Показаны отдельные записи по номеру, начиная с последних. Сверьте реквизиты в реестре.')+'<ul>'+lines.join('')+'</ul>')
    }
    function source(s){
     const dest=span(today(),s.stamp)<=7?wrap(linkOut(urlDay(s.stamp),'Архив ЕЭК за '+issued(s.stamp)),'docLinks24'):
      note('ЕЭК хранит не все ранние выпуски. Для сверки откройте полный реестр.')
     return dest+detail('Сведения о выпуске',text('Официальные открытые данные ЕЭК. Изменения за '+issued(s.stamp)+'. Выпуск на '+date(s.stamp)+', 00:00 МСК.')+
      note('SHA-256 исходного архива')+'<code>'+ent(s.archive)+'</code>'+wrap(linkOut(Eac24.passport,'Описание данных ЕЭК'),'docLinks24'))
    }
    function display(rows,weekly,snapshot){
     const first=rows[0]
     if(!first)return note('В просмотренных ранних выпусках совпадений нет. Проверьте номер в самом реестре.')
     const {s,r,line,ambiguous}=first
     const title='ЕАЭС · в изменениях за '+issued(s.stamp)
     const link=source(s),more=pastDates(rows)
     if(ambiguous)return warn(title+' несколько записей по номеру. Сопоставьте их в реестре.')+link+more
     const other=snapshot?.total===1?snapshot.rows[0]:null
     const conflict=(weekly&&(weekly.ambiguous||weekly.r[1]!==r[1]||weekly.r[2]!==r[2]))||
       (other&&(other.country!==r[1]||other.type!==r[2]))||snapshot?.total>1||
       rows.some(e=>e.ambiguous||e.r[1]!==r[1]||e.r[2]!==r[2])
     const old=!conflict&&(weekly?.s?.stamp>s.stamp||!!other&&snapshot.h.date>s.stamp)
     const heading=title+' — '+statuses[r[3]].toLocaleLowerCase('ru')+'.'
     const trouble=['02','03','09'].includes(r[3])||!!(r[10]&4)||!r[4]||Eac24.checkPeriod(r[4],r[5],r[6],r[7])
     const wide=r.slice(4,8).some(Eac24.outside)
     const danger=conflict||!old&&trouble
     const spanText=(a,b)=>a&&b?'с '+date(a)+' по '+date(b):a?'с '+date(a):b?'до '+date(b):'нет дат'
     const details=text(types[r[2]]+' · '+states[r[1]]+'. Запись № '+nfmt(line)+'.')+
      text('Срок документа — '+spanText(r[4],r[5])+'. Период статуса — '+spanText(r[6],r[7])+'.')+
      (r[10]&1?note('В записи есть примечание. Откройте его в реестре.'):'')+
      (trouble?warn('Ограничение или даты требуют проверки. Сверьте более поздние сведения.'):'')+link
     if(wide)return warn(title+'. Дата за пределами диапазона программы. Сверьте срок по оригиналу.'+(old?' Есть более поздние сведения.':'')+
       (conflict?' Проверьте также страну и вид документа.':''))+
       detail('Даты и источник',text(heading)+details)+more
     if(conflict)return warn('Различаются реквизиты или найдено несколько записей. Статус по номеру не выбран. Сопоставьте страну и вид документа в реестре.')+
       detail('Запись за '+issued(s.stamp),text(heading)+details)+more
     return (danger?warn:note)(heading+(old?' Есть более поздние сведения.':' Последующий статус проверьте в реестре.'))+
       detail('Даты и источник',details)+more
    }
    // For a card 'id' is a digest. For the list the same control preloads the public days,
    // then invalidates any earlier local comparison. It never modifies private records.
    function mount(el,db,snapshot,id,weekly,focus,invalidate){
     if(!el)return
     const stamp=snapshot?.h?.date
     let plan
     try{plan=days(db)}catch{el.innerHTML=warn('Прежние выпуски не удалось проверить. Откройте реестр.');return}
     if(!plan.length){el.innerHTML=coverage(db,stamp);return}
     let serial=0,task=null
     const draw=(manual=false,move=false,stopped=false)=>{
      if(!el.isConnected)return
      if(Marks23.conflict()){el.innerHTML=warn(ask);return}
      const missing=plan.filter(v=>!received.has(v.sha256))
      const mb=missing.reduce((n,v)=>n+v.bytes,0)
      const amount=mb<1000000?nfmt(Math.max(1,Math.ceil(mb/1000)))+' КБ':nfmt(Math.ceil(mb/100000)/10)+' МБ'
      const done=plan.length-missing.length
      const caption='Ранние выпуски · '+done+' из '+plan.length
      const label=manual&&missing.length?'Повторить · '+amount:'Проверить ранние выпуски · '+amount
      const feed=issued(plan.at(-1).stamp)+(plan.length>1?' — '+issued(plan[0].stamp):'')
      const msg='Только доступные дни за период '+feed+'. Загружаются выпуски целиком, номер остаётся на устройстве.'
      const found=done&&id?lookup(db,id):[]
      const result=done&&id?display(found,weekly,snapshot):''
      if(found.length&&!weekly)DocView24.earlierMatch(el.closest('.docFold24')||el.parentElement?.querySelector('.docFold24'),db)
      // With no recent match, put any older evidence before the links and the no-match explanation.
      if(found.length&&!weekly&&!snapshot){
       const nearby=el.parentElement?.querySelector('.docFold24')
       if(nearby&&nearby.nextElementSibling===el)nearby.before(el)
      }
      const reason=stopped?note('Проверка остановлена. Можно продолжить с оставшихся дней.'):manual&&missing.length?
       warn(done?'Часть выпусков не открылась. Сверены только доступные дни.':'Не удалось проверить ранние выпуски. Повторите загрузку или откройте реестр.'):''
      el.innerHTML=coverage(db,stamp)+
       '<div role="status" tabindex="-1" class="docPastResult29">'+reason+result+
       (done?note(caption+(id?'':'. Для учёта выпусков повторите сверку списка.')):'')+'</div>'+
       (missing.length?wrap(b('lookBack',label,'secondary58')):'')+detail('Какие дни доступны',text(msg)+
         '<ul>'+plan.map(x=>'<li>'+ent(issued(x.stamp)+(received.has(x.sha256)?' · просмотрен':' · не проверен'))+'</li>').join('')+'</ul>')
      if(move)focus(el.querySelector('.docPastResult29')?.textContent?el.querySelector('.docPastResult29'):el.querySelector('button'))
     }
     draw()
     el.addEventListener('click',async e=>{
      const action=e.target.closest?.('button')?.dataset.doc24
      if(action==='stopLook'){serial++;task?.abort();draw(false,false,true);focus(el.querySelector('button'));return}
      if(action!=='lookBack'||!dialog.open||!el.isConnected)return
      const ticket=++serial
      const ctrl=task=new AbortController()
      const stop=()=>ctrl.abort()
      dialog.addEventListener('close',stop,{once:true})
      const live=()=>el.isConnected&&ticket===serial&&dialog.open&&!ctrl.signal.aborted
      el.innerHTML='<p role="status" class="docNote24">Проверяем выпуски…</p>'+arrow('stopLook','Остановить')
      const cancel=el.querySelector('button')
      focus(cancel)
      const queue=plan.filter(v=>!received.has(v.sha256))
      const one=async()=>{
       while(live()&&queue.length&&!Marks23.conflict()){
        const item=queue.shift()
        const prev=received.size
        try{await get(item,live,ctrl.signal)}catch{}
        if(!live())return
        if(invalidate&&received.size>prev)invalidate()
        el.querySelector('p').textContent='Ранние выпуски · '+countKnown(db)+' из '+plan.length
       }
      }
      try{await Promise.all([one(),one()])}
      finally{dialog.removeEventListener('close',stop);if(task===ctrl)task=null}
      if(live())draw(true,document.activeElement===cancel)
     })
    }
    return {lookup,latest,mount,coverage,countKnown,eligible}
   })()
