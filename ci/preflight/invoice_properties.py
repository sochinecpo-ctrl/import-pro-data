"""Property checks for duplicate SKUs, spelling, price swaps and ambiguous textual prices."""
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
import unicodedata

from hypothesis import given, settings, strategies as st
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from libipro.price_proof import EDITS, GUARD


@pytest.fixture(scope="module")
def compare():
    html = (ROOT / 'docs/index.html').read_text(encoding="utf-8")
    code = html[html.index('function invoiceBooks18('):html.index('/* Из листов произвольного инвойса')]
    for old, new in EDITS:
        code = code.replace(old, new)
    # Quantities and prices in these fixtures are integers.
    script = GUARD + "\n" + code + r"""
const dec = n => ({round:()=>n})
const sheet = records => ({
 cur:'CNY',
 sum:records.reduce((s,r)=>s+r[2]*r[3],0),
 qty:records.reduce((s,r)=>s+r[2],0),
 rows:records.map(([name,sku43,price,qty])=>({p:{name,sku43,price,qty,code:'0100000000'},value:price*qty}))
})
require('node:readline').createInterface({input:process.stdin}).on('line',line=>{
 const {pairs,price}=JSON.parse(line)
 const doc={packing:[],list:pairs.map(items=>({ok:sheet(items)}))}
 const flags=doc.list.map(({ok},i)=>{
   const r=compareInv18(doc,ok,i)
   return [r.same,r.different,r.stop]
 })
 console.log(JSON.stringify({flags,ambiguous:textPrice129(price,null)}))
})
"""
    proc = subprocess.Popen(["node", "-e", script], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            encoding="utf-8", cwd=ROOT)
    def run(pairs, price):
        proc.stdin.write(json.dumps({"pairs": pairs, "price": price}) + "\n")
        proc.stdin.flush()
        return json.loads(proc.stdout.readline())
    try:
        yield run
    finally:
        proc.stdin.close()
        try:
            proc.wait(timeout=4)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
        proc.stdout.close()


def normalize(text):
    return " ".join(unicodedata.normalize("NFC", text).split())


def basket(rows):
    return Counter((normalize(name), normalize(sku), price, qty) for name, sku, price, qty in rows)


names = st.sampled_from(["Пылесос 1400 Вт", "电池 5 mW", "电池 5 MW", "Café", "Cafe\u0301",
                         "32\u202f GB", "32 GB", "A-2", "a-2", "a2", "x;[3]", "__proto__", "001"])
products = st.tuples(names, names, st.integers(1, 5000), st.integers(1, 1000))


@settings(max_examples=1200, derandomize=True, database=None, deadline=None)
@given(st.lists(products, min_size=1, max_size=25), products, st.integers(0, 200),
       st.integers(0, 999999), st.integers(0, 999), st.sampled_from([".", ","]))
def test_multiple_invoice_versions(compare, source, replacement, pivot, whole, tail, sep):
    pos = pivot % len(source)
    duplicated = [source[pos]] + source
    alternate = [replacement] + source
    shuffled = list(reversed(duplicated))
    pretty = [("  "+normalize(n).replace(" ", "\u00a0  "), k, p, q) for n, k, p, q in shuffled]
    swapped = duplicated[:]
    a, b = swapped[0], swapped[-1]
    swapped[0], swapped[-1] = (*a[:2], b[2], a[3]), (*b[:2], a[2], b[3])
    pairs = [duplicated, alternate, pretty, swapped, shuffled]
    response = compare(pairs, f"{whole}{sep}{tail:03}")
    assert response["ambiguous"] == (whole > 0)
    independent = [basket(rows) for rows in pairs]
    for selected, result in zip(independent, response["flags"], strict=True):
        different = sum(item != selected for item in independent)
        assert result == [len(pairs)-different-1, different, bool(different)]
