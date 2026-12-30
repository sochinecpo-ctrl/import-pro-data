"""Help the reader locate the evidence requested by a nomenclature note.

These summaries are tied to one exact document and code-to-note association.
They do not approve classification, change conditions or confirm user choices.
"""

_CORE = r"""
function evidenceNote63(code,notes,db){
 if(typeof code!=='string'||!/^[0-9]{10}$/.test(code)||!Array.isArray(notes)||notes.length!==1)return null
 const n=notes[0],ref=db?.documents?.tn,bound=db?.items?.[code]?.checks
 if(typeof n!=='string'||!ref||!Array.isArray(bound)||bound.length!==1||bound[0]!==n||
    ref.sha256!=='df3b7126d402622d1eb01fbd383cba9c78974d5e29f0ab1161964c5942b9df0b'||
    ref.url!=='https://eec.eaeunion.org/comission/department/catr/ett/ru.2022/%D0%9F%D1%80%D0%B8%D0%BC%D0%B5%D1%87%D0%B0%D0%BD%D0%B8%D1%8F%20%D0%BA%20%D0%A2%D0%9D%20%D0%92%D0%AD%D0%94_11.05.2025.pdf'||!/^([1-9]|1[0-4])$/.test(n))return null
 const labels=[
  "Сверьте технические параметры и условия работы с сертификатом заводских испытаний.",
  "Сверьте технические параметры и условия работы с паспортом машины или оборудования.",
  "Целевое назначение подтверждает уполномоченный орган в области транспорта.",
  "Целевое назначение подтверждает уполномоченный орган в сфере здравоохранения.",
  "Целевое назначение подтверждает уполномоченный орган в сфере промышленности.",
  "Назначение подтверждает орган надзора за ветеринарией, карантином и защитой растений.",
  "Проверьте экологический класс в одобрении типа ТС или сертификате соответствия.",
  "Для сырой нефти сверьте месторождение, характеристики и подтверждения ведомств.",
  "Для стабильного газового конденсата проверьте сырьё, свойства и подтверждения ведомств.",
  "Для нефти сверьте подтверждение добычи, свойства и выписку из госбаланса запасов.",
  "Сверьте технические параметры в акте заводских испытаний.",
  "Нужно подтверждение уполномоченного органа, что говядина высококачественная.",
  "Проверьте заключение (разрешительный документ) по праву ЕАЭС.",
  "Целевое назначение подтверждает уполномоченный орган в сфере обороны."
 ]
 const page=Number(n)<9?1:Number(n)<13?3:4
 return {n,page,label:'Сноска '+n+' к коду. '+labels[Number(n)-1],url:ref.url+'#page='+page}
}
function activeNote63(p,list){
 if(!p?.code||!list?.length||typeof Feed27==='undefined'||typeof Feed27.currentDB!=='function')return null
 return evidenceNote63(p.code,list,Feed27.currentDB())
}
function promptNote63(p){
 const h=activeNote63(p,titleNotes8(p))
 return h?h.label:'Сверьте сноски к коду и подтвердите характеристики товара.'
}
function quickNote63(z){
 if(!z.complete||!z.p||z.s?.date!==official.date||flag8(z.p,'tn')||stale27(true))return ''
 const h=activeNote63(z.p,titleNotes8(z.p))
 return h?'<div class="note63">'+link(h.url,'Сноска '+h.n+' к ТН ВЭД · стр. '+h.page)+'</div>':''
}
"""

CORE = (
    ("function titleNotes8(p){", _CORE + "function titleNotes8(p){"),
    ("'Подтвердите назначение лигатуры по сноске 5.':'Сверьте сноски к коду и подтвердите характеристики товара.'",
     "'Подтвердите назначение лигатуры по сноске 5.':promptNote63(p)"),
    ("flag8(p,'tn'),'Тексты сносок и ссылки на ЕЭК приведены выше.'",
     "flag8(p,'tn'),activeNote63(p,a)?.label||'Тексты сносок и ссылки на ЕЭК приведены выше.'"),
    ("""e8(msg)+'</p>'+(miss?btn19(e8(fieldPrompt19(miss))""",
     """e8(msg)+'</p>'+quickNote63(z)+(miss?btn19(e8(fieldPrompt19(miss))"""),
    ("return gap8(light19(u.state,u.msg),main,remaining.length?",
     "return gap8(light19(u.state,u.msg),u.stop?quickNote63(z):'',main,remaining.length?"),
)
DISPLAY = (
    ("""      '</div>'+(issues.length?note58(issues.map(ent).join('<br>'),'caution'):'')+
      '<div class="row58">'+action+b58('history27'""",
     """      '</div>'+(issues.length?note58(issues.map(ent).join('<br>')+(foot?'<br>'+link(foot.url,'Открыть сноску '+foot.n+' · с. '+foot.page):''),'caution'):'')+
      '<div class="row58">'+action+b58('history27'"""),
)
