 // Only for the specific set of 85 codes checked against the original edition.
 // The 1511 entries on page 2 locate an insertion; they do not receive it.
 for(const [page,name,codes]of late.pages)dossierRefs.push(['1807',page,codes.join(' '),name])
 function originNote(r){
  const c=r.code
  const extra=c==='0307609000'?'Для племенных улиток проверьте вид и разрешение Минсельхоза по сноске 6 на странице 13.':
   c==='0306369000'||c==='0307119000'?'В описании есть исключение для молоди. Сверьте вид и назначение.':
   c.startsWith('180632')?'Для Литвы, Латвии и Эстонии предусмотрена отдельная строка.':
   c.startsWith('2201')?'Проверьте исключения для Венгрии и Словакии.':
   c.startsWith('0603')||c.startsWith('0901')?'Смотрите пункты 1 и 3 вместе. Для разных товаров условия различаются.':
   'Сопоставьте описание и исключения с документами на товар.'
  return 'С 02.01.2027 пошлина может зависеть от страны происхождения. '+extra
 }
