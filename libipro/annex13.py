"""Safety exclusions. Keep the received tariff, restrict its use independently."""
from datetime import date
from pathlib import Path
import re
from .core import require, sha

# EEC Council decision 13 of 30.01.2026, point 1(г),
# annex 4, physical PDF pages 8..10. This is a list of references removed from
# column four. It is NOT a list of codes entitled to a zero rate.
EFFECTIVE = '2026-03-08'
DOC = 'https://docs.eaeunion.org/documents/461/10520/'
PDF = 'https://docs.eaeunion.org/upload/iblock/239/bibsq83msnz2upyzhjcfgifcphya6uz8/Reshenie-Soveta-_-13-ot-30-yanvarya-2026-g.pdf'
FILE_HASH = '33a33d027d2598fd2f24734ead4a6173546314a5cdd0ab482f462c2532b9e185'
LIST_HASH = '2f87a1479d87d67349906068b81646f6eac62169bf1cd624b62b3683ea9d370e'
INK = '3215110000'
INK_DATE = '2026-07-01'
INK_DOC = 'https://docs.eaeunion.org/documents/463/10608/'
INK_OPTIONS = ('3215110001', '3215110002', '3215110009')
CELLULOSE = '3912398500'
WARNING = ('С 08.03.2026 для кода 3912398500 исключена ссылка на примечание 108С. '
           'В таблице ЕЭК она осталась. До сверки основания итог закрыт.')
REVIEW = 'В графе 4 снова указано примечание. Сверьте его с приложением № 4 к решению ЕЭК № 13. Итог закрыт.'
CHANGE = 'С 01.07.2026 код 3215110000 заменён. Выберите код краски по описанию в решении ЕЭК № 43. Итог закрыт.'


def checked_list(data):
    require(sha(data) == LIST_HASH and re.fullmatch(rb'(?:[0-9]{10}\n){328}', data),
            'Нарушена целостность перечня к решению № 13')
    rows = data.decode('ascii').splitlines()
    require(rows == sorted(set(rows)) and CELLULOSE in rows and INK in rows,
            'Проверьте перечень кодов приложения № 4')
    return frozenset(rows)


REMOVED = checked_list(Path(__file__).with_name('annex13.txt').read_bytes())


def identity(key, when):
    code = re.sub(r'[.\s]', '', str(key))
    try:
        if date.fromisoformat(when).isoformat() != when:
            raise ValueError
    except (ValueError, TypeError):
        # Missing or malformed registration date must not imply a historic rate.
        when = None
    return code, when


def reason(key, when, item=None):
    """Only a reviewed rule change may lift a conflict. A manual entry cannot."""
    if key not in REMOVED:
        key = re.sub(r'[.\s]', '', str(key))
        if key not in REMOVED:
            return ''
    key, when = identity(key, when)
    if key == INK and (not when or when >= INK_DATE):
        return CHANGE
    if when and when < EFFECTIVE:
        return ''
    if key == CELLULOSE:
        return WARNING
    if item and (item.get('notes') or any(r.get('note') for r in item.get('rates', ()))):
        return REVIEW
    return ''


def notice(key, when, item=None):
    message = reason(key, when, item)
    if not message:
        return None
    key, when = identity(key, when)
    if key == INK and (not when or when >= INK_DATE):
        return dict(decision=INK_DOC, effective=INK_DATE, options=list(INK_OPTIONS),
                    automatic=False, status='hold', reason=message)
    return dict(decision=DOC, effective=EFFECTIVE, annex=4, automatic=False,
                status='hold', reason=message, pdf=PDF, sha256=FILE_HASH)


def audit(items, when, alert):
    """Run on every tariff read, including runs with zero new PDF downloads.

    The known dispute is quarantined per code. Escalate other references or
    an obsolete code reappearing. Do not mutate source data or manufacture
    an unchanged amount. Legacy imports from earlier dates keep their pins.
    """
    held=[]
    for k in sorted(REMOVED):
        if k not in items:
            continue
        reason_text = reason(k, when, items[k])
        if not reason_text:
            continue
        held.append(k)
        if k != CELLULOSE:
            alert('annex13-'+k, reason_text, 'Проверить основание для '+k, ['gr'+k[:2]])
    return held
