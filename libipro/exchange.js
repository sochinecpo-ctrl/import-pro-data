   // A documented local table for back-office reconciliation. It is not a DT.
   const Exchange25=(()=>{
    const money=[
     ['cv','customsValue','Таможенная стоимость'],
     ['duty','importDuty','Ввозная пошлина'],['exc','excise','Акциз'],['vat','vat','Ввозной НДС'],
     ['fee','feeShare','Доля сбора'],['ad6','antiDumping','Антидемпинговая пошлина'],
     ['spec6','safeguard','Специальная пошлина'],['comp6','countervailing','Компенсационная пошлина'],
     ['fixed6','extraMeasure','Иной защитный платёж'],['tax','payments','Платежи по ДТ'],
     ['recycle','recycling','Утильсбор вне ДТ'],['cash','budget','Бюджет'],['net','cost','Себестоимость']
    ]
    const baseFields=[
     ['position','Позиция'],['sourceRow','Строка инвойса'],['sku','Артикул'],['name','Товар'],['brand','Марка'],
     ['model','Модель'],['commodityCode','Код ТН ВЭД'],['origin','Происхождение'],['quantity','Количество'],
     ['invoiceCurrency','Валюта инвойса']]
    const version='1'
    const usage='Предварительный расчёт. Не для подачи ДТ. Технологический сбор отдельно.'
    const no=()=>{throw Error('Не удалось сверить данные для обмена. Проверьте расчёт и повторите выгрузку.')}
    const field=v=>{
     const s=String(v??'')
     if(s.length>4000||/[\u0000-\u0008\u000b\u000c\u000e-\u001f\ud800-\udfff\ufffe\uffff\u007f-\u009f\u202a-\u202e\u2066-\u2069]/u.test(s))no()
     return s
    }
    function amount(v){
     const c=asCents20(v)
     if(c<0n)no()
     return String(c/100n)+'.'+String(c%100n).padStart(2,'0')
    }
    function plan(){
     const {a,q}=verifyResult58()
     if(!a.n||a.n>500||a.n!==a.lines.length||a.lines.length!==q.goods.length||a.needs.length||a.common.length||
       !Marks23.validDay(q.date)||!Marks23.validDay(official.date))no()
     const nums=Object.fromEntries(money.map(([k])=>[k,0n]))
     const rows=a.lines.map(({p,x,pos},i)=>{
      if(pos!==i+1||!x||p.code!==q.goods[i].code||!/^\d{10}$/.test(p.code)||!p.qty||!p.cur)no()
      const fields=[pos,p.row43||'',p.sku43,p.name,p.brand43,p.model43,p.code,p.origin,p.qty,p.cur].map(field)
      if(!fields[3]||!fields[7])no()
      const values=money.map(([k])=>{nums[k]+=asCents20(x[k]);return amount(x[k])})
      return {fields,values}
     })
     if(['cv','duty','vat','exc','fee','tax','recycle','cash','net'].some(k=>nums[k]!==asCents20(a.r[k]))||
      nums.ad6+nums.spec6+nums.comp6+nums.fixed6!==asCents20(a.r.guard))no()
     const attr={formatVersion:version,kind:'preliminary',example:own.demo||own.learn58?'true':'false',
       calculationDate:q.date,baseDate:official.date,edition:field(Feed27.active()),currency:'RUB',
       vatDeduction:field(q.deduct),lines:String(rows.length),technologyFeeIncluded:'false'}
     const stamp=paymentDates45(q,attr.example==='true')
     const notice=usage+' '+stamp.dates+'. '+stamp.text
     return {rows,attr,notice,totals:money.map(([k])=>String(nums[k]/100n)+'.'+String(nums[k]%100n).padStart(2,'0'))}
    }
    function xml(data){
     const d=document.implementation.createDocument(null,'ImportProCalculation')
     const root=d.documentElement
     for(const [k,v]of Object.entries(data.attr))root.setAttribute(k,v)
     const add=(parent,k,v)=>{
      const e=d.createElement(k)
      if(v!==undefined)e.textContent=v
      parent.appendChild(e)
      return e
     }
     add(root,'notice',data.notice)
     const table=add(root,'items')
     for(const row of data.rows){
      const item=add(table,'item')
      row.fields.forEach((v,i)=>add(item,baseFields[i][0],v))
      row.values.forEach((v,i)=>add(item,money[i][1],v))
     }
     const totals=add(root,'totals')
     data.totals.forEach((v,i)=>add(totals,money[i][1],v))
     const s='<?xml version="1.0" encoding="UTF-8"?>\n'+new XMLSerializer().serializeToString(d)+'\n'
     const check=new DOMParser().parseFromString(s,'application/xml')
     if(check.querySelector('parsererror')||check.documentElement.nodeName!=='ImportProCalculation'||
        check.querySelectorAll('items > item').length!==data.rows.length||
        money.some(([,k],i)=>check.querySelector('totals > '+k)?.textContent!==data.totals[i]))no()
     return s
    }
    function escapeCell(text){
     let s=field(text)
     // Keep executable-looking text as literal data even after Excel import.
     if(/^[\s\ufeff\u200b]*[+=@\-\uff1d\uff0b\uff0d\uff20]/u.test(s)||/^[\t\r\n]/.test(s))s="'"+s
     return '"'+s.replace(/"/g,'""')+'"'
    }
    function csv(data){
     const heading=baseFields.map(([,v])=>v).concat(money.map(([,,v])=>v+', ₽'),
      ['Дата расчёта','Дата базы','Редакция','Вычет НДС','Пример','Формат','Ограничения'])
     const {calculationDate,baseDate,edition,vatDeduction,example}=data.attr
     const tail=[calculationDate,baseDate,edition,vatDeduction,example==='true'?'Да':'Нет',version,data.notice]
     const lines=[heading,...data.rows.map(x=>x.fields.concat(x.values.map(v=>v.replace('.',',')),tail))]
     return '\uFEFF'+lines.map(r=>r.map(escapeCell).join(';')).join('\r\n')+'\r\n'
    }
    function save(kind){
     const data=plan()
     const x=kind==='xml25'
     const contents=x?xml(data):csv(data)
     if(!contents||contents.length>12000000)no()
     dl('Платежи по товарам '+data.attr.calculationDate+(x?'.xml':'.csv'),contents,
       x?'application/xml;charset=utf-8':'text/csv;charset=utf-8')
     log264('Подготовлен файл '+(x?'XML':'CSV')+'. Позиций · '+data.rows.length+'.')
     if($d('fileStatus'))$d('fileStatus').textContent=(x?'XML':'CSV')+' подготовлен. Строк · '+data.rows.length+'.'
    }
    function controls(){
     return '<details class="exchange25"><summary>CSV и XML для учётной системы</summary>'+
       tiny58('Все товары и платежи по видам. Сбор разбит по строкам. Это предварительные суммы в формате «Импорт PRO». Подать этот файл как ДТ нельзя.')+
       '<div class="row58">'+b58('csv25','Скачать CSV','secondary58')+b58('xml25','Скачать XML','secondary58')+'</div>'+
       tiny58('CSV в UTF-8, разделитель — точка с запятой. При импорте задайте текстовый тип для артикулов и кодов. XML сохраняет исходное написание.')+'</details>'
    }
    return {save,controls}
   })()
