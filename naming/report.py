# -*- coding: utf-8 -*-
"""报告层：把「一个字为什么是这个五行、这个名为什么排在这」写成可交付的说明书。

输出 Markdown，可直接给家长看，也可给开发做回归基线；所有判据都回指规范条款号。
"""
from __future__ import annotations
from typing import List
from .charlib import Char, NO_DIR
from .style import pick_style, style_share, STYLE_NAMES
from .taboo import polyphone_notes, surname_pinyin
from .strokes import compare as shape_compare, shuli
from .rarity import freq as ch_freq, grade as ch_grade, name_rarity, scarce as ch_scarce
from . import shuli81
from .dialect import GAP_NOTE
from .bazi_adapter import BaziProfile
from .scoring import Scored, W

DISCLAIMER = ("五行取值来自《字义路成品表 V1.4》逐字标注（规范 P1—P31），"
              "喜用来自 bazi_core 的启发式路线（decision_status=heuristic），"
              "**严格仲裁未闭合**，本报告只作起名方向取舍，不作吉凶或剂量承诺。")


def _wx_line(c: Char, p: BaziProfile) -> str:
    if c.wx == NO_DIR:
        return "无定向（中立，按 P1 弃权，不参与五行加权）"
    w = p.weight_of(c.wx)
    tag = "首用" if w >= 1.0 else ("次用" if w >= 0.7 else ("慎用" if w < 0 else "中立"))
    return f"{c.wx}（权重 {w:+.2f}，{tag}）"


def render_name(s: Scored, p: BaziProfile, surname: str, lib=None) -> str:
    chs = s.chars
    py_full, src = surname_pinyin(surname, lib)
    pys = [c.py for c in chs]
    tones = "-".join(str(c.tone or 0) for c in chs)
    d = s.detail
    L = []
    L.append(f"## {s.name}")
    L.append("")
    L.append(f"- 读音：{' '.join([py_full] + pys)}｜名调型 {tones}")
    L.append(f"- 五行结构：{''.join(c.wx if c.wx != NO_DIR else '○' for c in chs)}｜风格：{pick_style(chs)}")
    L.append(f"- 综合得分：**{s.score:.3f}**")
    try:
        from .duplication import estimate, fmt
        r = estimate(s.name, surname, scarce_of=None)
        L.append(f"- 同名估算：全国同龄约 **{fmt(r['per_year'])}** 人/年"
                 f"（区间 {fmt(r['lo'])}—{fmt(r['hi'])}，档位 {r['level']}）；只作量级提示，不进总分")
        if r.get("sound_hi"):
            L.append(f"- 同音区间（P37）：{fmt(r['sound_lo'])}—{fmt(r['sound_hi'])} 人/年"
                     f"（×{r['sound_iv']['ratio']:.2f}；上界＝池外同音字按 0.08% 上界补入）")
        iv = r.get("iv") or {}
        if iv.get("all"):
            L.append(f"- 同名区间（P35）：同龄 {fmt(iv['year'][0])}—{fmt(iv['year'][1])} 人/年；"
                     f"全国同名 {fmt(iv['all'][0])}—{fmt(iv['all'][1])} 人（{iv['all_basis']}）。"
                     "两把尺单位不同，不相加、不拼成一个区间")
    except Exception:
        pass
    L.append("")
    L.append("### 逐字说明")
    L.append("")
    L.append("| 字 | 拼音 | 五行 | 置信档 | 依据 | 与八字关系 |")
    L.append("|---|---|---|---|---|---|")
    for c in chs:
        L.append(f"| {c.ch} | {c.py} | {c.wx} | {c.conf} | {c.basis} | {_wx_line(c, p)} |")
    L.append("")
    L.append("### 评分分解")
    L.append("")
    L.append("| 项 | 得分 | 权重 | 说明 |")
    L.append("|---|---|---|---|")
    rows = [
        ("五行契合", d["element"], W["element"], "名整体按喜用权重折算，忌用字拖低"),
        ("喜用覆盖", d["coverage"], W["coverage"], "首用字是否出现（0.6）＋次用是否覆盖（0.4）"),
        ("顺口", d["phonetic"], W["phonetic"],
         "、".join(d["phonetic_notes"]) or "无特别加减"),
        ("字质", d["quality"], W["quality"], "取字档位（T1/T2/T3）与置信档（A—D）合成"),
        ("字形（五格·梅花）", d.get("shape", 0), d.get("shape_w", 0),
         "NameEvaluation 口径：天格=姓／人格=名+字／地格=字／财格／灵格=生肖／总格／机缘宫＋梅花本互变三卦；"
         "默认 0＝不进分，由 shape_w 决定"),
        ("风格", d.get("style_fit", 0), W["style"], "与所选风格字集的重合比例"),
        ("方言", d.get("dialect", {}).get("score", 0), W["dialect"], "粤语连读撞音/同音堆叠，有限词表提示"),
        ("稀缺", d.get("rarity", {}).get("comfort", 0), W["rarity"], "字频折算：太常见易重名、太生僻不好认，中间最优"),
        ("中立占位", d["neutral_share"], W["neutral"], "无定向字占比，按负项计"),
    ]
    for n, v, w, note in rows:
        L.append(f"| {n} | {v:+.2f} | {w:.2f} | {note} |")
    L.append("")
    # P140 笔画带：NameEvaluation 前半段（扫描 x→top3→+12→梅花取 2）的结果，默认只说明、不干预
    band = getattr(p, "band", None)
    if band:
        from .strokes import strokes as _st
        _m = (d.get("shape_detail") or {}).get("mode") or "kx"
        x = sum(_st(c.ch, _m) for c in chs)
        inb = x in set(band.get("x") or [])
        mode_txt = {"off": "不干预", "prefer": "带内优先", "only": "只看带内"}.get(band.get("mode"), "不干预")
        L.append("### 笔画带（NameEvaluation 前半段 · 可选约束）")
        L.append("")
        L.append(f"- 扫描：x＝名＋字总笔画，1—12 逐个算 {'／'.join(band.get('scan_keys') or [])}，"
                 f"按「凶数少→大凶少→大吉多→吉多→小吉多」取前 3：{'、'.join(str(v) for v in band.get('top3') or [])}")
        L.append(f"- 梅花：前 3 与「前 3＋12」共 {len(band.get('plum') or [])} 个候选，"
                 f"按三卦吉凶再取前 2 → 推荐带 **{'、'.join(str(v) for v in band.get('x') or [])}**")
        L.append(f"- 本名 x＝**{x}**，{'落在带内' if inb else '不在带内'}；本次模式：{mode_txt}")
        L.append(f"- 缺的口径：源码扫描 9 个点（含配偶／财帛宫／事业宫，要父母姓笔画与母亲生肖），"
                 f"本引擎只有孩子姓与生辰，只能用 6 个点；地格＝第二字笔画，扫描时 x 还没拆成两个字，这一层算不了")
        L.append("")
    cmp = shape_compare(surname, s.given)
    L.append("### 字形（五格·双口径）")
    L.append("")
    L.append("| 口径 | 天格 | 人格 | 地格 | 外格 | 总格 | 三才 | 人格数理 |")
    L.append("|---|---|---|---|---|---|---|---|")
    for tag, key, name in (("康熙", "kx", "kxp"), ("简体", "cn", "cnp")):
        g = cmp[key]["wuge"]
        L.append(f"| {tag} | {g['天格']} | {g['人格']} | {g['地格']} | {g['外格']} | {g['总格']} | "
                 f"{cmp[key]['sancai']} | {cmp[key]['ren_wx']} |")
    same = "两口径结论一致" if cmp["same_sancai"] and cmp["same_ren_wx"] else \
           "**两口径结论不同**：换口径会改变三才或人格数理，需家长确认用哪套"
    L.append("")
    L.append(f"- {same}（数理五行取尾数：1/2 木、3/4 火、5/6 土、7/8 金、9/0 水）")
    L.append("")
    L.append("### 方言读音（粤语 · Jyutping）")
    L.append("")
    L.append("| 字 | 粤拼 | 声母 | 韵母 | 声调 |")
    L.append("|---|---|---|---|---|")
    for x in (d.get("dialect") or {}).get("readings", []):
        L.append(f"| {x['ch']} | {x['syl'] or '—'} | {x['ini'] or '—'} | {x['fin'] or '—'} | {x['tone'] or '—'} |")
    L.append("")
    dv = (d.get("dialect") or {})
    L.append(f"- 连读检查：{dv.get('note', '—')}（方言得分 {dv.get('score', 0):.2f}）")
    L.append(f"- {GAP_NOTE}")
    L.append("")
    L.append("### 81 数理吉凶（附属说明 · 不计分）")
    L.append("")
    L.append(shuli81.explain(surname, s.given, (d.get("shape_detail") or {}).get("mode", "kx")))
    L.append("")
    L.append("### 重名度")
    L.append("")
    rar = d.get("rarity") or name_rarity(s.given)
    L.append("| 字 | 通用规范汉字表 | 稀缺度 | 语料字频（辅助） |")
    L.append("|---|---|---|---|")
    for c in chs:
        g = ch_grade(c.ch)
        L.append(f"| {c.ch} | {g['label'] if g else '表外'} | {ch_scarce(c.ch):.2f} | {ch_freq(c.ch):,} |")
    L.append("")
    L.append(f"- 重名风险 **{rar['risk']}**（名的平均稀缺度 {rar['scarce']:.2f}，"
             f"舒适度 {rar['comfort']:.2f}）")
    if rar["no_freq_chars"]:
        L.append(f"- 无分级数据：{'、'.join(rar['no_freq_chars'])}（按 0.60 中间值处理，不再当极生僻）")
    L.append("- 口径提醒：常用度以《通用规范汉字表》三级分级为主口径（一级 3,500／二级 3,000／"
             "三级 1,605／表外），一级内部用 Unihan kFrequency 细分；旧语料字频表在 1.8 万名后截断，"
             "只作辅助列，不参与打分。分级只反映「别人认不认得」，满街感另由重名层承担")
    L.append("")
    L.append("### 八字与取舍")
    L.append("")
    L.append(f"- {p.summary_line()}")
    L.append("- 权重：" + " ".join(f"{k}:{p.weight_of(k):+.2f}" for k in ("木", "火", "土", "金", "水")))
    for n in p.notes:
        L.append(f"- {n}")
    L.append("")
    risks = []
    poly = polyphone_notes(chs)
    risks += poly
    if any(c.wx == NO_DIR for c in chs):
        risks.append("含无定向字：字面无五行取向，靠另一字承担喜用")
    if src.startswith("未收录"):
        risks.append("姓氏未收录读音，谐音校验已跳过")
    if not risks:
        risks.append("未发现多音字与谐音风险；重名率仍需人工确认；方言仅覆盖粤语（闽南语、吴语未接）")
    L.append("### 待确认")
    L.append("")
    for r in risks:
        L.append(f"- {r}")
    L.append("")
    L.append(f"> {DISCLAIMER}")
    L.append("")
    return "\n".join(L)


def render_batch(name_surname: str, cands: List[Scored], p: BaziProfile, lib=None,
                 style: str | None = None, extra_note: str = "") -> str:
    L = [f"# 起名报告 · {name_surname}", "",
         f"**八字**：{p.summary_line()}", "",
         f"**权重**：" + " ".join(f"{k}:{p.weight_of(k):+.2f}" for k in ("木", "火", "土", "金", "水")), ""]
    for n in p.notes:
        L.append(f"- {n}")
    if style:
        L.append(f"- 风格偏好：{style}")
    if extra_note:
        L.append(f"- {extra_note}")
    L.append("")
    L.append("## 候选总览")
    L.append("")
    L.append("| # | 姓名 | 得分 | 五行 | 风格契合 | 判据 |")
    L.append("|---|---|---|---|---|---|")
    for i, s in enumerate(cands, 1):
        L.append(f"| {i} | {s.name} | {s.score:.3f} | "
                 f"{''.join(c.wx if c.wx != NO_DIR else '○' for c in s.chars)} | "
                 f"{s.detail.get('style_fit', 0):.2f} | {s.detail['why']} |")
    L.append("")
    for s in cands[:3]:
        L.append(render_name(s, p, name_surname[:-len(s.given)] if s.given else name_surname, lib))
    return "\n".join(L)
