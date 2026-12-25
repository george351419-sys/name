# -*- coding: utf-8 -*-
"""字形路：双口径笔画（康熙 / 现代简体）→ 五格 → 数理五行 → 三才生克。

口径说明（两套并存，用户可切换）：
- 康熙口径（默认）：按康熙字典部首笔画计算，简体字先取繁体字身（如 为→爲 12 画、说→說 14 画），
  与汉典「康熙笔画」逐字对齐（本表抽样 27 字全中）。
- 简体口径：按现代规范笔画（Unihan kTotalStrokes），对应今天写字、签名、笔画输入的直观感受。
两口径在 3,590 字里有 1,999 字笔画不同、1,607 字数理五行不同 —— 这正是必须让用户选口径的原因。

数理五行取尾数法：1/2 木、3/4 火、5/6 土、7/8 金、9/0 水。
"""
from __future__ import annotations
import csv, os
from typing import Dict, List, Tuple

SHENG = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}   # X 生 SHENG[X]
KE = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}        # X 克 KE[X]
_D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
_STROKE: Dict[str, Tuple[int, int]] = {}


def _load():
    if _STROKE:
        return
    p = os.path.join(_D, "strokes.csv")
    if not os.path.exists(p):
        return
    for r in csv.DictReader(open(p, encoding="utf-8")):
        kx = int(r["康熙笔画"]) if r["康熙笔画"] else 0
        cn = int(r["简体笔画"]) if r["简体笔画"] else 0
        _STROKE[r["字"]] = (kx or cn, cn or kx)


def strokes(ch: str, mode: str = "kx") -> int:
    """取字的笔画；mode=kx 康熙、cn 简体。缺数据回 0。"""
    _load()
    kx, cn = _STROKE.get(ch, (0, 0))
    return kx if mode == "kx" else cn


def shuli(n: int) -> str:
    return {1: "木", 2: "木", 3: "火", 4: "火", 5: "土", 6: "土",
            7: "金", 8: "金", 9: "水", 0: "水"}[n % 10]


# 常见复姓（两字姓），五格算法与单姓不同
COMPOUND = set("""欧阳 太史 端木 上官 司马 东方 独孤 南宫 万俟 闻人 夏侯 诸葛 尉迟 公羊 赫连
澹台 皇甫 宗政 濮阳 公冶 太叔 申屠 公孙 慕容 仲孙 钟离 长孙 宇文 司徒 鲜于 司空 闾丘
子车 亓官 司寇 巫马 公西 颛孙 壤驷 公良 漆雕 乐正 宰父 谷梁 拓跋 夹谷 轩辕 令狐 段干
百里 呼延 东郭 南门 羊舌 微生 公户 公玉 公仪 梁丘 公仲 公上 公门 公山 公坚 左丘 公伯
西门 公祖 第五 公乘 贯丘 公皙 南荣 东里 东宫 仲长 子书 子桑 即墨 达奚 褚师""".split())


def wuge(surname: str, given: str, mode: str = "kx") -> Dict[str, int]:
    """五格。

    单姓：天格＝姓+1；人格＝姓+名1；地格＝名1+名2（单名＋1）；外格＝名末+1；总格＝全部。
    复姓（欧阳/司马/上官…）：天格＝两字之和；人格＝姓末字+名1；外格＝名末+姓首字；总格＝全部。
    """
    sn = surname or ""
    comp = len(sn) == 2 and sn in COMPOUND
    if comp:
        s1, s2 = strokes(sn[0], mode), strokes(sn[1], mode)
    else:
        s1, s2 = 0, strokes(sn[-1] if sn else "", mode)
    gs = [strokes(c, mode) for c in given]
    base = s1 + s2 if comp else s2
    tian = (s1 + s2) if comp else s2 + 1
    ren = (s2 + (gs[0] if gs else 0)) if comp else (s2 + (gs[0] if gs else 0))
    di = (gs[0] + gs[1]) if len(gs) >= 2 else ((gs[0] + 1) if gs else 0)
    wai = (gs[-1] + s1) if (comp and gs) else ((gs[-1] + 1) if gs else 0)
    zong = base + sum(gs)
    return {"天格": tian, "人格": ren, "地格": di, "外格": wai, "总格": zong}


def missing(*chars: str) -> List[str]:
    """返回缺笔画数据的字（含姓），供上层降级并提示。"""
    _load()
    return [c for c in chars if c and c not in _STROKE]


def sancai(w: Dict[str, int]) -> Tuple[str, float]:
    """三才（天/人/地）生克：相生 +0.25、相克 −0.25，基准 0.5。"""
    a, b, c = shuli(w["天格"]), shuli(w["人格"]), shuli(w["地格"])
    s = 0.5
    for x, y in ((a, b), (b, c)):
        if SHENG[x] == y or SHENG[y] == x:
            s += 0.25
        elif KE[x] == y or KE[y] == x:
            s -= 0.25
    return f"{a}{b}{c}", max(0.0, min(1.0, s))


def shape_score(surname: str, given: str, favored: List[str] | set,
                mode: str = "kx") -> dict:
    """字形维度得分：三才生克（0—1）为主，人格落喜用再 +0.15。"""
    w = wuge(surname, given, mode)
    miss = missing(*surname, *given)
    if miss:
        return {"score": 0.0, "wuge": w, "sancai": "—", "ren_wx": "—",
                "mode": mode, "missing": miss, "skipped": True}
    sc, base = sancai(w)
    ren_wx = shuli(w["人格"])
    bonus = 0.15 if ren_wx in set(favored) else 0.0
    score = max(0.0, min(1.0, base + bonus))
    return {"mode": mode, "wuge": w, "sancai": sc, "sancai_score": base,
            "ren_wx": ren_wx, "ren_favored": bool(bonus), "score": round(score, 3)}


def compare(surname: str, given: str) -> dict:
    """两口径对照，用于报告里展示“换口径会不会变结论”。"""
    kx = shape_score(surname, given, [], "kx")
    cn = shape_score(surname, given, [], "cn")
    return {"kx": kx, "cn": cn,
            "same_wuge": kx["wuge"] == cn["wuge"],
            "same_sancai": kx["sancai"] == cn["sancai"],
            "same_ren_wx": kx["ren_wx"] == cn["ren_wx"]}
