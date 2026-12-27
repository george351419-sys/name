# -*- coding: utf-8 -*-
"""字库层：加载字义路成品表，提供按五行取字与可用性过滤。"""
from __future__ import annotations
import csv, os, re
from dataclasses import dataclass
from typing import Dict, List
from .nameable import WHITELIST, T1, T2, T3

WX = ("木", "火", "土", "金", "水")
NO_DIR = "无定向"

# 起名禁用：负面/不雅/丧葬/疾病/刑狱/器物泛称
BLACKLIST = set("""
死 亡 丧 殇 殡 棺 椁 坟 墓 冢 尸 鬼 魂 魄 孽 灾 祸 殃 凶 煞 邪 妖 魔 怪
病 疾 症 癌 瘟 疫 疮 疡 痈 疽 瘤 疠 疫 毒 瘾 瘫 痴 傻 蠢 呆 丑 陋 贱 卑
屎 尿 粪 溺 秽 污 浊 臭 腥 臊 膻 痰 涕 唾 脓 血 尸
贼 盗 匪 妓 娼 嫖 奴 婢 囚 狱 刑 戮 斩 剐 杀 弑 毒 酷 暴 虐
哭 嚎 泣 啼 悲 哀 愁 怨 恨 妒 忌 吝 贪 痴 嗔 怖 惧 恐 惶
粪 坑 厕 溷 棺 殓 冥 阴 煞 祟
""".split())
# 虚词/结构助词，不作名
FUNC = set("之 乎 者 也 矣 焉 哉 兮 而 其 乃 于 与 及 兮 尔 耳 夫 盖 唯 惟".split())

@dataclass(frozen=True)
class Char:
    pos: int
    ch: str
    py: str
    wx: str          # 五行值，含 "无定向"
    conf: str        # A/B/C/D
    basis: str
    status: str
    tone: int
    initial: str
    final: str
    usable: bool
    tier: str = ""      # T1/T2/T3/""
    reason: str = ""
    rad: str = ""       # P22 部首（语义簇），来自 Unihan kRSUnicode
    y: str = ""         # P23 义类（部首之下的语义分组），来自 semclass.csv

_TONE_MAP = {
    "ā": 1, "á": 2, "ǎ": 3, "à": 4, "ē": 1, "é": 2, "ě": 3, "è": 4,
    "ī": 1, "í": 2, "ǐ": 3, "ì": 4, "ō": 1, "ó": 2, "ǒ": 3, "ò": 4,
    "ū": 1, "ú": 2, "ǔ": 3, "ù": 4, "ǖ": 1, "ǘ": 2, "ǚ": 3, "ǜ": 4,
    "ń": 2, "ň": 3, "m̀": 4,
}

_BASE = {"ā": "a", "á": "a", "ǎ": "a", "à": "a", "ē": "e", "é": "e", "ě": "e",
         "è": "e", "ī": "i", "í": "i", "ǐ": "i", "ì": "i", "ō": "o", "ó": "o",
         "ǒ": "o", "ò": "o", "ū": "u", "ú": "u", "ǔ": "u", "ù": "u", "ǖ": "v",
         "ǘ": "v", "ǚ": "v", "ǜ": "v", "ń": "n", "ň": "n"}


def parse_py(py: str):
    base = "".join(_BASE.get(ch, ch) for ch in py)   # 声调符号→本韵母，不丢元音
    tone = 0
    for ch in py:
        if ch in _TONE_MAP:
            tone = _TONE_MAP[ch]
            break
    m = re.match(r"(zh|ch|sh|[bpmfdtnlgkhjqxrzcsyw])", base)
    initial = m.group(1) if m else ""
    final = base[len(initial):]
    return tone, initial, final, base


class CharLib:
    def __init__(self, csv_path: str, allow_all: bool = False):
        self.chars: List[Char] = []
        self.by_ch: Dict[str, Char] = {}
        rad_map = {}
        _rp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "radical.csv")
        if os.path.exists(_rp):
            import csv as _csv2
            for _r in _csv2.DictReader(open(_rp, encoding="utf-8-sig")):
                rad_map[_r["字"]] = _r["部首"]
        sem_map = {}
        _sp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "semclass.csv")
        if os.path.exists(_sp):
            import csv as _csv3
            for _r in _csv3.DictReader(open(_sp, encoding="utf-8-sig")):
                sem_map[_r["字"]] = _r["义类"]
        with open(csv_path, encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                ch = (r["字"] or "").strip()
                if len(ch) != 1:
                    continue
                wx = (r["五行值"] or "").strip()
                conf = (r["置信档"] or "D").strip()
                status = (r.get("status") or "approved").strip()
                tone, ini, fin, base = parse_py((r["拼音"] or "").strip())
                usable, why = True, ""
                if status != "approved":
                    usable, why = False, "pending"
                elif ch in BLACKLIST:
                    usable, why = False, "禁用字（负面/不雅）"
                elif ch in FUNC:
                    usable, why = False, "虚词"
                elif not allow_all and ch not in WHITELIST:
                    usable, why = False, "不在宜名字表"
                elif wx == NO_DIR and conf == "D":
                    usable = True          # 中立字可用，但权重低
                tier = "T1" if ch in T1 else ("T2" if ch in T2 else ("T3" if ch in T3 else ""))
                c = Char(int(r["位次"]), ch, r["拼音"], wx, conf, r["依据"], status,
                         tone, ini, fin, usable, tier, why, rad_map.get(ch, ""),
                         sem_map.get(ch, ""))
                self.chars.append(c)
                self.by_ch.setdefault(ch, c)
        # P166：批几的「字义路补标」小表（扩池新增字）只并了导出侧、没并引擎侧，
        # 结果是名池里有、引擎里没有——前端照 data.js 排出名字，引擎却从来没考过它。
        # 这里按 glob 兜住所有批次，按成品表的同一套口径建 Char（位次给 9999=表外补入）。
        import glob as _glob
        _dd = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
        for _p in sorted(_glob.glob(os.path.join(_dd, "字义路补标_批*_*字.csv"))):
            for r in csv.DictReader(open(_p, encoding="utf-8-sig")):
                ch = (r.get("字") or "").strip()
                if len(ch) != 1 or ch in self.by_ch:
                    continue
                if (r.get("status") or "approved").strip() != "approved":
                    continue
                wx = (r.get("五行值") or "").strip()
                conf = (r.get("置信档") or "D").strip()
                tone, ini, fin, base = parse_py((r.get("拼音") or "").strip())
                usable, why = True, ""
                if ch in BLACKLIST:
                    usable, why = False, "禁用字（负面/不雅）"
                elif ch in FUNC:
                    usable, why = False, "虚词"
                elif not allow_all and ch not in WHITELIST:
                    usable, why = False, "不在宜名字表"
                tier = "T1" if ch in T1 else ("T2" if ch in T2 else ("T3" if ch in T3 else ""))
                c = Char(9999, ch, r.get("拼音", ""), wx, conf, r.get("依据", ""), "approved",
                         tone, ini, fin, usable, tier, why, rad_map.get(ch, ""), sem_map.get(ch, ""))
                self.chars.append(c)
                self.by_ch.setdefault(ch, c)

        self.core: Dict[str, List[Char]] = {w: [] for w in WX}
        self.fallback: Dict[str, List[Char]] = {w: [] for w in WX}
        self.core_neutral: List[Char] = []
        for c in self.chars:
            if not c.usable:
                continue
            pool = self.core if c.tier in ("T1", "T2") else self.fallback
            if c.wx in WX:
                pool[c.wx].append(c)
            elif c.tier in ("T1", "T2"):
                self.core_neutral.append(c)
        # 池排序：字质档位 → 语料常见度（家长更认常见字）→ 置信档 → 位次
        # 早版按位次（字库原序）排，导致 pool_size 一改，能进池的字就换一批、推荐结果跟着翻。
        from .rarity import freq as _freq
        _tier_rank = {"T1": 0, "T2": 1, "T3": 2, "": 3}
        _conf_rank = {"A": 0, "B": 1, "C": 2, "D": 3}

        def _key(x):
            return (_tier_rank.get(x.tier, 3), -_freq(x.ch), _conf_rank.get(x.conf, 9), x.pos)

        for v in list(self.core.values()) + list(self.fallback.values()):
            v.sort(key=_key)
        self.core_neutral.sort(key=_key)

    def pool(self, wx: str, limit: int = 160, min_core: int = 30) -> List[Char]:
        """优质池优先；某五行优质字不足 min_core 时才用 T3 兜底补足。"""
        core = self.core[wx]
        if len(core) >= min_core:
            return core[:limit]
        fb = self.fallback[wx]
        merged = core + [c for c in fb if c.ch not in {x.ch for x in core}]
        merged.sort(key=lambda x: (x.tier != "T1", x.tier != "T2", x.pos))
        return merged[:limit]

    def neutral_pool(self, limit: int = 160) -> List[Char]:
        return self.core_neutral[:limit]

    # 兼容旧字段名
    @property
    def by_wx(self):
        return self.core

    def get(self, ch: str):
        return self.by_ch.get(ch)

    def stats(self):
        return {"total": len(self.chars),
                "usable": sum(1 for c in self.chars if c.usable),
                "core": {w: len(v) for w, v in self.core.items()},
                "fallback": {w: len(v) for w, v in self.fallback.items()},
                "neutral": len(self.core_neutral),
                "tiers": {"T1": sum(1 for c in self.chars if c.usable and c.tier == "T1"),
                          "T2": sum(1 for c in self.chars if c.usable and c.tier == "T2"),
                          "T3": sum(1 for c in self.chars if c.usable and c.tier == "T3")}}
