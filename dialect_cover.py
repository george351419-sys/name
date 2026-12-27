# -*- coding: utf-8 -*-
"""P73 方言覆盖：把「我们只覆盖粤语」这件事算成数，写进页面。

为什么要单独一个模块：报告和一页纸里「方言撞音」说得最肯定，而它背后只有一张
粤拼表（来自 Unihan 的 kCantonese 字段，不是方言词典）。覆盖率不摆出来，
读者就无从判断这句话该信几分。
"""
from __future__ import annotations

import csv
import os
import re

_HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(_HERE, "data")

# 没有权威单字音表的方言：写清「为什么是 0」，而不是留空
NO_TABLE = [
    ("闽南语", "台罗／白话字只有《厦英大辞典》等纸质辞书，没有可机读的逐字音表"),
    ("吴语", "各地差异过大，无统一的逐字音表；上海话有零散字表，覆盖不到名池"),
    ("客家话", "有《客英大辞典》传统，无可用的逐字音数据"),
]


def _rows(name):
    with open(os.path.join(DATA, name), encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


# P74：有值率 ≠ 对不对。定种子抽 N 个字，去汉典（zdic）取「广东话」读音逐字比。
CHECK_SEED = 74


def check_stats():
    """抽样核对结果。判定是「我方读音 ∈ 汉典列出的读音」——单音字算严，多音字只算命中其一。"""
    rows = _rows("cant_check.csv")
    ok, bad, miss, multi = [], [], [], []
    for r in rows:
        v = (r.get("结论") or "").strip()
        if v == "不一致":
            bad.append(r)
        elif v in ("取不到", "我方缺"):
            miss.append(r)
        elif v.startswith("一致"):
            ok.append(r)
            if "多音" in v:
                multi.append(r)
    n = len(rows)
    judgeable = n - len(miss)
    return {
        "seed": CHECK_SEED, "n": n, "ok": len(ok), "bad": bad, "miss": miss,
        "multi": len(multi), "judgeable": judgeable,
        "rate": round(100.0 * len(ok) / judgeable, 1) if judgeable else None,
        "src": "汉典（zdic.net）「广东话」栏",
        "why": ("判定方式是「我方粤拼在汉典列出的读音里」：单音字要完全对得上才算过，"
                "多音字只要命中其中之一就算过——对多音字是宽口径。"),
    }


# P75：音韵路比粤拼更靠里——中古声母是「音韵五行」的唯一输入，它错了整条音韵路都错。
# 同样定种子抽 12 字，去汉典「中古音」栏比声母。
YIN_SEED = 75


def check_yinyun():
    rows = _rows("yinyun_check.csv")
    ok, bad, miss, diff, alias = [], [], [], [], []
    for r in rows:
        v = (r.get("结论") or "").strip()
        if v == "不一致":
            bad.append(r)
        elif v in ("取不到", "我方缺", "汉典无此栏"):
            miss.append(r)
        elif v.startswith("口径差异"):
            diff.append(r)
        elif v.startswith("一致"):
            ok.append(r)
            if "异名" in v:
                alias.append(r)
    judgeable = len(rows) - len(miss)
    return {
        "seed": YIN_SEED, "n": len(rows), "ok": len(ok), "bad": bad, "miss": miss,
        "diff": diff, "alias": alias, "judgeable": judgeable, "rows": rows,
        "rate": round(100.0 * len(ok) / judgeable, 1) if judgeable else None,
        "src": "汉典（zdic.net）「中古音」栏（依《廣韻》）",
        "why": ("本表是切韵音位口径，把轻唇四母（非敷奉微）并入重唇（帮滂並明）；"
                "汉典按《廣韻》分列。两种都归唇音、五行同为羽，所以这一条不影响音韵五行，只是口径不同。"),
    }


# P76：双值声母（匣/見）与空声母——随机抽样碰不到的那 88 个字，单独问一遍汉典。
DUAL_SEED = 76


def check_dual():
    rows = _rows("yinyun_dual_check.csv")
    b = {}
    for r in rows:
        b.setdefault((r.get("结论") or "").strip(), []).append(r)
    judgeable = [r for r in rows if r["结论"] not in ("取不到", "汉典无此栏")]
    multi = [r for r in judgeable if len([x for x in (r["本表声母"] or "").split("/") if x]) >= 2]
    anomalies = [r for r in rows if (r.get("结论") or "").strip() not in ("真多读", "一致")]
    return {
        "seed": DUAL_SEED, "n": len(rows), "rows": rows, "buckets": {k: len(v) for k, v in b.items()},
        "judgeable": len(judgeable), "multi": len(multi), "anomalies": anomalies,
        "bad": len(b.get("录错", [])) + len(b.get("不一致", [])),
        "src": "汉典（zdic.net）「中古音」栏（依《廣韻》）",
        "why": ("双值不是错，是「这个字真有两个读」。我们把五行按主读取，"
                "只有当名字实际读的是另一读时才会错——而名字读哪个音，机器没有上下文可判。"),
    }


def stats():
    pool = [r["字"] for r in _rows("taste.csv")]
    dia = {r["字"]: r for r in _rows("dialect.csv")}
    yin = {r["字"]: r for r in _rows("yinyun.csv")}

    def has_cant(c):
        return bool((dia.get(c, {}).get("粤拼") or "").strip())

    def has_yin(c):
        return bool((yin.get(c, {}).get("音韵五行") or "").strip())

    c_hit = [c for c in pool if has_cant(c)]
    y_hit = [c for c in pool if has_yin(c)]
    y_miss = [c for c in pool if not has_yin(c)]

    # 来源列可能带括注（「汉典广东话（多音取首：…）」），归一成简短来源名再拼
    src = sorted({re.sub(r"（.*?）", "", (r.get("方言来源") or "").strip()).strip()
                  for r in dia.values()} - {""})
    return {
        "pool": len(pool),
        "cant": {"n": len(c_hit), "pct": round(100.0 * len(c_hit) / len(pool), 1),
                 "rows": len(dia), "src": "、".join(src) or "—"},
        "yinyun": {"n": len(y_hit), "pct": round(100.0 * len(y_hit) / len(pool), 1),
                   "rows": len(yin), "miss": y_miss},
        "none": [{"name": n, "why": w} for n, w in NO_TABLE],
        "check": check_stats(),
        "ycheck": check_yinyun(),
        "dualchk": check_dual(),
    }


def lines():
    s = stats()
    out = []
    out.append("粤语：名池 %d 字里 %d 字有粤拼，覆盖 %.1f%%；字表共 %d 行，来源字段全部是 %s。"
               % (s["pool"], s["cant"]["n"], s["cant"]["pct"], s["cant"]["rows"], s["cant"]["src"]))
    out.append("音韵路：名池 %d 字里 %d 字有中古音韵五行，覆盖 %.1f%%%s。"
               % (s["pool"], s["yinyun"]["n"], s["yinyun"]["pct"],
                  ("；缺 " + "、".join(s["yinyun"]["miss"])) if s["yinyun"]["miss"] else ""))
    ck = s["check"]
    if ck and ck["rate"] is not None:
        out.append("粤拼对不对：定种子 %d 从名池抽 %d 字，逐个去%s对读音，一致 %d 字（一致率 %.1f%%），"
                   "不一致 %d 字、取不到 %d 字；其中 %d 字是多音字、只命中其中之一。"
                   % (ck["seed"], ck["n"], ck["src"], ck["ok"], ck["rate"],
                      len(ck["bad"]), len(ck["miss"]), ck["multi"]))
    yk = s.get("ycheck")
    if yk and yk["rate"] is not None:
        out.append("中古声母对不对：定种子 %d 抽 %d 字，去%s比声母，完全一致 %d 字（%.1f%%），"
                   "口径差异 %d 字（轻唇归重唇，五行不变），真不一致 %d 字。"
                   % (yk["seed"], yk["n"], yk["src"], yk["ok"], yk["rate"], len(yk["diff"]), len(yk["bad"])))
    dk = s.get("dualchk")
    if dk and dk["n"]:
        out.append("双值声母：名池内 %d 个可疑字全查（不抽样），%s；其中真不一致 %d 行。"
                   % (dk["n"], "、".join("%s %d" % (k, v) for k, v in dk["buckets"].items()), dk["bad"]))
    for x in s["none"]:
        out.append("%s：0%%（%s）。" % (x["name"], x["why"]))
    return out


def text():
    return "".join(lines())


if __name__ == "__main__":
    for l in lines():
        print(l)
