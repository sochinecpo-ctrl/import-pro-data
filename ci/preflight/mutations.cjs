'use strict'
// Offline fault injection only, never writes to source, snapshots, bills or UI.
const assert=require('node:assert/strict')
const {pieces,snapshot,evaluate,fees,rule,input,oracle,sample,scaled}=require('./million.cjs')
const code=pieces(),db=snapshot()
const lines=[]
const unique=new Set()
for(const [id,item] of Object.entries(db.items))for(const row of item.rates){
 if(unique.has(row.value))continue
 unique.add(row.value)
 lines.push([id,row.value,rule(row.value)])
}
function probe(lib){
 try{fees(lib)}catch(e){
  if(e.code==='ERR_ASSERTION')return 'fee boundary'
  throw e
 }
 const fx={EUR:scaled(db.fx.EUR),USD:scaled(db.fx.USD),'':0n}
 for(const [i,[id,label,r]]of lines.entries())for(let j=0;j<72;j++){
  const v=sample(i,j),want=oracle(r,v,fx[r.currency]),out=input(r,v,id,label,lib,db.fx)
  for(const k of ['duty','vat','total'])if(out[k]!==Number(want[k])/100)return [id,j,k].join('/')
 }
 return null
}
const edits=[
 ['coefficient','mul(t.percent,x.cv).div(100)','mul(t.percent,x.cv).div(101)'],
 ['lower-bound','a.gt(u)?a:u','a.lt(u)?a:u'],
 ['cap','sum7.gt(limit7)?limit7:sum7','sum7.gt(limit7)?sum7:sum7'],
 ['additive','a.plus(u),limit7','a.minus(u),limit7'],
 ['usd-eur','fx(b.currency)','fx("EUR")'],
 ['price-rounding','x.round(2,1).toString()','x.round(2,0).toString()'],
 ['bankers-rounding','x.round(2,1).toString()','x.round(2,2).toString()'],
 ['net-weight',"if(u==='кг')return dec(p.kg)","if(u==='кг')return dec(p.qty)"],
 ['tonnes','dec(p.kg).div(1000)','dec(p.kg).div(100)'],
 ['thousands','dec(p.qty).div(1000)','dec(p.qty).div(100)'],
 ['volume','mul(p.l,1000)','mul(p.l,100)'],
 ['area',"if(u==='м2')return dec(p.m2)","if(u==='м2')return dec(p.qty)"],
 ['rounded-quantity',"x?.choice==='dt'?x.graph:","x?.choice==='dt'?x.v:"],
 ['duty-in-vat','dec(x.cv).plus(x.duty).plus(x.exc)','dec(x.cv).plus(x.exc)'],
 ['excise-in-vat','dec(x.cv).plus(x.duty).plus(x.exc)','dec(x.cv).plus(x.duty)'],
 ['additional-duty-in-vat','dec(x.cv).plus(x.duty).plus(x.exc)','dec(x.cv).plus(x.duty).plus(x.exc).plus(x.guard)'],
 ['fee-in-vat','dec(x.cv).plus(x.duty).plus(x.exc)','dec(x.cv).plus(x.duty).plus(x.exc).plus(x.fee)'],
 ['fee-boundary','if (v <= b.max)','if (v < b.max)'],
 ['fee-value','max: 450000, fee: 2462','max: 450000, fee: 2463']
]
const found={}
assert.equal(probe(evaluate(code)),null)
for(const [name,from,to] of edits){
 assert.equal(code.split(from).length,2,name)
 const changed=evaluate(code.replace(from,to))
 const reason=probe(changed)
 assert.ok(reason,name)
 found[name]=reason
}
console.log(JSON.stringify({catalogue:unique.size,changed:edits.length,caught:Object.keys(found).length,found}))
