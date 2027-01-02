"""Manual comparison of access to four public HTTPS entry points.

The runner never downloads the release store. No file, timestamp, grant, approval,
or status from this check can enter a release. A working first page only proves
a path for the ordinary daily reader to try.
"""
from __future__ import annotations
import io
import os
import time
import urllib.error

from . import dailylog, observer, service_health, sources
from .core import Refuse, require, sha, today

REFERENCE='0001202203070001'
PDF_HASH='1fbd260b00e3cb598aefe0fb305f77a60b3e1d9b9a3f26764c7a0c64b8d5426f'
CAP=8_000_000
WAIT=18
SECTIONS=('classification','tax','gov','documents')
SUCCESS={'classification':'Прочитан указатель сборников',
         'tax':'Прочитана первая страница законов',
         'gov':'Прочитана первая страница актов',
         'documents':'Совпал один контрольный PDF'}


def inputs(day):
    government,tax=sources.national_window(day)
    return {
        'classification':sources.URLS['customs'],
        'tax':sources.russian_index_url('tax',tax,day,1),
        'gov':sources.russian_index_url('gov',government,day,1),
        'documents':observer.cross.FILES+REFERENCE,
    }


def validate(key,stamp,raw):
    require(isinstance(raw,bytes) and 0<len(raw)<=CAP,'Неполный ответ')
    if key=='classification':
        require(sources.fts_index(raw),'Не найдены ссылки на сборники ФТС')
    elif key=='documents':
        require(sha(raw)==PDF_HASH,'Контрольный файл отличается')
    else:
        require(key in ('tax','gov'),'Другой раздел')
        start=sources.national_window(stamp)[int(key=='tax')]

        # The real parser must accept the whole first page. Stop precisely
        # when it asks for a second page, without making additional requests.
        class MorePages(Exception):
            pass

        class FirstPage:
            consumed=False

            def get(self,url):
                if self.consumed:
                    require(url==sources.russian_index_url(key,start,stamp,2),'Неверная страница')
                    raise MorePages()
                require(url==sources.russian_index_url(key,start,stamp,1),'Неверный раздел')
                self.consumed=True
                return io.BytesIO(raw)

        try:
            require(sources.russian_publications(FirstPage(),start,stamp,key),'Пустой ответ')
        except MorePages:
            pass


def compare(stamp,fetch=observer._get,pause=time.sleep,clock=time.monotonic):
    def one(key,url):
        start=clock()
        try:
            raw=fetch(url,WAIT,CAP)
            validate(key,stamp,raw)
            label=SUCCESS[key]
        except urllib.error.HTTPError as exc:
            label=f'HTTP {exc.code}' if type(exc.code) is int and 300<=exc.code<=599 else 'Ошибка HTTP'
        except (Refuse,ValueError,TypeError,KeyError,UnicodeError):
            label=service_health.LABEL['content']
        except Exception as exc:
            label=service_health.LABEL[service_health.classify(exc)]
        return label,round(max(0,clock()-start),1)

    return observer.timed_probes(inputs(stamp),one,pause=pause)


def main():
    name=os.environ.get('RUNNER_OS','')
    require(name in ('Linux','macOS') and os.environ.get('GITHUB_EVENT_NAME')=='workflow_dispatch'
            and os.environ.get('GITHUB_REPOSITORY')=='sochinecpo-ctrl/import-pro-data'
            and os.environ.get('GITHUB_REF')=='refs/heads/main','Только ручная проверка проекта')
    stamp=today()
    rows=compare(stamp)
    lines=[f'### Доступ к источникам с {name} · {stamp} по Москве','',
           '| Раздел | Ответ сервера | Секунды |','|---|---|---:|']
    for k in SECTIONS:
        result,seconds=rows[k]
        lines.append(f'| {dailylog.TITLES[k]} | {result} | {seconds:.1f} |')
    lines.extend(('', 'Проверены только точки входа и один файл. Полноту источников и ставки проверяет основное задание. Расчётная база не изменялась.',''))
    body='\n'.join(lines)
    print(body,flush=True)
    with open(os.environ['GITHUB_STEP_SUMMARY'],'a',encoding='utf-8') as f:
        f.write(body)


if __name__=='__main__':
    main()
