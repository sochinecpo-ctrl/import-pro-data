"""Reconcile a fresh visit with the latest verified publication without switching a user's work."""

# The outer document and the ledger are independent GitHub Pages resources.
# Probe only the ledger on a short return. A changed digest must enter the
# same validated update path as a normal visit. Local HTML stays offline.
CORE = (
    ("   onNew(fn){trigger=fn},",
     """   onNew(fn){trigger=fn},
   untouched83(){return !gesture},
   waitingFile83(){return !!(transient&&live.pending)},
   async resume83(old,readAt){
    if(!web||!old||!ident.test(old.sha256)||transient||resumeProbe83)return
    const elapsed=Date.now()-lastProbe83
    if(elapsed>=0&&elapsed<4000)return
    const safe=()=>!left52&&!leaving52&&!document.hidden&&!document.prerendering&&
       !live.loading&&!live.busy&&!mem.reading&&!live.blocked&&!transient&&mem.lastRead===readAt
    if(!safe())return
    lastProbe83=Date.now()
    const controller=resumeProbe83=new AbortController()
    try{
     let same=false
     try{
      const bytes=await remote('manifest.json',900000,controller.signal)
      same=bytes.length===old.bytes&&await hash(bytes)===old.sha256
     }catch{}
     if(!controller.signal.aborted&&!same&&safe())await check()
    }finally{if(resumeProbe83===controller)resumeProbe83=null}
   },"""),
)

# Keep the no-touch rule strict. The only piece added to the canonical URL
# is a server timestamp, never a product, document number or device identifier.
RETURN = r"""   function checkVisible27(event){
    const s=feedState27
    if(document.hidden||document.prerendering||!s.web||s.loading||s.busy||s.blocked||Feed27.cloud.waitingFile83()||s.cloud.reading||!s.cloud.lastRead)return
    const last=s.cloud.lastRead,age=Date.now()-last
    const newDay=Feed27.cloud.dayMSK(last)!==today()
    const resumed=event?.type==='visibilitychange'||(event?.type==='pageshow'&&event.persisted)
    if(newDay||age>=1800000||age<0||resumed&&(!s.online||s.cloud.offline||s.cloud.failures.length)){
     void Feed27.check()
     return
    }
    if(!resumed||age<4000)return
    const node=document.getElementById('iproSourceReceipt')
    if(!node)return
    let receipt
    try{receipt=JSON.parse(node.textContent)}catch{return}
    if(receipt?.format==='ipro-display/1')void Feed27.cloud.resume83(receipt.manifest,last)
   }"""

REOPEN = r"""    let changing83=false
    function renewPage83(){
     if(changing83||document.hidden||document.prerendering||!feedState27.web||
        document.documentElement.dataset.iprEdition!=='mismatch'||!Feed27.cloud.untouched83()||
        document.activeElement&&document.activeElement!==document.body&&document.activeElement!==document.getElementById('flow53')||
        window.scrollY>0||!empty())return
     const s=feedState27,m=s.remote,c=s.cloud,r=m?.sync
     if(!m||!r||s.loading||s.busy||s.blocked||s.fault||!s.online||c.offline||c.reading||c.failures.length||
        Feed27.cloud.waitingFile83()||r!==c.log||!c.trace||m.event==='rollback'||r.status==='rollback'||r.head!==m.head||r.day!==today())return
     const src=document.getElementById('iproSourceReceipt')
     if(!src)return
     let old
     try{old=JSON.parse(src.textContent)}catch{return}
     const time=Date.parse(r.at),from=Date.parse(old?.at)
     if(old?.format!=='ipro-display/1'||!Number.isFinite(time)||!Number.isFinite(from)||
        time<=from||time>Date.now()+300000||Feed27.cloud.dayMSK(time)!==r.day||
        m.release<old.release||m.release===old.release&&m.head!==old.edition)return
     const u=new URL(location.href)
     if(u.hash&&u.hash!=='#invoice'||u.username||u.password||u.search&&!/^\?ipro=[0-9]{13}$/.test(u.search)||
        Number(u.searchParams.get('ipro'))>=time||!u.pathname.endsWith('/')&&!u.pathname.endsWith('/index.html'))return
     if(!/^[0-9]{13}$/.test(String(time)))return
     u.search='?ipro='+time
     changing83=true
     try{location.replace(u.href)}catch{changing83=false}
    }
    function checkPublication83(){
     if(document.documentElement.dataset.iprEdition==='mismatch')queueMicrotask(renewPage83)
    }
    Feed27.on(checkPublication83)
    document.addEventListener('ipro:edition',checkPublication83)
    document.addEventListener('visibilitychange',checkPublication83)
    checkPublication83()
"""

DISPLAY = (
    ("    Feed27.cloud.onNew(async(m,allowed)=>{", REOPEN+"    Feed27.cloud.onNew(async(m,allowed)=>{"),
)
