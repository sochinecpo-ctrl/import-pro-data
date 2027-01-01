'use strict'
// Build the optional accelerated index only from the validated public practice JSON on stdin.
// Nothing except record offsets, a similarity statistic and two fingerprints goes to the client.
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),h=require('node:crypto')
const source=fs.readFileSync(path.resolve(__dirname,'../../libipro/work_rank.js'),'utf8')
const api=vm.runInThisContext(source+'\nindex127()')
const digest=s=>h.createHash('sha256').update(s).digest('hex')
async function main(){
 const db=JSON.parse(fs.readFileSync(0,'utf8')),items=api.items(db,db.days[1])
 const result=await api.pairs(items)
 const rows=result.rows.map(({a,b,score})=>[a.i,b.i,Math.round(score*1000000)])
 const stamp=digest(JSON.stringify(items.map(x=>[x.i,x.token,x.code,x.description])))
 process.stdout.write(JSON.stringify({generation:1,algorithm:digest(source),stamp,compared:result.compared,
   matches:result.matches,count:result.count,rows})+'\n')
}
main().catch(()=>{console.error('Cannot build public index.');process.exitCode=1})
