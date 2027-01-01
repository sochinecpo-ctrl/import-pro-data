// Compare document evidence. File roles, identifiers and scopes must agree.
// A candidate suggested by fuzzy search is never used to link a pair of rows.
const compare127=(()=>{
 const {roles,titles,columns,clean,key,get,id,money,numeric,integer,fmt,display,point,source,day}=dossier127
 const product=['sku','model','gtin','brand','title','code','quantity','unit','net','gross','price','amount','currency',
  'origin','terms','place','power','volume','madeBy','cartons','container','seal','line','preference','customs','stat','freight','permit','reg']
 const common=['seller','buyer','sender','receiver','departure','country','contract','invoice','total','currency','terms','place','origin','cartons','container','seal','rate']
 const main=new Set(['invoice','packing','spec','china','dt','dts','carriage','contract','permit','freight','technical','originCert','catalog'])
 function ref(doc,r,k,c=r?.fields[k]){
  return {doc,r,k,c,src:c?.src||r?.src||doc.base.src}
 }
 function where(cell){
  return roles[cell.doc.role]+' · '+cell.doc.name+' · '+point(cell.src)
 }
 function value(cell){
  const {r,k,c,doc}=cell
  const unit=k==='quantity'?'unit':money.has(k)?'currency':''
  const token=r.fields[unit]?get(r,unit):get(doc.base,unit)
  const friendly=new Map([['PCE','шт.'],['KGM','кг'],['LTR','л'],['MTR','м'],['SET','компл.'],['PR','пар']])
  const suffix=unit==='currency'?token||'валюта не указана':friendly.get(token)||token||'ед. не указана'
  return display(k,c)+(c&&unit?' '+suffix:'')
 }
 function check(group,list,k,scope,required=false){
  const entries=list.map(x=>ref(x.doc,x.r,k,
   x.r.fields[k]||(scope==='product'&&['terms','place','currency','origin','madeBy'].includes(k)?x.doc.base.fields[k]:null)))
  const present=entries.filter(x=>x.c)
  if(!present.length&&!required)return null
  const vals=new Set(present.map(x=>x.c.v).filter(v=>v!==null))
  const units=new Set()
  const need=k==='quantity'?'unit':money.has(k)?'currency':null
  if(need)for(const x of present)units.add(x.r.fields[need]?get(x.r,need):get(x.doc.base,need))
  const uncertain=present.some(x=>x.c.v===null)
  const ocr=present.some(x=>x.c.src.ocr)
  let state='same',reason='Значения совпали в доступных полях.'
  if(uncertain){
   state='review';reason=present.some(x=>x.c.unitMissing)?
    'Единица массы не указана. Сравните вес в кг по оригиналам документов.':
    'Есть неоднозначное значение. Сверьте запись и формат числа в оригинале.'
  }else if(need&&present.length>1&&(units.size>1||units.has(null))){
   state='review';reason='Единицы или валюты различаются либо не указаны. Сверьте их до сравнения чисел.'
  }else if(vals.size>1){
   state='diff';reason='В документах разные значения. Сверьте исходные строки и уточните верное значение.'+
       (units.has(null)?' Единица измерения не указана.':'')
  }else if(present.length<2){
   state='missing';reason='Недостаточно данных для сравнения. Найдите вторую запись в исходных документах.'
  }else if(ocr){
   state='review';reason='Запись распознана с изображения. Сверьте текст с изображением до подачи.'
  }else if(present.length<entries.length){
   state='partial';reason='Заполненные поля совпали. Прочерки означают отсутствие данных.'
  }
  return {k,group,entries,state,reason,title:titles[k]}
 }
 function groups(docs){
  // Only link identical identifiers. No different explicit SKU can be merged through a shared model.
  const bins=new Map(),index=new Map(),missing=[]
  const items=[]
  for(const doc of docs)for(const r of doc.rows)items.push({doc,r})
  for(const cur of items){
   const {r}=cur,sku=get(r,'sku'),model=get(r,'model'),gtin=get(r,'gtin')
   if(!sku&&!gtin)continue
   const primary=sku?'sku:'+sku:'gtin:'+gtin
   for(const k of [model&&'model:'+model,gtin&&'gtin:'+gtin]){
    if(!k)continue
    if(!index.has(k))index.set(k,new Set())
    if(sku)index.get(k).add(primary)
   }
  }
  for(const item of items){
   const {doc,r}=item
   let base=get(r,'sku')?'sku:'+get(r,'sku'):''
   if(!base){
    const model=get(r,'model')&&'model:'+get(r,'model'),gtin=get(r,'gtin')&&'gtin:'+get(r,'gtin')
    const links=new Set([...(index.get(model)||[]),...(index.get(gtin)||[])])
    if(links.size>1){missing.push({...item,why:'Модель соответствует нескольким артикулам.'});continue}
    base=[...links][0]||gtin||model
   }
   if(!base){
    if(!['carriage','contract','permit','freight'].includes(doc.role)||get(r,'title')||get(r,'code'))
     missing.push({...item,why:'Нет точного артикула, модели или GTIN.'})
    continue
   }
   if(!bins.has(base))bins.set(base,[])
   bins.get(base).push(item)
  }
  return {bins,missing}
 }
 function selfChecks(doc,r,results){
  const test=(a,b,problem)=>{
   if(!get(r,a)||!get(r,b))return
   if(a==='gross'&&integer(get(r,a),8)>=integer(get(r,b),8)||a==='until'&&get(r,a)>=get(r,b))return
   results.push({group:id(r)||roles[doc.role],title:problem,k:a,state:'diff',reason:'Проверьте обе величины в исходном документе.',
                 entries:[ref(doc,r,a),ref(doc,r,b)]})
  }
  test('gross','net','Брутто меньше нетто')
  test('until','from','Срок закончился до выдачи')
  const q=get(r,'quantity'),p=get(r,'price'),a=get(r,'amount')
  if(q&&p&&a&&integer(q,8)*integer(p,8)!==integer(a,8)*100000000n){
   results.push({group:id(r)||roles[doc.role],title:'Цена × количество и стоимость',k:'amount',state:'review',
      reason:'Произведение не совпало со стоимостью. Сверьте единицы цены, скидки и округление.',
      entries:['quantity','price','amount'].map(k=>ref(doc,r,k))})
  }
 }
 function isIssue(x){return ['diff','review','unlinked','duplicate'].includes(x.state)}
 function run(files){
  const docs=files.filter(d=>main.has(d.role)&&(!d.xml||d.xml.known)),all=[]
  const rows=docs.map(doc=>({doc,r:doc.rows.length===1?doc.rows[0]:doc.base}))
  for(const doc of docs){
   for(const r of doc.rows)selfChecks(doc,r,all)
   if(!doc.rows.includes(doc.base))selfChecks(doc,doc.base,all)
  }
  if(docs.length<2)return all
  const {bins,missing}=groups(docs)
  for(const x of missing){
   all.push({group:roles[x.doc.role],k:'sku',state:'unlinked',title:'Позиция не связана',reason:x.why+' Сопоставьте строки вручную.',
    entries:[ref(x.doc,x.r,'title',x.r.fields.title||Object.values(x.r.fields)[0])]})
  }
  for(const [token,group] of bins){
   const ident=token.slice(token.indexOf(':')+1)
   const seen=new Set(group.map(x=>x.doc))
   if(seen.size!==group.length||seen.size<2){
    const repeat=seen.size!==group.length
    const k=token.slice(0,token.indexOf(':'))
    all.push({group:ident,k,state:repeat?'duplicate':'unlinked',title:repeat?'Повтор позиции':'Нет пары',
      reason:repeat?'Один идентификатор встречается несколько раз в файле. Строки не сложены. Сверьте артикулы и партии.':
        'Для этой позиции нет точного совпадения в других файлах. Сверьте написание и комплектность.',
      entries:group.map(x=>ref(x.doc,x.r,k,x.r.fields[k]||x.r.fields.model||x.r.fields.gtin))})
    continue
   }
   for(const k of product){
    const item=check(ident,group,k,'product')
    if(item)all.push(item)
   }
   const absent=docs.filter(x=>['invoice','packing','dt'].includes(x.role)&&!seen.has(x)&&x.rows.length)
   if(absent.length)all.push({group:ident,k:'sku',state:'unlinked',title:'Позиция найдена не во всех документах',
    reason:'Сверьте артикул и количество. Нет пары в файлах '+absent.map(x=>x.name).join(', ')+'.',
    entries:group.map(x=>ref(x.doc,x.r,'sku',x.r.fields.sku||x.r.fields.model||x.r.fields.gtin))})
  }
  for(const k of common){
   const entries=rows.map(({doc,r})=>({doc,r:doc.base.fields[k]?doc.base:r}))
   if(!entries.some(x=>x.r.fields[k]))continue
   const present=entries.filter(y=>y.r.fields[k])
   if(product.includes(k)&&all.some(x=>x.k===k&&present.every(y=>x.entries.some(e=>e.doc===y.doc&&e.k===k&&e.c===y.r.fields[k]))))continue
   const item=check('Поставка',entries,k,'base')
   if(item)all.push(item)
  }
  const priority={diff:0,duplicate:1,unlinked:2,review:3,missing:4,partial:5,same:6}
  return all.sort((a,b)=>priority[a.state]-priority[b.state])
 }
 const statuses={diff:'Расхождение',review:'Сверьте вручную',missing:'Нет пары значений',partial:'Часть полей пуста',same:'Совпало',duplicate:'Повтор',unlinked:'Нет пары'}
 function questions(results,lang){
  const n=['ru','en','zh'].indexOf(lang)
  if(n<0)return ''
  const seen=new Set(),out=[]
  const header=['Здравствуйте! Просим сверить документы по поставке и прислать уточнения по следующим пунктам.',
   'Hello, please check the shipping documents and clarify the following items.',
   '您好！请核对本批货物的单据，并确认以下事项。'][n]
  for(const x of results.filter(isIssue)){
   const title=columns[x.k]?.[n]||x.title
   const token=x.group==='Поставка'||Object.values(roles).includes(x.group)?'':x.group
   const field=token?token+' · '+title:title
   const unique=JSON.stringify([x.k,x.group,x.state])
   if(seen.has(unique))continue
   seen.add(unique)
   // Do not include declaration numbers, internal file names, parties or preferred prices.
   const forms=x.state==='duplicate'||x.state==='unlinked'?
    [field+' — пришлите соответствие позиций между документами.',
     field+' — please identify the matching lines across the documents.',
     field+'：请说明各单据中相互对应的货物明细。']:
    [field+' — подтвердите верное значение и укажите подтверждающий документ.',
     field+' — please confirm the correct value and the supporting document.',
     field+'：请确认正确的数值或内容，并提供相应的证明文件。']
   out.push((out.length+1)+'. '+forms[n])
  }
  return out.length?[header,'',...out,'',['При необходимости пришлите исправленные документы. Спасибо!',
    'Please send corrected copies if needed. Thank you!','如需修改，请发送更正后的单据。谢谢！'][n]].join('\n'):''
 }
 return Object.freeze({run,groups,isIssue,where,value,ref,statuses,questions})
})()
