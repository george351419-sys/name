# -*- coding: utf-8 -*-
"""对外服务层：一次调用拿到 八字档案 + 候选名。"""
from __future__ import annotations
import csv, os
from . import bazi_adapter
from .charlib import CharLib
from .generator import generate

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_PKG = os.path.dirname(os.path.abspath(__file__))
# V1.5（3,603 字）= V1.4 + 批7 补标 13 字（P42 并表）；旧表留作兜底
_CANDIDATES = [os.path.join(ROOT, "字义路成品表_V1.5_3603字.csv"),
               os.path.join(ROOT, "字义路成品表_V1.4_3590字.csv"),
               os.path.join(ROOT, "字义路成品表_V1.2_3590字.csv"),
               os.path.join(_PKG, "data", "字义路成品表_V1.2_3590字.csv")]
CSV_PATH = os.environ.get("ZYW_TABLE") or next((p for p in _CANDIDATES if os.path.exists(p)), _CANDIDATES[0])
_lib = None


def get_lib() -> CharLib:
    global _lib
    if _lib is None:
        _lib = CharLib(CSV_PATH)
    return _lib


def run(surname: str, birth: str = None, sex: str = "female", lon: float = None,
        truesun: bool = True, length: int = 2, top: int = 20, chart: str = None,
        pool_size: int = 80, allow_neutral: bool = True,
        style: str | None = None, avoid: str = "", require: str = "",
        gen: str = "", gen_pos: int = 0,
        dup_w: float = 0.03, dup_mode: str = "char", dup_prov: str | None = None,
        rad_q: int = 10, sem_q: int = 3,
        stroke_mode: str = "kx", use_shape: bool = True, pool_mode: str = "sa",
        dual: str = "allow", shape_w: float | None = None, dialect_w: float = 0.0,
        element_w: float | None = None, band: str = "auto",
        shape_gate: bool = True, wx_pos=None, fs: str = "", ms: str = "", exclude=None,
        di_filter: str = "", fz: str = "", mz: str = ""):
    p = bazi_adapter.analyze(birth=birth, sex=sex, lon=lon, truesun=truesun, chart=chart)
    # P175：父母姓＋父母生肖 → 能量里的 6 个关系点（长辈/异性缘/情人/配偶/财帛宫/事业宫）。
    # 挂在 profile 上给 scoring 用；缺一项就不进分母（不是按 0 算）。
    if fs or ms:
        from .strokes import strokes as _stk
        from .nameeval import ZODIAC_BY_ZHI as _zbz
        _norm = lambda z: (_zbz.get((z or "").strip()[:1]) or (z or "").strip()) or None
        p.parent = {"fs_st": sum(_stk(c, stroke_mode) for c in (fs or "")) if fs else 0,
                    "ms_st": sum(_stk(c, stroke_mode) for c in (ms or "")) if ms else 0,
                    "fz": _norm(fz), "mz": _norm(mz)}
    lib = get_lib()
    # 姓氏笔画缺失（生僻姓/异体姓）：字形路降级并明示，不静默按 0 画算
    if use_shape:
        from .strokes import missing as _miss
        _m = _miss(*surname)
        if _m:
            p.notes.append(f"姓氏「{''.join(_m)}」缺笔画数据（字库 3,590 字未收），字形路已跳过，"
                           f"不影响五行与音韵结论")
            use_shape = False
    # P140 笔画带：先算推荐带（总是算，报告要能解释），再按 band 决定要不要干预排序/过滤
    band_x, band_pairs = None, None
    from . import nameeval as _ne
    from .strokes import strokes as _st
    if surname:
        _s_st = sum(_st(c, stroke_mode) for c in surname)
        _zn = p.zodiac_num()
        if _s_st > 0 and _zn:
            # P144：两层扫描——X（名+字）1—24 全扫定总笔画，再把每个 X 拆成「名 a ／ 字 b」
            # P147：父母姓（可选）→ 6 个关系点按 0.5 份加进 X 层
            _fs_st = sum(_st(c, stroke_mode) for c in (fs or "")) if fs else 0
            _ms_st = sum(_st(c, stroke_mode) for c in (ms or "")) if ms else 0
            # P154：1—12 初筛 → 前三扩 X／X+12／X+24 → 重算梅花＋81 → 前 10 组笔画再去组字
            _r3 = _ne.recommend3(_s_st, _zn, 3, _ne.DEFAULT_N_PAIRS,
                                 _fs_st or None, _ms_st or None)
            band_pairs = set(_r3["pairs"])
            _rec = _ne.recommend(_s_st, _zn)
            band_x = set(_r3["xs"])
            p.band = {"x": _r3["xs"], "top3": _r3["xs12"], "x24": _r3["xs"],
                      "pairs": _r3["pairs"], "n_pairs": len(_r3["pairs"]),
                      "expanded": [{k: v for k, v in e.items() if k != "plum_hex"}
                                   for e in _r3["expanded"]],
                      "split_detail": [dict(d) for d in _r3["detail"]],
                      "skipped": _rec["skipped"], "scan_keys": _rec["scan_keys"],
                      "fs": _fs_st or None, "ms": _ms_st or None,
                      "surname_strokes": _s_st, "zodiac": _zn,
                      "plum": [{"x": c["x"], "score": c["score"], "hex": c["hex"]}
                               for c in _rec["plum_candidates"]]}
        else:
            p.notes.append("笔画带要姓氏笔画与生肖才算得出，本次缺一项，按「不干预」处理")
            band = "off"
    # band="auto"：由「字形筛选」开关决定——开＝只看带内（不够会自动退回优先），关＝不干预
    if band == "auto":
        band = "only" if (shape_gate and band_pairs) else "off"
    if band not in ("prefer", "only"):
        band = "off"
    if getattr(p, "band", None):
        p.band["mode"] = band          # 带子仍然算、仍然写进报告；「off」只是不干预
        p.band["pairs"] = sorted([list(x) for x in band_pairs])
    cands = generate(p, lib, surname=surname, length=length, top=top,
                     pool_size=pool_size, allow_neutral=allow_neutral,
                     style=style, avoid=avoid, require=require,
                     gen=gen, gen_pos=gen_pos,
                     dup_w=dup_w, dup_mode=dup_mode, dup_prov=dup_prov, rad_q=rad_q, sem_q=sem_q,
                     stroke_mode=stroke_mode, use_shape=use_shape, pool_mode=pool_mode,
                     dual=dual, shape_w=shape_w, dialect_w=dialect_w, element_w=element_w,
                     band=band, band_x=band_x,
                     wx_pos=wx_pos, band_pairs=band_pairs, exclude=exclude, di_filter=di_filter)
    # P142：顺手把「池子有多宽」算出来——带里每个 x 有多少组、哪个 x 一组都没有
    try:
        from .bandreach import pool_span, band_points
        _span = pool_span([c for c in lib.chars if c.usable], stroke_mode)   # 与页面同一份池子（1,007 字）
        p.band["span"] = band_points(_span, _rec["recommended"])
    except Exception as _e:      # 数不出来就不显示，别因为一行提示把整次生成搞挂
        p.notes.append(f"笔画带可达性没算出来（{_e}），界面不显示这行")
    _stat_set = band_x or (set(p.band["x"]) if getattr(p, "band", None) else None)
    if _stat_set:
        # P140：最终名单里各有几个落在带内（报告要能用一话说清「这一版是被带筛过的」）
        dist = {}
        for r in cands:
            k = sum(_st(c.ch, stroke_mode) for c in r.chars)
            dist[k] = dist.get(k, 0) + 1
        p.band["hitPicked"] = sum(1 for r in cands
                                  if sum(_st(c.ch, stroke_mode) for c in r.chars) in _stat_set)
        p.band["dist"] = dict(sorted(dist.items()))

    return p, cands
