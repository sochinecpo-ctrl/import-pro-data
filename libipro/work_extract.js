// Read headings in RU, EN and ZH. Never import prices/quantities into the calculator.
const extract127=(()=>{
 const {clean,head,titles,present,source,put,row,fail,item,get}=dossier127
 const nonempty=s=>clean(s).length>0
 function fields(entry,list,location){
  for(let i=0;i<list.length;i++){
   const s=clean(list[i])
   if(!s||s.length>1200)continue
   const parts=s.split(/(?:\s*[;；|]\s*|\s{2,})/u)
   for(const part of parts){
    const pair=/^([^:=：]{1,55})\s*[:=：]\s*(.{1,900})$/u.exec(part)
    let title=pair?.[1],v=pair?.[2]
    if(!pair){
     if(i+1>=list.length)continue
     title=s.replace(/[:：]\s*$/u,'')
     if(!head(title)||head(list[i+1]))continue
     v=clean(list[i+1])
    }
    const col=head(title)
    if(!col||!present(v))continue
    const at={...location,col:i+(pair?1:2)}
    put(entry,col.k,v,at,false,col.unitMissing)
    for(const [k,t] of Object.entries(col.extra))put(entry,k,t,at)
    if(!pair)i++
   }
  }
 }
 function byHeader(data,where,headers,entry,exact){
  for(let j=0;j<headers.length;j++){
   const title=headers[j]
   if(!title||!present(data[j]))continue
   const at={...where,col:j+1}
   put(entry,title.k,data[j],at,exact?.has(j),title.unitMissing)
   for(const [k,t] of Object.entries(title.extra))put(entry,k,t,at)
  }
 }
 function joinBase(doc){
  if(!doc.rows.length&&Object.keys(doc.base.fields).length){
   doc.rows.push(doc.base)
   doc.base=row(source('Документ',1))
  }
  if(doc.rows.length>5000)fail('В одном файле допускается до 5 000 позиций. Разделите его на части.')
  if(!doc.rows.length)doc.warnings.push('Поля не распознаны. Сверьте исходный документ или добавьте таблицу с заголовками.')
  if([doc.base,...doc.rows].some(r=>r.fields.net?.unitMissing||r.fields.gross?.unitMissing)){
   doc.warnings.push('У веса нет единиц. Сравнить массу нельзя. Укажите кг в заголовках или рядом с числом и добавьте файл заново.')
  }
  if(doc.pages.some(p=>p.scan))doc.warnings.push('В документе есть страницы без читаемого текста. Сверьте их по оригиналу.')
  return doc
 }
 function grid(doc,rows){
  if(!rows?.length||rows.length>5001||rows.reduce((n,r)=>n+r.length,0)>65000)fail('Уместите в одном файле до 5 000 позиций и 65 000 ячеек.')
  const sheet=rows.sheet127
  const at=i=>sheet?source('Лист',sheet,{row:i+1}):source('Строка',i+1)
  doc.pages.push({name:sheet?'Лист '+sheet:'Таблица',lines:rows.map(r=>r.map(clean).join('  |  '))})
  let headers,skipped=0
  for(const [i,r] of rows.entries()){
   if(!r.some(nonempty))continue
   const cells=r.map(head)
   if((cells.filter(Boolean).length>=2||r.length===1&&cells[0])&&cells.filter(Boolean).length>=r.filter(nonempty).length/2){
    const keys=cells.filter(Boolean).map(c=>c.k)
    if(new Set(keys).size!==keys.length)fail('В строке '+(i+1)+' повторяются названия полей. Разделите разные величины по столбцам с однозначными заголовками.')
    headers=cells
    if(cells.some((x,j)=>!x&&nonempty(r[j])))doc.warnings.push('Часть столбцов не распознана. Откройте строку '+(i+1)+' и сверьте названия.')
    continue
   }
   if(!headers){fields(doc.base,r,at(i));continue}
   if(/^(?:итого|всего|grand total|sub[ -]?total|total|小计|合计|总计)[: ]*$/iu.test(clean(r.find(nonempty)))){
    doc.warnings.push('Строка '+(i+1)+' с итогами не является товаром. Проверьте общую сумму отдельно.')
    continue
   }
   const line=row(at(i))
   byHeader(r,at(i),headers,line,r.numbers127)
   if(Object.keys(line.fields).length)doc.rows.push(line)
   else skipped++
  }
  if(skipped)doc.warnings.push('Строки без известных полей — '+skipped+'. Сверьте их с исходным файлом.')
  return joinBase(doc)
 }
 function parts(text){return text.split(/\t+|\s{2,}|\s*\|\s*/u).map(clean)}
 function parsePages(doc){
  let bodyTotal=0
  for(const [idx,page] of doc.pages.entries()){
   const lines=page.lines
   bodyTotal+=lines.reduce((n,s)=>n+s.length,0)
   if(bodyTotal>1300000||lines.length>8000||lines.some(s=>s.length>10000))fail('Слишком много текста. Сохраните нужные страницы отдельно.')
   let current=row(source('Страница',idx+1,{ocr:page.ocr})),headers,added=0
   const flush=()=>{
    if(item(current)){
     doc.rows.push(current)
     added++
    }else{
     for(const [k,c] of Object.entries(current.fields))put(doc.base,k,c.raw,c.src)
    }
    current=row(source('Страница',idx+1,{ocr:page.ocr}))
   }
   for(const [i,text] of lines.entries()){
    const cells=parts(text)
    const pos=source(page.plain?'Строка':'Страница',page.plain?i+1:idx+1,
                     {ocr:!!page.ocr,row:page.plain?0:i+1,box:page.boxes?.[i]})
    if(!clean(text)){
     if(item(current))flush()
     continue
    }
    const heads=cells.map(head)
    if(heads.filter(Boolean).length>=2&&heads.filter(Boolean).length>=cells.length/2){
     flush();headers=heads;continue
    }
    if(/^(?:итого|всего|total|grand total|总计|合计)(?:\s|:|：|$)/iu.test(text)){
     headers=null;continue
    }
    const probe=row(pos)
    fields(probe,cells,pos)
    if(Object.keys(probe.fields).length){
     headers=null
     if(['sku','model','gtin'].some(k=>probe.fields[k]&&current.fields[k]&&get(current,k)!==get(probe,k)))flush()
     if(!Object.keys(current.fields).length)current.src=pos
     for(const [k,c] of Object.entries(probe.fields)){
      if(c.more||c.unitMissing)current.fields[k]=c
      else put(current,k,c.raw,c.src)
     }
    }else if(headers){
     if(headers.length!==cells.length){
      if(!doc.misaligned)doc.warnings.push('В таблице сместились столбцы. Строки с несовпавшим числом ячеек не участвуют в сверке.')
      doc.misaligned=true;continue
     }
     byHeader(cells,pos,headers,probe)
     if(item(probe)){doc.rows.push(probe);added++}
    }
   }
   flush()
   if(!added&&!lines.some(s=>clean(s)))doc.warnings.push('На странице '+(idx+1)+' нет читаемого текста.')
  }
  return joinBase(doc)
 }
 function textDocument(doc,text){
  if(!text||/[\0\ufffd\u202a-\u202e\u2066-\u2069]/.test(text))fail('Нужен читаемый текст в UTF-8.')
  const lines=text.replace(/^\uFEFF/,'').replace(/\r\n?/g,'\n').split('\n')
  doc.pages.push({lines,plain:true})
  return parsePages(doc)
 }
 function pdfLines(content,view){
  const fragments=[]
  for(const obj of content.items){
   if(typeof obj.str!=='string'||!obj.str.trim())continue
   const [x,y]=view.convertToViewportPoint(obj.transform[4],obj.transform[5])
   if(![x,y,obj.width,obj.height].every(Number.isFinite))continue
   fragments.push({x,y,w:Math.abs(obj.width),h:Math.max(3,Math.abs(obj.height)),s:clean(obj.str)})
  }
  if(fragments.length>40000)fail('На странице слишком много фрагментов. Сохраните только таблицу.')
  fragments.sort((a,b)=>a.y-b.y||a.x-b.x)
  const rows=[]
  for(const token of fragments){
   let line=rows.at(-1)
   if(!line||Math.abs(token.y-line.y)>Math.min(4,token.h*.35)){
    line={tokens:[],y:token.y};rows.push(line)
   }
   line.tokens.push(token)
  }
  const lines=[],boxes=[]
  for(const line of rows){
   const cells=line.tokens.sort((a,b)=>a.x-b.x)
   let prev,s=''
   for(const token of cells){
    const gap=prev?token.x-(prev.x+prev.w):0
    if(prev)s+=gap>Math.max(6,token.h*.72)?'\t':gap>token.h*.1?' ':''
    s+=token.s
    prev=token
   }
   const l=cells[0],r=cells.at(-1)
   lines.push(s)
   boxes.push([l.x,Math.max(0,line.y-l.h),r.x+r.w-l.x,l.h+2])
  }
  return {lines,boxes,width:view.width,height:view.height}
 }
 return Object.freeze({grid,parsePages,textDocument,pdfLines,joinBase})
})()
