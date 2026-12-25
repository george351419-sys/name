# -*- coding: utf-8 -*-
"""P74 粤拼抽样核对：从名池里定种子抽 30 字，去汉典（zdic）取「广东话」读音比对。

为什么要做：口径页现在只能说「粤语 100% 有值」，说不出「有多准」。
有值率是「表里有没有东西」，核对率才是「东西对不对」——后者才是读者真正想知道的。

用法：
    PYTHONPATH=. python3 work/p74/sample_check.py           # 抓取并写 naming/data/cant_check.csv
    PYTHONPATH=. python3 work/p74/sample_check.py --offline  # 不联网，只用已有 csv 出统计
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

SEED = 74
N = 30
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")
OUT = os.path.join("naming", "data", "cant_check.csv")


def pool_chars():
    with open(os.path.join("naming", "data", "taste.csv"), encoding="utf-8-sig") as f:
        return [r["字"] for r in csv.DictReader(f)]


def ours():
    with open(os.path.join("naming", "data", "dialect.csv"), encoding="utf-8-sig") as f:
        return {r["字"]: (r["粤拼"] or "").strip() for r in csv.DictReader(f)}


def zdic_cant(ch: str):
    """取汉典页面的「广东话」读音。取不到返回 None。"""
    url = "https://www.zdic.net/hans/" + "%" + "%".join("%02X" % b for b in ch.encode("utf-8"))
    for attempt in range(3):          # 抓取抖动（限流）不算「汉典没这字」，重试三次
        try:
            r = subprocess.run(["curl", "-sL", "--max-time", "30", "-A", UA, url],
                               capture_output=True, timeout=45)
            html = r.stdout.decode("utf-8", "ignore")
        except Exception:
            html = ""
        if "广东话" in html or "zdic" in html:
            m = re.search(r"广东话</dt>\s*<dd[^>]*>([^<]+)</dd>", html)
            if m:
                return m.group(1).strip()
        time.sleep(1.5 * (attempt + 1))
    return None
    m = re.search(r"广东话</dt>\s*<dd[^>]*>([^<]+)</dd>", html)
    return m.group(1).strip() if m else None


def norm(s: str):
    # 汉典把多个读音用空格分开（「baau3 paau3」），别只认逗号——第一版漏了空格，
    # 于是「豆 dau2 dau6」被判成不一致，其实我方 dau6 就在里面。
    s = (s or "").lower().replace("，", ",").replace("、", ",").replace(" ", ",")
    return [x.strip() for x in re.split(r"[,/;]", s) if x.strip()]


def judge(a: str, b: str):
    A, B = norm(a), norm(b)
    if not B:
        return "取不到", ""
    if not A:
        return "我方缺", ""
    inter = [x for x in A if x in B]
    if not inter:
        return "不一致", "我方 %s ／ 汉典 %s" % (a, b)
    if len(B) > 1 and len(inter) < len(A):
        return "多音（我方其一）", "汉典列 %s" % b
    if len(B) > 1:
        return "一致（多音之一）", "汉典列 %s" % b
    return "一致", ""


def main() -> int:
    pool = pool_chars()
    od = ours()
    sample = random.Random(SEED).sample(sorted(pool), N)
    rows = []
    for i, ch in enumerate(sample, 1):
        if "--offline" in sys.argv:
            break
        z = zdic_cant(ch)
        verdict, note = judge(od.get(ch, ""), z or "")
        rows.append({"字": ch, "工具粤拼": od.get(ch, ""), "汉典粤拼": z or "",
                     "结论": verdict, "备注": note})
        print("%2d/%d %s  %-8s vs %-12s %s" % (i, N, ch, od.get(ch, ""), z or "—", verdict))
        time.sleep(1.0)
    if rows:
        with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["字", "工具粤拼", "汉典粤拼", "结论", "备注"])
            w.writeheader()
            w.writerows(rows)
        print("写出", OUT, len(rows), "行")
    return 0


def stats():
    if not os.path.exists(OUT):
        return None
    with open(OUT, encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    n = len(rows)
    ok = [r for r in rows if r["结论"].startswith("一致") or r["结论"] == "多音（我方其一）"]
    bad = [r for r in rows if r["结论"] == "不一致"]
    miss = [r for r in rows if r["结论"] in ("取不到", "我方缺")]
    return {"rows": rows, "n": n, "ok": len(ok), "bad": bad, "miss": miss,
            "rate": round(100.0 * len(ok) / max(1, n - len(miss)), 1), "seed": SEED}


if __name__ == "__main__":
    if "--offline" not in sys.argv:
        sys.exit(main())
    s = stats()
    print(s and "抽样 %d 字：一致 %d／不一致 %d／取不到 %d，一致率 %.1f%%" %
          (s["n"], s["ok"], len(s["bad"]), len(s["miss"]), s["rate"]))
