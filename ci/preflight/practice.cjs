// Re-run on the data in this checkout. No documents from the operator, no models or external services.
'use strict'
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict')
const source=fs.readFileSync(path.resolve(__dirname,'../../libipro/work_rank.js'),'utf8')
const api=vm.runInThisContext(source+'\nindex127()')
const db=JSON.parse(fs.readFileSync(0,'utf8'))
const [a,b]=db.days,prior=api.items(db,a),now=api.items(db,b)
assert(a<b&&prior.length&&now.length)
const seen=new Set(prior.map(row=>row.description))
const cases=new Map()
for(const {description,code} of now){
 if(seen.has(description))continue
 if(!cases.has(description))cases.set(description,new Set())
 cases.get(description).add(code)
}
const out={dates:[a,b],before:prior.length,after:now.length,unseen:cases.size,ambiguous:[...cases.values()].filter(x=>x.size>1).length}
async function main(){
 const samples=process.argv.includes('--samples')
 if(samples){
  const hash=s=>require('node:crypto').createHash('sha256').update(s).digest('hex')
  out.version=1
  out.algorithm=hash(source)
  out.stamp=hash(JSON.stringify([prior,now].map(rows=>rows.map(x=>[x.i,x.token,x.code,x.description]))))
  out.trials=[]
 }
 const top={words:[0,0],parts:[0,0],combined:[0,0]}
 if(process.argv.includes('--pairs')){
  const pairs=await api.pairs(now)
  out.pairs={codes:pairs.count,rows:pairs.matches,descriptions:pairs.compared}
 }
 if(!process.argv.includes('--pairs-only')){
  for(const [query,truth] of cases){
   const trial=[now.find(row=>row.description===query).i]
   for(const [method,hits] of Object.entries(top)){
    // The ranker sees only a description. Candidate rows come from the previous edition.
    const best=api.search(prior,query,5,method)
    if(samples)trial.push(best.map(x=>x.item.i))
    if(best.length&&truth.has(best[0].item.code))hits[0]++
    if(best.some(x=>truth.has(x.item.code)))hits[1]++
   }
   if(samples)out.trials.push(trial)
  }
  out.top1_top5=top
 }
 console.log(JSON.stringify(out))
}
main().catch(e=>{console.error(e.message);process.exitCode=1})
