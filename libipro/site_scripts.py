"""Compile the exact classic scripts in the fixed calculator template and Pages bundle.
No text from the programmes is evaluated. No package installation or network access.
"""
import os
import subprocess
from html.parser import HTMLParser
from .core import require, Refuse

FAIL='Не удалось проверить сценарии страницы'
# The JS mode is Script rather than CommonJS (top-level returns must fail).
# Node only sees source as stdin. The VM is never asked to run any bytecode.
CHECK="""const {Script}=require('node:vm')
try { new Script(require('node:fs').readFileSync(0,'utf8'),{displayErrors:false}) }
catch { process.exitCode=1 }"""
HOME=('check58','','','','refData31','','') # two libraries + calculator before reference data
# In JS the string "<script>" can occur in a library. Let the parser track raw elements.
ASSETS=tuple('asset58_'+x for x in 'ocr wasm eng rus chi_sim pdf kit normal bold film'.split())
REF=('refData31','iproSourceReceipt')

class Blocks(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.ids=[]
        self.sources=[]
        self.block=None
    def handle_starttag(self,name,attrs):
        if name!='script':return
        require(self.block is None,FAIL)
        info=dict(attrs)
        key=info.get('id','')
        expected={'id':key} if key else {}
        if key in REF:expected['type']='application/json'
        if key in ASSETS:expected['type']='application/octet-stream'
        require(info==expected and len(attrs)==len(info),FAIL)
        self.ids.append(key)
        self.block=[]
    def handle_data(self,text):
        if self.block is not None:self.block.append(text)
    def handle_endtag(self,name):
        if name!='script':return
        require(self.block is not None,FAIL)
        s=''.join(self.block)
        require(bool(s.strip()),FAIL)
        if self.ids[-1] not in REF+ASSETS:self.sources.append(s.encode('utf8'))
        self.block=None

def syntax(scripts):
    require(type(scripts)is list and 1<=len(scripts)<=8,FAIL)
    for n,body in enumerate(scripts,1):
        require(type(body)is bytes and 0<len(body)<16_000_000 and body.strip(),FAIL)
        try:
            body.decode('utf8')
            result=subprocess.run(['node','-e',CHECK],input=body,timeout=25,
                                  env={'PATH':os.environ.get('PATH',os.defpath)},
                                  stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        except (OSError,ValueError,subprocess.TimeoutExpired):
            raise Refuse(FAIL+' · проверьте Node.js и кодировку')from None
        require(result.returncode==0,FAIL+' · блок '+str(n))
    return len(scripts)

def page(html,kind):
    require(type(html)is bytes and 0<len(html)<49_000_000,FAIL)
    parser=Blocks()
    try:
        parser.feed(html.decode('utf8'))
        parser.close()
    except (UnicodeError,AssertionError):raise Refuse(FAIL)from None
    base=HOME+ASSETS
    layout={'home':base+('iproSourceReceipt','iproSourceDisplay'),'template':base,'status':('',)}
    require(kind in layout and tuple(parser.ids)==layout[kind] and parser.block is None,FAIL)
    return syntax(parser.sources)

def _local_html(root,folder):
    # Only the already reconstructed single public member. Do not use extractall.
    from . import portable as a
    from .core import P, put
    from zipfile import ZipFile, BadZipFile, ZIP_DEFLATED
    file=root/'site'/a.FILE
    require(not file.is_symlink(),a.FAIL)
    if not file.exists():return []
    require(file.is_file()and 0<file.stat().st_size<a.MAX_ZIP,a.FAIL)
    try:
        with ZipFile(file)as z:
            require(z.namelist()==[a.MEMBER]and not z.comment,a.FAIL)
            m=z.infolist()[0]
            require(m.compress_type==ZIP_DEFLATED and 0<m.file_size<a.MAX_HTML and
                    not(m.flag_bits or m.extra or m.comment or m.header_offset),a.FAIL)
            body=z.read(m)
            require(len(body)==m.file_size and a.as_zip(body)==file.read_bytes(),a.FAIL)
    except (OSError,BadZipFile,RuntimeError,NotImplementedError)as e:raise Refuse(a.FAIL)from e
    target=P(folder).resolve()/a.MEMBER
    put(target,body,immutable=True,private=True)
    return [str(target)]

def check_browser(root,pin,timeout=120):
    """Verify the demo and the source report offline, before committing the journal."""
    from .core import read, decode
    envkeys=('PATH','HOME','USER','LANG','TMPDIR','PLAYWRIGHT_BROWSERS_PATH','SystemRoot','TEMP')
    expected=read(root/'ci/expected-demo.json')
    code=root/'ci/check-site.cjs'
    require(code.is_file() and not code.is_symlink() and set(expected)=={'goods','totals','date'}and
            expected['goods']==100 and len(expected['totals'])==3,FAIL)
    env={k:os.environ[k]for k in envkeys if k in os.environ}
    try:
        from tempfile import TemporaryDirectory
        with TemporaryDirectory()as folder:
            args=_local_html(root,folder)
            p=subprocess.run(['node',str(code),pin,*args],env=env,cwd=root,timeout=timeout,capture_output=True)
    except (OSError,subprocess.TimeoutExpired):
        raise Refuse('Браузерная проверка выпуска прервана')from None
    steps={b'browser':'запуск Chromium и версия Playwright',b'files':'состав файлов',b'load':'запуск страницы',b'invoice':'пример инвойса',
           b'expenses':'расходы и предупреждение о дате',b'totals':'итоги примера',b'status':'журнал проверки',
           b'documents':'сверка документов и читаемость на узком экране',
           b'download':'скачивание автономной копии',b'offline':'открытие программы без интернета'}
    require(p.returncode==0 and 0<len(p.stdout)<400,
            'Браузерная проверка не пройдена · '+steps.get(p.stderr.strip(),'проверьте запуск Chromium'))
    try:
        data=decode(p.stdout)
    except (ValueError,TypeError):raise Refuse(FAIL)from None
    want=dict(pin=pin,widths=[375,1280],goods=expected['goods'],totals=expected['totals'],complete=2,bad=0)
    require(data==want and type(data['bad'])is int,FAIL)
    return data

def verify(root,pin,update):
    from .distribute import seal_files
    site=root/'site'
    n=page((site/'index.html').read_bytes(),'home')
    m=page((site/'status.html').read_bytes(),'status')
    require(n==7 and m==1,FAIL)
    title=f'Код страниц прошёл проверку синтаксиса · {n} + {m} блоков.'
    if update:
        q=check_browser(root,pin)
        amounts=' / '.join(v.replace('.',',') for v in q['totals'])
        title+=f" В Chromium при ширине 375 и 1280 проверены доступность итога и журнал. Эталон на {q['goods']} товаров проверен отдельно на неизменной контрольной сборке. Платежи, бюджет и себестоимость в рублях · {amounts}."
        if (site/'import-pro.zip').is_file():
            title+=' Проверены загрузка ZIP, запуск без сети и запрет итогов в автономной копии.'
    require(pin==seal_files(site,verify=True)['sha256'],FAIL)
    from . import predeploy
    predeploy.check(root,pin)
    return title+' Повторное чтение сайта и статуса без сторонних библиотек проверено до публикации.'
