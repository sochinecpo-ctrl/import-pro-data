"""Issue the same dates and scope in the invoice, the lot and the expert reports."""
STAMP = r"""function bankDate45(s,k,format){
 const day=s?.date,cb=s?.rates?.[k]?.cb
 if(!['USD','EUR','CNY'].includes(k)||!Number.isFinite(cb)||cb<=0||
    typeof day!=='string'||!date18(day)||day!==official.date||day>today()||(s.rateDate&&s.rateDate!==day))return ''
 const row=DayRates34.bank(day)
 if(!row||row.date!==day||row[k]!==cb||typeof row.effective!=='string'||!date18(row.effective)||row.effective>day||
    DayRates34.guard(s))return ''
 return format?format(row.effective):row.effective
}
function paymentDates45(s,example=false){
 const day=s?.date,now=today()
 const valid=typeof day==='string'&&date18(day)&&day===official.date&&day<=now
 const eff=valid?DayRates34.bank(day)?.effective:''
 const known=typeof eff==='string'&&date18(eff)&&eff<=day
 const disclaimer='Расчёт справочный, окончательное решение за декларантом.'
 const archive=valid&&day<now
 const context=example?(archive?'Учебный пример по архивной базе. ':'Учебный пример. '):(archive?'Архивный расчёт. ':'')
 if(!valid||!known||DayRates34.guard(s))throw Error('Обновите ставки и курс ЦБ на дату ДТ. Выгрузка итогов недоступна.')
 const rate='Курс ЦБ с '+fmtDate8(eff)
 const dates='Дата ДТ '+fmtDate8(day)+' · База '+fmtDate8(official.date)+' · '+rate
 return {dates,rate,disclaimer,text:context+disclaimer,full:context+disclaimer+' '+dates+'.'}
}
"""
CORE = (
 ("'Платёж','Дата ЦБ'],Object.entries(S.rates).map(([k,v])=>[k,v.cb,v.buy,v.pay,S.rateDate||'Вручную'])",
  "'Платёж','Дата ДТ','Курс ЦБ с'],Object.entries(S.rates).map(([k,v])=>[k,v.cb,v.buy,v.pay,S.date||'',bankDate45(S,k)])"),
 ("function preparePrint29(){", STAMP+"function preparePrint29(){"),
 ("<b>Импорт PRO <span>2.7.2-rc</span></b><span>'+text(t)", "<b>Импорт PRO</b><span>'+text(t)"),
 ("const stamp='Регистрация ДТ '+fmtDate8(S.date)+'  ·  Справочник '+fmtDate8(official.date)+'  ·  Позиций '+r.rows.length",
  "const stamp=paymentDates45(S).dates+'  ·  Позиций '+r.rows.length"),
 ("""out+='<p class="pNote29">Это предварительный расчёт. '+text(datum('Внешняя сверка'))""",
  """out+='<p class="pNote29">'+text(paymentDates45(S).text)+' '+text(datum('Внешняя сверка'))"""),
 ("a[0][2].push(...ledgerData20(r,S),['Справочник SHA-256',edition17]",
  "a[0][2].push(...ledgerData20(r,S,false,true),['Справочник SHA-256',edition17]"),
 ("function ledgerData20(r,s,quick=false){","function ledgerData20(r,s,quick=false,report=false){"),
 ("['Документы и право', 'Требуется проверка специалистом. Сверьте описание товара, происхождение, изготовителя, льготы и меры на дату ДТ.']",
  """['Документы и право', (report?paymentDates45(s).full+' ':'')+'Сверьте описание товара, происхождение, изготовителя, льготы и меры на дату ДТ.']"""),
 ("const rows=ledgerData20(r,s,quick)", "const rows=ledgerData20(r,s,quick,print)"),
 ("const note='Версия 2.7.2-rc · база '+fmtDate8(official.date)",
  "const note='База '+fmtDate8(official.date)"),
)
DISPLAY = (
 ("'Как выбран курс оплаты','Использование'],","'Как выбран курс оплаты','Использование','Курс ЦБ с'],"),
 ("trade&&freight?'Товары и доставка':trade?'Товары':freight?'Доставка':'Справочно']",
  "trade&&freight?'Товары и доставка':trade?'Товары':freight?'Доставка':'Справочно',bankDate45(S,k,dateLabel)]"),
 ("['Курсы',rates,[13,19,21,21,18,24,24,34,24]]","['Курсы',rates,[13,19,21,21,18,24,24,34,24,18]]"),
 ("<b>Импорт PRO <span>2.7.2-rc</span></b><span>'+dateLabel(S.date)",
  "<b>Импорт PRO</b><span>'+dateLabel(S.date)"),
 ("['Дата',dateLabel(S.date),'Ввоз в Россию. Одна декларация.']",
  "['Дата',dateLabel(S.date),r?paymentDates45(S).full+' Одна декларация.':'Уточните данные. Суммы не рассчитаны.']"),
 ("'<p>Предварительный расчёт. Сверьте сведения о товаре, расходах и право на ставку. Ниже вся партия без фильтра.</p>'",
  """'<p>'+ent(paymentDates45(S).full)+' Сверьте товар, расходы и право на ставку. Ниже вся партия.</p>'"""),
 ("""const title='<div class="pBrand29"><b>'+appName58+'</b><span>База '""",
  """const title='<div class="pBrand29"><b>Импорт PRO</b><span>База '"""),
 ("Технологический сбор проверяется отдельно. Арифметическая сверка не подтверждает право на ставку.</p>",
  """Технологический сбор отдельно. '+ent(paymentDates45(q,own.demo||own.learn58).text)+' Право на ставку требует проверки.</p>"""),
 ("    const fonts=await loadPrint58()", "    const stamp45=paymentDates45(q,demo)\n    const fonts=await loadPrint58()"),
 ("     put('2.7.2-rc   /   База '+dateLabel(official.date)+' · '+Feed27.version()+'   /   '+fxDay61(q.date)+'   /   Ввоз в РФ',L,810,8.8,false,gray)\n     put('Лист '+num,R,810,9,true,teal,true)",
  """     put(stamp45.dates+' · Ввоз в РФ',L,805,8.8,false,gray,false,R-L-64)
     put('Лист '+num,R,805,9,true,teal,true)
     put(stamp45.text,L,819,8.8,false,gray,false,R-L-74)
     put(Feed27.version(),R,819,8.5,false,gray,true,68)"""),
 ("Арифметика сверена. Проверьте происхождение, классификацию, подтверждающие документы и исключения.",
  "Формулы сверены. Проверьте код, происхождение, документы и право на льготы."),
 ("     bar(x,121,width,64,i===2?tint:light)\n     put(k,x+10,143,9.5,true,i===2?teal:gray)\n     money58(v,x+width-10,169,width-20,14.5,true,i===2?teal:ink)",
  """     const budget=i===1
     bar(x,121,width,64,budget?tint:light)
     put(k,x+10,143,9.5,true,budget?teal:gray)
     money58(v,x+width-10,169,width-20,14.5,true,budget?teal:ink)"""),
 ("['Платежи',360],['Стоимость',458],['За единицу',R-4]",
  "['Платежи',360],['Себестоимость',458],['За единицу',R-4]"),
 ("«Стоимость» означает себестоимость позиции в выбранном сценарии. Номер соответствует порядку в инвойсе.",
  "За единицу указана себестоимость. Номер соответствует порядку в инвойсе."),
)
