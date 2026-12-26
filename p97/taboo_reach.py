# -*- coding: utf-8 -*-
"""P97：11 条粤语忌讳音节，在 1,223 字名池里到底能命中几个字？

为什么要这一步：P96 把「姓氏坑」逐条核到了原文，但那 15 条是「姓+名」的语义坑。
名里那 11 条忌讳音节（CANT_TABOO）是另一层，从来没有被数过——如果某条音节在名池里
一个同音字都没有，它就永远不会触发，写在那里只是好看。

输出：每条音节 → 同音字（名池内）/ 近音字（名池内）/ 层分布。
"""
import csv, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT); sys.path.insert(0, ROOT)
from naming import dialect
from naming import service

# 名池：taste.csv 里的字
rows = list(csv.DictReader(open("naming/data/taste.csv", encoding="utf-8-sig")))
layer = {}
for r in rows:
    layer[r["字"]] = r.get("层v3") or "?"
print("名池", len(rows), "字")
dialect._load()
C = dialect._C

idx = dialect._tab_index()
out = []
for syl, (w, why) in dialect.CANT_TABOO.items():
    ini, fin, tone = dialect.parse(syl)
    same, near = [], []
    for ch, d in C.items():
        if ch not in layer or not d["syl"]:
            continue
        if d["syl"] == syl:
            same.append(ch)
        elif (d["ini"], d["fin"]) == (ini, fin) and d["tone"] != tone:
            near.append(ch)
    out.append((syl, w, why, same, near))
    print("%-6s %s 同音 %2d：%s ｜ 近音 %2d：%s" %
          (syl, w, len(same), "".join(sorted(same)) or "—", len(near), "".join(sorted(near)) or "—"))

tot_same = sum(len(x[3]) for x in out); tot_near = sum(len(x[4]) for x in out)
dead = [x[0] for x in out if not x[3] and not x[4]]
print("\n合计：同音 %d 字、近音 %d 字；完全命中不到的字 = %d 条（%s）"
      % (tot_same, tot_near, len(dead), "、".join(dead) or "无"))
