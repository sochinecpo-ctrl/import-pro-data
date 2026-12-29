   // Only long static dropdown labels need a second line. Keep the native
   // select in the tab order and leave option labels, codes and values intact.
   ;(()=>{
    if(!window.CSS?.supports?.('display','grid')||!CSS.supports('selector(:has(*))'))return
    const ids='select:is(#a272Filter,#a272At,#a272Source,#a272Scope,#a272Who,#term53,#view56,#v271filter,#placeOf58,#pairOriginA58,#pairOriginB58,#v22_diff,#q18_origin,[id^="w8-goods-"][id$="-origin"])'
    const canvas=document.createElement('canvas').getContext('2d')
    if(!canvas)return
    let pending=false
    const queue=()=>{
     if(!pending){pending=true;requestAnimationFrame(update)}
    }
    const sizes=typeof ResizeObserver==='function'?new ResizeObserver(queue):null
    const active=new Set()
    function restore(host){
     host.querySelector(':scope > .whole29')?.remove()
     host.classList.remove('choice29')
    }
    function update(){
     pending=false
     const visible=[]
     for(const el of active){
      if(!el.isConnected||!el.matches(ids)){
       sizes?.unobserve(el)
       active.delete(el)
      }
     }
     for(const host of document.querySelectorAll('.choice29')){
      if(!host.querySelector(':scope > '+ids))restore(host)
     }
     for(const el of document.querySelectorAll(ids)){
      if(!active.has(el)){sizes?.observe(el);active.add(el)}
      const host=el.parentElement
      if(!host?.matches('label,.which19,.a-field')||!el.getClientRects().length||el.multiple)continue
      const style=getComputedStyle(el),txt=el.selectedOptions[0]?.label.trim().replace(/\s+/gu,' ')||''
      const width=el.clientWidth-parseFloat(style.paddingLeft)-Math.max(24,parseFloat(style.paddingRight))
      canvas.font=style.fontWeight+' '+style.fontSize+' '+style.fontFamily
      if('letterSpacing'in canvas)canvas.letterSpacing=style.letterSpacing
      const long=width>20&&txt&&canvas.measureText(txt).width+1>width
      visible.push([host,long?txt:''])
     }
     // Do not repeat a complete filter in the next line. A unit, a change
     // or a hidden selector keeps the existing explanation.
     const filter=document.getElementById('v271filter')
     const summary=document.getElementById('v271currentFilter')
     const same=!!(summary&&filter?.getClientRects().length&&summary.textContent==='Фильтр · '+filter.selectedOptions[0]?.textContent)
     if(summary&&summary.classList.contains('same29')!==same)summary.classList.toggle('same29',same)
     for(const [host,txt] of visible){
      const old=host.querySelector(':scope > .whole29')
      if(!txt){if(old||host.classList.contains('choice29'))restore(host);continue}
      if(!old){
       const value=document.createElement('span')
       value.className='whole29'
       value.setAttribute('aria-hidden','true')
       value.textContent=txt
       host.append(value)
      }else if(old.textContent!==txt)old.textContent=txt
      if(!host.classList.contains('choice29'))host.classList.add('choice29')
     }
    }
    for(const event of ['input','change','focusin'])document.addEventListener(event,e=>{
     if(e.target?.matches?.(ids))queue()
    },true)
    window.addEventListener('resize',queue)
    window.addEventListener('pageshow',queue)
    document.addEventListener('toggle',queue,true)
    document.fonts?.ready.then(queue)
    new MutationObserver(queue).observe(document.body,{subtree:true,childList:true})
    queue()
   })()
