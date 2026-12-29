"""Fixed, read-only comparison of four tax publications dated 28 December 2026.

First compare the full title and expected PDF bytes from two separate checks
of the same portal. Separately compare number, signature date and title with
the Parliamentary Gazette over HTTPS. Where a dated title agrees, verify the file
against the fixed portal checksum. The three outcomes do not confer authority.
Only the number of an already identified document can be used for a request.
"""
from __future__ import annotations

from .core import digest, require, sha

# Portal title hash, size, portal PDF hash, law number, Gazette title hash.
PINS = {
    '0001202612280022': ['927ef9b4f89d1a8aaeebafaa65f5b4c79dd447c59dc04a9ee17638d0fed8017e', 2593004,
                         '6eb26790d28003a1ffa87375c3ecc7d886b0fd94a73230323dae491094b85107',
                         '414', '03450c1d84b644bfba57ca9ea9a9e40f4951da69ad07e74f7b58007c0a6cdd7d'],
    '0001202612280030': ['a911ff82ad11c93ad29d3c0b45de8d17eb0d96b54196a68051b5138503ca5566', 290877,
                         '6ee8237acc1b09b037d63b5f2e84e9e7315cba364b06dafc892ac47d484e5fe6',
                         '418', 'c78e11dba7ebfc95ebad6bef3505b8df58deb2001706dd24b3bcd51a42e54b3a'],
    '0001202612280033': ['42e679cfdf9cd9ef3bb081430e4d26f5804852b5d1bae55bf2d5d7858787db1d', 2036464,
                         '4ad379d1935488bda4f2382f7985b283f4dff50b493396df348622a33867810f',
                         '421', 'b5a7c6dcd270e1c0320805414a47256b01e6320920fad248596a3a095f9065d4'],
    '0001202612280113': ['72572770ad43236268f63e004342749f03394b3a52e88fc9e5e2d10647a7964e', 109547,
                         '200a99c0d56c0d822f1eb3aa1571ad9e950e908a27b874eb826034712a988c8a',
                         '449', '5e0633db413577092a948e0a37ba72f77dbabf91a1d086bb4568b032e1faa2b0'],
}
LOCK = '02327c8bb4862c89db79335cbe4282c2db3cfc7591de3bbe6a543f7eb3f48bd6'
SIGNED = '2026-12-28'
BAD = 'Не подтверждена сверка декабрьских налоговых законов'


def locked():
    require(digest(PINS)==LOCK,BAD)
    return PINS


def selected(section):
    return sorted(locked().keys() & set((section or {}).get('sample',())))


def observe(titles, section, obtain):
    """Only approved URLs, never a title or link derived from remote text."""
    from . import portal
    data={}
    for key in selected(section):
        h=titles[key][0]
        target=PINS[key]
        size=0
        checksum=None
        if h==target[0]:
            try:
                b=obtain(portal.DOC+key,target[1])
                require(type(b)is bytes and 0<len(b)<=target[1],BAD)
                size=len(b)
                checksum=sha(b)
            except Exception:
                pass
        data[key]=[h,size,checksum]
    return data


def compare(observation, section, titles=None):
    from . import portal
    wanted=selected(section)
    require(wanted and type(observation)is dict and set(observation)==set(wanted),BAD)
    ratings={}
    for k in wanted:
        expected=PINS[k]
        row=observation[k]
        require(type(row)is list and len(row)==3 and portal.valid_hash(row[0]) and
                (titles is None or row[0]==titles[k][0]),BAD)
        head,size,file=row
        require(portal.num(size,0,expected[1]) and
                (portal.valid_hash(file) if size else file is None) and
                (file!=expected[2] or size==expected[1]),BAD)
        if head!=expected[0]:
            require(not size,BAD)
            ratings[k]='title'
        elif size==0:
            ratings[k]='unread'
        elif file!=expected[2]:
            ratings[k]='different'
        else:
            ratings[k]='same'
    return ratings


def gazette(key, info):
    target=locked()[key]
    index=info['index'] or info.get('subset')
    if not index or not index['start']<=SIGNED<=index['newest']:
        return 'waiting'
    found=[v for v in index['tax'] if v[0][:4]==SIGNED[:4] and v[1]==target[3]]
    if not found:
        return 'waiting' if 'subset'in info else 'missing'
    if len(found)!=1 or found[0][:3]!=[SIGNED,target[3],target[4]]:
        return 'different'
    return 'same'


def print_queue(info):
    """Only the four already known laws. No remote URL, only the printed numeric document ID."""
    targets={}
    for k,pin in sorted(locked().items()):
        if gazette(k,info)=='same':
            ref=next(row[3] for row in (info['index'] or info['subset'])['tax'] if row[:3]==[SIGNED,pin[3],pin[4]])
            require(type(ref)is int and 1<=ref<=99999999,BAD)
            targets[k]=ref
    return targets


def print_states(info):
    return {k:'unread' if row['fault'] or not row['sha256'] else
             'same' if row['sha256']==PINS[k][2] else 'different' for k,row in info.get('prints',{}).items()}


def summary(portal,info):
    if 'taxCopies' not in portal:
        return {}
    current=compare(portal['taxCopies'],portal['sections']['tax'])
    papers=print_states(info)
    return {k:[v,gazette(k,info)]+([papers[k]] if k in papers else []) for k,v in current.items()}


def details(portal,info):
    copies={'same':'копия совпала', 'different':'копия отличается', 'unread':'файл не получен', 'title':'расходится название'}
    gaz={'waiting':'период ещё не подтверждён', 'missing':'нет совпадения по номеру', 'different':'реквизиты различаются', 'same':'номер, дата и название совпали'}
    texts={'same':'PDF совпал с архивом портала до байта','different':'PDF отличается от архивного', 'unread':'нет PDF для сравнения'}
    return ['№ '+PINS[k][3]+'-ФЗ · '+copies[local]+' по HTTP. «Парламентская газета» · '+gaz[alt]+
            ('. По HTTPS '+texts[more[0]] if more else '')+'. Без изменения ставки.'
            for k,(local,alt,*more) in summary(portal,info).items()]
