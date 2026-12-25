# -*- coding: utf-8 -*-
"""P43：造「金标」——把界面上的数冻结成期望值，让偏差一冒头就被钉住。

三块内容（全部由 Python 引擎算，不抄前端任何值）：
  A. chars   ：1,223 个名池字的康熙／简体笔画（逐字对账）
  B. surnames：全部姓氏的笔画（P42 那个「所有姓氏一律 10 画」的 bug 就死在这一块）
  C. cases   ：3 个盘 × 6 个名字的定点金标——五格双口径、三才（字串＋分）、人格数理、字形分

用法：PYTHONPATH=. python3 work/p43/mkgolden.py
产物：work/p43/golden.json（由 work/p30/smoke.js 读取并逐字段比对）
"""
import csv, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from naming.bazi_adapter import analyze                      # noqa: E402
from naming.strokes import strokes, wuge, sancai, shuli, shape_score   # noqa: E402
from naming.yinyun import dual_check                                   # noqa: E402
from naming.service import get_lib                                     # noqa: E402
from naming.charlib import NO_DIR                                      # noqa: E402

OUT = os.path.join(ROOT, "work/p43")
PAGES = os.path.join(ROOT, "web/data.js")

CHARTS = [
    {"id": "f_tz", "label": "陈·女·2026-12-21 10:00 台州（丙午 庚子 己巳 己巳）",
     "birth": "2026-12-21 10:00", "sex": "female", "lon": 121.47},
    {"id": "m_sh", "label": "陈·男·2026-05-20 08:30 上海（丙午 癸巳 甲午 戊辰）",
     "birth": "2026-05-20 08:30", "sex": "male", "lon": 121.47},
    {"id": "c_ok", "label": "排盘直输 丙午 庚子 丙寅 癸巳（女）",
     "chart": "丙午 庚子 丙寅 癸巳", "sex": "female"},
]

# 选这 6 个名字的理由：李姓（P42 bug 的当事人）、批7 的「潇」「磊」、老一代常用字（全龄口径）、
# 常见字组合（模型口径）、单姓双字名。
CASES = [("李", "梅菡"), ("李", "仁爵"), ("陈", "潇川"), ("陈", "磊然"), ("张", "秀兰"), ("王", "思远")]


def read_chars_from_page():
    """从 data.js 里取「名池字 → [kx, cn]」，只为拿到字清单（值不采用）。"""
    import re
    src = open(PAGES, encoding="utf-8").read()
    i = src.index('"chars":[')
    seg = src[i:]
    out = {}
    for m in re.finditer(r'\{"c":"(.)","p":"[^"]*","w":"[^"]*","g":"[^"]*","kx":(\d+),"cn":(\d+)', seg):
        out[m.group(1)] = [int(m.group(2)), int(m.group(3))]
        if len(out) >= 5000:
            break
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    page = read_chars_from_page()

    chars, miss_c = {}, []
    for ch in page:
        kx, cn = strokes(ch, "kx"), strokes(ch, "cn")
        if kx <= 0 or cn <= 0:
            miss_c.append(ch)
        chars[ch] = [kx, cn]

    # 姓氏：以页面里出现过的姓氏为清单（值不采用，重算）
    import re
    src = open(PAGES, encoding="utf-8").read()
    surnames = sorted(set(re.findall(r'"([\u4e00-\u9fa5])":\[\d+,\d+\]', src)))
    sur, miss_s = {}, []
    for s in surnames:
        kx, cn = strokes(s, "kx"), strokes(s, "cn")
        if kx <= 0 or cn <= 0:
            miss_s.append(s)
            sur[s] = None
        else:
            sur[s] = [kx, cn]

    cases = []
    for c in CHARTS:
        kw = {"sex": c["sex"]}
        if c.get("birth"):
            kw.update(birth=c["birth"], lon=c["lon"], truesun=True)
        else:
            kw.update(chart=c["chart"])
        p = analyze(**kw)
        fav = list(p.favored)
        lib = get_lib()
        for sn, gv in CASES:
            chs = [lib.by_ch[ch] for ch in gv]          # 别叫 chars，会把外层的字表覆盖掉
            dual = dual_check(chs, lambda c: c.wx if c.wx != NO_DIR else None)
            row = {"chart": c["id"], "bazi": p.bazi, "favored": fav,
                   "surname": sn, "given": gv, "name": sn + gv,
                   "dual": round(dual["ratio"], 2)}
            for mode in ("kx", "cn"):
                w = wuge(sn, gv, mode)
                sc, sc_base = sancai(w)
                shp = shape_score(sn, gv, fav, mode)
                # 与 scoring.py 同一条算式：三才分 + 喜用 0.15 + 双路一致 0.10×一致率
                shape = min(1.0, shp["score"] + 0.10 * dual["ratio"])
                row.update({
                    "wuge_" + mode: w,
                    "sancai_" + mode: sc, "sancai_score_" + mode: round(sc_base, 6),
                    "ren_wx_" + mode: shuli(w["人格"]),
                    "shape_" + mode: round(shape, 6),
                })
            cases.append(row)

    data = {
        "meta": {"version": __import__("naming").__version__, "cases": len(cases),
                 "chars": len(chars), "surnames": len(sur),
                 "miss_chars": "".join(miss_c), "miss_surnames": "".join(miss_s)},
        "chars": chars, "surnames": sur, "cases": cases,
    }
    path = os.path.join(OUT, "golden.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    print(f"金标写出：{path}（{os.path.getsize(path) / 1024:.1f} KB）")
    print(f"字 {len(chars)}（缺笔画 {len(miss_c)}）｜姓 {len(sur)}（缺笔画 {len(miss_s)}：{''.join(miss_s)}）｜定点 {len(cases)} 例")


if __name__ == "__main__":
    main()
