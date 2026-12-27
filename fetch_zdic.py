# -*- coding: utf-8 -*-
"""P166：63 个池外字，逐字从汉典 zdic.net 抓「拼音／简体笔画／康熙笔画／部首」。
只用可核查的公开页面，不猜。抓不到就留空、在报告里标出来。
"""
import csv, re, sys, time, urllib.parse, subprocess, json

chars = [r["字"] for r in csv.DictReader(open("work/p164/池外字.csv", encoding="utf-8-sig"))]
print("待抓", len(chars), "字")

def fetch(ch):
    url = "https://www.zdic.net/hans/" + urllib.parse.quote(ch)
    try:
        html = subprocess.run(["curl", "-sL", "-m", "20", "-A", "Mozilla/5.0", url],
                              capture_output=True, text=True, timeout=30).stdout
    except Exception as e:
        return {"err": str(e)}
    if not html or "汉典" not in html:
        return {"err": "empty"}
    out = {}
    m = re.search(r"<title>" + ch + r"\s*([a-zA-Züǖǘǚǜāáǎàēéěèīíǐìōóǒòūúǔùǹń·\s]+?)\s*-\s*汉典", html)
    if m:
        out["拼音"] = m.group(1).strip()
    m = re.search(r"部首([^\s，,。]{0,3})[，,]\s*(\d+)画", html)
    if m:
        out["部首"] = m.group(1)
        out["简体笔画"] = m.group(2)
    m = re.search(r"康熙笔画[：:]\s*(\d+)", html)
    if m:
        out["康熙笔画"] = m.group(1)
    m = re.search(r"部外笔画[：:]\s*(\d+)", html)
    if m:
        out["部外笔画"] = m.group(1)
    m = re.search(r"<meta name=\"description\" content=\"([^\"]+)\"", html)
    if m:
        out["描述"] = m.group(1)[:80]
    return out

rows = []
for i, ch in enumerate(chars):
    r = fetch(ch)
    r["字"] = ch
    rows.append(r)
    print(i + 1, ch, json.dumps(r, ensure_ascii=False)[:120])
    time.sleep(1.1)

cols = ["字", "拼音", "简体笔画", "康熙笔画", "部外笔画", "部首", "描述", "err"]
with open("work/p166/han.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols)
    w.writeheader()
    for r in rows:
        w.writerow({k: r.get(k, "") for k in cols})
print("落盘 work/p166/han.csv")
