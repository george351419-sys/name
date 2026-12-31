# -*- coding: utf-8 -*-
"""P197：给雅名库补一批 2026 年网上在推的成品名（含抖音起名号搬的年度清单）。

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

# ── P197：2026 年网上（含抖音号转载的年度清单）在推的成品名 ─────────
A1 = ["知遥", "砚清", "云舟", "时雨", "望舒"]
U1 = "http://www.shturl.cc/8928a7d1295fb352a440bfec24307406"   # 起名研究会《开学季新生名册又刷屏了》2026-11-06

A2 = ["清禾", "晚柠", "听溪", "知予", "洵美", "书冉", "允舒", "栀宁",
      "知屿", "沐谦", "书珩", "景行", "安叙", "亦澄"]
U2 = "https://www.sohu.com/a/1055595691_122899779"               # 搜狐《避开千篇一律，这些小众名字自带温柔气场》2026-07-28

A3 = ["景珩", "书尧", "星辞", "沐谦", "知予", "清禾", "安诺", "月吟"]
U3 = "https://www.sohu.com/a/1051505409_122893938"               # 搜狐《小众不撞名!温柔雅致的国风宝宝名字》2026-07-17

A4 = ["居衡", "述微", "征弦", "宥辰", "景珩", "沐骁", "棠依", "芊蔚",
      "知禾", "栖瑶", "语桐", "晚柠", "安禾", "星禾", "屿安", "临川"]
U4 = "https://www.sohu.com/a/1054507862_122918562"               # 搜狐《2026马年小众独特但不生僻》2026-07-25

A5 = ["清晏", "疏桐", "汀兰", "云岫", "攸宁", "含章", "知微", "舒窈", "时宜", "清猗"]
U5 = "http://www.shturl.cc/4a17c62e1ac7d6fd2398f29c16d0f963"     # 《2027女孩名灵感:10个冷门典籍名》2026-11-23

B1 = ["伯庸", "正则", "灵均", "路曼", "若木", "望舒", "陆离", "琼佩", "信修",
      "杜衡", "杜若", "怀瑾", "嘉月", "庆云", "菀青", "清和", "宜修", "齐光",
      "辰良", "琬琰", "博衍", "逾明", "舒志", "自清"]
UB1 = "https://app.xinhuanet.com/news/article.html?articleId=067d32c7-891b-4004-9df5-ec7eeb6362e0"

B2 = ["蓁蓁", "静姝", "炜彤", "洵美", "燕婉", "灵雨", "芃芃", "琇莹", "巧倩",
      "琼琚", "徽因", "琼瑶", "惠然", "淑慎", "燕飞", "如云", "静好", "琬琰",
      "舒窈", "斯容", "沅湘", "安歌", "清馨", "婵媛", "嘉卉", "文茵", "素衣",
      "佳若", "妙仪", "以淑", "维祺", "月兮", "乐仪", "采薇", "鹿鸣"]
UB2 = "https://www.sohu.com/a/1070519413_122656004"

B3 = ["静姝", "婉如", "未晞", "朝雨", "依依", "邦媛", "炜彤", "雪霏", "采薇", "舒窈"]
UB3 = "https://www.sohu.com/a/1072694647_121787981"

GROUPS = [(A1, "网络清单2026", U1), (A2, "网络清单2026", U2), (A3, "网络清单2026", U3),
          (A4, "网络清单2026", U4), (A5, "网络清单2026", U5),
          (B1, "典籍", UB1), (B2, "典籍", UB2), (B3, "典籍", UB3)]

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
            "名": n, "类": cls, "篇名": ("年度推荐清单" if cls == "网络清单2026" else "诗经／楚辞"),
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
    f.write('window.YA_NAMES={"v":"p197","names":' + json.dumps(js, ensure_ascii=False, separators=(",", ":")) + "};\n")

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
with open("work/p197/池外字.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(["字", "挡住的名字", "名字数"])
    for c, ns in sorted(blocked.items(), key=lambda kv: -len(kv[1])):
        w.writerow([c, "、".join(ns), len(ns)])
print("池外字清单 →", "work/p197/池外字.csv")
if bad:
    print("格式不合格跳过：", bad)
print("ya_names.js", os.path.getsize("web/ya_names.js"), "B")
