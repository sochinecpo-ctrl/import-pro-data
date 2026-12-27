"""Actual EEC tariff columns plus independent reconstruction of the entire left column."""
from .core import *
from .columns import parse_rows,page_tokens,compare_layout
from .headings import extract9
from html.parser import HTMLParser
import html as htmlmod, logging, pathlib,io,urllib.parse,unicodedata
import pypdf

GROUPS={str(i).zfill(2) for i in range(1,98) if i!=77}
TARIFF='https://eec.eaeunion.org/comission/department/catr/ett/'
def clean(s):return ' '.join(unicodedata.normalize("NFC",s.replace('\u200b','')).split())
def absolute(ref,base=TARIFF):
    u=urllib.parse.urljoin(base,htmlmod.unescape(ref).strip()).split("#")[0]
    return official(urllib.parse.quote(u, safe=':/?=+&@-,_;%()!$*'))
def page_text(raw):
    require(isinstance(raw,bytes) and len(raw)>30,'Пустой ответ HTML')
    try:return raw.decode('utf-8-sig')
    except UnicodeError as exc:raise Refuse('Неизвестная кодировка страницы')from exc
def index(raw):
    src=page_text(raw);found={};foot={}
    from lxml import html
    doc=html.fromstring(src)
    for node in doc.xpath('//a[@href]'):
        h=node.get('href')
        if not h.lower().endswith('.pdf') or not clean(node.text_content()):continue
        path=urllib.parse.unquote(h)
        m=re.search(r'(?:^|/)ru\.(\d{2})_',path)
        if m:
            key=m[1];url=absolute(h)
            require(url.startswith('https://eec.eaeunion.org/'),'Чужая группа ЕТТ')
            require(found.get(key,url)==url,'Разные ссылки для группы '+key)
            found[key]=url
        elif 'римечан' in path:
            k='ett' if 'ЕТТ' in path else 'tn' if 'ТН' in path else ''
            if k:
                anchor=absolute(h)
                require(foot.get(k,anchor)==anchor,'Два файла примечаний '+k)
                foot[k]=anchor
    require(set(found)==GROUPS,'Не совпадает состав групп ЕТТ · '+str(sorted(set(found)^GROUPS)[:7]))
    require(set(foot)=={'ett','tn'},'Отсутствуют примечания ТН ВЭД или ЕТТ')
    return found,foot
def check_pdf(path):
    p=P(path)
    require(300<p.stat().st_size<=50_000_000, 'Неверный размер PDF')
    with p.open('rb') as f:
        require(f.read(5)==b'%PDF-', 'Вместо PDF получен иной формат')
        f.seek(max(0,p.stat().st_size-4096))
        require(b'%%EOF' in f.read(),'Оборванный PDF')
def layout(f):
    check_pdf(f)
    logging.getLogger('pypdf').setLevel(logging.ERROR)
    doc=pypdf.PdfReader(f)
    require(not doc.is_encrypted and 1<=len(doc.pages)<=550,'Неподдерживаемый PDF')
    return [p.extract_text(extraction_mode='layout') for p in doc.pages]
def chapter(group,path):
    require(group in GROUPS,'Номер группы неверен')
    try:
        cols=layout(path)
        coords=list(page_tokens(path))
        rows=parse_rows(group,coords)
        compare_layout(group,cols,rows)
        names=extract9(group,coords,rows)
        require(len(rows) and all(code(k) and k.startswith(group)for k in rows),'Не распознаны коды в группе '+group)
        return {'rows':rows,'catalog9':names}
    except Exception as exc:
        raise Refuse('Группа '+group+' · '+str(exc)[:155])from exc
def notes(path,kind):
    text='\f'.join(layout(path));require(kind in ('tn','ett'),'Тип примечаний')
    hits=list(re.finditer(r'(?:^|[\n\f]) *(\d+) *'+(r'[CС]' if kind=='ett' else '')+r'\)',text));out={}
    for i,x in enumerate(hits):
        y=text[x.end():hits[i+1].start() if i+1<len(hits) else None]
        require(x[1]not in out,'Повтор номера примечания')
        out[x[1]]=[clean(re.sub(r'\f\s*\d+ *\n',' ',y).strip('_ \n')),text[:x.end()].count('\f')+1]
    require(len(out)>=(134 if kind=='ett'else 14),'Неполный документ примечаний')
    return out
def numeric_clause(value):
    """Only parse unambiguous single dated notices. Other wording waits for review."""
    q=re.fullmatch(r'Ставка ввозной таможенной пошлины в размере (\d{1,3}(?:,\d{1,4})?)(?: \(ноль\))? % от таможенной стоимости применяется с (\d\d\.\d\d\.\d{4}) по (\d\d\.\d\d\.\d{4}) включительно\.',clean(value))
    require(q,'Не определён период или формула примечания ЕТТ')
    a,b=[day('-'.join(t.split('.')[::-1])) for t in (q[2],q[3])]
    require(a<=b,'Конец периода раньше начала')
    return [a,b,q[1].replace(',','.')+'%']


