// Exact two-dimensional assignment. One source line is indivisible. Stop when ambiguity is proven.
// Integer arithmetic and a hard search budget distinguish "unknown" from "no solution".
const match127=(()=>{
 const {integer,digits,fmt,key,get,id,roles,fail}=dossier127
 function solve(orders,boxes,maxSteps=90000){
  if(!orders.length||!boxes.length||orders.length>20||boxes.length>40)return {state:'limit'}
  if(new Set(orders.map(x=>x.po)).size!==orders.length||orders.some(o=>!o.po))return {state:'unknown'}
  if([...orders,...boxes].some(x=>typeof x.q!=='bigint'||x.q<=0n||typeof x.w!=='bigint'||x.w<0n))return {state:'unknown'}
  function sum(list,k){return list.reduce((t,row)=>t+row[k],0n)}
  if(sum(orders,'q')!==sum(boxes,'q')||sum(orders,'w')!==sum(boxes,'w'))return {state:'none',steps:0}
  const work=orders.map(o=>({...o}))
  const list=boxes.map((box,index)=>({...box,index})).sort((a,b)=>Number(!!b.po)-Number(!!a.po)||(a.q===b.q?0:a.q>b.q?-1:1))
  let steps=0,limited=false
  const path=[],examples=[],dead=new Set()
  function assign(n){
   if(++steps>maxSteps){limited=true;return}
   if(n===list.length){
    if(work.every(x=>x.q===0n&&x.w===0n))examples.push(path.slice())
    return
   }
   const sig=n+'/'+work.map(x=>x.q+':'+x.w).join('/')
   if(dead.has(sig))return
   const current=examples.length,b=list[n]
   for(const o of work){
    if(b.po&&b.po!==o.po||b.q>o.q||b.w>o.w||b.q===o.q&&b.w!==o.w)continue
    o.q-=b.q;o.w-=b.w
    path[b.index]=o.po
    assign(n+1)
    o.q+=b.q;o.w+=b.w
    if(limited||examples.length>1)return
   }
   if(!limited&&current===examples.length&&dead.size<16000)dead.add(sig)
  }
  assign(0)
  return {state:limited?'limit':examples.length>1?'ambiguous':examples.length?'unique':'none',steps,
          assignment:!limited&&examples.length===1?examples[0]:null}
 }
 function units(row,k){
  const value=get(row,k)
  return value===null?null:integer(value,6)
 }
 const amount=n=>digits(n,6).replace(/0+$/u,'').replace(/\.$/,'')
 function inspect(files){
  const relevant=files.filter(f=>['invoice','packing'].includes(f.role))
  const groups=new Map(),issues=[],reviews=[]
  for(const doc of relevant)for(const row of doc.rows){
   const token=get(row,'sku')||get(row,'model')
   if(!token)continue
   if(!groups.has(token))groups.set(token,{invoice:[],packing:[]})
   groups.get(token)[doc.role].push({doc,row,po:get(row,'po'),carton:get(row,'carton'),unit:get(row,'unit'),
      q:units(row,'quantity'),w:units(row,'net')})
  }
  for(const [sku,{invoice,packing}] of groups){
   if(!invoice.length||!packing.length||!invoice.some(x=>x.po)&&!packing.some(x=>x.po)&&invoice.length+packing.length===2)continue
   const list=[...invoice,...packing],record={sku,invoice,packing,breakdown:[],status:'unknown'}
   reviews.push(record)
   const reason=(why,k='po',items=list)=>{
    issues.push({group:sku,k,state:'review',reason:why,title:'Проверить разбивку по заказам',
     entries:items.map(x=>compare127.ref(x.doc,x.row,k,x.row.fields[k]||x.row.fields.sku||x.row.fields.model))})
    record.why=why
   }
   const measures=new Set(list.map(x=>x.unit))
   if(new Set(invoice.map(x=>x.doc)).size!==1||new Set(packing.map(x=>x.doc)).size!==1||
      list.some(x=>x.row.fields.po?.v===null)){
    reason('Несколько файлов одного типа или неоднозначный заказ. Проверьте пары документов по отдельности.');continue
   }
   if(measures.size!==1||measures.has(null)||list.some(x=>x.q===null||x.q<=0n||x.w===null)){
    reason('Нужны количество, общая единица измерения и нетто в кг для каждой позиции.');continue
   }
   for(const x of list){
    if(x.row.fields.container&&!logistics127.iso(get(x.row,'container')).ok)
     reason('Номер контейнера не прошёл проверку. Сверьте запись по перевозочным документам.','container',[x])
   }
   const boxes=new Map()
   for(const x of packing)if(x.carton){
    const box=JSON.stringify([get(x.row,'container'),x.carton])
    if(boxes.has(box))reason('Коробка повторяется в одном контейнере. Сверьте две строки с упаковочным листом.','carton',[boxes.get(box),x])
    boxes.set(box,x)
   }
   function total(rows,k){return rows.reduce((n,x)=>n+x[k],0n)}
   const summarise=(po,a,b)=>{
    const parts={}
    for(const [key,k,label] of [['q','quantity','Количество'],['w','net','Нетто, кг']]){
     const left=a.length?total(a,key):null,right=b.length?total(b,key):null
     const delta=left!==null&&right!==null?right-left:null
     parts[key]={left:left===null?'—':amount(left),right:right===null?'—':amount(right),
      delta:delta===null?'—':(delta>0n?'+':'')+amount(delta),changed:delta!==0n}
     if(po&&delta!==0n){
      const why=delta===null?'Заказ не найден в одном из документов. Сверьте его номер.':
       'Упаковочный лист минус инвойс · '+fmt(parts[key].delta)+(key==='w'?' кг':' '+[...measures][0])+'. Уточните разбивку по заказам.'
      issues.push({k,state:delta===null?'unlinked':'diff',title:label,group:sku+' · '+po,reason:why,
       entries:[...a,...b].map(x=>compare127.ref(x.doc,x.row,k))})
     }
    }
    record.breakdown.push({po:po||'Всего',...parts})
   }
   summarise('',invoice,packing)
   if(invoice.some(x=>!x.po)){
    reason('В инвойсе повторяется артикул без номера заказа. Добавьте номер PO.');continue
   }
   const orders=new Map()
   for(const x of invoice){
    const group=orders.get(x.po)||{po:x.po,q:0n,w:0n,rows:[]}
    group.q+=x.q;group.w+=x.w;group.rows.push(x)
    orders.set(x.po,group)
   }
   if(packing.every(x=>x.po)){
    const grouped=new Map()
    for(const x of packing){
     if(!grouped.has(x.po))grouped.set(x.po,[])
     grouped.get(x.po).push(x)
    }
    for(const po of new Set([...orders.keys(),...grouped.keys()]))summarise(po,orders.get(po)?.rows||[],grouped.get(po)||[])
    record.status=record.breakdown.some(x=>x.q.changed||x.w.changed)?'different':'equal'
   }else{
    const answer=solve([...orders.values()],packing)
    record.status=answer.state
    const messages={
     none:'Нельзя распределить целые строки по заказам одновременно по количеству и нетто. Уточните состав коробок.',
     limit:'Слишком много вариантов. Разделите партию или добавьте номера заказов.',
     ambiguous:'Несколько распределений дают один итог. Запросите привязку каждой коробки к заказу.',
     unique:'Нашлось одно распределение целых строк. Подтвердите номера заказов у поставщика.',
     unknown:'Данных для распределения недостаточно. Заполните заказ и вес по строкам.'
    }
    record.proposal=answer.assignment?.map((po,i)=>[packing[i].carton||'Строка '+(i+1),po])
    reason(messages[answer.state])
   }
  }
  return {issues,reviews}
 }
 return Object.freeze({solve,inspect})
})()
