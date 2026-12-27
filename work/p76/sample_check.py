# -*- coding: utf-8 -*-
"""P76 可疑行核对：双值声母（`匣/見`）与空声母到底站不站得住。

为什么要做：P75 随机抽 12 字，根本抽不到这 88 个字（名池内经双值 86、空 2）。
而双值意味着「哪个读都行」——若两个读分属不同五音，五行怎么算都说得通，
这正是打分里最难向用户解释的噪声。

用法：
    PYTHONPATH=. python3 work/p76/sample_check.py            # 抓取 + 写 csv
    PYTHONPATH=. python3 work/p76/sample_check.py --resume   # 只补上次没定论的
    PYTHONPATH=. python3 work/p76/sample_check.py --offline  # 只出统计与影响上限
"""
from __future__ import annotations

import csv
import os
import random
import re
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)

SEED = 76
N = 15
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")
OUT = os.path.join("naming", "data", "yinyun_dual_check.csv")
ALIAS = {"禪": "常", "孃": "娘", "羣": "群", "牀": "崇"}
LIGHT = {"非": "幫", "敷": "滂", "奉": "並", "微": "明"}
# 汉典另有「喻以母」「審生母」「照章母」这种双字母名（前字是类、后字才是母）
# 汉典的双字母名不止喻/審/照三家：牀崇、牀船、審書、穿昌、穿初 都是「类＋母」写法。
# 不归一，这些字会被判成「单读（另一读无据）」——错在我们没读懂写法，不是表里多录了读。
PREFIXED = {"喻以": "以", "喻云": "云", "審生": "生", "審書": "書",
            "照章": "章", "照莊": "莊", "照知": "知",
            "牀崇": "崇", "牀船": "船", "穿昌": "昌", "穿初": "初"}


def same_initial(a: str, b: str) -> bool:
    """两个母名是否指同一个音位：含同母异名与轻唇/重唇的互认。"""
    if a == b or ALIAS.get(a) == b or ALIAS.get(b) == a:
        return True
    if LIGHT.get(a) == b or LIGHT.get(b) == a:
        return True
    return False
WUXING = {"宫": "土", "商": "金", "角": "木", "徵": "火", "羽": "水"}


def _rows(name):
    with open(os.path.join("naming", "data", name), encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def pool_chars():
    return [r["字"] for r in _rows("taste.csv")]


def suspicious():
    """名池里声母可疑的字：双值 / 空。"""
    pool = set(pool_chars())
    rows = _rows("yinyun.csv")
    return [r for r in rows if r["字"] in pool and ("/" in r["中古声母"] or not r["中古声母"].strip())]


def initial_map():
    """从单值行反推「声母→五音」，用它算第二读会把五行带到哪里。"""
    import collections
    m = collections.defaultdict(collections.Counter)
    for r in _rows("yinyun.csv"):
        s = r["中古声母"]
        if s and "/" not in s and "·" in r["五音"]:
            m[s][r["五音"].split("·")[0]] += 1
    return {k: v.most_common(1)[0][0] for k, v in m.items()}


def _fetch(ch: str):
    url = "https://www.zdic.net/hans/" + "".join("%" + "%02X" % b for b in ch.encode("utf-8"))
    for attempt in range(4):
        try:
            r = subprocess.run(["curl", "-sL", "--max-time", "30", "-A", UA, url],
                               capture_output=True, timeout=45)
            html = r.stdout.decode("utf-8", "ignore")
        except Exception:
            html = ""
        if (not html) or ("phon-defs__label" not in html):
            time.sleep(4.0 * (attempt + 1))
            continue
        m = re.search(r"中古音</dt>\s*<dd[^>]*>([^<]+)</dd>", html)
        if not m:
            return ([], "", "nocolumn")
        full = m.group(1).strip()
        # 一条 dd 里可能并列多个读音（「匣母 …；見母 …」），全部收下
        inis = []
        for x in re.findall(r"([^\s；，、]{1,2})母", full):
            x = PREFIXED.get(x, x)          # 喻以→以、審生→生、照章→章
            x = ALIAS.get(x, x)
            if x not in inis:
                inis.append(x)
        return (inis, full, "ok")
    return ([], "", "fail")


def zdic_initials(ch: str):
    inis, full, st = _fetch(ch)
    if st == "nocolumn":
        try:
            import zhconv
            tr = zhconv.convert(ch, "zh-hant")
        except Exception:
            tr = ch
        if tr != ch:
            inis2, full2, st2 = _fetch(tr)
            if st2 == "ok":
                return (inis2, full2, "ok", tr)
            if st2 == "fail":
                return ([], "", "fail", tr)
    return (inis, full, st, ch)


def judge(row, hd, st):
    ours = [x.strip() for x in (row["中古声母"] or "").split("/") if x.strip()]
    if st == "fail":
        return "取不到", ""
    if st == "nocolumn":
        return "汉典无此栏", ""
    if not ours:
        return ("我方缺", "汉典列 " + "/".join(hd)) if hd else ("无法判断", "")
    # 逐读对上号（允许同母异名、轻唇↔重唇）
    pair = [(x, next((y for y in hd if same_initial(x, y)), None)) for x in ours]
    hit = [p for p in pair if p[1]]
    if len(ours) >= 2:
        if len(hit) >= 2:
            if all(not same_initial(a, b) for a, b in [(x, x) for x in []]):
                pass
            # 两读都对上，但若对上的其实是轻唇/重唇互换，则算口径差异而非真多读
            light = any(LIGHT.get(p[0]) == p[1] or LIGHT.get(p[1]) == p[0] for p in hit)
            return ("口径差异（轻唇归重唇）" if light else "真多读"), "汉典列 " + "/".join(hd)
        if len(hit) == 1:
            return "单读（另一读无据）", "汉典只有 %s，本表另有 %s" % (hit[0][1], "、".join(p[0] for p in pair if not p[1]))
        return "录错", "汉典列 " + ("/".join(hd) or "—")
    return ("一致", "") if hit else ("不一致", "我方 %s ／ 汉典 %s" % ("/".join(ours), "/".join(hd)))


def alt_wuxing(row, mp):
    """第二读会把五行带到哪：返回 (第二读, 五音, 五行) 或 None。"""
    ours = [x.strip() for x in (row["中古声母"] or "").split("/") if x.strip()]
    if len(ours) < 2 or "·" not in (row["五音"] or ""):
        return None
    cur = row["五音"].split("·")[0]
    for x in ours:
        k = mp.get(x)
        if k and k != cur:
            return (x, k, WUXING.get(k, ""))
    return None


def impact():
    """双值字取另一读，对总分的最大影响（解析上限）。

    音韵五行只经两条路进总分：①字义/音韵双路旁证 → 五格分 quality-shape 侧 +0.10×ratio（权重 shape 0.07）；
    ②同五音堆叠 → 音韵子分 −0.05（权重 phonetic 0.12）。两条都是线性小项。
    """
    from naming import caliber
    W = caliber.weights(caliber.W_DEFAULT_DIALECT)
    dual_step = 0.10 / 3.0                      # 三字名里一个字翻转，ratio 变 1/3
    shape = W["shape"] * dual_step
    stack = W["phonetic"] * 0.05
    return {"shape": shape, "stack": stack, "total": shape + stack,
            "phonetic_w": W["phonetic"], "shape_w": W["shape"]}


def _norm_hd(hd: str):
    out = []
    for x in [y for y in hd.split("/") if y]:
        out.append(ALIAS.get(PREFIXED.get(x, x), PREFIXED.get(x, x)))
    return out


def rejudge() -> int:
    """--rejudge：不联网，用当前归一表把已有 csv 重判一遍（汉典原文都在 csv 里）。"""
    rows = _rows("yinyun_dual_check.csv")
    by = {r["字"]: r for r in _rows("yinyun.csv")}
    changed = 0
    for r in rows:
        if r["结论"] in ("取不到", "汉典无此栏", "我方缺", "无法判断"):
            continue
        fake = {"中古声母": by.get(r["字"], {}).get("中古声母", r.get("本表声母", ""))}
        if fake["中古声母"] in ("（空）", ""):
            fake["中古声母"] = ""
        new_v, new_n = judge(fake, _norm_hd(r["汉典声母"] or ""), "ok")
        if new_v != r["结论"]:
            print("重判 %s：%s → %s" % (r["字"], r["结论"], new_v))
            changed += 1
            r["结论"], r["备注"] = new_v, new_n
    _dump(rows)
    print("重判完成，改动 %d 行" % changed)
    return 0


def main() -> int:
    rows = suspicious()
    chars = [r["字"] for r in rows]
    sample = random.Random(SEED).sample(sorted(chars), N)
    mp = initial_map()
    old = {}
    if "--all" in sys.argv:
        # P77：不抽样了，把 88 个可疑字全查完。已定论的不重抓，只补「取不到／无此栏」。
        if os.path.exists(OUT):
            with open(OUT, encoding="utf-8-sig") as f:
                old = {r["字"]: r for r in csv.DictReader(f)}
        sample = [c for c in sorted(chars)
                  if old.get(c, {}).get("结论") in (None, "取不到", "汉典无此栏")]
        print("全量补查", len(sample), "字（已有定论 %d 字）" % len(old))
    elif "--resume" in sys.argv and os.path.exists(OUT):
        with open(OUT, encoding="utf-8-sig") as f:
            old = {r["字"]: r for r in csv.DictReader(f)}
        sample = [c for c in sample if old.get(c, {}).get("结论") in ("取不到", "汉典无此栏")]
        print("续抓", len(sample), "字：" + "".join(sample))
    by_ch = {r["字"]: r for r in rows}
    out_rows = []
    for i, ch in enumerate(sample, 1):
        r = by_ch[ch]
        hd, full, st, used = zdic_initials(ch)
        verdict, note = judge(r, hd, st)
        if used != ch and st == "ok":
            note = ("查的是繁体页「%s」；" % used) + note
        out_rows.append({"字": ch, "本表声母": r["中古声母"] or "（空）", "本表五音": r["五音"],
                         "本表五行": r["音韵五行"], "汉典声母": "/".join(hd),
                         "结论": verdict, "备注": note})
        print("%2d/%d %s %-7s %-22s %s" % (i, N, ch, r["中古声母"] or "空", "/".join(hd) or "—", verdict))
        if "--all" in sys.argv:                    # 全量模式边跑边落盘，限流中断也不白跑
            allrows = dict(old)
            allrows.update({x["字"]: x for x in out_rows})
            _dump(allrows.values())
        time.sleep(3.0)
    if old:
        for x in out_rows:
            old[x["字"]] = x
        out_rows = list(old.values())
    _dump(out_rows)
    print("写出", OUT, len(out_rows), "行")
    return 0


def _dump(rows):
    rows = sorted(rows, key=lambda r: r["字"])
    with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["字", "本表声母", "本表五音", "本表五行",
                                          "汉典声母", "结论", "备注"])
        w.writeheader()
        w.writerows(rows)


def check_stats():
    path = os.path.join("naming", "data", "yinyun_dual_check.csv")
    if not os.path.exists(path):
        return None
    rows = _rows("yinyun_dual_check.csv")
    mp = initial_map()
    by_ch = {r["字"]: r for r in _rows("yinyun.csv")}
    buckets = {}
    for r in rows:
        buckets.setdefault((r.get("结论") or "").strip(), []).append(r)
    judgeable = [r for r in rows if r["结论"] not in ("取不到", "汉典无此栏")]
    multi = [r for r in judgeable if len([x for x in (r["本表声母"] or "").split("/") if x]) >= 2]
    flipped = []
    for r in multi:
        a = alt_wuxing(by_ch.get(r["字"], {}), mp)
        if a:
            flipped.append((r["字"], r["本表五行"], a[2]))
    anomalies = [r for r in rows if (r.get("结论") or "").strip() not in ("真多读", "一致")]
    return {"seed": SEED, "n": len(rows), "buckets": {k: len(v) for k, v in buckets.items()},
            "rows": rows, "multi": multi, "flipped": flipped, "anomalies": anomalies,
            "judgeable": len(judgeable), "impact": impact(), "target": len(rows),
            "src": "汉典（zdic.net）「中古音」栏（依《廣韻》）"}


if __name__ == "__main__":
    if "--rejudge" in sys.argv:
        sys.exit(rejudge())
    if "--offline" in sys.argv:
        s = check_stats()
        if not s:
            print("还没有 yinyun_dual_check.csv")
        else:
            print("抽样 %d 行：" % s["n"] + "／".join("%s %d" % (k, v) for k, v in s["buckets"].items()))
            print("其中双值 %d 行，第二读会改五行的 %d 行：%s"
                  % (len(s["multi"]), len(s["flipped"]),
                     "、".join("%s %s→%s" % x for x in s["flipped"])))
            im = s["impact"]
            print("影响上限：五格侧 %.4f ＋ 堆叠侧 %.4f ＝ %.4f（shape %.2f／phonetic %.2f）"
                  % (im["shape"], im["stack"], im["total"], im["shape_w"], im["phonetic_w"]))
    else:
        sys.exit(main())
