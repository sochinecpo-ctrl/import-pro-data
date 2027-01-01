"""Immutable, optional browser readers. One asset for the site and the portable copy."""
import base64
import gzip
from .core import P, sha, read, require, checksum

PIN='a920e7e3613b746eddb16a4dc305c190253f26f44294f5af4e1c52f3db0c1118'
ROOT=P(__file__).with_name('workkit')
ERROR='Повреждён комплект локальной сверки документов'

def meta():
    path=ROOT/'pin.json'
    require(not ROOT.is_symlink() and not path.is_symlink() and path.is_file()
            and path.stat().st_size<500 and checksum(path)==PIN,ERROR)
    return read(path)

def bundle():
    spec=meta()
    data=[]
    parts=['%02d.b64'%i for i in range(spec['parts'])]
    require({f.name for f in ROOT.iterdir()}=={'pin.json',*parts},ERROR)
    for name in parts:
        p=ROOT/name
        require(not p.is_symlink() and p.is_file() and 0<p.stat().st_size<82000,ERROR)
        encoded=p.read_bytes().replace(b'\n',b'')
        try:
            chunk=base64.b64decode(encoded,validate=True)
        except ValueError:
            require(False,ERROR)
        require(base64.b64encode(chunk)==encoded and len(chunk)<=60000,ERROR)
        data.append(chunk)
    buf=b''.join(data)
    require(len(buf)==spec['bytes'] and sha(buf)==spec['archive'],ERROR)
    expanded=gzip.decompress(buf)
    require(len(expanded)==spec['expanded'] and sha(expanded)==spec['sha256'],ERROR)
    return buf

def path():
    return 'assets/'+meta()['archive']+'.bin'

def check(public):
    require(public.get(path())==meta()['archive'],ERROR)

def local(root):
    p=root/path()
    require(not p.is_symlink() and p.is_file() and p.stat().st_size==meta()['bytes']
            and checksum(p)==meta()['archive'],ERROR)

def embedded():
    return (b'<div hidden aria-hidden="true" inert style="display:none" id="kit127">'+
            base64.b64encode(bundle())+b'</div>')
