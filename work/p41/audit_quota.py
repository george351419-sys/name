# -*- coding: utf-8 -*-
"""P41 配额体检：义类／部首／单字上限这三条约束，到底还在不在起作用？

P21—P24 定了三条约束（同字 ≤2、部首 ≤rad_q、义类 ≤sem_q），但它们从来没有被量化验证过：
只有「原来 12 个候选里有 7 个水部」这种零散观察。这份脚本做四件事：

  A. 池子体检：三档名池里义类的规模分布（多少类只挂 1 个字＝守门失效区）、部首集中度
  B. 天花板体检：把 top 开到 300，看配额是否会让候选**凑不满**（凑不满＝约束成了硬天花板）
  C. 效果量化：off / 只开部首 / 只开义类 / 同开，四组各跑一遍，量三件事——
       前 12 名的部首集中度、义类数、与不设限名单的重合率
  D. 结论：哪条约束真在干活、哪条形同虚设、哪条可能过头

用法：PYTHONPATH=. python3 work/p41/audit_quota.py
输出：控制台表格 + work/p41/配额体检.html（纯 SVG 条形，可直接截图/发人）
"""
from __future__ import annotations

import collections
import json
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from naming.bazi_adapter import analyze          # noqa: E402
from naming.charlib import CharLib                # noqa: E402
from naming.service import get_lib                 # noqa: E402
from naming.generator import generate             # noqa: E402
from naming.nameable import pick_pool             # noqa: E402

OUT = os.path.dirname(os.path.abspath(__file__))
TIERS = [("s", "精挑 S"), ("sa", "S＋A"), ("all", "全库")]
SETTINGS = [("off", 0, 0), ("rad", 4, 0), ("sem", 0, 3), ("both", 4, 3)]


def pools(lib: CharLib):
    out = {}
    for key, label in TIERS:
        allow = pick_pool(key)
        out[key] = [c for c in lib.chars if c.ch in allow]
    return out


def shape_of(chars):
    """一个池子的静态体检：义类/部首的规模分布。"""
    sem = collections.Counter(c.y or "（无义类）" for c in chars)
    rad = collections.Counter(c.rad or "（无部首）" for c in chars)
    sem_sizes = collections.Counter(sem.values())      # 类规模 → 类数
    orphan = [k for k, v in sem.items() if v == 1]
    orphan_chars = sum(sem[k] for k in orphan)
    top5 = sem.most_common(5)
    return {
        "n": len(chars),
        "sem_n": len(sem),
        "rad_n": len(rad),
        "orphan_n": len(orphan),
        "orphan_share": round(orphan_chars / len(chars), 3),
        "sem_max": top5[0] if top5 else ("", 0),
        "top5": top5,
        "rad_top5": rad.most_common(5),
        "sem_size_hist": dict(sorted(sem_sizes.items())),
    }


def run(p, lib, surname, tier, rad_q, sem_q, top):
    names = generate(p, lib, surname=surname, top=top, pool_mode=tier,
                     rad_q=rad_q, sem_q=sem_q, dup_w=0.03)
    return names


def concentration(names):
    if not names:
        return {"n": 0}
    rad = collections.Counter()
    sem = collections.Counter()
    for s in names:
        for c in s.chars:
            rad[c.rad or "（无部首）"] += 1
            sem[c.y or "（无义类）"] += 1
    head = names[:12]
    hr = collections.Counter()
    hs = collections.Counter()
    for s in head:
        for c in s.chars:
            hr[c.rad or "（无部首）"] += 1
            hs[c.y or "（无义类）"] += 1
    tot = sum(rad.values()) or 1
    return {
        "n": len(names),
        "rad_n": len(rad),
        "sem_n": len(sem),
        "rad_top3_share": round(sum(v for _, v in rad.most_common(3)) / tot, 3),
        "head_rad_top1": (hr.most_common(1) or [("", 0)])[0],
        "head_sem_top1": (hs.most_common(1) or [("", 0)])[0],
        "head_rad_n": len(hr),
        "head_sem_n": len(hs),
    }


def main():
    lib = get_lib()
    p = analyze(birth="2026-05-20 08:30", sex="male", lon=121.47)
    surname = "陈"
    print("命盘：", p.summary_line())
    pools_ = pools(lib)

    print("\n=== A. 池子体检 ===")
    shp = {}
    for key, label in TIERS:
        s = shape_of(pools_[key])
        shp[key] = s
        print(f"{label:8s} {s['n']:5d} 字｜义类 {s['sem_n']:3d}｜部首 {s['rad_n']:3d}"
              f"｜孤儿子类 {s['orphan_n']:3d}（占字 {s['orphan_share']*100:.1f}%）"
              f"｜最大义类 {s['sem_max'][0]}({s['sem_max'][1]} 字)")

    print("\n=== B. 天花板体检（top=300，看能否凑满）===")
    ceil = {}
    for key, label in TIERS:
        for name, rq, sq in SETTINGS:
            got = len(run(p, lib, surname, key, rq, sq, 300))
            ceil[f"{key}|{name}"] = got
            print(f"{label:8s} {name:4s} rad_q={rq} sem_q={sq} → 出 {got:3d} 名"
                  + ("  ← 凑不满" if got < 300 else ""))

    print("\n=== C. 效果量化（top=60）===")
    res = {}
    base_names = {}
    for key, label in TIERS:
        for name, rq, sq in SETTINGS:
            names = run(p, lib, surname, key, rq, sq, 60)
            c = concentration(names)
            if name == "off":
                base_names[key] = [s.given for s in names]
            res[f"{key}|{name}"] = c
            b = base_names.get(key) or []
            ov = len({s.given for s in names} & set(b)) / max(1, len(b)) if b else None
            print(f"{label:8s} {name:4s} 出 {c['n']:3d}｜部首 {c['rad_n']:3d}｜义类 {c['sem_n']:3d}"
                  f"｜部首前 3 占 {c['rad_top3_share']*100:5.1f}%"
                  f"｜前12 首位部首 {c['head_rad_top1'][0]}({c['head_rad_top1'][1]})"
                  f"｜前12 首位义类 {c['head_sem_top1'][0]}({c['head_sem_top1'][1]})"
                  + (f"｜与不设限重合 {ov*100:.0f}%" if ov is not None else ""))

    data = {"shape": shp, "ceiling": ceil, "effect": res,
            "profile": {"bazi": p.bazi, "favored": p.favored, "surname": surname}}
    with open(os.path.join(OUT, "audit.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    render(data)


def render(d):
    """一页纯 SVG 的体检图：左＝三档池子的义类规模分布，右＝四组设置的部首集中度。"""
    W, H = 1080, 900
    cols = {"s": "#2b6cb0", "sa": "#3182ce", "all": "#63b3ed"}
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
             '<rect width="100%" height="100%" fill="#fff"/>',
             '<text x="40" y="46" font-size="22" font-family="sans-serif" font-weight="700">P41 配额体检</text>',
             f'<text x="40" y="72" font-size="13" fill="#555" font-family="sans-serif">'
             f'{d["profile"]["bazi"]}｜喜 {"/".join(d["profile"]["favored"])}｜姓 {d["profile"]["surname"]}'
             f'｜约束：同字≤2、部首≤{SETTINGS[3][1]}、义类≤{SETTINGS[3][2]}</text>']

    # 左图：池子规模
    y0 = 110
    parts.append(f'<text x="40" y="{y0}" font-size="14" font-weight="700" font-family="sans-serif">A　三档名池：义类规模分布（横轴＝一个义类挂几个字）</text>')
    maxn = max(max(v["sem_size_hist"].values()) if v["sem_size_hist"] else 1 for v in d["shape"].values())
    for i, (key, label) in enumerate(TIERS):
        s = d["shape"][key]
        yy = y0 + 30 + i * 74
        parts.append(f'<text x="40" y="{yy+12}" font-size="12" font-family="sans-serif">{label}｜{s["n"]} 字／{s["sem_n"]} 义类／孤儿 {s["orphan_n"]}</text>')
        hist = s["sem_size_hist"]
        x = 260
        for size in sorted(hist, key=lambda x: int(x))[:12]:
            n = hist[size]
            h = max(2, n / maxn * 46)
            parts.append(f'<rect x="{x}" y="{yy+22-h:.1f}" width="16" height="{h:.1f}" fill="{cols[key]}" rx="2"/>')
            parts.append(f'<text x="{x}" y="{yy+34}" font-size="8" fill="#777" font-family="sans-serif">{size}</text>')
            x += 22
        parts.append(f'<text x="{x+6}" y="{yy+12}" font-size="10" fill="#777" font-family="sans-serif">…（共 {len(hist)} 种规模）</text>')

    # 右图：四组设置的 60 名候选部首集中度
    y1 = 370
    parts.append(f'<text x="40" y="{y1}" font-size="14" font-weight="700" font-family="sans-serif">C　60 名候选的部首集中度（越低＝越分散；不设限时有多挤，一看就知）</text>')
    lab = {"off": "不设限", "rad": "只开部首", "sem": "只开义类", "both": "两条都开"}
    bx = 60
    for key, tlabel in TIERS:
        for name, _rq, _sq in SETTINGS:
            k = f"{key}|{name}"
            v = d["effect"][k]["rad_top3_share"]
            h = v * 220
            parts.append(f'<rect x="{bx}" y="{y1+200-h:.1f}" width="26" height="{h:.1f}" fill="{cols[key]}" rx="2"/>')
            parts.append(f'<text x="{bx+13}" y="{y1+216}" font-size="9" fill="#333" text-anchor="middle" font-family="sans-serif">{v*100:.0f}%</text>')
            parts.append(f'<text x="{bx+13}" y="{y1+230}" font-size="8" fill="#666" text-anchor="middle" font-family="sans-serif">{tlabel}</text>')
            parts.append(f'<text x="{bx+13}" y="{y1+242}" font-size="8" fill="#666" text-anchor="middle" font-family="sans-serif">{lab[name]}</text>')
            bx += 76
        bx += 16

    # 天花板一行字
    y2 = y1 + 290
    parts.append(f'<text x="40" y="{y2}" font-size="14" font-weight="700" font-family="sans-serif">B　天花板：top 开到 300 时实际能出几名</text>')
    bx = 60
    for key, tlabel in TIERS:
        for name, _rq, _sq in SETTINGS:
            got = d["ceiling"][f"{key}|{name}"]
            h = got / 300 * 90
            parts.append(f'<rect x="{bx}" y="{y2+22+90-h:.1f}" width="26" height="{h:.1f}" fill="{cols[key]}" rx="2"/>')
            parts.append(f'<text x="{bx+13}" y="{y2+126}" font-size="9" fill="#333" text-anchor="middle" font-family="sans-serif">{got}</text>')
            parts.append(f'<text x="{bx+13}" y="{y2+138}" font-size="8" fill="#666" text-anchor="middle" font-family="sans-serif">{lab[name]}</text>')
            bx += 76
        bx += 16
    parts.append("</svg>")

    html = ("<!doctype html><meta charset='utf-8'><title>P41 配额体检</title>"
            "<body style='margin:0;background:#fff'>" + "".join(parts) + "</body>")
    with open(os.path.join(OUT, "配额体检.html"), "w", encoding="utf-8") as f:
        f.write(html)
    print("\n已写：", os.path.join(OUT, "配额体检.html"))


if __name__ == "__main__":
    if "--render" in sys.argv:                 # 只重绘，不重算（算一遍要十几分钟）
        with open(os.path.join(OUT, "audit.json"), encoding="utf-8") as f:
            render(json.load(f))
    else:
        main()
