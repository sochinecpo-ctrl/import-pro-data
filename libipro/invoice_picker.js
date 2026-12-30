   // Draft dates belong to the invoice. Never infer them from the document header.
   function chooseDay35(){
    if(stage!==1||!own||own.demo||own.learn58||loading||ask||warning||isRestoring58||!still58())return
    const original=own,from=own.q.date,id=stampid,edition=edition17,now=today()
    const available=()=>stage===1&&own===original&&stampid===id&&from===own.q.date&&
     edition17===edition&&today()===now&&!isRestoring58&&!loading&&!ask&&!warning&&still58()&&!Feed27.restriction272()
    const archive=official.date<now
    modal58('Дата регистрации ДТ',
     '<div class="invoiceDay35"><label for="chooseDay3558">Дата расчёта</label>'+
     DayRates34.control('<input type="date" id="chooseDay3558" value="'+from+'" min="2000-01-01" max="'+now+'" aria-describedby="dayInfo3558">')+
     '<div class="dayOptions35">'+(archive?b58('activeDay35','Архив · '+dateLabel(official.date),'text58'):'')+
     b58('presentDay35','Сегодня','text58')+'</div>'+
     '<div id="dayInfo3558" role="status" aria-atomic="true"></div>'+
     b58('applyDay35','Применить дату','primary58')+'</div>','chooseDay35')
    const field=$d('chooseDay35'),info=$d('dayInfo35')
    const ok=dialog.querySelector('[data-w58="applyDay35"]')
    const report=()=>{
     const d=field.value
     DayRates34.spell(field)
     ok.disabled=!field.validity.valid||!date18(d)||d>now
     const stop=ok.disabled?'Укажите дату с 01.01.2000 по '+dateLabel(now)+'.':DayRates34.reason(d)
     ok.textContent=stop?'Оставить в черновике':archive?'Выбрать архивную дату':'Применить дату'
     info.classList.toggle('hold35',!!stop)
     const extra=ok.disabled?'':DayRates34.phrase(d)+'. '
     info.textContent=extra+(stop?(stop+(ok.disabled?'':' Товары и расходы сохранятся.')):archive?
      'Расчёт по архиву на '+dateLabel(d)+'. Для сегодняшней поставки эта редакция не подходит.':
      'Ставки на '+dateLabel(d)+'. Сверьте условия и ограничения для каждого кода.')
    }
    field.addEventListener('input',report)
    field.addEventListener('change',report)
    const dateButton=(k,d)=>dialog.querySelector('[data-w58="'+k+'"]')?.addEventListener('click',e=>{
     e.stopPropagation();field.value=d;report();field.focus()
    })
    dateButton('activeDay35',official.date)
    dateButton('presentDay35',now)
    ok.addEventListener('click',e=>{
     e.stopPropagation()
     try{
      report()
      if(ok.disabled)return
      if(!available())return fail58('Данные изменились. Вернитесь к инвойсу и выберите дату ещё раз.')
      const d=field.value
      if(d===from){close58();return}
      const oldArchive=archive&&d===official.date
      const askAgain=editStack.length||rowUndo58.length
      if((oldArchive||askAgain)&&!confirm((oldArchive?'Перейти на архивную дату '+dateLabel(d)+'? Это не сегодня. ':'')+
        (askAgain?'Ответы по ставкам и история отмены правок будут сброшены. Товарные строки сохранятся.':'')))return
      if(!available()||d!==field.value)throw Error('Изменились исходные данные. Повторите выбор.')
      const rows=own.q.goods.map((p,i)=>{
       const line=copy(own.c.rows[i].p)
       for(const key of fields58)line[key]=p[key]
       return {p:line}
      })
      const q=prepared(rows,d),a=checked(q)
      if(q.goods.some(p=>Object.hasOwn(patch,p.code)))throw Error('Проверьте локальные ставки в полной поставке.')
      if(!available())throw Error('Изменились условия. Проверьте инвойс заново.')
      close58(false)
      own={...own,q,a,agreed:false,pageOk263:false,dateOk264:oldArchive?now:'',qtext:'',qtopic:'',single:0}
      active=null;candidate58=null;rowUndo58=[];editRef58=null;editStack=[];issueIndex=0;activeFilter58='';draftSig58='';draftMail58='';lastKept58=''
      log264('Дата ДТ изменена с '+dateLabel(from)+' на '+dateLabel(d)+'. Сверьте условия повторно.')
      paint(false)
      focus58(get('title'),'center')
     }catch(err){fail58(err?.message||'Не удалось проверить дату. Откройте инвойс заново.')}
    })
    report()
   }
