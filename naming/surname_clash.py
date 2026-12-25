# -*- coding: utf-8 -*-
"""P26 姓名连读：姓与名、名内两字之间的「音节撞车」提示。

只提示、不进分（与谐音踩雷不同：那是整名剔除，这是读起来别扭）。
三类：
  1. 姓与名首字同音节（陈辰 chén chén／李丽 lǐ lì）→ 连读黏在一起
  2. 姓与名首字同声母同调（陈辰／周舟）→ 起头两个音太像
  3. 全名声调全同（陈辰晨 chén chén chén）→ 三字一个调，平
"""
from __future__ import annotations
from typing import List, Optional

from .charlib import Char

LEVEL_WARN = "warn"     # 同音节：界面打标
LEVEL_NOTE = "note"     # 同调/同声母：只在详情说一句

LABEL = {"same_syllable": "姓与名首字同音", "same_ini_tone": "姓与名首字同声母同调",
         "same_tone_all": "全名三字同调"}


_VOWELS = "aeiouv"


def _head(final: str) -> str:
    """韵母的第一个元音，用来判断「开头的口型像不像」。"""
    for ch in final or "":
        if ch in _VOWELS:
            return ch
    return ""


def _syl(c: Char) -> str:
    """不带声调的音节：声母＋韵母（ü 归一为 v 已在 parse 阶段处理）。"""
    return (c.initial or "") + (c.final or "")


def scan(surname: str, chars: List[Char], lib=None) -> dict:
    """返回 {level: ""|"note"|"warn", items: [{kind, text}]}。"""
    items: List[dict] = []
    sch: Optional[Char] = None
    if lib is not None and surname:
        sch = lib.get(surname[0]) if len(surname) == 1 else None
    if sch is None or not chars:
        return {"level": "", "items": []}
    s_syl, s_tone = _syl(sch), sch.tone
    g0 = chars[0]
    if _syl(g0) and _syl(g0) == s_syl:
        items.append({"kind": "same_syllable",
                      "text": f"姓「{surname}」与名首字「{g0.ch}」同音（{sch.py}／{g0.py}），连读会黏成一段"})
    elif (g0.initial and g0.initial == sch.initial and g0.tone == s_tone
          and _head(g0.final) and _head(g0.final) == _head(sch.final)):
        items.append({"kind": "same_ini_tone",
                      "text": f"姓「{surname}」与名首字「{g0.ch}」同声母同调（{sch.py}／{g0.py}），起头太像"})
    if len(chars) >= 2 and all(c.tone == s_tone and c.tone for c in chars):
        items.append({"kind": "same_tone_all",
                      "text": f"全名三字都是第 {s_tone} 调（{sch.py} {' '.join(c.py for c in chars)}），读起来平"})
    level = "warn" if any(i["kind"] == "same_syllable" for i in items) else ("note" if items else "")
    return {"level": level, "items": items}
