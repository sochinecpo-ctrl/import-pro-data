 // All fifteen rows stay available in the original order. Never mix a cached
 // list with a different receipt, even while the page checks for a new release.
 function filterSources(wrap){
  const list=wrap.querySelector('.cloud-list272')
  if(!list)return
  const rows=[...list.children],old=wrap.querySelector('.iprChoose'),info=receipt.panel
  const all=new Set()
  if(current()!=='valid'||!info||rows.length!==15||rows.some(x=>{
   const k=x.dataset.source,o=info[k]
   if(!Array.isArray(o)||all.has(k))return true
   all.add(k)
   return x.classList.contains('seen')!==o[2]||!x.querySelector('.cloud-id272')?.textContent.endsWith(o[0])||!x.querySelector('.cloud-body272')?.textContent.includes('Последняя попытка · '+o[1])||!x.querySelector('.cloud-entry272')
  })){
   if(old){
    if(old===document.activeElement)wrap.querySelector('.cloud-list272 summary')?.focus({preventScroll:true})
    old.remove()
    for(const x of rows){
     x.hidden=false
     x.querySelector('.iprAlt')?.remove()
     const tag=x.querySelector('strong[data-ipr-lost]')
     if(tag){if(tag.textContent==='Нет ответа')tag.textContent='Нет данных';delete tag.dataset.iprLost}
    }
   }
   return
  }
  if(old)return
  const select=el('select',null,'iprChoose')
  select.setAttribute('aria-label','Показать источники')
  select.style.cssText='width:100%;min-width:0;min-height:50px!important;height:50px!important;font-size:16px'
  const groups=rows.map(x=>{
   const [,,ok,lost,extra]=info[x.dataset.source]
   const tag=x.querySelector('strong')
   if(lost&&tag?.textContent==='Нет данных'){tag.dataset.iprLost='';tag.textContent='Нет ответа'}
   if(extra)x.querySelector('.cloud-entry272').append(el('small',extra==='review'?'Резерв требует сверки':extra==='partial'?'Есть частичный резерв':'Только архив','iprAlt'))
   return [true,!ok,lost,extra&&extra!=='archive',ok]
  })
  ;['Все источники','Нужно проверить','Без ответа','С резервом','Файлы сверены'].forEach((label,i)=>{
   const n=groups.filter(row=>row[i]).length
   if(!n)return
   const option=el('option',label+' · '+n)
   option.value=i
   select.append(option)
  })
  select.onchange=()=>rows.forEach((x,i)=>x.hidden=!groups[i][select.value])
  list.before(select)
 }
