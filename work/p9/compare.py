# -*- coding: utf-8 -*-
"""对拍：纯前端「简化扶抑」喜用 vs Python「三派仲裁」喜用（200 例）。

口径：
- 同一出生时刻，两边各算一次；经度固定 120（不走真太阳时）以便只比命理口径。
- 日主一致率＝四柱与日干是否完全相同（排盘层一致性）。
- 强弱一致率＝前端 strong 与 Python 旺衰标签（旺/强/从→强，弱/衰→弱）。
- 首用一致率＝favored[0] 是否相同。
- 有交集率＝两边喜用集合是否有交集（起名只要取到一行就够用）。
"""
import json, subprocess, sys, os, random, collections

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from naming.bazi_adapter import analyze  # noqa: E402

N = 200
random.seed(20261220)
cases = []
for _ in range(N):
    y = random.randint(1950, 2025)
    m = random.randint(1, 12)
    d = random.randint(1, 28)
    h = random.randint(0, 23)
    mi = random.choice([0, 15, 30, 45])
    sex = random.choice(["male", "female"])
    cases.append({"y": y, "m": m, "d": d, "h": h, "mi": mi, "sex": sex})

proc = subprocess.run(["node", os.path.join(ROOT, "work/p9/js_profiles.js")],
                      input=json.dumps(cases), capture_output=True, text=True, check=True)
js = json.loads(proc.stdout)

rows = []
for c, j in zip(cases, js):
    py = analyze(y=c["y"], m=c["m"], d=c["d"], h=c["h"], minute=c["mi"], sex=c["sex"])
    tag = py.wangshuai_tag or ""
    py_strong = any(k in tag for k in ("旺", "强", "从旺", "从强"))
    py_weak = any(k in tag for k in ("弱", "衰", "从弱"))
    py_dir = "strong" if py_strong else ("weak" if py_weak else "?")
    js_dir = "strong" if j["strong"] else "weak"
    same_day = py.day_gan == j["day_gan"] and py.bazi == j["bazi"]
    same_first = (py.favored[:1] == j["favored"][:1])
    overlap = bool(set(py.favored) & set(j["favored"]))
    rows.append({
        "case": f'{c["y"]}-{c["m"]:02d}-{c["d"]:02d} {c["h"]:02d}:{c["mi"]:02d} {c["sex"]}',
        "py_bazi": py.bazi, "js_bazi": j["bazi"], "day_ok": same_day,
        "py_tag": tag, "py_dir": py_dir, "js_dir": js_dir, "dir_ok": py_dir == js_dir,
        "py_fav": py.favored, "js_fav": j["favored"], "first_ok": same_first, "overlap": overlap,
    })

n = len(rows)
def rate(key): return sum(1 for r in rows if r[key]) / n
stats = {
    "N": n,
    "排盘一致": rate("day_ok"),
    "强弱一致": rate("dir_ok"),
    "首用一致": rate("first_ok"),
    "喜用有交集": rate("overlap"),
}
print(json.dumps(stats, ensure_ascii=False, indent=2))

# 分歧样例
bad = [r for r in rows if not r["overlap"]][:8]
print("\n喜用无交集样例：")
for r in bad:
    print(f'  {r["case"]}｜py {r["py_bazi"]} {r["py_dir"]} 喜{r["py_fav"]}｜js {r["js_bazi"]} {r["js_dir"]} 喜{r["js_fav"]}')

# 写报告数据
out = {"stats": stats, "rows": rows}
with open(os.path.join(ROOT, "work/p9/pair.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
