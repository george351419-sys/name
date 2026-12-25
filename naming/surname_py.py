# -*- coding: utf-8 -*-
"""姓氏音节层（P137）：把姓氏拆成「逐字音节」，供音韵链与粤语扫描使用。

为什么要有这个文件：
- 到 P136 为止，音韵链只把姓氏当**一个**音节塞进第一位（`scoring._surname_feat` 取 `surname[-1]`），
  复姓（欧阳/司马/上官…）等于只算末字；
- 前端更差：复姓没有拼音数据，`surnameBase("欧阳")` 返回空串，整条音韵链退化成只看名字两字。
两种情况下「姓+名连读」都是假的，而这恰恰是音韵这项的主要用途。

本模块的取值优先级（逐字）：
  1. 名池字库（Char.initial/final/tone，带调，最准）
  2. data/surname_py.csv（81 个复姓的核定读音，多音复姓按传统读法，依据逐条写明）
  3. taboo.SURNAME_PY（186 个单姓的**无调**读音，只能补声母韵母，声调记 0）

取不到的字不硬塞假音节，而是记进 `model.SKIP`，由上层在界面里明示「姓氏读音缺数据」。
"""
from __future__ import annotations

import csv
import os
from functools import lru_cache
from typing import Dict, List, Optional

from .charlib import parse_py
from .taboo import SURNAME_PY

_D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")


@lru_cache(maxsize=1)
def _table() -> Dict[str, List[str]]:
    """复姓 → 逐字带调拼音（如 欧阳 → ["ōu", "yáng"]）。"""
    p = os.path.join(_D, "surname_py.csv")
    out: Dict[str, List[str]] = {}
    if not os.path.exists(p):
        return out
    for r in csv.DictReader(open(p, encoding="utf-8-sig")):
        s = (r.get("姓") or "").strip()
        sy = (r.get("音节") or "").strip().split()
        if s and len(sy) == len(s):
            out[s] = sy
    return out


def table() -> Dict[str, str]:
    """给导出/自检用：姓 → 带调拼音串（空格分隔）。"""
    return {k: " ".join(v) for k, v in _table().items()}


def _one(ch: str, lib=None, py: Optional[str] = None) -> Optional[dict]:
    """单字 → {ini, fin, tone, src}；取不到返回 None。"""
    if lib is not None:
        c = lib.get(ch)
        if c is not None and (c.initial or c.final) and c.tone:
            return {"ini": c.initial, "fin": c.final, "tone": int(c.tone), "src": "字库"}
    if py:
        tone, ini, fin, _base = parse_py(py)
        if ini or fin:
            return {"ini": ini, "fin": fin, "tone": int(tone), "src": "复姓表" if tone else "复姓表(无调)"}
    sp = SURNAME_PY.get(ch)
    if sp:
        tone, ini, fin, _base = parse_py(sp)
        if ini or fin:
            return {"ini": ini, "fin": fin, "tone": int(tone), "src": "姓氏表(无调)"}
    return None


def syls(surname: str, lib=None) -> List[dict]:
    """姓氏 → 逐字音节列表。复姓两个音节，单姓一个；取不到的字跳过（不塞假音节）。

    优先级要分开看：
    - **复姓（81 条）以核定表为准**，不查字库——多音复姓（万俟 mòqí、尉迟 yùchí、子车 zǐjū）
      单看某个字只会得到 wàn / wèi / chē 这类常用音，必须人定的那条压过字库。
    - 单姓才走「字库（带调）→ 姓氏表（无调）」。
    返回的每个 dict 都带 ch 字段，便于报告里指出「哪个字的读音来自哪一档」。
    """
    s = (surname or "").strip()
    if not s:
        return []
    tab = _table().get(s)
    out: List[dict] = []
    if tab and len(tab) == len(s):
        for i, ch in enumerate(s):
            tone, ini, fin, _base = parse_py(tab[i])
            out.append({"ini": ini, "fin": fin, "tone": int(tone), "src": "复姓核定表", "ch": ch})
        return out
    for ch in s:
        d = _one(ch, lib, None)
        if d is None:
            continue
        d["ch"] = ch
        out.append(d)
    return out


def missing(surname: str, lib=None) -> List[str]:
    """返回读音取不到的姓字（供界面提示，不静默吞掉）。"""
    s = (surname or "").strip()
    if not s:
        return []
    if _table().get(s):
        return []
    return [ch for ch in s if _one(ch, lib, None) is None]
