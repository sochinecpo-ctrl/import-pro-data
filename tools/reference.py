"""Pin supplementary reference data separately. Replace neither the rate engine nor its history."""
from libipro.core import *
from libipro.nsi import EXPECTED
import base64

PIN='ed153428768b6738db6a032bdd3eac03102650864bd6a1bb3d5bebe40bcb4a1a'

def resource(body,table):
    require(0<len(body)<14_000_000,'Размер архива НСИ')
    v=gzip.decompress(body)
    require(sha(v)==PIN,'Изменилось содержание НСИ. Сверьте справочники до сборки.')
    d=decode(v)
    require(d['version']==1 and len(d['proof'])==88 and len(d['aliases'])==178 and {k:len(x)for k,x in d['tables'].items()}==EXPECTED,'Неполный комплект классификаторов')
    require(d['days']==['2026-12-21','2026-12-27'] and d['days'][0]==table['asOf']and all(q[1]in table['items']for q in d['cases']),'Изменились условия сопоставления')
    return len(v)

def install(e):
    from tools.build import ui
    from libipro import seasons,commission
    seasons_data=seasons.index()
    # Do not let a split turn a harmless hyphen into an extra displayed apostrophe.
    # Choose the prior word boundary or a safe Unicode point. Keep the final cell guard.
    e.before_text('reference272-preserve-joined-text','   // Keep the delimiter at the start of the next string. No loss on join.',r"""
   const risky272=i=>/^[\s\u0000-\u0020\u00A0\u200B-\u200F\u2060-\u206F\uFEFF]*[=+@\-＝＋＠－]/u.test(s.slice(i))
   if(risky272(end)){
    let pos=end
    while(pos>650&&risky272(pos)){
     const cut=s.lastIndexOf(' ',pos-1)
     if(cut<650)break
     pos=cut
    }
    if(!risky272(pos))end=pos
    else{
     for(let cut=end-1;cut>=650;cut--){
      const unit=s[cut]
      if(/[\s\u0000-\u0020\u00A0\u200B-\u200F\u2060-\u206F\uFEFF=+@\-＝＋＠－\uDC00-\uDFFF]/u.test(unit))continue
      end=cut;break
     }
    }
   }
""")
    e.edit('reference272-quote-unsplittable',"""    rows.push([safeCell(key+' · '+(j+1)+'/'+parts.length),danger?"'"+s:s])""","""    const fragment=danger?JSON.stringify(s):s
    if(danger)chk(safeCell(fragment)===fragment&&JSON.parse(fragment)===s,'Проверьте содержимое длинной ячейки')
    rows.push([safeCell(key+' · '+(j+1)+'/'+parts.length+(danger?' · в кавычках JSON':'')),fragment])""")
    e.edit('calendar272-library','__CALENDAR272_TABLE__',text(seasons_data['files']))
    e.edit('calendar272-feed','__CALENDAR272_PIN__',seasons.PIN)
    e.before_text('calendar272-price-limit','function season9(c,s=S){',"""
const frozenQuotes272=(()=>{const q=__MONTHS__;for(const v of Object.values(q))Object.freeze(v);return Object.freeze(q)})()
function checkedQuote272(m,row){
 const prior=frozenQuotes272[m]
 return !!(prior&&row&&row.ok===true&&row.forMonth===prior.forMonth&&row.link===prior.link&&
  row.sha===prior.sha&&Number.isSafeInteger(row.usd)&&row.usd>0&&row.usd===prior.usd)
}
function priceBand272(cents,low,high){
 return Number.isSafeInteger(cents)&&cents>0&&(low==null||cents>=low)&&(high==null||cents<=high)
}
""".replace('__MONTHS__',text(seasons_data['months'])))
    e.after_text('calendar272-validation','function season9(c,s=S){',"""
 if(official.calendarTN9?.[c]&&(typeof s?.date!=='string'||!date18(s.date))){
  const v=official.calendarTN9[c]
  return {active:false,isSugar:v.length===5,available:false,correct:false,t:v[2],invalid:true}
 }
""")
    e.edit('calendar272-refuse','let available=!isSugar||row?.ok===true',
           'let available=!isSugar||checkedQuote272(date,row)')
    e.edit('calendar272-boundaries','available&&(!lo||row.usd>=lo)&&(!hi||row.usd<=hi)',
           'available&&priceBand272(row.usd,lo,hi)')
    e.after_text('calendar272-warning','function seasonWarning9(c,s=S){',
                 "\n if(season9(c,s)?.invalid)return 'Проверьте дату регистрации декларации. Такой календарной даты нет.'\n")
    e.edit('calendar272-safe-reader',"const price272=official.sugar9?.[d.asOf.slice(0,7)]",
           "const price272=frozenQuotes272[d.asOf.slice(0,7)]")
    e.edit('calendar272-evidence','__CALENDAR272_EVIDENCE__',digest({k:seasons_data[k] for k in ('codes','months')}))
    e.edit('web272-load',"""const meta=assetSpec58[name],raw=$('asset58_'+name)?.textContent?.trim()""","""const meta=assetSpec58[name],raw=await Feed27.webAsset272($('asset58_'+name)?.textContent?.trim(),meta.gzip)""")
    b=(ROOT/'data/nsi272.json.gz').read_bytes()
    n=resource(b,read(ROOT/'data/embedded.json.gz'))
    court=commission.load_index(read(ROOT/'data/embedded.json.gz'))
    e.edit('commission272-library','__ACT272_TABLE__',text(commission.library(court)))
    b2=base64.b64encode(compressed(raw(court))).decode('ascii')
    e.before_text('reference272-commission','\n</body></html>','<template id="actsData272">'+b2+'</template>\n')
    # Excluded from the standard edition until explicitly opened. SHA is over the uncompressed canonical data.
    e.before_text('reference272-blob','\n</body></html>','<template id="nsiData272">'+base64.b64encode(b).decode('ascii')+'</template>\n')
    e.before_text('reference272-css','\n</body></html>','<style>'+ui('compare-season.css')+'\n'+ui('atlas.css')+'\n'+ui('commission.css')+'\n'+ui('coverage.css')+'\n'+ui('formula-view.css')+'</style>\n')
    e.before_text('reference272-ui','    function controls(s,r){',ui('compare-season.js')+'\n'+ui('atlas.js').replace('__COMMISSION_JS__',ui('commission.js')).replace('__COVERAGE_JS__',ui('coverage.js').replace('__COVERAGE_DIFF__',ui('coverage-diff.js')))+'\n'+ui('formula-control.js')+'\n'+ui('formula-view.js')+'\n')
    e.before_text('reference272-read',' async function witness271(z){',"""
 let index272,collection272
 async function readCommission272(){
  const b=document.getElementById('actsData272')
  must(b&&b instanceof HTMLTemplateElement&&b.content.textContent.length===__B64ACT__,'Отсутствует перечень Комиссии.')
  const buf=await inflate(un64(b.content.textContent),__RAWSIZE__)
  must(await hash(buf)==='__ACTPIN__','Ошибка контрольной суммы перечня Комиссии.')
  const v=parse(buf)
  must(v.version===1&&v.tariffAt===embedded.asOf&&v.n===__MAINS__&&v.list.length===__CARDS__,'Перечень Комиссии требует сверки.')
  return v
 }
 function commission272(){
  if(!collection272)collection272=readCommission272().catch(e=>{collection272=null;throw e})
  return collection272
 }
 async function fetchReference272(){
  const b=document.getElementById('nsiData272')
  must(b&&b instanceof HTMLTemplateElement,'Нет локального сборника НСИ.')
  const source=await webAsset272(b.content.textContent,__GZSIZE__)
  must(source.length===__B64__,'Нет локального сборника НСИ.')
  const raw=await inflate(un64(source),__LENGTH__)
  must(await hash(raw)==='__PIN__','Контрольная сумма справочника не совпала.')
  const body=parse(raw)
  must(body.version===1&&body.days.length===2&&body.days[0]===embedded.asOf&&body.cases.length===19983&&body.aliases.length===178)
  return body
 }
 function publicReference272(){
  const fresh=cloud272.latest('practice')
  if(fresh&&fresh.days[1]>='__ANCHORLATEST__')return Promise.resolve(fresh)
  return anchorReference272()
 }
 function anchorReference272(){
  if(!index272)index272=fetchReference272().catch(e=>{index272=null;throw e})
  return index272
 }
""".replace('__ANCHORLATEST__',read(ROOT/'data/nsi272.json.gz')['days'][1]).replace('__ACTPIN__',commission.PIN).replace('__B64ACT__',str(len(b2))).replace('__RAWSIZE__',str(len(raw(court)))).replace('__MAINS__',str(court['n'])).replace('__CARDS__',str(len(court['list']))).replace('__PIN__',PIN).replace('__LENGTH__',str(n)).replace('__GZSIZE__',str(len(b))).replace('__B64__',str(len(base64.b64encode(b)))))
    e.edit('reference272-read-only','currentDB,initial:()=>embedded,witness:', 'currentDB,reference:publicReference272,commission:commission272,initial:()=>embedded,witness:')
