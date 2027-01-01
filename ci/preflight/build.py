"""Offline runtime kit builder. No installs, remote service, credentials or customer data.
Use npm ci --ignore-scripts --no-fund --no-audit and pass the upstream GS1 release zip.
https://github.com/gs1/gs1-syntax-engine/releases/download/1.4.1/gs1encoders-wasm-app.zip
"""
from base64 import b64encode
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import json, subprocess, sys, gzip, os

root=Path(__file__).resolve().parent
source=Path(sys.argv[1]).resolve()
os.chdir(root)
def pin(b):
    return sha256(b).hexdigest()
def check(cond):
    if not cond:
        raise ValueError('Wrong input, check the package and version.')
check(pin(source.read_bytes())=='6a43023ae7a1cbba6566c6e963c5ea70ddcdb46ab6ad86d16e8d8f890bfb98cc')
work=root/'.gs1'
work.mkdir(exist_ok=True)
check(not work.is_symlink())
with ZipFile(source) as src:
    for name in ('gs1encoder.mjs','gs1encoder-wasm.mjs','gs1encoder-wasm.wasm'):
        b=src.read(name)
        if name=='gs1encoder.mjs':
            line=b'await createGS1encoderModule();'
            check(b.count(line)==1)
            b=b.replace(line,b'await createGS1encoderModule({wasmBinary:options.wasmBinary,locateFile:()=>"data:application/wasm;base64,"});')
        (work/name).write_bytes(b)
node=root/'node_modules'
zx=(node/'zxing-wasm/dist/reader/zxing_reader.wasm').read_bytes()
check(pin(zx)=='98354cd653ca45dd875673c34ab4b0e995672f3eda758d6ab79a1ed8b77811f1')
subprocess.run(['node','bundle.cjs'],check=True)
notices=[(root/'notices.txt').read_text()]
for mod in ('pdfjs-dist','zxing-wasm','fuse.js','diff','fast-xml-parser'):
    data=node/mod
    meta=json.loads((data/'package.json').read_text())
    check(meta['version']==json.loads((root/'package-lock.json').read_text())['packages']['node_modules/'+mod]['version'])
    notices.extend([mod+' '+meta['version'],(data/'LICENSE').read_text()])
payload={'pdf':(work/'pdf.js').read_text(),'worker':(node/'pdfjs-dist/build/pdf.worker.min.mjs').read_text(),
    'reader':(work/'reader.js').read_text(),'zx':b64encode(zx).decode(),
    'gs':b64encode((work/'gs1encoder-wasm.wasm').read_bytes()).decode(),'licences':'\n\n'.join(notices)}
blob=json.dumps(payload,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()
check(len(blob)<7000000)
# A single approved release is vendored. No browser or publication job installs packages at runtime.
packed=gzip.compress(blob,mtime=0,compresslevel=9)
out=root.parents[1]/'libipro'/'workkit'
out.mkdir(exist_ok=True)
check(not out.is_symlink())
parts=[b64encode(packed[i:i+60000]).decode() for i in range(0,len(packed),60000)]
for i,s in enumerate(parts):
    (out/('%02d.b64'%i)).write_text('\n'.join(s[q:q+120] for q in range(0,len(s),120))+'\n')
meta={'archive':pin(packed),'bytes':len(packed),'expanded':len(blob),'sha256':pin(blob),'parts':len(parts)}
(out/'pin.json').write_text(json.dumps(meta,sort_keys=True,indent=2)+'\n')
print(meta)
