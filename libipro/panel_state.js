 // Redraw while checking the site without losing a reader's place. Nothing is
 // attached to storage or the network. Only controls inside this journal are read.
 const suspendedPanels=new WeakMap()
 function remembered(body,kind){
  if(kind!=='valid'&&!suspendedPanels.has(body)&&body.querySelector('.iprPortal,.iprNotices')){
   const copy=el('div',null),active=document.activeElement
   const keep={copy}
   for(const group of body.querySelectorAll('details')){
    const section=el('details',null,group.className)
    section.open=group.open
    if(group.dataset.iprCheck)section.dataset.iprCheck=group.dataset.iprCheck
    const part=group.querySelector('.iprReadForm')
    if(part){
     const form=el('div',null,'iprReadForm')
     const search=el('input',null)
     search.value=part.querySelector('input').value.slice(0,140)
     form.append(search,part.querySelector('select').cloneNode(true))
     form.lastChild.value=part.querySelector('select').value
     form.dataset.offset=part.dataset.offset
     section.append(form)
    }
    const proof=group.querySelector('[data-ipr-check]')
    if(proof?.open){
     const details=el('details',null)
     details.open=true;details.dataset.iprCheck=proof.dataset.iprCheck
     section.append(details)
    }
    copy.append(section)
   }
   if(body.contains(active)&&active.dataset.iprNode){
    keep.node=active.dataset.iprNode
    if(active.type==='search')keep.range=[active.selectionStart,active.selectionEnd]
   }
   suspendedPanels.set(body,keep)
  }
  return suspendedPanels.get(body)
 }
