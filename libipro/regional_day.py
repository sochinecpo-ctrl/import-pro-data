"""Archive-only regional examples. Never promote the 20 December guide to a live rate.

The checked guide and bank receipts belong together. Outside the one audited
tariff image, not even examples produce a total. Each report rechecks the
selection, the edition, the date and the selected option independently.
"""
EXAMPLE = r"""const sampleMarkets43=Object.freeze({
 BY:Object.freeze({USD:'3.0421',EUR:'3.2553',effective:'2026-12-20',name:'Нацбанк Беларуси',
  link:'https://api.nbrb.by/exrates/rates?ondate=2026-12-20&periodicity=0'}),
 KZ:Object.freeze({USD:'463.02',EUR:'496.17',effective:'2026-12-20',name:'Нацбанк Казахстана',
  link:'https://nationalbank.kz/rss/get_rates.cfm?fdate=20.12.2026'}),
 RU:Object.freeze({USD:'83.4458',EUR:'89.3788',effective:'2026-12-19',name:'Банк России',
  link:'https://www.cbr.ru/scripts/XML_daily.asp?date_req=20/12/2026'})
})
function sampleFx43(f,m){
 if(!f?.unit||!['USD','EUR'].includes(f.fx)||!Object.hasOwn(sampleMarkets43,m))return null
 const bank=sampleMarkets43[m],rate=bank[f.fx]
 if(m==='RU'&&(official.fx8?.[stamp]?.effective!==bank.effective||official.fx8[stamp][f.fx]!==Number(rate)))return null
 return {rate,link:bank.link,name:bank.name,
  label:'1 '+f.fx+' = '+rate.replace('.',',')+' '+units[m]+' · курс с '+dateLabel(bank.effective)}
}
function sampleBank43(f){
 const q=sampleFx43(f,st.market)
 return q?tip(ent(q.label)+' · '+srcLink(q.link,q.name)):tip('Курс на дату примера не подтверждён.')
}
function sampleId43(opt){
 if(!opt||!opt.f||opt.manual||!verified||integrity17!=='проверен'||!validBundle18()||
    stamp!=='2026-12-20'||D.stamp!==stamp||official.publication61?.guide!==stamp||
    official.publication61.source!=='4878865168c1cd4f8e00596e580eeebc87711584d39920fd3e72e8b9c7f5e854'||
    official.date!=='2026-12-21'||official.publication61.tariff!==official.date||
    edition17!=='523969ddecf241e92df525be1167ff8d2e6f8043233acd07e7cea8713ddff28d'||
    Editions27.current().id!==edition17||today()<official.date)return ''
 if(!valid(st.code)||st.cross!=='outside'||impRU()||tariffHold13(st.code,stamp)||
    (st.market==='BY'&&st.flow==='in'&&/^87/.test(st.code))||!Object.hasOwn(units,st.market)||
    !['in','out'].includes(st.flow)||limits(st.code).length||seasonInfo38(st.code)?.manual||
    needsBorder17({code:st.code})||opt.f.unit&&!sampleFx43(opt.f,st.market))return ''
 return JSON.stringify([today(),edition17,stamp,st.date,st.code,st.origin,st.market,st.flow,st.cross,
   st.calc.selected??null,opt.name,opt.raw,opt.ref,opt.f])
}
function sampleIsOpen43(opt){
 const key=sampleId43(opt)
 return !!key&&key===st.calc.example43
}
function samplePanel43(opt){
 if(!sampleId43(opt))return alertBox('Не все условия подтверждены. Сверьте документы и дату по источникам.','Сумма недоступна','warn')
 return '<div class="stack">'+tip('Доступен только учебный пример. Дата поставки и сам расчёт останутся без изменений.')+
   btn('example43','Открыть пример на '+OPENED,'line')+'</div>'
}
function sampleClose43(){
 if(!st.calc?.example43)return
 st.calc={selected:st.calc.selected}
 if(dlg.open&&st.tab==='region')nav('region',false)
}
document.addEventListener('ipro:edition',sampleClose43)
document.addEventListener('ipro:roll-day',sampleClose43)
function sampleValidate43(){
 if(st.calc?.example43&&!sampleIsOpen43(scenarioOption()))sampleClose43()
}
document.addEventListener('visibilitychange',sampleValidate43)
window.addEventListener('pageshow',sampleValidate43)
function formulaLines(f,curr,model){"""

DISPLAY = (
 ("function formulaLines(f,curr,model){",
  EXAMPLE),
 ("+n('fx','За 1 '+f.fx+', '+curr,'Курс для оформления')",
  "+sampleBank43(f)"),
 (" if(f.unit&&(!decimal(model.qt,['шт','пара'].includes(f.unit)?0:6)||!decimal(model.fx,8)))return need('Введите количество в указанной единице и таможенный курс за единицу валюты. Для штук и пар нужно целое число.')",
  " const currency43=sampleFx43(f,m)\n if(f.unit&&(!currency43||!decimal(model.qt,['шт','пара'].includes(f.unit)?0:6)))return need('Укажите количество в нужной единице. Штуки и пары вводите целыми числами.')"),
 (" const v=calcFormula(f,cv,decimal(model.qt,6),decimal(model.fx,8))",
  " const v=calcFormula(f,cv,decimal(model.qt,6),currency43?decimal(currency43.rate,8):null)"),
 ("<span>Сценарий · '+OPENED+'</span>",
  "<span>Учебный пример · '+OPENED+'</span>"),
 ("Сумма выбранных платежей. Пригодность ставки и разрешения проверяются отдельно.",
  "Это учебная сумма. Расчёт справочный, окончательное решение за декларантом."),
 ("btn('downloadRegion','Сценарий · DOC'",
  "btn('downloadRegion','Пример · DOC'"),
 (" const right=calcOff?inactive:'<div class=\"stack\">'+tip('Одна позиция, обычная декларация. Все суммы в '+cur+'. Автоматической конвертации нет.')",
  " const right=calcOff?inactive:!sampleIsOpen43(o)?samplePanel43(o):'<div class=\"stack\">'+\n  alertBox('Одна позиция в '+ent(cur)+'. Не используйте итог для оформления.','Учебный пример · '+OPENED,'warn')+\n  btn('endExample43','Закрыть пример','ghost')"),
 ("head('Сценарий в '+cur)",
  "head('Пример в '+cur)"),
 (" return st.date!==stamp?alertBox('В калькуляторе выбрана другая дата. Справочник описывает только '+OPENED+'. Для другой даты проверьте редакцию и переходные правила.','Разные даты','warn'):''",
  " const title=st.date!==stamp?'Справочник на '+OPENED:'Архив · '+OPENED\n return alertBox(st.date!==stamp?'В калькуляторе '+dateLabel(st.date)+'. Ставки и ограничения на эту дату здесь не подтверждены.':\n  'Сверьте национальные правила и документы отдельно.',title,'warn')"),
 ("  rows.push(['Вариант расчёта',n.name+' · '+n.text])",
  "  rows.unshift(['Учебный пример',OPENED+' · не для оформления поставки. Расчёт справочный, окончательное решение за декларантом.'])\n  rows.push(['Вариант расчёта',n.name+' · '+n.text])"),
 ("  if(n.f.unit)rows.push(['База количества',st.calc.qt+' '+n.f.unit],['Курс за 1 '+n.f.fx,st.calc.fx+' '+z.curr])",
  "  if(n.f.unit){\n   const bank=sampleFx43(n.f,st.market)\n   if(!bank)throw Error('Курс на дату примера не подтверждён.')\n   rows.push(['База количества',st.calc.qt+' '+n.f.unit],['Курс на '+OPENED,bank.label+' · '+bank.name])\n   refs.push([bank.name+' · '+OPENED,bank.link])\n  }"),
 ("(withMoney?'Сценарий ':'Справка ')",
  "(withMoney?'Учебный пример '+OPENED+' ':'Справка ')"),
 ("  case 'option':st.calc={selected:Number(v)};nav('region');showFocus('cx_cv');break",
  "  case 'option':st.calc={selected:Number(v)};nav('region');break\n  case 'example43':{\n   if(st.tab!=='region')break\n   const key=sampleId43(scenarioOption())\n   if(!key)throw Error('Откройте справочник заново и проверьте дату.')\n   st.calc={selected:st.calc.selected,example43:key}\n   nav('region',false);showFocus('cx_cv');break\n  }\n  case 'endExample43':sampleClose43();showFocus('market');break"),
 ("  const name=key.slice(3);st.calc[name]=v",
  "  const name=key.slice(3)\n  if(!['cv','qt','exc','other','accept','standard'].includes(name)||!sampleIsOpen43(scenarioOption())){\n   sampleClose43();return\n  }\n  st.calc[name]=v"),
 (" if(line43&&valid(line43.code)){",
  " if(st.date!==((line43?.date58||(quick?raw.date:S?.date))||''))forgetChecks()\n st.calc={}\n if(!quick||tab==='list')st.date=S?.date||''\n if(line43&&valid(line43.code)){"),
 ("   if(st.date!==raw.date){forgetChecks();st.date=raw.date||stamp}",
  "   if(st.date!==raw.date){forgetChecks();st.date=raw.date||''}"),
 ("head('Откуда и куда везёте?',OPENED)",
  "head('Откуда и куда везёте?')"),
 ("<h2 id=\"b31title\">Справочник</h2><span class=\"edition\">Импорт PRO 2.7.2-rc</span>",
  "<h2 id=\"b31title\">Справочник</h2><span class=\"edition\">Импорт PRO</span>"),
 ("<div class=\"foot\"><span>Срез на '+OPENED+' · справочная проверка</span>",
  "<div class=\"foot\"><span>Справочные данные на '+OPENED+'</span>"),
 ("<b>Импорт PRO <span>2.7.2-rc</span></b><span>Справочник · ",
  "<b>Импорт PRO</b><span>Справочник · "),
 (" if(st.date!==stamp)rows.push(['Другая дата','Дата в основном калькуляторе отличается от даты справки. Сверьте нужную редакцию.'])",
  " if(st.date!==stamp)rows.push(['Дата в калькуляторе',dateLabel(st.date)+' · справочник не подтверждает ставки на эту дату.'])"),
 (" if(!valid(c))return intro+tip('Выберите товар в разделе «Подбор кода». Направление сохранится.')",
  " if(!valid(c))return intro+tip('Нажмите «Найти товар». Направление сохранится.')"),
 ("'Сначала разберите ограничение вывоза. Сумма заблокирована.'",
  "'Сверьте ограничения для этого направления. Сумма заблокирована.'"),
 ("'В подключённой части справочника нет подтверждённой ставки. Не считайте её нулевой.'",
  "'Ставка по этому направлению не подтверждена. Проверьте источник.'"),
)

# Annex 1 and the two tax codes were checked separately on 30 December.
# Anchors refer to the public articles. No automatic extension to 2027.
DISPLAY += (
    ("function nationInfo(m,flow,c){",
     "// These references belong to the dated example only. Keep duty and VAT sources distinct.\nconst byCode48='https://etalonline.by/document/?regnum=Hk0900071'\nconst byOrder48='https://etalonline.by/document/?regnum=P30600443'\nfunction countryRefs48(m,flow){\n if(m==='BY'&&flow==='in')return [\n  ['Сбор · указ № 443, прил. 1',byOrder48],\n  ['Ставка НДС · ст. 122',byCode48+'#122'],\n  ['База НДС · ст. 138',byCode48+'#138']\n ]\n if(m==='KZ'&&['in','out'].includes(flow))return [\n  ['Сбор · ПП РК № 171',U['kzfee.html']],['МРП',U['kzmrp.html']],\n  ...(flow==='in'?[['База НДС · ст. 466',U['kztax.html']+'#z7846'],['Ставка НДС · ст. 503',U['kztax.html']+'#z8609']]:[['Приказ № 169-НҚ',U['kzexfull.html']]])\n ]\n return []\n}\nconst refsPanel48=(m,flow)=>'<div class=\"slinks nation48\">'+countryRefs48(m,flow).map(([label,url])=>srcLink(url,label)).join('')+\n (m==='KZ'&&flow==='in'?srcLink(U['rateskz.html'],'Перечень ЕЭК'):'')+'</div>'\nfunction nationInfo(m,flow,c){"),
    (" if(m==='KZ')return tip('Обычная декларация на товары — 6 МРП × 4 325 = 25 950 ₸. '+(flow==='in'?'Общая ставка НДС — 16%. Для пониженной ставки ВТО проверьте условия обращения товара в Казахстане и ограничения на дальнейший вывоз.':'Загружен раздел 1 приказа № 169-НҚ. Для нефти и нефтепродуктов нужен отдельный расчёт.'))+",
     " if(m==='KZ')return tip('В примере на '+OPENED+' сбор за обычную ДТ равен 6 МРП × 4 325 = 25 950 ₸. '+(flow==='in'?'НДС 16%. Сбор и защитные платежи включены в базу НДС. Для пониженной ставки ВТО проверьте условия обращения товара в Казахстане и ограничения на дальнейший вывоз.':'Загружен раздел 1 приказа № 169-НҚ. Для нефти и нефтепродуктов нужен отдельный расчёт.'))+"),
    (" '<div class=\"slinks\">'+srcLink(U['kzfee.html'],'ПП РК № 171')+srcLink(U['kzmrp.html'],'МРП')+(flow==='in'?srcLink(U['kztax.html'],'НК РК · ст. 466, 503')+srcLink(U['rateskz.html'],'Перечень ЕЭК'):srcLink(U['kzexfull.html'],'Приказ № 169-НҚ'))+'</div>'",
     " refsPanel48('KZ',flow)"),
    (" return flow==='in'?tip('Ориентир — общий НДС 20% и сбор по группе '+c.slice(0,2)+' в размере '+byFee(c)+' BYN. Действующую редакцию указа о сборах по официальному порталу подтвердить не удалось. Только справочный сценарий для одной обычной декларации, без льгот, транспортных средств и специальных процедур.')+",
     " return flow==='in'?tip('В примере на '+OPENED+' сбор за одну ДТ по группе '+c.slice(0,2)+' равен '+byFee(c)+' BYN. НДС 20% с суммы таможенной стоимости, пошлины и акциза. Без льгот, транспортных средств и специальных процедур. С 01.01.2027 проверьте изменения по указу № 222.')+"),
    (" '<div class=\"slinks\">'+srcLink(U.byvat,'МНС Беларуси')+srcLink(U['byvatnote.html'],'Ст. 138 · справочно')+srcLink(U.byfee,'Указ № 443 · справочно')+srcLink(U['by222.html'],'Изменения с 2027 г.')+'</div>':",
     " refsPanel48(m,flow):"),
    ("  if(st.market==='KZ')refs.push(['Сбор РК',U['kzfee.html']],['МРП',U['kzmrp.html']],['Налоги РК',U['kztax.html']])\n  if(st.market==='BY')refs.push(['Сбор · вторичный источник',U.byfee],['НДС · МНС',U.byvat],['НК · вторичный источник',U['byvatnote.html']])",
     "  if(st.market==='BY'||st.market==='KZ')refs.push(...countryRefs48(st.market,st.flow))"),
    ("btn('downloadRegion','XLS','ghost','xls')+'</div>'",
     "btn('downloadRegion','XLS','ghost','xls')+'</div><p class=\"hint\" id=\"b31download48\" role=\"status\" hidden></p>'"),
    (" say('Файл подготовлен. Проверьте загрузки браузера.')",
     " const notice48=$b('download48')\n if(notice48&&title.startsWith('Учебный пример ')&&['xlsx','xls','doc'].includes(fmt)){\n  notice48.textContent=fmt.toUpperCase()+' подготовлен. Если файла нет в загрузках, повторите через несколько секунд.'\n  notice48.hidden=false\n  notice48.scrollIntoView({block:'nearest',inline:'nearest',behavior:'instant'})\n }else say('Файл подготовлен. Проверьте загрузки браузера.')"),
)
