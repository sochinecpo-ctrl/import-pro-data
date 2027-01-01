"""Assemble the public, data-only build inputs without any machine-specific paths.
Only names emitted by the release store are permitted in the publication diff.
"""
from __future__ import annotations
from .core import *
import subprocess,sys,base64
from . import sitebadge, pulse, source_status

SLICE=18_000_000
H=r'[a-f0-9]{64}'
OBJ=r'(?:snapshots|deltas|diff)/\d{4}-\d\d-\d\d-'+H+r'\.json\.gz'
FOLDER=H+r'-[a-f0-9]{12}'
NAMES=re.compile(r'state/(?:'
    r'SHA256SUMS\.txt|trois\.json\.gz|fts-guide\.json\.gz|ett-table\.json\.gz|eac\.json|eac-[0-7]\.json\.gz|eac-log-[0-5][0-9]\.bin|(?:joblog|daily-index|health|pdf-pool)\.json'
    r'|history/(?:releases|entries|pending|declined)/'+H+r'\.json'
    r'|public/(?:changelog\.md|manifest\.json)'
    r'|(?:history|public)/'+OBJ+
    r'|review/'+FOLDER+r'/(?:candidate\.json|manifest\.json|changelog\.md|checks/'+H+r'\.json\.gz|'+OBJ+r')'
    r'|supplements/(?:exchange|practice|quotas|acts|sugar|checks)-'+H+r'\.json\.gz'
    r')')

PARTS=('asset58_ocr','asset58_wasm','asset58_eng','asset58_rus','asset58_chi_sim','asset58_pdf','asset58_kit','asset58_normal','asset58_bold','asset58_film','nsiData272')
TAG=re.compile(rb'(<(?:script type="application/octet-stream"|template) id="(asset58_[a-z_]+|nsiData272)">)([^<]{1,18700000})(</(?:script|template)>)')
def restore_web(folder,pin):
    """Validate all optional files and recover the exact original HTML. No network."""
    root=P(folder);homepage=root/'index.html';assets=root/'assets'
    require(not root.is_symlink()and not assets.is_symlink()and not homepage.is_symlink()
            and homepage.is_file()and 0<homepage.stat().st_size<35_000_000,'Проверьте каталог сайта')
    found=[]
    def inject(m):
        item=m[2].decode('ascii');found.append(item)
        pieces=re.fullmatch(rb'web272:([a-f0-9]{64}):([1-9]\d{0,7})',m[3])
        require(pieces and int(pieces[2])<=14_000_000,'Неизвестный адрес ресурса')
        key=pieces[1].decode();f=assets/(key+'.bin')
        require(not f.is_symlink() and f.is_file() and f.stat().st_size==int(pieces[2]) and checksum(f)==key,'Изменены файлы приложения')
        return m[1]+base64.b64encode(f.read_bytes())+m[4]
    seal_files(root,verify=True)
    published=homepage.read_bytes()
    if sitebadge.OPEN in published and sitebadge.START in published:
        from . import workpack
        workpack.local(root)
    source_status.local(root,published)
    published=pulse.local(root,published)
    b=TAG.sub(inject,published)
    require(tuple(found)==PARTS and sha(b)==pin,'Сайт не соответствует целой автономной копии')
    if (root/'import-pro.zip').exists():
        from . import portable
        portable.verify(root,b,homepage.read_bytes())
    return b
def webify(folder,pin):
    """Preserve the calculator byte for byte. Hosted status is verified separately."""
    root=P(folder);homepage=root/'index.html'
    require(not root.is_symlink() and not homepage.is_symlink()and homepage.is_file()and checksum(homepage)==pin,
            'Выбрана неверная копия программы')
    pending={};slots=[]
    def save(m):
        key=m[2].decode('ascii')
        slots.append(key)
        try:b=base64.b64decode(m[3],validate=True)
        except (ValueError,TypeError)as e:raise Refuse('Не прочитан ресурс')from e
        require(b[:2]==b'\x1f\x8b'and len(b)<=14_000_000 and base64.b64encode(b)==m[3],'Неверный формат ресурса')
        h=sha(b);pending[h]=b
        return m[1]+f'web272:{h}:{len(b)}'.encode()+m[4]
    b=TAG.sub(save,homepage.read_bytes())
    assets=root/'assets'
    require(tuple(slots)==PARTS and len(pending)==len(slots) and not assets.exists()and not assets.is_symlink(),'Некорректный комплект сайта')
    for h,v in pending.items():put(assets/(h+'.bin'),v,immutable=True)
    # Only an explicit hosted handoff has a run receipt. Keep the pinned offline
    # copy and the original static distribution independent from the website.
    started=root.parent/'.local/started.json'
    if root.name=='site' and started.is_file():
        require(not started.is_symlink() and started.resolve()==root.parent.resolve()/'.local/started.json' and
                started.stat().st_size<=8000,'Проверьте запись запуска')
        event=read(started)
        from . import trois, conformity
        from . import printed, fts_guide
        table=printed.local(root)
        guide=fts_guide.local(root)
        site_inputs=sitebadge.read_files(root)
        ip=trois.check_pair(*trois.local_files(root))
        docs=conformity.local(root)
        if sitebadge.START in b:
            from . import workpack
            put(root/workpack.path(),workpack.bundle(),immutable=True)
        b=sitebadge.insert(b,event,*site_inputs,ip=ip,eac=docs,table=table,guide=guide)
        from . import portable,officepack
        if sitebadge.START in b:b=officepack.build(b,root)
        archive=portable.prepare(root,homepage.read_bytes(),event,*site_inputs,ip=ip,eac=docs,table=table,guide=guide)
        dest=root/portable.FILE
        require(not dest.is_symlink()and not dest.exists(),portable.FAIL)
        if archive is not None:put(dest,archive,immutable=True)
        put(root/source_status.FILE,source_status.build(event,site_inputs[0]),immutable=True)
        put(root/'status.html',pulse.render(event,*site_inputs,ip=ip,eac=docs,table=table,
            guide=guide,offline=portable.info(archive)),immutable=True)
    put(homepage,b)
    seal_files(root)
    restore_web(root,pin)
    return dict(sha256=pin,site=sha(b),html=len(b),attachments=len(slots),bytes=sum(map(len,pending.values())))
def program(where):
    root=P(where)
    target=root/'index.html'
    meta=read(root/'app.json')
    require(meta.get('app')==APP and re.fullmatch(H,meta.get('sha256','')),'Проверьте версию калькулятора')
    if meta.get('layout')=='web':
        require(set(meta)=={'app','sha256','layout','site'}and not root.is_symlink() and not target.is_symlink(),'Изменён состав комплекта')
        docs=root.parent/'docs'
        source=restore_web(docs,meta['sha256'])
        require(checksum(docs/'index.html')==meta['site'],'Изменена веб-версия')
        if not target.exists():put(target,source,immutable=True)
    elif not target.exists():
        parts=meta.get('parts')
        require(not root.is_symlink()and not target.is_symlink()and type(parts)is list and 1<=len(parts)<=6,'Нужна полная сборка приложения')
        data=[]
        for i,q in enumerate(parts,1):
            require(type(q)is dict and set(q)=={'name','sha256','bytes'}and q['name']==f'app-{i:02d}.part'
                    and type(q['bytes'])is int and 0<q['bytes']<=SLICE,'Проверьте номер и размер части приложения')
            f=root/q['name']
            require(not f.is_symlink()and f.is_file()and f.stat().st_size==q['bytes']and checksum(f)==q['sha256'],
                    'При передаче изменилась часть приложения')
            data.append(f.read_bytes())
        b=b''.join(data)
        require(sha(b)==meta['sha256'],'Части принадлежат разным версиям')
        put(target,b,immutable=True)
    require(target.is_file()and not target.is_symlink()and not root.is_symlink()and checksum(target)==meta['sha256'],
            'Изменена программа')
    return target,meta['sha256']

PUBLIC=re.compile(r'(?:import-pro\.zip|index\.html|status\.html|status\.json|reserve\.json|fts-guide\.json(?:\.gz)?|ett-table\.json(?:\.gz)?|trois\.json(?:\.gz)?|eac\.json|eac-[0-7]\.json\.gz|eac-log-[0-5][0-9]\.bin|assets/'+H+r'\.bin|data/(?:manifest\.json|changelog\.md|'+OBJ+
                  r'|supplements/(?:exchange|practice|quotas|acts|sugar|checks)-'+H+r'\.json\.gz))')
CHECK='SHA256SUMS.txt'
def seal_files(folder,*,state=False,verify=False):
    """Hash deployable content. Never copy source responses, user uploads or logs into the site."""
    root=P(folder)
    require(not root.is_symlink() and root.is_dir(),'Проверьте папку публикации')
    root=root.resolve()
    rows={}
    for f in sorted(root.rglob('*')):
        name=f.relative_to(root).as_posix()
        if state and not NAMES.fullmatch('state/'+name):continue
        require(not f.is_symlink()and f.resolve()==f,'Ссылка в составе публикации')
        if f.is_dir()or name==CHECK:continue
        if not state and name=='.nojekyll':
            require(f.stat().st_size<=1 and not f.read_bytes().strip(),'Посторонние данные в настройках сайта')
            continue
        require((state or PUBLIC.fullmatch(name))and f.is_file()and 0<f.stat().st_size<49_000_000,
                'Файл не входит в разрешённый состав публикации')
        rows[name]=checksum(f)
    require(rows and (state and 'public/manifest.json'in rows or not state and 'index.html'in rows),'Неполный комплект для проверки')
    body=''.join(v+'  '+k+'\n'for k,v in sorted(rows.items())).encode('utf-8')
    path=root/CHECK
    require(not path.is_symlink(),'Проверьте файл контрольных сумм')
    if verify:require(path.is_file()and path.read_bytes()==body,'Изменился состав или содержание файлов. Выпуск остановлен.')
    else:put(path,body)
    return dict(count=len(rows),sha256=sha(body))


def tracked(root):
    root=P(root).resolve()
    # Read the Git index, including renamed filenames. Do not copy or print any unrecognized name.
    def git(*args):
        return subprocess.run(['git',*args],cwd=root,capture_output=True,check=True).stdout
    paths=git('diff','--cached','--name-only','--no-renames','-z').split(b'\0')
    total=n=0
    for b in paths:
        if not b:continue
        rel=b.decode('utf8')
        require(NAMES.fullmatch(rel),'Остановлено. В отправку попал файл вне служебного списка.')
        location=root/rel
        require(location.resolve()==location and not location.is_symlink(),'Ссылка вместо файла публикации')
        if not location.exists():
            require(rel.startswith('state/supplements/')and not git('ls-files','--stage','--',rel),
                    'Нельзя удалять архив опубликованных расчётов')
            continue
        require(location.is_file()and 0<location.stat().st_size<49_000_000,'Размер файла вне лимита')
        staged=git('ls-files','--stage','--',rel).split()
        require(len(staged)==4 and staged[0]==b'100644' and staged[2]==b'0' and
                staged[1]==git('hash-object','--no-filters',rel).strip(),'Файл успел измениться после отбора. Выпуск остановлен.')
        n+=1;total+=location.stat().st_size
    require(n<1500 and total<230_000_000,'Дневной пакет слишком большой')
    return {'changed':n,'bytes':total}

if __name__=='__main__':
    if sys.argv[1:]==['app']:print(program(ROOT/'dist')[1])
    elif sys.argv[1:]==['seal']:print(text(seal_files(ROOT/'state',state=True)))
    elif sys.argv[1:]==['verify']:print(text(seal_files(ROOT/'state',state=True,verify=True)))
    elif sys.argv[1:]==['check']:
        seal_files(ROOT/'state',state=True,verify=True)
        print(text(tracked(ROOT)))
    elif sys.argv[1:]==['web']:print(text(webify(ROOT/'site',program(ROOT/'dist')[1])))
    else:raise SystemExit('Ожидается app, web, seal, verify или check')
