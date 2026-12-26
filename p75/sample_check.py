# -*- coding: utf-8 -*-
"""P75 中古声母抽样核对：从名池定种子抽 12 字，去汉典「中古音」栏比声母。

为什么要做：音韵路（P73 覆盖 99.8%）比粤拼更靠里——中古声母是「音韵五行」的唯一输入，
这个字段错了，整条音韵路都在错，而它从来没被外部核过。

用法：
    PYTHONPATH=. python3 work/p75/sample_check.py
    PYTHONPATH=. python3 work/p75/sample_check.py --offline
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

SEED = 75
N = 12
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")
OUT = os.path.join("naming", "data", "yinyun_check.csv")

# 同母异名：只在「同一音位」时算等价。云/以 是喻母三等与四等，不能互换。
ALIAS = {"禪": "常", "孃": "娘"}
# 轻唇归重唇：本表（切韵音位口径）把 非敷奉微 并入 帮滂並明；汉典按《廣韻》分列。
# 这一归并不改变「五音」（都是唇音→羽），所以不影响音韵五行——但必须写明，不能当「一致」糊过去。
LIGHT = {"非": "幫", "敷": "滂", "奉": "並", "微": "明"}


def _rows(name):
    with open(os.path.join("naming", "data", name), encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def pool():
    return [r["字"] for r in _rows("taste.csv")]


def ours():
    return {r["字"]: (r["中古声母"] or "").strip() for r in _rows("yinyun.csv")}


def zdic_initial(ch: str):
    """取汉典「中古音」栏的声母（「來母 侵韻 …」→ 來）。

    返回 (声母 or None, 全条, 状态)，状态三取一：ok / nocolumn（页面正常但没这一栏）/ fail（没抓到）。
    """
    # 简体字页常常没有「中古音」栏——漢典把音韵数据挂在繁体字页上（继→繼、谱→譜）。
    # 所以先试本字，读不到中古音就转繁体再试一次；这一步不转，会把 6 个本来有数据的字记成「无此栏」。
    got = _fetch_initial(ch)
    if got[2] == "nocolumn":
        try:
            import zhconv
            tr = zhconv.convert(ch, "zh-hant")
        except Exception:
            tr = ch
        if tr != ch:
            alt = _fetch_initial(tr)
            if alt[2] == "ok":
                return (alt[0], alt[1], "ok", tr)
            if alt[2] == "fail" and got[2] == "nocolumn":
                return (None, "", "fail", tr)
    return (got[0], got[1], got[2], ch)


def _fetch_initial(ch: str):
    url = "https://www.zdic.net/hans/" + "".join("%" + "%02X" % b for b in ch.encode("utf-8"))
    for attempt in range(4):
        try:
            r = subprocess.run(["curl", "-sL", "--max-time", "30", "-A", UA, url],
                               capture_output=True, timeout=45)
            html = r.stdout.decode("utf-8", "ignore")
        except Exception:
            html = ""
        # 「读到了」不能只看有没有 zdic 字样：限流时也会返回一个薄薄的拦截页。
        # 判据改成「音韵栏里至少有一行」——近代音在，说明这一页的音韵数据确实读到了。
        # 判据是「音韵栏真的有行」：标签的 class 是 phon-defs__label（不是「近代音」这种字面，
        # 有的字只有国际音标／广东话几行，没有近代音——上一版按字面判，结果把好页全判成薄页）。
        thin = (not html) or ("phon-defs__label" not in html)
        if thin:
            time.sleep(4.0 * (attempt + 1))          # 抓空/被拦＝重试（P74 的教训）
            continue
        m = re.search(r"中古音</dt>\s*<dd[^>]*>([^<]+)</dd>", html)
        if not m:
            return (None, "", "nocolumn")            # 音韵栏读到了，就是没有中古音这一行
        mm = re.match(r"\s*([^\s母]{1,2})母", m.group(1))
        return ((mm.group(1).strip() if mm else None), m.group(1).strip(), "ok")
    return (None, "", "fail")


def judge(a: str, b: str, st: str = "ok"):
    if st == "fail":
        return "取不到", ""
    if st == "nocolumn" or not b:
        return "汉典无此栏", ""
    if not a:
        return "我方缺", ""
    A = [x.strip() for x in a.split("/") if x.strip()]
    if b in A:
        return "一致", ""
    if any(ALIAS.get(b) == x or ALIAS.get(x) == b for x in A):
        return "一致（同母异名）", "%s＝%s" % (a, b)
    if LIGHT.get(b) and LIGHT[b] in A:
        return "口径差异（轻唇归重唇）", "汉典 %s母 属轻唇，本表并入 %s母；五音同为唇音，五行不变" % (b, LIGHT[b])
    return "不一致", "我方 %s母 ／ 汉典 %s母" % (a, b)


def main() -> int:
    p, od = pool(), ours()
    sample = random.Random(SEED).sample(sorted(p), N)
    rows = []
    old = {}
    # --resume：只补抓上次判「取不到」的字，别为了 12 个字把整站又打一遍。
    # 汉典对连发请求会限流，重试次数不够时会连原本读得到的字一起判成取不到。
    if "--resume" in sys.argv and os.path.exists(OUT):
        with open(OUT, encoding="utf-8-sig") as f:
            old = {r["字"]: r for r in csv.DictReader(f)}
        sample = [c for c in sample
                  if (old.get(c, {}).get("结论") in ("取不到", "汉典无此栏"))] or sample[:0]
        print("续抓", len(sample), "字：" + "".join(sample))
    for i, ch in enumerate(sample, 1):
        ini, full, st, used = zdic_initial(ch)
        verdict, note = judge(od.get(ch, ""), ini or "", st)
        if used != ch and st == "ok":
            note = ("查的是繁体页「%s」；" % used) + note if note else ("查的是繁体页「%s」" % used)
        rows.append({"字": ch, "工具声母": od.get(ch, ""), "汉典声母": ini or "",
                     "汉典中古音全条": full, "结论": verdict, "备注": note})
        print("%2d/%d %s  %-3s vs %-3s  %s" % (i, N, ch, od.get(ch, "") or "—", ini or "—", verdict))
        time.sleep(3.0)
    if old:
        merged = []
        with open(OUT, encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                if r["字"] in {x["字"] for x in rows}:
                    r = next(x for x in rows if x["字"] == r["字"])
                merged.append(r)
        rows = merged
    with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["字", "工具声母", "汉典声母", "汉典中古音全条", "结论", "备注"])
        w.writeheader()
        w.writerows(rows)
    print("写出", OUT, len(rows), "行")
    return 0


def check_stats():
    path = os.path.join("naming", "data", "yinyun_check.csv")
    if not os.path.exists(path):
        return None
    rows = _rows("yinyun_check.csv")
    ok, bad, miss, alias = [], [], [], []
    for r in rows:
        v = (r.get("结论") or "").strip()
        if v == "不一致":
            bad.append(r)
        elif v in ("取不到", "我方缺", "汉典无此栏"):
            miss.append(r)
        elif v.startswith("口径差异"):
            alias.append(r)                      # 单列：不算一致，也不算错
        elif v.startswith("一致"):
            ok.append(r)
    judgeable = len(rows) - len(miss)
    return {"seed": SEED, "n": len(rows), "ok": len(ok), "bad": bad, "miss": miss,
            "alias": alias, "judgeable": judgeable,
            "rate": round(100.0 * len(ok) / judgeable, 1) if judgeable else None,
            "diff": [r for r in rows if (r.get("结论") or "").startswith("口径差异")],
            "rows": rows,
            "src": "汉典（zdic.net）「中古音」栏（依《廣韻》）"}


if __name__ == "__main__":
    if "--offline" in sys.argv:
        s = check_stats()
        print(s and "抽样 %d 字：一致 %d（其中同母异名 %d）／不一致 %d／取不到 %d｜一致率 %.1f%%"
              % (s["n"], s["ok"], len(s["alias"]), len(s["bad"]), len(s["miss"]), s["rate"]))
    else:
        sys.exit(main())
