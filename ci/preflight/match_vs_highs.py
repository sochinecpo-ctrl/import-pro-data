"""Independent optional cross-check of the bounded whole-box solver. No commercial documents."""
import json
import random
import subprocess
from collections import Counter
from pathlib import Path

import highspy


def oracle(orders, boxes):
    lp = highspy.Highs()
    lp.silent()
    lp.setOptionValue("threads", 1)
    variables = [[lp.addBinary() for _ in orders] for _ in boxes]
    for x, (po, _, _) in zip(variables, boxes):
        lp.addConstr(sum(x) == 1)
        for i, (code, _, _) in enumerate(orders):
            if po and po != code:
                lp.addConstr(x[i] == 0)
    for i, (_, q, w) in enumerate(orders):
        lp.addConstr(sum(x[i] * b[1] for x, b in zip(variables, boxes)) == q)
        lp.addConstr(sum(x[i] * b[2] for x, b in zip(variables, boxes)) == w)
    def feasible():
        lp.run()
        status = lp.getModelStatus()
        if status == highspy.HighsModelStatus.kInfeasible:
            return False
        if status != highspy.HighsModelStatus.kOptimal:
            raise RuntimeError(status)
        return True
    if not feasible():
        return ['none', None]
    placement = [next(i for i, el in enumerate(x) if lp.val(el) > .5) for x in variables]
    lp.addConstr(sum(x[i] for x, i in zip(variables, placement)) <= len(boxes) - 1)
    if feasible():
        return ['ambiguous', None]
    return ['unique', [orders[i][0] for i in placement]]


def examples(n=648):
    rng = random.Random(12723)
    for i in range(n):
        m = rng.randrange(2, 5)
        orders = [[f'PO-{k}', 0, 0] for k in range(m)]
        boxes = []
        for b in range(m + rng.randrange(6)):
            order = orders[b if b < m else rng.randrange(m)]
            qty, kg = rng.randrange(1, 7), rng.randrange(0, 10)
            if i % 6 == 2 and b < 2:
                qty, kg = 10, 100
            lock = rng.random() < .32 and i % 6 != 2
            boxes.append([order[0] if lock else '', qty, kg])
            order[1] += qty
            order[2] += kg
        if i % 6 == 0 and orders[0][2]:
            orders[0][2] -= 1
            orders[1][2] += 1
        if i % 6 == 3:
            boxes[0][1] += 1
        if i % 6 == 4:
            boxes[0][0] = orders[1][0]
        rng.shuffle(boxes)
        yield [orders, boxes]


if __name__ == '__main__':
    cases = list(examples())
    root = Path(__file__).resolve().parents[2]
    script = (root / 'libipro/work_match.js').read_text()
    js = 'const dossier127={};\n' + script + """
const convert=([po,q,w])=>({po,q:BigInt(q),w:BigInt(w)})
const result=JSON.parse(require('fs').readFileSync(0,'utf8')).map(([a,b])=>{
 const x=match127.solve(a.map(convert),b.map(convert))
 return [x.state,x.assignment||null]
})
process.stdout.write(JSON.stringify(result))
"""
    proc = subprocess.run(['node', '-e', js], input=json.dumps(cases), capture_output=True, text=True, check=True)
    outputs = json.loads(proc.stdout)
    summary = Counter()
    for index, ((orders, boxes), result) in enumerate(zip(cases, outputs, strict=True)):
        expected = oracle(orders, boxes)
        if result != expected:
            raise RuntimeError((index, orders, boxes, result, expected))
        summary[result[0]] += 1
    print(json.dumps({'cases': len(cases), 'match': summary}))
