# -*- coding: utf-8 -*-
"""P181：X 层两端对账（py _scan_row vs js scanRow）。
用法：node work/p181/xcheck.js > /tmp/xjs.json && python3 work/p181/xcheck.py
退出码 0 = 36 组（12 个 X × 3 种父母姓）每个点的 value/吉凶/份数与最终 X 分完全同值。"""
import json, sys, os
root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, root)
from naming import nameeval as NE

js = json.load(open('/tmp/xjs.json'))
def pts(s):
    out = []
    for it in s.split('|'):
        k, v, f, w = it.split(':')
        out.append((k, int(v), f, round(float(w), 3)))
    return out
py = []
for sSt, zn, fsSt, msSt in [(8, 7, 16, 4), (8, 7, 0, 0), (25, 10, 12, 10)]:
    for x in range(1, 13):
        r = NE._scan_row(x, sSt, zn, fsSt or None, msSt or None)
        py.append(([sSt, zn, fsSt, msSt, x, round(r['score'], 3), round(r['w5'], 3), round(r['nine'], 3)],
                   [(p['key'], p['value'], p['fortune'], round(float(p['w']), 3)) for p in r['points']]))
assert len(js) == len(py), (len(js), len(py))
bad = []
for row, (h, p) in zip(js, py):
    hh = [row[0], row[1], row[2], row[3], row[4], round(row[5], 3), round(row[6], 3), round(row[7], 3)]
    if hh != h or pts(row[8]) != p:
        bad.append((hh, h))
print('X 层两端对账：%d 组，不一致 %d' % (len(py), len(bad)))
for b in bad[:3]:
    print(' JS', b[0])
    print(' PY', b[1])
sys.exit(1 if bad else 0)
