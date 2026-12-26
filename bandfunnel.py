"""P142b：带内试算——把「两万多组」一路拦到几个名字，逐级数给用户看。

四道闸，逐条与 generate / score() 同源，不另写一套判定：
  1) gated  名＋字笔画和落在推荐带里的两字组合数（池子＝名感层 T1/T2 且可用于起名，按性别、避讳收窄）
  2) elem   过五行硬门槛：两字 rawW 均值 ≥ 0.5（同 scoring._char_weight + score()）
  3) homo   过谐音：姓＋名 三字连读不撞忌讳音节（同 taboo.homophone）
  4) tab     过方言忌讳：两个字都不撞粤语忌讳音节（同 dialect.scan 的「完全同音」那一档；权重 0 时不算）

「最后进榜几个」不在这里算——那是排序＋多样性配额的结果，报告里已有（hitPicked）。
"""
from __future__ import annotations

from typing import Dict

from . import taboo as _taboo
from .dialect import CANT_TABOO, get as _cant
from .scoring import _char_weight
from .strokes import strokes as _strokes


def band_funnel(prof, lib, surname: str = "", sex: str = "", mode: str = "kx",
                avoid: str = "", dialect_w: float = 0.05, gate: float = 0.5,
                band=None) -> Dict[str, int]:
    """返回 {pool, sexed, gated, elem, homo, tab} —— 每一级还剩多少组。"""
    want = set(band or [])
    pool = [c for c in lib.chars
            if getattr(c, "usable", False) and getattr(c, "tier", "") in ("T1", "T2")]
    n_pool = len(pool)
    if sex:
        from .gender import FEM, MASC
        bad = FEM if sex == "male" else MASC
        pool = [c for c in pool if c.ch not in bad]
    if avoid:
        av = set(avoid)
        pool = [c for c in pool if c.ch not in av]
    n_sex = len(pool)

    st = {c.ch: _strokes(c.ch, mode) for c in pool}
    wm = {c.ch: _char_weight(c, prof) for c in pool}
    forbidden = {c.ch for c in pool if (_cant(c.ch).get("syl") or "") in CANT_TABOO}

    n_gate = n_elem = n_homo = n_tab = 0
    for i, a in enumerate(pool):
        for b in pool[i + 1:]:
            if st[a.ch] + st[b.ch] not in want:
                continue
            n_gate += 1
            if (wm[a.ch] + wm[b.ch]) / 2 < gate:
                continue
            n_elem += 1
            if _taboo.homophone(surname, [a, b], lib)[0]:
                continue
            n_homo += 1
            if dialect_w > 0 and (a.ch in forbidden or b.ch in forbidden):
                continue
            n_tab += 1
    return {"pool": n_pool, "sexed": n_sex, "gated": n_gate,
            "elem": n_elem, "homo": n_homo, "tab": n_tab}
