# -*- coding: utf-8 -*-
"""风格层：雅致 / 大气 / 清新 / 温润 四类字感，用于个性化排序。

只是排序偏好，不改变五行合规与硬门槛：风格分权重 0.07，
同一五行组合内按家长偏好微调，避免「全都一个味道」。
"""
from __future__ import annotations

STYLES = {
    "雅致": set("雅静清微诗文芷兰蕙馨宁和素婉柔筠竹琴书墨砚韵怀初知若秋澄澈映雪霜月白"
               "黛笺疏澹湛瑟瑶瑾瑜璇琳玉"),
    "大气": set("浩宇轩昊天岳峻峰川海涛博宏弘伟卓远行邦国毅刚锐锋铭钧泰山坤乾正大光明辉"
               "雄阔翰钧霆"),
    "清新": set("清溪沐沁澄澈露雨雪青翠碧绿荷莲若初新春晓晨晗曦明昀昕葳芊芃蓁芮荇菡"
               "滢湄岚泓泠"),
    "温润": set("温润和柔安宁恬愉悦怡惠淑淳雅玉瑜瑾琼璇瑞祥善良厚德恺悌恂忱祺祉"
               "谦淳懿"),
}

STYLE_NAMES = list(STYLES)


_TASTE = None


def _taste_map():
    """字 → 雅度（1—5），来自 taste.csv。网页上这一项叫「雅度」，引擎历史上叫 style。"""
    global _TASTE
    if _TASTE is None:
        import csv, os
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "taste.csv")
        m = {}
        with open(p, encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                try:
                    m[r["字"]] = int(r["雅度"])
                except (KeyError, ValueError):
                    pass
        _TASTE = m
    return _TASTE


def taste_share(chars) -> float:
    """雅度归一：mean((雅度−1)/4)，与网页 _tn 同一把尺。"""
    m = _taste_map()
    vals = [(m.get(c.ch, 3) - 1) / 4 for c in chars]
    return sum(vals) / len(vals) if vals else 0.0


def style_share(chars, style: str | None) -> float:
    """名中落在该风格字集的占比（0—1）。

    P45：未指定风格时不再返回 0——那等于把这 0.13 的权重白扔，还会让
    「11 例没写风格的名字」在 CLI 里比网页低一截。改为退回雅度（同一把尺）。
    """
    if not style or style not in STYLES:
        return taste_share(chars)
    s = STYLES[style]
    return sum(1 for c in chars if c.ch in s) / len(chars)


def pick_style(chars) -> str:
    """给一个名字反推最贴近的风格（用于报告）。"""
    best, hit = "—", 0
    for name, s in STYLES.items():
        k = sum(1 for c in chars if c.ch in s)
        if k > hit:
            best, hit = name, k
    return best
