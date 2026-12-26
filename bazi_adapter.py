# -*- coding: utf-8 -*-
"""八字适配层：把 bazi_core 的输出收敛成起名引擎需要的「喜用权重表」。

对外只暴露一个函数 analyze()，返回 BaziProfile。
所有原始结论（三维度、仲裁状态）都保留在 raw_summary 里，便于说明与审计；
起名打分只用 profile.weight_of(wx)，不把 heuristic 当成确定结论。
"""
from __future__ import annotations
import os, sys, json
from dataclasses import dataclass, field
from typing import Dict, List

WX = ("木", "火", "土", "金", "水")
DEFAULT_REPO = os.environ.get("BAZI_CORE_PATH", os.path.join(os.path.dirname(__file__), "..", "bazixiyong"))


def _load_core(repo: str = DEFAULT_REPO):
    repo = os.path.abspath(repo)
    if repo not in sys.path:
        sys.path.insert(0, repo)
    from bazi_core.paipan import analyze_birth  # noqa: E402
    return analyze_birth


@dataclass
class BaziProfile:
    bazi: str
    day_gan: str
    day_wx: str
    sex: str
    favored: List[str]                 # 有序：首用在前
    caution: List[str]                 # 反向意见/慎用
    disliked: List[str]
    primary_wx: str
    primary_gans: List[str]
    weights: Dict[str, float]
    decision_status: str               # heuristic / pending / ...
    confidence: float
    wangshuai_tag: str
    geju_name: str
    tiaohou_yongshen: List[str]
    notes: List[str] = field(default_factory=list)
    raw_summary: Dict = field(default_factory=dict)

    def weight_of(self, wx: str) -> float:
        return self.weights.get(wx, 0.0)

    def zodiac_num(self) -> int | None:
        """P139：从八字年柱取生肖数（子=1…亥=12，鼠=1…猪=12），供五格·梅花用。

        年柱已按立春分界（bazi_core 排盘），所以这里不再自己判立春。
        """
        if not self.bazi:
            return None
        from .nameeval import ZODIAC_BY_ZHI, ZODIAC_NUMBER
        first = self.bazi.split()[0] if self.bazi.split() else ""
        if len(first) < 2:
            return None
        z = ZODIAC_BY_ZHI.get(first[1])
        return ZODIAC_NUMBER.get(z) if z else None

    def to_dict(self):
        return {k: getattr(self, k) for k in
                ("bazi", "day_gan", "day_wx", "sex", "favored", "caution", "disliked",
                 "primary_wx", "primary_gans", "weights", "decision_status", "confidence",
                 "wangshuai_tag", "geju_name", "tiaohou_yongshen", "notes")}

    def summary_line(self):
        f = "、".join(self.favored) or "—"
        c = "、".join(self.caution + self.disliked) or "—"
        return (f"{self.bazi}｜日主{self.day_gan}{self.day_wx}｜{self.wangshuai_tag}·{self.geju_name}"
                f"｜喜：{f}｜慎：{c}｜置信 {self.confidence}（{self.decision_status}）")


# 权重：首用 1.0，次用 0.8/0.7，中立 0.15，慎用 -0.4，忌 -1.0
W_PRIMARY, W_SECOND, W_THIRD, W_NEUTRAL, W_CAUTION, W_AVOID = 1.0, 0.8, 0.7, 0.30, -0.4, -1.0


def analyze(birth: str = None, y=None, m=None, d=None, h=None, minute=0,
            sex: str = "female", lon: float = None, truesun: bool = True,
            chart: str = None, repo: str = DEFAULT_REPO) -> BaziProfile:
    analyze_birth = _load_core(repo)
    kw = dict(sex=sex)
    if chart:
        # 四柱直给：不排盘
        from bazi_core.engine import analyze as analyze_chart
        if len(chart.split()) != 4:
            raise ValueError("chart 需形如 '丙午 庚子 己巳 己巳'")
        out = analyze_chart(chart)          # 字符串四柱，input_kind=rule_case
    else:
        if lon is not None:
            kw["lon"] = lon
        if truesun:
            kw["truesun"] = True
        if birth:
            out = analyze_birth(birth=birth, **kw)
        else:
            out = analyze_birth(y=y, m=m, d=d, h=h, minute=minute, **kw)

    if not out.get("ok", True):
        raise RuntimeError("bazi_core 返回失败：%r" % out.get("error"))

    fin = out.get("final_xiyong") or {}
    favored = list(fin.get("favored") or [])
    secondary = [w for w in (fin.get("secondary") or []) if w not in favored]
    caution = [w for w in (fin.get("caution") or []) if w not in favored]
    disliked = [w for w in (fin.get("disliked") or []) if w not in favored]
    primary_wx = (fin.get("primary_wuxings") or [favored[0] if favored else ""])[0] if favored else ""
    if primary_wx and primary_wx in favored:
        favored = [primary_wx] + [w for w in favored if w != primary_wx]

    weights = {w: W_NEUTRAL for w in WX}
    for i, w in enumerate(favored):
        weights[w] = (W_PRIMARY, W_SECOND, W_THIRD)[i] if i < 3 else W_THIRD
    for w in caution:
        weights[w] = W_CAUTION
    for w in disliked:
        weights[w] = W_AVOID

    ws = out.get("wangshuai") or {}
    gj = out.get("geju") or {}
    th = out.get("tiaohou") or {}
    meta = out.get("paipan_meta") or {}
    arb = out.get("arbitration") or {}

    if not meta.get("八字") and out.get("input"):
        inp = out["input"]
        try:
            meta = dict(meta)
            meta["八字"] = " ".join(inp[k]["gan"] + inp[k]["zhi"] for k in ("year", "month", "day", "hour"))
        except Exception:
            pass

    notes = []
    if fin.get("decision_status") != "committed":
        notes.append("喜用为三维度交集启发式（decision_status=%s），严格路线仲裁未闭合；"
                     "起名按方向取舍，不作剂量承诺。" % fin.get("decision_status"))
    if fin.get("neutral"):
        notes.append("中性/待定：%s" % "、".join(fin["neutral"]))
    if caution:
        notes.append("扶抑反向意见（未验证）：%s，仅降权不禁用" % "、".join(caution))

    return BaziProfile(
        bazi=meta.get("八字", ""), day_gan=out.get("day_gan", ""), day_wx=out.get("day_wuxing", ""),
        sex=meta.get("性别", sex), favored=favored, caution=caution, disliked=disliked,
        primary_wx=primary_wx, primary_gans=list(fin.get("primary_gans") or []),
        weights=weights, decision_status=fin.get("decision_status", ""),
        confidence=float(out.get("confidence") or 0.0),
        wangshuai_tag=ws.get("tag", ""), geju_name=gj.get("main_ge_name", ""),
        tiaohou_yongshen=list((th.get("yongshen") or [])),
        notes=notes,
        raw_summary={
            "八字": meta.get("八字"), "公历": meta.get("公历"), "农历": meta.get("农历"),
            "旺衰": ws.get("tag"), "格局": gj.get("main_ge_name"), "格状态": gj.get("ge_status"),
            "调候用神": th.get("yongshen"), "旺衰喜用": out.get("xiyong_wangshuai", {}).get("favored"),
            "仲裁状态": arb.get("decision_status"), "仲裁原因": arb.get("reason_code"),
            "喜用明细": {"favored": favored, "secondary": secondary, "caution": caution, "disliked": disliked},
        })
