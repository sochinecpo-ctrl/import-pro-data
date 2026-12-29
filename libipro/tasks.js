   // The same dictionary powers the task finder and the tool list.
   // Titles, order and action IDs are local constants. Queries are not persisted.
   const tasks32=(()=>{
    const groups=[
     ['Расчёт',['old','large','cars']],
     ['Проверка',['docHub24','marksSearch23','values','v271all']],
     ['Файлы',['paste','oldFiles']],
     ['Настройки',['settings','data']],
     ['Помощь',['video','game','help']]
    ]
    const aliases={
     gotoinvoice:'расчет считать поставка стоимость себестоимость загрузить новый таблица товар открыть приложить импорт файл xlsx xls csv tsv excel инвойс образец пример 100 шаблон скачать бланк вернуться к расчету',
     gotoproduct:'товар код кодировка тнвэд найти подбор подобрать определить поиск описание название номер наименование ставка пошлина классификационные решения фтс еэк каталог справочник',
     gotoissues:'пропуски нет итог ошибки исправить вопросы поставщику недостающие сведения',
     gotomine:'поставка сохраненные мои последние расчеты история недавние документы продолжить черновики вернуть восстановить открыть json сравнить расчеты',
     gotomore:'меню функции инструмент сервисы',
     old:'один единица товар ввоз без инвойса быстро быстрый калькулятор сколько платить посчитать таможенные платежи пошлина ндс цена стоимость',
     large:'заполнить расчет добавить строку позицию товар создать таблица ввод данные вручную ручной без файла условия инкотермс брокер эксперт расширенный',
     cars:'авто машина автомобиль транспорт птс рассчитать растаможка ввоз легковой утиль утильсбор утилизационный сбор',
     paste:'скопировал копировать буфер обмена вставить excel таблица ячейки строки ctrl v cmd',
     oldFiles:'загрузить открыть импорт форматы декларация поставка полная файл',
     docHub24:'проверить документы реестр еаэс еас сертификат декларация соответствие фгис росаккредитация фса разрешительные срок годность действие аккредитация орган сертификация узнать статус номер серийный приостановлен',
     marksSearch23:'бренд товарный знак товарные знаки марки логотипы троис реестр интеллектуальная собственность фтс россия рф правообладатель проверить обозначение',
     docList24:'список наблюдение напоминание мои сертификаты документы истечение сроки мои уведомления',
     values:'дт дтс1 дтс декларация товары таможенная стоимость сверка сравнить сверить контракт проверить xml',
     settings:'настройки изменить курс валют доллар евро юань цб usd cny eur дата декларации расходы доставка распределение вычет ндс технологический сбор техсбор параметры',
     data:'когда актуальность данные база проверить обновить версия ограничения откуда ставки дата официальный справочник журнал публикация источники автор',
     cloud272:'журнал проверка источники обновление расписание состояние ежедневно сбои github',
     v271all:'сверить все коды тнвэд ставки ставки пошлин таблица тариф етт еэк сравнить изменения проверить',
     compareCodes:'сравнить сравнение коды варианты страна ввоз происхождение выбор разница',
     tree:'группа раздел дерево тнвэд перечень номенклатура',
     photo:'распознать фото фотография товар этикетка изображение упаковка картинка камера',
     myStars:'избранное мои коды подписка изменения отслеживание наблюдение следить частые товары',
     myPresets:'сохраненные шаблоны поставщик мои макеты столбцы колонки сопоставление',
     myPrices:'свои минимальные цены ориентир история справочник стоимость контроль занижение мои',
     video:'видео демонстрация как посчитать посмотреть пример за минуту',
     game:'потренироваться обучение тренировка упражнения урок',
     help:'как пользоваться инструкция ошибки инвойс почему нет суммы с чего начать подсказки подсказка помощь руководство справка',
     exports:'скачать отправить выгрузить расчет результат экспорт pdf excel xlsx csv xml json отчет итог сводка',
     editCosts:'поменять изменить редактировать расходы доставка страхование распределить',
     checks:'что проверить документы поставка результат',

    }
    const strip=s=>s.normalize('NFKC').toLowerCase().replace(/ё/g,'е').replace(/[^a-zа-я0-9]+/g,' ').trim()
    const families=[
     [/^инвойс|^инвоис|^invoice$/,'инвойс'],[/^загруз|^прилож/,'загрузка'],[/^эксел|^эксэл|^excel$/,'excel'],[/^счит|^рассчит|^расч[ие]т|^посчит/,'расчет'],
     [/^провер|^свер/,'сверка'],[/^сравн/,'сравнить'],[/^тамож/,'таможня'],[/^измен|^поменя/,'изменения'],[/^стоим/,'стоимость'],
     [/^од(ного|ин|ном|на|ной|но|ну)$|^1$/,'один'],[/^вв(ез|оз)/,'ввоз'],[/^вывоз/,'вывоз'],[/^распредел/,'распределение'],
     [/^плат(еж|и)/,'платеж'],[/^пошлин/,'пошлина'],[/^произво[д]/,'производство'],[/^тариф/,'тариф'],[/^став(к|ок)/,'ставка'],
     [/^стран/,'страна'],[/^товарн/,'товарный'],[/^товар/,'товар'],[/^код(а|е|у|ов|ы|ом|ами)?$/,'код'],[/^цен(а|у|ы|ам|ой|е|ах)?$/,'цена'],
     [/^баз(а|ы|у|е|ой)?$/,'база'],[/^дат(а|ы|у|е|ой)?$/,'дата'],[/^быстр/,'быстро'],[/^подб(ир|ор)|^подобра/,'подбор'],
     [/^минимальн/,'минимум'],[/^постав(к|ок)/,'поставка'],[/^поставщи/,'поставщик'],[/^автомоб|^авто$/,'авто'],[/^машин/,'машина'],[/^растамож/,'растаможка'],
     [/^вво(д|жу)|^ввес|^внест/,'ввод'],[/^ручн|^вручн/,'вручную'],[/^добав/,'добавить'],[/^выгруз/,'выгрузка'],[/^откр/,'открыть'],
     [/^утил(ь|изац)/,'утиль'],[/^встав/,'вставить'],[/^копир|^скопир/,'копировать'],[/^срок/,'срок'],[/^действу|^действи/,'действие'],
     [/^сертификат/,'сертификат'],[/^реестр/,'реестр'],[/^декларац/,'декларация'],[/^соответст/,'соответствие'],[/^росаккр/,'росаккредитация'],
     [/^документ/,'документ'],[/^м(ой|о[яеи]|оих|оей|ои[мх])$/,'моё'],[/^отслеж/,'отслеживание'],[/^марк[ауие]|^марок$/,'марка'],[/^сбор/,'сбор'],
     [/^пользов/,'пользоваться'],[/^настро/,'настройки'],[/^сохран/,'сохранить'],[/^потренир|^тренир/,'тренировка'],[/^обнов/,'обновление'],
     [/^доллар/,'доллар'],[/^юан/,'юань'],[/^расход/,'расходы'],[/^техноло/,'технологический'],[/^шаблон/,'шаблон']
    ]
    const neutral=new Set(['и','у','по','в','во','к','о','с','со','за','из','для','на','за','ли','мне','я','хочу','как','где','нужно','можно','надо','подскажите','пожалуйста','посмотреть','найти','показать','поиск'])
    function terms(s){
     const line=(' '+strip(s)+' ').replaceAll(' тн вэд ',' тнвэд ').replaceAll(' дтс 1 ',' дтс1 ').replaceAll(' утиль сбор ',' утильсбор ')
     return [...new Set(line.trim().split(' ').filter(k=>k&&!neutral.has(k)).map(k=>{
      const f=families.find(([re])=>re.test(k))
      if(f)return f[1]
      return k.length<5?k:k.replace(/(иями|ием|ими|ами|иям|ации|ого|ой|ый|ые|ий|ие|ам|ом|ов|ах|ей|ая|ую|ая|ия|ию|ии|а|у|я|е|ы|и)$/,'')
     }))]
    }
    function catalogue(){
     const main=Object.entries(tabs58).filter(([k])=>k!=='issues'||hasQuestions()).map(([k,t])=>['goto'+k,tabIcon[k],t,
       {invoice:own?'Вернуться к инвойсу и суммам':'Инвойс, шаблон Excel и пример',product:'Найти товар по коду или названию',issues:'Что уточнить по каждой позиции',mine:'Сохранённые расчёты и черновики',more:'Все инструменты по задачам'}[k]])
     const copy={
       old:['Быстрый расчёт','Один товар без инвойса'],
       large:['Полная поставка','Ввод товаров вручную'],
       cars:['Автомобили и утильсбор','Расчёт по характеристикам машины'],
       paste:['Вставить таблицу','Строки из буфера обмена'],
       oldFiles:['Другие форматы','Список, декларация или полная поставка'],
       docHub24:['Документы и марки','Сертификаты и декларации ЕАЭС'],
       values:['Сверка ДТ и ДТС-1','Таможенная стоимость по товарам'],
       settings:['Курсы и параметры','Валюта, расходы, НДС и техсбор'],
       data:['О данных','База, источники и ограничения'],
       video:['Расчёт за минуту','Путь от файла до себестоимости'],
       game:['Потренироваться','Четыре задания с подсказками'],
       help:['Помощь','Первые шаги и частые вопросы']
     }
     const tasks=extras58.map(([key,pic,t,note])=>[key,pic,...(copy[key]||[t,note])])
     const rows=[...main,...tasks,
      ['marksSearch23','search','Товарные знаки','Проверить марку в ТРОИС'],
      ['v271all','compare','Сверить ставки','Коды ТН ВЭД и таблицы ЕЭК'],
      ['docList24','history','Мои документы','Сроки, статусы и напоминания'],
      ['compareCodes','compare','Сравнить коды или страны','Разница в платежах по ДТ'],
      ['photo','camera','По фото','Распознать текст с этикетки'],
      ['myStars','star','Мои коды','Частые товары и изменения'],
      ['tree','folder','Все группы','Дерево ТН ВЭД по разделам'],
      ['myPresets','settings','Шаблоны поставщиков','Сохранённые столбцы и условия'],
      ['myPrices','history','Минимальные цены','Свои ориентиры для сравнения']]
     if(feedState27.cloud.log)rows.push(['cloud272','history','Журнал проверок','Состояние источников и даты'])
     if(current==='invoice'&&stage===3&&own&&!ask&&!warning&&!loading){
      if(active?.a?.r&&still58())rows.push(['exports','download','Скачать расчёт','Excel, PDF и другие форматы'])
      rows.push(['editCosts','edit','Изменить расходы','Исправить доставку или страхование'])
     }
     return rows
    }
    const render=r=>actionCard(...r)
    function search(q){
     const raw=strip(q),tokens=terms(q),list=catalogue()
     if(!raw){
      const first=hasQuestions()?['gotoissues']:list.some(r=>r[0]==='exports')?['exports','editCosts']:[]
      return [...first,own?'gotoinvoice':'old','gotoproduct','docHub24','marksSearch23','settings','gotomore'].map(k=>list.find(a=>a[0]===k)).filter(Boolean)
     }
     const found=[]
     const digits=q.trim().replace(/^(?:код\s+)?(?:тн\s*вэд\s+)?/iu,'').replace(/[\s.]/g,'')
     if(/^\d{2,10}$/.test(digits)){
      found.push({score:1000,row:['lookup32','search','Найти «'+digits+'»','Открыть поиск по ТН ВЭД','data-digits="'+digits+'"']})
     }
     for(const row of list){
      const [k,pic,title,info]=row,titleNorm=strip(title)
      const heads=terms(title),labels=terms(aliases[k]||''),notes=terms(info)
      const scoreToken=t=>heads.includes(t)?9:labels.includes(t)?6:notes.includes(t)?4:
       t.length>=2&&(heads.some(w=>w.startsWith(t))||labels.some(w=>w.startsWith(t)))?3:0
      let score=titleNorm===raw?100:titleNorm.startsWith(raw)?25:0
      const points=tokens.map(scoreToken)
      if(!score&&(!tokens.length||points.some(n=>!n)))continue
      score+=points.reduce((a,b)=>a+b,0)
      if(k==='gotoproduct'&&tokens.includes('код'))score+=5
      if(k==='marksSearch23'&&tokens.includes('марка'))score+=10
      if(k==='values'&&tokens.includes('таможня')&&tokens.includes('стоимость'))score+=9
      if(k==='video'&&(/^(?:как |посмотр|покаж|науч|демон)/.test(raw)))score+=14
      if(k==='marksSearch23'&&tokens.includes('троис'))score+=18
      if(k==='docList24'&&tokens.includes('моё'))score+=9
      if(k==='myStars'&&tokens.includes('моё'))score+=9
      if(k==='v271all'&&(tokens.includes('сверка')||tokens.includes('все')))score+=4
      found.push({row,score})
     }
     return found.sort((a,b)=>b.score-a.score).map(item=>item.row)
    }
    const status=(n,q)=>!q.trim()?'':n?'Найдено действий — '+n:'Ничего не найдено. Попробуйте «код», «расходы» или «срок».'
    const panel=(rows,listId)=>'<p class="hint32" role="status" aria-atomic="true" id="'+listId+'Info"></p><div class="rows32" id="'+listId+'">'+rows.map(render).join('')+'</div>'
    function all(){
     const items=new Map(catalogue().map(r=>[r[0],r]))
     const groupsHtml=groups.map(([title,ids])=>'<section class="group32"><h2>'+title+'</h2><div class="rows32">'+ids.map(k=>render(items.get(k))).join('')+'</div></section>').join('')
     return title58('Инструменты')+'<div id="tools32"><div class="search32">'+field58('filterTools','Найти действие','','type="search" autocomplete="off" spellcheck="false" placeholder="Например, сертификат или курс" maxlength="80" aria-controls="toolHits32"')+'</div>'+
      panel([],'toolHits32')+'<div id="toolGroups32">'+groupsHtml+'</div></div>'
    }
    function open(){
     modal58('Поиск действий','<div class="find32">'+field58('cmd','Какую задачу открыть?','','type="search" autocomplete="off" placeholder="Например, сертификат или код" maxlength="80" aria-controls="actions58"')+
      '<p class="keys32">↑ ↓ выбрать · Enter открыть · Esc очистить или закрыть</p>'+panel(search(''),'actions58')+'</div>','cmd')
    }
    function alternate(){
     const items=catalogue()
     modal58('Расчёт без файла','<div class="rows32">'+['old','large','paste'].map(k=>render(items.find(r=>r[0]===k))).join('')+'</div>')
    }
    function filtered(field,box){
     const hidden=field.id==='filterTools58'&&!field.value.trim()
     const rows=hidden?[]:search(field.value)
     box.innerHTML=rows.map(render).join('')
     document.getElementById(box.id+'Info').textContent=status(rows.length,field.value)
     if(field.id==='filterTools58')document.getElementById('toolGroups32').hidden=!hidden
     if(field.id==='cmd58')dialog.scrollTop=0
    }
    function observe(parent,fieldId,listId){
     const here=()=>document.getElementById(fieldId)
     const results=()=>document.getElementById(listId)
     listen(parent,'input',e=>{if(e.target===here()&&results())filtered(e.target,results())})
     listen(parent,'keydown',e=>{
      const input=here(),box=results()
      if(!input||!box||e.isComposing||e.altKey||e.ctrlKey||e.metaKey||e.defaultPrevented)return
      if(e.target!==input&&!box.contains(e.target))return
      const list=[input,...box.querySelectorAll('button')]
      if(e.key==='Escape'&&input.value){
       e.preventDefault();e.stopPropagation();input.value='';filtered(input,box);focus58(input);return
      }
      if(e.key==='Enter'&&e.target===input){e.preventDefault();if(input.value.trim())list[1]?.click();return}
      if(['ArrowDown','ArrowUp'].includes(e.key)&&list.length>1){
       e.preventDefault()
       const n=list.indexOf(e.target)+(e.key==='ArrowDown'?1:-1)
       focus58(list[Math.max(0,Math.min(list.length-1,n))])
      }
     })
    }
    observe(dialog,'cmd58','actions58')
    observe(host,'filterTools58','toolHits32')
    return {all,open,alternate}
   })()
   function more58(){return tasks32.all()}
   function commands58(){tasks32.open()}
