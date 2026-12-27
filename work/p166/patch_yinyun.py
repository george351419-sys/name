# -*- coding: utf-8 -*-
"""P166：给扩池新增的 29 字补中古音韵（五音／音韵五行／中古声母／证据等级）。

来源就是音韵表自己的上游 `work/p7_yy8105.csv`（8,105 常用字，逐字带反切、韵书、
五音、五行、证据等级）。扩池时只补了字义五行与笔画，漏了这条——29 个字音韵空白，
口径页的「音韵 1,221／1,223」会掉到「1,221／1,286」，等于把一处缺口藏进分母里。
口径沿用 build7.py：只取有「音韵五行」的行，缺的不编。
"""
import csv, os

ROOT = "/home/user/Doubao/chats/38461192043542018"
YY_SRC = os.path.join(ROOT, "work/p7_yy8105.csv")
OUT = os.path.join(ROOT, "naming/data/yinyun.csv")


def main():
    han = [r["字"] for r in csv.DictReader(open(os.path.join(ROOT, "work/p166/han.csv"),
                                               encoding="utf-8-sig"))]
    cur = list(csv.DictReader(open(OUT, encoding="utf-8-sig")))
    have = {r["字"] for r in cur}
    todo = [c for c in han if c not in have]

    src = {}
    rows = list(csv.reader(open(YY_SRC, encoding="utf-8")))
    for r in rows[2:]:
        if len(r) < 11:
            continue
        ch = (r[1] or "").strip()
        if len(ch) == 1:
            src[ch] = r
    add, miss = [], []
    for ch in todo:
        r = src.get(ch)
        wx = (r[8] or "").strip() if r else ""
        if not wx:
            miss.append(ch)
            continue
        add.append([ch, wx, (r[7] or "").strip(), (r[4] or "").strip(), (r[9] or "").strip()])
    print("待补 %d｜可补 %d｜仍缺 %s" % (len(todo), len(add), "".join(miss) or "无"), flush=True)

    with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["字", "音韵五行", "五音", "中古声母", "音韵证据等级"])
        for r in cur:
            w.writerow([r["字"], r["音韵五行"], r["五音"], r["中古声母"], r["音韵证据等级"]])
        w.writerows(add)
    print("yinyun.csv 现 %d 行（原 %d ＋ 补 %d）" % (len(cur) + len(add), len(cur), len(add)))
    for x in add[:6]:
        print("  ", "／".join(x))


if __name__ == "__main__":
    main()
