"""Independent fixtures for the user-visible invoice importer. No real shipment data."""
import copy
import hashlib
import json
import sys
from pathlib import Path

import xlsxwriter

CASES = {
    'ru': (['Наименование товара', 'Количество', 'Цена за единицу', 'Валюта', 'Код ТН ВЭД'],
           ['Пылесос 1400 Вт', 'Пылесос 1600 Вт', 'Диск 32 ГБ', 'Диск 64 ГБ']),
    'en': (['Product name', 'Quantity', 'Unit price', 'Currency', 'HS Code'],
           ['Vacuum 1400 W', 'Vacuum 1600 W', 'SSD 32 GB', 'SSD 64 GB']),
    'zh': (['商品名称', '数量', '单价', '币种', '海关编码'],
           ['吸尘器 1400 瓦', '吸尘器 1600 瓦', '存储盘 32 GB', '存储盘 64 GB']),
}


def generate(root):
    from datetime import datetime
    root.mkdir(exist_ok=False, mode=0o700)
    cases = []
    for language, (headers, (weak, strong, small, big)) in CASES.items():
        def row(name, price=100, sku='8508110000'):
            return [name, 2, price, 'USD', sku]
        # Synthetic strings only. The codes deliberately stay fixed even if the text changes.
        def make(key, one, two, verdict='different', state='visible', cols=None):
            out = root / (language + '-' + key + '.xlsx')
            with xlsxwriter.Workbook(out) as book:
                book.set_properties({'created': datetime(2026, 1, 1)})
                for pos, data in enumerate((one, two)):
                    sheet = book.add_worksheet(f'Invoice {pos+1}')
                    sheet.write_row(0, 0, cols or headers)
                    for i, line in enumerate(data, 1):
                        sheet.write_row(i, 0, line)
                    if pos and state != 'visible':
                        sheet.hide() if state == 'hidden' else sheet.very_hidden()
            cases.append(dict(file=out.name, verdict=verdict, size=len(one),
                              digest=hashlib.sha256(out.read_bytes()).hexdigest()))
        one = [row(weak), row(strong, 150)]
        make('power', [row(weak)], [row(strong)])
        make('disk', [row(small, 100, '8523511000')], [row(big, 100, '8523511000')])
        make('price-swap', one, [row(weak, 150), row(strong)])
        make('key-punctuation', [row(small+' A-22')], [row(small+' A22')])
        many = [row(weak+' '+str(i+1), i+1) for i in range(500)]
        other = copy.deepcopy(many)
        other[-1][0] = strong+' 500'
        make('last500', many, other)
        make('permutation', many, many[::-1], 'same')
    controls = len(cases)
    make('case', [row('5 mW')], [row('5 MW')])
    make('nbsp', [row(small)], [row('  '+small.replace(' ', '\u00a0  ')+' ')], 'same')
    make('diacritics', [row('Café')], [row('Cafe\u0301')], 'same')
    make('extra', [row('N2')], [row('N²')])
    make('duplicates', [row(small)]*2+[row(big)], [row(small)]+[row(big)]*2)
    make('duplicate-same', [row(small)]*2+[row(big)], [row(big)]+[row(small)]*2, 'same')
    make('changed-value', one, [row(weak, 250), row(strong)])
    make('ambiguous', one, [row(weak, '1,000')], 'unknown')
    make('hidden', one, [row(weak)], 'hidden', 'hidden')
    make('very-hidden', one, [row(strong)], 'hidden', 'veryHidden')
    make('model', [row(weak)+['F-3']], [row(weak)+['F-4']], cols=headers+['型号'])
    make('sku', [row(weak)+['ab']], [row(weak)+['AB']], cols=headers+['货号'])
    make('spaces', one, [row(' '.join(strong.split()), 150), row(weak)], 'same')
    (root/'cases.json').write_text(json.dumps({'controls':controls, 'cases':cases}, indent=2)+'\n')


if __name__ == '__main__':
    generate(Path(sys.argv[1]))
