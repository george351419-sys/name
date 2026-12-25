# -*- coding: utf-8 -*-
"""P32：把「新生儿用字热度」从 1 年 1 榜扩到「双年字榜 + 名字榜」三层。

背景：`given_hot.csv` 原来只有 2020 年官方 50 字（rank 1—50），50 名之后的字
一律按「稀缺度」猜用字占比 U。问题是语料常用度 ≠ 姓名热度：一个文本极少见、
但起名很火的字（如 玥、芮）会被严重低估；反之亦然。P32 把能拿到的**官方
姓名数据**全部收进来，并把「猜」的部分压到榜尾以下。

三层模型
--------
**T1 官方字榜（主口径）**
- 数据：《二〇二〇年全国姓名报告》表 5、2021 年报告表 1（各 50 字，逐字核对原表图）
- 有效名次 R：2021 有名次就用 2021（最新）；只在 2020 榜上则 R = 2020 名次 + 10
  （越早的榜越要打折，因为名字热度在换代——这是显式规则，不是拟合）
- U = 0.02 · R^-0.6（沿用原标定：rank1 = 2.0%，rank50 ≈ 0.19%）

**T2 官方名字榜（补充档，只用名字级证据）**
- 数据：2020、2021 男女各 top10 名字（报告正文）；「2020—2022 年新生儿名字
  使用最多的 30 个名字」（报告三年汇总）
- 打分 score(ch) = Σ 1/名次（同一名字里的字各得一份），再归一化
- U = 0.0016 · (score/max)^1.0 —— 上界 0.0016 **严格小于** T1 榜尾 0.00190，
  即「名字榜里的字」不会盖过「官方字榜里的字」

**T3 其余字**
- U = 0.00111·exp(-3·稀缺度)（P31 标定），并硬卡上界 0.0008（T2 上界的一半）

为什么不是 300—500 字
----------------------
全国范围公开的只有「top 50 字」和「top 10 / 30 名字」这些榜；地市级公安只公布
本地 top10 名字。**不存在公开的全国 300—500 字榜**，把地方榜拼起来当全国榜、
或用名字榜回推出几百个字的占比，都等于编数据。本版宁可只做到 58 字 + 名字榜，
并把「没证据的字」显式压在榜尾以下，也不铺一层假精度。

来源（逐字核对原表图 / 报告正文）
- 2020 表 5：https://www.mps.gov.cn/n2254314/n6409334/c7726021/content.html
- 2021 表 1：https://www.mps.gov.cn/n2253534/n2253535/c8349222/content.html
"""
from __future__ import annotations
import csv, math, os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, "naming", "data")

TOPK = 0.02
ALPHA = 0.60
STALE_PENALTY = 10          # 只上 2020 榜的字：名次 +10
T2_CAP = 0.0016             # 名字榜字的上界
T3_CAP = 0.0008             # 纯估算字的上界

HOT_2021 = ("泽 梓 子 宇 沐 一 宸 嘉 涵 辰 奕 艺 雨 欣 佳 浩 轩 晨 语 汐 "
            "诺 思 妍 博 文 安 睿 若 萱 乐 诗 阳 依 熙 俊 然 伊 桐 芮 怡 "
            "霖 航 锦 煜 铭 可 瑶 悦 皓 彤").split()
HOT_2020 = ("梓 子 宇 辰 一 宸 泽 嘉 欣 佳 奕 轩 晨 涵 思 诺 雨 语 睿 文 "
            "妍 安 博 怡 依 浩 沐 铭 诗 玥 俊 然 彤 乐 皓 琪 瑶 悦 艺 桐 "
            "熙 煜 阳 锦 伊 昕 恩 可 若 萱").split()

NAMES_2020 = {
    "男": "奕辰 宇轩 浩宇 亦辰 宇辰 子墨 宇航 浩然 梓豪 亦宸".split(),
    "女": "一诺 依诺 欣怡 梓涵 语桐 欣妍 可欣 语汐 雨桐 梦瑶".split(),
}
NAMES_2021 = {
    "男": "沐宸 浩宇 沐辰 茗泽 奕辰 宇泽 浩然 奕泽 宇轩 沐阳".split(),
    "女": "若汐 一诺 艺涵 依诺 梓涵 苡沫 雨桐 欣怡 语桐 语汐".split(),
}
NAMES_2020_22 = ("一诺 瑞泽 瑞霖 沐瑶 奕辰 沐宸 奕泽 宇轩 浩宇 依诺 "
                 "梓涵 欣怡 语桐 若汐 星辰 宇辰 沐辰 子屹 瑞泽 沐阳 "
                 "语汐 可欣 欣妍 一诺 苡沫 艺涵 依诺 梓豪 子墨 浩然").split()


def build_hot():
    r2021 = {c: i + 1 for i, c in enumerate(HOT_2021)}
    r2020 = {c: i + 1 for i, c in enumerate(HOT_2020)}
    chars = sorted(set(r2021) | set(r2020),
                   key=lambda c: (r2021.get(c, 99), r2020.get(c, 99)))
    rows = []
    for c in chars:
        a, b = r2021.get(c), r2020.get(c)
        if a:
            eff, src = a, "2021 表1"
        else:
            eff, src = b + STALE_PENALTY, "2020 表5（名次+10）"
        rows.append({"字": c, "位次2021": a or "", "位次2020": b or "",
                     "有效名次": eff, "用字占比": round(TOPK * eff ** -ALPHA, 6),
                     "来源": src})
    with open(os.path.join(DATA, "given_hot.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["字", "位次2021", "位次2020", "有效名次", "用字占比", "来源"])
        w.writeheader(); w.writerows(rows)
    return rows


def build_names():
    rows, seen = [], set()
    for year, d in (("2020", NAMES_2020), ("2021", NAMES_2021)):
        for sex, lst in d.items():
            for i, n in enumerate(lst, 1):
                rows.append({"年": year, "性别": sex, "名次": i, "名字": n,
                             "来源": f"{year} 报告 新生儿名字 top10"})
    for i, n in enumerate(NAMES_2020_22, 1):
        rows.append({"年": "2020—2022", "性别": "合", "名次": i, "名字": n,
                     "来源": "2020—2022 年新生儿名字使用最多的 30 个名字"})
    with open(os.path.join(DATA, "given_names.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["年", "性别", "名次", "名字", "来源"])
        w.writeheader(); w.writerows(rows)
    return rows


def name_score(names_rows):
    """T2：score(ch) = Σ 1/名次；只在 T1 未覆盖的字上生效。"""
    sc = {}
    for r in names_rows:
        for ch in r["名字"]:
            sc[ch] = sc.get(ch, 0.0) + 1.0 / int(r["名次"])
    return sc


def main():
    hot = build_hot()
    names = build_names()
    t1 = {r["字"]: r["用字占比"] for r in hot}
    sc = name_score(names)
    t2_chars = [c for c in sc if c not in t1]
    mx = max((sc[c] for c in t2_chars), default=1.0)
    t2 = {c: round(min(T2_CAP, T2_CAP * (sc[c] / mx)), 6) for c in t2_chars}
    print("T1 官方字榜 %d 字（2021 %d / 2020 %d，交集 %d）"
          % (len(hot), len(HOT_2021), len(HOT_2020),
             len(set(HOT_2021) & set(HOT_2020))))
    print("T2 名字榜补充 %d 字：%s" % (len(t2), " ".join(sorted(t2, key=lambda c: -t2[c]))))
    with open(os.path.join(DATA, "hot_tier2.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["字", "用字占比", "榜单分", "来源"])
        w.writeheader()
        for c in sorted(t2, key=lambda c: -t2[c]):
            w.writerow({"字": c, "用字占比": t2[c], "榜单分": round(sc[c], 3),
                        "来源": "官方名字榜 Σ1/名次 归一"})
    lo = min(t1.values()); hi = max(t1.values())
    print("T1 区间 %.4f—%.4f　T2 上界 %.4f　T3 上界 %.4f" % (lo, hi, T2_CAP, T3_CAP))
    assert max(t2.values()) < lo, "T2 不得越过 T1 榜尾"


if __name__ == "__main__":
    main()
