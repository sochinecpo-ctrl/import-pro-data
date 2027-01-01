   // Controls and evidence only. All values are supplied by the calculator.
   const surface96=(()=>{
    const style=document.createElement('style')
    style.textContent=/*THEME*/
    document.head.append(style)
    const find=(s,where=document)=>where.querySelector(s)
    const node=(kind,cls,text)=>{
     const el=document.createElement(kind)
     if(cls)el.className=cls
     if(text)el.textContent=text
     return el
    }
    function change(el,text){
     if(el&&el.textContent!==text)el.textContent=text
    }
    function newLink(text,href){
     const a=node('a','evidence96',text)
     a.href=href
     a.rel='noreferrer noopener'
     a.target='_blank'
     a.setAttribute('aria-label',text+' · откроется в новой вкладке')
     return a
    }
    function metadata(q,example=false,used=undefined){
     const db=official.date
     const date=q?.date
     const selected=date&&date18(date)?dateLabel(date):''
     const rate=selected&&DayRates34.bank(date)
     const applicable=!!(rate&&date18(rate.effective)&&rate.date===date&&rate.effective<=date)
     const same=selected&&db===date&&applicable&&!pageChanged27()
     const confirmed=!!(same&&verifiedDay22()&&!example&&DayRates34.status98(q).confirmed)
     const archive=same&&date<today()
     const caption=example?'Учебный пример · '+dateLabel(db):archive?'Архив · расчёт на '+selected:
      confirmed?'Подтверждено на '+selected:'Дата расчёта не подтверждена'
     const scope=confirmed?'Подтверждено на '+selected:
      'База на '+dateLabel(db)+(selected&&date!==db?' · дата ДТ '+selected:'')
     const converted=used===undefined&&same?Chain99.applied(q):used
     const bank=!applicable?'Курс ЦБ не подтверждён':converted===false?'Пересчёт в рубли не нужен':
      (converted===true?'Курс ЦБ с ':'Справочный курс ЦБ с ')+dateLabel(rate.effective)
     const label=confirmed?caption+' · '+bank:caption
     return {basis:scope+'. '+bank+'.',confirmed,caption,label,bank}
    }
    function datedDetails(here,meta){
     if(!here)return
     const group=here.parentElement
     let dates=find(':scope > .detailDates96',group)
     if(!dates){
      dates=node('p','detailDates96')
      here.after(dates)
     }
     change(dates,meta.confirmed?'Сверьте условия по товару и документы до подачи декларации.':meta.basis)
    }
    function invoiceDates(){
     const dates=find('#dates61',root)
     if(!dates||!own?.q||dates.closest('.fileDates96')||find('button',dates))return
     const fold=node('details','fileDates96')
     fold.append(node('summary','',dates.childElementCount>1?'Даты инвойса и ДТ':'Данные декларации'))
     dates.before(fold)
     fold.append(dates)
    }
    function context(q,item=false){
     const meta=metadata(q,!!(own?.demo||own?.learn58))
     return '<div class="why96" data-signal96="'+(meta.confirmed?'ok':'attention')+'"><b>'+ent(meta.basis)+'</b><p>'+
      (item?'Сверьте ставку для кода и страны по ссылкам ниже.':'Ставки и основания по каждой позиции доступны в списке товаров.')+'</p></div>'
    }
    function tools(z){
     homeStatus()
     const target=find('#toolGroups32',z)
     if(!target)return
     const sec=node('section','group32 shortcuts96')
     const list=node('div','rows32')
     const choices=[]
     if(!own&&!ask&&!warning&&!loading)choices.push(actionCard('example96','play','Пример на 100 товаров',DayRates34.block98(official.date)?'Открыть инвойс без расчёта платежей':'Пройти все шаги без своего файла'))
     choices.push(actionCard('template96','download','Скачать шаблон Excel','Колонки и формат для загрузки'))
     if(!own&&!ask&&!warning&&!loading)choices.push(actionCard('alone32','edit','Рассчитать без файла','Выбрать способ ввода'))
     list.innerHTML=choices.join('')
     sec.append(node('h2','','С чего начать'),list)
     target.prepend(sec)
     studio97.install(z)
     if(location.protocol==='https:'&&feedState27.web){
      const section=node('section','group32 control96')
      section.append(node('h2','','Проверка данных'))
      const rows=node('div','rows32')
      if(feedState27.cloud.log&&!find('[data-w58=cloud272]',target))
       rows.innerHTML=actionCard('cloud272','history','Журнал проверок','Что обновилось и какие разделы требуют сверки')
      const link=newLink('Состояние источников','./status.html')
      link.classList.add('directory96')
      rows.append(link)
      section.append(rows)
      target.append(section)
     }
    }
    function openExample(k){
     if(loading||current!=='more')return
     if(k==='template96'){handle('template');flash('Шаблон готов. Откройте его в загрузках.');return}
     if(own||ask||warning)return
     go('invoice',false)
     handle('demo')
    }
    function result(){
     studio97.result()
     const sets=find('.three58',root)
     const entry=sets&&find('.seeBudget',sets)
     if(!entry||!own?.q||!active?.a?.r||stage!==3||ask||loading||warning)return
     const sample=!!(own.demo||own.learn58)
     const meta=metadata(own.q,sample)
     invoiceDates()
     let stamp=find('#evidence96',sets)
     if(!stamp){
      stamp=node('p','receipt96')
      stamp.id='evidence96'
      const basis=find('#basis26',root)
      const terms=find('.policy27',root)
      if(basis)sets.before(basis)
      if(terms)sets.after(terms)
      sets.prepend(entry,stamp)
      for(const [key,caption] of [['seeBudget','Почему такая сумма'],['seeNet','Разобрать себестоимость'],['seeTax','Сверить платежи и сбор']]){
       const control=find('.'+key,sets)
       if(!control)continue
       control.setAttribute('aria-describedby','evidence96')
       const action=find('.see58',control)
       if(action&&action.firstChild?.nodeType===3)action.firstChild.nodeValue=caption+' '
      }
      const h=find('.f-titleline h3',root)
      if(h&&h.textContent==='Результат на примере')h.textContent='Результат'
      const route=h?.parentElement.querySelector('p')
      const tail=' · '+dateLabel(own.q.date)
      if(route&&route.textContent.endsWith(tail)&&own.q.date===official.date)route.textContent=route.textContent.slice(0,-tail.length)
     }
     stamp.dataset.signal96=meta.confirmed?'ok':'attention'
     change(stamp,meta.label)
     if(!sample)stamp.classList.remove('lessonCopy96')
     const band=find('#basis26',root)
     // Never remove a recall, an inconsistent clock or a disclosure.
     if(band)band.classList.toggle('sameCaption96',!sample&&band.textContent.trim()===meta.caption)
     const copy=find('.iprHintMobile',root)
     if(copy)copy.classList.toggle('sameCaption96',!sample&&copy.textContent.trim()===meta.caption)
    }
    function support(el){
     if(!el||find('.support96',el))return
     const reason=(find('.reason19',el)||find('p',el)||el).textContent
     let todo='',anchor=null
     if(/3912398500|108С/.test(reason)){
      todo='Не переносите сумму в декларацию. Сверьте основание пошлины по коду.'
      anchor=newLink('Решение ЕЭК № 13',proof13.law)
     }else if(/3215110000/.test(reason)){
      todo='Сопоставьте характеристики краски с описанием позиции. Замена кода требует вашего выбора.'
      anchor=newLink('Решение ЕЭК № 43',/*INK*/)
     }else if(/854470000[019]/.test(reason)){
      todo='Проверьте описание кабеля и выберите код по документам.'
      anchor=newLink('Сверить коды по решению № 150',scope39.decision)
     }else if(/не подтвержд|различают|расходят|несовпад|не совпал|закрыт|нет курса/i.test(reason)&&/став|дат|курс|баз|редакц|раздел/i.test(reason)){
      todo='Сверьте ставку и курс на дату ДТ. Для текущей поставки дождитесь подтверждения данных.'
      if(location.protocol==='https:'&&feedState27.web)anchor=newLink('Проверить разделы базы','./status.html#sources')
     }else if(/происхожден|страна|страну/i.test(reason)&&/закрыт|не знаю|неизвест/i.test(reason)){
      todo='От страны зависит пошлина. Уточните происхождение по документам поставщика.'
     }else return
     const block=node('div','support96')
     block.append(node('p','',todo))
     if(anchor)block.append(anchor)
     el.dataset.signal96='closed'
     const target=find(':scope > div:first-child',el)
     ;(el.matches('.callout58')&&target?target:el).append(block)
    }
    function present(){
     compact()
     homeStatus()
     if(own&&stage===3)result()
     if(own&&stage<3)invoiceDates()
     if(own)demoLabels()
     const hold=find('.callout58[data-hold13],.callout58[data-day-hold35]',root)
     if(hold)basis98.show()
     for(const step of root.querySelectorAll('.f-steps li')){
      if(Array.prototype.indexOf.call(step.parentElement.children,step)===stage-1)step.setAttribute('aria-current','step')
      else step.removeAttribute('aria-current')
     }
    }
    function vehicle(){
     const view=find('#carD22[open] #carReport22 .carScore22')
     if(!view||find('.support96',view))return
     const warning=find('#carDay56')
     const reason=find('p',view)
     if(!warning||!reason||!/закрыт|не подтвержд/i.test(reason.textContent))return
     const data=find('#carD22 a[href^="https:"]')
     const box=node('div','support96')
     view.dataset.signal96='closed'
     box.append(node('p','','Сумму нельзя включать в бюджет. Проверьте дату, категорию и документы автомобиля.'))
     if(data)box.append(newLink('Проверить коэффициенты',data.href))
     view.append(box)
    }
    function homeStatus(){
     // Only condense the ordinary incomplete check. Retain every security,
     // rollback, change of edition, watched-code and network notice.
     const bar=find('#hub58 #status58')
     if(!bar)return
     const primary=find(':scope > .stale58[data-w58="data"]',bar)
     const route=find(':scope > button[data-w58="cloud272"]:not(.whyBar96)',bar)
     const strip=find('#updateLine58:not([hidden]) .strip27.amber27')
     const title=strip&&find(':scope > div[aria-live]',strip)
     const report=feedState27.cloud?.log
     const currentDay=today()
     const ordinary=!!(primary&&report&&['error','review'].includes(report.status)&&
      report.day<=currentDay&&official.date<=currentDay&&feedState27.web&&!feedState27.blocked&&
      !feedState27.pending&&!feedState27.loading&&!feedState27.busy&&!feedState27.fault&&feedState27.online&&
      !feedState27.cloud.reading&&!feedState27.cloud.offline&&!feedState27.cloud.failures.length&&
      !watchHits27.length&&document.documentElement.dataset.iprEdition==='valid'&&
      Feed27.active()===Feed27.installed()&&Object.keys(report.steps).length===15&&
      (route||title&&strip.querySelectorAll('button').length===1&&find('[data-w58="cloud272"]',strip)&&
       title.textContent===sourceMeter22(report)))
     if(strip)strip.classList.toggle('fold96',ordinary&&!route)
     if(!ordinary){
      bar.classList.remove('digest96','quiet96')
      find('.onlyDay96',bar)?.remove()
      return
     }
     // Point the status to the current declaration. Keep the full journal in More.
     const form=find('#flow53',document)
     const help=form?.querySelector('[data-day-hold35],[data-hold13]')
     const explained=own&&(current==='invoice'||current==='issues')&&
      (help||own.demo||own.learn58||form?.querySelector('#basis26:not([hidden]),.iprHintMobile'))
     const minimal=!own&&current!=='invoice'
     const note=bar.dataset.day36||''
     const match=/^На (\d{2}\.\d{2}\.\d{4}) итог закрыт$/.exec(note)
     const archive=!!(own?.demo||own?.learn58||/^Архив ·/.test(note))
     const suppress=!!(explained||minimal||archive&&own&&current==='invoice')
     const state=suppress?'':archive?'Архивная поставка':match?'Расчёт на '+match[1]+' закрыт':'Нет расчёта на сегодня'
     let message=find('.onlyDay96',bar)
     if(!state){
      if(message)message.remove()
     }else{
      if(!message){
       message=node('details','onlyDay96')
       const summary=node('summary','')
       summary.append(node('span',''),node('span','reason96','Почему?'))
       message.append(summary,node('p',''))
       primary.before(message)
      }
      change(find('summary span',message),state)
      basis98.home(message)
     }
     bar.classList.add('digest96')
     bar.classList.toggle('quiet96',!state)
    }
    function demoLabels(){
     // Only consolidate the exact redundant educational stamp. Never
     // suppress a hold, a file mismatch or a warning about a different day.
     const sample=!!(own?.demo||own?.learn58)
     const heading=find('.f-titleline h3',root)
     const marker='Учебный пример · '+dateLabel(official.date)
     if(!sample||!heading||pageChanged27()){
      for(const badge of root.querySelectorAll('.lessonCopy96'))badge.classList.remove('lessonCopy96')
      return
     }
     if(stage===2&&heading.textContent==='Расходы по поставке')change(heading,'Расходы · пример')
     if(stage===3&&['Результат','Результат на примере'].includes(heading.textContent))change(heading,'Пример расчёта')
     const lesson=stage===1?find('p',heading.parentElement)?.textContent?.includes('Пример'):
         /пример/i.test(heading.textContent)
     for(const badge of root.querySelectorAll('.iprHintMobile,#basis26')){
      const duplicate=!!lesson&&badge.textContent.trim()===marker
      badge.classList.toggle('lessonCopy96',duplicate)
     }
     const strip=find('.f-strip > span:last-child',root)
     if(strip&&strip.textContent.startsWith('Учебный пример · Дата ДТ · ')&&!strip.closest('details')&&!find('button',strip)){
      const more=node('details','datesMenu96')
      more.append(node('summary','','Дата и курс'))
      strip.before(more)
      more.append(strip)
     }
     if(lesson&&stage===3){
      const stamp=find('#evidence96',root)
      if(stamp&&stamp.textContent===marker)stamp.classList.add('lessonCopy96')
     }
    }
    function carLabels(){
     const car=find('#carD22[open]')
     if(!car)return
     const banner=find('#carDay56',car)
     const label=find('#carReport22 .carScore22.ready22 > h3',car)
     const message=find('#carNote22',car)
     const day=find('#v22_date',car)?.value
     const expected=day&&date18(day)?'Учебный пример · '+dateLabel(day):''
     const preview=!!(expected&&day<today()&&message?.textContent.startsWith('Учебный пример ·')&&
      banner?.textContent.trim()===expected&&!find('button,a',banner)&&label&&
      [expected,'Утильсбор в примере'].includes(label.textContent))
     if(banner)banner.classList.toggle('lessonCopy96',preview)
     if(preview)change(label,'Утильсбор в примере')
    }
    function compareLabels(){
     const button=find('#window58 button[data-w58=chooseDemoPair]')
     if(button&&button.textContent.trim()==='Пример на '+dateLabel(official.date))
      change(button,'Показать пример')
    }
    function reportDates(){
     const hero=find('#cloudPanel272 .cloud-hero272')
     const report=feedState27.cloud?.log
     if(!hero||!report||pageChanged27()||feedState27.cloud.reading||feedState27.cloud.offline||
        feedState27.fault||feedState27.pending||feedState27.busy||feedState27.loading||
        !feedState27.web||!feedState27.online||feedState27.blocked||document.documentElement.dataset.iprEdition!=='valid'||
        !['error','review','published','unchanged'].includes(report.status)||report.day>today()||
        report.head!==Feed27.active()||!find('.iprVersion summary',hero))return
     const day=today()
     const heading=find(':scope > strong',hero)
     const message=find(':scope > p',hero)
     const meta=DayRates34.status98({date:day})
     if(!heading||!message)return
     if(meta.confirmed){
      change(heading,'Ставки проверены на '+dateLabel(day))
      change(message,'Сверены все разделы. Проверьте условия по вашему коду.')
     }else{
      change(heading,'Итог на '+dateLabel(day)+' закрыт')
      change(message,meta.cause+' '+meta.next)
     }
    }
    function dateMessages(){
     // Follow the calculator's verdict. Do not infer a rate or move the date field.
     for(const pane of document.querySelectorAll('[data-date-line34]:not([hidden])')){
      const label=find(':scope > span',pane)
      if(!label)continue
      const raw=label.textContent
      const msg=raw.replace(/ Курс ЦБ есть\.$/,'')
      const missing=/^Ставки на (\d{2}\.\d{2}\.\d{4}) не подтверждены\. Итог закрыт\.$/.exec(msg)
      const parent=pane.dataset.dateLine34==='quick'
      const d=parent?find('#q18_date')?.value:find('#date8')?.value
      const digest=missing?'Расчёт на '+missing[1]+' закрыт. Ставки не подтверждены.':msg
      change(label,digest)
      const choose=find('.chooseDay42',pane)
      if(choose&&missing&&d===today()&&official.date<d)change(choose,'Дата для архива')
      const archive=find('.past27',pane)
      if(archive&&archive.textContent==='Подтвердить дату'&&msg.includes('архив'))change(archive,'Подтвердить архив')
     }
     const card=find('#dayPane34 > .slim8')
     if(!card||find('.gate96',card))return
     const notes=Array.from(card.querySelectorAll(':scope > .hint8'))
     const reason=notes.find((v,i)=>i>0&&/(закрыт|подтвержд[её]нн|откройте сайт и проверьте)/i.test(v.textContent)&&!v.textContent.startsWith('Расчётная редакция'))
     const title=find(':scope > b',card)
     if(reason&&title){
      reason.classList.add('gate96')
      reason.dataset.signal96='closed'
      title.after(reason)
      if(find(':scope > .sums8',card)&&!card.textContent.includes('только для справки')){
       reason.append(node('span','','Курс ниже дан для справки. Не применяйте его со ставками за другой день.'))
      }
     }
    }
    function citationGroups(){
     for(const box of document.querySelectorAll('#fixedExplain27,#calcMore19 p')){
      if(box.dataset.notes96)continue
      const refs=[...box.children].filter(el=>el.matches('span[title="Сверьте открытый официальный документ"]')&&el.textContent.endsWith(' · источник не проверен'))
      if(refs.length<2||!refs.slice(1).every((el,i)=>el.previousElementSibling===refs[i]&&el.previousSibling?.textContent.trim()==='·'))continue
      const group=node('span','reference96')
      const caption=node('b','','Основания не проверены')
      group.append(caption,document.createTextNode('. Сверьте перед подачей ДТ.'))
      const fragment=document.createDocumentFragment()
      for(const ref of refs){
       const line=node('span','provision96',ref.textContent.slice(0,-' · источник не проверен'.length))
       fragment.append(line)
      }
      group.append(fragment)
      const range=document.createRange()
      range.setStartBefore(refs[0])
      range.setEndAfter(refs[refs.length-1])
      range.deleteContents()
      range.insertNode(group)
      if(group.nextSibling?.nodeType===3&&group.nextSibling.nodeValue.trim()==='·')group.nextSibling.nodeValue=' '
      box.dataset.notes96='1'
     }
    }
    function quickEvidence(quick){
     if(!quick)return
     if(find('.reason19',quick)){
      if(!DayRates34.block98(find('#q18_date')?.value))support(quick)
      return
     }
     citationGroups()
     const total=find('.bigNum19',quick)
     const date=find('#q18_date')?.value
     if(!total||!date||!date18(date))return
     let stamp=find('.read96',quick)
     if(!stamp){
      stamp=node('p','read96')
      total.after(stamp)
     }
     const used=quick.getAttribute('data-applied99')
     const meta=metadata({date},false,used===null?null:!!used)
     change(stamp,meta.label)
     const more=find('#calcMore19 > summary')
     if(more?.firstChild?.nodeType===3&&more.firstChild.nodeValue.trim()==='Подробнее о расчёте')more.firstChild.nodeValue='Почему такая сумма '
     datedDetails(more,meta)
     const caption=find('h2',quick)
     if(caption?.lastChild?.nodeType===3&&caption.lastChild.nodeValue.trim()==='Арифметика проверена')caption.lastChild.nodeValue='Формулы сверены'
    }
    function fullEvidence(){
     const panel=find('#stage8')
     if(!panel)return
     const jump=find('#peek8')
     if(jump&&!jump.hidden){
      // Keep the live label and amount as the accessible name, even on recalculation.
      jump.removeAttribute('aria-label')
      jump.setAttribute('aria-description','Перейти к разбору суммы')
     }
     const end=!!find('#steps8 [aria-current="step"][onclick="go8(3)"]')
     const overview=find('#inside8')
     if(overview)overview.classList.toggle('final96',end)
     if(!end)return
     const item=find(':scope > .pane8 > .slim8 > .sums8',panel)
     const hero=item&&find(':scope > .totalrow8',item)
     if(!hero)return
     const day=find('#date8')?.value
     if(!day||!date18(day))return
     let stamp=find(':scope > .read96',item)
     if(!stamp){
      stamp=node('p','read96')
      hero.classList.add('headline96')
      item.prepend(hero,stamp)
      const first=item.parentElement.querySelector(':scope > details > summary')
      if(first?.firstChild?.nodeType===3&&first.firstChild.nodeValue.trim()==='Из чего состоят платежи')first.firstChild.nodeValue='Почему такая сумма'
     }
     const meta=metadata({date:day},false,S?.date===day?Chain99.applied(S):null)
     change(stamp,meta.label)
     datedDetails(item.parentElement.querySelector(':scope > details > summary'),meta)
    }
    function itemHeading(){
     // Keep the entered description as-is. An automatic short label may only
     // contain the last branch in the nomenclature. Retain the full path.
     const card=find('#stage8 .ind8')
     const label=card&&find(':scope > strong',card)
     if(!label||find('.name96',card))return
     const match=/^(\d{10})\s*·/.exec(find('.hint8',card)?.textContent||'')
     const code=match?.[1]
     if(!code||!Object.hasOwn(tnvedLookup,code))return
     const raw=tnvedLookup[code]?.name
     if(typeof raw!=='string'||!raw.trim())return
     const caption=label.textContent.trim()
     if(raw.trim()===caption)return
     const family=raw.split(/[🠺→]/u).map(x=>x.trim()).filter(Boolean)
     if(family.length<2)return
     const automatic=caption===shortName8(code)
     const prefix=family[0].split(',')[0]
     if(automatic&&code.startsWith('8507')&&prefix==='Аккумуляторы электрические'&&!caption.startsWith(prefix)){
      label.before(node('strong','mainItem96',prefix))
      label.classList.add('kind96')
     }
     const exp=node('details','name96')
     const path=node('ol','')
     for(const title of family)path.append(node('li','',title))
     exp.append(node('summary','','Полное описание по ТН ВЭД'),path)
     card.append(exp)
    }
    function originNotice(){
     const radio=find('#stage8 #od19_unknown')
     if(!radio)return
     const box=find('#stage8 .pane8 .notice8.caution8 > div')
     if(!box)return
     if(box.textContent!=='Сверьте происхождение и документ. Итог закрыт.'&&(!box.dataset.origin96||box.textContent!==box.dataset.origin96))return
     const unknown=radio.checked
     const phrase=unknown?'Итог закрыт. Для расчёта пошлины уточните у поставщика, чем подтверждено происхождение товара.':
      'Итог закрыт. Пошлина зависит от происхождения товара. Проверьте документ и выберите ответ ниже.'
     if(box.dataset.origin96!==phrase)box.dataset.origin96=phrase
     change(box,phrase)
     box.parentElement.dataset.signal96='closed'
     box.setAttribute('role','status')
    }
    function compact(){
     const helper=find('#flow53:has(.costs58) .f-titleline p')
     if(helper?.textContent==='В рублях за всю партию. '+'Не добавляйте то, что уже вошло в инвойс.')change(helper,'Укажите в рублях расходы на всю партию сверх суммы инвойса.')
     const description=find('#drop53 > p')
     if(!description||description.dataset.formats96)return
     const line=description.firstChild
     if(!line||line.nodeType!==3||!line.nodeValue.includes(' · '))return
     const [xlsx,csv]=line.nodeValue.split(' · ')
     if(!xlsx||!csv)return
     const alt=node('span','altFormats96',csv)
     line.nodeValue=xlsx
     line.after(alt)
     description.dataset.formats96='1'
    }
    // Keep Tab inside a native modal in browsers that pass focus to the
    // browser chrome at either end. Do not override Arrow keys or Escape.
    function modalKeys(event){
     if(event.key!=='Tab'||event.altKey||event.metaKey||event.ctrlKey||event.defaultPrevented)return
     const now=document.activeElement,box=now?.closest('dialog:modal')
     if(!box||box===dialog||box===root)return
     const nodes=Array.from(box.querySelectorAll('input,select,textarea,button,a[href],summary,[tabindex],[contenteditable="true"]'))
      .filter(n=>n.tabIndex>=0&&!n.matches(':disabled,[type=hidden]')&&!n.closest('[inert],[hidden]')&&
        n.getClientRects().length&&getComputedStyle(n).visibility==='visible'&&
        (!n.checkVisibility||n.checkVisibility({visibilityProperty:true})))
     const stops=nodes.filter(n=>{
      if(n.type!=='radio'||!n.name)return true
      const group=nodes.filter(x=>x.type==='radio'&&x.name===n.name&&x.form===n.form)
      return n===(group.find(x=>x.checked)||group[0])
     })
     if(!stops.length){event.preventDefault();box.focus();return}
     const backwards=event.shiftKey
     const first=stops[0],last=stops[stops.length-1]
     const pos=stops.indexOf(now)
     // WebKit can skip links at the first Tab inside the exchange table.
     if(box.id==='modal8'&&find('#dayPane34',box)&&pos>=0){
      event.preventDefault()
      const dest=stops[(pos+(backwards?-1:1)+stops.length)%stops.length]
      dest.focus({preventScroll:true})
      dest.scrollIntoView({block:'center',inline:'nearest',behavior:'instant'})
      return
     }
     const before=backwards?Node.DOCUMENT_POSITION_PRECEDING:Node.DOCUMENT_POSITION_FOLLOWING
     if(now===box||now===(backwards?first:last)||!stops.some(n=>now.compareDocumentPosition(n)&before)){
      event.preventDefault()
      const target=backwards?last:first
      target.focus({preventScroll:true})
      target.scrollIntoView({block:'center',inline:'nearest',behavior:'instant'})
     }
    }
    document.addEventListener('keydown',modalKeys)
    function watch(){
     let queued=0
     const schedule=()=>{
      if(queued)return
      queued=requestAnimationFrame(()=>{
       queued=0
       const quick=find('#q18_result .summary19')
       const input=find('#start19 #q18_code')
       const title=input?.closest('label')?.querySelector(':scope > span:first-child')
       if(title&&!input.hasAttribute('aria-labelledby')){
        if(!title.id)title.id='what96'
        input.setAttribute('aria-labelledby',title.id)
       }
       quickEvidence(quick)
       fullEvidence()
       itemHeading()
       originNotice()
       compact()
       homeStatus()
       reportDates()
       compareLabels()
       dateMessages()
       if(find('#carD22[open]'))carLabels()
       basis98.show()
       if(root.isConnected&&root.open){
        if(root.classList.contains('bill58'))result()
        demoLabels()
       }
      })
     }
     const observer=new MutationObserver(records=>{
      for(const rec of records){
       const el=rec.target.nodeType===1?rec.target:rec.target.parentElement
       if(!el||el.closest('.support96,#evidence96,.cue96,.read96,.report96'))continue
       if(el.matches('body,#start19,#carD22,#fast18,#flow53,#stage58,#hub58,#paper58')||el.closest('.iprHintMobile,#carScroll22,#q18_result,#status58,#updateLine58,#basis26,#stage8,#peek8,#steps8,#inside8,#window58,#modal8,[data-date-line34]')){schedule();return}
      }
     })
     observer.observe(document.body,{childList:true,subtree:true,attributes:true,attributeFilter:['open','data-day36']})
     schedule()
    }
    if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',watch,{once:true})
    else watch()
    return {tools,openExample,present,context}
   })()
