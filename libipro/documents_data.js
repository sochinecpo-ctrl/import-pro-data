   // Search recent public changes entirely on the device. Never put a number,
   // name, shipment id, code or search fragment in a URL or an HTTP request.
   const Eac24=(()=>{
    const {bytesFor,bounded,validDay}=Marks23
    const need=v=>{if(!v)throw Error('Сверьте файл ЕАЭС')}
    const version='ipro-eac/1'
    const registry='https://tech.eaeunion.org/tech/registers/35-1'
    const passport=registry+'/ru/registry-card'
    const base='https://opendata.eaeunion.org/registry-archives/OP35.1_v1.0.1_delta_'
    const issuerURL='https://tech.eaeunion.org/tech/ru/registers/36'
    const accreditation={'01':'Действует','02':'Частично приостановлена','03':'Приостановлена','04':'Прекращена'}
    const bodyState={'01':'Действует','02':'Исключён из реестра'}
    const statuses={'01':'Действует','02':'Приостановлен','03':'Прекращён','04':'Продлён','05':'Возобновлён','09':'Истёк срок действия'}
    const types={'05':'Сертификат ТР ЕАЭС','10':'Декларация ТР ЕАЭС','15':'Сертификат по единой форме','20':'Декларация по единой форме'}
    const states={RU:'Россия',KZ:'Казахстан',KG:'Кыргызстан',AM:'Армения',BY:'Беларусь'}
    const checkNames={app:'Заявитель',maker:'Изготовитель',item:'Наименование продукции',body:'Орган',bodyId:'Номер органа',model:'Позиция в перечне продукции'}
    const areas=Object.keys(checkNames)
    const ownKey=(dict,k)=>typeof k==='string'&&Object.hasOwn(dict,k)
    const int=(v,lim)=>Number.isSafeInteger(v)&&v>0&&v<=lim
    const hash=v=>typeof v==='string'&&/^[0-9a-f]{64}$/.test(v)
    const norm=v=>String(v??'').normalize('NFC').toUpperCase().trim().replace(/\s+/gu,' ')
    const digest=async bytes=>new Uint8Array(await crypto.subtle.digest('SHA-256',bytes))
    const tag=async(s,n=32)=>btoa(String.fromCharCode(...(await digest(new TextEncoder().encode(s))).subarray(0,n)))
      .replace(/\+/g,'-').replace(/\//g,'_').replace(/=/g,'')
    const number=s=>{const t=norm(s);need(t.length>=6&&t.length<=180&&!/[\u0000-\u001f\u007f\u202a-\u202e\u2066-\u2069]/u.test(t));return tag('EAC1|'+t)}
    const shifted=(d,n)=>new Date(Date.parse(d)+n*86400000).toISOString().slice(0,10)
    const span=(d,t=today())=>validDay(d)?Math.round((Date.parse(d)-Date.parse(t))/86400000):null
    const urlDay=d=>{need(validDay(d));return base+d+'.zip'}
    const slot=d=>(new Date(d).getUTCDay()+6)%7
    function info(){
     const q=JSON.parse(document.getElementById('iproSourceReceipt')?.textContent||'null')?.eac
     need(q?.format===version&&validDay(q.target)&&Number.isFinite(Date.parse(q.attempted))&&
       q.target===Feed27.cloud.dayMSK(Date.parse(q.attempted))&&Array.isArray(q.days)&&q.days.length<=7)
     const taken=new Set()
     need(['ok','review','skipped','limited','unavailable'].includes(q.orgStatus)&&(!q.org?q.orgStatus!=='ok':true))
     for(const s of [...q.days,...(q.org?[q.org]:[])]){
      need(validDay(s.stamp)&&s.stamp<=q.target&&hash(s.archive)&&hash(s.sha256)&&int(s.size,55000000)&&
       int(s.bytes,12000000)&&int(s.count,48000)&&(s===q.org?s.count>=2400&&s.count<=16000&&s.bytes<=2500000:!taken.has(slot(s.stamp)))&&
       Date.parse(s.at)<=Date.parse(q.attempted)&&s.stamp<=Feed27.cloud.dayMSK(Date.parse(s.at)))
      if(s!==q.org)taken.add(slot(s.stamp))
     }
     return q
    }
    // Historical publication slots contain public, reduced rows only. The search key never enters a URL.
    async function pastBytes(s,ix,cancel){
     need(hash(s.sha256)&&int(s.bytes,2600000)&&Number.isSafeInteger(ix)&&ix>=0&&ix<60)
     const check=async b=>b instanceof Uint8Array&&b.length===s.bytes&&
      Array.from(await digest(b),n=>n.toString(16).padStart(2,'0')).join('')===s.sha256
     const saved=await slotCache(ix+100)
     if(await check(saved?.bytes))return saved.bytes
     const buf=await bytesFor(s,'eac-log-'+String(ix).padStart(2,'0')+'.bin','eacPast29_'+ix,cancel)
     need(await check(buf))
     void slotCache(ix+100,{bytes:buf})
     return buf
    }
    // This cache contains public, digest-checked archives only. A missing or
    // older cache entry cannot satisfy a new receipt.
    async function slotCache(ix,write=null){
     if(location.protocol==='file:'||!globalThis.indexedDB)return null
     return new Promise(resolve=>{
      let db,done=false
      const end=value=>{if(db)db.close();if(!done){done=true;clearTimeout(timer);resolve(value)}}
      const timer=setTimeout(()=>end(null),1600)
      const req=indexedDB.open('ipro-eac-public-v1',1)
      req.onupgradeneeded=()=>req.result.createObjectStore('days')
      req.onerror=req.onblocked=()=>end(null)
      req.onsuccess=()=>{
       db=req.result
       if(done){db.close();return}
       try{
        const tx=db.transaction('days',write?'readwrite':'readonly'),store=tx.objectStore('days')
        const op=write?store.put(write,ix):store.get(ix)
        tx.onabort=tx.onerror=()=>end(null)
        tx.oncomplete=()=>end(op.result)
       }catch{end(null)}
      }
     }).catch(()=>null)
    }
    function validate(x,s){
     const extended=x?.format==='ipro-eac-day/2'
     need((extended||x?.format===version)&&x.stamp===s.stamp&&x.archive===s.archive&&x.size===s.size&&
        Array.isArray(x.rows)&&x.rows.length===s.count)
     const map=new Map()
     for(let i=0;i<x.rows.length;i++){
      const r=x.rows[i]
      need(Array.isArray(r)&&r.length===(extended?13:12))
      if(extended){
       const extra=r[12]
       need(Array.isArray(extra)&&extra.length===3)
       const [state,ids,registered]=extra
       need((state===''||ownKey(states,state))&&Array.isArray(ids)&&ids.length<=2&&
        ids.every((n,j)=>typeof n==='string'&&/^[a-zA-Z0-9_-]{43}$/.test(n)&&(!j||n>ids[j-1]))&&
        (registered===''||validDay(registered)))
      }
      const [k,c,t,v,d,e,f,g,trs,codes,bits,checks]=r
      need(typeof k==='string'&&/^[a-zA-Z0-9_-]{43}$/.test(k)&&ownKey(states,c)&&ownKey(types,t)&&ownKey(statuses,v)&&
       [d,e,f,g].every(a=>a===''||validDay(a))&&Array.isArray(trs)&&trs.length<=70&&Array.isArray(codes)&&codes.length<=5000&&
       trs.every(a=>typeof a==='string'&&/^ТР (?:ТС|ЕАЭС) \d{3}\/\d{4}$/u.test(a))&&
       codes.every(a=>typeof a==='string'&&/^\d{10}$/.test(a))&&Number.isSafeInteger(bits)&&bits>=0&&bits<=31&&
       Array.isArray(checks)&&checks.length===6&&checks.every((a,j)=>Array.isArray(a)&&a.length<=(j===4?1:32)&&
         a.every(z=>typeof z==='string'&&(j===4?/^[a-zA-Z0-9_-]{43}$/:/^[a-zA-Z0-9_-]{22}$/).test(z))))
      if(!map.has(k))map.set(k,[])
      map.get(k).push(i)
     }
     return {map,rows:x.rows,s}
    }
    function authority(x,s){
     const extended=x?.format==='ipro-issuers/2'
     need((extended||x?.format==='ipro-issuers/1')&&x.stamp===s.stamp&&x.archive===s.archive&&x.size===s.size&&
        Array.isArray(x.rows)&&x.rows.length===s.count)
     const ids=new Map(),numbers=new Map(),cc=new Set()
     const ok=k=>typeof k==='string'&&/^[a-zA-Z0-9_-]{43}$/.test(k)
     for(const r of x.rows){
      need(Array.isArray(r)&&r.length===(extended?11:10))
      if(extended)need(r[10]===''||validDay(r[10]))
      const [k,keys,c,t,v,d,e,f,g,h]=r
      need(ok(k)&&!ids.has(k)&&Array.isArray(keys)&&keys.length>0&&keys.length<3&&keys.every(ok)&&new Set(keys).size===keys.length&&
        ownKey(states,c)&&['01','02','03'].includes(t)&&ownKey(bodyState,v)&&ownKey(accreditation,e)&&
        [d,f,g].every(validDay)&&(h===''||validDay(h)))
      ids.set(k,r)
      cc.add(c)
      for(const no of keys){
       if(!numbers.has(no))numbers.set(no,[])
       numbers.get(no).push(r)
      }
     }
     need(cc.size===5)
     return {ids,numbers,s}
    }
    const issuerToken=value=>tag('Issuer1|'+norm(value))
    async function issuer(db,entry,value='',issued='',cc=''){
     const authority=db?.org
     if(!authority)return {unknown:true}
     const {ids,numbers,s}=authority,manual=norm(value),ambiguous=!!entry?.ambiguous
     if(ambiguous&&!manual)return {ambiguous}
     const doc=ambiguous?null:entry?.r,fromDoc=doc?.[11]?.[4]?.[0]||''
     const [agency='',refs=[],dateInDoc='']=doc?.[12]||[]
     const registered=doc?.[1]||cc
     if(registered&&(cc&&cc!==registered||agency&&agency!==registered))return {country:true}
     const row=fromDoc?ids.get(fromDoc):null
     const matched=manual?numbers.get(await issuerToken(manual))||[]:[]
     const fromNumbers=refs.map(k=>numbers.get(k)||[])
     if(matched.length>1||fromNumbers.some(list=>list.length>1))return {several:true}
     if(manual&&!matched.length)return {missing:true,known:!!row}
     const candidates=new Set([row,matched[0],...fromNumbers.map(list=>list[0])].filter(Boolean))
     if(candidates.size>1)return {conflict:true}
     const [org]=candidates
     if(!org)return doc?.length===12&&!manual?{limited:true}:{missing:true}
     if(fromNumbers.some(list=>!list.length))return {reference:true}
     if(registered&&org[2]!==registered||agency&&org[2]!==agency)return {country:true}
     if(org[3]!=='01')return {other:true}
     const dates=[dateInDoc,org[10]||'']
     const difference=!!(dates[0]&&dates[1]&&dates[0]!==dates[1])
     const ahead=dates.some(t=>t>s.stamp)
     // A number, even together with the accreditation date, does not
     // establish a link. Never expose the status of a suggested body.
     if(!row&&!manual)return {indirect:true,dates,difference,ahead,s,hasId:!!fromDoc,agency:!!agency}
     const issues=[]
     if(doc?.length===12)issues.push('В этом выпуске нет данных для сверки номера и даты аккредитации. Сверьте их по оригиналу.')
     if(ambiguous)issues.push('Этот номер документа встречается несколько раз. Автоматическая привязка отключена.')
     if(!row)issues.push('Связь с документом не установлена. Сверьте орган вручную.')
     if(ahead)issues.push('Дата регистрации аккредитации позже даты данных об органе.')
     if(org[4]==='02')issues.push(org[6]==='01'?'Орган исключён из реестра ЕАЭС. Отметка «Действует» относится только к аккредитации. Сверьте решение.':'Орган исключён из реестра ЕАЭС. Проверьте основание и дату решения.')
     if(org[6]!=='01')issues.push('Есть ограничение аккредитации. Сверьте область и сроки.')
     if(org[8]>s.stamp||org[5]>s.stamp||org[7]>s.stamp||org[9]&&org[8]>org[9])issues.push('Даты в реестре органов требуют сверки.')
     if(issued&&validDay(issued)){
      if(issued>s.stamp)issues.push('Сведения об органе получены за период до выдачи документа.')
      if(issued<org[8]||org[9]&&issued>org[9])issues.push('Выдача вне указанного срока аккредитации.')
      else if(dateInDoc&&issued<dateInDoc)issues.push('Документ выдан раньше даты регистрации аккредитации, указанной в его карточке.')
      if(org[4]==='02'&&issued>=org[5])issues.push('Выдача в день исключения органа или позже. Нужна проверка решения.')
      if(org[6]!=='01'&&issued>=org[7])issues.push('Выдача в день изменения аккредитации или позже. Проверьте документ отдельно.')
     }
     return {org,issues,s,linked:!!row,dates,difference,ambiguous}
    }
    const memory=new Map()
    async function one(s,org=false){
     const id=(org?'org|':'day|')+s.sha256
     if(memory.has(id)){
      const held=memory.get(id)
      need(held.s.archive===s.archive&&held.s.size===s.size&&held.s.count===s.count&&held.s.stamp===s.stamp&&held.s.bytes===s.bytes)
      return {...held,s}
     }
     const ix=org?7:slot(s.stamp),check=async b=>b instanceof Uint8Array&&b.length===s.bytes&&
       Array.from(await digest(b),n=>n.toString(16).padStart(2,'0')).join('')===s.sha256
     const read=await slotCache(ix)
     let buf=read?.bytes
     const saved=await check(buf)
     if(!saved)buf=await bytesFor(s,'eac-'+ix+'.json.gz','eacLocal24_'+ix)
     need(saved||await check(buf))
     const binary=await bounded(new Blob([buf]).stream().pipeThrough(new DecompressionStream('gzip')),org?8000000:36000000)
     const obj=(org?authority:validate)(JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(binary)),s)
     if(!saved)void slotCache(ix,{bytes:buf})
     memory.set(id,obj)
     return obj
    }
    let busy
    async function load(){
     if(busy)return busy
     busy=(async()=>{
      need(await globalThis.assetCheck27)
      const q=info(),queue=[...q.days],received=[],fail=[]
      const read=async()=>{
       while(queue.length){
        const s=queue.shift()
        try{received.push(await one(s))}
        catch{fail.push(s.stamp)}
       }
      }
      await Promise.all([read(),read()])
      received.sort((a,b)=>b.s.stamp.localeCompare(a.s.stamp))
      let complete=0,total=0
      for(const d of received){
       total+=d.rows.length
       if(shifted(q.target,-complete)===d.s.stamp)complete++
      }
      const held=Object.values(q.tried||{}).some(x=>x!=='ok')
      let org=null
      if(q.org)try{org=await one(q.org,true)}catch{}
      return {q,received,fail,complete,total,held,org}
     })()
     try{return await busy}finally{busy=null}
    }
    function lookup(db,key){
     const data=[]
     for(const day of db.received){
      const ix=day.map.get(key)||[]
      for(const i of ix)data.push({s:day.s,line:i+1,r:day.rows[i],ambiguous:ix.length!==1})
     }
     return data
    }
    function hint(db,code){
     if(!/^\d{10}$/.test(code))return []
     const rules=new Map(),seen=new Set()
     for(const d of db.received)for(const r of d.rows){
      if(seen.has(r[0]))continue
      seen.add(r[0])
      if(!r[9].includes(code)||d.map.get(r[0]).length!==1)continue
      for(const tr of r[8]){
       if(!rules.has(tr))rules.set(tr,{tr,sample:d.s.stamp,line:d.map.get(r[0])[0]+1,count:0})
       rules.get(tr).count++
      }
     }
     return [...rules.values()].sort((a,b)=>b.count-a.count||a.tr.localeCompare(b.tr))
    }
    // Use the same technical range as the optional reference (days 1..65534).
    // Preserve each published value in evidence. This is not a legal validity limit.
    const outside=d=>!!d&&(!validDay(d)||d<'1900-01-01'||d>'2079-06-04')
    function checkPeriod(start,end,since,to,at=today()){
     return [start,end,since,to].some(outside)||!since||!!(start&&end&&start>end||since&&to&&since>to||
        start&&start>at||end&&end<at||since&&since>at||to&&to<at)
    }
    function caution(entry,at=today()){
     if(!entry)return []
     const {r,ambiguous}=entry,issues=[]
     if(ambiguous)issues.push('В выпуске несколько записей с этим номером. Статус требует сверки.')
     if(['02','03','09'].includes(r[3]))issues.push('В реестре есть ограничение или истёк срок. Проверьте последующие изменения.')
     if(r.slice(4,8).some(outside))issues.push('Дата за пределами диапазона программы. Сверьте срок по оригиналу.')
     if(r[10]&4)issues.push('Даты в записи противоречат друг другу.')
     if(r[4]>at)issues.push('Срок действия ещё не начался.')
     if(!r[5])issues.push('Срок не указан. Уточните его по документу.')
     else if(r[5]<at&&r[3]!=='09')issues.push('Дата окончания прошла. Сверьте продление.')
     if(!r[6])issues.push('Нет даты начала статуса.')
     if(r[6]>at||r[7]&&r[7]<at)issues.push('Дата проверки вне срока этого статуса. Уточните текущее состояние.')
     if(r[10]&1)issues.push('В исходном архиве есть примечание. Прочтите его в карточке.')
     if(r[10]&2)issues.push('В записи есть неполные коды. Сопоставлены только десятизначные.')
     if(r[10]&16)issues.push('Часть длинных полей не вошла в сверку.')
     return issues
    }
    async function compare(entry,fields){
     const r=entry.r,res=[]
     for(const [id,value] of Object.entries(fields)){
      const input=norm(value)
      if(!input)continue
      let options=[],check=input,label=checkNames[id]
      if(id==='code'){label='Код ТН ВЭД';options=r[9]}
      else if(id==='rule'){label='Техрегламент';options=r[8]}
      else if(id==='country'){label='Страна регистрации';options=[r[1]]}
      else if(id==='docType'){label='Вид документа';options=[r[2]]}
      else if(id==='from'||id==='to'){
       label=id==='from'?'Начало действия':'Окончание действия'
       options=[r[id==='from'?4:5]].filter(Boolean)
       if(outside(input)||options.some(outside)){res.push({id,label,state:'different'});continue}
      }else{
       need(ownKey(checkNames,id))
       options=r[11][areas.indexOf(id)]
       check=id==='bodyId'?await issuerToken(input):await tag(r[0]+'|'+id+'|'+input,16)
      }
      res.push({id,label,state:!options.length?'unknown':options.includes(check)?'equal':'different'})
     }
     return res
    }
    return {pastBytes,outside,checkPeriod,issuer,issuerURL,accreditation,bodyState,number,norm,tag,info,span,shifted,registry,passport,urlDay,states,statuses,types,checkNames,ownKey,load,lookup,hint,caution,compare}
   })()
