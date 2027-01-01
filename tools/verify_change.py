"""Local focused regression checks. CI and full always run the complete suite.
A memo is only for development; it cannot approve data, releases or publication.
"""
import argparse
import hashlib
import importlib.metadata
import os
import platform
import subprocess
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
BASE='annex13 code_holds fee_scope tariff_notes gate policy'
SETS={
    'money':'export_days price_terms rate_notice payment_dates history_amounts fxcalendar',
    'sources':'card_variants daily_guard edition_guard source_status opening pdf_pool concurrent_sources',
    'display':'edition_time source_status presentation pulse',
}
DIRS=('libipro','data','tests','dist','tools','ci','.github/workflows')

def inputs(root):
    for sub in DIRS:
        top=root/sub
        if not top.is_dir():continue
        for p in sorted(top.rglob('*')):
            if any(x in p.parts for x in ('node_modules','__pycache__')):continue
            if p.is_symlink():raise ValueError('Неожиданная ссылка в исходных файлах')
            if p.is_file():yield p
    yield root/'requirements.txt'

def stamp(root,kind,names):
    """Hash actual content, including additional tests and local edits."""
    h=hashlib.sha256()
    def add(value):
        b=value.encode('utf8')
        h.update(len(b).to_bytes(8,'big'))
        h.update(b)
    for s in (kind,*names,platform.platform(),sys.version,sys.executable,
              subprocess.check_output(['node','--version'],text=True,timeout=10),
              *[importlib.metadata.version(k) for k in ('lxml','pypdf','xlrd')]):
        add(s)
    for p in inputs(root):
        add(p.relative_to(root).as_posix())
        with p.open('rb') as f:h.update(hashlib.file_digest(f,'sha256').digest())
    return h.hexdigest()

def run(kind,permit=False):
    full=kind=='full'
    names=['discover','-s','tests','-v'] if full else [
        'tests.test_'+v for v in dict.fromkeys((BASE+' '+SETS.get(kind,'')).split())]
    use=permit and not full and not os.environ.get('CI') and not os.environ.get('GITHUB_ACTIONS')
    if use:
        key=stamp(ROOT,kind,names)
        path=ROOT/'.local'/'regression'/(kind+'.sha256')
        if any(p.is_symlink() for p in (ROOT/'.local',path.parent,path)):
            raise ValueError('Нет доверенного каталога для локальной отметки')
        if path.is_file() and path.stat().st_size==65 and path.read_bytes()==(key+'\n').encode():
            print('Использована предыдущая локальная проверка',kind,key)
            return 0
    result=subprocess.run([sys.executable,'-B','-m','unittest',*names],cwd=ROOT)
    if use and not result.returncode and key==stamp(ROOT,kind,names):
        path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
        path.write_text(key+'\n',encoding='ascii')
    return result.returncode

if __name__=='__main__':
    cli=argparse.ArgumentParser(description='Локальная проверка изменений Импорт PRO')
    cli.add_argument('group',choices=['quick',*SETS,'full'],default='quick',nargs='?')
    cli.add_argument('--reuse',action='store_true',help='Только локально, только для неизменившихся входных файлов')
    args=cli.parse_args()
    sys.exit(run(args.group,args.reuse))
