/* Local adapters for the offline package. Only integrity-checked bytes enter this file. */
import Fuse from 'fuse.js'
import { diffLines, diffWordsWithSpace } from 'diff'
import {validate} from './node_modules/fast-xml-parser/src/validator.js'
import {GS1encoder} from './.gs1/gs1encoder.mjs'
import {readBarcodes,prepareZXingModule} from 'zxing-wasm/reader'
export const features={Fuse,diffLines,diffWordsWithSpace,validate}
let gs1,zxing
export async function validateMark(input,wasm){
 if(!gs1)gs1=GS1encoder.create({wasmBinary:wasm}).catch(e=>{gs1=null;throw e})
 const engine=await gs1
 if(input.startsWith('(')) engine.aiDataStr=input
 else if(input.startsWith(']')) engine.scanData=input
 else engine.dataStr='^'+input.replace(/\u001d/g,'^')
 return engine.aiDataStr
}
export async function scan(image,wasm){
 if(!zxing)zxing=Promise.resolve(prepareZXingModule({overrides:{
    wasmBinary:wasm,locateFile:()=>'data:application/wasm;base64,',printErr:()=>{}
  },fireImmediately:true})).catch(e=>{zxing=null;throw e})
 await zxing
 const list=await readBarcodes(image,{formats:['DataMatrix','QRCode','EAN13','EAN8','Code128','ITF'],textMode:'Plain',tryHarder:true,maxNumberOfSymbols:128})
 return list.filter(r=>r.isValid!==false).map(r=>({sym:r.symbologyIdentifier||'',format:r.format,raw:r.text}))
}
