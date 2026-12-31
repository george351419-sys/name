# -*- coding: utf-8 -*-
"""顺口度（P18）：把「调型 2-4」从提示行升级成可解释的打分项。

只吃拼音的声母/韵母/声调，不吃任何字义数据；每条加减分都能在界面里逐条列出。
规则（base 0.60）：
  平仄      三音节全交替 +0.16／一处相同 +0.06／全同 −0.20；两音节相间 +0.04／相同 −0.10
            四音节（复姓双名）三对全交替 +0.16／两处交替 +0.10／一处 +0.04／全同 −0.20
  同调      三字同调 −0.08；四字同调 −0.12；其余相邻同调 −0.07/处；上声连读 −0.06/处
  收尾      去声 +0.06（干脆）／上声 −0.05（尾音被吞）
  声韵      相邻双声 −0.09/处；叠韵 −0.09/处；同音节 −0.25/处
  开口度    末字韵母含 a/o/e +0.08（喊得远）／鼻音 +0.01／细音 −0.03
  鼻音      全名各字都以 -n/-ng 收尾 −0.05
"""
from __future__ import annotations
import math
import os
import re
from typing import Dict, List

BASE = 0.60
# P187 实验开关：全平/全仄该扣多少。
#   0 = 现状（不论姓的平仄，一律 −0.20；线上默认）
#   1 = 按姓分档（姓属平声 −0.12，姓属仄声仍 −0.20）
#   2 = 统一放宽（一律 −0.12）
# 默认 0，环境变量 NAMING_FLAT_MODE 可覆盖，仅供回测；页面侧同名开关在 web/app.js 的 FLAT_MODE。
FLAT_MODE = int(os.environ.get("NAMING_FLAT_MODE", "0") or 0)
_OPEN = re.compile(r"[aoe]")


def _pz(t: int) -> int:
    return 1 if t in (1, 2) else 0          # 1=平（阴平/阳平）


def _r2(x: float) -> float:
    return math.floor(x * 100 + 0.5) / 100


def _flat_pen(tones: List[int], mode: int | None = None) -> float:
    """全平/全仄这一条的扣分。mode=0 → −0.20；1 → 姓平 −0.12；2 → 一律 −0.12。"""
    m = FLAT_MODE if mode is None else int(mode)
    if m == 3:
        return 0.0
    if m == 2:
        return -0.12
    if m == 1:
        return -0.12 if _pz(tones[0] or 0) == 1 else -0.20
    return -0.20


def euphony(syls: List[Dict], surname_n: int = 1, flat_mode: int | None = None) -> Dict:
    """syls: [{"ini","fin","tone","ch"}]，按 姓→名 顺序；姓可缺（长度 2）。

    surname_n: 姓氏占几个音节（单姓 1、复姓 2）。只影响两处文案（「姓与首字」怎么标），
    以及四音节平仄分档的可用性，不改分数公式——分数只看音节序列本身。
    """
    syls = [s for s in syls if s]
    items: List[tuple] = []
    score = BASE
    sn = max(0, min(int(surname_n or 0), len(syls)))

    def add(d: float, text: str):
        nonlocal score
        score += d
        items.append((text, _r2(d)))

    tones = [int(s.get("tone") or 0) for s in syls]
    inis = [s.get("ini") or "" for s in syls]
    fins = [s.get("fin") or "" for s in syls]
    known = [t for t in tones if t]

    # ---- 平仄 ----
    pairs = [(tones[i], tones[i + 1]) for i in range(len(tones) - 1)
             if tones[i] and tones[i + 1]]
    if pairs:
        changes = sum(1 for a, b in pairs if _pz(a) != _pz(b))
        if len(pairs) == 2:                       # 三音节（单姓双名）
            add(0.16 if changes == 2 else (0.06 if changes == 1 else _flat_pen(tones, flat_mode)),
                "平仄全交替" if changes == 2 else ("平仄一处相同" if changes == 1 else "全名同平或同仄"))
        elif len(pairs) == 3:                     # 四音节（复姓双名，P137）
            add((0.16 if changes == 3 else 0.10 if changes == 2 else 0.04 if changes == 1 else _flat_pen(tones, flat_mode)),
                "平仄全交替" if changes == 3 else
                ("平仄两处交替" if changes == 2 else
                 ("平仄一处交替" if changes == 1 else "全名同平或同仄")))
        else:                                     # 两音节（单姓单名／复姓单名）
            add(0.04 if changes else -0.10, "平仄相间" if changes else "平仄相同")

    # ---- 同调 / 上声连读 ----
    same = [(i, tones[i]) for i in range(len(tones) - 1)
            if tones[i] and tones[i] == tones[i + 1]]
    if len(known) >= 3 and len(set(known)) == 1:
        add(-0.08 if len(known) == 3 else -0.12,
            "三字同调" if len(known) == 3 else "四字同调")
    elif same:
        add(-0.07 * len(same), "相邻同调")
    up = [i for i, t in same if t == 3]
    if up:
        add(-0.06 * len(up), "上声连读要变调")

    # ---- 末字声调 ----
    if tones and tones[-1] == 4:
        add(0.06, "去声收尾，喊起来干脆")
    elif tones and tones[-1] == 3:
        add(-0.05, "上声收尾，尾音容易被吞")

    # ---- 双声 / 叠韵 / 同音节 ----
    for i in range(len(syls) - 1):
        ai, bi = inis[i], inis[i + 1]
        af, bf = fins[i], fins[i + 1]
        if sn >= 2:                               # 复姓：前两对是「姓首—姓末」「姓末—首字」
            tag = ("姓首—姓末" if i == 0 else "姓末与首字" if i == 1 else "名内相邻")
        else:
            tag = "姓与首字" if i == 0 else "名内相邻"
        if af and ai == bi and af == bf:
            add(-0.25, tag + "同音节重复")        # 同音节已含双声叠韵，不重复扣
            continue
        if ai and ai == bi:
            add(-0.09, tag + "双声")
        if af and af == bf:
            add(-0.09, tag + "叠韵")

    # ---- 开口度 ----
    fin = fins[-1] if fins else ""
    if _OPEN.search(fin):
        add(0.08, "开口收尾（含 -a/-o/-e），喊名字传得远")
    elif fin.endswith("n") or fin.endswith("ng"):
        add(0.01, "鼻音收尾")
    elif fin:
        add(-0.03, "细音收尾（-i/-u/-ü），气声偏弱")

    if fins and all(f for f in fins) and all(f.endswith("n") or f.endswith("ng") for f in fins):
        add(-0.05, "全名鼻音连缀")

    score = max(0.0, min(1.0, score))
    return {"score": _r2(score), "items": items,
            "notes": [f"{'+' if d > 0 else ''}{d:.2f} {t}".replace("-0.00", "0.00") for t, d in items],
            "pattern": "".join("平" if _pz(t) else ("仄" if t else "?") for t in tones)}
