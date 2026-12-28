"""Secondary signal only. Verify article references and titles against a fixed signed-off inventory.
A partial period in the printed weekly journal is never a replacement for the publication portal.
"""
from __future__ import annotations
import os,subprocess
from .core import ROOT,decode,read,digest,require,re,day,sha,Refuse,gzip
from . import federal

ISSUE='https://www.szrf.ru/'
MONTHS=('января февраля марта апреля мая июня июля августа сентября октября ноября декабря').split()
LABEL=re.compile(r'№ ([1-9]\d?) от ([1-9]|[12]\d|3[01]) ([а-яё]+) (20[0-9]{2}) г\.(?: \(Част[ьи] [IVX—–-]{1,12}\))?')
TITLE=re.compile(r'(Постановление|Распоряжение) Правительства Российской Федерации от (\d{2}\.\d{2}\.\d{4}) № (\S+) ?(.*)')
COUNTS='number parts pieces total paired noTitle same review'.split()
def archive():
    """Recover only verified public text. All other HTML is ignored."""
    from .sources import dom,label,iso
    locks=read(ROOT/'data/published-locks.json.gz')['rf']['gov']
    seen=set();rows={}
    for i in range(2,8):
        data=gzip.decompress((ROOT/f'tests/fixtures/publication-{i}.html.gz').read_bytes())
        for el in dom(data).xpath('//a[contains(concat(" ",normalize-space(@class)," ")," documents-item-name ")]'):
            n=re.fullmatch(r'/document/([0-9]{16})',el.get('href') or '')
            text=label(el);g=TITLE.fullmatch(text)
            require(n and g and n[1]not in seen and sha(text.encode())==locks.get(n[1]),'Не подтверждена опорная карточка РФ')
            key=(g[1],g[3],iso(g[2]))
            require(key not in rows,'Повтор в описи РФ')
            seen.add(n[1])
            # Outer quotes from the publisher may be nested. Never collapse a missing
            # final closing quote into an exact title match.
            title=federal.shape(g[4])
            rows[key]=title[1:-1]if title.startswith('"')and title.endswith('"')else title
    require(seen==set(locks)and len(seen)==1093,'Неполный указатель российского портала')
    return rows
def analysis(batches,at,known):
    from .sources import iso
    require(type(batches)is list and 1<=len(batches)<=6,'Количество частей выпуска')
    seen=set();articles=set();titles=set();counter=0;readings={}
    stamp=None;headline=None
    same=no_title=review=paired=0
    for part in batches:
        require(type(part)is dict and set(part)=={'title','n','pages'} and type(part['title'])is str,'Неизвестные поля выпуска')
        title=part['title']
        lead=LABEL.fullmatch(title)
        require(lead and title not in titles and lead[3]in MONTHS,'Изменён номер или дата выпуска')
        titles.add(title)
        date=day(f'{lead[4]}-{MONTHS.index(lead[3])+1:02d}-{int(lead[2]):02d}')
        key=int(lead[1]),date
        require((stamp is None or stamp==key)and date<=day(at) and key[0]<=54,'Дата или номер не совпадают')
        stamp=key
        n=part['n'];pages=part['pages']
        require(type(n)is int and 0<=n<=999 and type(pages)is list and len(pages)==(n+49)//50,'Не хватает страниц выпуска')
        before=0
        for i,pg in enumerate(pages):
            counter+=1
            require(type(pg)is list and len(pg)==min(n-i*50,50),'Неполная страница выпуска')
            for row in pg:
                require(type(row)is list and len(row)==5,'Строка раздела IV')
                kind,dte,num,caption,article=row
                require(kind in ('Распоряжение','Постановление')and type(num)is str and
                        re.fullmatch(r'[1-9][0-9]{0,5}'+('-р' if kind=='Распоряжение'else''),num)
                        and type(caption)is str and len(caption)<=14000 and
                        type(article)is int and before<article<=999999 and article not in articles,
                        'Номер акта, вид, статья или порядок не подтверждены')
                signed=iso(dte)
                k=kind,num,signed
                require(k not in seen and signed<=date,'Повтор или дата после выпуска')
                before=article;articles.add(article);seen.add(k)
                name=federal.shape(caption)
                readings[str(article)]=[kind,num,signed,sha(name.encode())]
                if k in known:
                    paired+=1
                    if not name or not known[k]:no_title+=1
                    elif name==known[k]:same+=1
                    else:review+=1
    require(articles and stamp,'Пустое оглавление')
    return dict(number=stamp[0],date=stamp[1],parts=len(titles),pieces=counter,total=len(articles),
                paired=paired,noTitle=no_title,same=same,review=review,receipt=digest([sorted(titles),readings]))
def inspect():
    allow=('PATH','HOME','USER','LANG','TMPDIR','PLAYWRIGHT_BROWSERS_PATH','IMPORT_CHROME','IMPORT_PLAYWRIGHT_CORE','SystemRoot','TEMP')
    child=subprocess.run(['node',str(ROOT/'ci/read-weekly.cjs')],capture_output=True,cwd=ROOT,
                         env={k:os.environ[k]for k in allow if k in os.environ},timeout=79)
    require(child.returncode==0 and 0<len(child.stdout)<2_000_000,'Не прочитан выпуск')
    return decode(child.stdout)
def signal(steps,at,reader=inspect):
    if steps['gov']['state']=='ok':return None
    try:return analysis(reader(),at,archive())
    except Exception:
        # Do not turn a broken auxiliary source into a positive or a replacement for a primary.
        return {'unavailable':True}
def validate(obj,log):
    """Pure standard-library checks for the sparse deploy job."""
    if log['steps']['gov']['state']=='ok':
        require(obj is None,'Неожиданное резервное наблюдение')
        return
    require(type(obj)is dict,'Нет сводки о выпуске')
    if set(obj)=={'unavailable'}:
        require(obj['unavailable'] is True,'Отказ выпуска отмечен неправильно')
        return
    require(set(obj)==set(COUNTS)|{'date','receipt'}and all(type(obj[k])is int and obj[k]>=0 for k in COUNTS)
            and 1<=obj['number']<=54 and day(obj['date'])<=log['day'] and
            1<=obj['parts']<=6 and 1<=obj['pieces']<=20*obj['parts'] and
            obj['pieces']<=obj['total']<=min(obj['pieces']*50,999*obj['parts'])and
            obj['paired']<=min(1093,obj['total']) and
            obj['noTitle']+obj['same']+obj['review']==obj['paired']and type(obj['receipt'])is str
            and re.fullmatch('[0-9a-f]{64}',obj['receipt']),'Показатели выпуска не прошли проверку')
def summary(x):
    if x is None:return ''
    source=f'[Собрание законодательства РФ]({ISSUE})'
    if x.get('unavailable'):return source+' · нет проверенного оглавления.'
    return (f"{source} № {x['number']} от {x['date']} · в разделе IV актов — {x['total']}. "
            f"В архиве совпало по реквизитам — {x['paired']}. Из них совпало по заголовку — {x['same']}, "
            f"без пары заголовков — {x['noTitle']}, с отличиями — {x['review']}. "
            "Это сведения одного выпуска. Более свежие публикации могут в него не входить.")
