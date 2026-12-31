# -*- coding: utf-8 -*-
"""候选生成层：按喜用分桶 → 组名 → 打分 → 去重排序。"""
from __future__ import annotations
from typing import Dict, List
from .charlib import CharLib, Char, NO_DIR
from .bazi_adapter import BaziProfile
from .scoring import score, Scored
from .gender import allow as _gender_allow


def _pool_for(wx: str, lib: CharLib, limit: int) -> List[Char]:
    return lib.pool(wx, limit)


def generate(p: BaziProfile, lib: CharLib, surname: str = "", length: int = 2,
             top: int = 20, pool_size: int = 140, allow_neutral: bool = True,
             min_element: float = 0.5, style: str | None = None,
             avoid: str = "", require: str = "",
             stroke_mode: str = "kx", use_shape: bool = True,
             pool_mode: str = "sa", gen: str = "", gen_pos: int = 0,
             dup_w: float = 0.03, dup_mode: str = "char",
             dup_prov: str | None = None, rad_q: int = 10, sem_q: int = 3,
             dual: str = "off", shape_w: float | None = None, dialect_w: float = 0.0,
             element_w: float | None = None,
             band: str = "off", band_x=None,
             wx_pos=None, band_pairs=None, exclude=None,
             di_filter: str = "") -> List[Scored]:
    """生成候选名。

    规则：
    - 名中至少 1 字取「首用五行」，其余字取次用/中立；P138 起**其余字也可以再取首用**；
    - 整体五行平均权重 ≥ min_element（默认 0.5，杜绝整体走忌）；
    - 禁用字、虚词、pending 已在字库层剔除。

    P138 dual：第二个字能不能也落在首用五行。三态——
      · "off"  旧行为，第二个字只能取次用/中立（默认，保证通用榜的覆盖恒满）；
      · "allow" 第二个字也可以取首用，但和次用/中立一起竞争（实测会被部首配额挤掉，
               所以基本只在放宽配额时才看得出差别）；
      · "only" 两个字都取首用——「双补水」专榜。此时部首配额自动关掉：
               整批字都带氵，按 rad_q=4 限部首等于只给 4 个名额。
    放开的两条理由：
    ① 命理上「双补水」是真实且常见的诉求（八字极缺一行的盘尤其如此），旧结构下永远生成不出来；
    ② 五行契合名义 38% 却只造成 0.0072 的分差，根因是结构上把取值压成两个点（0.93/0.95）。
       放开之后 1.00 这一档才存在，这个权重才不再是一句空话。
    """
    if not p.favored:
        raise ValueError("喜用为空，无法生成")
    primary = p.primary_wx or p.favored[0]
    others = [w for w in p.favored if w != primary]
    p_pool = _pool_for(primary, lib, pool_size)
    o_pool = []
    for w in others:
        o_pool += _pool_for(w, lib, pool_size)
    if allow_neutral:
        o_pool += lib.neutral_pool(pool_size)
    # P198：中性五行（原始权重正好 0.3、归一后为 0，例如这一盘的水）原来整批不进池。
    # 与前端 idealWarm 同步：进池，但五行分按 0 算，排序自然压在喜用字后面。
    for _w in ("木", "火", "土", "金", "水"):
        if abs(p.weight_of(_w) - 0.3) < 1e-9 and _w not in p.favored:
            o_pool += _pool_for(_w, lib, pool_size)
    if dual == "allow":
        o_pool += p_pool      # P138：第二个字也允许取首用池（双补水／双补土…）
    if dual == "only":
        o_pool = list(p_pool)  # P138：双主用专榜——第二个字只能同取首用五行
    # P144 按位定向：用户直接指定「第 1 字 / 第 2 字」各要哪些五行，覆盖自动分桶。
    # 定向的字照样过名感层、性别、避讳；定向到慎用/忌用五行不拦截，交给五行硬门槛说话。
    if wx_pos:
        def _dir(wxs):
            out = []
            for w in (wxs or []):
                out += _pool_for(w, lib, pool_size)
            return out
        if wx_pos.get(1):
            p_pool = _dir(wx_pos[1])
        if wx_pos.get(2):
            o_pool = _dir(wx_pos[2])
    # 名池分层：默认只从 S 精挑（400 字）里组名，A/B 需显式放开（治"能当字不能当名"）
    from .nameable import pick_pool
    _allow = pick_pool(pool_mode)
    if pool_mode != "all":
        p_pool = [c for c in p_pool if c.ch in _allow]
        o_pool = [c for c in o_pool if c.ch in _allow or c.ch in set(require or "")]
    # 性别硬剔除：强异性字不进池（李纪莹不给男宝、李昊轩不给女宝）
    sex = getattr(p, "sex", "") or ""
    if sex:
        p_pool = [c for c in p_pool if _gender_allow(c.ch, sex)]
        o_pool = [c for c in o_pool if _gender_allow(c.ch, sex)]
    # 必含字：允许它越过喜用分桶直接进池，最终仍受五行硬门槛约束
    req = []
    for ch in (require or ""):
        c = lib.get(ch)
        if c is None or not c.usable:
            raise ValueError(f"必含字「{ch}」不在可用字库（可能被禁用或不在宜名字表）")
        req.append(c)
    if req:
        have = {c.ch for c in p_pool} | {c.ch for c in o_pool}
        for c in req:
            if c.ch not in have:
                o_pool.append(c)
    # 家长自定排除字（如避讳长辈名）
    av = set(avoid or "")
    if av:
        p_pool = [c for c in p_pool if c.ch not in av]
        o_pool = [c for c in o_pool if c.ch not in av]
    # 去重（按字）
    seen, o2 = set(), []
    for c in o_pool:
        if c.ch not in seen:
            seen.add(c.ch); o2.append(c)
    o_pool = o2

    # 性能：先把「整体五行权重」硬门槛在池层算掉，避免为必然淘汰的组合付完整打分成本
    from .scoring import _char_weight
    _chars = {x.ch: x for x in p_pool + o_pool}
    wmap = {k: _char_weight(v, p) for k, v in _chars.items()}

    def _gate(a, b=None):
        if b is None:
            return wmap.get(a.ch, 0) >= min_element
        return (wmap.get(a.ch, 0) + wmap.get(b.ch, 0)) / 2 >= min_element

    # 家族辈分字（P19）：位置固定，只在指定位置出现；五行门槛只算自由字
    g = None
    if gen:
        from . import genchar
        g = genchar.get(gen, lib)
        if g is None:
            raise ValueError(f"辈分字「{gen}」不在字库（名池 1,223 字 + 辈分备用 23 字），"
                             f"请换用常见辈分字，或把它补进备用手表")
        if gen in av:
            raise ValueError(f"辈分字「{gen}」同时出现在避讳字里，请先取消避讳")
        w = p.weight_of(g.wx) if g.wx != NO_DIR else 0.15
        if w < 0:
            p.notes.append(f"辈分字「{gen}」属{g.wx}·慎用，按家长指定保留；"
                           f"整体五行契合会因此下降，需要靠自由字拉回")
        elif g.wx == NO_DIR:
            p.notes.append(f"辈分字「{gen}」为无定向（中立），按 0.15 计，不占也不减喜用额度")

    out: List[Scored] = []
    if length == 1:
        for a in p_pool:
            if not _gate(a):
                continue
            r = score(a.ch, [a], p, surname, min_element, lib, style=style,
                                     stroke_mode=stroke_mode, use_shape=use_shape,
                          dup_w=dup_w, dup_prov=dup_prov, dup_mode=dup_mode, shape_w=shape_w, dialect_w=dialect_w, element_w=element_w,
                          drop_cov=bool(wx_pos))
            if r: out.append(r)
    elif g:
        # 只有 1×N 种组合：位置定死，自由字从整池里挑（含喜用与中立）
        free, seen2 = [], set()
        for c in p_pool + o_pool:
            if c.ch == g.ch or c.ch in seen2:
                continue
            seen2.add(c.ch); free.append(c)
        gw = wmap.get(g.ch, _char_weight(g, p))
        want_pos = gen_pos if gen_pos in (1, 2) else 0
        for c in free:
            if wmap.get(c.ch, 0) < min_element:
                continue                      # 自由字必须自己过门槛
            pairs = [(g, c)] if want_pos == 1 else ([(c, g)] if want_pos == 2 else [(g, c), (c, g)])
            for x, y in pairs:
                r = score(x.ch + y.ch, [x, y], p, surname, -9.0, lib, style=style,
                          stroke_mode=stroke_mode, use_shape=use_shape,
                          dup_w=dup_w, dup_prov=dup_prov, dup_mode=dup_mode, shape_w=shape_w, dialect_w=dialect_w, element_w=element_w,
                          drop_cov=bool(wx_pos))
                if r:
                    out.append(r)
    else:
        for a in p_pool:
            for b in o_pool:
                if a.ch == b.ch:
                    continue
                if a.tier == "T3" and b.tier not in ("T1", "T2"):
                    continue          # 至少一个字要落在优质档
                if not _gate(a, b):
                    continue          # 必然过不了五行硬门槛，直接跳过
                r = score(a.ch + b.ch, [a, b], p, surname, min_element, lib, style=style,
                                 stroke_mode=stroke_mode, use_shape=use_shape,
                          dup_w=dup_w, dup_prov=dup_prov, dup_mode=dup_mode, shape_w=shape_w, dialect_w=dialect_w, element_w=element_w,
                          drop_cov=bool(wx_pos))
                if r: out.append(r)
                r2 = score(b.ch + a.ch, [b, a], p, surname, min_element, lib, style=style,
                                  stroke_mode=stroke_mode, use_shape=use_shape,
                          dup_w=dup_w, dup_prov=dup_prov, dup_mode=dup_mode, shape_w=shape_w, dialect_w=dialect_w, element_w=element_w,
                          drop_cov=bool(wx_pos))
                if r2: out.append(r2)
    if len(req) == 2:                      # 双必含字：直接补齐这一对（两种顺序）
        for x, y in ((req[0], req[1]), (req[1], req[0])):
            r = score(x.ch + y.ch, [x, y], p, surname, min_element, lib, style=style,
                                 stroke_mode=stroke_mode, use_shape=use_shape,
                          dup_w=dup_w, dup_prov=dup_prov, dup_mode=dup_mode, shape_w=shape_w, dialect_w=dialect_w, element_w=element_w,
                          drop_cov=bool(wx_pos))
            if r:
                out.append(r)
    # P46 爆款软惩罚已挪进 scoring.score()（dup_w 参数），这里只补一份 detail 方便报告引用
    if dup_w:
        from .duplication import penalty_for
        for r in out:
            if "dup_pen" not in r.detail:
                r.detail["dup_pen"] = penalty_for(r.given, surname, dup_prov, dup_mode, dup_w)

    # 同名去重 + 排序
    best: Dict[str, Scored] = {}
    for r in out:
        if r.given not in best or r.score > best[r.given].score:
            best[r.given] = r
    vals = list(best.values())
    # P154「换一批」：把上一批已经给过的名字排掉；排掉后不够 top 就不排（宁可重复也不给空名单）
    if exclude:
        _left = [r for r in vals if r.given not in exclude]
        if len(_left) >= min(top, 3):
            vals = _left
    if require:
        vals = [r for r in vals if all(ch in r.given for ch in require)]
        if not vals:
            raise ValueError(f"没有同时包含「{require}」的合规候选，请放宽条件或换用字")
    if dual == "only":
        rad_q = 0            # 整批同部首（都是氵），限部首等于限名额，必须关掉
    # P140 笔画带：x = 名+字 总笔画是否落在推荐带（NameEvaluation 前半段扫出来的数）。
    #   off    不干预（默认，带为空时也走这条）；
    #   prefer 带内的名字排在前面，带内/带外各自按原分排 —— 不改分数，只改先后；
    #   only   只保留带内（硬过滤）；带内一个都不过门槛时退回 prefer 并在 notes 里说明。
    _bx_need = band in ("prefer", "only") and (band_x or band_pairs)
    def _bx(r):
        from .strokes import strokes as _st
        return sum(_st(c.ch, stroke_mode) for c in r.chars)
    def _bp(r):
        from .strokes import strokes as _st
        if len(r.chars) < 2:
            return None
        return (_st(r.chars[0].ch, stroke_mode), _st(r.chars[1].ch, stroke_mode))
    def _in(r):
        # P144：有「名／字分别笔画」的带就按对判，否则退回按 X（总笔画）判
        if band_pairs:
            return _bp(r) in band_pairs
        return _bx(r) in band_x
    if _bx_need and band == "only":
        kept = [r for r in vals if _in(r)]
        if len(kept) >= min(top, 3):
            vals = kept
        else:
            p.notes.append(
                ("字形筛选（只看带内）剩下的名字不够 " + str(top) + " 个，已自动退回「带内优先」；推荐带是 "
                 + '、'.join(f'{a}+{b}' for a, b in band_pairs))
                if band_pairs else
                ("笔画带内剩下的名字不够，已退回「带内优先」；推荐带是 "
                 + '、'.join(str(x) for x in sorted(band_x))))
            band = "prefer"
    if _bx_need and band == "prefer":
        ranked = sorted(vals, key=lambda x: (0 if _in(x) else 1, -x.score, x.given))
    else:
        ranked = sorted(vals, key=lambda x: (-x.score, x.given))
    # P21 多样性：同一个字在所有候选里最多出现 2 次（不分首末）。
    # 旧口径「首字/末字各 2 次」会让 沐 出现 4 次：沐涵/沐泽/溪沐/湘沐。
    # P160/P161：地格硬筛，两档（di_filter）：
    #   "bad"     —— 只拦「大凶」；
    #   "badwarn" —— 大凶＋小凶一起拦。
    # 在**挑选时**跳过，不是降权：被跳过的候选不占配额（同字 ≤2、同部首、同义类），
    # 名额自动让给后面地格不凶的名字。
    _di_mode = di_filter if di_filter in ("bad", "badwarn") else ""
    _di_bad = (lambda r: False)
    if _di_mode:
        from . import nameeval as _nem
        from .strokes import strokes as _stf
        _stop = ("大凶",) if _di_mode == "bad" else ("大凶", "小凶")

        def _di_bad(r):        # type: ignore[misc]
            try:
                # r.chars 就是「名＋字」两字（不含姓），与 nameeval.score 的 g_st 口径一致：
                #   di_fortune(name_strokes=名+字, second_char_strokes=末字) —— 别再往前减一个姓。
                _ns = sum(_stf(c.ch, stroke_mode) for c in r.chars)
                return _nem.di_fortune(_ns, _stf(r.chars[-1].ch, stroke_mode)) in _stop
            except Exception:
                return False       # 算不出来就不拦（宁可放进来，不可因为一个缺笔画把整批清空）

    def _pick(skip_di: bool):
        picked, used, used_rad, used_sem = [], {}, {}, {}
        for r in ranked:
            if skip_di and _di_bad(r):
                continue
            cnt, rads, sems = {}, {}, {}
            for c in r.chars:
                if g is not None and c.ch == g.ch:
                    continue                      # 辈分字定死，不受限流
                cnt[c.ch] = cnt.get(c.ch, 0) + 1
                key = c.rad or ("_" + c.ch)       # 部首缺失时按单字独立，不并桶
                rads[key] = rads.get(key, 0) + 1
                sems[c.y or ("_" + c.ch)] = sems.get(c.y or ("_" + c.ch), 0) + 1
            if any(used.get(ch, 0) + n > 2 for ch, n in cnt.items()):
                continue
            if rad_q and any(used_rad.get(k, 0) + n > rad_q for k, n in rads.items()):
                continue
            if sem_q and any(used_sem.get(k, 0) + n > sem_q for k, n in sems.items()):
                continue
            for ch, n in cnt.items():
                used[ch] = used.get(ch, 0) + n
            if rad_q:
                for k, n in rads.items():
                    used_rad[k] = used_rad.get(k, 0) + n
            if sem_q:
                for k, n in sems.items():
                    used_sem[k] = used_sem.get(k, 0) + n
            picked.append(r)
            if len(picked) >= top:
                break
        return picked

    if _di_mode and length == 2:
        # 「不筛会怎样」必须用同一条配额序列再跑一遍才算得准——只有这样「原本第 2 名被拦了」
        # 才是真的第 2 名，而不是"在我的名单里排第几"。
        _base = _pick(False)
        _bad_on = [(i + 1, r) for i, r in enumerate(_base) if _di_bad(r)]
        picked = _pick(True)
        info = {"on": True, "mode": _di_mode, "blocked": len(_bad_on), "want": top, "refilled": len(picked),
                "short": max(0, top - len(picked)),
                "sample": [{"name": r.given, "rank": i, "score": r.score} for i, r in _bad_on[:3]]}
        p.di_filter = info
        if _bad_on:
            p.notes.append("地格硬筛（%s）：不筛的话这 %d 个里会有 %d 个地格不吉（%s），已拦掉、名额让给后面地格不凶的名字"
                           % ("只拦大凶" if _di_mode == "bad" else "大凶＋小凶", len(_base), len(_bad_on),
                              "、".join("第%d名%s" % (i, r.given) for i, r in _bad_on[:3])))
        return picked
    if _di_mode:
        # 单字名的地格在这套算法里不成立（五格·梅花要求「名＋字」两字），不拦，但要说清楚没拦
        picked = _pick(False)
        p.di_filter = {"on": False, "why": "单字名没有地格（五格·梅花要求名＋字），这条筛不生效",
                       "blocked": 0, "want": top, "refilled": len(picked), "short": 0, "sample": []}
        p.notes.append("地格硬筛对单字名不生效：这套算法的地格要把名拆成一个名一个字才算得出来")
        return picked
    return _pick(False)


def generate_grouped(p: BaziProfile, lib: CharLib, surname: str = "", length: int = 2,
                     per_group: int = 4, pool_size: int = 140, allow_neutral: bool = True,
                     min_element: float = 0.5, style: str | None = None,
                     avoid: str = "", require: str = "",
                     stroke_mode: str = "kx", use_shape: bool = True,
                     shape_w: float | None = None, dialect_w: float = 0.0, element_w: float | None = None,
                     band: str = "off", band_x=None,
                     wx_pos=None):
    """按「五行组合」分组输出，保证木+金、木+火、木+中立 等组合都能看到候选。"""
    from itertools import combinations_with_replacement
    primary = p.primary_wx or p.favored[0]
    buckets = {w: lib.pool(w, pool_size) for w in p.favored}
    if allow_neutral:
        buckets["○"] = lib.neutral_pool(pool_size)
    for _w in ("木", "火", "土", "金", "水"):          # P198：中性五行也进分组，五行分按 0 算
        if abs(p.weight_of(_w) - 0.3) < 1e-9 and _w not in p.favored:
            buckets[_w] = lib.pool(_w, pool_size)
    av = set(avoid or "")
    if av:
        for k in list(buckets):
            buckets[k] = [c for c in buckets[k] if c.ch not in av]
    groups = {}
    for a, b in combinations_with_replacement(list(buckets), 2):
        # P163：取消「首用必须落在名里」这条结构约束。原来 `if primary not in (a, b): continue`
        # 把「次用＋次用」「次用＋中立」整类组合排除在外，剩下的高价组合只能是
        # 「首用＋某一次用」——这正是用户看到的「总是第一喜用＋第三喜用」。
        # 现在所有组合都进，首用在不在名里交给 coverage 那一项去说（命中 0.6、再命中其余喜用 0.4）。
        key = a + b
        cand = []
        for x in buckets[a]:
            for y in buckets[b]:
                if x.ch == y.ch:
                    continue
                r = score(x.ch + y.ch, [x, y], p, surname, min_element, lib, style=style,
                                 stroke_mode=stroke_mode, use_shape=use_shape,
                          dup_w=dup_w, dup_prov=dup_prov, dup_mode=dup_mode, shape_w=shape_w, dialect_w=dialect_w, element_w=element_w,
                          drop_cov=bool(wx_pos))
                if r:
                    cand.append(r)
                if a != b:
                    r2 = score(y.ch + x.ch, [y, x], p, surname, min_element, lib, style=style,
                                     stroke_mode=stroke_mode, use_shape=use_shape,
                          dup_w=dup_w, dup_prov=dup_prov, dup_mode=dup_mode, shape_w=shape_w, dialect_w=dialect_w, element_w=element_w,
                          drop_cov=bool(wx_pos))
                    if r2:
                        cand.append(r2)
        best, out = {}, []
        for r in cand:
            if require and not all(ch in r.given for ch in require):
                continue
            if r.given not in best:
                best[r.given] = r
        seen_f, seen_l = {}, {}
        # P140：分组榜也吃笔画带（only 已由 generate 的同一套口径在外部处理，这里只做组内前置）
        def _gkey(z):
            hit = 0
            if band == "prefer" and band_x:
                from .strokes import strokes as _st
                hit = 0 if sum(_st(c.ch, stroke_mode) for c in z.chars) in band_x else 1
            return (hit, -z.score)
        for r in sorted(best.values(), key=_gkey):
            f, l = r.given[0], r.given[-1]
            if seen_f.get(f, 0) >= 1 or seen_l.get(l, 0) >= 1:
                continue
            seen_f[f] = seen_f.get(f, 0) + 1
            seen_l[l] = seen_l.get(l, 0) + 1
            out.append(r)
            if len(out) >= per_group:
                break
        if out:
            groups[key] = out
    return groups
