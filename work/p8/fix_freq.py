# -*- coding: utf-8 -*-
"""修正字频：rime-essay 语料以繁体为主，简体字行常为 0（兰=0 但 蘭=5072）。

做法：对字频为 0 的字，用 Unihan 的繁简变体互查，取变体中的最大频次；
再全量重排名次与稀缺度。修正后「兰/凯/悦/娴/娅/娇」这类常用字不再被当成极生僻。
"""
import csv, math, os
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
UNIHAN = "/tmp/u15/Unihan_Variants.txt"

raw = {}
for line in open("/tmp/essay.txt", encoding="utf-8"):
    k, _, v = line.rstrip("\n").partition("\t")
    if len(k) == 1:
        try:
            n = int(v)
        except ValueError:
            continue
        raw[k] = max(raw.get(k, 0), n)

variants = defaultdict(set)
for line in open(UNIHAN, encoding="utf-8"):
    if line.startswith("#") or not line.strip():
        continue
    p = line.rstrip("\n").split("\t")
    if len(p) >= 3 and p[1] in ("kTraditionalVariant", "kSimplifiedVariant"):
        a = chr(int(p[0][2:], 16))
        for x in p[2].split():
            b = chr(int(x.split("<")[0][2:], 16))
            variants[a].add(b)
            variants[b].add(a)

fixed, still_zero = {}, []
for ch in raw:
    f = raw[ch]
    if f == 0:
        alt = max((raw.get(v, 0) for v in variants.get(ch, ())), default=0)
        f = alt
        if f == 0:
            still_zero.append(ch)
    fixed[ch] = f

rank = {c: i + 1 for i, c in enumerate(sorted(fixed, key=lambda x: -fixed[x]))}
mx = math.log(max(fixed.values()) + 1)
rows = []
for ch, f in fixed.items():
    sc = 1 - (math.log(f + 1) / mx) if f else 1.0
    rows.append([ch, f, rank.get(ch, ""), round(sc, 3)])
rows.sort(key=lambda r: (-r[1], r[0]))
p = os.path.join(ROOT, "naming/data/freq.csv")
with open(p, "w", encoding="utf-8", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["字", "字频", "频次名次", "稀缺度"])
    w.writerows(rows)
print("修正后仍有 0 频", len(still_zero), "｜样例", "".join(still_zero[:20]))
for ch in "兰凯悦娴娅娇琤馥璎芮柔瑾":
    print(ch, fixed.get(ch, 0), end=" | ")
print()
