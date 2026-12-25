# -*- coding: utf-8 -*-
"""P97：异调近音（同声韵、不同调）这一档，到底在扣谁的分？

疑点：粤语只有 6 个声调，同声韵异调的字极多，而异调常改变词义
（瑞 seoi6 vs 衰 seoi1、雄 hung4 vs 凶 hung1、珊 saan1 vs 散 saan3）。
如果这一档主要扣在「瑞/雄/珊」这种字上，那它不是判据，是误伤。
"""
import csv, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT); sys.path.insert(0, ROOT)
from naming import dialect

rows = list(csv.DictReader(open("naming/data/taste.csv", encoding="utf-8-sig")))
layer = {r["字"]: (r["层v3"], r["雅度"]) for r in rows}
dialect._load(); C = dialect._C
idx = dialect._tab_index()

same_all, near_all = {}, {}
for ch, d in C.items():
    if ch not in layer or not d["syl"]:
        continue
    if d["syl"] in dialect.CANT_TABOO:
        same_all.setdefault(d["syl"], []).append(ch)
    t = idx.get((d["ini"], d["fin"]))
    if t and t[0] != d["tone"]:
        near_all.setdefault((t[1], t[0], d["tone"]), []).append(ch)

print("== 完全同音（同声韵同调）==")
for syl, chs in sorted(same_all.items(), key=lambda t: -len(t[1])):
    w = dialect.CANT_TABOO[syl][0]
    det = "、".join("%s(%s%s)" % (c, layer[c][0], layer[c][1]) for c in sorted(chs))
    print("  %-6s→%s  共 %d：%s" % (syl, w, len(chs), det))

print("\n== 异调近音（同声韵异调）==")
tot = 0
for (w, ttone, ctone), chs in sorted(near_all.items(), key=lambda t: -len(t[1])):
    tot += len(chs)
    det = "、".join("%s(%s%s)" % (c, layer[c][0], layer[c][1]) for c in sorted(chs))
    print("  ≈%s %s调 vs 本字 %s调  共 %d：%s" % (w, ctone, ttone, len(chs), det))
print("\n异调近音合计覆盖名池 %d 个字（去重 %d）" % (tot, len({c for v in near_all.values() for c in v})))
