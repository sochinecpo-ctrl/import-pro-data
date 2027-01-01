'use strict'
// Optional, offline audit. The generated files never leave the isolated browser session.
const fs = require('node:fs')
const os = require('node:os')
const path = require('node:path')
const assert = require('node:assert/strict')
const {execFileSync} = require('node:child_process')
const {createHash} = require('node:crypto')

async function checkBooks(page) {
 const temp = fs.mkdtempSync(path.join(os.tmpdir(),'ipro-check-'))
 const dir = path.join(temp,'cases')
 try {
  execFileSync('python3',[path.join(__dirname,'books.py'),dir],{timeout:45000})
  const {cases, controls} = JSON.parse(fs.readFileSync(path.join(dir,'cases.json'),'utf8'))
  assert.equal(cases.length,31)
  assert.equal(controls,18)
  assert.equal(new Set(cases.map(test=>test.file)).size,cases.length)
  await page.evaluate(()=>Office128.load(1))
  let flags = 0
  for (const [i, test] of cases.entries()) {
   const {file, verdict, size} = test
   assert.match(file,/^(ru|en|zh)-[a-z0-9-]+\.xlsx$/)
   const data = fs.readFileSync(path.join(dir,file))
   assert.equal(createHash('sha256').update(data).digest('hex'),test.digest)
   const result = await page.evaluate(async base64=>{
    try {
     const buffer=Uint8Array.from(atob(base64), x=>x.charCodeAt(0)).buffer
     const {bk}=await loadBook18(buffer)
     const doc=invoiceBooks18(bk)
     return {size:doc.list[0].ok?.rows.length, checks:doc.list.map(({ok},ix)=>ok?compareInv18(doc,ok,ix):null)}
    } catch (error) {
     return {hidden:/скрытый лист с товарами/.test(error.message)}
    }
   }, data.toString('base64'))
   if (verdict==='hidden') {
    assert.equal(result.hidden,true,file)
    continue
   }
   assert.equal(result.size,size,file)
   assert.equal(result.checks.length,2,file)
   if (verdict==='unknown') {
    assert.equal(result.checks[0].unknown,1,file)
    assert.equal(result.checks[0].stop,true,file)
    continue
   }
   assert(['same','different'].includes(verdict))
   for (const item of result.checks) {
    assert.equal(item[verdict],1,file)
    assert.equal(item.unknown,0,file)
    assert.equal(item.stop,verdict==='different',file)
   }
   if (i<controls && verdict==='different') flags++
  }
  assert.equal(flags,15)
  console.error('Учебные инвойсы · 31 книга · все 15 контрольных расхождений замечены')
 } finally {
  fs.rmSync(temp,{recursive:true,force:true})
 }
}
module.exports={checkBooks}
