# -*- coding: utf-8 -*-
"""P78 补齐音韵表最后两个窟窿：珮（缺行）、暐（缺值）。

规矩：不许手写五行。必须走「汉典中古音 → 声母 → 五音 → 五行」这条路，
因为音韵五行本来就是这么推出来的；手写一个「水」上去，等于把口径换成我的记忆。

    PYTHONPATH=. python3 work/p78/fill_yinyun.py            # 抓取并补表
    PYTHONPATH=. python3 work/p78/fill_yinyun.py --check     # 只核对，不写
"""
from __future__ import annotations

import collections
import csv
import os
import re
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)
DATA = os.path.join("naming", "data")
PATH = os.path.join(DATA, "yinyun.csv")
TARGETS = ["珮", "暐"]
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")
ALIAS = {"禪": "常", "孃": "娘", "羣": "群", "牀": "崇"}
PREFIXED = {"喻以": "以", "喻云": "云", "審生": "生", "審書": "書", "照章": "章",
            "照莊": "莊", "照知": "知", "牀崇": "崇", "牀船": "船", "穿昌": "昌", "穿初": "初"}
WX = {"宫": "土", "商": "金", "角": "木", "徵": "火", "羽": "水"}
# 五音已定时，第二个字（喉/牙/舌/齿/唇）由声母大类固定：这是表里现成的写法，不属于新造
PLACE = {"宫": "喉", "商": "齿", "角": "牙", "徵": "舌", "羽": "唇"}


def rows():
    with open(PATH, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def initial_map(rs):
    cnt = collections.defaultdict(collections.Counter)
    for r in rs:
        s = r["中古声母"]
        if s and "/" not in s and "·" in r["五音"]:
            cnt[s][r["五音"].split("·")[0]] += 1
    return {k: v.most_common(1)[0][0] for k, v in cnt.items()}


def fetch(ch):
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
            return ("", "", "nocolumn")
        full = m.group(1).strip()
        ini = re.search(r"([^\s；，、]{1,2})母", full)
        name = ini.group(1) if ini else ""
        name = ALIAS.get(PREFIXED.get(name, name), PREFIXED.get(name, name))
        return (name, full, "ok")
    return ("", "", "fail")


def derive(ch, mp):
    name, full, st = fetch(ch)
    if st != "ok" or not name:
        return None
    wy = mp.get(name)
    if wy not in WX:
        return None
    return {"字": ch, "音韵五行": WX[wy], "五音": wy + "·" + PLACE[wy],
            "中古声母": name, "音韵证据等级": "qieyun",
            "_src": "汉典「中古音」栏：" + full[:40]}


def write(rs):
    fn = ["字", "音韵五行", "五音", "中古声母", "音韵证据等级"]
    with open(PATH, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fn, extrasaction="ignore")
        w.writeheader()
        w.writerows(rs)


def check(rs):
    pool = [r["字"] for r in csv.DictReader(open(os.path.join(DATA, "taste.csv"), encoding="utf-8-sig"))]
    by = {r["字"]: r for r in rs}
    miss = [c for c in pool if not (by.get(c, {}).get("音韵五行") or "").strip()]
    ghost = [c for c in pool if c not in by]
    print("音韵表 %d 行｜名池 %d 字｜缺五行 %d%s｜缺行 %d%s"
          % (len(rs), len(pool), len(miss), ("：" + "、".join(miss)) if miss else "",
             len(ghost), ("：" + "、".join(ghost)) if ghost else ""))
    return not miss and not ghost


def main() -> int:
    rs = rows()
    ok = check(rs)
    if "--check" in sys.argv:
        return 0 if ok else 1
    mp = initial_map(rs)
    by = {r["字"]: r for r in rs}
    changed = 0
    for ch in TARGETS:
        got = derive(ch, mp)
        if not got:
            print("！%s 没取到，跳过（不猜）" % ch)
            continue
        line = "  %s：声母 %s → 五音 %s → 五行 %s（%s）" % (
            ch, got["中古声母"], got["五音"], got["音韵五行"], got["_src"])
        if ch in by:
            by[ch].update({k: got[k] for k in ("音韵五行", "五音", "中古声母", "音韵证据等级")})
        else:
            rs.append({k: got[k] for k in ("字", "音韵五行", "五音", "中古声母", "音韵证据等级")})
        changed += 1
        print(line)
        time.sleep(3.0)
    if changed:
        write(rs)
        print("写回", PATH, "%d 行" % len(rows()))
    print("补完自检：", "通过" if check(rows()) else "未通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
