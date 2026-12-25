# -*- coding: utf-8 -*-
"""常用度层（P31 口径替换）：主口径＝《通用规范汉字表》三级分级。

口径演进：
- v1.20 及以前：唯一来源 freq.csv（rime-essay 44 万词条字频）。该表约 1.8 万名
  之后被截断，字频记 0、稀缺度记 1.0，于是名池里一批雅字（瑶 璐 璎 祎 芊 芮
  菡 蓁 薏 蘅 馥）被当成「极生僻」——重名风险与舒适度两路同时偏。
- v1.22（P31）起：主口径换成国家标准三级字表（一级 3,500／二级 3,000／
  三级 1,605／表外），一级内部再用 Unihan 15.1 kFrequency（1 最常用 → 5 最少用）
  细分。语料字频只保留作报告里的辅助参考列。

落点（稀缺度：0 满街 → 1 极生僻）：
一级 kf1/2/3/4/5 → 0.10/0.13/0.16/0.19/0.22（无 kf 0.18）；二级 0.42；三级 0.72；表外 0.88。

舒适度「别人认不认得、打不打得出」＝稀缺度的单调递减折线，不再对「太常见」扣分：
满街感是重名层（P15/P21）的活，两处不重复罚同一件事。
折线控制点：(0, 0.95) (0.25, 0.90) (0.45, 0.84) (0.75, 0.55) (0.90, 0.30)。

重名风险按名的平均稀缺度分档（P31 随口径同步）：≥0.75 低／0.55—0.75 中低／
0.30—0.55 中／<0.30 高。
"""
from __future__ import annotations
import csv, os
from typing import Dict, Tuple

_D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
_FREQ: Dict[str, Tuple[int, float]] = {}       # 旧语料字频（仅辅助展示）
_GRADE: Dict[str, dict] = {}                   # 通用表分级（主口径）

# 舒适度折线（与 web/app.js 的 comfortOf 必须逐点一致）
_CURVE = ((0.0, 0.95), (0.25, 0.90), (0.45, 0.84), (0.75, 0.55), (0.90, 0.30))


def _load():
    if _GRADE:
        return
    p = os.path.join(_D, "freq.csv")
    if os.path.exists(p):
        for r in csv.DictReader(open(p, encoding="utf-8")):
            try:
                _FREQ[r["字"]] = (int(r["字频"]), float(r["稀缺度"]))
            except (ValueError, KeyError):
                _FREQ[r["字"]] = (0, 1.0)
    p = os.path.join(_D, "grade.csv")
    if os.path.exists(p):
        for r in csv.DictReader(open(p, encoding="utf-8-sig")):
            _GRADE[r["字"]] = {"lvl": int(r["通用表级别"]), "label": r["简档"],
                               "kf": r["kFrequency"] or "", "scarce": float(r["稀缺度"])}


def grade(ch: str):
    """通用表分级：{lvl:1/2/3/0, label, kf, scarce}；表内无此字返回 None。"""
    _load()
    return _GRADE.get(ch)


def freq(ch: str) -> int:
    """语料字频（辅助列，截断区不可信，不参与打分）。"""
    _load()
    return _FREQ.get(ch, (0, 1.0))[0]


def scarce(ch: str) -> float:
    """稀缺度（主口径）。表内无分级时退回旧字频，仍无数据按 0.60（中间值）。"""
    _load()
    g = _GRADE.get(ch)
    if g:
        return g["scarce"]
    v = _FREQ.get(ch)
    if v:
        return v[1]
    return 0.60


def comfort_of(scarce_value: float) -> float:
    """「好念又好认」的舒适度：稀缺度越低越好认，折线单调递减。"""
    x, pts = scarce_value, _CURVE
    if x <= pts[0][0]:
        return pts[0][1]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x <= x1:
            t = (x - x0) / (x1 - x0)
            return round(y0 + (y1 - y0) * t, 4)
    return pts[-1][1]


def risk_band(scarce_value: float) -> str:
    if scarce_value >= 0.75:
        return "低"
    if scarce_value >= 0.55:
        return "中低"
    if scarce_value >= 0.30:
        return "中"
    return "高"


def name_rarity(given: str) -> dict:
    """名的稀缺度、舒适度与重名风险。无分级数据的字单列（不再按极稀处理）。"""
    vals, miss = [], []
    for ch in given:
        if not grade(ch):
            miss.append(ch)
        vals.append(scarce(ch))
    avg = sum(vals) / len(vals) if vals else 0.5
    mf = sum(freq(ch) for ch in given) / max(1, len(given))
    labels = [grade(ch)["label"] for ch in given if grade(ch)]
    return {"scarce": round(avg, 3), "comfort": comfort_of(avg),
            "mean_freq": round(mf, 1), "risk": risk_band(avg),
            "grades": labels, "no_freq_chars": miss}
