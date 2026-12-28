   // CSV and TSV use the existing paste preview and the workbook verifier.
   // No parser, browser history, clipboard or network receives the file name.
   async function openDelimited27(file){
    if(!inDesk()||current!=='invoice'||!root.open||dialog.open||loading||ask||isRestoring58)return
    const kind=/\.tsv$/i.test(file.name)?'TSV':'CSV'
    modal58('Открыть '+kind,'<p id="delimited27" role="status">Читаем таблицу на устройстве…</p>'+
     b58('dismiss','Закрыть','secondary58'))
    const msg=document.getElementById('delimited27')
    if(!was||was===document.body||!was.getClientRects().length)was=root.querySelector('[data-f53=choose]')||was
    const same=()=>dialog.open&&msg?.isConnected&&current==='invoice'&&root.open
    const stop=t=>{
     if(!same())return
     msg.textContent=t
     msg.tabIndex=-1
     focus58(msg)
    }
    if(!file.size||file.size>1000000)return stop('Выберите непустой файл CSV или TSV до 1 МБ. Для большей таблицы используйте XLSX до 12 МБ.')
    try{
     const bytes=new Uint8Array(await file.arrayBuffer())
     if(!same())return
     if(bytes.byteLength!==file.size||bytes.includes(0)||(bytes[0]===80&&bytes[1]===75&&bytes[2]===3&&bytes[3]===4))
      return stop('Сохраните обычный текст в кодировке UTF-8. Книгу Excel загрузите как XLSX.')
     const preview=(text,label)=>{
      if(!same())return
      if(!text.trim()||/[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F-\u009F\uFFFD]/u.test(text))
       return stop('Не удалось прочитать все символы. Сохраните исходную таблицу в UTF-8.')
      pasteWindow58(text,kind+' · '+label)
     }
     let utf
     try{utf=new TextDecoder('utf-8',{fatal:true}).decode(bytes)}
     catch{
      if(bytes[0]===239&&bytes[1]===187&&bytes[2]===191)return stop('Повреждён текст UTF-8. Заново сохраните таблицу.')
      stop('Кодировка отличается от UTF-8. Если таблица сохранена в Windows-1251, откройте её в этой кодировке и сверьте текст. Иначе сохраните её в UTF-8.')
      const alt=document.createElement('button')
      alt.className='secondary58'
      alt.type='button'
      alt.textContent='Проверить в Windows-1251'
      alt.addEventListener('click',()=>{
       if(!same())return
       try{preview(new TextDecoder('windows-1251',{fatal:true}).decode(bytes),'Windows-1251')}
       catch{stop('Не удалось прочитать текст. Сохраните таблицу в UTF-8.')}
      })
      msg.after(alt)
      return
     }
     preview(utf,'UTF-8')
    }catch{stop('Не удалось открыть таблицу. Проверьте файл и повторите загрузку.')}
   }
   function delimitedRows27(clean){
    const lines=clean.split('\n')
    const rows=[]
    // Decode each consecutive block with the same header. An input line
    // must still map to exactly one physical row. Never silently drop a row.
    for(let start=1;start<lines.length;start+=500){
     const block=[lines[0],...lines.slice(start,start+500)]
     let part
     try{part=office31().readList(new TextEncoder().encode(block.join('\n')),'Данные.csv').rows}
     catch(e){
      if(start===1)throw e
      const message=String(e.message||'').replace(/(строк[аеу]\s+)(\d+)/iu,(_,a,n)=>a+(Number(n)>1?+n+start-1:1))
      throw Error(/^[А-ЯЁ]/.test(message)?message:'Не удалось прочитать таблицу после строки '+start+'. Сверьте разделители.')
     }
     if(!part.length||part.length!==block.length||part[0].num31!==1||part.some((r,i)=>r.num31!==i+1))
      throw Error('Число строк не совпало. Уберите пустые строки и переносы внутри ячеек.')
     if(start===1){
      if(lines.length*part[0].length>60000)throw Error('В таблице больше 60 000 ячеек. Оставьте столбцы инвойса и проверьте таблицу снова.')
      rows.push(part[0])
     }else if(part[0].length!==rows[0].length||part[0].some((v,i)=>v!==rows[0][i]))
      throw Error('Не удалось сверить заголовки таблицы.')
     for(let i=1;i<part.length;i++){
      const r=[...part[i]]
      Object.defineProperty(r,'num31',{value:start+i})
      rows.push(r)
     }
    }
    return rows
   }
   const textParts27=new WeakMap()
   function splitText27(bk,external,doc,rows,map,button,currentPaste){
    const t=doc.list[0],candidate=sheetCandidate27(bk,external,doc,'Таблица')
    if(!candidate)throw Error('Не удалось проверить лист для разделения.')
    const all=parseInv18(t.sh,t.def,map,'',false,5000)
    checkFull27(candidate,all)
    const n=all.rows.length
    if(n+(all.foot?2:1)!==rows.length||all.rows.some((r,i)=>r.row!==i+2))
     throw Error('Не все строки вошли в список товаров. Уберите лишние строки и сверьте таблицу.')
    if(rows.slice(1,n+1).some(row=>!row[map.sum-1]||!row[map.cur-1]))
     throw Error('Сумму и валюту нужно указать в каждой строке.')
    const z={all,stamp:stampid}
    const box=$d('matrixPreview')
    box.innerHTML=note58('<b>'+n+' поз. · '+fmt(all.sum,2,8)+' '+ent(all.cur)+'</b><br>До 500 товаров за расчёт. Получится файлов · '+Math.ceil(n/500)+'.'+
     (all.foot?' Сумма совпала с итоговой строкой.':' Общего итога нет. Сверьте сумму с инвойсом.'),'caution')
    const split=document.createElement('button')
    split.type='button'
    split.id='splitText27'
    split.className='primary58'
    split.textContent='Разделить по 500 строк'
    const before=own
    split.addEventListener('click',()=>{
     if(!currentPaste()||!split.isConnected||before!==own||z.stamp!==stampid||processing27||loading||isRestoring58||ask)
      return fail58('Данные изменились. Проверьте таблицу заново.')
     try{
      splitShow27(z)
      textParts27.set($d('splitNote27'),z)
     }catch(e){fail58('Не удалось сверить суммы частей. Проверьте таблицу.')}
    })
    box.append(split)
    button.hidden=true
    focus58(split,'center')
   }
   function foldRows27(source){
    if(!source)return
    const area=$d('pasted'),field=area.closest('label')
    const fold=document.createElement('details')
    fold.className='detailData58'
    fold.id='textRows27'
    const toggle=document.createElement('summary')
    toggle.textContent='Посмотреть или исправить строки'
    field.before(fold)
    fold.append(toggle,field)
    area.dataset.source27=source
   }
   function textProblem27(error){
    const text=/^[А-ЯЁ]/.test(error?.message)?error.message:'Таблицу не удалось прочитать. Проверьте разделители и строки.'
    const area=$d('pasted'),box=$d('problem')
    if(!area||!box)return
    const fold=document.getElementById('textRows27')
    if(fold)fold.open=true
    box.parentElement.prepend(box)
    box.textContent=text
    box.hidden=false
    const match=text.match(/(?:строк[аеу]\s*(?:№\s*)?|ячейк[аеу]\s+[A-Z]{1,3})([1-9]\d{0,3})(?=\D|$)/iu)
    if(match){
     const n=Number(match[1]),lines=area.value.split('\n')
     if(n<=lines.length&&lines[n-1]){
      const jump=document.createElement('button')
      jump.type='button'
      jump.className='secondary58'
      jump.textContent='К строке '+n
      jump.addEventListener('click',()=>{
       if(!area.isConnected||box.hidden)return
       if(fold)fold.open=true
       const first=lines.slice(0,n-1).reduce((n,line)=>n+1+line.length,0)
       focus58(area,'center')
       area.setSelectionRange(first,first+lines[n-1].length)
      })
      box.append(document.createElement('br'),jump)
     }
    }
    focus58(box,'center')
   }
