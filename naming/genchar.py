# -*- coding: utf-8 -*-
"""辈分字备用表（P19）：名池 1,223 字之外的经典辈分字。

只允许出现在「家长指定的辈分位置」，不参与常规候选轮换——所以要单独一张表，
不能混进 taste.csv，否则 文/民/超 这类字会污染日常推荐。
数据来自 naming/data/gen_extra.csv（由 成品表 V1.4 回取，口径与主表一致）。
"""
from __future__ import annotations
import csv
import os
from typing import Dict

from .charlib import Char, NO_DIR, parse_py

_D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
_G: Dict[str, Char] = {}


def _load():
    if _G:
        return
    p = os.path.join(_D, "gen_extra.csv")
    if not os.path.exists(p):
        return
    for i, r in enumerate(csv.DictReader(open(p, encoding="utf-8-sig"))):
        ch = (r["字"] or "").strip()
        if len(ch) != 1:
            continue
        tone, ini, fin, _ = parse_py((r["拼音"] or "").strip())
        _G[ch] = Char(9000 + i, ch, r["拼音"], r["五行值"] or NO_DIR, r["置信档"] or "D",
                      r["依据"] or "", "approved", tone, ini, fin, True, "G", "辈分字备用")


def chars() -> Dict[str, Char]:
    _load()
    return _G


def get(ch: str, lib=None) -> Char | None:
    """先查名池（名池字本来就能用），再查备用表。"""
    if lib is not None:
        c = lib.get(ch)
        if c is not None and c.usable:
            return c
    _load()
    return _G.get(ch)


def is_extra(ch: str, lib=None) -> bool:
    if lib is not None:
        c = lib.get(ch)
        if c is not None and c.usable:
            return False
    return ch in chars()
