   // Optional, user-selected compact reference. It never enters a draft, a request or IndexedDB.
   // Each accepted manifest binds one Moscow snapshot and 256 sorted, fixed-width record blocks.
   const LocalDocs29=(()=>{
    const {states,statuses,types}=Eac24
    const {note,warn,text,date,b,arrow,detail,wrap}=DocView24
    const {nfmt,linkOut,validDay}=Marks23
    const trusted=new Map([
     ['6321ca6386b2fb0c3c3a74e5a0373a6e8d1a9e32cd8cf1aed844e6c3fc37fce0',['2026-12-29',9087450]],
     ['fac24eaa2e6240dc192b3539ce0b91c90a489d2c9fa6acfe56d9b2dba7d577cf',['2026-12-30',9097353]]
    ])
    const format='ipro-eac-slice/1'
    const expected='https://opendata.eaeunion.org/registry-archives/OP35.1_v1.0.1_full.zip'
    const header=65536,width=44,limit=100000,code=['','RU','BY','KZ','KG','AM']
    const digest=async a=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',a)),x=>x.toString(16).padStart(2,'0')).join('')
    const rawTime=d=>d===0?'':d===65535?'?':new Date(Date.UTC(1900,0,d)).toISOString().slice(0,10)
    const showTime=d=>d==='?'?'уточнить дату':d?date(d):'нет данных'
    const inFile=h=>date(h.date)+', 00:00 МСК'
    const ok=v=>{if(!v)throw Error('Не удалось сверить файл ЕАЭС. Выберите неповреждённый файл из того же комплекта программы.')}
    let active=null
    const segment=async(file,at,count,checksum)=>{
     ok(at>=0&&count>0&&count<=limit*width&&at+count<=file.size)
     const a=await file.slice(at,at+count).arrayBuffer()
     ok(a.byteLength===count&&await digest(a)===checksum)
     return a
    }
    async function open(file){
     if(!file||!/\.ip35$/i.test(file.name)||file.size<header+width*2000000||file.size>header+width*15000000)
       throw Error('Выберите файл ЕАЭС с расширением .ip35 из комплекта программы.')
     const manifest=await file.slice(0,header).arrayBuffer()
     ok(manifest.byteLength===header)
     const stamp=trusted.get(await digest(manifest))
     ok(stamp)
     const h=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(manifest))
     ok(h.date===stamp[0]&&h.rows===stamp[1]&&h.indexed===stamp[1])
     ok(h.format===format&&h.width===width&&h.source===expected&&validDay(h.date)&&
        Number.isSafeInteger(h.indexed)&&h.indexed<=h.rows&&h.indexed>=h.distinct&&h.distinct>0&&
        h.rows<=15000000&&file.size===header+h.indexed*width&&Array.isArray(h.blocks)&&h.blocks.length===256)
     const offsets=[]
     let p=header
     for(const [count,hash]of h.blocks){
      ok(Number.isSafeInteger(count)&&count>0&&count<limit&&/^[0-9a-f]{64}$/.test(hash))
      offsets.push(p)
      p+=width*count
     }
     ok(p===file.size)
     return {file,h,offsets,complete:false}
    }
    const block=async(ref,i)=>{
     const [n,sha]=ref.h.blocks[i]
     return segment(ref.file,ref.offsets[i],n*width,sha)
    }
    function searchBlock(buffer,key){
     const bytes=new Uint8Array(buffer),data=new DataView(buffer)
     const compare=pos=>{
      for(let j=0;j<32;j++){
       const d=bytes[pos*width+j]-key[j]
       if(d)return d
      }
      return 0
     }
     const n=bytes.length/width,out=[]
     let low=0,high=n,total=0
     while(low<high){
      const mid=(low+high)>>>1
      if(compare(mid)<0)low=mid+1
      else high=mid
     }
     for(;low<n&&!compare(low);low++){
      total++
      if(total>12)continue
      const pos=low*width+32
      const [c,k,s,flags]=bytes.subarray(pos,pos+4)
      const dates=[4,6,8,10].map(i=>rawTime(data.getUint16(pos+i,false)))
      const tag=x=>x?String(x).padStart(2,'0'):''
      out.push({country:code[c]||'',type:tag(k),status:tag(s),flags,dates})
     }
     return {rows:out,total}
    }
    function decodeKey(id){
     const key=Uint8Array.from(atob(id.replace(/-/g,'+').replace(/_/g,'/')+'='),c=>c.charCodeAt(0))
     ok(key.length===32)
     return key
    }
    async function query(id){
     const ref=active
     if(!ref)return null
     try{
      ok(/^[a-zA-Z0-9_-]{43}$/.test(id))
      const key=decodeKey(id)
      const buffer=await block(ref,key[0])
      if(active!==ref)return null
      return {h:ref.h,...searchBlock(buffer,key)}
     }catch{
      if(active===ref)active=null
      return {error:true}
     }
    }
    function caption(){
     return active?'Файл ЕАЭС от '+date(active.h.date)+' подключён':'Поиск по файлу ЕАЭС'
    }
    function tools(){
     return '<details class="localFile29"><summary>'+ent(caption())+'</summary>'+
      '<p class="docNote24">Для поиска за пределами недели подключите снимок реестра из комплекта программы. Он останется на устройстве и отключится при перезагрузке страницы.</p>'+
      '<input type="file" accept=".ip35" hidden aria-label="Файл ЕАЭС">'+
      '<div class="docFileTools29"></div><p role="status" class="docNote24" tabindex="-1"></p></details>'
    }
    function bind(el,focus){
     const box=el.querySelector('.localFile29'),summary=box.querySelector('summary'),input=box.querySelector('input')
     const actions=box.querySelector('.docFileTools29'),message=box.querySelector('[role="status"]')
     const go=el.querySelector('[data-doc24="find"]'),why=el.querySelector('#docWhy24'),baseText=why.textContent
     let ticket=0,full=false
     const current=rev=>ticket===rev&&el.isConnected&&dialog.open
     const tell=(msg,bad=false)=>{
      message.textContent=msg;message.hidden=!msg
      message.className=bad?'docWarn24':'docNote24'
     }
     const update=(msg='',bad=false,target='')=>{
      full=false
      summary.textContent=caption()
      why.textContent=active?'Поиск по файлу на '+inFile(active.h)+' и изменениям за неделю. Номер остаётся в браузере. Учитывайте «№» и «N».':baseText
      actions.innerHTML=(active?note('В поиске '+nfmt(active.h.indexed)+' записей. '+(active.complete?'Все части сверены.':'При поиске сверяется нужная часть файла.')):'')+
       wrap(b('pickLocal',active?'Заменить файл':'Выбрать файл .ip35','secondary58')+
       (active?arrow('dropLocal','Отключить')+(active.complete?'':arrow('scanLocal','Проверить весь файл')):''))
      tell(msg,bad)
      go.removeAttribute('aria-busy')
      if(target)focus(target==='msg'?message:actions.querySelector('[data-doc24="'+target+'"]'))
     }
     const stop=()=>{
      ticket++
      if(full)update('Полная проверка остановлена. При поиске сверяется нужная часть файла.')
      else if(go.hasAttribute('aria-busy')){go.removeAttribute('aria-busy');tell('Подключение отменено.')}
     }
     input.addEventListener('change',async()=>{
      const file=input.files?.[0]
      input.value=''
      if(!file)return
      const rev=++ticket
      full=false
      go.setAttribute('aria-busy','true');tell('Сверяем описание файла…')
      const origin=document.activeElement
      const atButton=()=>box.open&&document.activeElement===origin&&(!origin||origin===document.body||box.contains(origin))
      try{
       const ref=await open(file)
       if(!current(rev))return
       active=ref
       const toField=atButton()
       update('Файл подключён. Введите номер и нажмите «Проверить».')
       if(toField){box.open=false;focus(el.querySelector('#docNumber58'))}
      }catch(err){
       if(current(rev))update((String(err?.message||'').startsWith('Выберите')?err.message:'Не удалось сверить файл. Используйте файл .ip35 из этого комплекта.')+
         (active?' Прежний файл остался подключён.':''),true,atButton()?'msg':'')
      }
     })
     box.addEventListener('click',async e=>{
      const action=e.target.closest?.('button')?.dataset.doc24
      if(!action)return
      if(action==='scanLocal'&&go.hasAttribute('aria-busy')){tell('Подождите, файл ЕАЭС ещё подключается.');return}
      if(action==='pickLocal'){stop();input.click();return}
      if(action==='dropLocal'){ticket++;active=null;update('Файл отключён. Поиск работает по изменениям за неделю.',false,'pickLocal');return}
      if(action==='stopLocal'){stop();focus(actions.querySelector('[data-doc24="scanLocal"]'));return}
      if(action!=='scanLocal'||!active)return
      const rev=++ticket,ref=active
      full=true
      actions.innerHTML=wrap(arrow('stopLocal','Остановить проверку'))
      const cancel=actions.querySelector('button')
      focus(cancel)
      const target=()=>box.open&&document.activeElement===cancel?'msg':''
      try{
       for(let i=0;i<256;i++){
        if(!current(rev))return
        if(i%16===0)tell('Проверяем файл на устройстве. Пройдено '+i+' из 256 частей.')
        await block(ref,i)
       }
       if(!current(rev))return
       ref.complete=true
       update('Содержимое всех 256 частей совпало с описанием файла. Статус документов проверяйте в реестре.',false,target())
      }catch{
       if(current(rev)){active=null;update('Файл не прошёл проверку и отключён. Выберите целый файл из комплекта программы.',true,target())}
      }
     })
     box.addEventListener('toggle',()=>{if(!box.open&&full)stop()})
     update()
    }
    function warnings(row,asOf){
     const {flags:f,status,dates:[a,b,c,d]}=row,items=[]
     if(f&1)items.push('Проверьте, не удалена ли запись.')
     if(f&2)items.push('Страна не определена.')
     if(f&4)items.push('Вид документа неясен.')
     if(f&8)items.push('Статус не распознан.')
     if((f&16)&&!(f&32))items.push('Не все даты известны.')
     if(f&32)items.push('Даты противоречат друг другу.')
     if(f&64)items.push('См. примечание в реестре.')
     if(f&128)items.push('До 01.06.2019 сведения ЕАЭС справочные.')
     if(['02','03','09'].includes(status))items.push('Есть ограничение или истёк срок. Проверьте последующие изменения.')
     if(!b)items.push('Не указан конец срока действия.')
     if(!(f&32)&&b&&b!=='?'&&b<asOf&&status!=='09')items.push('Указанный срок прошёл. Сверьте продление.')
     if(a&&a!=='?'&&a>asOf)items.push('Срок документа ещё не начался.')
     if(c&&c!=='?'&&c>asOf||d&&d!=='?'&&d<asOf)items.push('Сегодняшняя дата вне периода статуса.')
     return items
    }
    function localRow(row,at,i,multiple){
     const {flags,country,type,status,dates:[a,b,c,d]}=row
     const caution=warnings(row,at)
     const check=flags&1?'Сверьте запись':['01','04','05'].includes(status)&&
       (flags&48||Eac24.checkPeriod(a,b,c,d,at))?'Сверьте даты':''
     const title=(multiple?'Запись '+(i+1)+' · ':'')+(check||(statuses[status]?'В файле — «'+statuses[status]+'»':'Нет данных о статусе'))
     const fields=[['Страна',states[country]||'нет данных'],['Вид',types[type]||'нет данных'],
       ['Начало срока',showTime(a)],['Конец срока',showTime(b)],['Статус с',showTime(c)],['Статус до',showTime(d)]]
     return '<h4>'+ent(title)+'</h4>'+(caution.length>3?
       '<ul class="docWarn24 docAlerts29">'+caution.map(v=>'<li>'+ent(v)+'</li>').join('')+'</ul>':
       caution.length?warn(caution.join(' ')):'')+
      (check&&!(flags&1)&&statuses[status]?detail('Статус из файла',text(statuses[status])):'')+
      '<dl>'+fields.map(([k,v])=>'<div><dt>'+ent(k)+'</dt><dd>'+ent(v)+'</dd></div>').join('')+'</dl>'
    }
    function view(s,hits,checked){
     if(s.error)return warn('Поиск по файлу не выполнен. Файл недоступен или изменился. Вернитесь к вводу номера и подключите его заново.')
     const {h,total,rows}=s,last=hits[0],r=rows[0],now=today()
     const limited=r&&last&&!last.ambiguous&&total===1&&(r.dates.includes('?')||last.r.slice(4,8).some(Eac24.outside))
     const mismatch=r&&last&&!last.ambiguous&&total===1&&
       [r.country,r.type,r.status,...r.dates].some((v,i)=>v!==last.r[1+i])
     const details=detail('О файле и источнике',text('Снимок на '+inFile(h)+'. Всего записей '+nfmt(h.rows)+'. Для поиска доступны '+nfmt(h.indexed)+'.')+
       text('В файле сохранены только ключи поиска, страна, вид, статус, даты и признаки для сверки. Реквизиты сторон и продукции проверьте по оригиналу.')+
       wrap(linkOut(Eac24.passport,'Паспорт реестра ЕАЭС'),'docLinks24'))
     const intro=total?'Действие в России и соответствие вашему товару требуют отдельной проверки.':''
     // A missing row does not withdraw an adverse change in a daily file.
     const caution=last&&!last.ambiguous&&last.s.stamp<=now&&['02','03','09'].includes(last.r[3])?
      ' В изменениях ЕАЭС за '+date(Eac24.shifted(last.s.stamp,-1))+' — '+statuses[last.r[3]].toLocaleLowerCase('ru')+'. Сверьте статус в реестре.':''
     const absence=last?'В файле совпадений нет.'+(caution||' Сведения взяты из изменений ЕАЭС. Сверьте статус в реестре.'):
      'В файле совпадений нет.'+(checked?' В просмотренных выпусках за неделю тоже.':'')+' Это не доказывает подделку или отсутствие документа. Сверьте номер в реестре.'
     const entries=rows.map((v,i)=>localRow(v,now,i,total>1))
     return '<section class="docLocal29"><h3>Файл ЕАЭС</h3>'+note(inFile(h)+(intro?'. '+intro:''))+
      (h.date<now?note('Это архив. Статус мог измениться.'):h.date>now?warn('Снимок датирован позже сегодняшнего дня. Проверьте дату устройства.'):'')+
      (total===0?'<p data-file-absence29 class="docWarn24">'+ent(absence)+'</p>':
       (total>1?warn('Совпадений по номеру — '+nfmt(total)+'. Выбирать статус автоматически нельзя. Сопоставьте записи с оригиналом.'):'')+
       (limited?warn('Одна из дат не поддаётся сверке. Сопоставьте обе записи с оригиналом.'):mismatch?warn('В файле и в изменениях ЕАЭС различаются сведения. Сверьте обе даты и оригинал документа.'):'')+
       entries.slice(0,2).join('')+(entries.length>2?detail('Остальные записи в файле · ещё '+(entries.length-2),entries.slice(2).join('')):'')+
       (total>rows.length?note('Показаны первые '+rows.length+' записей. Откройте полный реестр.'):''))+
       details+'</section>'
    }
    function render(snapshot,hits,weekly,checked){
     if(!snapshot)return weekly
     const html=view(snapshot,hits,checked)
     if(snapshot.error||!hits.length)return html+weekly
     const newer=hits[0].s.stamp>snapshot.h.date
     return newer?weekly+html:html+weekly
    }
    // A status describes a particular publication, not a clearance for the shipment.
    // Keep adverse evidence in view even when the underlying list is folded during a batch check.
    function risk(record,hit,latest,card=false){
     const previous=Watch24.latest(record),row=hit?.total===1?hit.rows[0]:null
     const negative=s=>['02','03','09'].includes(s)
     const source=latest?.s?.stamp
     const keyMismatch=(c,k)=>!!(record?.country&&c!==record.country||record?.kind&&k!==record.kind||
         row&&(row.country&&c!==row.country||row.type&&k!==row.type))
     const on=d=>date(Eac24.shifted(d,-1))
     if(latest){
      const r=latest.r
      if(source>today())return 'Выпуск ЕАЭС датирован будущим числом. Сверьте дату устройства.'
      if(latest.ambiguous)return 'ЕАЭС · за '+on(source)+' есть несколько записей. Сопоставьте их в реестре.'
      if(keyMismatch(r[1],r[2]))return 'ЕАЭС · за '+on(source)+' страна или вид документа отличаются. Сверьте реквизиты.'
      if(negative(r[3])&&(!previous||previous.day<=source)&&r[3]!==row?.status){
       if(card&&(!hit||hit.error||source>hit.h.date))return ''
       return 'ЕАЭС · в изменениях за '+on(source)+' — '+statuses[r[3]].toLocaleLowerCase('ru')+'. Сверьте статус в реестре.'
      }
     }
     if(previous&&previous.day>today())return 'Проверьте дату в сохранённой истории ЕАЭС.'
     if(previous&&negative(previous.state)&&previous.state!==row?.status&&(!source||previous.day>=source)){
      if(keyMismatch(previous.country,previous.kind))return 'Сведения о стране или виде документа в истории и файле различаются.'
      return 'ЕАЭС · в истории за '+on(previous.day)+' — '+statuses[previous.state].toLocaleLowerCase('ru')+'. Сверьте статус в реестре.'
     }
     return ''
    }
    function inspect(record,hit,latest){
     const domestic=Watch24.rfCaution(record),out=domestic?[domestic]:[],row=hit.rows[0]
     const alert=risk(record,hit,latest)
     if(alert)out.push(alert)
     if(hit.total===0)out.push('Нет совпадений в файле. Сверьте номер и реестр.')
     else if(hit.total>1)out.push('Несколько записей. Выберите по реквизитам в реестре.')
     else{
      const {country,type,status,flags,dates}=row
      const previous=Watch24.latest(record)
      if(flags&1)out.push('Сверьте запись в реестре.')
      if(!country||record.country&&record.country!==country)out.push('Проверьте страну.')
      if(!type||record.kind&&record.kind!==type)out.push('Проверьте вид документа.')
      if(!status)out.push('Статус не прочитан.')
      if(['02','03','09'].includes(status))out.push('В файле — '+statuses[status].toLocaleLowerCase('ru')+'.')
      if((flags&48)||Eac24.checkPeriod(...dates)||!dates[1])out.push('Сверьте даты.')
      else if(Eac24.span(dates[1])<=30)out.push('Окончание срока '+date(dates[1])+'.')
      if(record.until&&dates[1]&&record.until!==dates[1])out.push('Введённый срок отличается.')
      if(!alert&&previous&&(previous.state!==status||previous.end!==dates[1]||previous.kind&&previous.kind!==type||
          previous.country&&previous.country!==country||previous.since!==dates[2]||previous.to!==dates[3]))
        out.push('Сведения в истории и в файле различаются.')
      if(flags&64)out.push('В записи есть примечание.')
      if(flags&128)out.push('Запись до 01.06.2019 носит информационный характер.')
     }
     return {title:record.number,domestic:!!domestic,risk:!!alert||hit.rows.some(r=>['02','03','09'].includes(r.status)),priority:out.length>0,info:out.length?out.join(' '):'Номер найден. Откройте карточку для сверки.'}
    }
    async function batch(ref,input,progress,current,db){
     const groups=new Map(),items=[]
     for(const record of input){
      const id=await Eac24.number(record.number),key=decodeKey(id)
      if(!current())return null
      if(!groups.has(key[0]))groups.set(key[0],[])
      groups.get(key[0]).push({record,key,latest:db?DocHistory29.latest(db,id):null})
     }
     for(const [prefix,group]of groups){
      const data=await block(ref,prefix)
      if(!current())return null
      for(const {record,key,latest}of group)items.push(inspect(record,searchBlock(data,key),latest))
      progress(items.length,input.length)
     }
     return items.sort((a,b)=>Number(b.domestic)-Number(a.domestic)||Number(b.risk)-Number(a.risk)||Number(b.priority)-Number(a.priority)||a.title.localeCompare(b.title,'ru'))
    }
    const refreshList=new WeakMap(),rollList55=new WeakMap()
    const newDay=el=>rollList55.get(el)?.()
    addEventListener('storage',e=>{
     if(e.key===Watch24.key||e.key===null)refreshList.get(dialog.querySelector('.docBatch29'))?.()
    })
    function review(el,openCard,focus,db){
     if(!el||!active)return
     const ref=active
     let ticket=0,source='',answer=[],running=false,page=0
     const age=()=>ref.h.date<today()?warn('Это архив. Проверьте более поздние изменения в реестре.'):
      ref.h.date>today()?warn('Дата файла позже сегодняшнего дня. Проверьте дату устройства.'):''
     el.innerHTML=detail('Сверить весь список с файлом ЕАЭС',
      note('Все сохранённые номера, независимо от фильтров. Файл на '+inFile(ref.h)+'. Список и отметки останутся без изменений.')+'<div data-age55>'+age()+'</div>'+
      '<div class="docPrior29"></div><div class="docScan29"></div><p role="status" tabindex="-1" class="docNote24"></p><div class="docChecked29"></div>')
     const area=el.querySelector('details'),tools=area.querySelector('.docScan29'),msg=area.querySelector('[role="status"]')
     const result=area.querySelector('.docChecked29')
     const stale='Список изменился. Откройте «Мои документы» заново.'
     const display=()=>{
      tools.innerHTML=active!==ref?'':wrap(running?arrow('cancelBatch','Остановить сверку'):b('batch',answer.length?'Сверить ещё раз':'Сверить с файлом','secondary58'))
      const pos=page*8
      const last=Math.ceil(answer.length/8)-1
      const nav=last>0?wrap(arrow('backFile','Назад',page?'':'disabled')+
       note('Страница '+(page+1)+' из '+(last+1))+arrow('nextFile','Далее',page<last?'':'disabled')):''
      result.innerHTML=answer.length?note('Сначала показаны строки, требующие внимания. Снимок не подтверждает действие документа в России.')+nav+
       answer.slice(pos,pos+8).map((r,i)=>'<article>'+b('openFileDoc',r.title,'text58','data-index="'+(pos+i)+'"')+(r.priority?warn:note)(r.info)+'</article>').join('')+
       arrow('closeFileList','Вернуться к списку'):''
      const list=el.parentElement.querySelector('.docList24')
      if(list)list.hidden=area.open&&answer.length>0
     }
     const clear=(why,bad=false)=>{
      ticket++;running=false;answer=[];source=''
      msg.className=bad?'docWarn24':'docNote24'
      msg.textContent=why
      display()
     }
     const prior=()=>DocHistory29.mount(area.querySelector('.docPrior29'),db,ref,null,null,focus,()=>{
      if(answer.length||running)clear('Появились ранние выпуски. Сверьте список ещё раз.')
     })
     prior()
     const changed=()=>{try{return JSON.stringify(Watch24.read())!==source}catch{return true}}
     const pause=()=>clear('Сверка остановлена. Список не изменён.')
     rollList55.set(el,()=>{
      area.querySelector('[data-age55]').innerHTML=age()
      const older=area.querySelector('.docPrior29')
      older.replaceWith(older.cloneNode(false))
      prior()
      if(answer.length||running)clear('Сменился день. Сверьте список заново.')
     })
     refreshList.set(el,()=>{if((answer.length||running)&&changed())clear(stale,true)})
     area.addEventListener('toggle',()=>{
      if(!area.open&&running){pause();return}
      if(area.open&&answer.length&&changed())clear(stale,true)
      else if(answer.length)display()
     })
     area.addEventListener('click',async e=>{
      const button=e.target.closest?.('button'),action=button?.dataset.doc24
      if(!action||!area.open||!el.isConnected)return
      if(action==='closeFileList'){area.open=false;focus(area.querySelector('summary'));return}
      if(action==='backFile'||action==='nextFile'){
       if(!answer.length||changed()){clear(stale,true);focus(msg);return}
       page=Math.max(0,Math.min(Math.ceil(answer.length/8)-1,page+(action==='nextFile'?1:-1)))
       display()
       const next=result.querySelector('[data-doc24="'+action+'"]')
       focus(next&&!next.disabled?next:result.querySelector('[data-doc24="openFileDoc"]'))
       return
      }
      if(action==='openFileDoc'){
       const row=answer[Number(button.dataset.index)]
       if(!row||changed()){clear(stale,true);focus(msg);return}
       await openCard(row.title)
       return
      }
      if(action==='cancelBatch'){pause();focus(msg);return}
      if(action!=='batch'||running||ref!==active)return
      let state
      try{state=Watch24.read()}catch{clear('Не удалось открыть список. Проверьте настройки браузера.',true);focus(msg);return}
      if(!state.rows.length){clear(stale,true);return}
      const rev=++ticket,current=()=>rev===ticket&&el.isConnected&&dialog.open&&area.open&&active===ref
      source=JSON.stringify(state)
      page=0;answer=[];running=true;display()
      msg.className='docNote24';msg.textContent='Читаем файл на устройстве…'
      const cancel=tools.querySelector('button')
      focus(cancel)
      const progress=(n,total)=>{if(n===total||n%10===0)msg.textContent='Сверено '+n+' из '+total}
      try{
       const r=await batch(ref,state.rows,progress,current,db)
       if(!r||!current())return
       const back=document.activeElement===cancel
       if(changed())clear(stale,true)
       else{
        running=false;answer=r
        msg.textContent='Сверено номеров — '+r.length+'. Строк на проверку — '+r.filter(item=>item.priority).length+'.'
        display()
       }
       if(back)focus(msg)
      }catch{
       if(!current())return
       const back=document.activeElement===cancel
       active=null
       clear('Сверка списка прервана. Проверьте номера и подключите файл заново. Сохранённые записи не изменены.',true)
       if(back)focus(msg)
      }
     })
     display()
    }
    return {tools,bind,query,render,review,risk,newDay}
   })()
