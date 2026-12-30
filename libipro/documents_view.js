   const DocView24=(()=>{
    const {types,states,statuses,accreditation,bodyState,issuerURL,registry,passport,shifted,urlDay}=Eac24
    const {linkOut:out,nfmt}=Marks23
    const group='https://fsa.gov.ru/use-of-technology/elektronnye-reestry/'
    const cert='https://pub.fsa.gov.ru/rss/certificate'
    const decl='https://pub.fsa.gov.ru/rds/declaration'
    const agency='https://pub.fsa.gov.ru/ral'
    // Direct public referral from Rosaccreditation news item 24400 (channel post 10538).
    // Never append a search term, treat the link as a receipt, or prefetch this page.
    const limitsRF55='https://pub.fsa.gov.ru/reaec/conformityDoc'
    const note=s=>'<p class="docNote24">'+ent(s)+'</p>'
    const warn=s=>'<p class="docWarn24">'+ent(s)+'</p>'
    const text=s=>'<p>'+ent(s)+'</p>'
    const date=s=>s?dateLabel(s):'нет даты'
    const shown=(d,e)=>d&&e?date(d)+' — '+date(e):d?'с '+date(d):e?'до '+date(e):'нет дат'
    const dayAfter=t=>date(shifted(t,-1))
    const b=(k,name,cls='',attrs='')=>'<button type="button" data-doc24="'+k+'" class="bt58 '+cls+'" '+attrs+'>'+ent(name)+'</button>'
    const arrow=(k,name,attrs='')=>b(k,name,'text58',attrs)
    const option=(v,label,sel)=>'<option value="'+ent(v)+'"'+(v===sel?' selected':'')+'>'+ent(label)+'</option>'
    const select=(k,label,dict,value='',empty='Не указано')=>'<label>'+ent(label)+'<select data-dv="'+k+'">'+
      (empty?option('',empty,value):'')+Object.entries(dict).map(([v,name])=>option(v,name,value)).join('')+'</select></label>'
    const input=(key,label,raw='',kind='text',attr='')=>{
     const box='<input data-dv="'+key+'" type="'+kind+'" value="'+ent(raw)+'" autocomplete="off" autocorrect="off" spellcheck="false" '+attr+'>'
     const ctrl=kind==='date'?'<span class="docDate25">'+box+
        '<span aria-hidden="true">'+ent(raw?date(raw):'ДД.ММ.ГГГГ')+'</span></span>':box
     return '<label>'+ent(label)+ctrl+'</label>'
    }
    const wrap=(s,cls='docRow24')=>'<div class="'+cls+'">'+s+'</div>'
    const detail=(s,body,show=false)=>'<details'+(show?' open':'')+'><summary>'+ent(s)+'</summary>'+body+'</details>'
    const field=(k,v)=>'<div><dt>'+ent(k)+'</dt><dd>'+ent(v)+'</dd></div>'
    const facts=items=>'<dl>'+items.map(([k,v])=>field(k,v)).join('')+'</dl>'
    const links=t=>'<div class="docLinks24">'+out(registry,'Полный реестр ЕАЭС')+
      (!['10','20'].includes(t)?out(cert,'Сертификаты РФ'):'')+
      (!['05','15'].includes(t)?out(decl,'Декларации РФ'):'')+out(limitsRF55,'Ограничения в РФ')+'</div>'
    const timeline=()=>detail('Что дополнительно проверить в России',
      text('Сверьте документ и выдавший его орган. Для документа из другой страны ЕАЭС откройте «Ограничения в РФ» и проверьте приостановление или прекращение на нужную дату. Если реестр не ответил, оставьте «Не проверено».')+
      wrap(out(group,'Реестры Росаккредитации')+out(agency,'Аккредитованные лица'),'docLinks24')+
      note('Вступление решения № 118 приостановлено с 24.09.2026. Решение № 157 об отмене опубликовано 09.12.2026. Указанная дата вступления в силу — 08.01.2027. Проверьте документы и последующие изменения.')+
      wrap(out('https://docs.eaeunion.org/documents/463/10915/','Решение № 118')+out('https://docs.eaeunion.org/documents/463/11080/','Решение № 157'),'docLinks24'))
    function filesReport(db,absent=false){
     if(!db?.received?.length)return {attention:warn('Выпуски ЕАЭС недоступны. Поиск по изменениям не выполнен. Откройте реестр по ссылке.'),tail:arrow('retry','Повторить загрузку')}
     const {q,received,held,total,fail,complete}=db
     const last=received[0].s.stamp,first=received.at(-1).s.stamp
     const wanted=Array.from({length:7},(_,i)=>shifted(q.target,-i))
     const files=new Set(received.map(({s})=>s.stamp))
     const misses=wanted.filter(t=>!files.has(t)||q.tried?.[t]&&q.tried[t]!=='ok')
     const currentFiles=wanted.length-misses.length
     const gap=held||fail.length||complete!==7||misses.length
     const current=today()
     const stale=last!==current
     const saved=d=>!wanted.includes(d)||misses.includes(d)
     const lost=misses.map(d=>dayAfter(d))
     const lines=[]
     if(absent)lines.push('Номера нет в проверенных выпусках за '+dayAfter(first)+(first!==last?' — '+dayAfter(last):'')+'. Это не доказывает подделку.')
     if(gap)lines.push('Сверено '+currentFiles+' из 7 выпусков.'+(lost.length?' Не проверены изменения за '+lost.join(', ')+'.':' Часть файлов требует проверки.'))
     if(stale&&!(gap&&q.target===current&&last<current&&misses.includes(q.target)))
      lines.push(last<current?'Последние данные за '+dayAfter(last)+'.':'Дата выпуска '+date(last)+' позже сегодняшней. Проверьте дату устройства.')
     if(lines.length)lines.push(absent?'Проверьте номер и полный реестр ЕАЭС.':'Сверьтесь с полным реестром ЕАЭС.')
     return {attention:lines.length?warn(lines.join(' ')):'',tail:
       detail((gap?'Период проверки '+dayAfter(wanted.at(-1))+' — '+dayAfter(q.target):'Изменения за '+dayAfter(first)+' — '+dayAfter(last))+' · '+nfmt(total)+' записей'+(gap?' с архивом':''),
        note('Каждый выпуск охватывает сутки до 00:00 МСК указанной в архиве даты. Один документ может встречаться несколько раз.')+
        note('Проверка источника · '+date(q.target)+'. Сверка файлов не подтверждает действие документа в России.')+
        (fail.length?warn('Не прочитаны файлы на '+fail.map(date).join(', ')+'.'):'')+
        '<ul>'+received.map(({s})=>'<li>'+out(urlDay(s.stamp),'За '+dayAfter(s.stamp))+' · '+nfmt(s.count)+(saved(s.stamp)?' · архивная копия':'')+'</li>').join('')+'</ul>'+
        wrap(out(passport,'Описание данных ЕЭК'),'docLinks24'))}
    }
    function coverage(db){
     const p=filesReport(db)
     return p.attention+p.tail
    }
    const historyData=r=>facts([['Вид',types[r[2]]],['Страна регистрации',states[r[1]]],
       ['Срок документа',shown(r[4],r[5])],['Период статуса',shown(r[6],r[7])]])
    const reference=entry=>detail('Источник и детали записи',
       text('Выпуск на '+date(entry.s.stamp)+' к 00:00 МСК. Запись № '+nfmt(entry.line)+' в порядке файлов архива.')+
       wrap(out(urlDay(entry.s.stamp),'Получить архив за '+dayAfter(entry.s.stamp)),'docLinks24')+
       note('SHA-256 исходного ZIP')+'<code>'+ent(entry.s.archive)+'</code>'+
       facts([['Техрегламенты',entry.r[8].join(', ')||'нет сведений'],['Точные коды',entry.r[9].join(', ')||'нет сведений']]))
    // An older match does not make the current week complete. Retain all gaps and stale dates.
    function earlierMatch(area,db){
     const empty=area?.querySelector('[data-week-absence29]')
     if(empty&&db?.received?.length){
      const start=dayAfter(db.received.at(-1).s.stamp),end=dayAfter(db.received[0].s.stamp)
      empty.innerHTML=filesReport(db).attention+note('В проверенных изменениях за '+start+(end===start?'':' — '+end)+' записей по этому номеру нет.')
     }
     const file=area?.querySelector('[data-file-absence29]')
     if(file)file.textContent='В файле ЕАЭС совпадений нет. Найдена запись в раннем выпуске. Текущий статус сверьте в реестре.'
    }
    // Keep status and issuer evidence separate. A manually entered number
    // is useful for inspection but cannot establish a link to the document.
    function issuerStep50(a,db){
     if(!a?.linked||!a.org||a.ambiguous)return 'Сверьте орган выдачи'
     if(a.org[4]==='02')return 'Орган исключён из реестра'
     if(a.org[6]!=='01')return 'Сверьте ограничения аккредитации'
     if(a.difference)return 'Даты аккредитации различаются'
     if(!a.s||a.issues?.length||db?.q?.orgStatus!=='ok'||a.s.stamp!==today())return 'Сверьте орган выдачи'
     return ''
    }
    function result(db,matches,local=null,authority=null){
     const hit=matches[0],file=local&&!local.error
     const box=filesReport(db,!hit&&!file)
     if(!hit)return (file&&local.total&&db?.received?.length?note('В загруженных выпусках за неделю этого номера нет.'):'')+
       (!file&&db?.received?.length?'<div data-week-absence29>'+box.attention+'</div>':box.attention)+box.tail+links()+timeline()
     const r=hit.r,other=matches.slice(1)
     const positive=!hit.ambiguous&&['01','04','05'].includes(r[3])
     const check=positive&&(!r[4]||!r[5]||!!(r[10]&4)||Eac24.checkPeriod(r[4],r[5],r[6],r[7]))
     const step=positive?issuerStep50(authority,db):''
     const original='В файле ЕАЭС — '+statuses[r[3]].toLocaleLowerCase('ru')
     const dateText=dayAfter(hit.s.stamp)
     const name=hit.ambiguous?'Несколько записей':check?'Сверьте даты':step||'Изменения ЕАЭС'
     const title=step?name:((positive||hit.ambiguous)?name:original)+' · '+dateText
     const orgDate=step&&!check&&authority?.linked&&authority.s?'Реестр органов на '+date(authority.s.stamp)+'. ':''
     const asOf=step?'Изменения за '+dateText+'. ':''
     const status=positive&&!check?original+'. ':''
     const important=step||check||!positive
     return '<section class="docResult24"><h3>'+(important?'<span class="docDiff24">'+ent(title)+'</span>':ent(title))+'</h3>'+
       (orgDate?note(orgDate.trim()):'')+
       note(asOf+status+'Статус в России отдельно не подтверждён.')+
       (step?b('showIssuer','Орган и дата выдачи','secondary58'):'')+
       box.attention+(check?warn('Сроки требуют проверки. Откройте исходную запись ЕАЭС.')+detail('Статус из выпуска',text('В файле ЕАЭС — '+statuses[r[3]].toLocaleLowerCase('ru')+'.')):'')+
       historyData(r)+Eac24.caution(hit).map(warn).join('')+
       (hit.ambiguous?text('Статус первой записи в файле — '+statuses[r[3]]+'. Сопоставьте все записи в реестре.'):'')+
       links(r[2])+reference(hit)+
       (other.length?detail('Другие записи по этому номеру ('+other.length+')',other.slice(0,30).map(e=>
        text(dayAfter(e.s.stamp)+' · '+statuses[e.r[3]]+' · '+states[e.r[1]]+' · '+types[e.r[2]])+reference(e)).join('')+
        (other.length>30?note('Показаны первые 30. Все записи доступны в полном реестре.'):'') ):'')+
       box.tail+timeline()+'</section>'
    }
    function issuer(db,a){
     if(!a)return ''
     const caption=wrap(out(issuerURL,'Органы ЕАЭС')+out(agency,'Аккредитованные лица РФ')+out('https://docs.eaeunion.org/upload/iblock/04a/46v7ppwhmm2vbdoxvlzuhg1mv5a0m3ql/err_31052024_59_doc.pdf#page=84','Статусы ЕЭК, табл. 12'),'docLinks24')
     const held=a.s&&(a.s.stamp!==today()||db.q.orgStatus!=='ok')?warn('Показана сохранённая редакция. Проверьте состояние органа в реестре.'):''
     const discrepancy=a.difference?warn('Даты регистрации аккредитации различаются. В документе '+date(a.dates[0])+', в реестре органов '+date(a.dates[1])+'. Уточните причину.'):''
     if(a.indirect){
      const same=!a.ahead&&a.dates[0]&&a.dates[0]===a.dates[1]
      const clue=same?'Номер и дата регистрации аккредитации совпали ('+date(a.dates[0])+').':
       'В реестре найден такой номер аккредитации.'
      const why=a.hasId?'По идентификатору из документа орган не найден.':'В документе нет идентификатора органа.'
      return text(clue+' Реестр ЕАЭС на '+date(a.s.stamp)+'.')+held+discrepancy+
       (a.ahead?warn('Дата регистрации аккредитации позже даты данных об органе.'):
        !same&&!a.difference?note('Одной из дат регистрации нет.'):'')+
       warn(why+' Сверьте орган по оригиналу документа.')+caption
     }
     if(!a.org){
      const s=a.limited?'В этом выпуске нет данных для сверки номера и даты аккредитации.':a.several?'Этот номер аккредитации относится к нескольким записям.':
       a.ambiguous?'В выпуске несколько документов с этим номером. Орган не выбран.':
       a.reference?'В реестре нет одного из номеров аккредитации из документа.':
       a.unknown?'Не удалось открыть список органов.':a.conflict?'Реквизиты указывают на разные органы.':
       a.country?'Страны органа и регистрации не совпали.':a.other?'Номер относится к другому виду организации.':
       'Точного совпадения с органом нет.'
      return warn(s+' Сверьте номер аккредитации и дату выдачи вручную.')+caption
     }
     const {org:o,s}=a
     return text((a.linked?'Идентификатор в документе совпал. ':'По введённому номеру. ')+'Реестр ЕАЭС на '+date(s.stamp)+'.')+
       held+discrepancy+a.issues.map(warn).join('')+
       facts([['Страна органа',states[o[2]]],['Орган',bodyState[o[4]]+' · статус от '+date(o[5])],
        ['Аккредитация',accreditation[o[6]]+' · статус от '+date(o[7])],['Срок аккредитации',shown(o[8],o[9])]])+
       note('Запись не подтверждает полномочия на дату выдачи. Проверьте область аккредитации и решение на эту дату.')+caption
    }
    function compare(rows){
     if(!rows.length)return note('Для сравнения укажите хотя бы одно поле.')
     const state={unknown:'Нет сведений',equal:'Совпало',different:'Сверить'}
     return '<dl class="docMatch24">'+rows.map(({label,state:k})=>'<div><dt>'+ent(label)+'</dt><dd'+
       (k==='equal'?'':' class="docDiff24"')+'>'+state[k]+'</dd></div>').join('')+'</dl>'+
      note('Сравнение учитывает написание букв и знаков, кроме регистра и повторных пробелов. Совпадение отдельных полей не подтверждает применимость документа.')
    }
    function hints(db,code){
     if(!db?.received?.length)return coverage(db)
     const data=Eac24.hint(db,code)
     return note('Код '+code+' · ориентир по недавним записям. Подтвердите применимость по описанию и назначению товара.')+
      (data.length?'<ul>'+data.map(v=>'<li>'+ent(v.tr)+' · '+nfmt(v.count)+' док. '+out(urlDay(v.sample),'За '+dayAfter(v.sample)+', № '+nfmt(v.line))+'</li>').join('')+'</ul>':
       text('Точных совпадений в изменениях нет. Это не освобождает от проверки требований.'))+coverage(db)+links()
    }
    function memory(d){
     if(!d)return ''
     const {date:term,caution,title,days}=Watch24.due(d)
     return (caution?warn('Срок в записи ЕАЭС отличается от введённого. Для напоминания взята более ранняя дата.'):'')+
       text(title+(term&&days<=30?' · '+date(term):''))+
       (d.rfDay?text('Отметка пользователя по РФ на '+date(d.rfDay)+' — '+Watch24.russian[d.rf].toLowerCase()+'.'):'')+
       detail('История по номеру ('+d.log.length+')',
        '<ol>'+d.log.slice().reverse().map(t=>'<li>'+ent(t.via==='rf'?date(t.day)+' · РФ, вручную. '+Watch24.russian[t.state]:
          t.via==='eu'?dayAfter(t.day)+' · ЕАЭС. '+statuses[t.state]+'. '+(Eac24.outside(t.end)?'Сверьте дату из источника — '+date(t.end):t.end?'Срок до '+date(t.end):'Срок не указан'):date(t.at)+(t.end?(Eac24.outside(t.end)?' · Сверьте введённую дату — ':' · Вы ввели срок до ')+date(t.end):' · Без срока'))+
          (t.via==='eu'?detail('Основание',out(urlDay(t.day),'Архив ЕАЭС, запись '+nfmt(t.line))+
           (t.country&&t.kind?text(states[t.country]+' · '+types[t.kind]):note('В старой записи нет страны и вида документа.'))+
           text('Начало статуса — '+date(t.since)+'. Замечено '+date(t.at)+'.')+'<code>'+ent(t.sha)+'</code>'):'')+'</li>').join('')+'</ol>'+
          note('В браузере хранятся последние 32 изменения по номеру. Для спора сохраните подлинники.'))
    }
    return {note,warn,text,b,arrow,option,select,input,wrap,detail,links,timeline,coverage,result,earlierMatch,issuer,compare,hints,memory,date}
   })()
