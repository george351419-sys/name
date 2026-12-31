# -*- coding: utf-8 -*-
"""P182：给雅名库补一批「网上真在推荐、且有出处可核」的成品名。

用户原话：「你再补充一下雅名库，可以多从网上比如抖音上推荐的每年的好听的名字里收集过来。」

三条来源，全部写死在本文件里，可复核：

A. 2025 年各地公安户籍「爆款名字」通报（权威统计，不是起名号自说自话）
   - 福州：top1 铭泽；予安／昕玥 连续三年 Top10；高频字 泽 锦 辰 汐 安 宸
     https://m.fznews.com.cn/fzyw/20260116/171082W6t9.shtml
   - 莆田：男 top1 沐宸、女 top1 书瑶  http://fjnews.fjsen.com/wap/2026-01/23/content_32121315.htm
   - 四川：男 top1 锦程、女 top1 雨桐；锦汐／书瑶 连续两年进前 20
     https://www.sohu.com/a/977118454_121106875
   - 云南：锦程 榜首、书瑶 第二、沐瑶 第三（同上）
   - 烟台：铭泽 第一、沐瑶 女名第一；沐宸／沐瑶／沐辰 连续四年 Top10（同上）
   - 惠州：奕辰／浩宇（男）、雨桐／昕玥（女）连续多年  https://www.nfnews.com/content/WyjqOwvDo0.html

B. 典籍（新华网「30 个取自《楚辞》的人名」、搜狐「100 个出自诗经楚辞的好名字」、
   今日头条「20 后古风名字」）
   https://app.xinhuanet.com/news/article.html?articleId=067d32c7-891b-4004-9df5-ec7eeb6362e0
   https://www.sohu.com/a/1070519413_122656004
   http://m.toutiao.com/group/7680859414210953743/

C. 真实花名册（上述头条报道里点到的一年级新生名字：商好、乔川、清越、铄言、修齐…）

只收「两个字」的成品名；字不在字池（naming/data/taste.csv，1286 字）里的直接跳过——
不能为了凑条数往库里塞算不出来的名字。跳过的字会列出来，作为下一轮扩字池的清单。
"""
import csv
import json
import os
import re

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
os.chdir(ROOT)

SRC_HUKOU = "户政2025"
SRC_HUKOU_URL = "https://m.fznews.com.cn/fzyw/20260116/171082W6t9.shtml"
SRC_BOOK = "典籍"
SRC_BOOK_URL = "https://www.sohu.com/a/1070519413_122656004"
SRC_ROSTER = "花名册"
SRC_ROSTER_URL = "http://m.toutiao.com/group/7680859414210953743/"

# ── A：2025 户政爆款 ────────────────────────────────────────────────
HUKOU = ["铭泽", "予安", "昕玥", "锦程", "雨桐", "锦汐", "奕辰", "浩宇",
         "沐辰", "沐瑶", "书瑶", "沐宸"]

# ── B：典籍（诗经／楚辞，篇名可核的才收）──────────────────────────
BOOK = [
    # 楚辞
    "望舒", "嘉月", "辰良", "琬琰", "博衍", "舒志", "自清", "修远", "灵均", "正则",
    "承宇", "峻茂", "怀信", "云旗", "广志", "乐康", "陆离", "安歌", "清和", "琼瑶",
    "琼琚", "琼华", "秉德", "休德", "辰星", "伯庸", "高翔", "齐光", "嘉志", "朝海",
    "飞扬", "既明", "素衣", "渥丹", "燕飞", "炜彤", "灵雨",
    # 诗经
    "维桢", "骏惠", "其琛", "哲成", "文德", "孔阳", "扶苏", "鸣九", "敬梓", "秉文",
    "思成", "乔木", "景行", "静姝", "令仪", "南乔", "思齐", "蓁蓁", "菁菁", "呦呦",
    "芃芃", "琇莹", "巧倩", "佩玖", "静好", "婉如", "舒窈", "楚楚", "霏霏", "淑慎",
    "徽因", "一夕", "翰音", "展飞",
]

# ── C：真实花名册里点到的名字 ─────────────────────────────────────
ROSTER = ["商好", "乔川", "清越", "铄言", "修齐", "景行", "瑾瑜"]

GROUPS = [(HUKOU, SRC_HUKOU, SRC_HUKOU_URL), (BOOK, SRC_BOOK, SRC_BOOK_URL),
          (ROSTER, SRC_ROSTER, SRC_ROSTER_URL)]

pool = {r["字"]: r for r in csv.DictReader(open("naming/data/taste.csv", encoding="utf-8"))}
RAW = {r["字"]: r for r in csv.DictReader(open("字义路成品表_V1.5_3603字.csv", encoding="utf-8-sig"))}
TONE = {"ā": 1, "á": 2, "ǎ": 3, "à": 4, "ē": 1, "é": 2, "ě": 3, "è": 4,
        "ī": 1, "í": 2, "ǐ": 3, "ì": 4, "ō": 1, "ó": 2, "ǒ": 3, "ò": 4,
        "ū": 1, "ú": 2, "ǔ": 3, "ù": 4, "ǖ": 1, "ǘ": 2, "ǚ": 3, "ǜ": 4}


def tone_of(py):
    for ch in py or "":
        if ch in TONE:
            return TONE[ch]
    return 5 if py else 0


old = {}
for r in csv.DictReader(open("naming/data/ya_names.csv", encoding="utf-8-sig")):
    old[r["名"]] = r

rows = list(old.values())
have = set(old)
added, outpool, bad = [], {}, []
for names, cls, url in GROUPS:
    for n in names:
        if not re.fullmatch(r"[\u4e00-\u9fa5]{2}", n):
            bad.append(n)
            continue
        miss = [c for c in n if c not in pool]
        if miss:
            for c in miss:
                outpool[c] = outpool.get(c, 0) + 1
            continue
        if n in have:
            continue
        have.add(n)
        taste = [float(pool[c]["雅度"]) for c in n]
        raw = [RAW.get(c, {}) for c in n]
        rows.append({
            "名": n, "类": cls, "篇名": ("2025 年户籍统计" if cls == SRC_HUKOU else
                                      ("新生花名册" if cls == SRC_ROSTER else "诗经／楚辞")),
            "来源": url, "可用": 1, "雅度均": round(sum(taste) / len(taste), 2),
            "五行": "·".join((r.get("五行值") or "—") for r in raw),
            "康和": sum(int(r.get("康熙笔画") or 0) for r in raw),
            "简和": sum(int(r.get("简体笔画") or 0) for r in raw),
            "声调": "-".join(str(tone_of(r.get("拼音"))) for r in raw),
        })
        added.append(n)

rows.sort(key=lambda r: (-float(r["雅度均"]), r["名"]))
with open("naming/data/ya_names.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["名", "类", "篇名", "来源", "可用", "雅度均", "五行", "康和", "简和", "声调"])
    w.writeheader()
    w.writerows(rows)

js = [{"n": r["名"], "k": r["篇名"], "c": r["来源"], "w": r["五行"], "kx": int(r["康和"]), "cn": int(r["简和"]), "t": r["声调"]} for r in rows]
with open("web/ya_names.js", "w", encoding="utf-8") as f:
    f.write('window.YA_NAMES={"v":"p182","names":' + json.dumps(js, ensure_ascii=False, separators=(",", ":")) + "};\n")

print("旧库 %d 条 → 新增 %d 条 → 现 %d 条" % (len(old), len(added), len(rows)))
print("新增：" + " ".join(added))
print("池外字 %d 个：%s" % (len(outpool), " ".join(sorted(outpool))))
# 池外字清单落盘：下一轮扩字池直接用（字, 挡住的名字）
blocked = {}
for names, cls, url in GROUPS:
    for n in names:
        for c in n:
            if c not in pool:
                blocked.setdefault(c, [])
                if n not in blocked[c]:
                    blocked[c].append(n)
with open("work/p182/池外字.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(["字", "挡住的名字", "名字数"])
    for c, ns in sorted(blocked.items(), key=lambda kv: -len(kv[1])):
        w.writerow([c, "、".join(ns), len(ns)])
print("池外字清单 →", "work/p182/池外字.csv")
if bad:
    print("格式不合格跳过：", bad)
print("ya_names.js", os.path.getsize("web/ya_names.js"), "B")
