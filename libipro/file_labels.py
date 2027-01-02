"""Reversible file-picker text. The trusted snapshots and their reader stay intact."""

DISPLAY = (
    ('\'<p class="docNote24">Для поиска за пределами недели подключите снимок реестра из комплекта программы. Он останется на устройстве и отключится при перезагрузке страницы.</p>\'+',
     '\'<p class="docNote24" data-local-hint>Для поиска за пределами недели выберите снимок из комплекта программы. Файл останется на устройстве.</p>\'+'),
    ('const current=rev=>ticket===rev&&el.isConnected&&dialog.open',
     "const hint=box.querySelector('[data-local-hint]'),emptyHint=hint.textContent\n     const current=rev=>ticket===rev&&el.isConnected&&dialog.open"),
    ("why.textContent=active?'Поиск по файлу на '+inFile(active.h)+' и изменениям за неделю. Номер остаётся в браузере. Учитывайте «№» и «N».':baseText",
     "hint.textContent=active?'После перезагрузки страницы файл нужно выбрать заново.':emptyHint\n      why.textContent=active?'Поиск по файлу на '+inFile(active.h)+' и изменениям за неделю. Номер остаётся в браузере. Учитывайте «№» и «N».':baseText"),
    ("actions.innerHTML=(active?note('В поиске '+nfmt(active.h.indexed)+' записей. '+(active.complete?'Все части сверены.':'При поиске сверяется нужная часть файла.')):'')+",
     "actions.innerHTML=(active?note('В файле '+nfmt(active.h.indexed)+' записей.'+(active.complete?(msg?'':' Все части сверены.'):' При поиске проверяется часть с нужным номером.')):'')+"),
    ("if(full)update('Полная проверка остановлена. При поиске сверяется нужная часть файла.')",
     "if(full)update('Полная проверка остановлена. При желании начните её заново.')"),
    ("update('Файл подключён. Введите номер и нажмите «Проверить».')",
     "update('Введите номер и нажмите «Проверить».')"),
    ("if(action==='dropLocal'){ticket++;active=null;update('Файл отключён. Поиск работает по изменениям за неделю.',false,'pickLocal');return}",
     "if(action==='dropLocal'){ticket++;active=null;update('Файл отключён.',false,'pickLocal');return}"),
    ("update('Содержимое всех 256 частей совпало с описанием файла. Статус документов проверяйте в реестре.',false,target())",
     "update('Целостность всех 256 частей подтверждена. Статус документа сверьте в реестре.',false,target())"),
)
