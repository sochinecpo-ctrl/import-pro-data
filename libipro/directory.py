"""Opt-in, read-only public directory. No input documents, prices or rates.

Example: python -B -m libipro.directory --reference --code 0101210000
The browser and CLI emit the same offline snapshot. An exported file
does not establish eligibility for a calculation, even on its issue day.
"""
import re
import sys

from .core import P, ROOT, Refuse, read, require, text
from .ledger import reconstruct
from .printed import extract
from .release import Store

_BAD='Справочник не прошёл проверку. Откройте проверенную редакцию.'
_MODE='Для чтения справочника укажите --reference.'
_USAGE='python -B -m libipro.directory --reference [--code 0000000000]'


def _entries(table):
    """Allowlist two fields. No arbitrary search text or contextual data."""
    result=[]
    for key in sorted(table):
        require(re.fullmatch('[0-9]{10}',key) is not None, _BAD)
        name=table[key][0]
        require(type(name) is str and name.strip() and '\0' not in name,_BAD)
        result.append(dict(code=key,name=name.replace(' › ',' 🠺 ')))
    return result


def directory(*, reference=False, code=None):
    require(reference is True,_MODE)
    require(code is None or type(code) is str and re.fullmatch('[0-9]{10}',code),_USAGE)
    store=Store(ROOT/'state')
    manifest=store.current()
    require(manifest and store.verify_feed(manifest),_BAD)
    db=reconstruct(store.pub,manifest)
    require(manifest['date']==db['asOf'] and len(db['items'])==manifest['codes'],_BAD)
    records=extract(db)
    if code is not None:
        require(code in records,'В этой редакции код не найден. Проверьте номер и дату.')
        records={code:records[code]}
    entries=_entries(records)
    spec=read(P(__file__).with_name('registry.json'))['directory']
    require(set(spec)=={'schema','kind','archive','fields','note'} and
            set(spec['fields'])=={'code','name'} and spec['archive'] is True and
            spec['kind']=='reference-only' and entries and store.current()==manifest,_BAD)
    return dict(spec,date=db['asOf'],count=len(entries),entries=entries)


def cli(args):
    if args in (['--help'],['-h']):
        print(_USAGE)
        return 0
    if not (args==['--reference'] or len(args)==3 and args[:2]==['--reference','--code']):
        print(_USAGE,file=sys.stderr)
        return 2
    # Never echo rejected arguments, paths, payloads or partial data.
    if len(args)==3 and not re.fullmatch('[0-9]{10}',args[2]):
        print(_USAGE,file=sys.stderr)
        return 2
    try:
        response=directory(reference=True,code=args[2] if len(args)==3 else None)
        sys.stdout.buffer.write((text(response)+'\n').encode('utf-8'))
        return 0
    except Exception:
        print('Не удалось подтвердить запись. Проверьте код и редакцию справочника.',file=sys.stderr)
        return 1


if __name__=='__main__':
    raise SystemExit(cli(sys.argv[1:]))
