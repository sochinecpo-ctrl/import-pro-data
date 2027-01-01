// Identical largest-remainder rule. A tie is resolved by the original comparator, then the original index.
// The short path accepts only decimal Number inputs in the exact range below. All other inputs
// go through the same decimal implementation as the sealed edition.
function split(total,weights,order){
 if(!Array.isArray(weights)||typeof total!=='number'||!Number.isFinite(total)||
    typeof BigInt!=='function'||Big.DP!==20||Big.RM!==1)return splitDecimal128(total,weights,order)
 const t=+mul(dec(total).round(2,1),100)
 if(!Number.isSafeInteger(t))return splitDecimal128(total,weights,order)
 const n=weights.length,units=new Array(n)
 let sum=0n
 for(let i=0;i<n;i++){
  const x=weights[i]
  if(typeof x!=='number'||!Number.isFinite(x)||x<0||x>1e13)return splitDecimal128(total,weights,order)
  let w
  if(Number.isInteger(x))w=BigInt(x)*100000000n
  else{
   // Use the same decimal spelling as Big.js. In particular, never round x * scale in binary.
   const s=String(x),point=s.indexOf('.')
   if(point<0||s.length-point>9||s.includes('e'))return splitDecimal128(total,weights,order)
   w=BigInt(s.slice(0,point)+s.slice(point+1).padEnd(8,'0'))
  }
  units[i]=w
  sum+=w
 }
 if(!sum)return weights.map(()=>0)
 // Distinct rational remainders differ by at least 1/sum. This bound keeps them farther
 // apart than the precision of Big.div (20 places) and prevents rounding across an integer.
 if(sum>10000000000000000000n)return splitDecimal128(total,weights,order)
 const sign=t<0?-1:1,abs=BigInt(Math.abs(t)),parts=new Array(n)
 let rest=Math.abs(t)
 for(let i=0;i<n;i++){
  const product=abs*units[i],a=Number(product/sum)
  parts[i]={i,a,f:product%sum}
  rest-=a
 }
 if(rest){
  const sorted=parts.slice().sort((a,b)=>a.f!==b.f?(b.f>a.f?1:-1):(order?order(a.i,b.i):0)||a.i-b.i)
  for(let i=0;i<rest;i++)sorted[i].a++
 }
 return parts.map(x=>sign*x.a/100)
}
