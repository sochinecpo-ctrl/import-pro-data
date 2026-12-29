"""Do not shorten results underneath a user pressing the search control."""

# Reserve debounce for text. Restore pending refresh on cancelled taps, with
# no synthetic click. Numeric codes are cheap and must be visible immediately.
DISPLAY = (
 ("   let catalogDelay58=0",
  r"""   let catalogDelay58=0,press43=null
   function exactKey43(value){
    const k=headCode58(value)
    return /^\d{4}\.\d{2}\.\d{3}\.\d$/.test(k)?k.replace(/\./g,''):k
   }
   function release43(e){
    if(!press43||(e?.pointerId!=null&&e.pointerId!==press43.id))return
    const item=press43
    press43=null
    if(item.input.isConnected&&item.input.value===item.raw&&book58.text!==item.raw)updateLookup58(item.input)
   }
   on('pointerdown',e=>{
    if(!e.isPrimary||e.button!==0||!e.target.closest?.('[data-w58="findCode26"]'))return
    const input=$d('lookup')
    if(!input||input.value===book58.text)return
    clearTimeout(catalogDelay58)
    press43={id:e.pointerId,input,raw:input.value}
   },true)
   for(const event of ['pointerup','pointercancel','blur'])listen(window,event,release43)"""),
 ("    if(fast)see()\n    else catalogDelay58=setTimeout(see,90)",
  r"""    if(fast||/^\d{10}$/.test(exactKey43(raw)))see()
    else catalogDelay58=setTimeout(see,90)"""),
 ("     if(first&&e.key==='Enter'&&first.dataset.code===headCode58(e.target.value))cardFor58(first.dataset.code)",
  "     if(first&&e.key==='Enter'&&first.dataset.code===exactKey43(e.target.value))cardFor58(first.dataset.code)"),
 ("    if(k==='chooseCode'){cardFor58(c);return true}",
  """    if(k==='chooseCode'){
     const input=$d('lookup')
     if(input&&b.closest('#directory58')&&book58.text!==input.value){
      updateLookup58(input,true)
      $d('ann').textContent='Запрос изменился. Выберите товар из нового списка.'
      focus58($d('directory').querySelector('.match58')||input)
      return true
     }
     cardFor58(c);return true
    }"""),
)
