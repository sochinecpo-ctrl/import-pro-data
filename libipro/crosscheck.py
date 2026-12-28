"""Archival receipts and an independent comparison against the current EAEU publication.
No alternate source in this module can sign a tariff release or update any financial data.
"""
from __future__ import annotations
from collections import Counter
from .core import P, ROOT, sha, checksum, day, digest, require, read, re, Refuse

ANCHOR = ROOT / 'data/rf-reference.json'
PIN = '14531c05d71f570c610cbb59dd4596490dceb54c0cf4b24a78fceed6952ff439'
ORIGINAL = 'fef676dc71964c50967f68896fe6edca2b0bc19eec2be9f3eb6eb51d4f8161ab'
FILES = 'https://publication.pravo.gov.ru/file/pdf?eoNumber='

def reference():
    require(ANCHOR.is_file() and not ANCHOR.is_symlink() and checksum(ANCHOR)==PIN,
            'Изменена опись проверенных материалов РФ')
    ref = read(ANCHOR)
    require(ref['source']==ORIGINAL and ref['version']==1,'Опись относится к другой базе')
    return ref

def rows_summary(rows):
    # Use the parsed, whitespace-normalised cell values without stripping units,
    # punctuation, letter case or the last part of long descriptions. Count duplicates.
    arr = []
    for k, desc, basis in rows:
        require(isinstance(k,str) and re.fullmatch('[0-9]{10}',k) and isinstance(desc,str) and
                len(desc)>5 and isinstance(basis,str),'Неполная запись решения')
        arr.append((k,desc,basis))
    require(arr,'Нет российских решений')
    return dict(rows=len(arr),distinct=len(set(arr)),codes=len({v[0]for v in arr}),
                missingBasis=sum(1 for v in arr if not v[2]),fingerprint=digest(sorted(arr)))

def russian_practice(ns, at, book, ref):
    """A byte receipt for an XLS and an EEC table comparison are different facts."""
    require(day(at)==ns['days'][-1] and ns['version']==1,'Устаревшее наблюдение НСИ')
    month = max(book['sources'])
    proof = ref['books'].get(month)
    require(proof and book['sources'][month]['sha']==proof['sha256'] and
            book['months'][month]['rows']==proof['rows'],'Нет описи для версии ФТС')
    view = ns['editions'][at]
    seen = set()
    held = sum(1 for row in view['quarantine'] if row[2]=='RU')
    rows = []
    for i in view['records']:
        require(type(i)is int and 0<=i<len(ns['cases']),'Неверная ссылка в практику')
        key,k,_,country,j,starts,ends = ns['cases'][i]
        if country!='RU':continue
        require(key not in seen and day(starts)<=at<=day(ends) and type(j)is int and
                0<=j<len(ns['texts']),'Повтор или недействительная запись НСИ')
        seen.add(key)
        desc,why = ns['texts'][j]
        rows.append((k,desc,why))
    stat=rows_summary(rows)
    require(stat['rows']==ns['scope'][at]['scope']['RU'],'Не подтверждено число решений РФ')
    return dict(**stat,held=held,month=month,
                equal=held==0 and all(proof[k]==v for k,v in stat.items()))

def exact_file(path, expected):
    require(path.is_file() and not path.is_symlink() and
            0<path.stat().st_size<=50_000_000 and checksum(path)==expected,
            'Не хватает исходного файла или изменена контрольная сумма')

def build_reference(xls, pdf):
    """Offline only. Require all source files and rebuild every occurrence from the original books."""
    from .sources import fts_xls, ft_index
    from .fts_links import locations
    from .tariff import check_pdf
    from pypdf import PdfReader
    base=read(ROOT/'data/embedded.json.gz')
    require(digest(base)==ORIGINAL,'Другая исходная редакция')
    book=base['classification']
    require(book==read(ROOT/'data/fts.json.gz'),'Сведения ФТС не из исходного выпуска')
    books={};sheets={}
    for month, origin in sorted(book['sources'].items()):
        path=P(xls)/(month+'.xls')
        exact_file(path,origin['sha'])
        require(path.stat().st_size==origin['size'],'Изменился размер сборника')
        sheet=fts_xls(path.read_bytes())
        require(all(v[2]=='RU' for v in sheet),'Не российский сборник')
        sheets[month]=sheet
        books[month]=dict(sha256=origin['sha'],bytes=origin['size'],
                          **rows_summary((c,t,w or '')for c,t,a,w,r in sheet))
    require(ft_index(sheets)=={k:v for k,v in book.items()if k!='sources'} and
            locations(sheets,book)==read(ROOT/'data/fts-lines.json.gz'),'Изменился состав сборника')
    files={}
    for d in base['documents'].values():
        if d.get('verification')!='file' or not (d.get('evidence') or '').startswith(FILES):continue
        num = d['evidence'][len(FILES):]
        require(re.fullmatch('[0-9]{16}', num) and num not in files and
                d['url']=='https://publication.pravo.gov.ru/document/'+num,
                'Номер акта или ссылка не прошли проверку')
        path=P(pdf)/(num+'.pdf')
        exact_file(path,d['sha256']);check_pdf(path)
        doc=PdfReader(path)
        require(not doc.is_encrypted and len(doc.pages)>0,'Не удалось прочитать PDF')
        for page in doc.pages:
            require(page.mediabox.width>0 and page.mediabox.height>0,'Повреждена геометрия страницы')
        files[num]=dict(bytes=path.stat().st_size,sha256=d['sha256'],pages=len(doc.pages),
                        checkedOn=day(d['checkedOn']))
    require(len(files)==34 and len({v['sha256']for v in files.values()})==34 and len(books)==3,
            'Архив РФ неполон')
    locks=read(ROOT/'data/published-locks.json.gz')
    require(locks['asOf']==base['asOf'],'Другая дата списка актов')
    titles={}
    for k in ('tax','gov'):
        items=locks['rf'][k]
        require(items and all(re.fullmatch('[0-9]{16}',n) and re.fullmatch('[a-f0-9]{64}',h)
                              for n,h in items.items()),'Неверные данные каталога актов')
        titles[k]=dict(rows=len(items),fingerprint=digest(items))
    return dict(version=1,source=ORIGINAL,asOf=base['asOf'],books=books,pdf=files,titles=titles)

def verify_archive(xls, pdf):
    ref=reference()
    require(build_reference(xls,pdf)==ref,'Архив не совпадает с описью')
    return dict(edition=ref['asOf'],pdf=len(ref['pdf']),pages=sum(v['pages'] for v in ref['pdf'].values()),
                books=len(ref['books']),rows=sum(v['rows'] for v in ref['books'].values()),pin=PIN)

if __name__=='__main__':
    import argparse
    from .core import text
    cli=argparse.ArgumentParser(description='Проверить сохранённые PDF и XLS. Проверка без сети.')
    cli.add_argument('--xls',required=True,type=P)
    cli.add_argument('--pdf',required=True,type=P)
    args=cli.parse_args()
    print(text(verify_archive(args.xls,args.pdf)))
