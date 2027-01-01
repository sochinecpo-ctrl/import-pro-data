// No URLs from input. The only worker scripts are verified in the original application or localKit127.
const sources127=(()=>{
 const {fail,dossier,detect,clean}=dossier127
 const timeout='Файл не прочитан целиком. Разделите документ или загрузите таблицу без защиты.'
 const formats='PDF, XLSX, CSV, TSV, XML, TXT, JPG или PNG'
 const accept='.pdf,.xlsx,.csv,.tsv,.xml,.txt,.jpg,.jpeg,.png'
 const bigError='Изображение слишком велико. Выберите снимок до 24 мегапикселей.'
 function dimensions(raw){
  const v=new DataView(raw)
  let w,h
  if(v.byteLength<32)fail('Файл изображения обрезан.')
  if(v.getUint32(0)===0x89504e47&&v.getUint32(4)===0x0d0a1a0a&&v.getUint32(12)===0x49484452){
   w=v.getUint32(16);h=v.getUint32(20)
  }else if(v.getUint16(0)===0xffd8){
   let i=2
   while(i+10<v.byteLength&&v.getUint8(i++)===255){
    let marker=v.getUint8(i++)
    while(marker===255&&i<v.byteLength)marker=v.getUint8(i++)
    if([192,193,194,195,197,198,199,201,202,203,205,206,207].includes(marker)){
     h=v.getUint16(i+3);w=v.getUint16(i+5);break
    }
    const n=v.getUint16(i)
    if(n<2||marker===218||marker===217)break
    i+=n
   }
  }
  if(!w||!h)fail('Не удалось прочитать размер. Сохраните изображение в PNG или JPEG.')
  if(w*h>24000000||Math.max(w,h)>15000)fail(bigError)
 }
 async function image(file){
  if(!file?.size||file.size>12000000)fail('Выберите непустое изображение PNG или JPEG до 12 МБ.')
  const raw=await file.arrayBuffer()
  dimensions(raw)
  const bitmap=await createImageBitmap(new Blob([raw],{type:new Uint8Array(raw)[0]===137?'image/png':'image/jpeg'}))
  const c=document.createElement('canvas')
  try{
   const scale=Math.min(1,3000/Math.max(bitmap.width,bitmap.height))
   c.width=Math.max(1,Math.round(bitmap.width*scale))
   c.height=Math.max(1,Math.round(bitmap.height*scale))
   const ctx=c.getContext('2d',{alpha:false})
   ctx.fillStyle='white';ctx.fillRect(0,0,c.width,c.height)
   ctx.drawImage(bitmap,0,0,c.width,c.height)
   return c
  }finally{bitmap.close()}
 }
 function apiError(e){
  return e instanceof RangeError&&/^[А-ЯЁ]/u.test(e.message)?e.message:'Не удалось разобрать документ. Проверьте формат, кодировку и наличие защиты. Попробуйте копию без пароля.'
 }
 async function canvasPage(page,handle,limit=1800){
  const c=document.createElement('canvas'),v=page.getViewport({scale:1})
  const scale=Math.min(limit/Math.max(v.width,v.height),3)
  if(!(scale>0&&Number.isFinite(scale)&&v.width>0&&v.height>0))fail(timeout)
  const view=page.getViewport({scale})
  c.width=Math.ceil(view.width);c.height=Math.ceil(view.height)
  await handle.wait(page.render({canvasContext:c.getContext('2d'),viewport:view,
    annotationMode:0,isEditing:false,background:'white'}).promise)
  return c
 }
 async function withPDF(file,op,fn){
  const api=await localKit127(),raw=new Uint8Array(await file.arrayBuffer())
  if(new TextDecoder('ascii').decode(raw.subarray(0,5))!=='%PDF-')fail('Файл без заголовка PDF. Выберите исходный документ.')
  op.assert()
  let handle,timer,aborted=false
  function capture(cancel){
   op.cancel=()=>{aborted=true;cancel()}
   timer=setTimeout(op.cancel,150000)
  }
  try{
   handle=await api.pdf(raw,capture)
   op.assert()
   if(handle.doc.numPages>80||handle.doc.numPages<1)fail('Загрузите от 1 до 80 страниц PDF за один раз.')
   const result=await fn(handle)
   op.assert()
   if(aborted)fail(timeout)
   return result
  }finally{
   clearTimeout(timer)
   op.cancel=null
   if(handle)await handle.close().catch(()=>{})
  }
 }
 async function pdf(doc,file,op){
  await withPDF(file,op,async h=>{
   let total=0
   for(let i=1;i<=h.doc.numPages;i++){
    op.assert()
    op.status('Страница '+i+' из '+h.doc.numPages)
    const p=await h.wait(h.doc.getPage(i)),view=p.getViewport({scale:1})
    let page
    try{
     const data=await h.wait(p.getTextContent({includeMarkedContent:false}))
     page=extract127.pdfLines(data,view)
    }catch(e){if(e instanceof RangeError)throw e;page={lines:[]}}
    const text=page.lines.join('')
    if(text.trim().length<8||text.includes('\ufffd')){
     page={lines:[],scan:true}
    }
    total+=page.lines.join('').length
    if(total>1300000)fail('Слишком много текста. Оставьте в PDF только страницы поставки.')
    doc.pages.push(page);p.cleanup()
   }
  })
  return extract127.parsePages(doc)
 }
 async function preview(doc,num,op){
  if(!doc.file)return
  if(doc.format==='pdf')return withPDF(doc.file,op,async h=>canvasPage(await h.wait(h.doc.getPage(num)),h,2000))
  if(['png','jpg','jpeg'].includes(doc.format))return image(doc.file)
 }
 async function read(file,op,role){
  const ext=file.name.split('.').pop().toLowerCase(),guess=role||detect(file.name)
  const doc=dossier(file.name,guess,ext,file.size)
  if(!file.size||file.size>15000000)fail('Пустой документ или файл больше 15 МБ.')
  if(/[\0-\x1f\u202a-\u202e\u2066-\u2069]/.test(file.name))fail('Переименуйте файл без управляющих символов.')
  if(['csv','tsv','xlsx'].includes(ext)){
   const rows=await op.fileRows(file,true)
   extract127.grid(doc,rows)
  }else if(ext==='pdf'){
   doc.file=file
   await pdf(doc,file,op)
  }else if(ext==='txt'){
   if(file.size>1300000)fail('Текст превышает 1,3 МБ. Разделите его на части.')
   const buf=await file.arrayBuffer()
   const bank=finance127.clientBank(buf,file)
   if(bank)return bank
   extract127.textDocument(doc,new TextDecoder('utf-8',{fatal:true}).decode(buf))
  }else if(['png','jpg','jpeg'].includes(ext)){
   doc.file=file
   const c=await image(file)
   doc.pages.push({lines:[],scan:true,width:c.width,height:c.height})
   c.width=c.height=0
   doc.warnings.push('У снимка нет текстового слоя. Откройте оригинал и перенесите нужные поля вручную.')
  }else if(ext==='xml'){
   const text=decodeXML18(await file.arrayBuffer())
   const api=await localKit127()
   op.assert()
   declaration127.parse(doc,text,api.validate)
  }else fail('Выберите '+formats+'.')
  op.assert()
  // A column such as "Invoice No" or a product name is not a document title.
  if(doc.role==='other'){
   const table=['xlsx','csv','tsv'].includes(ext)
   const rows=doc.pages[0]?.lines||[]
   const title=table?rows.find(s=>clean(s.replaceAll('|',''))):rows.slice(0,4).join(' ')
   if(title&&(!table||title.split('|').filter(clean).length===1))doc.role=detect(title)
   if(table&&doc.role==='other'&&/^packing(?:[ _-]\d+)?\.(?:xlsx|csv|tsv)$/i.test(file.name)&&
      doc.rows.some(r=>dossier127.id(r)&&r.fields.quantity&&(r.fields.net||r.fields.gross||r.fields.cartons))&&
      ![doc.base,...doc.rows].some(r=>r.fields.amount||r.fields.price||r.fields.total))doc.role='packing'
  }
  if(doc.role==='other'&&doc.rows[0]?.fields.mark)doc.role='marks'
  return doc
 }
 return Object.freeze({read,image,accept,apiError,preview,formats})
})()
