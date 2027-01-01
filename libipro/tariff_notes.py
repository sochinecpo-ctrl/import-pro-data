"""Match every derived tariff period to its own note, scope and source.

This verifies a structural invariant, never the legal force of a document.
An official change or conflict can still block a structurally valid row.
"""
import re
from .core import day, require


def file_verified(documents, name):
    if not isinstance(name, str):
        return False
    record = documents.get(name)
    return (isinstance(record, dict) and record.get('verification') == 'file'
            and isinstance(record.get('sha256'), str)
            and re.fullmatch('[a-f0-9]{64}', record['sha256']) is not None)


ERROR = 'Ставка и примечание ЕТТ расходятся. Расчёт закрыт для кода '


def verify(key, item, db):
    """Require a one-to-one correspondence, including expired periods.

    A missing, moved or re-prioritized exception must not silently expose
    the base rate. The collector constructs the list in note/period order.
    No fallback or interpretation of an absent period is allowed.
    """
    problem = ERROR + key
    rows = item.get('rates')
    marks = item.get('notes')
    require(isinstance(rows, list) and rows and isinstance(rows[0], dict)
            and isinstance(marks, list), problem)
    base = rows[0]
    require('note' not in base and base.get('scope') == 'observation'
            and 'start' in base and 'end' in base and base['start'] is None and base['end'] is None
            and type(base.get('priority')) is int and base['priority'] == 0
            and base.get('kind') == 'duty' and base.get('codes') == [key]
            and base.get('origin') == ['*'], problem)
    from . import period_watch
    if db.get('asOf','')>=period_watch.CUT:
        require(all(isinstance(r,dict) for r in rows),problem)
        require(not period_watch.changed(key,item),problem)
    if not marks:
        require(len(rows) == 1, problem)
        return
    group = 'gr' + key[:2]
    require(base.get('docs') == [group] and type(base.get('page')) is int
            and base['page'] > 0 and item.get('page') == base['page'], problem)
    catalogue = db.get('notes')
    documents = db.get('documents')
    require(isinstance(catalogue, dict) and isinstance(documents, dict)
            and file_verified(documents, group), problem)
    seen = set()
    pos = 1
    for mark in marks:
        require(isinstance(mark, str) and mark.isascii() and mark.isdigit()
                and mark not in seen, problem)
        seen.add(mark)
        note = catalogue.get(mark)
        require(isinstance(note, dict), problem)
        kind = note.get('type')
        page = note.get('page')
        docs = note.get('docs')
        periods = note.get('periods')
        require(kind in ('ru', 'time', 'split') and type(page) is int and page > 0
                and isinstance(docs, list) and docs and docs[0] == 'ett'
                and all(file_verified(documents, i) for i in docs)
                and len(set(docs)) == len(docs) and group not in docs
                and isinstance(periods, list) and periods, problem)
        prior = None
        for ix, entry in enumerate(periods):
            require(isinstance(entry, list) and len(entry) == 3 and pos < len(rows), problem)
            start, end, value = entry
            require(isinstance(value, str) and bool(value.strip()), problem)
            if kind == 'ru':
                require(start is None and end is None and len(periods) == 1, problem)
            else:
                require(isinstance(start, str) and day(start) == start, problem)
                require((kind == 'split' and end is None) or
                        (isinstance(end, str) and day(end) >= start), problem)
                require(not ix or (prior is not None and start > prior), problem)
            prior = end
            rule = rows[pos]
            pos += 1
            require(isinstance(rule, dict) and rule.get('kind') == 'duty'
                    and rule.get('codes') == [key] and rule.get('origin') == ['*']
                    and rule.get('note') == mark and type(rule.get('page')) is int
                    and rule.get('condition') == 'Ввоз в РФ · примечание ' + mark + ' к ЕТТ'
                    and rule['page'] == page and rule.get('docs') == docs + [group]
                    and type(rule.get('priority')) is int
                    and rule['priority'] == (2 if kind == 'time' else 1)
                    and rule.get('scope') == ('explicit' if start else 'observation')
                    and 'start' in rule and 'end' in rule
                    and [rule['start'], rule['end'], rule.get('value')] == entry, problem)
    require(pos == len(rows), problem)
