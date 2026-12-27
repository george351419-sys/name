# -*- coding: utf-8 -*-
"""P164 · 把抖音起名号公开列出来的成品名收进雅名库。

用户原话：「当前好听的名字还是太少了，你看看是不是要扩充精选字，还是继续按照我刚才说的方法，
先从网上（比如抖音）找一些好听的名字，然后把它们加入到候选池？」

数据来源只有一处，写死在这里，可复核：work/p164/raw_douyin.txt
里面是 6 条抖音视频文案里用顿号/换行分开的成品名（原样抄，未改写）。
不收「以墨铭宸枳轩景明」这种四字一串的——切不出两字名，硬切就是编。

产出：
  naming/data/ya_names.csv   名,类,篇名,来源,可用,雅度均
  web/ya_names.js            window.YA_NAMES
  work/p164/池外字.csv        字,出现次数,例名  —— 扩字池的候选清单（这轮不擅自扩，见汇报）
"""
import csv, json, os, re
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)

pool = {r["字"]: r for r in csv.DictReader(open("naming/data/taste.csv", encoding="utf-8"))}

raw = open("work/p164/raw_douyin.txt", encoding="utf-8").read()
names, seen = [], set()
for tok in re.split(r"[、\s\n，,。；;：:／/]+", raw):
    tok = tok.strip()
    if not tok or not re.fullmatch(r"[\u4e00-\u9fa5]{2}", tok):
        continue
    if tok in seen:
        continue
    seen.add(tok)
    names.append(tok)

inpool, outpool = [], Counter()
missing = Counter()
for n in names:
    if all(c in pool for c in n):
        inpool.append(n)
    else:
        for c in n:
            if c not in pool:
                outpool[c] += 1
                missing[c] += 0

# 池内但姓名库里已经有的（上一轮 107 条诗经楚辞）就沿用它的出处，别覆盖
old = {}
if os.path.exists("naming/data/ya_names.csv"):
    for r in csv.DictReader(open("naming/data/ya_names.csv", encoding="utf-8-sig")):
        old[r["名"]] = r

# 上一轮诗经/楚辞的 55 条不能因为这次没在抖音名单里就掉库——两批合并，去重
keep = [n for n, r in old.items() if r.get("可用") == "1" and all(c in pool for c in n)]
allnames = inpool + [n for n in keep if n not in set(inpool)]

rows = []
for n in allnames:
    o = old.get(n)
    taste = [float(pool[c]["雅度"]) for c in n] if all(pool[c].get("雅度") for c in n) else [3, 3]
    rows.append({
        "名": n,
        "类": (o or {}).get("类", "抖音起名号"),
        "篇名": (o or {}).get("篇名", "抖音公开文案"),
        "来源": (o or {}).get("来源", "douyin"),
        "可用": 1,
        "雅度均": round(sum(taste) / len(taste), 2),
    })
rows.sort(key=lambda r: (-float(r["雅度均"]), r["名"]))

with open("naming/data/ya_names.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["名", "类", "篇名", "来源", "可用", "雅度均"])
    w.writeheader()
    w.writerows(rows)

js = [{"n": r["名"], "k": r["篇名"], "c": r["来源"]} for r in rows]
with open("web/ya_names.js", "w", encoding="utf-8") as f:
    f.write('window.YA_NAMES={"v":"p164","names":' + json.dumps(js, ensure_ascii=False, separators=(",", ":")) + "};\n")

with open("work/p164/池外字.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(["字", "出现在几个名字里"])
    for c, k in outpool.most_common():
        w.writerow([c, k])

print(f"原始成品名 {len(names)} 条 → 字都在 1223 池内 {len(inpool)} 条 → 落库 {len(rows)} 条")
print(f"池外字 {len(outpool)} 个，TOP20：{' '.join(c + '×' + str(k) for c, k in outpool.most_common(20))}")
print("ya_names.js 体积", os.path.getsize("web/ya_names.js"), "B")
