# -*- coding: utf-8 -*-
"""方言路（粤语）：字音、同音堆叠、忌讳音节同音提示。

数据：Unihan 15.0.0 `kCantonese`（Jyutping），全表 3590 字覆盖 100%，名池 100%。
边界：
1. 只有粤语。闽南语、吴语（含台州话）无权威开放单字音表，本版不接，报告里显式标“数据缺口”；
2. 忌讳词表是**有限表**（11 条，见 CANT_TABOO），非穷举，只作提示与小幅扣分，不做整名剔除；
   其中只有「同音节同调」（完全同音）才扣分；P97 撤掉了「同声韵异调」（近音）那一档——
   粤语 6 个声调，异调即异词（瑞 seoi6 / 衰 seoi1、秋 cau1 / 臭 cau3），实测那 22 个字里
   12 个是 S/A 层高分字（瑞·穗·珊·鸿·芙·秋），是系统性误伤，不是判据；
3. 粤拼以广州话为准，香港口音个别字声母有异（如 n/l 相混），不作地区细分。
"""
from __future__ import annotations
import csv, os
from typing import Dict, List

_D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
_C: Dict[str, dict] = {}

# 粤语忌讳音节（有限表，附由来；非穷举）
CANT_TABOO = {
    "syu1": ("输", "书/输同音，港人买书说“买赢”"),
    "hung1": ("凶", "空/凶同音，空屋称“吉屋”"),
    "sit6": ("蝕", "舌/蚀同音，猪舌称“猪脷”"),
    "saan3": ("散", "伞/散同音，送伞忌“散”"),
    "sei2": ("死", "四/死近音，楼盘跳层避 4"),
    "seoi1": ("衰", "衰运"),
    "cau3": ("臭", ""),
    "fu2": ("苦", ""),
    "beng6": ("病", ""),
    "gau2": ("狗", "九/狗同音"),
    "cat1": ("柒", "粤语粗俗语，七同音"),
}


def _load():
    if _C:
        return
    p = os.path.join(_D, "dialect.csv")
    if not os.path.exists(p):
        return
    for r in csv.DictReader(open(p, encoding="utf-8-sig")):
        _C[r["字"]] = {"syl": r["粤拼"], "ini": r["粤声母"], "fin": r["粤韵母"],
                       "tone": r["粤声调"], "src": r["方言来源"]}


def get(ch: str) -> dict:
    _load()
    return _C.get(ch, {})


def jyutping(chars) -> List[dict]:
    out = []
    for c in chars:
        d = get(c.ch)
        out.append({"ch": c.ch, "syl": d.get("syl", ""), "ini": d.get("ini", ""),
                    "fin": d.get("fin", ""), "tone": d.get("tone", ""),
                    "src": d.get("src", "缺")})
    return out


INITIALS = ["gw", "kw", "ng", "b", "p", "m", "f", "d", "t", "n", "l",
            "g", "k", "h", "w", "z", "c", "s", "j"]


def parse(syl: str):
    """Jyutping 音节 → (声母, 韵母, 声调)。"""
    s = (syl or "").strip().lower()
    tone = ""
    if s and s[-1].isdigit():
        tone, s = s[-1], s[:-1]
    ini = ""
    for x in INITIALS:
        # P137：原来是 len(s) > len(x)，导致自成音节的鼻音声母（吴 ng4、唔 m4）被拆成 n+g、m 空韵。
        # 加等号后 ng/m 单独成音节时才认得出来；两字母及以上仍要求后面还有韵母（na 不会被当成 n+a？会，但 n 本就是声母）。
        if s.startswith(x) and len(s) >= len(x) and (len(s) > len(x) or x in ("ng", "m", "n")):
            ini, s = x, s[len(x):]
            break
    return ini, s, tone


_TAB_INDEX = {}


def _tab_index():
    """音节 → (声调, 音节, 忌讳字, 由来)。P97 起因不再用于「近音」判定，
    只留给统计脚本查「这条忌讳音在名池里到底有没有同音字」（work/p97/mkreach.py）。"""
    if _TAB_INDEX:
        return _TAB_INDEX
    for syl, (w, why) in CANT_TABOO.items():
        ini, fin, tone = parse(syl)
        _TAB_INDEX[(ini, fin)] = (tone, syl, w, why)
    return _TAB_INDEX


def scan(chars, surname: str = "") -> dict:
    """返回 {readings, hits, dup, score, note}

    hits：与忌讳音节**完全同音**（同声韵同调，扣 0.5）。异调不算——P97 已撤掉近音那一档。
    dup ：整名（姓+名）里两个音节粤拼完全相同（同音节**且同调**），读起来绕口、也易被取谐音绰号，扣 0.3
    surname（P137）：姓氏字也进扫描——单姓 1 个字、复姓 2 个字。此前只扫名字，等于「姓+名连读」
    的忌讳从来查不出来。姓氏字若在方言表里没数据就跳过（不硬塞假读音）。
    """
    rs = []
    for ch in (surname or "").strip():
        d = get(ch)
        rs.append({"ch": ch, "syl": d.get("syl", ""), "ini": d.get("ini", ""),
                   "fin": d.get("fin", ""), "tone": d.get("tone", ""),
                   "src": d.get("src", "缺"), "in_surname": True})
    for r in jyutping(chars):
        r["in_surname"] = False
        rs.append(r)
    hits = []
    for r in rs:
        if not r["syl"]:
            continue
        # P97：只认「完全同音」。异调不判——见模块 docstring 第 2 条。
        if r["syl"] in CANT_TABOO:
            w, why = CANT_TABOO[r["syl"]]
            hits.append((r["ch"], r["syl"], w, "同音", why))
    syls = [r["syl"] for r in rs if r["syl"]]
    dup = []
    seen = {}
    for r in rs:
        if r["syl"] and r["syl"] in seen:
            dup.append((seen[r["syl"]], r["ch"], r["syl"]))
        elif r["syl"]:
            seen[r["syl"]] = r["ch"]
    score = 1.0
    for h in hits:
        score -= 0.5
    score -= 0.3 * len(dup)
    score = max(0.0, round(score, 3))
    if hits or dup:
        note = "；".join([(f"{c}（{s}）本字即忌语" if c == w else f"{c}（{s}）≈{w}·{k}")
                         for c, s, w, k, _ in hits] +
                        [f"{a}{b} 粤拼同为 {s}" for a, b, s in dup])
    else:
        note = "粤语连读无撞音"
    return {"readings": rs, "hits": hits, "dup": dup, "score": score, "note": note}


def coverage() -> dict:
    _load()
    tot = len(_C)
    have = sum(1 for v in _C.values() if v["syl"])
    return {"total": tot, "have": have,
            "ratio": round(have / tot, 4) if tot else 0.0}


GAP_NOTE = ("方言覆盖：粤语全表 100%（Unihan 15.0.0 kCantonese）；"
            "闽南语、吴语（含台州话）无权威开放单字音表，本版不接，属已知数据缺口。")


# ---- P93：姓氏在粤语里自带的一层雷 -------------------------------
# 为什么单独做：方言项只查**名里的字**有没有撞忌讳音节（见上面 CANT_TABOO），
# 查不出「姓 + 名」连起来是什么意思。而粤语区最典型的坑恰恰在这一层——
# 吴广德＝唔讲得、吴洁芬＝唔结婚、徐定富＝除定裤。这一层是语义，本系统判不了，
# 所以只做「告知 + 给已知雷区示例」，不扣分、不进总分。
_SUR = {}
_SUR_P = os.path.join(_D, "sur_cant.csv")


def surname_note(surname: str):
    """姓在粤语里是否自带否定／不雅读音。命中返回 dict，未收录返回 None。

    注意：**未收录不等于安全**，只表示这层没有被文献记录到我们这张表里。
    """
    if not _SUR and os.path.exists(_SUR_P):
        for r in csv.DictReader(open(_SUR_P, encoding="utf-8-sig")):
            _SUR[r["姓"]] = r
    return _SUR.get((surname or "").strip())


def surname_rows() -> int:
    if not _SUR and os.path.exists(_SUR_P):
        surname_note("")
    return len(_SUR)
