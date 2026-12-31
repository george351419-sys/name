# -*- coding: utf-8 -*-
"""P194：把上一轮因「字不在库」被挡的 21 个名字收回雅名库。

这 21 条在 P193 预检时被整条排掉（不是评分不过，是字都没有），P194 补了 15 个字后才能收。
出处只能记到批次：这 21 条来自 P193 那 8 份年度清单，但当时没逐条留篇名——这里如实写「批次出处」，
不假装有单一篇名。
"""
import csv, glob, json, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
os.chdir(ROOT)

BATCH = "P193 预检清单（8 份年度好名清单中因字不在库被整条挡下的 21 条）"
# 只收能用的 15 条；另 6 条（书屹 望榆 安苓 聆汐 苏郁 若荞）要 屹/榆/苓/聆/郁/荞，
# 这 6 个字缺中古音韵依据（未核声母），按「没依据不进池」的规矩这轮先不收。
ADD = ["知序","栖迟","疏桐","砚微","语迟","南栖",
       "知微","听澜","灵溪","星眠","叙白","叙然","栖川","知叙","云荞"]

pool = {r["字"]: r for r in csv.DictReader(open("naming/data/taste.csv", encoding="utf-8-sig"))}
RAW = {}
for p in ["字义路成品表_V1.5_3603字.csv"] + sorted(glob.glob("naming/data/字义路补标_批*_*字.csv")):
    for r in csv.DictReader(open(p, encoding="utf-8-sig")):
        RAW.setdefault(r["字"], r)
TONE = {"ā":1,"á":2,"ǎ":3,"à":4,"ē":1,"é":2,"ě":3,"è":4,"ī":1,"í":2,"ǐ":3,"ì":4,
        "ō":1,"ó":2,"ǒ":3,"ò":4,"ū":1,"ú":2,"ǔ":3,"ù":4,"ǖ":1,"ǘ":2,"ǚ":3,"ǜ":4}
def tone_of(py):
    for c in py or "":
        if c in TONE: return TONE[c]
    return 5 if py else 0

rows = list(csv.DictReader(open("naming/data/ya_names.csv", encoding="utf-8-sig")))
have = {r["名"] for r in rows}
added, miss = [], []
for n in ADD:
    if n in have: miss.append((n, "已在库")); continue
    bad = [c for c in n if c not in pool or c not in RAW]
    if bad: miss.append((n, "字仍不在库：" + "".join(bad))); continue
    raw = [RAW[c] for c in n]
    rows.append({"名": n, "类": "网络清单·池外字补收", "篇名": "P194 补字后补收", "来源": BATCH, "可用": 1,
                 "雅度均": round(sum(float(pool[c]["雅度"]) for c in n) / 2, 2),
                 "五行": "·".join(r["五行值"] for r in raw),
                 "康和": sum(int(r["康熙笔画"]) for r in raw),
                 "简和": sum(int(r["简体笔画"]) for r in raw),
                 "声调": "-".join(str(tone_of(r["拼音"])) for r in raw)})
    have.add(n); added.append(n)
rows.sort(key=lambda r: (-float(r["雅度均"]), r["名"]))
with open("naming/data/ya_names.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["名","类","篇名","来源","可用","雅度均","五行","康和","简和","声调"])
    w.writeheader(); w.writerows(rows)
js = [{"n": r["名"], "k": r["篇名"], "c": r["来源"], "w": r["五行"], "kx": int(r["康和"]),
       "cn": int(r["简和"]), "t": r["声调"]} for r in rows]
with open("web/ya_names.js", "w", encoding="utf-8") as f:
    f.write('window.YA_NAMES={"v":"p194","names":' + json.dumps(js, ensure_ascii=False, separators=(",", ":")) + "};\n")
print("雅名库 %d 条（+%d）" % (len(rows), len(added)))
print("被挡 %d：%s" % (len(miss), "；".join("%s(%s)" % m for m in miss)))
