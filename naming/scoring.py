# -*- coding: utf-8 -*-
"""打分层：五行契合 / 喜用覆盖 / 音韵 / 字质 / 中性惩罚，全部可解释。"""
from __future__ import annotations
from dataclasses import dataclass
from typing import List, Tuple
from .charlib import Char, NO_DIR
from .nameable import T1, T2


def tier_of(ch: str) -> float:
    """名感分层：T1=0.40 / T2=0.20 / T3=0.05。"""
    if ch in T1:
        return 0.40
    if ch in T2:
        return 0.20
    return 0.05
from .bazi_adapter import BaziProfile

CONF_Q = {"A": 1.0, "B": 0.8, "C": 0.5, "D": 0.3}
# P39：权重不再在这里手写——直接吃 caliber.PROP_PCT（唯一事实源），与前端同一份数。
# 此前这里是 element .40／style .05／phonetic .13／quality .08／dialect .03，
# 与网页的 40/15/13/12/7/7/4/5 不一致（雅度差 2.6 倍），同一个名字在 CLI 与网页排名会不同。
# 现在：八项按 38/14/13/12/7/7/4/5 归一到 1.00，其中 dialect 已含在 1.00 里（缺省 0.05）。
from .caliber import weights as _caliber_weights

_W_ALL = _caliber_weights()
W = {k: v for k, v in _W_ALL.items() if k != "taste"}
W["style"] = _W_ALL["taste"]          # 口径表里叫 taste（雅度），引擎里历史上叫 style（风格偏好）
W["neutral"] = -0.10                  # 无定向字的中性折扣，不属于七项权重
# P139：字形路（五格·梅花）默认 0、最高 0.05，由调用方按 shape_w 传进来；
# 这里保留键位，方便 report 与测试统一读 W["shape"]。
W["shape"] = _W_ALL.get("shape", 0.0)


@dataclass
class Scored:
    name: str            # 姓+名
    given: str
    chars: List[Char]
    score: float
    detail: dict

    def brief(self):
        wx = "".join(c.wx if c.wx != NO_DIR else "○" for c in self.chars)
        tone = "-".join(str(c.tone or 0) for c in self.chars)
        return f"{self.name}｜{wx}｜调{tone}｜{self.score:.3f}"


def _char_weight(c: Char, p: BaziProfile) -> float:
    if c.wx == NO_DIR:
        return 0.15
    return p.weight_of(c.wx)


def _phonetic(given: List[Char], surname_syls: List[dict]) -> dict:
    """顺口度（P18/P137）：声调曲线 / 平仄 / 双声叠韵 / 开口收尾，逐条可解释。

    surname_syls：姓氏的**逐字**音节（单姓 1 个、复姓 2 个）。P137 之前这里只塞姓末字一个音节，
    复姓的「姓+名连读」是假的。
    """
    from .euphony import euphony
    syls = [dict(s) for s in (surname_syls or [])]
    for c in given:
        syls.append({"ini": c.initial, "fin": c.final, "tone": c.tone, "ch": c.ch})
    return euphony(syls, surname_n=len(surname_syls or []))


# P156：粤语方言权重默认 0（用户要求：不进分是常态）。以前是固定吃 W["dialect"]=5%，
# 前端滑杆默认却是 0.05 —— 两边一致但都不是用户想要的默认。现在默认 0，滑杆拖上去才进分。
DEFAULT_DIALECT_W = 0.0


def score(given: str, chars: List[Char], p: BaziProfile,
          surname: str = "", min_element: float = 0.5, lib=None,
          style: str | None = None, check_homophone: bool = True,
          stroke_mode: str = "kx", use_shape: bool = True,
          dup_w: float = 0.0, dup_prov: str | None = None,
          dup_mode: str = "char",
          zodiac: int | None = None, shape_w: float | None = None,
          drop_cov: bool = False, dialect_w: float | None = None,
          element_w: float | None = None) -> Scored | None:
    ws = [_char_weight(c, p) for c in chars]
    element = sum(ws) / len(ws)
    if element < min_element:                     # 硬门槛：名不可整体走忌
        return None
    if lib is not None:
        unknown = [c.ch for c in chars if lib.get(c.ch) is None]
        if unknown:
            raise ValueError(f"「{''.join(unknown)}」不在字库（3,590 字），无法给出五行依据；"
                             f"可先用 --require 换字，或把该字补进成品表后再用")
    if check_homophone:                           # 硬门槛：连读谐音负面词整名剔除
        from .taboo import homophone
        bad, why = homophone(surname, chars, lib)
        if bad:
            return None
    covered = {c.wx for c in chars if c.wx != NO_DIR and p.weight_of(c.wx) > 0}
    need = set(p.favored)
    cov = 0.0
    if p.primary_wx and p.primary_wx in covered:
        cov += 0.6
    if need - {p.primary_wx} and (need - {p.primary_wx}) & covered:
        cov += 0.4
    cov = min(1.0, cov)
    ssyl = _surname_syls(surname, lib)
    eup = _phonetic(chars, ssyl)
    ph, ph_notes = eup["score"], list(eup["notes"])
    quality = sum(0.6 * CONF_Q.get(c.conf, 0.3) + tier_of(c.ch) for c in chars) / len(chars)
    neutral_share = sum(1 for c in chars if c.wx == NO_DIR) / len(chars)
    from .style import style_share
    st = style_share(chars, style)
    # 字形路（P139）：改吃 nameeval（NameEvaluation 那套：天格/人格/地格/财格/灵格/总格/机缘宫
    # ＋梅花本互变三卦）。熊崎氏五格（strokes.shape_score）只在 compare() 里留作对照，不进分。
    from . import nameeval as _ne
    from .yinyun import dual_check, wuyin_stack
    from .dialect import scan as dialect_scan
    from .rarity import name_rarity
    dual = dual_check(chars, lambda c: c.wx if c.wx != NO_DIR else None)
    zw = zodiac if zodiac is not None else p.zodiac_num()
    # P175：父姓／母姓（可选）算出来的 6 个关系点也进能量平均（各 0.5 份）。
    # 由 service 把「父姓笔画/母姓笔画/父生肖/母生肖」挂在 profile 上，这里不另开参数，
    # 免得 8 个计分调用点各抄一遍。没挂就是 0 → 只有核心 7 点，分数与旧版一字不差。
    _pp = getattr(p, "parent", None) or {}
    nev = (_ne.score(surname, given, zw, stroke_mode,
                     fs_st=_pp.get("fs_st"), ms_st=_pp.get("ms_st"),
                     fz=_pp.get("fz"), mz=_pp.get("mz"),
                     sex=getattr(p, "sex", None)) if use_shape
           else {"ok": False, "why": "未启用"})
    shp_score = float(nev.get("score", 0.0)) if nev.get("ok") else 0.0
    shp = {"mode": stroke_mode, "ne": nev}
    from .collocation import score as colloc_score
    from .surname_clash import scan as clash_scan
    col = colloc_score(chars)
    rar = name_rarity(given)
    dia = dialect_scan(chars, surname)
    wd = wuyin_stack(chars)
    if wd["dup"]:
        ph = max(0.0, ph - 0.05)
        ph_notes.append("-0.05 同五音堆叠")
    # P46：爆款降权挪进打分本身——以前在生成器侧后扣，导致「同一个名字，score() 的分」和
    # 「排行榜上的分」不是一个数，网页只好再造一个「口径分」去对账。现在同源。
    dup_pen = None
    if dup_w:
        from .duplication import penalty_for
        dup_pen = penalty_for(given, surname, dup_prov, dup_mode, dup_w)
    # P144：用户按位指定了五行 → 喜用覆盖这一项不再计（它本来就是在评判「系统挑的五行对不对」，
    # 五行由用户定死之后这句话没有意义）。份额不蒸发，按比例补给其余六项固定项，总和仍为 1.00。
    _wd = DEFAULT_DIALECT_W if dialect_w is None else max(0.0, min(0.20, float(dialect_w)))
    _ws = (W["shape"] if shape_w is None else float(shape_w))
    # P174：五行契合也成了可调档（默认 0、最高 0.05）；不传就取 caliber 的默认值
    _we = (W.get("element", 0.0) if element_w is None else float(element_w))
    # P156：权重一律向 caliber.weights(方言, 字形) 要——它已经把 (1−方言−字形) 摊给七项，
    # 合计恒为 1.00。这里绝不能再乘一次 (1−方言−字形)，那会整体缩水 5%（实测总分少 0.077）。
    _w = _caliber_weights(_wd, _ws, _we)
    _w["style"] = _w["taste"]          # 口径表里叫 taste（雅度），引擎历史上叫 style
    if drop_cov:
        _share = _w.get("coverage", 0.0)
        _others = ["element", "taste", "phonetic", "quality", "rarity", "colloc"]
        _base = sum(_w[k] for k in _others) or 1.0
        for k in _others:
            _w[k] += _share * _w[k] / _base
        _w["coverage"] = 0.0
    total = (_w["element"] * (element + 1) / 2          # [-1,1] → [0,1]
             + _w["coverage"] * cov
             + _w["phonetic"] * ph
             + _w["quality"] * quality
             + _ws * shp_score
             + _w["dialect"] * dia["score"]
             + _w["style"] * st
             + _w["rarity"] * rar.get("comfort", rar["scarce"])
             + _w["colloc"] * col["score"]
             + W["neutral"] * neutral_share
             - (dup_pen["penalty"] if dup_pen else 0.0))
    return Scored(name=surname + given, given=given, chars=chars, score=round(total, 4),
                  detail={"element": round(element, 3), "coverage": round(cov, 2),
                          "phonetic": round(ph, 2), "quality": round(quality, 2),
                          "neutral_share": round(neutral_share, 2),
                          "style_fit": round(st, 2),
                          "shape": round(shp_score, 3),
                          "shape_w": round(W["shape"] if shape_w is None else float(shape_w), 4),
                          "element_w": round(W.get("element", 0.0) if element_w is None else float(element_w), 4),
                          "drop_cov": bool(drop_cov),
                          "shape_detail": nev,
                          "shape_mode": "nameeval",
                          "dual": {"same": dual["same"], "total": dual["total"],
                                   "ratio": dual["ratio"],
                                   "pairs": [f"{a}字义{b}/音韵{c}" for a, b, c, _ in dual["pairs"]]},
                          "rarity": rar,
                          "collocation": col,
                          "clash": clash_scan(surname, chars, lib),
                          "dialect": {"score": dia["score"], "note": dia["note"],
                                      "readings": dia["readings"]},
                          "wuyin": wd["wuyin"],
                          "polyphone": __import__("naming.taboo", fromlist=["x"]).polyphone_notes(chars),
                          "chars": [{"ch": c.ch, "py": c.py, "wx": c.wx, "conf": c.conf,
                                     "basis": c.basis} for c in chars],
                          "phonetic_notes": ph_notes,
                          "surname_syls": [f"{s['ch'] or '姓'}:{s['ini']}{s['fin']}{s['tone']}" for s in ssyl],
                          "euphony": {"pattern": eup["pattern"], "items": eup["items"]},
                          "why": _why(chars, p),
                          **({"dup_pen": dup_pen} if dup_pen else {})})


def _why(chars: List[Char], p: BaziProfile) -> str:
    out = []
    for c in chars:
        if c.wx == NO_DIR:
            out.append(f"{c.ch}无定向（中立）")
        else:
            w = p.weight_of(c.wx)
            tag = "首用" if w >= 1.0 else ("次用" if w >= 0.7 else ("慎用" if w < 0 else "中立"))
            out.append(f"{c.ch}{c.wx}·{tag}")
    return "；".join(out)


def _surname_syls(surname: str, lib) -> List[dict]:
    """姓氏 → 逐字音节（P137）。单姓 1 个、复姓 2 个；取不到的字跳过。"""
    if not surname:
        return []
    from .surname_py import syls as _ss
    return [{"ini": s["ini"], "fin": s["fin"], "tone": s["tone"], "ch": s["ch"]}
            for s in _ss(surname, lib)]


_TONE_MAP = {"ā": 1, "á": 2, "ǎ": 3, "à": 4, "ē": 1, "é": 2, "ě": 3, "è": 4,
             "ī": 1, "í": 2, "ǐ": 3, "ì": 4, "ō": 1, "ó": 2, "ǒ": 3, "ò": 4,
             "ū": 1, "ú": 2, "ǔ": 3, "ù": 4, "ǖ": 1, "ǘ": 2, "ǚ": 3, "ǜ": 4,
             "ń": 2, "ň": 3}
