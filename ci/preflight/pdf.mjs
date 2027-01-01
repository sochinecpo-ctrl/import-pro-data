/* Reader only. Disable PDF actions, external fonts, remote URLs and dynamic evaluation. */
import {getDocument,PDFWorker} from './node_modules/pdfjs-dist/build/pdf.mjs'
export async function pdf(bytes,worker,taskHook){
 const runner=PDFWorker.create({port:worker})
 const task=getDocument({data:bytes,worker:runner,isEvalSupported:false,
  disableFontFace:true,useSystemFonts:false,disableAutoFetch:true,disableStream:true,
  disableRange:true,isOffscreenCanvasSupported:false,isImageDecoderSupported:false,
  stopAtErrors:true,maxImageSize:12000000,useWorkerFetch:false,useWasm:false,
  enableXfa:false,disableWebGPU:true,verbosity:0})
 taskHook(()=>task.destroy())
 try{
  const doc=await task.promise
  return {doc,close:async()=>{try{await task.destroy()}finally{runner.destroy()}}}
 }catch(e){
  try{await task.destroy()}finally{runner.destroy()}
  throw e
 }
}
