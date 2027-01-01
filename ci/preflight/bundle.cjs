/* Rebuild with the exact package-lock, after verifying the GS1 release in build.py. */
const fs=require('node:fs'),esbuild=require('esbuild')
for(const [file,name] of [['reader','IPROReader127'],['pdf','IPROPDF127']]){
 const {outputFiles,metafile}=esbuild.buildSync({
  entryPoints:[file+'.mjs'],bundle:true,format:'iife',globalName:name,
  platform:'browser',preserveSymlinks:true,target:['chrome124','firefox130','safari18'],
  write:false,metafile:true,minify:true,legalComments:'inline',
  define:{'import.meta.url':'"about:blank"'},external:['node:*']
 })
 const inputs=Object.keys(metafile.inputs).filter(k=>metafile.outputs[Object.keys(metafile.outputs)[0]].inputs[k]?.bytesInOutput)
 if(inputs.some(k=>k.includes('node_modules/')&&!/^node_modules\/(zxing-wasm|fast-xml-parser|diff|pdfjs-dist|fuse\.js)\//.test(k)))throw Error('Unexpected bundled module')
 fs.writeFileSync('.gs1/'+file+'.js',outputFiles[0].contents)
}
