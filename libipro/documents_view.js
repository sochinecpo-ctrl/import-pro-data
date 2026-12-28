   const DocView24=(()=>{
    const {types,states,statuses,accreditation,bodyState,issuerURL,registry,passport,shifted,urlDay}=Eac24
    const {linkOut:out,nfmt}=Marks23
    const group='https://fsa.gov.ru/use-of-technology/elektronnye-reestry/'
    const cert='https://pub.fsa.gov.ru/rss/certificate'
    const decl='https://pub.fsa.gov.ru/rds/declaration'
    const agency='https://pub.fsa.gov.ru/ral'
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
    const links=t=>'<div class="docLinks24">'+out(registry,'Реестр ЕАЭС')+
      (!['10','20'].includes(t)?out(cert,'Сертификаты РФ'):'')+
      (!['05','15'].includes(t)?out(decl,'Декларации РФ'):'')+'</div>'
    const timeline=()=>detail('Что дополнительно проверить в России',
      text('Проверьте документ и выдавший его орган. Отдельно сверьте ограничения на территории России на нужную дату. В программе нет подтверждённой полной выгрузки таких ограничений.')+
      wrap(out(group,'Реестры Росаккредитации')+out(agency,'Аккредитованные лица'),'docLinks24')+
      note('Вступление решения № 118 приостановлено с 24.09.2026. Решение № 157 об отмене опубликовано 09.12.2026. Указанная дата вступления в силу — 08.01.2027. Проверьте документы и последующие изменения.')+
      wrap(out('https://docs.eaeunion.org/documents/463/10915/','Решение № 118')+out('https://docs.eaeunion.org/documents/463/11080/','Решение № 157'),'docLinks24'))
    function coverage(db){
     if(!db?.received?.length)return warn('Выпуски ЕАЭС недоступны. Поиск не выполнен. Откройте реестр по ссылке.')+arrow('retry','Повторить загрузку')
     const {q,received,held,total,fail,complete}=db
     const last=received[0].s.stamp,first=received.at(-1).s.stamp
     const gap=held||fail.length||complete!==7
     const stale=last!==today()
     return (gap?warn('Есть пропуски или неподтверждённые файлы. Сверьте номер в полном реестре.'):'')+
       (stale?warn((last<today()?'Последний доступный выпуск на ':'Дата выпуска позже даты устройства — ')+date(last)+'. Проверьте свежесть данных.'):'')+
       detail((gap?'Получено выпусков — '+received.length+' из 7':'Изменения за '+dayAfter(first)+' — '+dayAfter(last))+' · '+nfmt(total)+' записей',
        note('Каждый выпуск охватывает сутки до 00:00 МСК указанной в архиве даты. Один документ может встречаться несколько раз.')+
        (fail.length?warn('Не прочитаны файлы на '+fail.map(date).join(', ')+'.'):'')+
        '<ul>'+received.map(({s})=>'<li>'+out(urlDay(s.stamp),'За '+dayAfter(s.stamp))+ ' · '+nfmt(s.count)+'</li>').join('')+'</ul>'+
        wrap(out(passport,'Описание данных ЕЭК'),'docLinks24'))
    }
    const historyData=r=>facts([['Вид',types[r[2]]],['Страна регистрации',states[r[1]]],
       ['Срок документа',shown(r[4],r[5])],['Период статуса',shown(r[6],r[7])]])
    const reference=entry=>detail('Источник и детали записи',
       text('Выпуск на '+date(entry.s.stamp)+' к 00:00 МСК. Запись № '+nfmt(entry.line)+' в порядке файлов архива.')+
       wrap(out(urlDay(entry.s.stamp),'Получить архив за '+dayAfter(entry.s.stamp)),'docLinks24')+
       note('SHA-256 исходного ZIP')+'<code>'+ent(entry.s.archive)+'</code>'+
       facts([['Техрегламенты',entry.r[8].join(', ')||'нет сведений'],['Точные коды',entry.r[9].join(', ')||'нет сведений']]))
    function result(db,matches){
     const hit=matches[0]
     let box=coverage(db)
     if(!hit){
      if(db?.received?.length)box=warn('В загруженных изменениях номер не найден. Проверьте написание и полный реестр. Отсутствие здесь не доказывает подделку.')+box
      return box+links()+timeline()
     }
     const r=hit.r,other=matches.slice(1)
     const name=hit.ambiguous?'Несколько записей':'В файле ЕАЭС — '+statuses[r[3]].toLocaleLowerCase('ru')
     return '<section class="docResult24"><h3>'+ent(name)+'</h3>'+
       note('Изменения за '+dayAfter(hit.s.stamp)+'. Статус в России отдельно не подтверждён.')+
       historyData(r)+Eac24.caution(hit).map(warn).join('')+
       (hit.ambiguous?text('Статус первой записи в файле — '+statuses[r[3]]+'. Сопоставьте все записи в реестре.'):'')+
       links(r[2])+reference(hit)+
       (other.length?detail('Другие записи по этому номеру ('+other.length+')',other.slice(0,30).map(e=>
        text(dayAfter(e.s.stamp)+' · '+statuses[e.r[3]]+' · '+states[e.r[1]]+' · '+types[e.r[2]])+reference(e)).join('')+
        (other.length>30?note('Показаны первые 30. Все записи доступны в полном реестре.'):'') ):'')+
       box+timeline()+'</section>'
    }
    function issuer(db,a){
     if(!a)return ''
     const caption=wrap(out(issuerURL,'Органы ЕАЭС')+out(agency,'Аккредитованные лица РФ')+out('https://docs.eaeunion.org/upload/iblock/04a/46v7ppwhmm2vbdoxvlzuhg1mv5a0m3ql/err_31052024_59_doc.pdf#page=84','Статусы ЕЭК, табл. 12'),'docLinks24')
     if(!a.org){
      const s=a.several?'Номер аккредитации встречается у нескольких организаций.':
       a.unknown?'Срез органов не прочитан.':a.conflict?'Идентификатор из документа и введённый номер указывают на разные органы.':
       a.country?'Страны органа и регистрации не совпали.':a.other?'Номер относится к другому виду организации.':
       'Точного совпадения с органом нет.'
      return warn(s+' Сверьте номер аккредитации и дату выдачи вручную.')+caption
     }
     const {org:o,s}=a
     return text((a.linked?'Идентификатор в документе совпал. ':'По введённому номеру. ')+'Реестр ЕАЭС на '+date(s.stamp)+'.')+
       (s.stamp!==today()||db.q.orgStatus!=='ok'?warn('Показана сохранённая редакция. Проверьте состояние органа в реестре.'):'')+
       facts([['Страна органа',states[o[2]]],['Орган',bodyState[o[4]]+' · событие '+date(o[5])],
        ['Аккредитация',accreditation[o[6]]+' · событие '+date(o[7])],['Срок аккредитации',shown(o[8],o[9])]])+
       a.issues.map(warn).join('')+
       note('Срез не подтверждает полномочия на дату выдачи. Проверьте область аккредитации и решение на эту дату.')+caption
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
     const {date:term,caution,title}=Watch24.due(d)
     return (caution?warn('Срок в записи ЕАЭС отличается от введённого. Для напоминания взята более ранняя дата.'):'')+
       text(title+(term?' · '+date(term):''))+
       (d.rfDay?text('Отметка пользователя по РФ на '+date(d.rfDay)+' — '+Watch24.russian[d.rf].toLowerCase()+'.'):'')+
       detail('История по номеру ('+d.log.length+')',
        '<ol>'+d.log.slice().reverse().map(t=>'<li>'+ent(t.via==='rf'?date(t.day)+' · РФ, вручную. '+Watch24.russian[t.state]:
          t.via==='eu'?dayAfter(t.day)+' · ЕАЭС. '+statuses[t.state]+'. Срок до '+date(t.end):date(t.at)+' · Вы ввели срок до '+date(t.end))+
          (t.via==='eu'?detail('Основание',out(urlDay(t.day),'Архив ЕАЭС, запись '+nfmt(t.line))+
           text('Начало статуса — '+date(t.since)+'. Замечено '+date(t.at)+'.')+'<code>'+ent(t.sha)+'</code>'):'')+'</li>').join('')+'</ol>'+
          note('В браузере хранятся последние 32 изменения по номеру. Для спора сохраните подлинники.'))
    }
    return {note,warn,text,b,arrow,option,select,input,wrap,detail,links,timeline,coverage,result,issuer,compare,hints,memory,date}
   })()
