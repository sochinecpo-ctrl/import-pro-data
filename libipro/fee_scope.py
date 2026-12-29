"""Check the mapping between a national per-declaration fee and the EAEU nomenclature.
A split does not establish that the old fee, or the general scale, now applies.
The tariff column stays available for documentary comparison.
"""
from bisect import bisect_left
from . import ettcheck
from .core import day, require, sha

# RF 1637, appendix 1, in printed order (106 lines, ASCII codes, LF after each).
LIST_HASH = 'd9a7a0efb49d321943a90aa0d27e0a0be9d56c050d042725877328a455a52b03'
LIST_PAGE = 'https://publication.pravo.gov.ru/document/0001202411290098'
DOCS = ('0001202411290098', '0001202510250001')
OLD = ettcheck.LEGACY
NEW = tuple(ettcheck.NEW)
SINCE = ettcheck.match150()['effective']
RETIRED = 'С 27.12.2026 код 8544700000 разделён. Сверьте конструкцию кабеля и выберите код по решению ЕЭК № 150. Итог закрыт.'
EARLY = 'Новые коды кабелей применяются с 27.12.2026. Сверьте код на дату ДТ. Итог закрыт.'
PENDING = ('В перечне к постановлению № 1637 указан прежний код 8544700000. '
           'Для нового кода нужно подтвердить сбор за ДТ. Итог закрыт.')


def hold(key, when):
    if key != OLD and key not in NEW:
        return ''
    try:
        day(when)
    except (TypeError, ValueError):
        when = None
    if key == OLD:
        return '' if when and when < SINCE else RETIRED
    return EARLY if when and when < SINCE else PENDING


def checked(masks):
    require(isinstance(masks, list) and len(masks) == 106 and
            all(isinstance(k, str) and k.isascii() and k.isdigit() and 2 <= len(k) <= 10
                for k in masks) and sha(('\n'.join(masks)+'\n').encode()) == LIST_HASH,
            'Изменён перечень радиоэлектроники. Сверьте приложение № 1 к постановлению № 1637.')
    return masks


def coverage(items, masks):
    ordered = sorted(items)
    def codes(k):
        lo = bisect_left(ordered, k)
        hi = bisect_left(ordered, k+':')
        return tuple(ordered[lo:hi])
    return {k: codes(k) for k in checked(masks)}


def audit(db, prior, alert):
    """Run even on a cache hit. Do not rewrite a product, prefix or fee."""
    when = day(db['asOf'])
    rule = db['measures']['fee-radio']
    require(rule.get('kind') == 'fee' and rule.get('value') == 73860 and
            rule.get('docs') == list(DOCS) and rule.get('start') == '2026-01-01' and
            rule.get('end') is None and rule.get('origin') == ['*'] and
            not rule.get('exceptCodes'), 'Сверьте условия сбора за радиоэлектронику.')
    before = coverage(prior['items'], prior['measures']['fee-radio']['codes'])
    current = coverage(db['items'], rule['codes'])
    conflicts = {k for k, v in current.items() if not v or before[k] != v}
    if when >= SINCE or any(k in db['items'] for k in NEW):
        conflicts.add(OLD)
    for k in sorted(conflicts):
        text = 'Состав позиций ЕТТ по коду '+k+' изменился. Уточните сбор за ДТ по приложению № 1.'
        if k == OLD:
            text = (RETIRED if OLD in db['items'] else PENDING) if when >= SINCE else EARLY
        alert('fee-scope-'+k, text, 'Проверить сбор за ДТ · '+k, ['gr'+k[:2], *DOCS])
    return dict(prefixes=len(current), matches=len({c for v in current.values() for c in v}),
                hold=sorted(conflicts))
