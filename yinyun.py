# -*- coding: utf-8 -*-
"""音韵路层：并表《字五行_8105字音韵路 V2.2》的中古声母/五音/音韵五行。

用途：
1. 双路校验——字义路五行（字形字义）与音韵路五行（五音：宫土商金角木徵火羽水）是否同气；
   实测两路同值仅 356/3590（9.9%），故只作旁证加分，绝不覆盖字义路取值。
2. 音韵打分辅助——同五音堆叠（三字全唇音）时轻微扣分，避免绕口。
证据等级：qieyun（切韵/广韵系）＞multi_source＞third_source／post_qieyun＞待核。
"""
from __future__ import annotations
import collections, csv, os
from typing import Dict

_D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
_Y: Dict[str, dict] = {}


def _load():
    if _Y:
        return
    p = os.path.join(_D, "yinyun.csv")
    if not os.path.exists(p):
        return
    for r in csv.DictReader(open(p, encoding="utf-8-sig")):   # 容忍 BOM
        _Y[r["字"]] = {"wx": r["音韵五行"], "wuyin": r["五音"],
                       "mj_sm": r["中古声母"], "gr": r["音韵证据等级"]}


def get(ch: str) -> dict:
    _load()
    return _Y.get(ch, {})


def dual_check(chars, wx_of) -> dict:
    """双路校验：字义五行 vs 音韵五行。"""
    pairs = []
    for c in chars:
        y = get(c.ch)
        lex = wx_of(c)
        if y and y.get("wx") and lex:
            pairs.append((c.ch, lex, y["wx"], lex == y["wx"]))
    same = sum(1 for p in pairs if p[3])
    return {"pairs": pairs, "same": same, "total": len(pairs),
            "ratio": round(same / len(pairs), 2) if pairs else 0.0}


def wuyin_stack(chars) -> dict:
    """五音的堆叠情况：同音类 ≥2 记一次。"""
    ws = [get(c.ch).get("wuyin", "") for c in chars]
    ws = [w.split("·")[0] if "·" in w else w for w in ws if w]
    cnt = collections.Counter(ws)
    dup = [k for k, v in cnt.items() if v >= 2 and k]
    return {"wuyin": ws, "dup": dup}
