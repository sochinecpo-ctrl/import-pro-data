     // One .xlsx for large public decisions. No invoice fields, URLs from a query,
     // formulas, external relationships, macros or shared string pool. One XML chunk
     // per pull. Never duplicate a >20 MB description column in an object model.
     async function caseWorkbook31(tabs,alive,report){
      const require31=ok=>{if(!ok)throw Error('Не удалось подготовить полную книгу. Уточните выборку.')}
      const encode=new TextEncoder(),safe=office31().safeCell
      const xml=raw=>{
        const t=String(raw)
        require31(t.length<=18000&&!/[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff\ud800-\udfff]/u.test(t))
        return t.replace(/_(?=x[\da-f]{4}_)/gi,'_x005F_').replace(/&/g,'&amp;')
           .replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/\r/g,'&#13;')
      }
      const set=new Set(['О выборке','Решения ЕАЭС','Полные описания','Текст источника'])
      require31([3,4].includes(tabs.length)&&new Set(tabs.map(t=>t[0])).size===tabs.length&&tabs.every(t=>set.has(t[0])))
      const names=tabs.map(([key])=>xml(key)),abc='ABCDEFGHIJKLMNOPQRSTUVWXYZ'
      const head='<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
      const SS='http://schemas.openxmlformats.org/spreadsheetml/2006/main'
      const R='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
      const RP='http://schemas.openxmlformats.org/package/2006/relationships'
      const ct='application/vnd.openxmlformats-officedocument.spreadsheetml.'
      const each=fn=>names.map((v,i)=>fn(i+1,v)).join('')
      const all=tabs.reduce((v,t)=>v+t[1].length,0)
      require31(all<180000)
      let done=0,prev=0
      function *sheet(name,rows,widths){
       const n=widths.length
       require31(n>=2&&n<20&&rows.length>1&&widths.every(k=>Number.isInteger(k)&&k>0&&k<=180))
       const span='A1:'+abc[n-1]+rows.length
       const pin=name==='Решения ЕАЭС'||name==='Полные описания'
       let part=head+'<worksheet xmlns="'+SS+'"><sheetPr><pageSetUpPr fitToPage="1"/></sheetPr><dimension ref="'+span+'"/><sheetViews><sheetView workbookViewId="0" showGridLines="0"><pane '+
        (pin?'xSplit="1" ySplit="1" topLeftCell="B2" activePane="bottomRight"':'ySplit="1" topLeftCell="A2" activePane="bottomLeft"')+
        ' state="frozen"/></sheetView></sheetViews><sheetFormatPr defaultRowHeight="18"/><cols>'+
        widths.map((width,i)=>'<col min="'+(i+1)+'" max="'+(i+1)+'" width="'+width+'" customWidth="1"/>').join('')+'</cols><sheetData>'
       for(let i=0;i<rows.length;i++){
        const row=rows[i]
        require31(row.length===n)
        let cells='',lines=1
        for(let j=0;j<n;j++){
         const value=row[j]
         if(value===''||value==null)continue
         const num=typeof value==='number'
         require31(num?Number.isSafeInteger(value)&&Math.abs(value)<1e12:typeof value==='string')
         const plain=String(num?value:safe(value))
         const txt=name==='Полные описания'&&j===3?value:plain
         // The only text enjoying exact whitespace preservation is a checked
         // public description fragment. Formula-like text has already been quoted.
         require31(plain===txt||(typeof txt==='string'&&txt.trim()===plain))
         if(!txt)continue
         const units=Math.max(6,Math.floor(.79*widths[j])-2)
         lines=Math.max(lines,txt.split(/\r\n?|\n/).reduce((a,v)=>a+Math.max(1,Math.ceil(v.length/units)),0))
         const prefix='<c r="'+abc[j]+(i+1)+'" s="'+(i?i%2?0:2:1)+'"'
         cells+=prefix+(num?'><v>'+plain+'</v></c>':' t="inlineStr"><is><t xml:space="preserve">'+xml(txt)+'</t></is></c>')
        }
        part+='<row r="'+(i+1)+'" ht="'+Math.min(405,Math.max(i?28:36,16*lines+12))+'" customHeight="1">'+cells+'</row>'
        done++
        if(part.length>=76000){yield part;part=''}
       }
       yield part+'</sheetData>'+(name==='О выборке'?'':'<autoFilter ref="'+span+'"/>')+
        '<pageMargins left="0.25" right="0.25" top="0.5" bottom="0.5" header="0.2" footer="0.2"/><pageSetup paperSize="9" orientation="landscape" fitToWidth="1" fitToHeight="0"/></worksheet>'
      }
      const styles='<styleSheet xmlns="'+SS+'"><fonts count="2">'+
       ['<color rgb="FF163244"/>','<b/><color rgb="FFFFFFFF"/>'].map(x=>'<font><sz val="11"/>'+x+'<name val="Calibri"/></font>').join('')+
       '</fonts><fills count="4"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill>'+
       ['086757','EFF7F5'].map(x=>'<fill><patternFill patternType="solid"><fgColor rgb="FF'+x+'"/><bgColor indexed="64"/></patternFill></fill>').join('')+
       '</fills><borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'+
       '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs><cellXfs count="3">'+
       [[0,0],[1,2],[0,3]].map(([f,b])=>'<xf numFmtId="0" fontId="'+f+'" fillId="'+b+'" borderId="0" xfId="0" applyAlignment="1" applyFill="1" applyFont="1"><alignment vertical="center" horizontal="left" wrapText="1"/></xf>').join('')+
       '</cellXfs><cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>'
      const crc=new Uint32Array(256)
      for(let n=0;n<256;n++){
       let c=n
       for(let j=0;j<8;j++)c=(c&1)?0xEDB88320^(c>>>1):c>>>1
       crc[n]=c>>>0
      }
      const parts=[],index=[]
      const bin=size=>{
       const block=new Uint8Array(size),v=new DataView(block.buffer)
       return {block,w:(i,x)=>v.setUint16(i,x,true),l:(i,x)=>v.setUint32(i,x,true)}
      }
      let offset=0,indexBytes=0,totalRaw=0
      async function entry(path,iter){
       require31(alive())
       let comp=null
       try{comp=new CompressionStream('deflate-raw')}catch{}
       const how=comp?8:0,source=iter[Symbol.iterator]()
       let checksum=0xffffffff,raw=0,compressed=0
       const stream=new ReadableStream({
        async pull(controller){
         require31(alive())
         const next=source.next()
         if(next.done){controller.close();return}
         const b=encode.encode(next.value)
         require31(b.length>0&&b.length<840000&&(totalRaw+=b.length)<=140000000)
         raw+=b.length
         for(let i=0;i<b.length;i++)checksum=crc[(checksum^b[i])&255]^(checksum>>>8)
         if(performance.now()-prev>65){
          prev=performance.now();report(Math.floor(done*100/all))
          await new Promise(r=>setTimeout(r,0));require31(alive())
         }
         controller.enqueue(b)
        }
       })
       const reader=(comp?stream.pipeThrough(comp):stream).getReader(),payload=[]
       try{
        for(;;){
         const z=await reader.read()
         if(z.done)break
         require31(alive())
         compressed+=z.value.length
         require31(compressed<142000000)
         payload.push(z.value)
        }
       }finally{await reader.cancel().catch(()=>{})}
       require31(raw>0&&compressed>0)
       const name=encode.encode(path),a=bin(30),b=bin(46)
       a.l(0,0x04034b50);a.w(4,20);a.w(8,how);a.w(12,33);a.l(14,(checksum^0xffffffff)>>>0)
       a.l(18,compressed);a.l(22,raw);a.w(26,name.length)
       b.l(0,0x02014b50);b.w(4,20);b.block.set(a.block.subarray(4),6);b.l(42,offset)
       parts.push(a.block,name,new Blob(payload))
       index.push(b.block,name)
       offset+=30+name.length+compressed;indexBytes+=46+name.length
      }
      const fixed=(path,xml)=>entry(path,[head+xml])
      await fixed('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'+
       '<Override PartName="/xl/workbook.xml" ContentType="'+ct+'sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="'+ct+'styles+xml"/>'+
       each(i=>'<Override PartName="/xl/worksheets/sheet'+i+'.xml" ContentType="'+ct+'worksheet+xml"/>')+'</Types>')
      await fixed('_rels/.rels','<Relationships xmlns="'+RP+'"><Relationship Id="rId1" Type="'+R+'/officeDocument" Target="xl/workbook.xml"/></Relationships>')
      await fixed('xl/workbook.xml','<workbook xmlns="'+SS+'" xmlns:r="'+R+'"><bookViews><workbookView activeTab="0"/></bookViews><sheets>'+
       each((i,name)=>'<sheet name="'+name+'" sheetId="'+i+'" r:id="rId'+i+'"/>')+'</sheets></workbook>')
      await fixed('xl/_rels/workbook.xml.rels','<Relationships xmlns="'+RP+'">'+each(i=>'<Relationship Id="rId'+i+'" Type="'+R+'/worksheet" Target="worksheets/sheet'+i+'.xml"/>')+
        '<Relationship Id="rId'+(names.length+1)+'" Type="'+R+'/styles" Target="styles.xml"/></Relationships>')
      await fixed('xl/styles.xml',styles)
      for(let i=0;i<tabs.length;i++)await entry('xl/worksheets/sheet'+(i+1)+'.xml',sheet(...tabs[i]))
      require31(alive()&&done===all)
      const end=bin(22),n=index.length/2
      end.l(0,0x06054b50);end.w(8,n);end.w(10,n);end.l(12,indexBytes);end.l(16,offset)
      return new Blob([...parts,...index,end.block],{type:excelMime})
     }
