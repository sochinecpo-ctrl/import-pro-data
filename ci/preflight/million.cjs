'use strict'
// Local arithmetic regression for the immutable teaching edition. Does not call a server,
// select a legal basis or override a shipment's restrictions. Each rate is an isolated
// numerical input, including expired rates. Never use this script to price a shipment.
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib')
const assert=require('node:assert/strict'),crypto=require('node:crypto'),vm=require('node:vm')
const {functions}=require('./benchmark.cjs')
const root=path.resolve(__dirname,'../..')
const hash=b=>crypto.createHash('sha256').update(b).digest('hex')
const anchor='fef676dc71964c50967f68896fe6edca2b0bc19eec2be9f3eb6eb51d4f8161ab'
function snapshot(){
 const data=fs.readFileSync(path.join(root,'data/embedded.json.gz'))
 const raw=zlib.gunzipSync(data,{maxOutputLength:14_000_000})
 assert.equal(hash(raw),anchor)
 return JSON.parse(raw)
}
// Extract actual production math by unique anchors from the pinned program, not a transcription.
// The oracle below does not use its parser, unit conversions, floating point or Big.js.
function pieces(){
 const {body,source,feeFunction}=functions(path.join(root,'dist/index.html'))
 function between(a,b){
  const i=source.indexOf(a),j=source.indexOf(b,i+a.length)
  assert.ok(i>=0&&j>i&&i===source.lastIndexOf(a),a)
  return source.slice(i,j)
 }
 function line(a){return between(a,'\n')}
 const parser=between('function parseDutyText(text) {','function specificQuantity(')
 const basis=between('const Basis57=(()=>{','\n})()')+'\n})()'
 const qty=between('function exactQuantity8(p,u){','\n}')+'\n}'
 const grid=between('const FEE_BRACKETS = [','function calcFeeByBracket(')
 const core=between('let p=x.p,t=parseDutyText(tariff(p,s)),a=mul(t.percent,x.cv)','x.duty=M(money17(')
 const vat=between('x.vat=M(mul(dec(x.cv).plus(x.duty).plus(x.exc),vatRate(p))',';')
 return [body,parser,basis,qty,line('function flag8(p,k)'),grid,line('const num = n => { const x = parseFloat(n);'),feeFunction,
   line('const plusRub17=(...nums)'), 'const tariff=p=>p.rate,vatRate=p=>p.vat',
   'function raw(x,s,fx){'+core+'x.duty=M(baseRate8);'+vat+';x.total=plusRub17(x.duty,x.exc,x.vat,x.guard,x.fee);return x}',
   ';({raw,parseDutyText,info:Basis57.info,fee:calcFeeByBracket})'].join('\n')
}
const evaluate=code=>vm.runInNewContext(code,{},{timeout:2000,contextCodeGeneration:{strings:false,wasm:false}})
// One billion internal units covers the finest test weight converted to tons.
const D=1000000000n,E=D*D*D
function scaled(q){
 const s=String(q)
 assert.match(s,/^\d+(?:[.]\d{1,9})?$/)
 const [n,k='']=s.split('.')
 return BigInt(n)*D+BigInt(k.padEnd(9,'0'))
}
function rule(label){
 let source=label,min=false,cap=false,pct=0n,amt=0n,currency='',unit=''
 if(source.includes(' либо ')){
  const [head,calc]=source.split(' либо ')
  assert.equal(head,'15%')
  cap=true;source=calc
 }
 if(source.includes('%')){
  const [p,r]=source.split('%')
  pct=scaled(p);source=r
  if(source.startsWith(', но не менее ')){min=true;source=source.slice(', но не менее '.length)}
  else if(source.startsWith(' плюс '))source=source.slice(' плюс '.length)
 }
 if(source){
  const [money,base]=source.split(' за 1 ')
  const [amount,cur]=money.split(' ')
  assert.ok(['EUR','USD'].includes(cur)&&base)
  currency=cur;amt=scaled(amount);unit=base
 }
 const mode=cap?'cap15':min?'not_less':amt?(pct?'plus':'specific'):pct?'percent':'zero'
 return {pct,amt,currency,unit,min,cap,mode}
}
const round=(n,d)=>(n+d/2n)/d
function units(r,v){
 switch(r.unit){
 case 'кг':return v.mass
 case 'т':return v.mass/1000n
 case 'шт':case 'пар':return v.qty*D
 case '1000 шт':return v.qty*1000000n
 case 'м2':return v.area
 case 'л':return v.litres
 case 'см3, мл':return v.litres*1000n
 case '':return 0n
 default:throw Error(r.unit)
 }
}
function oracle(r,v,rate){
 const original=units(r,v),grid=r.unit==='кг'||r.unit==='т'?1000n:10000000n
 const table=round(original,grid)*grid,basis=v.graph&&table>0n?table:original
 const percent=v.cost*r.pct*D*D/100n,byUnit=basis*r.amt*rate*100n
 let n=r.min?(byUnit>percent?byUnit:percent):percent+byUnit
 if(r.cap&&n*100n>15n*v.cost*E)n=15n*v.cost*E/100n
 const duty=round(n,E)
 const vat=round((v.cost+duty+v.exc)*v.vat,100n)
 return {duty,vat,total:duty+vat+v.exc+v.guard+v.fee,delta:original!==table,graph:v.graph&&table>0n}
}
const money=n=>Number(n)/100,value=n=>Number(n)/1e9
function input(r,v,code,label,lib,fx){
 const p={rate:label,code,qty:Number(v.qty),kg:value(v.mass),l:value(v.litres),m2:value(v.area),vat:Number(v.vat)}
 const x={p,cv:money(v.cost),exc:money(v.exc),guard:money(v.guard),fee:money(v.fee)}
 const s={date:fx.date}
 if(r.amt){
  const info=lib.info(p,s)
  if(info)p.checked8='b57:'+info.k+':'+(v.graph&&info.graph.gt(0)?'dt':'raw')
 }
 return lib.raw(x,s,k=>fx[k])
}
function sample(i,j){
 // All costs are integral kopecks. Half-kopeck boundaries, small and large amounts,
 // quantities bracketing 1000 and sub-gram weights probe different branches.
 const costs=[1,4,5,9,10,11,49,50,51,99,100,101,249,250,251,9999,10000,10001,19999999,20000000,
              20000001,44999999,45000000,45000001,119999999,120000000,120000001,999999999,1000000000,1000000001]
 let h=(Math.imul(i+1,2654435761)+Math.imul(j+3,2246822519))>>>0
 const qty=BigInt([1,2,3,4,5,9,10,11,99,100,101,999,1000,1001,9949,9950,999999,1+h%100000][j%18])
 const n=[1,10,100,499,500,501,4999,5000,5001,10000,1004999,1005000,1005001,999999,1000000,1000001,1000000000,1+h][j%18]
 return {cost:BigInt(j<costs.length?costs[j]:1+h),qty,mass:BigInt(n)*1000n,litres:BigInt(n)*1000n,
         area:BigInt(n)*1000n,graph:j%36>=18,vat:BigInt([0,10,20,22][(j+i)%4]),
         exc:BigInt(j%5?h%123456:0),guard:BigInt(j%7?h%99999:0),fee:BigInt(j%3?123100:0)}
}
function fees(lib){
 const caps=[200000,450000,1200000,2700000,4200000,5500000,10000000],fees=[1231,2462,4924,13541,18465,21344,49240,73860]
 for(const [i,cap]of caps.entries())for(const delta of [-1,0,1]){
  assert.equal(lib.fee((cap*100+delta)/100),fees[i+Number(delta>0)],'fee boundary '+cap+' / '+delta)
 }
 assert.equal(lib.fee(0),0);assert.equal(lib.fee(.01),fees[0]);return caps.length*3+2
}
function suite(db,lib,reps=72){
 const counts={codes:0,rows:0,formulas:0,scenarios:0,graphChoices:0,feeChecks:fees(lib),modes:{},units:{}}
 const parsed=new Map(),curr={EUR:scaled(db.fx.EUR),USD:scaled(db.fx.USD),'':0n}
 for(const [code,item] of Object.entries(db.items)){
  counts.codes++
  for(const rate of item.rates){
   const label=rate.value,i=counts.rows++
   if(!parsed.has(label)){
    const r=rule(label),t=lib.parseDutyText(label)
    assert.equal(t.mode,r.mode,label);assert.equal(scaled(t.percent),r.pct,label)
    assert.equal(t.specific?.currency||'',r.currency,label)
    assert.equal(t.specific?.unit||'',r.unit,label)
    assert.equal(scaled(t.specific?.amount||0),r.amt,label)
    parsed.set(label,r)
   }
   const r=parsed.get(label)
   for(let j=0;j<reps;j++){
    const v=sample(i,j),want=oracle(r,v,curr[r.currency]),actual=input(r,v,code,label,lib,db.fx)
    for(const name of ['duty','vat','total']){
     if(actual[name]!==money(want[name]))throw Error([code,label,j,name,String(want[name])+' kopecks',actual[name]].join(' / '))
    }
    if(want.delta&&want.graph)counts.graphChoices++
    counts.scenarios++
    counts.modes[r.mode]=(counts.modes[r.mode]||0)+1
    if(r.unit)counts.units[r.unit]=(counts.units[r.unit]||0)+1
   }
  }
 }
 counts.formulas=parsed.size
 assert.deepEqual([counts.codes,counts.rows,counts.formulas],[13294,14543,258])
 return counts
}
if(require.main===module){
 const code=pieces(),db=snapshot(),lib=evaluate(code)
 console.log(JSON.stringify(suite(db,lib,process.argv.includes('--quick')?2:72)))
}
module.exports={pieces,snapshot,evaluate,fees,suite,rule,input,oracle,sample,scaled}
