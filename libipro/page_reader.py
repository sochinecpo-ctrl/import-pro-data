"""Keep a browser visit from publishing a partial journal.

The existing pinned application must still be recoverable byte for byte.
Only a background journal check has a page lifetime. Explicit file imports,
manual approvals and stored editions have their own independent guards.
"""

CORE = (
    (r"""  async function receive(q,fromDisk){""",
     r"""  async function receive(q,fromDisk,batch52){"""),
    (r"""   if(conn)try{
    const cache=await dataIO(target)""",
     r"""   if(conn&&!batch52.network)try{
    const cache=await dataIO(target)"""),
    (r"""    legal(!fromDisk)
    buf=await remote(q.path,q.bytes)
    data=await decodeLayer(q,buf)
    if(conn)try{await dataIO('',[[target,{sha:q.sha256,bytes:buf}]])}catch{alert('storage')}""",
     r"""    legal(!fromDisk)
    if(batch52.prepare)return ()=>receive(q,false,{...batch52,prepare:false,network:true})
    buf=await remote(q.path,q.bytes,batch52.signal)
    if(batch52.signal?.aborted)throw batch52.signal.reason
    data=await decodeLayer(q,buf)
    if(conn)batch52.writes.push([target,{sha:q.sha256,bytes:buf}])"""),
    (r"""  async function refresh(m,fromDisk=false){""",
     r"""  async function refresh(m,fromDisk=false,signal=null){"""),
    (r"""   mem.reading=true;notify()
   try{
    let trace
    const saved=mem.failures
    mem.failures=[]
    try{trace=await checkTrace(await receive(log.trace,fromDisk),log)}""",
     r"""   const batch52={signal,writes:[]},layers52={},saved=mem.failures
   mem.reading=true;notify()
   try{
    let trace
    mem.failures=[]
    try{trace=await checkTrace(await receive(log.trace,fromDisk,batch52),log)}"""),
    (r"""    mem.trace=trace;mem.log=log;mem.offline=fromDisk
    for(const k of Object.keys(mem.aux))if(!Object.hasOwn(log.layers,k))delete mem.aux[k]
    // One bad layer cannot impersonate or erase the other sources.
    for(const name of ['exchange','sugar','quotas','acts','practice']){
     const meta=log.layers[name]
     if(!meta)continue
     try{
      const answer=await receive(meta,fromDisk)
      mem.aux[name]=answer
     }catch{delete mem.aux[name];alert(name)}
    }
    if(!fromDisk&&conn)try{await dataIO('',[['sync272',{head:m.head,date:m.date,codes:m.codes,sync:log}]])}catch{alert('storage')}
   }finally{mem.reading=false;notify()}""",
     r"""    if(signal?.aborted)return
    // One bad layer cannot impersonate or erase the other sources.
    // Resolve all cache reads first. Never start a new request in response
    // to another request failing while WebKit is leaving the document.
    const names=['exchange','sugar','quotas','acts','practice'].filter(name=>log.layers[name])
    const staged=await Promise.allSettled(names.map(name=>receive(log.layers[name],fromDisk,{...batch52,prepare:true})))
    if(signal?.aborted)return
    const results=await Promise.allSettled(staged.map(async entry=>{
     if(entry.status!=='fulfilled')throw entry.reason
     return typeof entry.value==='function'?entry.value():entry.value
    }))
    if(signal?.aborted)return
    for(const [i,name] of names.entries()){
     try{
      const entry=results[i]
      legal(entry.status==='fulfilled')
      const answer=entry.value
      if(name==='exchange'&&log.steps.fx.state==='ok')legal(DayRates34.receipts(answer.data,log,trace.data.sources.fx))
      layers52[name]=answer
     }catch{alert(name)}
     if(signal?.aborted)return
    }
    if(!fromDisk&&conn&&!mem.failures.length)try{
     batch52.writes.push(['sync272',{head:m.head,date:m.date,codes:m.codes,release:m.release,event:m.event,sync:log}])
     await dataIO('',batch52.writes,m)
    }catch(e){
     if(e?.conflict52){if(!signal?.aborted)await restore();throw e}
     alert('storage')
    }
    if(signal?.aborted)return
    mem.trace=trace;mem.log=log;mem.offline=fromDisk
    for(const k of Object.keys(mem.aux))if(!Object.hasOwn(layers52,k))delete mem.aux[k]
    Object.assign(mem.aux,layers52)
   }finally{
    if(signal?.aborted)mem.failures=saved
    mem.reading=false;notify()
   }"""),
    (r""" async function remote(path,limit){""",
     r""" async function remote(path,limit,visit52=null){"""),
    (r"""  const ctrl=new AbortController(),t=setTimeout(()=>ctrl.abort(),cloud272.allowed(path)?70000:22000)""",
     r"""  if(visit52?.aborted)throw visit52.reason
  const ctrl=new AbortController(),t=setTimeout(()=>ctrl.abort(),cloud272.allowed(path)?70000:22000)
  const leave52=()=>ctrl.abort()
  visit52?.addEventListener('abort',leave52,{once:true})"""),
    (r"""   must(transferOK272(r,limit),'Файл обновления недоступен.')
   return await stream(r.body,limit)
  }finally{clearTimeout(t)}
 }""",
     r"""   must(transferOK272(r,limit),'Файл обновления недоступен.')
   return await stream(r.body,limit)
  }finally{clearTimeout(t);visit52?.removeEventListener('abort',leave52)}
 }"""),
    (r""" async function check(){
  if(live.busy||!web||live.loading)return
  live.busy=true;live.cloud.lastRead=Date.now();notify()""",
     r""" let left52=false,leaving52=false,reading52=null,resume52=false,resumeProbe83=null,lastProbe83=-Infinity
 function resumeCheck52(){
  if(!resume52||left52||leaving52||live.busy||live.loading||live.blocked)return
  resume52=false
  if(!(transient&&live.pending))void check()
 }
 if(web){
  function stopReading52(){
   if(resumeProbe83){resumeProbe83.abort();resumeProbe83=null;lastProbe83=-Infinity}
  if(reading52){resume52=true;reading52.abort()}
  }
  function return52(){
   leaving52=false;left52=false;resumeCheck52()
  }
  // WebKit may reject requests while the old document is still visible.
  // No prompt here. If navigation is cancelled, resume on the next action.
  window.addEventListener('beforeunload',()=>{leaving52=true;stopReading52()})
  window.addEventListener('pagehide',()=>{left52=true;stopReading52()})
  window.addEventListener('pageshow',return52)
  for(const type of ['pointerdown','keydown','input','click','focus'])window.addEventListener(type,e=>{
   if(leaving52&&!left52&&e.isTrusted)return52()
  },{passive:true,capture:true})
 }
 async function check(){
  if(live.busy||!web||live.loading)return
  if(left52||leaving52){resume52=true;return}
  resume52=false
  reading52=new AbortController()
  const visit52=reading52.signal
  live.busy=true;live.cloud.lastRead=Date.now();notify()"""),
    (r"""   const m=await manifest(parse(await remote('manifest.json',900000)))""",
     r"""   const m=await manifest(parse(await remote('manifest.json',900000,visit52)))
   if(visit52.aborted)return"""),
    (r"""   if(m.sync){await cloud272.refresh(m);target=m}
   else if(live.cloud.log)live.cloud.offline=true
   await useManifest(m,null);live.online=true
  }catch(e){live.fault=restriction272()||issue(e);live.message=live.fault;live.online=false;live.cloud.offline=true}
  finally{live.busy=false;notify()}""",
     r"""   if(m.sync){await cloud272.refresh(m,false,visit52);target=m}
   else if(live.cloud.log)live.cloud.offline=true
   if(visit52.aborted)return
   await useManifest(m,null);live.online=true
  }catch(e){
   if(visit52.aborted)return
   live.fault=restriction272()||issue(e);live.message=live.fault;live.online=false;live.cloud.offline=true
  }finally{
   reading52=null
   if(visit52.aborted){live.online=false;live.cloud.offline=true;target=null}
   live.busy=false;notify();resumeCheck52()
  }"""),
    (r"""  if(!raw?.startsWith('web272:'))return raw""",
     r"""  if(!raw?.startsWith('web272:'))return raw
  if(left52||leaving52||reading52?.signal.aborted)throw new DOMException('Переход на другую страницу.','AbortError')"""),
    (r""" function dataIO(name,list,revision=null){""",
     r""" // Two tabs may finish requests for the same edition in reverse order.
 // Compare the journal in the transaction that will replace its layers.
 function orderJournal52(m,previous){
  if(!previous?.sync)return
  try{cloud272.report(previous.sync,previous)}catch{return}
  const serial=Number.isSafeInteger(previous.release)&&previous.release>0
  if(serial)order272(m,previous)
  if(m.event==='rollback'&&(!serial||m.release>previous.release))return
  const prior=Date.parse(previous.sync.at),next=Date.parse(m.sync.at)
  must(next>prior||(next===prior&&canonical(previous.sync)===canonical(m.sync)),
   'В другой вкладке уже сохранён более новый или отличный журнал. Откройте страницу заново.')
 }
 function dataIO(name,list,revision=null){"""),
    (r"""    const fence=store.get(RECALL_KEY),current=store.get('active')""",
     r"""    const journal=list.some(([k])=>k==='sync272')?store.get('sync272'):null
    const fence=store.get(RECALL_KEY),current=store.get('active')"""),
    (r"""      order272(revision,current.result)
      save()
     }catch(e){reason=e;tx.abort()}""",
     r"""      order272(revision,current.result)
      if(journal)orderJournal52(revision,journal.result)
      save()
     }catch(e){
      reason=journal?Object.assign(new Error(e.message),{conflict52:true}):e
      tx.abort()
     }"""),
)
