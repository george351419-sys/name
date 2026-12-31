# -*- coding: utf-8 -*-
"""P183 配套：把上一轮因「字不在池」被挡掉的典籍名，随扩字池放回雅名库。

只放**这一轮真能算**的（两字都在池内），不硬塞：
  望舒 / 扶苏 / 维桢 / 琬琰 / 琼琚 / 舒窈 / 呦呦（典籍）＋ 铄言（花名册）
仍被挡的（骏惠、孔阳、炜彤、琇莹、渥丹、陆离、巧倩、伯庸、正则、徽因、展飞、
乔木、自清、霏霏）留给下一批扩字，不在这里假装收进来。
"""
import csv, json, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
os.chdir(ROOT)

SRC_BOOK_URL = "https://www.sohu.com/a/1070519413_122656004"
SRC_ROSTER_URL = "http://m.toutiao.com/group/7680859414210953743/"
ADD = [
    ("望舒", "楚辞·离骚「前望舒使先驱」", SRC_BOOK_URL, "典籍"),
    ("扶苏", "诗经·郑风·山有扶苏", SRC_BOOK_URL, "典籍"),
    ("维桢", "诗经·大雅·文王「维周之桢」", SRC_BOOK_URL, "典籍"),
    ("琬琰", "楚辞·远游「怀琬琰之华英」", SRC_BOOK_URL, "典籍"),
    ("琼琚", "诗经·卫风·木瓜「报之以琼琚」", SRC_BOOK_URL, "典籍"),
    ("舒窈", "诗经·陈风·月出「舒窈纠兮」", SRC_BOOK_URL, "典籍"),
    ("呦呦", "诗经·小雅·鹿鸣「呦呦鹿鸣」", SRC_BOOK_URL, "典籍"),
    ("铄言", "新生花名册（报道点名）", SRC_ROSTER_URL, "花名册"),
]
pool = {r["字"]: r for r in csv.DictReader(open("naming/data/taste.csv", encoding="utf-8"))}
RAW = {}
for p in ["字义路成品表_V1.5_3603字.csv"] + sorted(__import__("glob").glob("naming/data/字义路补标_批*_*字.csv")):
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
for n, kn, url, cls in ADD:
    if n in have: continue
    if any(c not in pool for c in n):
        miss.append(n); continue
    raw = [RAW[c] for c in n]
    rows.append({"名": n, "类": cls, "篇名": kn, "来源": url, "可用": 1,
                 "雅度均": round(sum(float(pool[c]["雅度"]) for c in n) / 2, 2),
                 "五行": "·".join(r["五行值"] for r in raw),
                 "康和": sum(int(r["康熙笔画"]) for r in raw),
                 "简和": sum(int(r["简体笔画"]) for r in raw),
                 "声调": "-".join(str(tone_of(r["拼音"])) for r in raw)})
    added.append(n)
rows.sort(key=lambda r: (-float(r["雅度均"]), r["名"]))
with open("naming/data/ya_names.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["名","类","篇名","来源","可用","雅度均","五行","康和","简和","声调"])
    w.writeheader(); w.writerows(rows)
js = [{"n": r["名"], "k": r["篇名"], "c": r["来源"], "w": r["五行"], "kx": int(r["康和"]),
       "cn": int(r["简和"]), "t": r["声调"]} for r in rows]
with open("web/ya_names.js", "w", encoding="utf-8") as f:
    f.write('window.YA_NAMES={"v":"p183","names":' + json.dumps(js, ensure_ascii=False, separators=(",", ":")) + "};\n")
print("雅名库 %d 条（+%d）" % (len(rows), len(added)), added)
print("没进来（字仍不在池）:", miss)
print("ya_names.js", os.path.getsize("web/ya_names.js"), "B")
