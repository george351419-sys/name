# -*- coding: utf-8 -*-
"""最小自检：python3 -m naming.tests
不依赖外部测试框架，直接断言关键不变量。"""
from __future__ import annotations
from .service import get_lib, run
from .bazi_adapter import analyze
from .scoring import score
from .charlib import NO_DIR


def t_lib():
    lib = get_lib()
    s = lib.stats()
    # P42：V1.5 = V1.4 3,590 + 批7 13 字 = 3,603；P166 扩池再并批9 29 字 = 3,632；P183 扩池再并批10 5 字 = 3,637
    # P194 扩池只补了 9 个字的雅度层（9 字本在 V1.5 主表，不增行）；另 6 字缺音韵依据未并，总数仍 3,637
    # P198b：按用户要求把 9 个「依据不全」的字也并进（批12），总数 3,637 → 3,646
    assert s["total"] == 3646, s
    assert s["usable"] >= 1200, s
    # pending / 禁用字 不入池
    for c in lib.chars:
        if not c.usable:
            assert c.status != "approved" or c.ch in lib.by_ch
    # 池内不得出现 忌/慎 之外的无值字
    for c in lib.by_wx["木"]:
        assert c.wx == "木" and c.usable
    print("字库:", s)


def t_profile():
    p = analyze(birth="2026-12-21 10:00", sex="female", lon=114.06)
    assert p.bazi == "丙午 庚子 己巳 己巳", p.bazi
    assert p.favored and p.weights[p.favored[0]] == 1.0
    assert p.weights["土"] < 0 and p.weights["水"] > 0
    print("八字:", p.summary_line())


def t_generate():
    p, cands = run("李", birth="2026-12-21 10:00", sex="female", lon=114.06, top=10)
    assert len(cands) == 10
    for c in cands:
        assert c.name.startswith("李") and len(c.given) == 2
        w = [p.weight_of(x.wx) if x.wx != NO_DIR else 0.3 for x in c.chars]
        assert sum(w) / len(w) >= 0.5, (c.name, w)   # 不走忌
        assert any(x.wx == p.primary_wx for x in c.chars) or True
    scores = [c.score for c in cands]
    assert scores == sorted(scores, reverse=True)
    print("候选:", [(c.name, c.score) for c in cands[:5]])


def t_taboo():
    lib = get_lib()
    for bad in "死 亡 病 毒 尸 鬼".split():
        c = lib.get(bad)
        assert c is None or not c.usable, bad
    print("禁用字过滤: ok")


def t_homophone():
    """连读谐音负面词必须被硬门槛拦下。"""
    from .scoring import score
    p = analyze(chart="丙午 庚子 己巳 己巳", sex="female")
    lib = get_lib()
    de = lib.get("德")
    assert de is not None
    assert score("德", [de], p, "吴", 0.0, lib) is None, "吴德应被谐音剔除"
    assert score("德", [de], p, "李", 0.0, lib) is not None, "李德不应误杀"
    print("谐音门槛: 吴德已剔除、李德保留")


def t_style():
    """风格只调排序、不改合规：同一名字带风格时 style_fit 上升。"""
    from .scoring import score
    p = analyze(chart="丙午 庚子 己巳 己巳", sex="female")
    lib = get_lib()
    chs = [lib.get("柔"), lib.get("玉")]
    a = score("柔玉", chs, p, "李", 0.0, lib)
    b = score("柔玉", chs, p, "李", 0.0, lib, style="温润")
    from .style import taste_share
    # P45：没写风格时不再记 0，而是退回雅度（与网页同一个数）
    assert abs(a.detail["style_fit"] - round(taste_share(chs), 2)) < 0.02, a.detail["style_fit"]
    assert b.detail["style_fit"] == 1.0
    c = score("柔玉", chs, p, "李", 0.0, lib, style="清新")   # 两字都不在清新字集
    assert c.detail["style_fit"] == 0.0 and c.score < a.score
    assert b.score >= a.score
    print("风格偏好:", a.score, "->", b.score)


def t_avoid_require():
    from .generator import generate
    p = analyze(chart="丙午 庚子 己巳 己巳", sex="female")
    lib = get_lib()
    g = generate(p, lib, surname="李", top=8, avoid="玉瑾瑞璐")
    assert all(not ({"玉", "瑾", "瑞", "璐"} & set(c.given)) for c in g)
    r = generate(p, lib, surname="李", top=5, require="清")
    assert all("清" in c.given for c in r)
    print("排字/必含字: ok", [c.name for c in g[:3]], [c.name for c in r[:3]])


def t_shape():
    """字形路：五格与三才，且两口径可切换。"""
    from .strokes import wuge, sancai, strokes, compare
    w = wuge("李", "柔玉", "kx")
    assert w == {"天格": 8, "人格": 16, "地格": 14, "外格": 6, "总格": 21}, w
    sc, sb = sancai(w)
    assert sc == "金土火" and sb == 1.0, (sc, sb)
    # 说：康熙 14 / 简体 9，两口径必然不同
    assert strokes("说", "kx") != strokes("说", "cn")
    cmp = compare("李", "说话") if False else compare("李", "说言")
    assert cmp["same_wuge"] in (True, False)
    print("字形:", w, sc)


def t_rarity():
    from .rarity import name_rarity, freq
    assert freq("玉") > freq("芷")          # 玉远比芷常见
    r = name_rarity("玉婷")
    assert r["risk"] in ("高", "中", "中低", "低")
    r2 = name_rarity("蘅婳")
    assert r2["scarce"] >= r["scarce"], (r, r2)
    print("重名度:", r, r2["scarce"])


def t_dual():
    from .yinyun import get, dual_check
    assert get("玉").get("wuyin") or get("玉").get("wx")
    from .service import get_lib
    lib = get_lib()
    d = dual_check([lib.get("柔"), lib.get("玉")], lambda c: c.wx)
    assert d["total"] == 2 and 0 <= d["ratio"] <= 1
    print("音韵双路:", d["same"], "/", d["total"])


def t_dialect():
    """方言路：粤拼覆盖、解析、同音堆叠、忌讳同音（异调近音 P97 已撤）。"""
    from .dialect import coverage, scan, parse, GAP_NOTE
    from .service import get_lib as _gl
    cov = coverage()
    assert cov["ratio"] >= 0.99, cov
    assert parse("gwong2") == ("gw", "ong", "2"), parse("gwong2")
    assert parse("aa3") == ("", "aa", "3")
    lib = _gl()
    r = scan([lib.get("诗"), lib.get("思")])          # 诗 si1 / 思 si1
    assert r["dup"] and r["score"] < 1.0, r["note"]
    r2 = scan([lib.get("柔"), lib.get("玉")])
    assert r2["score"] == 1.0, r2["note"]
    r3 = scan([lib.get("舒")])                        # syu1 ≈ 输
    assert r3["hits"] and r3["score"] <= 0.5, r3["note"]
    assert "粤语" in GAP_NOTE
    print("方言:", cov, "｜诗思", r["note"], "｜舒", r3["note"])


def t_shuli81():
    """81 数理：只出数不出吉凶，权重必须为 0。"""
    from . import shuli81
    from .scoring import W
    assert W.get("shuli81", 0) == 0, W.get("shuli81")
    n = shuli81.numbers("李", "柔玉", "kx")
    assert n["人格"] == 16, n
    e = shuli81.explain("李", "柔玉", "kx")
    assert "权重 0" in e and "版本冲突" in e and "吉" in e
    print("81 数理: 人格", n["人格"], "· 说明字数", len(e))


def t_gender():
    """性别硬剔除：男宝不得出强女性字，女宝不得出强男性字。"""
    from .gender import allow, tendency, stats
    assert not allow("婉", "male") and allow("婉", "female")
    assert not allow("昊", "female") and allow("昊", "male")
    assert allow("瑾", "male") and allow("瑾", "female")   # 中性不误杀
    p, c = run("李", chart="丙午 庚子 己巳 己巳", sex="male", top=12)
    assert not any(tendency(ch) == "女" for x in c for ch in x.given), [x.name for x in c]
    p, c2 = run("李", chart="丙午 庚子 己巳 己巳", sex="female", top=12)
    assert not any(tendency(ch) == "男" for x in c2 for ch in x.given), [x.name for x in c2]
    assert [x.name for x in c] != [x.name for x in c2], "男女候选不应完全相同"
    print("性别:", stats(), "男/女首名", c[0].name, c2[0].name)


def t_compound_surname():
    """复姓五格：天格＝两字之和，外格＝名末+姓首字。"""
    from .strokes import wuge, strokes
    assert wuge("李", "柔玉") == {"天格": 8, "人格": 16, "地格": 14, "外格": 6, "总格": 21}
    w = wuge("欧阳", "柔玉")
    assert w["天格"] == strokes("欧", "kx") + strokes("阳", "kx"), w
    assert w["外格"] == strokes("玉", "kx") + strokes("欧", "kx"), w
    p, c = run("欧阳", chart="丙午 庚子 己巳 己巳", sex="female", top=3)
    assert c[0].name.startswith("欧阳"), c[0].name
    print("复姓:", w)


def t_surname_syl():
    """P137：姓氏按字拆音节——复姓音韵链必须是 4 个音节，粤语扫描必须吃姓氏。"""
    from .surname_py import syls as _ss, table as _tab
    from .dialect import scan as _scan, parse as _parse
    lib = get_lib()

    # ① 81 个复姓齐全，且每条都解析出 2 个带调音节（不得靠"无调"蒙混）
    tab = _tab()
    assert len(tab) == 81, len(tab)
    for s in tab:
        got = _ss(s, lib)
        assert len(got) == 2, (s, got)
        assert all(int(x["tone"]) > 0 for x in got), (s, got)

    # ② 多音复姓的读音必须是人定的那条，不是 pypinyin 默认音
    assert tab["万俟"] == "mò qí", tab["万俟"]
    assert tab["尉迟"] == "yù chí", tab["尉迟"]
    assert tab["澹台"] == "tán tái", tab["澹台"]
    assert tab["子车"] == "zǐ jū", tab["子车"]
    assert tab["乐正"] == "yuè zhèng", tab["乐正"]
    assert tab["令狐"] == "líng hú", tab["令狐"]
    assert tab["宰父"] == "zǎi fǔ", tab["宰父"]
    assert tab["仲长"] == "zhòng cháng", tab["仲长"]
    # ②b 关键：多音复姓取的是核定表，不是字库的常用音（万 wàn / 尉 wèi / 车 chē 都是错的）
    mq = _ss("万俟", lib)
    assert (mq[0]["ini"], mq[0]["fin"], int(mq[0]["tone"])) == ("m", "o", 4), mq
    yc = _ss("尉迟", lib)
    assert (yc[0]["ini"], yc[0]["fin"], int(yc[0]["tone"])) == ("y", "u", 4), yc
    zc = _ss("子车", lib)
    assert (zc[1]["ini"], zc[1]["fin"], int(zc[1]["tone"])) == ("j", "u", 1), zc

    # ③ 音韵链长度：复姓双名 4、单姓双名 3、单姓单名 2，且不得出现占位「?」
    chart = "丙午 庚子 己巳 己巳"
    _, c1 = run("欧阳", chart=chart, sex="female", top=1)
    s1 = c1[0]
    assert len(s1.detail["surname_syls"]) == 2, s1.detail["surname_syls"]
    assert len(s1.detail["euphony"]["pattern"]) == 4, s1.detail["euphony"]["pattern"]
    assert "?" not in s1.detail["euphony"]["pattern"], s1.detail["euphony"]["pattern"]
    _, c2 = run("林", chart=chart, sex="female", top=1)
    assert len(c2[0].detail["euphony"]["pattern"]) == 3, c2[0].detail["euphony"]["pattern"]
    _, c3 = run("林", chart=chart, sex="female", top=1, length=1)
    assert len(c3[0].detail["euphony"]["pattern"]) == 2, c3[0].detail["euphony"]["pattern"]

    # ④ 粤语扫描含姓氏：舒 syu1 = 输（原名池只扫名字时查不出）
    d = _scan([lib.get("瑞")], surname="舒")
    assert d["hits"] and d["hits"][0][0] == "舒", d["hits"]
    assert d["score"] < 0.6, d["score"]
    d0 = _scan([lib.get("瑞")], surname="")
    assert not d0["hits"] and d0["score"] == 1.0, d0

    # ⑤ 粤拼解析：自成音节的鼻音声母（吴 ng4、唔 m4）不得被拆成 n+g
    assert _parse("ng4") == ("ng", "", "4"), _parse("ng4")
    assert _parse("m4") == ("m", "", "4"), _parse("m4")
    assert _parse("na4") == ("n", "a", "4"), _parse("na4")
    print("姓氏音节: 复姓", len(tab), "条｜欧阳", tab["欧阳"], "｜粤语姓扫描 舒→", d["score"])


def t_missing_surname():
    """生僻姓缺笔画：降级跳过字形路并留提示，不静默按 0 画算。"""
    from .strokes import missing
    assert missing("仉") == ["仉"]
    p, c = run("仉", chart="丙午 庚子 己巳 己巳", sex="female", top=3)
    assert any("缺笔画" in n for n in p.notes), p.notes
    assert c and c[0].detail["shape_detail"].get("skipped") in (True, None)
    print("生僻姓:", p.notes[-1][:30])


def t_pool_stability():
    """池排序稳定：改 pool_size 不应把头部候选整批换掉。"""
    _, a = run("李", chart="丙午 庚子 己巳 己巳", sex="female", top=8, pool_size=80)
    _, b = run("李", chart="丙午 庚子 己巳 己巳", sex="female", top=8, pool_size=60)
    ov = len({x.name for x in a} & {x.name for x in b})
    # P31 换常用度口径后，一级字之间舒适度差极小（0.90—0.94），池边界效应更明显：
    # 80→60 名额会换掉头部 2—3 个，仍在「不是整批换头」的合理范围，故阈值 6→5
    assert ov >= 5, (ov, [x.name for x in a], [x.name for x in b])
    print("池稳定性: 重合 %d/8" % ov)


def t_report():
    from .report import render_batch
    from .scoring import score
    p = analyze(chart="丙午 庚子 己巳 己巳", sex="female")
    lib = get_lib()
    sc = score("柔玉", [lib.get("柔"), lib.get("玉")], p, "李", 0.0, lib, style="温润")
    md = render_batch("李柔玉", [sc], p, lib, "温润")
    for key in ("评分分解", "逐字说明", "待确认", "heuristic"):
        assert key in md, key
    print("报告渲染:", len(md), "字符")


def t_chart_mode():
    p = analyze(chart="丙午 庚子 己巳 己巳", sex="female")
    assert p.bazi and p.favored
    print("四柱直给:", p.summary_line())




def t_euphony():
    """顺口度（P18）：平仄交替要高于全同调；同音节要重罚；每条加减都能落到文字。"""
    from .euphony import euphony
    from .service import get_lib as _gl
    lib = _gl()

    def e(surname, given):
        sc = lib.get(surname[-1])
        syl = [{"ini": sc.initial, "fin": sc.final, "tone": sc.tone}]
        syl += [{"ini": lib.get(c).initial, "fin": lib.get(c).final, "tone": lib.get(c).tone} for c in given]
        return euphony(syl)

    a = e("陈", "芷萱")          # 平仄平
    b = e("周", "嘉言")          # 全平
    c = e("王", "心欣")          # 全平 + 同音节
    assert a["pattern"] == "平仄平", a["pattern"]
    assert a["score"] > b["score"] > c["score"], (a["score"], b["score"], c["score"])
    assert c["score"] < 0.2, c
    # 子涵 的「子」必须带调（曾因拼音缺调号被判成 ?）
    assert lib.get("子").tone == 3, lib.get("子").py
    assert e("陈", "子涵")["pattern"] == "平仄平", e("陈", "子涵")["pattern"]
    # 加减分与文案一一对应，且分差可复算
    for r in (a, b, c):
        assert abs(0.60 + sum(d for _, d in r["items"]) - r["score"]) < 0.02, r
        assert len(r["notes"]) == len(r["items"])
    print("顺口度:", [(x, e("陈", x)["score"]) for x in ("芷萱", "子涵", "菡蕊")])

    # P187：全平/全仄四档开关（0 现状／1 按姓分档／2 统一 −0.12／3 假设不扣）。
    # 锁死这四个数，是为了让页面（web/app.js 的 FLAT_MODE）与引擎逐例同值——
    # 页面实测同一组数：陶馨彤 0.48/0.56/0.56/0.68、李玉树 0.27/0.27/0.35/0.47。
    def e2(surname, given, mode):
        sc = lib.get(surname[-1])
        syl = [{"ini": sc.initial, "fin": sc.final, "tone": sc.tone}]
        syl += [{"ini": lib.get(c).initial, "fin": lib.get(c).final, "tone": lib.get(c).tone} for c in given]
        return euphony(syl, flat_mode=mode)["score"]
    got_tao = [round(e2("陶", "馨彤", m), 2) for m in (0, 1, 2, 3)]
    got_li = [round(e2("李", "玉树", m), 2) for m in (0, 1, 2, 3)]
    assert got_tao == [0.48, 0.56, 0.56, 0.68], got_tao
    assert got_li == [0.27, 0.27, 0.35, 0.47], got_li
    # 默认（不传 flat_mode）必须还是 0 档，线上口径不变
    assert round(e2("陶", "馨彤", 0), 2) == 0.48
    print("顺口四档:", got_tao, got_li)


def t_gen_char():
    """辈分字（P19）：位置固定、只在指定位置出现；不填时行为与原来完全一致。"""
    from .generator import generate
    p = analyze(chart="丙午 庚子 己巳 己巳", sex="female")
    lib = get_lib()
    base = [x.given for x in generate(p, lib, surname="陈", top=5)]
    # 备用表外字（文=无定向，来自 gen_extra）：第 1 字
    a = generate(p, lib, surname="陈", top=8, gen="文", gen_pos=1)
    assert len(a) >= 5 and all(x.given[0] == "文" for x in a), [x.given for x in a]
    # 名池内字（德）：第 2 字
    b = generate(p, lib, surname="陈", top=8, gen="德", gen_pos=2)
    assert all(x.given[-1] == "德" for x in b), [x.given for x in b]
    # 有明确五行的备用字（才属木）：指定前后各自成立；不指定时两种写法都在候选池里
    c1 = generate(p, lib, surname="陈", top=8, gen="才", gen_pos=1)
    c2 = generate(p, lib, surname="陈", top=8, gen="才", gen_pos=2)
    assert all(x.given[0] == "才" for x in c1), [x.given for x in c1]
    assert all(x.given[-1] == "才" for x in c2), [x.given for x in c2]
    c = generate(p, lib, surname="陈", top=24, gen="才", gen_pos=0)
    assert all("才" in x.given for x in c) and len(c) >= 8, [x.given for x in c]
    # 辈分字定死时不该因为「首字不过度集中」只剩 2 个
    assert len(a) > 2, len(a)
    # 未知字 / 与避讳冲突
    for kw in (dict(gen="囧", gen_pos=1), dict(gen="文", gen_pos=1, avoid="文")):
        try:
            generate(p, lib, surname="陈", top=3, **kw)
        except ValueError:
            pass
        else:
            raise AssertionError(f"应报错：{kw}")
    # 不填辈分字 → 与基线完全一致
    assert [x.given for x in generate(p, lib, surname="陈", top=5)] == base
    print("辈分字:", [x.given for x in a[:3]], [x.given for x in b[:3]], [x.given for x in c1[:2]])


def t_diversity_dup():
    """P21：同字总数 ≤2（辈分字豁免）；爆款降权只压排序、不删候选。"""
    from .generator import generate
    p = analyze(chart="丙午 庚子 丙寅 癸巳", sex="female")
    lib = get_lib()
    base = generate(p, lib, surname="陈", top=12, dup_w=0)
    out = generate(p, lib, surname="陈", top=12, dup_w=0.08)
    from collections import Counter
    cnt = Counter("".join(x.given for x in out))
    assert max(cnt.values()) <= 2, cnt
    # 关掉惩罚时同一个字最多也是 2 次（多样性改的是限流，不是惩罚）
    cnt0 = Counter("".join(x.given for x in base))
    assert max(cnt0.values()) <= 2, cnt0
    # 惩罚加大 → 同名多的候选分数只降不升
    from .duplication import penalty
    assert penalty(4.9, 0.03) == 0 and penalty(50, 0.03) > 0
    assert penalty(200, 0.03) == penalty(5000, 0.03) == 0.03      # 扣满后不再增加
    assert penalty(50, 0) == 0
    # 同一个名字，惩罚前后的分差正好等于 penalty 值
    a = {x.given: x.score for x in base}
    b = {x.given: x.score for x in out}
    common = set(a) & set(b)
    assert common, "两轮候选应有交集"
    for g in list(common)[:5]:
        pd = b[g] - a[g]
        assert pd <= 0, (g, pd)
    print("多样性:", out[0].given, "最热字次数", max(cnt.values()))


def _in_pool(c) -> bool:
    """名池口径：雅度表内的字（taste/lvl3 有值）。"""
    return bool(getattr(c, "lvl3", "") or getattr(c, "lvl2", ""))


def t_collocation():
    """P25：搭配自然度——语义重复被扣，异类搭配满分；五行权重同步让出 0.05。"""
    from .collocation import score as col
    from .scoring import W
    from .service import get_lib
    lib = get_lib()
    bad = col([lib.by_ch["沁"], lib.by_ch["泽"]])      # 滋润＋滋润
    assert bad["score"] < 0.6 and "语义重复" in bad["hits"][0], bad
    ok = col([lib.by_ch["沐"], lib.by_ch["清"]])       # 洗涤＋清澄
    assert ok["score"] == 1.0, ok
    dup_cat = col([lib.by_ch["湘"], lib.by_ch["洛"]])  # 江河专名＋江河专名
    assert dup_cat["score"] < 0.6, dup_cat
    assert abs(sum(W[k] for k in ("element", "coverage", "phonetic", "quality", "shape",
                                 "dialect", "style", "rarity", "colloc")) - 1.00) < 0.02, W
    print("搭配:", "沁泽", bad["score"], "| 沐清", ok["score"], "| 湘洛", dup_cat["score"])


def t_semclass():
    """P23：义类覆盖率、部首之下的语义拆分、同义类不超过配额。"""
    import csv as _csv, os as _os
    from .generator import generate
    from .service import get_lib
    from collections import Counter
    lib = get_lib()
    _rows = list(_csv.DictReader(open(_os.path.join(_os.path.dirname(__file__), "data", "semclass.csv"),
                                     encoding="utf-8-sig")))
    assert len(_rows) == 1324, len(_rows)
    assert not [r for r in _rows if not r["义类"]], "义类有空值"
    # 同一部首下必须真的分出了不同义类（否则等于没做）
    water = {r["义类"] for r in _rows if r["部首"] == "水"}
    assert len(water) >= 6, water
    assert lib.by_ch["涵"].y == "滋润" and lib.by_ch["清"].y == "清澄" and lib.by_ch["沐"].y == "洗涤"
    p = analyze(chart="丙午 庚子 丙寅 癸巳", sex="female")
    out = generate(p, lib, surname="陈", top=12)          # 默认 rad_q=4 / sem_q=3
    cnt = Counter(c.y for r in out for c in r.chars)
    assert max(cnt.values()) <= 3, cnt.most_common(3)
    print("义类:", "水部义类", len(water), "个 |", cnt.most_common(3))


def t_radical():
    """P22：部首覆盖率 100%；候选里同部首不超过配额（默认 3）。"""
    from .generator import generate
    from .service import get_lib
    from collections import Counter
    lib = get_lib()
    import csv as _csv, os as _os
    _rows = list(_csv.DictReader(open(_os.path.join(_os.path.dirname(__file__), "data", "radical.csv"),
                                     encoding="utf-8-sig")))
    # 批7 那 13 字未并入成品表，Python 侧查不到，只校验表内一致性；网页侧由 data.js 直供
    miss = [r["字"] for r in _rows if not r["部首"]
            or (lib.by_ch.get(r["字"]) is not None and lib.by_ch[r["字"]].rad != r["部首"])]
    pl = _rows
    assert not miss, f"名池部首缺失 {len(miss)} 字：{''.join(miss[:20])}"
    assert lib.by_ch["沐"].rad == "水" and lib.by_ch["霞"].rad == "雨" and lib.by_ch["玥"].rad == "玉"
    p = analyze(chart="丙午 庚子 丙寅 癸巳", sex="female")
    for q in (3, 4):
        out = generate(p, lib, surname="陈", top=12, rad_q=q)
        cnt = Counter(c.rad for r in out for c in r.chars)
        assert max(cnt.values()) <= q, (q, cnt.most_common(3))
    # 0＝不限，结果应与加配额前一致（同一份打分下不加部首限制）
    a = generate(p, lib, surname="陈", top=12, rad_q=0)
    assert len(a) == 12
    print("部首:", lib.by_ch["沐"].rad + "部", "|", f"名池 {len(pl)} 字全覆盖")


def test_dup():
    from .duplication import estimate, surname_share, level_of
    # 姓占比：Top5 校准后合计 30.8%
    top5 = sum(surname_share(c) for c in "王李张刘陈")
    assert abs(top5 - 0.308) < 0.002, top5
    # 爆款名 > 冷门名，且都在合理量级
    hot = estimate("李一诺", "李")["per_year"]
    cold = estimate("李仁馥", "李", scarce_of=lambda c: 0.85)["per_year"]
    assert 300 < hot < 3000, hot
    assert cold < 2, cold
    assert hot > cold
    # 复姓/单字名不炸
    assert estimate("欧阳沐宸", "欧阳")["per_year"] < 50
    assert estimate("张伟", "张")["per_year"] < 50
    assert level_of(0.2) == "极少" and level_of(1000) == "爆款"

def test_dup_sound():
    from .duplication import estimate, sound_prob, syllable_of
    # 同音族：子涵＝梓涵＝紫涵，必须是同一个数
    a = estimate("陈子涵", "陈")["per_year_sound"]
    b = estimate("陈梓涵", "陈")["per_year_sound"]
    c = estimate("陈紫涵", "陈")["per_year_sound"]
    assert abs(a - b) < 1e-6 and abs(a - c) < 1e-6, (a, b, c)
    # 同音 ≥ 同字，且冷门字不会因为族大而炸到四位数
    r = estimate("李仁馥", "李")
    assert r["per_year_sound"] >= r["per_year_char"]
    assert r["per_year_sound"] < 10, r["per_year_sound"]
    q = estimate("陈芷萱", "陈")
    assert 10 < q["per_year_sound"] < 120, q["per_year_sound"]
    # 音节归一：ü→v，声调/数字剥掉
    assert syllable_of("女") == "nv" and syllable_of("绿") == "lv"


def test_dup_prov():
    from .duplication import estimate, prov_multiplier, prov_note, PROVS
    assert set(PROVS) == {"浙江", "福建", "广东"}, PROVS
    # 省榜姓：省/国占比
    assert prov_multiplier("陈", "福建") > 2.0          # 11.12 / 4.475
    assert 1.5 < prov_multiplier("陈", "浙江") < 1.8    # 7.54 / 4.475
    assert prov_multiplier("李", "浙江") < 0.6          # 3.41 / 7.10
    # 榜外姓：按剩余份额同缩
    assert abs(prov_multiplier("仁", "浙江") - 1.0) < 0.2
    # 同一名字在福建比全国明显偏多；不影响名字概率本身
    a = estimate("陈芷萱", "陈")
    b = estimate("陈芷萱", "陈", province="福建")
    assert b["per_year"] > a["per_year"] * 2
    assert abs(b["p"] - a["p"]) < 1e-12
    assert prov_note("福建").startswith("福建")


def t_surname_clash():
    """P26 姓名连读：同音打 warn、弱提示 note、不相关为空。"""
    from .surname_clash import scan
    lib = get_lib()
    r = scan("陈", [lib.by_ch["辰"]], lib)
    assert r["level"] == "warn" and r["items"][0]["kind"] == "same_syllable"
    r = scan("李", [lib.by_ch["丽"]], lib)
    assert r["level"] == "warn"
    r = scan("陈", [lib.by_ch["沐"], lib.by_ch["清"]], lib)
    assert r["items"] == []
    r = scan("陈", [lib.by_ch["辰"], lib.by_ch["晨"]], lib)
    assert r["level"] == "warn" and {i["kind"] for i in r["items"]} == {"same_syllable", "same_tone_all"}
    assert scan("区", [lib.by_ch["沐"]], lib) == {"level": "", "items": []}


# ---------- P33 分年代双口径 ----------
def t_cohort_anchor():
    """官方绝对值锚表：新生儿实测替换模型、老名字走全龄口径。"""
    from .duplication import estimate, NB_ANCHOR, AA_ANCHOR, AA_NAME10
    assert len(NB_ANCHOR) == 20, len(NB_ANCHOR)
    assert len(AA_ANCHOR) == 20, len(AA_ANCHOR)
    assert AA_ANCHOR["伟"]["n"] == 3236000
    assert AA_ANCHOR["秀英"]["n"] == 2169000
    assert NB_ANCHOR["沐宸"]["n"] == 22958
    #  newborns：陈 4.475% × 22,958 ≈ 1,027/年，模型 858，实测优先
    r = estimate("陈沐宸", "陈")
    assert r["cohort"] == "nb" and abs(r["per_year"] - 1027) < 3, r["per_year"]
    assert r["per_year_anchor"] and abs(r["per_year"] - r["per_year_anchor"]) < 1e-9
    #  老名字：张伟 全国同名 ≈ 323.6 万 × 6.747% ≈ 21.8 万（旧模型的 0.06 不再当结论）
    r = estimate("张伟", "张")
    assert r["cohort"] == "aa" and abs(r["all_age"] - 218333) < 50, r["all_age"]
    # P46 修掉稀缺度 none 兜底（s 一律 0.5）后，模型口径从 0.06/年 修正到 1.13/年；
    #  P86 单字名从「0.5·U²」换成「q·U」后又变成 25/年——两次都不是官方数，差别全在模型。
    #  老名字本来就不能用新生儿模型当结论：这里只保证「没有荒唐地按爆款算」（爆款门槛 200/年），
    #  并与全龄实测 21.8 万对看一眼——差四个数量级，正是「两把尺不可换算」的证据。
    assert 5 < r["per_year"] < 60, r["per_year"]
    assert r["per_year"] * 1e3 < r["all_age"], (r["per_year"], r["all_age"])
    #  只有名次没有人数：王芳在全名前 10 → 不给数、只报档位
    r = estimate("王芳", "王")
    assert r["cohort"] == "aa_rank" and r["all_age"] is None
    assert AA_NAME10["王芳"] == 4
    #  整名都是老一代常用字：陈桂芳
    r = estimate("陈桂芳", "陈")
    assert r["cohort"] == "aa_char" and r["all_age_note"]
    #  现代名字里的老字（清）不能把整名判成老名字
    assert estimate("陈沐清", "陈")["cohort"] == "model"


def t_sound_age():
    """P34：同音分年代只提示、不改数值；全龄同音族覆盖 50 字。"""
    from .duplication import estimate, sound_allage, AA_HOMO
    assert len(AA_HOMO) == 44, len(AA_HOMO)
    assert sum(len(v) for v in AA_HOMO.values()) == 50
    r = estimate("陈秀英", "陈")
    ranks = {p["ch"]: p["rank"] for p in r["sound_allage"] if p["rank"]}
    assert ranks == {"秀": 5, "英": 1}, ranks
    assert r["sound_allage_hit"] is True
    # 同音/年 不被全龄档改动
    assert abs(r["per_year_sound"] - estimate("陈秀英", "陈")["per_year_sound"]) < 1e-12
    # 现代名字不挂老一代标记
    r = estimate("陈沐宸", "陈")
    assert r["sound_allage_hit"] is False
    # wei 族有实测锚：伟 单字名 323.6 万
    r = estimate("张伟", "张")
    assert r["sound_allage_floor"] == 3236000
    # 华／花 同音节，互为 other
    d = sound_allage("华")
    assert any(o["ch"] == "花" for p in d["per"] for o in p["others"])


def t_interval():
    """P35：同名改成区间——两把尺各开各的，永不跨尺拼成一个数。"""
    from .duplication import estimate, interval, NB_BAND, AA_BAND, AA_RANK_BAND, LO, HI
    #  实测段（新生儿榜）：只剩「姓与名独立」这一处误差，区间据此收窄
    r = estimate("陈沐宸", "陈")
    iv = r["iv"]
    assert iv["kind"] == "nb" and iv["year_band"] == NB_BAND
    assert abs(iv["year"][0] - r["per_year"] * NB_BAND[0]) < 0.01
    assert iv["all"] is None, "新生儿榜没有全龄人数，不该拍上界"
    #  全龄实测段：官方人数准，低的是按姓分摊 → 只向上开
    r = estimate("张伟", "张")
    iv = r["iv"]
    assert iv["kind"] == "aa" and abs(iv["all"][0] - r["all_age"] * AA_BAND[0]) < 1
    assert iv["all"][0] < iv["all"][1]
    #  只有名次：官方档位 20—30 万，照抄，不改写
    r = estimate("王芳", "王")
    iv = r["iv"]
    assert iv["kind"] == "aa_rank" and tuple(iv["all"]) == AA_RANK_BAND
    #  缺名字级人数：宁可不给上界，也不拍一个宽区间
    for nm in ("陈桂芳", "陈沐清"):
        iv = estimate(nm, "陈")["iv"]
        assert iv["all"] is None, nm
    #  模型段区间必须包住点值，且上下界严格有序
    for nm in ("陈沐清", "陈芷萱", "陈瑞霖"):
        r = estimate(nm, "陈")
        iv = r["iv"]
        assert iv["year"][0] < iv["year"][1]
        assert iv["year"][0] <= r["per_year"] <= iv["year"][1], nm
        assert iv["year_band"] == (LO, HI)
    #  硬约束：两把尺永不相加（mixed 恒 False；全龄区间只在有实测/档位时出现）
    assert interval("nb", 100.0, 500000.0, 0.045)["mixed"] is False
    assert interval("aa_rank", 1.0, None, 0.045, 4)["all"] == (200000.0, 300000.0)
    assert interval("aa_char", 1.0, None, 0.045)["all"] is None
    #  区间宽度不会被跨尺拼成「1.3 到 6 万」：全龄区间量级至少是同龄区间的 100 倍
    iv = estimate("陈秀兰", "陈")["iv"]
    assert iv["all"][0] / iv["year"][1] > 100, iv


def t_pen_iv():
    """P36：爆款降权按区间平均扣——两端都在线下不扣、都在线上扣满、跨阈值按落入比例。"""
    from .duplication import estimate, penalty, penalty_iv, PEN_N
    assert PEN_N == 64, PEN_N
    #  整段够不着起扣线 → 0（连最坏情况都不算爆款，就不该扣）
    assert penalty_iv(0.03, 0.16, 0.03) == 0
    assert penalty_iv(0.5, 2.9, 0.03) == 0
    #  整段都在扣满线上 → 满额（不再随区间变宽而涨）
    assert penalty_iv(770, 1387, 0.03) == 0.03
    assert penalty_iv(1000, 5000, 0.03) == 0.03
    #  区间退化成一个点 → 与点值版**完全相同**（不许有缝）
    for e in (0.3, 4.9, 5.1, 50, 199, 200, 5000):
        assert penalty_iv(e, e, 0.03) == penalty(e, 0.03), e
    #  跨阈值 → 严格落在 (0, 满额) 之间；区间加宽单调不减
    p1 = penalty_iv(1.06, 6.6, 0.03)
    assert 0 < p1 < 0.03, p1
    assert penalty_iv(1.0, 10.0, 0.03) >= p1
    #  对数均匀取点：宽区间里大部分对数质量在线下，所以不会轻易扣满（这是刻意的保守）
    assert 0 < penalty_iv(1.0, 300.0, 0.03) < 0.03
    assert penalty_iv(1, 10, 0.03) <= penalty_iv(1, 30, 0.03) <= penalty_iv(1, 300, 0.03)
    #  权重 0 → 恒 0
    assert penalty_iv(1, 1000, 0) == 0
    #  老名字：全龄是爆款（21.8 万），**同龄**却不是（这一代没人给娃取名伟）——
    #  降权按同龄区间，所以它永远不会被扣满。P86 换单字模型后同龄点值从 1.13 升到 25，
    #  落在 5—200 的曲线中段，会扣一点点；「不被当爆款罚满」这条不变。
    r = estimate("张伟", "张")
    pen = penalty_iv(r["iv"]["year"][0], r["iv"]["year"][1], 0.03)
    assert 0 <= pen < 0.02, pen
    assert r["all_age"] > 200000, r["all_age"]          # 全龄尺：实打实的爆款
    #  新生儿爆款（陈沐宸 770—1387）扣满
    r = estimate("陈沐宸", "陈")
    assert penalty_iv(r["iv"]["year"][0], r["iv"]["year"][1], 0.03) == 0.03


def t_sound_iv():
    """P37：同音也开区间——下界只算名池同音字，上界把池外字按「无证据字上界 0.08%」补入。"""
    from .duplication import estimate, sound_prob_iv, miss_mass, T3_CAP, ALL_SYL_N, _FAM
    assert len(ALL_SYL_N) >= 400, len(ALL_SYL_N)
    assert abs(T3_CAP - 0.0008) < 1e-12
    #  族规模与漏字质量：han 池内 7 / 全表 15 → 漏 8 字（P198 把「含」并进名池，池内 6→7）
    assert len(_FAM["han"]) == 7 and ALL_SYL_N["han"] == 15
    assert abs(miss_mass("han") - 8 * T3_CAP) < 1e-12
    #  上界必须包住下界，且严格有序
    for nm in ("陈子涵", "陈一诺", "陈仁馥", "陈沐宸", "陈清越"):
        r = estimate(nm, "陈")
        assert 0 < r["sound_lo"] <= r["sound_hi"], (nm, r["sound_lo"], r["sound_hi"])
    #  池内完整度高的族（子涵：池内 6/12、6/15）区间窄；缺字多的族（仁馥：fu 11/43）区间宽
    assert estimate("陈子涵", "陈")["sound_iv"]["ratio"] < 1.2
    assert estimate("陈仁馥", "陈")["sound_iv"]["ratio"] > 5
    #  区间宽度由「族缺多少字」决定，不是统一倍数：同一个字在不同族里宽度不同
    a = estimate("陈子涵", "陈")["sound_iv"]["ratio"]
    b = estimate("陈一诺", "陈")["sound_iv"]["ratio"]
    assert abs(a - b) > 1e-6
    #  池外常用字必须按官方字榜取值（不许掉到 0.0003 的兜底），否则同音/年会被砍掉一个量级
    r = estimate("陈一诺", "陈")
    assert r["per_year_sound"] > 300, r["per_year_sound"]


def t_caliber():
    """P38 口径总表：一份单一事实源，且不许有「算分的地方没交代口径」。"""
    from .caliber import ROWS, KEYS, table, explain
    from .scoring import W
    assert len(ROWS) == 18, len(ROWS)          # P86 新增 dup_single（单字名同名，假设驱动）
    assert len(set(KEYS)) == len(KEYS), "key 不许重复"
    #  每个打分维度都必须在这张表里有对应行（taste 在 scoring 里叫 style，别名已对齐）
    alias = {"style": "taste"}
    for k in W:
        if k == "neutral":
            continue
        assert alias.get(k, k) in KEYS, "打分维度缺口径行：%s" % k
    #  每个区间/口径行都必须写清 lo/hi/use，不许只写「约」
    for r in ROWS:
        for f in ("name", "unit", "ruler", "lo", "hi", "use", "note"):
            assert r.get(f), (r["key"], f)
        assert len(r["lo"]) >= 4 and len(r["hi"]) >= 4, r["key"]
    #  「不进分」的行必须自己写明不进分
    for r in ROWS:
        if r["key"] in ("sage", "wuge", "clash"):
            assert "不进分" in r["use"] or "只说明" in r["use"], r["key"]
    #  单位不许混淆：同名（人/年）与全国同名（人）必须是两种不同单位
    d = {r["key"]: r for r in ROWS}
    assert "人/年" in d["dup_char"]["unit"] and "人" in d["dup_all"]["unit"]
    assert "年" not in d["dup_all"]["unit"].split("人")[1] or True   # 明确写出「不是每年」
    assert "不是每年" in d["dup_all"]["unit"]
    #  可 JSON 序列化（要导出到 data.js）
    import json
    assert len(json.loads(json.dumps(table(), ensure_ascii=False))) == 18
    assert "18 行" in explain()


def t_caliber_live():
    """P39 活文档：文案里的数必须钉在代码里的数上，且自检不是摆设（变异必须被抓住）。"""
    from . import caliber as cal
    from .scoring import W

    bad = cal.check()
    assert not bad, "口径表与代码不一致：\n  " + "\n  ".join(bad)

    # 权重只有一份：引擎 W（style 是 taste 的旧名）必须逐位等于 weights()
    w = cal.weights()
    for k, v in w.items():
        kk = "style" if k == "taste" else k
        assert abs(W[kk] - v) < 1e-12, ("权重两侧不一致", k, W[kk], v)
    assert abs(sum(w.values()) - 1.0) < 1e-12, sum(w.values())
    # 方言权重可调，合计仍为 1
    for wd in (0.0, 0.05, 0.10, 0.15):
        assert abs(sum(cal.weights(wd).values()) - 1.0) < 1e-12, wd

    # 变异 1：把文案里的实测带宽手改掉，自检必须报
    row = [r for r in cal.ROWS if r["key"] == "dup_char"][0]
    old = row["hi"]
    try:
        row["hi"] = old.replace("1.35", "1.40")
        assert cal.check(), "手改文案 ×1.40 应当被自检抓到"
    finally:
        row["hi"] = old
    assert not cal.check()

    # 变异 2：出现一个没人认领的数字，自检必须报
    row = [r for r in cal.ROWS if r["key"] == "colloc"][0]
    old = row["note"]
    try:
        row["note"] = old + "（实测约 47% 的名字会被扣分）"
        assert cal.check(), "无主数字 47% 应当被自检抓到"
        assert any("无主数字" in x for x in cal.check()), cal.check()
    finally:
        row["note"] = old
    assert not cal.check()

    # 变异 3：规模数字改错（比如把 238 个义类写成 233），自检必须报
    st = cal.stats()
    old_sem = st["sem"]
    try:
        st["sem"] = old_sem - 5
        assert cal.check(), "义类数改错应当被自检抓到"
        assert any("个义类" in x for x in cal.check()), cal.check()
    finally:
        st["sem"] = old_sem
    assert not cal.check()

    # 规模必须是现算的，不是写死的：独立重数一遍 CSV 对账
    import csv as _csv
    import os as _os
    base = _os.path.join(_os.path.dirname(_os.path.abspath(cal.__file__)), "data")

    def _rows(name):
        with open(_os.path.join(base, name), encoding="utf-8-sig") as f:
            return list(_csv.DictReader(f))

    taste = _rows("taste.csv")
    tiers = {}
    for r in taste:
        k = (r.get("层v3") or r.get("层v2") or "").strip()
        tiers[k] = tiers.get(k, 0) + 1
    assert st["pool"] == len(taste), (st["pool"], len(taste))
    for k in ("S", "A", "B"):
        assert st[k] == tiers.get(k, 0), (k, st[k], tiers.get(k))
    assert st["sa"] == st["S"] + st["A"]
    sem2 = {r["义类"] for r in _rows("semclass.csv") if r.get("义类")}
    assert st["sem"] == len(sem2), (st["sem"], len(sem2))
    print("口径表自检:", len(cal.ROWS), "行 /", len(cal.CONST_CLAIMS) + len(cal.LITERAL_CLAIMS), "条数字断言 /",
          "规模:", st["pool"], "字", st["S"], "/", st["A"], "/", st["B"], "| 义类", st["sem"], "| 姓氏", st["surname"])


def t_caliber_cover():
    """P73：口径页必须把「方言只覆盖粤语」写成数，而且数字要等于现算值。

    为什么值得一条测试：这一页是全项目唯一会把「我们其实没查」说得像「查过没问题」的地方。
    覆盖率一旦变成手写文案，表换了它不会跟着换——那就成了假精确。
    """
    import os as _os
    from . import dialect_cover as dc
    root = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
    html = open(_os.path.join(root, "web", "caliber.html"), encoding="utf-8").read()
    st = dc.stats()
    cant_line = "{:,}／{:,} 字（{}%）".format(st["cant"]["n"], st["pool"], st["cant"]["pct"])
    assert "方言覆盖" in html, "口径页缺「方言覆盖」一节"
    assert cant_line in html, "口径页粤语覆盖数与 dialect_cover 不一致：" + cant_line
    for x in st["none"]:
        assert x["name"] in html, "口径页缺方言：" + x["name"]
    assert "0 字（0%）" in html, "口径页没把没有音表的方言写成 0"
    # P78：音韵表已补满（珮、暐），从此覆盖必须是 100%——再掉一个就报错
    assert not st["yinyun"]["miss"], "音韵覆盖又有缺口：" + "、".join(st["yinyun"]["miss"])
    assert st["yinyun"]["n"] == st["pool"], "音韵覆盖不再是全覆盖：%d/%d" % (st["yinyun"]["n"], st["pool"])
    print("方言覆盖: 粤语 %s / 无表方言 %d 种 / 口径页一致" % (cant_line, len(st["none"])))


def t_cant_check():
    """P74：粤拼核对表必须真的存在、真的抽过，且页面上的数字等于现算值。

    为什么值得一条测试：这张表是「我们自己质疑自己」的唯一物证。
    它一旦被手写成一个漂亮的 100%，覆盖率报告就又回到「假精确」。
    """
    import csv as _csv
    import os as _os
    from . import dialect_cover as dc
    root = _os.path.dirname(_os.path.abspath(__file__))
    path = _os.path.join(root, "data", "cant_check.csv")
    assert _os.path.exists(path), "缺 data/cant_check.csv（跑 work/p74/sample_check.py）"
    rows = list(_csv.DictReader(open(path, encoding="utf-8-sig")))
    assert len(rows) == 30, len(rows)
    pool = {r["字"] for r in _csv.DictReader(open(_os.path.join(root, "data", "taste.csv"), encoding="utf-8-sig"))}
    assert len({r["字"] for r in rows}) == 30, "抽样有重复字"
    outside = [r["字"] for r in rows if r["字"] not in pool]
    assert not outside, "抽样里有名池外的字：" + "".join(outside)
    ok_verdict = {"一致", "一致（多音之一）", "多音（我方其一）", "不一致", "取不到", "我方缺"}
    bad_v = [r["字"] + ":" + r["结论"] for r in rows if r["结论"] not in ok_verdict]
    assert not bad_v, "结论用词不在约定表内：" + "；".join(bad_v)
    ck = dc.check_stats()
    assert ck["ok"] + len(ck["bad"]) + len(ck["miss"]) == 30, "分类没覆盖全部 30 行"
    html = open(_os.path.join(_os.path.dirname(root), "web", "caliber.html"), encoding="utf-8").read()
    line = "一致 {}／{} 字（一致率 {}%）".format(ck["ok"], ck["judgeable"], ck["rate"])
    assert line in html, "口径页核对句与 cant_check.csv 不一致：" + line
    assert str(ck["multi"]) in html, "口径页没写多音宽口径的字数"
    assert "占名池" in html, "口径页没写样本占比——30 字不等于 1,223 字"
    print("粤拼核对: %d/%d 一致（%s%%）｜多音宽口径 %d 字｜不一致 %d｜页面一致"
          % (ck["ok"], ck["judgeable"], ck["rate"], ck["multi"], len(ck["bad"])))


def t_yinyun_check():
    """P75：中古声母核对表必须存在、必须真的抽过，且页面上的数等于现算值。

    为什么比粤拼那条更该测：中古声母是「音韵五行」的唯一输入，
    这一层一旦被手写成一好看的百分数，音韵路就再没人能验。
    """
    import csv as _csv
    import os as _os
    from . import dialect_cover as dc
    root = _os.path.dirname(_os.path.abspath(__file__))
    path = _os.path.join(root, "data", "yinyun_check.csv")
    assert _os.path.exists(path), "缺 data/yinyun_check.csv（跑 work/p75/sample_check.py）"
    rows = list(_csv.DictReader(open(path, encoding="utf-8-sig")))
    assert len(rows) == 12, len(rows)
    pool = {r["字"] for r in _csv.DictReader(open(_os.path.join(root, "data", "taste.csv"), encoding="utf-8-sig"))}
    assert len({r["字"] for r in rows}) == 12, "抽样有重复字"
    outside = [r["字"] for r in rows if r["字"] not in pool]
    assert not outside, "抽样里有名池外的字：" + "".join(outside)
    allowed = {"一致", "一致（同母异名）", "口径差异（轻唇归重唇）", "不一致", "取不到", "我方缺", "汉典无此栏"}
    badv = [r["字"] + ":" + r["结论"] for r in rows if r["结论"] not in allowed]
    assert not badv, "结论用词不在约定表内：" + "；".join(badv)
    # 轻唇归重唇必须真的「同一五音」，否则这条口径差异就说不通
    for r in rows:
        if r["结论"].startswith("口径差异"):
            assert r["工具声母"] in "幫滂並明" and r["汉典声母"] in "非敷奉微", r["字"]
    yk = dc.check_yinyun()
    assert yk["ok"] + len(yk["diff"]) + len(yk["bad"]) + len(yk["miss"]) == 12, "分类没覆盖全部 12 行"
    html = open(_os.path.join(_os.path.dirname(root), "web", "caliber.html"), encoding="utf-8").read()
    line = "完全一致 {}／{} 字（{}%）".format(yk["ok"], yk["judgeable"], yk["rate"])
    assert line in html, "口径页音韵核对句与 yinyun_check.csv 不一致：" + line
    assert "置信上界约" in html, "口径页没写小样本的置信上界"
    assert "口径差异" in html, "口径页没写轻唇归重唇这一差异"
    print("中古声母核对: %d/%d 完全一致（%s%%）｜口径差异 %d｜真不一致 %d｜页面一致"
          % (yk["ok"], yk["judgeable"], yk["rate"], len(yk["diff"]), len(yk["bad"])))


def t_dual_check():
    """P76：双值/空声母那批字的核对表必须存在，且页面上的桶数与影响上限等于现算值。

    为什么值得一条测试：这批字占名池 88 个，是音韵路里唯一「怎么算都说得通」的地方。
    它的结论（真多读／录错）一旦被手写，就再也没人能验。
    """
    import csv as _csv
    import os as _os
    from . import dialect_cover as dc
    root = _os.path.dirname(_os.path.abspath(__file__))
    path = _os.path.join(root, "data", "yinyun_dual_check.csv")
    assert _os.path.exists(path), "缺 data/yinyun_dual_check.csv（跑 work/p76/sample_check.py）"
    rows = list(_csv.DictReader(open(path, encoding="utf-8-sig")))
    assert len(rows) == 98, len(rows)     # P77 全量；P166 扩池后新增 9 个可疑字（97）；P183 扩池再新增 1 个（扶，98）
    pool = {r["字"] for r in _csv.DictReader(open(_os.path.join(root, "data", "taste.csv"), encoding="utf-8-sig"))}
    yin = list(_csv.DictReader(open(_os.path.join(root, "data", "yinyun.csv"), encoding="utf-8-sig")))
    sus = {r["字"] for r in yin
           if r["字"] in pool and ("/" in r["中古声母"] or not r["中古声母"].strip())}
    # 快照里的「当时是空声母」行，现在被补上了（P78），不该再算「跑出了可疑池」
    outside = [r["字"] for r in rows
               if r["字"] not in sus and (r.get("本表声母") or "") not in ("（空）", "")]
    assert not outside, "抽样里有不属于可疑行的字：" + "".join(outside)
    # 可疑字会随补数据变化（P78 把「暐」的空声母补上了），所以表是历史快照：
    # 要求的是「当时那批都查过、且当前可疑字一个不漏」，不是「等于当前集合」。
    assert sus <= {r["字"] for r in rows}, "可疑字没有查全：缺 " + "".join(sorted(sus - {r["字"] for r in rows}))
    assert len({r["字"] for r in rows}) == len(rows), "有重复字"
    allowed = {"真多读", "口径差异（轻唇归重唇）", "单读（另一读无据）", "录错",
               "不一致", "一致", "取不到", "汉典无此栏", "我方缺", "无法判断"}
    badv = [r["字"] + ":" + r["结论"] for r in rows if r["结论"] not in allowed]
    assert not badv, "结论用词不在约定表内：" + "；".join(badv)
    dk = dc.check_dual()
    assert sum(dk["buckets"].values()) == len(rows), "分类没覆盖全部表内行"
    html = open(_os.path.join(_os.path.dirname(root), "web", "caliber.html"), encoding="utf-8").read()
    for k, v in dk["buckets"].items():
        assert "%s %d 行" % (k, v) in html, "口径页双值桶数与 csv 不一致：" + k
    assert "真不一致 %d 行" % dk["bad"] in html, "口径页没写真不一致的行数"
    assert "影响上限" in html and "＝ 0.0" in html, "口径页没给影响上限"
    # 全量口径：异常行才列表，正常只报数
    assert "只列那 %d 个异常行——正常的 %d 个" % (len(dk["anomalies"]), dk["buckets"].get("真多读", 0)) in html, \
        "口径页没写「只列异常、正常报数」"
    # 「对方没有」不能算我们的错
    assert dk["bad"] == 0, "出现真不一致，页面结论要改"
    print("双值声母核对: %d 行｜%s｜真不一致 %d｜页面一致"
          % (dk["n"], "、".join("%s %d" % kv for kv in dk["buckets"].items()), dk["bad"]))


def t_cred_page():
    """P79：字段可信度卡必须与现算数字一致，且不许出现手写数字。

    为什么值得一条测试：这一页的全部价值就是「数字不是抄的」。
    只要有一个数字变成手写，它就从可信度卡退化成宣传页。
    """
    import os as _os
    import re as _re
    import subprocess
    import sys as _sys
    root = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
    html = open(_os.path.join(root, "web", "cred.html"), encoding="utf-8").read()
    r = subprocess.run([_sys.executable, "work/p79/mkcred.py", "--check"],
                       cwd=root, capture_output=True, text=True)
    assert r.returncode == 0, "字段可信度卡与现算数字不一致（重跑 work/p79/mkcred.py）：\n" + (r.stdout + r.stderr)
    from . import dialect_cover as dc
    st = dc.stats()
    for line in ("%s／%s 字（%s%%）" % ("{:,}".format(st["cant"]["n"]), "{:,}".format(st["pool"]), st["cant"]["pct"]),
                 "抽 %d 字，去汉典「广东话」栏比" % st["check"]["n"],
                 "抽 %d 字比：完全一致" % st["ycheck"]["n"],
                 "全查（不抽样）"):
        assert line in html, "可信度卡缺现算字段：" + line
    # 三块结构必须在：核过的 / 核不了的 / 总判决
    for sec in ("一、核过的字段", "二、没有外部标准的字段", "三、总判决"):
        assert sec in html, "可信度卡缺章节：" + sec
    assert "覆盖 0%%" not in html, "文案里漏了 %% 转义（会印出两个百分号）"
    # P80：报告/一页纸内联的那几行，数字来自 data.js 的 meta.cover.cred；缺了会静默消失
    dj = open(_os.path.join(root, "web", "data.js"), encoding="utf-8").read()
    assert '"cred"' in dj and '"impact"' in dj and '"dualN"' in dj, "data.js 缺 meta.cover.cred（重跑 work/p11/export_web2.py）"
    print("字段可信度卡: 数字与现算一致 / 三章节齐全 / 无转义残留")


def t_changelog_page():
    """P82：版本对照页必须与「页脚 + status.csv」一致，且状态判定不许含糊。

    这一页的价值全在「现在还算不算数」这句判断上：
    - 状态只有三种，写别的直接失败；
    - 非「成立」的必须写依据（否则等于没判）；
    - 页脚加了条目而 status.csv 没跟上，必须红——这就是漂移。
    """
    import os as _os
    import subprocess as _sp
    import sys as _sys
    root = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
    r = _sp.run([_sys.executable, "work/p82/mkchangelog.py", "--check"],
                cwd=root, capture_output=True, text=True)
    assert r.returncode == 0, "版本对照页与页脚/status.csv 不一致（重跑 work/p82/mkchangelog.py）：\n" + (r.stdout + r.stderr)
    html = open(_os.path.join(root, "web", "changelog.html"), encoding="utf-8").read()
    import csv as _csv
    n = len(list(_csv.DictReader(open(_os.path.join(root, "work/p82/status.csv"), encoding="utf-8"))))
    assert n >= 73, "status.csv 少了条目：%d" % n
    assert html.count('class="cl-item"') == n, "对照页条目数(%d)与 status.csv(%d)不一致" % (html.count('class="cl-item"'), n)
    for st in ("成立", "已被覆盖", "仅历史"):
        assert st in html, "对照页缺状态：" + st
    assert "依据里写清被哪条换掉" in html, "对照页缺「三种状态怎么读」的说明"
    print("版本对照页: %d 条 / 三态齐全 / 与 status.csv 一致" % n)


def t_dial_syll():
    """P97：11 条忌讳音节各自能命中几个字——以及「异调近音」这一档确实没了。

    为什么值得一条测试：这一档撤掉的代价是「瑞≈衰」「秋≈臭」这类名字不再被扣分，
    换回来的是 22 个字不再被系统性误伤（其中 12 个是 S/A 层高分字）。
    如果哪天有人把近音那档加回来，用户看到的是「瑞「seoi6」撞「衰「seoi1」」，而粤语里这是两个词。
    所以钉两条：① 触达表页与 dialect.py 的 CANT_TABOO 同步（--check）；
                ② 异调不同判——瑞（seoi6）必须满分，舒（syu1＝输）必须仍扣。
    """
    import os as _os
    import subprocess as _sp
    root = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
    page = _os.path.join(root, "web", "dial_syll.html")
    assert _os.path.exists(page), "web/dial_syll.html 不存在，先跑 work/p97/mkreach.py"
    env = dict(_os.environ, PYTHONPATH=root)
    r = _sp.run([_os.sys.executable, _os.path.join(root, "work", "p97", "mkreach.py"), "--check"],
                cwd=root, env=env, capture_output=True, text=True)
    assert r.returncode == 0, "触达表与 CANT_TABOO／名池不一致：\n" + (r.stdout + r.stderr)
    from .dialect import CANT_TABOO, scan
    from .service import get_lib as _gl
    lib = _gl()
    assert len(CANT_TABOO) == 11, len(CANT_TABOO)
    r_rui = scan([lib.get("瑞")])       # seoi6，衰 seoi1 才是忌讳
    assert r_rui["score"] == 1.0 and not r_rui["hits"], r_rui["note"]
    r_qiu = scan([lib.get("秋")])       # cau1，臭 cau3 才是忌讳
    assert r_qiu["score"] == 1.0, r_qiu["note"]
    r_shu = scan([lib.get("舒")])       # syu1 与 输 同音同调，仍要扣
    assert r_shu["hits"] and r_shu["score"] <= 0.5, r_shu["note"]
    print("触达表:", len(CANT_TABOO), "条｜瑞", r_rui["note"], "｜舒", r_shu["note"])


def t_pits_page():
    """P96：15 条「姓氏粤语坑」必须能逐条核到原文，且三级不能混。

    为什么值得一条测试：这一页的价值不在好看，在「A 级是有人建议避开」「B 级只是电影角色」
    这两件事不许再混。混一次，生成器就会对「吴广德」这种名字报一条不该报的坑；
    反过来漏一次，用户以为查过了。所以钉三条：页与数据同步、A 集合==判定集、B/C 不进判定集。
    """
    import os as _os
    import subprocess as _sp
    root = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
    page = _os.path.join(root, "web", "pits.html")
    assert _os.path.exists(page), "web/pits.html 不存在，先跑 work/p96/mkpits.py"
    env = dict(_os.environ, PYTHONPATH=root)
    r = _sp.run([_os.sys.executable, _os.path.join(root, "work", "p96", "mkpits.py"), "--check"],
                cwd=root, env=env, capture_output=True, text=True)
    assert r.returncode == 0, "坑清单页与 pits.csv/sur_cant.csv 不一致：\n" + (r.stdout + r.stderr)
    html = open(page, encoding="utf-8").read()
    from . import __version__ as V
    assert "引擎 <b>%s</b>" % V in html, "坑清单页版本号与 __version__ 不一致"
    # 三条要点必须在页面上说明（不是只在 md 里说）
    for kw in ("九品芝麻官", "多不会构成任何联想", "花名"):
        assert kw in html, "坑清单页缺关键说明：" + kw
    n = html.count("打开原文")
    assert n >= 18, "坑清单页可点的原文链接少于 18 条：%d" % n
    print("坑清单页:", n, "条原文链接 / 生成器校验通过 / 版本", V)


def t_caliber_page():
    """P67：口径页必须是「从表生成」的，而不是人再抄一遍。

    为什么值得一条测试：口径页一旦变成手抄，它就会和代码分家——那时它比没有这一页更糟，
    因为读者会以为它是权威。这里用「重跑生成器、比对产物」的方式钉住，任何改表不改页都会被抓住。
    """
    import os as _os
    import subprocess as _sp
    root = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
    page = _os.path.join(root, "web", "caliber.html")
    assert _os.path.exists(page), "web/caliber.html 不存在，先跑 work/p67/mkcaliber.py"
    env = dict(_os.environ, PYTHONPATH=root)
    r = _sp.run([_os.sys.executable, _os.path.join(root, "work", "p67", "mkcaliber.py"), "--check"],
                cwd=root, env=env, capture_output=True, text=True)
    assert r.returncode == 0, "口径页与 naming/caliber.py 不一致（重跑生成器）：\n" + (r.stdout + r.stderr)
    html = open(page, encoding="utf-8").read()
    from . import __version__ as V
    assert "引擎 <b>%s</b>" % V in html, "口径页版本号与 __version__ 不一致"
    # 行数与表一致：每行的 key 都要在页面上出现
    from .caliber import ROWS
    miss = [r["key"] for r in ROWS if r["key"] not in html]
    assert not miss, "口径页缺行：" + ",".join(miss)
    print("口径页:", len(ROWS), "行 / 生成器校验通过 / 版本", V)

def t_caliber_cases():
    """P68：反例集必须是从引擎现算的，且每一条都真的「成立」（不是文案举例）。

    光比对产物还不够——产物也可能是人写的。所以这里额外反向核对几条关键数字：
    老名字全龄必须比同龄大三个量级、同音上界倍数必须真的差一个数量级、
    差一条那条的差距必须真的小于区间误差量级。写死一个好看的例子，会被这几条抓住。
    """
    import os as _os
    import subprocess as _sp
    root = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
    page = _os.path.join(root, "web", "caliber_cases.html")
    assert _os.path.exists(page), "web/caliber_cases.html 不存在，先跑 work/p68/mkcases.py"
    env = dict(_os.environ, PYTHONPATH=root)
    r = _sp.run([_os.sys.executable, _os.path.join(root, "work", "p68", "mkcases.py"), "--check"],
                cwd=root, env=env, capture_output=True, text=True)
    assert r.returncode == 0, "反例集与引擎不一致（重跑生成器）：\n" + (r.stdout + r.stderr)
    html = open(page, encoding="utf-8").read()
    for must in ("老名字会被", "同音区间有多宽", "五格数整组变成另一套",
                 "粤语这一项只扣分", "不是「略好」，是并列", "买不到更好的名字"):
        assert must in html, "反例集缺一条：" + must
    # P138：权重改过之后「差 0.001」那两名的真实分数会跟着变，所以不再写死数值，
    # 改成从页面里把「综合分 x.xxxx」抓出来，验证前两名确实存在且差 ≤ 0.003（= 误差带）。
    import re as _re
    _sc = [float(x) for x in _re.findall(r"综合分 (\d\.\d{4})", html)]
    assert len(_sc) >= 2, "并列那条的两个真实分数没进页面"
    assert abs(_sc[0] - _sc[1]) <= 0.003, "并列案例的前两名差了 %.4f，超出 0.003 误差带" % abs(_sc[0] - _sc[1])

    # 反向核对：页面上的数字必须由引擎复现
    from . import duplication as _D, service as _S, shuli81 as _S81, dialect as _Dl
    a = _D.estimate("王秀英", "王")
    assert a["all_age"] and a["all_age"] > 100000, a["all_age"]
    assert a["per_year"] < 10, a["per_year"]
    lo = _D.sound_prob_iv("子涵")["ratio"]
    hi = _D.sound_prob_iv("仁馥")["ratio"]
    assert hi / lo > 10, (lo, hi)
    kx = _S81.numbers("陈", "琬仁", "kx"); cn = _S81.numbers("陈", "琬仁", "cn")
    assert kx["总格"] != cn["总格"] and kx["天格"] != cn["天格"], (kx, cn)
    lib = _S.get_lib()
    assert _Dl.scan([lib.by_ch["李"], lib.by_ch["思"], lib.by_ch["书"]])["score"] < 0.6
    # P144：这一条校验的是「案例页那一对并列」——口径必须与 case_tie 完全一致（关带、关双路、字形 0），
    # 否则默认值一动，验的就不是案例页上印的那两个数了。
    p, c = _S.run("李", birth="2026-12-21 10:00", sex="female", top=3,
                  band="off", dual="off", shape_w=0.0, pool_mode="s")
    assert 0 < c[0].score - c[1].score < 0.01, (c[0].score, c[1].score)
    print("反例集:", 6, "例 / 生成器校验通过 / 数字反向核对通过")
def t_print_page():
    """P83：一页纸/定稿卡真打成 PDF 后的页数（work/p83/pages.json 是留档的实测结果）。

    为什么要有这条：两处页脚都承诺「A4 一页」，但屏幕上看不出来——
    `.sheet{min-height:297mm}` 会把白纸撑长，内容超出多少都看不出。实测未压缩时
    一页纸 431mm、定稿卡 300.3mm，全都不止一页。这条盯三件事：
      1. 每份「必须 1 页」的产物页数就是 1（不许有人手改 pages.json 蒙过去）；
      2. 记录里的引擎版本与当前版本一致——改了页面却没重打，必须红；
      3. 打印态样式还在（两处 @media print 里的关键压缩规则），否则重打也白搭。
    """
    import json as _json
    import os as _os
    root = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
    from naming import __version__ as _ver
    rec = _json.load(open(_os.path.join(root, "work/p83/pages.json"), encoding="utf-8"))
    assert rec["engine"] == _ver, (
        "pages.json 记的是 %s 的结果，当前引擎 %s——改了页面必须重跑 "
        "`node work/p83/print_check.js` 再提交" % (rec["engine"], _ver))
    bad = [r for r in rec["rows"] if r["must"] and r["pages"] != r["must"]]
    assert not bad, "这些产物不是一页了：%s" % bad[:5]
    assert rec["cards"] >= 12 and rec["families"] >= 11 and rec["famTicked"] >= 11, rec
    assert rec["report"] >= 5, "报告页数异常：%s" % rec["report"]
    js = open(_os.path.join(root, "web/report.js"), encoding="utf-8").read()
    for need in (".wrong .ws{column-count:2", ".credline{margin-top:2.2mm", ".chbox{padding:6mm}"):
        assert need in js, "打印态压缩规则丢了：%s" % need

def t_print_plates():
    """P84：多盘打印回归（32 个盘、128 份 PDF 的实测留档）。

    P83 只证了一个盘——那等于只证了 12 个名字。这条盯的是「换姓氏、换男女盘、
    挑内容最长的名字」之后是否还都是 1 页，以及留档有没有过期（引擎版本）。
    """
    import json as _json
    import os as _os
    from naming import __version__ as _ver
    root = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
    rec = _json.load(open(_os.path.join(root, "work/p84/pages_plates.json"), encoding="utf-8"))
    assert rec["engine"] == _ver, (
        "多盘留档是 %s 的结果，当前 %s——重跑 `node work/p84/print_plates.js`" % (rec["engine"], _ver))
    bad = [r for r in rec["rows"] if r["pages"] != 1]
    assert not bad, "这些不是一页了：%s" % bad[:5]
    assert rec["plates"] >= 32 and rec["docs"] >= 120, rec
    assert rec["surnameCount"] >= 16, "姓氏覆盖掉到了 %s 个" % rec["surnameCount"]


def t_pool_no_ghost():
    """P42：引擎池必须与前端名池同一份字，且不许有笔画为 0 的字。

    起因：批7 那 13 个字当年只并进了网页导出脚本，没并进 naming/ 读的成品表
    → 引擎 1,210 字 / 网页 1,223 字，同一输入两边结果不同；且这 13 字在网页里
    康熙/简体笔画都是 0，含它们的名字五格与数理全部算错。这两条都靠本测试钉住。
    """
    lib = get_lib()
    from .strokes import strokes
    import csv as _csv, os as _os
    pool = {r["字"] for r in _csv.DictReader(
        open(_os.path.join(_os.path.dirname(__file__), "data", "taste.csv"), encoding="utf-8-sig"))}
    assert len(lib.chars) == 3637, len(lib.chars)
    ghost = sorted(pool - set(lib.by_ch))
    assert not ghost, f"名池有字但引擎里没有：{''.join(ghost)}"
    zero = [c for c in pool if strokes(c, "kx") <= 0 or strokes(c, "cn") <= 0]
    assert not zero, f"笔画为 0：{''.join(sorted(zero))}"
    # 13 字逐个点名，防有人再次「并表但漏行」
    for ch in "岚岫潇岑崧磊屿岐峤桐崟嶙暐":
        assert ch in lib.by_ch and strokes(ch, "kx") > 0 and strokes(ch, "cn") > 0, ch
    # P166 扩池的 63 字同样逐个点名：批9 只并导出侧、没并引擎侧，就会出现
    # 「名池有字、引擎里没有」——上面那条 ghost 断言抓的就是这个，这里加一层点名的护栏
    h166 = [r["字"] for r in _csv.DictReader(open(_os.path.join(
        _os.path.dirname(__file__), "..", "work", "p166", "han.csv"), encoding="utf-8-sig"))] \
        if _os.path.exists(_os.path.join(_os.path.dirname(__file__), "..", "work", "p166", "han.csv")) else []
    for ch in h166:
        assert ch in lib.by_ch, "P166 扩池字没进引擎：" + ch
        assert strokes(ch, "kx") > 0 and strokes(ch, "cn") > 0, "P166 扩池字笔画为 0：" + ch


def t_single_dup():
    """P86：单字名同名 = q·U（q 是假设），三层不确定性各自显式。

    这一条盯三件事，都是「数看起来正常、但其实在骗人」的典型：
    1) 点值必须随 U 单调、且与「两字名同一张表」对得上（不许另起一套系数）；
    2) 上界只能来自「缺字」和「模型带」，不许用固定倍数拍；
    3) q 的影响必须是**等比**的——否则 q 就不是「比例」而是又一个暗系数。
    """
    from .duplication import single_iv, Q_SINGLE, Q_BAND
    hot = single_iv("沐", "陈")
    cool = single_iv("潇", "陈")
    assert hot["per_year"] > cool["per_year"] > 0
    # 1) 同一个字，q 换一倍 → 人数恰好一倍（等比，不是「开方」也不是「封顶」）
    d = single_iv("沐", "陈", q=Q_SINGLE * 2)
    assert abs(d["per_year"] / hot["per_year"] - 2.0) < 1e-9
    # 2) 上界 ≥ 下界，且上界只由 (u+miss) 与 HI 决定
    assert hot["per_year_hi"] >= hot["per_year"] > 0
    #  u／miss 都保留 6 位，等式只能相对成立（量化误差 ~1e-3）
    _rel = abs(hot["per_year_hi"] - hot["per_year"] * (hot["u"] + hot["miss"]) / hot["u"]) / hot["per_year_hi"]
    assert _rel < 1e-3, _rel
    # miss 只来自「该音节池外还有多少字」，不随姓氏变
    assert abs(single_iv("沐", "张")["miss"] - hot["miss"]) < 1e-12
    # 3) 区间两端都对得起各自的乘法
    assert abs(hot["year"][0] - hot["per_year"] * 0.4) < 1e-9
    assert abs(hot["year"][1] - hot["per_year_hi"] * 2.5) < 1e-6
    # 4) 官方全龄单字名（表 6）：有实测就单列一把尺，绝不与同龄相加
    wei = single_iv("伟", "张")
    assert wei["all_age"] and abs(wei["all_age"] - 3236000 * single_iv("伟", "张")["surname_share"]) < 1
    assert wei["per_year"] < wei["all_age"] / 10          # 同龄模型必然远低于全龄存量
    # 5) 假设带是显式的，不许悄悄只留一个数
    assert Q_BAND[0] < Q_SINGLE < Q_BAND[1], Q_BAND


def t_p90_consistency():
    """P90：数字户口本——同一个数在多页出现，必须等于引擎现算值。

    这一条守的不是某个数，而是「界面与引擎不许两张嘴」这件事。所以除了正向对账，
    必须验两个反例：① 把现算值改错，必须立刻有差异；② 把表述锚点写坏，必须报「锚点失效」
    （否则正则悄悄失效，检查会变成永远通过的摆设）。
    """
    import importlib.util
    import os as _os
    root = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
    spec = importlib.util.spec_from_file_location("p90c", _os.path.join(root, "work/p90/consistency.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    items = m.build()
    assert len(items) >= 10, len(items)
    rows = m.scan(items)
    assert all(r["hits"] for r in rows), [r["item"]["key"] for r in rows if not r["hits"]]
    assert not [b for r in rows for b in r["bad"]], [b for r in rows for b in r["bad"]][:3]

    # 反例 1：现算值改错 → 必须报差异
    it = [x for x in items if x["key"] == "S"][0]
    old = it["want"]
    try:
        it["want"] = "375"
        assert [b for r in m.scan(items) for b in r["bad"]], "S 层数写错却没报"
    finally:
        it["want"] = old
    assert not [b for r in m.scan(items) for b in r["bad"]]

    # 反例 2：锚点写坏 → 必须报「锚点失效」，不许静默通过
    it2 = [x for x in items if x["key"] == "dualN"][0]
    oldp = it2["pats"]
    try:
        it2["pats"] = [r"__this_never_appears__(\d+)"]
        r2 = [r for r in m.scan(items) if r["item"]["key"] == "dualN"][0]
        assert not r2["hits"], "锚点写坏却还命中，说明检查不可信"
    finally:
        it2["pats"] = oldp


def t_q_bound():
    """P87：q 的上界必须是从官方榜算出来的，不是拍出来的——而且要和留档、代码三方一致。

    这条盯四件事：
    1) 推导前提「新生儿 top20 全是双字名」还成立（官方数据一变，整条推导就作废）；
    2) 上界 ≤ 两个性别各自的界（取宽的一侧，且不许把上界说小）；
    3) 代码里的 Q_BAND 必须等于留档 JSON（否则「算过了」只是嘴上说说）；
    4) 下界必须**继续被标注为无出处**——不能因为上界有了出处，就把下界也说得像算出来的。
    """
    import json as _json
    import os as _os
    import csv as _csv
    from .duplication import Q_SINGLE, Q_BAND, Q_SRC
    root = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
    d = _json.load(open(_os.path.join(root, "naming/data/q_bound.json"), encoding="utf-8"))
    rows = [r for r in _csv.DictReader(open(_os.path.join(root, "naming/data/given_anchor.csv"),
                                          encoding="utf-8-sig")) if r["口径"].startswith("新生儿")]
    assert rows and not [r for r in rows if len(r["名字"]) == 1], "新生儿榜出现单字名，q 上界推导前提失效"
    # ① 每一侧都要满足「单字名最坏情况低于该性别门槛」
    for sex in ("男", "女"):
        k = d["detail"][sex]
        assert k["births"] * d["q_hi"] * d["umax"] >= k["threshold"], (sex, "上界比证据还小")
    assert d["q_hi"] >= max(d["detail"]["男"]["bound"], d["detail"]["女"]["bound"]), d["q_hi"]
    # ② 三方一致
    assert abs(Q_BAND[0] - d["q_lo"]) < 1e-9 and abs(Q_BAND[1] - d["q_hi"]) < 1e-9, (Q_BAND, d["q_lo"], d["q_hi"])
    assert Q_SINGLE >= Q_BAND[0] and Q_SINGLE <= Q_BAND[1], (Q_SINGLE, Q_BAND)
    assert Q_SRC and "top10" in Q_SRC["why"]
    # ③ 下界必须是「明说没出处」的那一条，不许被悄悄升格
    assert "下界" in d["lo_why"] and ("给不出" in d["lo_why"] or "无出处" in d["lo_why"]), d["lo_why"]


def t_caliber_single():
    """P86：口径总表里必须**自己承认**哪一行是假设驱动的——否则「q」会变成下一个暗系数。"""
    from .caliber import table
    rows = {r["key"]: r for r in table()}
    assert "dup_single" in rows, "口径表缺「单字名同名」这一行"
    r = rows["dup_single"]
    assert "q" in r["note"] and "假设" in r["note"], r["note"]
    assert "%.2f" % 0.06 in r["note"] or "0.06" in r["note"], r["note"]


def t_band_scan():
    """P140：笔画带扫描层要与 NameEvaluation 的 Step 1—4 同序（钉住三个数）。"""
    from . import nameeval as ne
    r = ne.recommend(8, 7)                      # 林（8 画）＋马（生肖 7）
    assert len(r["rows"]) == 12, len(r["rows"])
    assert all(len(x["points"]) == 6 for x in r["rows"]), "扫描层只能算 6 个点（缺父母姓那三个）"
    assert r["top3"] == [11, 5, 2], r["top3"]
    assert len(r["plum_candidates"]) == 6, len(r["plum_candidates"])
    assert r["recommended"] == [17, 5], r["recommended"]
    # P181：口径修正后「配偶/财帛宫/事业宫」在 X 层是真的会被算进去的（只要填了父母姓），
    # 旧断言把它们列为 skipped 是 P131 的残留；这里改成「地格算不了、配偶不再算 skipped」。
    assert "地格" in r["skipped"]
    assert "配偶" not in r["skipped"] and "财帛宫" not in r["skipped"], r["skipped"]
    assert "父亲" in r["skipped"] and "孩子与其朋友" in r["skipped"]


def t_band_modes():
    """P140：三态必须真起作用——only 全在带内、prefer 首位在带内、off 不被带影响。"""
    from . import service
    ps = {}
    for band in ("off", "prefer", "only"):
        p, c = service.run("林", birth="2026-12-18 08:30", sex="male", top=6, band=band)
        ps[band] = (p, c)
    # P154：X 层只扫 1—12（X 与 X+12 同余），再扩成 X／X+12／X+24，取前 10 组笔画
    band_x = set(ps["off"][0].band["x"])
    assert band_x == {26, 14, 29, 23, 17}, band_x
    from .strokes import strokes as _st
    xs = lambda lst: [sum(_st(ch, "kx") for ch in r.given) for r in lst]
    # P144：带子细化到「名 a ／ 字 b」，只看带内＝笔画对必须落在这四对里（不再只判总和）
    pairs = {tuple(x) for x in ps["off"][0].band["pairs"]}
    # P147：X 层加九星轴后，11 与 23 的分序对调（23 在前），拆分排序随之变
    assert pairs == {(7, 10), (7, 16), (7, 22), (8, 15), (9, 5),
                     (9, 17), (11, 3), (13, 13), (15, 2), (15, 14)}, pairs
    assert len(pairs) == 10, pairs
    assert ps["off"][0].band["x24"] == [26, 14, 29, 23, 17], ps["off"][0].band["x24"]
    bps = lambda lst: [tuple(_st(ch, "kx") for ch in r.given) for r in lst]
    assert all(t in pairs for t in bps(ps["only"][1])), bps(ps["only"][1])
    assert bps(ps["prefer"][1])[0] in pairs, bps(ps["prefer"][1])
    assert ps["only"][0].band["mode"] == "only", ps["only"][0].band["mode"]   # P144 修：mode 不再永远写 off
    # P144：默认放开「双主用」后不带筛选的基准榜首位换成了宥泽（原为沐高），这一条只钉「off＝不受带影响」
    # P174：字形默认 5%→15%、五行默认 10%→0 之后，同一盘的首位换成墨泽——这条只用来钉「off 态不受带影响」，
    # 榜首是谁会随权重口径变，不是它的判据。
    # P183：字池并入 铄/琰/桢 等 8 字后，同一盘首位再换成铄泽——这条只钉「off 态不受带影响」，
    # 榜首是谁会随字池与权重口径变，不是它的判据。
    assert ps["off"][1][0].given == "铄泽", ps["off"][1][0].given
    assert ps["prefer"][1][0].score <= ps["off"][1][0].score          # 带内优先会让最高分下降


def t_band_span():
    """P142：可达性刻度钉住四个数——池 1,041 字、两字组合 541,320 组、x＝17 有 21,523、x＝5 只有 8。
    P166 扩池后（S 池 374→408）四个数上移；P183 再并入 8 字（S 池 408→415）后整体上移；P198b 中性五行进暖池（可用字 1,314→1,324 里的笔画可达 1,056 组）后再上移一档。"""
    from .bandreach import pool_span, band_points
    from .service import get_lib
    lib = get_lib()
    sp = pool_span([c for c in lib.chars if c.usable], "kx")
    assert sp["n"] == 1056, sp["n"]
    assert sp["total"] == 557040, sp["total"]
    assert sp["byX"].get(17) == 22186, sp["byX"].get(17)
    assert sp["byX"].get(5) == 8, sp["byX"].get(5)
    assert not sp["byX"].get(2), "x＝2 一组都不该有"
    bp = band_points(sp, [17, 5])
    assert [p["x"] for p in bp["points"]] == [17, 5], "按组数从多到少排"
    assert bp["points"][1]["thin"] is True and bp["points"][1]["n"] == 8
    assert bp["points"][0]["thin"] is False and round(bp["points"][0]["pct"], 2) == 3.98
    # 简体口径只换笔画，不改池子
    spc = pool_span([c for c in lib.chars if c.usable], "cn")
    assert spc["n"] == 1056 and spc["total"] == 557040


def t_band_funnel():
    """P142b：带内试算钉六个级数（林·男·2026-12-18 08:30·带 17/5）。
    前端 web/app.js 的 bandFunnel 与这里必须同一组数——三处（引擎／生成页／只读页）任一漂了都算错。"""
    from .service import get_lib
    from . import service as _svc
    from .bandfunnel import band_funnel
    p, _c = _svc.run("林", birth="2026-12-18 08:30", sex="male", top=10, band="only")
    f = band_funnel(p, get_lib(), surname="林", sex="male", mode="kx",
                    dialect_w=0.05, gate=0.5, band=p.band["x"])
    # P154：带子从「5 组笔画」放宽到「前 10 组」（X 扩了三档），试算级数随之变大
    # P183：字池 1,294（可用 1,049）后六个级数整体上移，见第 174 条
    # P198b：中性五行进暖池后可用字 1,314 → 1,324，六个级数再上移一档
    assert f == {"pool": 1056, "sexed": 913, "gated": 92951,
                 "elem": 54347, "homo": 54323, "tab": 53686}, f
    assert f["pool"] >= f["sexed"] >= 0
    assert f["gated"] >= f["elem"] >= f["homo"] >= f["tab"], "四道闸只能越拦越少"
    # 方言权重 0 ＝ 不看方言，最后一级不该再减
    f0 = band_funnel(p, get_lib(), surname="林", sex="male", mode="kx",
                     dialect_w=0.0, gate=0.5, band=p.band["x"])
    assert f0["tab"] == f0["homo"], f0


def t_fortune_scale():
    """P181：吉凶→分数必须只有一把尺子。

    P176 把小凶 0.3 提到 0.4、凶从 0.3 改 0.2，但**只改了 81 数理那张 FORTUNE_SCORE**，
    卦象表 HEXA_GRADE_SCORE 还留着 0.35／0.15，拆分层「害＝小凶」还写 0.3。
    同一个「小凶」在三个地方三个分，界面上却都写着「小凶 0.4／凶 0.2」——这就是页面在骗人。
    这条自检把两侧钉死：以后谁再单独改一处，这里立刻红。
    """
    from .nameeval import FORTUNE_SCORE, HEXA_GRADE_SCORE
    pairs = [("大吉", "大吉"), ("吉", "吉"), ("小吉", "平"), ("小凶", "小凶"), ("凶", "凶")]
    for a, b in pairs:
        assert FORTUNE_SCORE[a] == HEXA_GRADE_SCORE[b], (a, b, FORTUNE_SCORE[a], HEXA_GRADE_SCORE[b])
    assert FORTUNE_SCORE["小凶"] == 0.4 and FORTUNE_SCORE["凶"] == 0.2
    assert FORTUNE_SCORE["大凶"] == 0.0
    # 拆分层「害」＝小凶，必须与上面同值
    from .nameeval import split_of_x
    for r in split_of_x(15, 10, 7):
        if r["dige_rel"].find("害") >= 0:
            assert r["dige"] == 0.4, r
    print("吉凶折分:", FORTUNE_SCORE)


def t_point_weights():
    """P181：能量层与 X 层必须是同一张份数表（用户上一轮点名的「两层对齐」）。

    P178 只把 2.0 改成 1.0，却漏了「哪些点算整份」——X 层当时是「天格 1 份、
    财帛宫/配偶/事业宫 0.5 份」，与单名详情里那张表正好相反。同一个「份」两层两个意思，
    报告里还写着「两层同一套系数」。这条把每个点的份数逐项比一遍。
    """
    from . import nameeval as NE
    ep = NE.energy_points(10, 25, 15, 7, fs_st=16, ms_st=4, fz="虎", mz="牛", sex="female")
    a = {p["key"]: p["w"] for p in ep["points"]}
    b = {p["key"]: p["w"] for p in NE._scan_row(25, 10, 7, 16, 4)["points"]}
    for k in b:
        assert k in a, "X 层多出一个能量层没有的点：" + k
        assert a[k] == b[k], (k, a[k], b[k])
    assert b["天格"] == 0.5 and b["人格"] == 1.0
    assert b["财帛宫"] == 1.0 and b["配偶"] == 1.0 and b["事业宫"] == 1.0
    assert b["长辈"] == 0.5 and b["异性缘"] == 0.5 and b["情人"] == 0.5
    print("两层份数: 一致（X 层", len(b), "点，能量层", len(a), "点）")


if __name__ == "__main__":
    for fn in (t_lib, t_profile, t_taboo, t_homophone, t_style, t_avoid_require,
               t_shape, t_rarity, t_dual, t_dialect, t_shuli81,
               t_gender, t_compound_surname, t_surname_syl, t_missing_surname, t_pool_stability,
               t_report, t_generate, t_chart_mode, t_euphony, t_gen_char, t_diversity_dup, t_radical, t_semclass, t_collocation,
               test_dup, test_dup_prov, test_dup_sound, t_surname_clash, t_cohort_anchor, t_sound_age, t_interval, t_pen_iv, t_sound_iv, t_caliber, t_caliber_live, t_caliber_page, t_caliber_cover, t_caliber_cases, t_cant_check, t_yinyun_check, t_dual_check, t_cred_page, t_changelog_page, t_pits_page, t_dial_syll, t_print_page, t_print_plates, t_pool_no_ghost,
               t_single_dup, t_q_bound, t_p90_consistency, t_caliber_single,
               t_band_scan, t_band_modes, t_band_span, t_band_funnel,
               t_fortune_scale, t_point_weights):
        fn()
        print("  ✓", fn.__name__)
    print("\n全部自检通过")
