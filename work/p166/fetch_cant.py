# -*- coding: utf-8 -*-
"""P166：给扩池新增的 29 个字补粤拼（Unihan 源 /tmp/u15 已不在，改抓汉典「广东话」栏）。

为什么不跳过这一步：粤拼表原来 3,590 字 100% 覆盖，扩池后 29 个新字没有读音，
方言路对它们只能按「无证据」处理——覆盖率掉到 97.7%，而且粤语权重一拖起来，
这 29 个字打的分就不是「没撞音」，是「没查」。要么补，要么在页面上说清缺哪 29 个。
抓法沿用 work/p74/sample_check.py（同一正则、1.2s 间隔）；汉典多音字用空格分开，
取第一个读音（与 Unihan kCantonese 只给首音的做法一致，多音差异记在「方言来源」里）。
"""
import csv, os, re, subprocess, time

ROOT = "/home/user/Doubao/chats/38461192043542018"
UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/120 Safari/537.36")
INITIALS = ["gw", "kw", "ng", "b", "p", "m", "f", "d", "t", "n", "l",
            "g", "k", "h", "w", "z", "c", "s", "j"]


def parse(syl: str):
    s = (syl or "").strip().lower()
    tone = ""
    if s and s[-1].isdigit():
        tone, s = s[-1], s[:-1]
    ini = ""
    for x in INITIALS:
        if s.startswith(x) and len(s) > len(x):
            ini, s = x, s[len(x):]
            break
    return ini, s, tone


def zdic_cant(ch: str):
    url = "https://www.zdic.net/hans/" + "%" + "%".join("%02X" % b for b in ch.encode("utf-8"))
    for attempt in range(3):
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


def main():
    han = [r for r in csv.DictReader(open(os.path.join(ROOT, "work/p166/han.csv"), encoding="utf-8-sig"))]
    old = list(csv.DictReader(open(os.path.join(ROOT, "naming/data/dialect.csv"), encoding="utf-8-sig")))
    have = {r["字"] for r in old}
    todo = [r["字"] for r in han if r["字"] not in have]
    print("缺粤拼 %d 字：%s" % (len(todo), "".join(todo)), flush=True)

    got, miss = {}, []
    for i, ch in enumerate(todo, 1):
        v = zdic_cant(ch)
        if v:
            got[ch] = v
        else:
            miss.append(ch)
        print("  %2d/%d %s → %s" % (i, len(todo), ch, v), flush=True)
        time.sleep(1.2)

    import sys
    sys.path.insert(0, ROOT)
    from naming.nameable import WHITELIST

    rows = []
    for r in old:
        rows.append([r["字"], r["粤拼"], r["粤声母"], r["粤韵母"], r["粤声调"], r["方言来源"],
                     "1" if r["字"] in WHITELIST else "0"])
    n_add = 0
    for ch in todo:
        v = got.get(ch, "")
        syl = v.split()[0] if v else ""
        ini, fin, tone = parse(syl)
        src = "汉典广东话" if v else "缺"
        if v and len(v.split()) > 1:
            src = "汉典广东话（多音取首：%s）" % v
        rows.append([ch, syl, ini, fin, tone, src, "1" if ch in WHITELIST else "0"])
        n_add += 1

    p = os.path.join(ROOT, "naming/data/dialect.csv")
    with open(p, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["字", "粤拼", "粤声母", "粤韵母", "粤声调", "方言来源", "在名池"])
        w.writerows(rows)

    pool = [r for r in rows if r[6] == "1"]
    cov = sum(1 for r in pool if r[1])
    print("补入 %d｜缺 %s｜名池粤拼覆盖 %d/%d (%.1f%%)" %
          (n_add, "".join(miss) or "无", cov, len(pool), 100.0 * cov / len(pool)))


if __name__ == "__main__":
    main()
