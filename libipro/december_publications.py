"""Read-only supplement for publications of 29–31 December 2026.

The two digests on each row describe an observed title and file, NOT approval.
Only local editorial notes and exact page references may go to the UI.
All checks leave payments, origin, edition and legal validity unchanged.
"""
import re
from .core import P, day, decode, digest, raw, require, sha
from . import portal as p

FIRST_DAY = '2027-01-02'
LAST_PUBLICATION = '2026-12-31'
EXTRA = 120
PRIORITY = 14
PIN = '981b6d97af44d2dc9d08e710903571d8efa01a3a48fdd739652b51b3959d68dd'
FULL_LOCK = '871e8e89150fd565a4c0b14e71569e096fe1631d6f85be82906e52c9b88a2504'
TABLE = '10148319e1ca2da2e33786d539ebcd653aaa63e7053b178ea9ff484ae95a93e5'
ANNEX = '0001202612290043'
INDEX_ONLY = '0001202612310085'
ERROR = 'Не подтверждена локальная подборка за 29–31 декабря'
NUMBER = re.compile(r'[1-9][0-9]{0,4}(?:-р)?')
ITEM = re.compile(r'[0-9]{10}')
HIGHLIGHTS = (ANNEX, '0001202612310122', '0001202612310076', '0001202612310088', '0001202612310077')


def read_list(data):
    require(type(data) is bytes and 0 < len(data) < 55000 and sha(data) == PIN, ERROR)
    require(not any(token in data.lower() for token in
                    (b'<', b'>', b'@', b'\\', b'http:', b'https:', b'\x60', b'\r', b'\xe2\x80\xa8', b'\xe2\x80\xa9')), ERROR)
    obj = decode(data)
    p.fields(obj, 'rows position')
    records = obj['rows']
    require(type(records) is list and len(records) == EXTRA, ERROR)
    pins, public, numbers = {}, [], set()
    for r in records:
        require(type(r) is list and len(r) == 15 and all(type(r[j]) is str for j in (0,1,2,5,6,7,8,9)), ERROR)
        key, no, signed, kind, page, level, topic, why, note, alias, jan, title, pdf, size, pages = r
        require('2026-12-29' <= p.stamp(key) <= LAST_PUBLICATION and key not in pins and
                NUMBER.fullmatch(no) and no not in numbers and '2026-12-01' <= day(signed) <= p.stamp(key), ERROR)
        require(p.num(kind,0,3) and p.num(jan,0,1) and p.num(pages,1,859) and p.num(page,1,pages) and
                p.num(size,1,142876300) and (size > p.HARD) == (key == INDEX_ONLY), ERROR)
        require(level in ('P','I','C') and (level == 'P') == bool(why) and
                12 <= len(topic) <= 160 and max(map(len,(why,note,alias))) <= 240 and
                all(s.isprintable() for s in (topic,why,note,alias)), ERROR)
        require(p.valid_hash(title) and p.valid_hash(pdf) and title != pdf, ERROR)
        pins[key] = [title,pdf,size,pages,int(level == 'P')]
        public.append(r[:11])
        numbers.add(no)
    require(sum(item[4] for item in pins.values()) == PRIORITY and all(k in pins and pins[k][4] for k in HIGHLIGHTS)
            and INDEX_ONLY in pins and not pins[INDEX_ONLY][4], ERROR)
    require(sum(item[3] for item in pins.values()) == 1540 and sum(item[2] for item in pins.values()) == 269546422, ERROR)
    # The 0603 row (except 0603 90 000 0) and its separate exception
    # were expanded only against the sealed edition of 21 December.
    positions = obj['position']
    require([(r[0],r[1],r[2]) for r in public if r[1] == '1807' or r[0] == ANNEX] ==
            [(ANNEX,'1807','2026-12-26')] and pins[ANNEX][3] == 13, ERROR)
    require(type(positions) is list and len(positions) == 26 and digest(positions) == TABLE, ERROR)
    used = set()
    for row in positions:
        require(type(row) is list and len(row) == 3, ERROR)
        page, label, codes = row
        require(p.num(page,2,13) and type(label) is str and label.isprintable() and 4 <= len(label) <= 84 and
                type(codes) is list and 1 <= len(codes) <= 9, ERROR)
        for key in codes:
            require(type(key) is str and ITEM.fullmatch(key) and key not in used, ERROR)
            used.add(key)
    require(len(used) == 85, ERROR)
    return pins, public, positions


def data():
    src = P(__file__).with_name('december-publications.json')
    require(src.is_file() and not src.is_symlink() and 0 < src.stat().st_size < 55000, ERROR)
    return read_list(src.read_bytes())


def navigation(legacy):
    """Small separate appendix. Do not ship remote text or body hashes as script."""
    _, rows, positions = data()
    require(all(i[0] != j[0] and i[1] != j[1] for i in rows for j in legacy), ERROR)
    new = raw(dict(rows=rows, pages=positions))
    require(len(new) < 32000, ERROR)
    return new
