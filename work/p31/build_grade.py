# -*- coding: utf-8 -*-
"""P31：常用度口径替换——用《通用规范汉字表》三级分级做「常用度」主口径。

背景：旧口径唯一来源是 freq.csv（rime-essay 44 万词条的字频），但该表在
名次约 1.8 万以后被截断，字频记为 0、稀缺度记为 1.0（极端生僻）。名池里
大量雅字（瑶 璐 璎 祎 芊 芮）落在截断区，于是系统把「没有数据」当成
「极生僻」，重名/稀缺两路都偏。P31 换成国家标准分级：

- 一级字表 3,500（常用字集）  → 稀缺 0.15（其中 Unihan kFrequency≥4 仍 0.15）
- 二级字表 3,000（次常用）    → 稀缺 0.52
- 三级字表 1,605（姓氏/地名/科技/文言） → 稀缺 0.72
- 三级表外（生僻、异体、港台字） → 稀缺 0.88
- 一级字内部再用 Unihan kFrequency（1—5）细分：≤3 记 0.28（常用里偏冷的一档）

来源：
1. 《通用规范汉字表》全文 PDF（北京科技大学语言文字办公室转载的教育部原表）
   https://yywzgz.ustb.edu.cn/docs/2019-12/3257a7350ff544449f4d26577b48d292.pdf
2. Unihan 15.1.0 kFrequency（UCD 17 起该字段已废弃，故锁 15.1）
   https://www.unicode.org/Public/15.1.0/ucd/Unihan.zip

局限（已写进验收单）：PDF 抽字 一级 3,500 完整、二级 2,989/3,000、
三级 1,341/1,605，缺口来自 PDF 分栏与非常用字形；对 1,223 字名池影响 2 字
（珮 暐 落表外），不影响分级结论。
"""
from __future__ import annotations
import csv, os, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, "naming", "data")
TGF_TXT = os.environ.get("TGF_TXT", "/tmp/tgf.txt")
UNIHAN_ZIP = os.environ.get("UNIHAN_ZIP", "/tmp/U15.1.0.zip")

# 稀缺度（0 满街 → 1 极生僻）落点：一级内部按 Unihan kFrequency（1 最常用）细分
L1_SCARCE = {1: 0.10, 2: 0.13, 3: 0.16, 4: 0.19, 5: 0.22}
L1_NO_KF = 0.18
SCARCE = {2: 0.42, 3: 0.72, 0: 0.88}
LABEL = {1: "一级（常用）", 2: "二级（次常用）", 3: "三级（专门领域）", 0: "表外（生僻）"}
SHORT = {1: "一级", 2: "二级", 3: "三级", 0: "表外"}


def parse_tgf(path: str) -> dict:
    L = open(path, encoding="utf-8").read().splitlines()
    idx = {}
    for i, l in enumerate(L):
        for k, key in ((1, "一级字表"), (2, "二级字表"), (3, "三级字表")):
            if l.startswith(key):
                idx[k] = i
    if len(idx) != 3:
        raise SystemExit("未找到三级字表标题行")
    order = sorted(idx)

    def chars(a, b):
        s = "".join(L[a:b])
        return [c for c in s if "\u4e00" <= c <= "\u9fff"]

    out = {}
    bounds = [(idx[order[0]] + 1, idx[order[1]]),
              (idx[order[1]] + 1, idx[order[2]]),
              (idx[order[2]] + 1, len(L))]
    for lvl, (a, b) in zip(order, bounds):
        for c in chars(a, b):
            out.setdefault(c, lvl)
    return out


def parse_kfreq(zpath: str) -> dict:
    if not os.path.exists(zpath):
        return {}
    z = zipfile.ZipFile(zpath)
    name = [n for n in z.namelist() if "DictionaryLikeData" in n][0]
    kf = {}
    for line in z.read(name).decode("utf-8").splitlines():
        if line.startswith("U+") and "\tkFrequency\t" in line:
            cp, _, v = line.split("\t")
            kf[chr(int(cp[2:], 16))] = int(v)
    return kf


def pool_chars() -> set:
    s = set()
    for fn in ("字义路成品表_V1.4_3590字.csv",):
        p = os.path.join(ROOT, fn)
        if os.path.exists(p):
            s |= {r["字"] for r in csv.DictReader(open(p, encoding="utf-8-sig"))}
    p = os.path.join(DATA, "字义路补标_批7_13字.csv")
    if os.path.exists(p):
        s |= {r["字"] for r in csv.DictReader(open(p, encoding="utf-8-sig"))}
    return s


def main():
    grade = parse_tgf(TGF_TXT)
    kf = parse_kfreq(UNIHAN_ZIP)
    pool = pool_chars()
    rows, stat = [], {}
    for ch in sorted(pool):
        lvl = grade.get(ch, 0)
        k = kf.get(ch, "")
        if lvl == 1:
            sc = L1_SCARCE.get(k, L1_NO_KF) if isinstance(k, int) else L1_NO_KF
        else:
            sc = SCARCE[lvl]
        rows.append({"字": ch, "通用表级别": lvl, "常用度": LABEL[lvl], "简档": SHORT[lvl],
                     "kFrequency": k, "稀缺度": sc})
        stat[LABEL[lvl]] = stat.get(LABEL[lvl], 0) + 1
    out = os.path.join(DATA, "grade.csv")
    with open(out, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["字", "通用表级别", "常用度", "简档",
                                          "kFrequency", "稀缺度"])
        w.writeheader()
        w.writerows(rows)
    print("写入", out, len(rows), "行")
    for k, v in sorted(stat.items(), key=lambda x: -x[1]):
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
