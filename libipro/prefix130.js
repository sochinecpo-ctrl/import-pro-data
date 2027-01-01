// The catalog and the quick form share the very same snapshot. Never cache season
// eligibility here: the declaration date may change even when the catalog does not.
const Prefix130=(()=>{
 const empty=Object.freeze([])
 let keys=null
 function rebuild(codes){
  // Clear the previous edition before inspecting a replacement (including a rollback).
  keys=empty
  const list=Array.from(codes).sort()
  if(!list.length||list.length!==Object.keys(tnvedLookup).length)return keys
  for(let i=0;i<list.length;i++){
   const k=list[i]
   if(typeof k!=='string'||!/^[0-9]{10}$/.test(k)||i&&k===list[i-1]||
      !Object.hasOwn(tnvedLookup,k)||!tnvedLookup[k])return keys
  }
  keys=Object.freeze(list)
  return keys
 }
 function range(q,quick=false){
  if(typeof q!=='string'||!/^[0-9]{0,10}$/.test(q))return []
  const list=keys??rebuild(Object.keys(tnvedLookup))
  // For ASCII digits, ':' is the exclusive upper bound immediately after '9'.
  const start=lower130(list,q),end=lower130(list,q+':',start)
  if(!quick)return list.slice(start,end)
  // Equivalent to stable sort by !!seasonWarning9 followed by slice(0,12).
  const good=[],later=[]
  for(let i=start;i<end;i++){
   const k=list[i]
   if(!seasonWarning9(k)){
    good.push(k)
    if(good.length===12)return good
   }else if(later.length<12)later.push(k)
  }
  return good.concat(later.slice(0,12-good.length))
 }
 return Object.freeze({range,rebuild})
})()
