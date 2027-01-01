// Reconcile confirmed debits, never payment instructions, incoming credits or a register of obligations.
// Only explicit links to an invoice are eligible. No exchange conversion and no inferred date.
const finance127=(()=>{
 const {key,clean,decimal,integer,digits,get,put,row,source,day,roles,fail,dossier}=dossier127
 const ref=(doc,r,k)=>r.fields[k]?get(r,k):get(doc.base,k)
 const cash=s=>s===null?null:integer(s,2)
 const token=(contract,seller,invoice,currency)=>JSON.stringify([contract,seller,invoice,currency])
 function clientBank(buf,file){
  let text
  try{text=new TextDecoder('utf-8',{fatal:true}).decode(buf)}
  catch{text=new TextDecoder('windows-1251',{fatal:true}).decode(buf)}
  const parts=text.replace(/^\uFEFF/,'').trim().split(/\r?\n/)
  if(parts[0]!=='1CClientBankExchange')return null
  if(parts.length>60000||parts.at(-1)!=='КонецФайла'||/[\u0000\u202a-\u202e\ufffd]/.test(text))
   fail('Файл 1С не завершён или слишком велик. Выгрузите отдельный период.')
  const doc=dossier(file.name,'bank','txt',file.size)
  doc.bank=true
  // Only lines used in the review are retained. Never retain account numbers, names of individuals or descriptions.
  const view=Array(parts.length).fill(''),mapping={
   'Номер':'payment','ДатаСписано':'paymentDate','Дата':'day','Сумма':'amount','Валюта':'currency',
   'КодВалюты':'currency','НомерДоговора':'contract','НомерИнвойса':'invoice','Поставщик':'seller'
  }
  let section=null
  for(const [i,line] of parts.entries()){
   const left=line.indexOf('='),k=line.slice(0,left),v=line.slice(left+1)
   if(left!==-1&&k==='СекцияДокумент'){
    if(section)fail('В выписке пересекаются разделы документов.')
    section=row(source('Строка',i+1));continue
   }
   if(!section)continue
   if(line==='КонецДокумента'){
    if(get(section,'paymentDate')&&get(section,'amount')!==null)put(section,'debit',get(section,'amount'),section.fields.amount.src,true)
    doc.rows.push(section);section=null
   }else if(left>0&&Object.hasOwn(mapping,k)){
    put(section,mapping[k],v,source('Строка',i+1),true);view[i]=k+' = '+v
   }else if(k==='ДатаПоступило'&&v)section.incoming=true
  }
  if(section||!doc.rows.length||doc.rows.length>5000)fail('Проверьте окончание выписки. Нужны полные платёжные документы, до 5 000 операций.')
  doc.pages.push({plain:true,lines:view})
  doc.warnings.push('Формат 1С. Показаны только отобранные поля. Для сверки нужны дата списания, валюта, договор, поставщик и номер инвойса.')
  return doc
 }
 function run(files,when){
  if(!day(when))fail('Выберите дату контроля.')
  const accounts=new Map(),alerts=[],unassigned=[],entries=[],evidence=[]
  function note(doc,r,why,amount,cur){
   alerts.push({doc,r,why,amount:amount!=null?digits(amount):'',cur:cur||''})
  }
  for(const doc of files){
   if(doc.role!=='invoice')continue
   const local=new Map()
   for(const r of doc.rows){
    const name=ref(doc,r,'invoice'),currency=ref(doc,r,'currency'),seller=ref(doc,r,'seller'),contract=ref(doc,r,'contract')
    const k=token(contract,seller,name,currency),a=cash(get(r,'amount'))
    if(!local.has(k))local.set(k,{name,currency,seller,contract,rows:[],k,doc,due:null,day:null,paid:0n,links:[]})
    const invoice=local.get(k)
    const deadline=ref(doc,r,'due'),issue=ref(doc,r,'day')
    if(invoice.due&&deadline&&invoice.due!==deadline||invoice.day&&issue&&invoice.day!==issue)invoice.why='Разные даты в одном инвойсе.'
    if(issue)invoice.day=issue
    if(deadline)invoice.due=deadline
    if(r.fields.due?.v===null||r.fields.day?.v===null)invoice.why='Даты требуют уточнения.'
    invoice.rows.push({r,a,total:cash(get(r,'total'))})
   }
   for(const x of local.values()){
    const first=x.rows[0].r
    if(!x.name||!x.currency||!x.seller||!x.contract)x.why='Уточните инвойс, договор, поставщика и валюту. Сумма не распределена.'
    if(x.day&&x.day>when)x.why='Инвойс датирован позже дня проверки.'
    if(!x.day)x.why='Проверьте дату инвойса до сопоставления оплат.'
    const lines=x.rows.every(q=>q.a!==null)?x.rows.reduce((s,q)=>s+q.a,0n):null
    const totals=[...new Set(x.rows.map(q=>q.total).filter(t=>t!==null))]
    if(doc.base.fields.total&&local.size===1)totals.push(cash(get(doc.base,'total')))
    if(totals.includes(null)||new Set(totals).size>1||lines!==null&&totals.length&&totals[0]!==lines)
     x.why='Сумма строк расходится с заявленным итогом инвойса.'
    x.total=lines??totals[0]
    if(x.total==null||x.total<=0n||x.rows.some(z=>z.r.fields.amount&&z.a===null))x.why='Нужна однозначная положительная сумма с точностью до сотых.'
    if(accounts.has(x.k)){
     x.why='Дубликат инвойса в нескольких файлах. Суммы не объединены.'
     accounts.get(x.k).why=x.why
    }
    if(x.why)note(doc,first,x.why)
    if(!accounts.has(x.k))accounts.set(x.k,x)
   }
  }
  const candidates=[],seen=new Map()
  for(const doc of files){
   if(!['bank','payment','control'].includes(doc.role))continue
   for(const r of doc.rows){
    const read=k=>ref(doc,r,k)
    const invoice=read('invoice'),currency=read('currency'),seller=read('seller'),contract=read('contract')
    const num=read('payment'),date=read('paymentDate')
    const debit=cash(read('debit')),credit=cash(read('credit'))
    if(doc.role!=='bank'){
     evidence.push({doc,r,invoice,contract,num,amount:get(r,'debit')||get(r,'amount'),currency,
      why:doc.role==='payment'?'Поручение. Нужна сверка со списанием.':'Контрольный документ. В оплату не включён.'})
     continue
    }
    if(r.incoming||!date||date>when||!num||!currency||!seller||!contract||!debit||debit<=0n||
       r.fields.credit&&credit!==0n||r.fields.amount&&cash(get(r,'amount'))!==debit){
     note(doc,r,'Списание не учтено. Проверьте дату, вид операции, сумму, контрагента и реквизиты.',debit,currency)
     continue
    }
    const stamp=JSON.stringify([num,date,currency,seller,contract])
    seen.set(stamp,1+(seen.get(stamp)||0))
    candidates.push({doc,r,invoice,currency,seller,contract,num,date,debit,stamp,allocation:read('allocation')})
   }
  }
  for(const p of candidates){
   const {doc,r,debit,currency,seller,contract,invoice,allocation,num,date}=p
   const stop=why=>note(doc,r,why,debit,currency)
   if(seen.get(p.stamp)!==1){stop('Номер списания повторяется в том же контексте. Обе строки исключены.');continue}
   const targets=[],unique=new Set()
   if(allocation||r.fields.allocation){
    const bits=(allocation||'').split(/[;；]/u)
    for(const piece of bits){
     const pair=/^([^=;；]{1,90})=([\d .,\u00a0]+)$/.exec(piece.trim())
     if(!pair){targets.length=0;break}
     const name=key(pair[1]),amount=cash(decimal(pair[2],2))
     if(!name||unique.has(name)||amount===null||amount<=0n){targets.length=0;break}
     unique.add(name);targets.push([name,amount])
    }
    if(!targets.length||targets.reduce((s,[,t])=>s+t,0n)!==debit||invoice&&(targets.length>1||targets[0][0]!==invoice)){
     stop('Проверьте назначение платежа. Разбивка должна однозначно покрыть списание до сотых.');continue
    }
   }else if(invoice)targets.push([invoice,debit])
   else{
    unassigned.push({...p,why:'Нет номера инвойса. Уточните аванс или разбивку между счетами.'});continue
   }
   const invoices=targets.map(([name])=>accounts.get(token(contract,seller,name,currency)))
   if(invoices.some(x=>!x||x.why)){stop('Не найдена точная пара по инвойсу, договору, поставщику и валюте. Списание не распределено.');continue}
   for(const [i,x] of invoices.entries()){
    const amount=targets[i][1]
    x.paid+=amount;x.links.push({amount,num,date,r,doc})
    entries.push({amount:digits(amount),num,date,r,doc,invoice:x.name,currency,contract,
      advance:date<x.day})
   }
  }
  for(const item of evidence){
   const hits=candidates.filter(p=>p.num&&p.num===item.num&&p.currency===item.currency&&p.contract===item.contract&&p.seller===ref(item.doc,item.r,'seller'))
   if(hits.length===1&&cash(item.amount)===hits[0].debit)
    item.why='В выписке совпали реквизиты и сумма. Повторно не учтено.'
   else if(hits.length)item.why='Реквизиты есть, но сумму или повторы нужно сверить.'
  }
  const balances=[]
  for(const x of accounts.values()){
   if(x.why)continue
   const diff=x.total-x.paid
   balances.push({name:x.name,contract:x.contract,seller:x.seller,currency:x.currency,
    total:digits(x.total),paid:x.links.length?digits(x.paid):'',left:x.links.length?digits(diff):'',
    due:x.due,doc:x.doc,links:x.links,
    why:!x.links.length?'Списания не сопоставлены':diff===0n?'Суммы совпали':diff<0n?'Возможная переплата':
         x.due&&x.due<when?'Остаток после указанного срока':'Частичная оплата'})
  }
  return {balances,entries,alerts,unassigned,evidence}
 }
 return Object.freeze({run,clientBank})
})()
