   // Only typed event names, dates, source identities and positions are
   // persisted here. The original invoice and local brief have separate paths.
   const journal99=(()=>{
    const api=Contract98
    const selectedInvoice=()=>!!(own&&!warning&&!loading&&!ask&&selected()?.q)
    function issues(){
     const {q,a}=selected()
     return !a?.r&&DayRates34.status98(q).confirmed?['input']:[]
    }
    const push=(name,line=null,painting=false)=>{
     if(!selectedInvoice())return
     return Chain99.audit(own,selected().q,name,line,painting,issues())
    }
    function action(text){
     if(!selectedInvoice())return
     if(text.startsWith('Проверены суммы.')||text.startsWith('Инвойс загружен.'))return
     const k=text.startsWith('Изменено поле')?'input':text.startsWith('Возврат предыдущей')?'rollback':
      text.startsWith('Дата ДТ изменена')?'editDay':text.startsWith('Подготовлен Excel')?'excel':
      text.startsWith('Подготовлена копия')?'copy':text.startsWith('Подготовлен файл')?'payment':'action'
     push(k)
    }
    function command(k,b){
     if(!selectedInvoice()||!Object.hasOwn(api.commands,k))return
     const pos=Number(b?.dataset.n)
     const line=Number.isInteger(pos)&&pos>0?Chain99.indexes(selected().q)[pos-1]||null:null
     push(api.commands[k],line)
     if(!isRestoring58)autosave58(true)
    }
    function page(){
     if(!selectedInvoice())return
     const {q}=selected()
     if(!Chain99.trace(own).length)push('opened')
     push(stage===3?'result':stage===2?'costs':'review',null,true)
    }
    function attach(){
     if(!selectedInvoice())return
     const panel=root.querySelector(stage===3?'#audit264>div':'.decision98 .history98,.fileDates96,#dates61')
     if(panel&&!panel.querySelector('[data-w58="origins99"]')){
      const button=document.createElement('button')
      button.type='button'
      button.className='bt58 text58 inspect99'
      button.dataset.w58='origins99'
      button.textContent='Основания и история'
      panel.append(button)
     }
    }
    const record=(key,value)=>'<div class="pair99"><dt>'+ent(key)+'</dt><dd>'+ent(value)+'</dd></div>'
    function story(x){
     const fmt=new Intl.DateTimeFormat('ru-RU',{timeZone:'Europe/Moscow',day:'2-digit',month:'2-digit',year:'numeric',hour:'2-digit',minute:'2-digit'})
     const lines=x.events.slice().reverse().map(e=>{
      const what=api.events[e.name]||'Проверка'
      const at=fmt.format(new Date(e.at))
      const r=e.lineId?' · строка '+e.lineId.split('-').at(-1):''
      const block=e.blockerId?api.reason(e.blockerId,e.day).cause:''
      return '<li><time>'+ent(at)+'</time><b>'+ent(what+r)+'</b>'+
       (e.day?'<span>Дата ДТ '+ent(dateLabel(e.day))+'</span>':'')+(block?'<span>'+ent(block)+'</span>':'')+'</li>'
     })
     return '<details class="chronicle99"><summary>Действия с поставкой · '+x.count+
      '</summary><p>Московское время. '+(x.count>lines.length?'Показаны последние '+lines.length+' действий. ':'')+
      'Записи из копии сохраняют историю. Допуск к расчёту проверяется заново.</p><ol>'+lines.join('')+'</ol></details>'
    }
    function basis(x,proof){
     const c=x.context
     const label=d=>api.iso(d)?dateLabel(d):'Нет подтверждения'
     const details=record('Дата ДТ',label(c.day))+record('Версия базы',label(c.base))+
      record('Проверка источников',c.confirmed?label(c.checked):c.checked?
       'Попытка '+label(c.checked)+'. Не даёт допуска к расчёту.':'Нет подтверждения для расчёта')
     const fx=proof?.amounts?(proof.rates.length?proof.rates.map(b=>record('Курс ЦБ · 1 '+b.currency,DayRates34.roubles(b.value))+(b.payment&&b.payment!==b.value?record('Оплата · 1 '+b.currency,DayRates34.roubles(b.payment)):'')).join('')+
       record('Курс ЦБ действует с',label(c.bankDay)):record('Пересчёт в рубли','Для суммы не нужен')):''
     const why=c.confirmed?'':'<div class="reason99"><strong>Итог закрыт</strong><p>'+ent(c.cause+' '+c.next)+'</p>'+
       link(c.href,c.blockers[0].label)+'</div>'
     const list=x.graph.nodes.filter(n=>n.kind==='document').length-1
     const evidence=list>0?record('Источники по кодам',String(list)):''
     return why+'<dl>'+details+fx+record('Строк в инвойсе',String(x.lines.length))+evidence+'</dl>'
    }
    function amounts(proof){
     if(!proof?.amounts)return ''
     const list=Object.values(proof.amounts).filter(a=>!['sale','gross','profit','delta'].includes(a.key)&&!(a.key==='customPre'&&a.value===proof.amounts.pre?.value))
     return '<section><h3>Состав расчёта</h3>'+list.map(x=>{
       const rates=x.currencies.length?'В расчёте учтены '+x.currencies.join(', ')+'. Курс ЦБ действует с '+dateLabel(x.bankDay)+'.':''
       const links=[]
       if(x.sourceId!=='shipment')links.push(link(x.href,api.labels[x.sourceId]||'Проверить источники'))
       if(x.currencies.length&&x.sourceId!=='fx')links.push(link(api.url('fx',x.day),'Курс Банка России'))
       const cited=links.join(' ')
       return '<details class="reasonLine99"><summary><span>'+ent(x.label)+'</span><b>'+ent(F(x.value))+
        '</b></summary><p>'+ent(x.formula)+'</p>'+(rates?'<p>'+ent(rates)+'</p>':'')+cited+'</details>'
      }).join('')+'<p>Проверьте ставку и основание для каждой позиции в списке товаров.</p></section>'
    }
    function open(){
     if(!selectedInvoice())return
     push('evidence')
     const {q,a}=selected()
     const money=stage===3&&a.r&&still58()?Chain99.requireProof(q,a.r):null
     const base=Chain99.status(q,issues())
     const context=money?.context||(base.confirmed?Chain99.status(q,['pending']):base)
     const object=Chain99.describe(own,q,context)
     const content='<section id="source99">'+basis(object,money)+amounts(money)+story(object)+'</section>'
     modal58('Основания и история',content)
     autosave58(true)
    }
    return Object.freeze({attach,command,action,page,open,push})
   })()
