"""Read back exports of the bundled 100-row training invoice only. No network, no client files."""
import csv
import hashlib
import io
import json
import os
import xml.etree.ElementTree as ET
from decimal import Decimal as D
from pathlib import Path
from zipfile import ZipFile

from openpyxl import load_workbook
from pypdf import PdfReader

DATE = "2026-12-21"
EDITION = "fef676dc71964c50967f68896fe6edca2b0bc19eec2be9f3eb6eb51d4f8161ab"
FIELDS = "position sourceRow sku name brand model commodityCode origin quantity invoiceCurrency".split()
MONEY = ("customsValue importDuty excise vat feeShare antiDumping safeguard countervailing "
         "extraMeasure payments recycling budget cost").split()
EXPECTED = Path(__file__).with_name("expected-lines.json")


def verify(test, detail):
    if not test:
        raise AssertionError(detail)


def cents(n):
    verify(type(n) in (int, float, str, D), "numeric cell expected")
    value = D(str(n))
    verify(value.is_finite() and value == value.quantize(D("0.01")), "invalid money")
    return value


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(folder, name):
    f = folder / name
    verify(not f.is_symlink() and f.is_file() and 0 < f.stat().st_size <= 16000000, name)
    return f.read_bytes()


def sheet_rows(raw):
    with ZipFile(io.BytesIO(raw)) as archive:
        verify(sum(i.file_size for i in archive.infolist()) < 32000000, "training workbook size")
    book = load_workbook(io.BytesIO(raw), read_only=True, data_only=False, keep_links=False)
    try:
        result = {}
        for tab in ("Платежи", "Распределение", "Товары", "Сводка", "Курсы"):
            sheet = book[tab]
            verify(sheet.max_row <= 101 and sheet.max_column <= 64, tab)
            rows = list(sheet.iter_rows())
            verify(all(cell.data_type != "f" for row in rows for cell in row), "unexpected formula")
            result[tab] = [tuple(c.value for c in row) for row in rows][1:]
        return result
    finally:
        book.close()


def check(folder):
    xml = read(folder, "invoice.xml")
    verify(xml.startswith(b'<?xml version="1.0" encoding="UTF-8"?>') and b"<!" not in xml and b"\0" not in xml,
           "training XML expected")
    root = ET.fromstring(xml)
    verify(root.tag == "ImportProCalculation" and root.attrib == dict(
        formatVersion="1", kind="preliminary", example="true", calculationDate=DATE,
        baseDate=DATE, edition=EDITION, currency="RUB", vatDeduction="Полностью",
        lines="100", technologyFeeIncluded="false"), "unexpected example or edition")
    verify([n.tag for n in root] == ["notice", "items", "totals"], "XML sections")
    notice, items, totals = root
    verify("Учебный пример" in notice.text and "19.12.2026" in notice.text, "example notice")
    separated = read(folder, "invoice.csv")
    rows = list(csv.reader(io.StringIO(separated.decode("utf-8-sig")), delimiter=";", strict=True))
    verify(len(rows[0]) == 30 and rows[0][0] == "Позиция", "CSV header")
    saved = read(folder, "copy.json")
    text = saved.decode("utf-8")
    bundle = json.loads(text)
    data = bundle["data"]
    verify(data["demo"] is True and data["base"] == data["asOf27"] == DATE, "not a saved example")
    # Use the original JSON number spellings. JS and Python can spell a float differently.
    start = text.index('"data":') + len('"data":')
    body, end = json.JSONDecoder().raw_decode(text, start)
    verify(body == data and digest(text[start:end].encode()) == bundle['sha256'], "saved copy integrity")
    tabs = sheet_rows(read(folder, "invoice.xlsx"))
    tables = (items, rows[1:], data["rows"], tabs["Платежи"], tabs["Распределение"], tabs["Товары"])
    verify(all(len(t) == 100 for t in tables), "row count")
    cv = tabs["Курсы"][0]
    verify((cv[0], cv[1], cv[4], cv[9]) == ("CNY", 12.3702, "21.12.2026", "19.12.2026"), "example FX")
    columns = [D(0)] * len(MONEY)
    fingerprints = []
    for pos, (item, row, stored, pay, spend, good) in enumerate(zip(*tables, strict=True), 1):
        def same(a, b, reason):
            verify(a == b, f"line {pos} / {reason}")
        same(item.tag, "item", "XML tag")
        same([v.tag for v in item], FIELDS + MONEY, "XML columns")
        ids = [v.text for v in item[:10]]
        amount = [cents(v.text) for v in item[10:]]
        same(ids[0], str(pos), "sequence")
        same(row[:10], ids, "CSV identity")
        same([cents(s.replace(",", ".")) for s in row[10:23]], amount, "CSV payments")
        same(row[23:], [DATE, DATE, EDITION, "Полностью", "Да", "1", notice.text], "CSV dates")
        same([str(good[k]) for k in (0,1,2,5,3,4,6,7,9,13)], ids, "workbook identity")
        same([good[k] for k in (1,5,2,3,4,6,7,8,9,12,13,10,11)], stored[:13], "saved items")
        same([str(pay[k]) for k in (0,16,1,3,2,4,5)], [ids[k] for k in (0,1,2,3,4,6,8)], "payment identity")
        same([cents(pay[k]) for k in (6,7,9,10,11,12,13,14)], [amount[k] for k in (0,1,2,3,4,9,11,12)], "payments")
        same(cents(pay[8]), sum(amount[5:9]), "measures")
        same(spend[:2], (pos,ids[2]), "allocation identity")
        same(spend[3], ids[9], "currency")
        costs = {k: cents(spend[k]) for k in range(4,18)}
        same(amount[0], costs[5]+costs[7], "customs value")
        same(amount[9], sum(amount[1:9]), "payments sum")
        same(amount[11], sum(costs[k] for k in (4,6,8,9,10)) + amount[9]+amount[10], "budget")
        same(amount[12], amount[11]-amount[3], "after VAT deduction")
        same([costs[k] for k in range(11,18)], [amount[k] for k in (10,4,3,5,6,7,8)], "allocation shares")
        columns = [a+b for a,b in zip(columns, amount, strict=True)]
        fingerprints.append(digest(ET.tostring(item, encoding="utf-8")))
    verify([v.tag for v in totals] == MONEY and [cents(v.text) for v in totals] == columns, "XML sums")
    control = [D("1428860.85"), D("6117813.67"), D("5046492.04")]
    verify([columns[k] for k in (9,11,12)] == control, "control values")
    verify([cents(tabs["Сводка"][k-1][1]) for k in (16,21,22)] == control, "workbook totals")
    for name, pages in (("all.pdf", 12), ("one.pdf", 1)):
        pdf = PdfReader(io.BytesIO(read(folder, name)))
        verify(len(pdf.pages) == pages, name + " pages")
        first = " ".join(pdf.pages[0].extract_text().split())
        for token in ("УЧЕБНЫЙ ПРИМЕР", "21.12.2026", "19.12.2026", "12,3702",
                      "1 428 860,85", "6 117 813,67", "5 046 492,04", "окончательное решение за декларантом"):
            verify(token in first, name + " missing control " + token)
    return {"date": DATE, "edition": EDITION, "rows": fingerprints, "invoice.xml": digest(xml),
            "invoice.csv": digest(separated), "totals": dict(zip(MONEY, map(str, columns), strict=True))}


def test_demo_exports(file_regression):
    directory = os.environ.get("IPRO_TEST_EXPORTS")
    if not directory:
        import pytest
        pytest.skip("IPRO_TEST_EXPORTS must point to a local training export")
    verify(EXPECTED.is_file(), "missing baseline")
    report = check(Path(directory))
    verify(report == json.loads(EXPECTED.read_text("utf-8")), "baseline mismatch")
    file_regression.check(json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2)+"\n",
                          extension=".json", fullpath=EXPECTED, encoding="utf-8")
