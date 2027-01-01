/* Regenerate the pinned, offline D3 binary search, including its ISC notice.
   No build-time URL or runtime dependency. Run from the checkout after npm ci. */
'use strict'
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
const sha=b=>require('node:crypto').createHash('sha256').update(b).digest('hex')
function read(k,hash){
 const file=path.join(__dirname,'node_modules/d3-array',k),b=fs.readFileSync(file)
 assert.equal(sha(b),hash,k)
 return b.toString('utf8')
}
const licensed=read('LICENSE','2a6d2d5f32ba0b755ddbc1c833f766e30cdbe6ebe9a6d4e3e24427721f0b63d3')
const full=read('dist/d3-array.mjs','b219965735dbd3c8a63fdd32ad2823a8f34f421399568f1ff6ae8391ce28df41')
const source=full.slice(0,full.indexOf('function number(x)'))
assert.match(source,/function zero\(\)/)
const compiled='/*! d3-array 3.2.5, bisector\n'+licensed.trimEnd()+'\n*/\nconst lower130=(()=>{\n'+source.trimEnd()+'\nreturn bisector(ascending).left\n})()\n'
assert.ok(!compiled.includes('</script')&&!compiled.includes('\r'))
const target=path.join(__dirname,'../../libipro/bisect130.js')
if(process.argv[2]==='--generate')fs.writeFileSync(target,compiled,{flag:'wx'})
assert.equal(fs.readFileSync(target,'utf8'),compiled)
console.log('d3-array 3.2.5 ·',sha(compiled))
