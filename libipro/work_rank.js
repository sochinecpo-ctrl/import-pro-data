// Pure deterministic retrieval in the dated NSI slice. There is no training, statistical model or automatic assignment.
function index127(){
 const normal=s=>String(s).normalize('NFKC').toLowerCase().replaceAll('ё','е').replace(/[^\p{L}\p{N}]+/gu,' ').trim().slice(0,2200)
 const black=new Set(['для','или','при','что','как','без','вид','его','товар','собой','который','имеет','состоит','представляет','предназначен','для','также','комплект','виде','другие','предназначена'])
 const terms=s=>new Set(s.split(' ').filter(x=>x.length>=3&&!black.has(x)))
 function triples(s){
  const a=new Set()
  for(let i=0;i+2<s.length;i++)a.add(s.charCodeAt(i)*4294967296+s.charCodeAt(i+1)*65536+s.charCodeAt(i+2))
  return a
 }
 function items(db,when){
  if(!when||!db?.editions[when]?.records)throw new RangeError('Нет проверенного среза практики за выбранную дату.')
  const rows=db.editions[when].records.map(i=>{
   const [token,code,,country,t,start,end]=db.cases[i]
   const description=db.texts[t][0]
   return {i,code,country,start,end,t,token,description,brief:normal(description)}
  })
  return rows
 }
 function search(rows,query,limit=9,method='combined'){
  const q=normal(query),target=triples(q),words=terms(q)
  if(q.length<3)return []
  const out=[]
  const code=/^\d{4,10}$/.test(q)
  for(const v of rows){
   if(code){
    if(v.code.startsWith(q))out.push({item:v,score:1,exact:true})
    continue
   }
   const x=v.brief
   if(!x.length)continue
   let same=0,word=0,wn=0,ratio=0
   if(method!=='words'){
    const seen=new Set()
    for(let i=0;i+2<x.length;i++){
     const k=x.charCodeAt(i)*4294967296+x.charCodeAt(i+1)*65536+x.charCodeAt(i+2)
     if(target.has(k)&&!seen.has(k)){seen.add(k);same++}
    }
    if(same<Math.min(target.size,Math.max(1,Math.ceil(target.size*.16)))&&method==='parts')continue
    if(same)ratio=same/Math.sqrt(Math.max(1,target.size)*Math.max(1,x.length-2))
   }
   if(method!=='parts'&&words.size){
    const bag=terms(x)
    for(const k of words)if(bag.has(k))word++
    wn=word/Math.sqrt(words.size*Math.max(1,bag.size))
   }
   let score=method==='words'?wn:method==='parts'?ratio:.64*ratio+.36*wn
   if(x.includes(q))score+=.48
   if(score>0&&(x.includes(q)||word||same>=Math.max(2,Math.ceil(target.size*.18))))
    out.push({item:v,score,exact:false})
  }
  return out.sort((a,b)=>b.score-a.score||b.item.start.localeCompare(a.item.start)||a.item.i-b.item.i).slice(0,limit)
 }
 // An admissible prefix filter. Dice ≥ 0.80 implies at least 2/3 of each set is shared.
 // Sorting all features in identical order forces an intersection of these prefixes.
 async function pairs(rows,yieldControl=async()=>{},limit=300){
  const all=[],dict=new Map(),freq=[]
  let total=0
  for(const r of rows){
   if(r.brief.length<35)continue
   const set=triples(r.brief)
   if(set.size<20)continue
   total+=set.size
   if(total>15000000)throw new RangeError('Для сравнения всех пар не хватает памяти. Используйте поиск по описанию.')
   const keys=new Uint32Array(set.size)
   let t=0
   for(const token of set){
    let num=dict.get(token)
    if(num===undefined){num=dict.size;dict.set(token,num);freq.push(0)}
    freq[num]++;keys[t++]=num
   }
   all.push({r,keys})
   if(!(all.length%384))await yieldControl(all.length,rows.length*2)
  }
  dict.clear()
  // Store all postings as small integers. Counting prefix hits gives a lower bound
  // before the exact intersection. Both remainders have at most 2/3 of their row.
  all.sort((a,b)=>a.keys.length-b.keys.length)
  const index=Array.from(freq,()=>[]),best=new Map()
  const hits=new Uint16Array(all.length),touched=new Uint32Array(all.length)
  const membership=new Uint32Array(freq.length)
  let matches=0
  for(const [i,row] of all.entries()){
   const size=row.keys.length,head=size-Math.ceil(size*2/3)+1
   const ids=row.keys.sort((x,y)=>freq[x]-freq[y]||x-y)
   let used=0
   for(let k=0;k<head;k++){
    const bag=index[ids[k]]
    for(let l=bag.length-1;l>=0;l--){
     const j=bag[l]
     if(3*all[j].keys.length<2*size)break
     if(!hits[j]++)touched[used++]=j
    }
    bag.push(i)
   }
   let marked=false
   for(let z=0;z<used;z++){
    const j=touched[z],p=all[j],n=p.keys.length,common=hits[j]
    hits[j]=0
    // In one global ordering, all common tokens outside the intersection of the two
    // prefixes must be in the suffix of the prefix ending earlier in the ordering.
    if(p.r.code===row.r.code||5*(common+size-head)<2*(size+n))continue
    if(!marked){
     for(const key of ids)membership[key]=i+1
     marked=true
    }
    let both=0
    for(const key of p.keys)both+=Number(membership[key]===i+1)
    if(5*both<2*(n+size))continue
    const score=2*both/(n+size),k=[p.r.code,row.r.code].sort().join(' ')
    matches++
    if(!best.has(k)||score>best.get(k).score)best.set(k,{a:p.r,b:row.r,score})
   }
   if(!(i%192))await yieldControl(i+rows.length,rows.length*2)
  }
  return {rows:[...best.values()].sort((a,b)=>b.score-a.score||a.a.i-b.a.i).slice(0,limit),
          compared:all.length,matches,count:best.size}
 }
 return Object.freeze({items,search,pairs,normal,triples})
}
