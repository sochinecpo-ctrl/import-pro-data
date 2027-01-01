'use strict'
// npm ci --ignore-scripts in ci/preflight, then node benchmark.cjs [path/to/pinned-index.html].
// No network access, no user files. Only the pinned library and the named arithmetic functions run.
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),crypto=require('node:crypto')
const assert=require('node:assert/strict'),{performance}=require('node:perf_hooks')
const root=path.resolve(__dirname,'../..')
const sha=b=>crypto.createHash('sha256').update(b).digest('hex')
function functions(file) {
 const html=fs.readFileSync(file)
 assert.equal(sha(html),'7b2de2984d5d3497e682f893a7e5e8eb4c38d89cd9857f7e0b4a0cf205e10cf6')
 const scripts=[...html.toString('utf8').matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m=>m[1])
 const big=scripts[1],source=scripts[2]
 assert.equal(sha(big),'23f64fea0bd6c8efaf0f484cbaf8dc3dda2e62550ba73ab703ddd52d7fe47b3f')
 const line=s=>source.slice(source.indexOf(s)).split('\n',1)[0]
 const split=line('function split(total,weights,order){'),dec=line('const dec=(x)=>new Big(x)')
 const fast=fs.readFileSync(path.join(root,'libipro/share128.js'),'utf8')
 const fee=source.slice(source.indexOf('function calcFeeByBracket('),source.indexOf('function calcFeeByBracket(')+500)
 const feeFunction=fee.slice(0,fee.indexOf('\n  }')+4)
 const body=big+'\n'+dec+'\n'+split.replace('function split(','function splitDecimal128(')+'\n'+fast+'\n'
 return {body,feeFunction,source}
}
function suite({split:fast,splitDecimal128:original},fc,runs=12000){
 const seen={cases:0,rows:0,negative:0,zero:0,permutations:0}
 const check=(total,weights,order)=>{
  const a=original(total,weights,order),b=fast(total,weights,order)
  assert.equal(a.length,b.length)
  let amount=0n
  for(let i=0;i<a.length;i++){
   if(!Object.is(a[i],b[i]))throw Error(JSON.stringify({total,weights,i,old:a[i],next:b[i]}))
   amount+=BigInt(Math.round(100*b[i]))
  }
  if(weights.some(x=>x>0)&&Number.isSafeInteger(total*100))assert.equal(amount,BigInt(total*100))
  seen.cases++;seen.rows+=weights.length
  if(total<0)seen.negative++
  if(!amount)seen.zero++
  return b
 }
 const tie=(a,b)=>b-a
 const property=fc.property(fc.integer({min:-999999999,max:999999999}),
  fc.integer({min:1,max:53}).chain(n=>fc.array(fc.integer({min:0,max:999999}),{minLength:n,maxLength:n})),
  fc.integer({min:0,max:8}),fc.boolean(),(minor,items,exp,invert)=>{
   const weights=items.map(x=>x/10**exp),total=minor/100
   const b=check(total,weights,invert?tie:null)
   if(items.some(Boolean))assert.equal(b.reduce((sum,x)=>sum+Math.round(x*100),0),minor)
   if((seen.cases%17)===1){
    const p=check(total,weights.slice().reverse(),invert?null:tie)
    for(let i=0;i<p.length;i++)assert(Object.is(b[i],p[p.length-1-i]))
    seen.permutations++
   }
  })
 fc.assert(property,{numRuns:runs,seed:127128,endOnFailure:true})
 for(const weights of [[],[1],[1,1,1],[0,1,0,20],[0,0],[1e-7,1,1e-9],[1.123456789,0.3333333333333333,9],
     [0,0.003,1],[1e12,1e12,1e12],[0.10000001,0.1,0.1],[499,500,501],[0.3,0.1+0.2],
     ...[100,500].map(n=>Array.from({length:n},(_,i)=>i%2?0.01:0.05))]){
  for(const total of [0,-0,1,0.01,0.005,-0.005,-0.01,0.025,8.335,-17.155,62844.79,12345678000.03]){
   check(total,weights,null);check(total,weights,tie)
  }
 }
 return seen
}
function timing(fns,n,now,reps=10){
 const w=Array.from({length:n},(_,i)=>((i*8127+10)%93717)/1000)
 const targets=[186432.17,12240.39,68420.55,34567.89,73860,-9.73,983521.44]
 const fn=f=>{let z=0;for(const v of targets)z+=f(v,w,null)[0];return z}
 const record={decimal:[],integer:[]}
 for(let j=0;j<3;j++){fn(fns.split);fn(fns.splitDecimal128)}
 for(let j=0;j<reps;j++){
  let first
  const keys=j%2?['integer','decimal']:['decimal','integer']
  for(const key of keys){
   const start=now(),sum=fn(key==='integer'?fns.split:fns.splitDecimal128),ms=now()-start
   if(first!==undefined&&first!==sum)throw Error('Benchmark mismatch')
   first=sum
   record[key].push(ms)
  }
 }
 const median=x=>x.sort((a,b)=>a-b)[x.length>>1]
 const a=median(record.decimal),b=median(record.integer)
 return {rows:n,allocations:targets.length,reps,decimalMs:a.toFixed(3),integerMs:b.toFixed(3),ratio:(b?a/b:0).toFixed(2)}
}
if(require.main===module){
 const {body}=functions(process.argv[2]||path.join(root,'dist/index.html'))
 const lib=vm.runInNewContext(body+'\n;({split,splitDecimal128,Big})',{Math,Number,BigInt,String,Array,Object})
 assert.equal(lib.Big.DP,20);assert.equal(lib.Big.RM,1)
 const fc=require('fast-check')
 const counts=suite(lib,fc)
 const measures=[100,500].map(n=>timing(lib,n,()=>performance.now(),19))
 console.log(JSON.stringify({counts,measures}))
}
module.exports={functions,suite,timing}
