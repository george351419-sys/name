# -*- coding: utf-8 -*-
"""重名风险估算（P15）。

定位：**量级提示**，不是精确预测，也不参与起名打分。

模型（三项，全部参数显式）

1. 姓占比 S(surname)
   - Top20：公开的 2020 年各姓人口占比，按公安部《二〇二〇年全国姓名报告》
     「王李张刘陈 合计 30.8%」口径线性校准（scale≈0.9878）。
   - 21—100：公安部百家姓位次 + 报告「百家姓约占 85% 户籍人口」两个锚点做幂律拟合
     S(r)=S20·(20/r)^b，解得 b≈0.915。回代校验：韩 0.70%、蒋 0.50%、常 0.21%，
     与公开估值同量级。
   - 复姓：保守给定（欧阳 0.08%）；其余姓氏 0.03%（下界）。

2. 用字位次占比 U(ch)
   - 命中《二〇二〇年全国姓名报告》表5 的 50 个热门字：U=0.02·rank^(-0.6)
     （rank1 梓 2.0% → rank50 萱 0.19%）。
   - 其余字：按字库自带的稀缺度 s 估 U=0.00111·exp(-3.0s)。
     （P31 把稀缺度从「语料字频连续值」换成「通用表分级落点」后，池内平均稀缺度
     由 0.51 降到 0.35；基准常数按池内 Σexp(-3s) 等值反解为 0.0026→0.00111，
     保证同一批名字的同名量级不因换口径而整体位移。）

3. 名字概率 P(name) = U1·U2·boost，boost = min(1 + 10000·min(U1,U2), 45)
   - 独立相乘会严重低估「爆款组合」：2020 女名第 1「一诺」按独立算只有 380 人/年，
     实际量级约 1 万人/年（约 40 倍）。
   - boost 只在两个用字都热时才明显起作用；冷门字的 min(U) 很小，boost≈1，
     不会被抬高（冷门名如「仁馥」约 0.2 人/年）。
   - 单字名用 P = 0.5·U²·boost（近似）。

同名期望（每年）：E = N · S(姓) · P(名)，N 默认 900 万（2023 年 902 万、2024 年 954 万）。
区间：E×[0.4, 2.5]（参数不确定性，不是统计置信区间）。

**不能信的地方**
- 老名字：U 用 2020 年新生儿热度，「张伟」「王芳」这类 1970—90 年代的名字会被低估。
  → P33 起用「双口径」兜住：官方 2021 报告给了**全龄**（全国户籍人口）最长见的
  10 个单字名与 10 个双字名及绝对人数（伟 323.6 万、秀英 216.9 万…），
  这批名字直接给「全国同名总人数」，不再用新生儿热度去猜。
- 同音不同字没算：模型只算同字，同音通常 2—4 倍。
- 地域集中没建模：某姓在某地更密时，本地同名人会更多。
- 单字名用近似（×0.5 并视为两字同名），仅供量级参考。
"""
from __future__ import annotations
import csv, json, math, os

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")

BIRTHS_DEFAULT = 9_000_000
HOT_TOP = 0.02
HOT_ALPHA = 0.60
OTHER_BASE = 0.00111   # P31 重标定：稀缺度换成《通用表》分级后整体变小，基准按池内均值等价回填（0.0026→0.00111）
OTHER_DECAY = 3.0
BOOST_K = 10000.0
BOOST_CAP = 45.0
SINGLE_K = 0.5          # 【已废】P86：旧近似 P=0.5·U²，没有任何校准来源，仅供旧结果对照，不再参与计算
Q_SINGLE = 0.06         # P86：单字名占全部名字的**假设**比例（点值；上下界见 Q_BAND）
# P87：上界不再靠常识——从「2021 年新生儿女/男 top10 共 20 个名字全是双字名」反推：
#   q < 该性别第 10 名门槛 / (出生数 × 最热字用字占比)，男 9.10%、女 10.55%，取更宽的一侧 → 0.11。
#   下界官方给不出（单字名若都用冷字就永不登榜），只能保留常识 0.03 并标「无出处」。
#   推导脚本 work/p87/q_bound.py，产物 data/q_bound.json（自检会盯两者一致）。
def _load_q_bound():
    p = os.path.join(DATA, "q_bound.json")
    if not os.path.exists(p):
        return (0.03, 0.15), None
    with open(p, encoding="utf-8") as f:
        d = json.load(f)
    return (float(d["q_lo"]), float(d["q_hi"])), d


Q_BAND, Q_SRC = _load_q_bound()
FALLBACK_SURNAME = 0.0003
LO, HI = 0.4, 2.5
# P35 区间口径（两把尺各自开区间，**永不跨尺拼接**）：
#   同龄尺（人/年）：模型段用 LO—HI 的倍率带；实测段（新生儿榜）只剩「姓占比独立性」这一处误差 → NB_BAND
#   全龄尺（全国同名人）：官方人数本身是准的，偏低的是「按姓分摊」这一步 → 只向上开 AA_BAND
NB_BAND = (0.75, 1.35)
AA_BAND = (1.0, 1.35)

LEVELS = [(0.5, "极少"), (3, "少见"), (15, "正常"), (50, "偏多"), (200, "多"), (1e9, "爆款")]


def _load():
    sur, hot = {}, {}
    with open(os.path.join(DATA, "surname_share.csv"), encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            sur[r["姓"]] = float(r["占比"])
    # P32：字榜改为双年（2021 主 + 2020 折 +10），列名带「有效名次」
    with open(os.path.join(DATA, "given_hot.csv"), encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            hot[r["字"]] = int(r["有效名次"] if r.get("有效名次") else r["位次"])
    return sur, hot


def _load_tier2():
    """P32：名字榜补充档（官方 top10/30 名字反推），上界严格低于官方字榜榜尾。"""
    tab = {}
    path = os.path.join(DATA, "hot_tier2.csv")
    if not os.path.exists(path):
        return tab
    with open(path, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            tab[r["字"]] = float(r["用字占比"])
    return tab


def _load_anchor():
    """P33：官方绝对值锚表（given_anchor.csv）。

    两类口径不可换算，必须分开存：
    - 新生儿2021：表2／表3 男女 top10 的**当年人数**（人/年），是「同龄同名」的直接实测。
    - 全龄单字名／全龄双字名：表6／表8 的**全国户籍人口总数**（人/全国），
      是「全国同名」的实测，覆盖所有年龄段，用来兜住张伟这类老名字。
    """
    nb, aa = {}, {}
    path = os.path.join(DATA, "given_anchor.csv")
    if not os.path.exists(path):
        return nb, aa, {}, {}
    aa_char, aa_name = {}, {}
    with open(path, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            tag, nm, rk = r["口径"], r["名字"], int(r["名次"])
            if tag.startswith("新生儿"):
                try:
                    nb[nm] = {"n": int(float(r["人数"])), "sex": r["性别"], "rank": rk, "year": 2021}
                except Exception:
                    pass
            elif tag == "全龄字序":
                aa_char[nm] = rk                       # 全龄 50 字榜：只有名次，没有占比
            elif tag == "全龄全名top10":
                aa_name[nm] = rk                       # 全龄姓名前10：只有名次，没有人数
            else:
                try:
                    aa[nm] = {"n": int(float(r["人数"])), "kind": "单字" if "单字" in tag else "双字",
                              "rank": rk}
                except Exception:
                    pass
    return nb, aa, aa_char, aa_name


def _load_homo_allage():
    """P34：全龄 50 字的同音族（音节 → [(字, 全龄名次, 族内实测人数)])。

    只用来回答「上一代有没有同音的名字」，**不并入同音/年**：
    两代人不共享同一张字表，把全龄字塞进新生儿族表里乘系数，等于编一个中间口径。
    """
    tab = {}
    path = os.path.join(DATA, "homophone_allage.csv")
    if not os.path.exists(path):
        return tab
    with open(path, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            n = int(r["族内实测人数"]) if (r.get("族内实测人数") or "").strip() else None
            tab.setdefault(r["音节"], []).append((r["字"], int(r["全龄名次"]), n))
    for k in tab:
        tab[k].sort(key=lambda x: x[1])
    return tab


def _load_prov():
    """省级姓氏占比（%）。只收省级统计部门或权威汇总公布的前若干姓，不做插值编造。"""
    raw, meta = {}, {}
    path = os.path.join(DATA, "surname_prov.csv")
    if not os.path.exists(path):
        return {}, {}
    with open(path, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            raw.setdefault(r["省"], {})[r["姓"]] = float(r["占比"]) / 100.0
            meta[r["省"]] = "%s 年·%s" % (r["年份"], r["口径"])
    return raw, meta


def _load_homo():
    """同音族表（P17）：字 → (音节, 该音节在名池内的用字占比之和)。"""
    tab = {}
    path = os.path.join(DATA, "homophone.csv")
    if not os.path.exists(path):
        return tab
    with open(path, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            tab[r["字"]] = (r["音节"], float(r["同音占比"]))
    return tab


SURNAME_SHARE, HOT_RANK = _load()
NB_ANCHOR, AA_ANCHOR, AA_CHAR, AA_NAME10 = _load_anchor()
ALLAGE_POP = 1_406_000_000   # 2021 年末全国人口（七普后年度公报），只用于把占比换成人数
HOT_TIER2 = _load_tier2()
HOMO_TAB = _load_homo()
AA_HOMO = _load_homo_allage()
AA_SYL = {ch: syl for syl, lst in AA_HOMO.items() for (ch, _r, _n) in lst}
PROV_RAW, PROV_META = _load_prov()
PROVS = sorted(PROV_RAW)


def _prov_factors(prov: str):
    """把「该省前 N 姓占比」换算成乘数。

    m(k) = 该省占比 / 全国占比；不在省榜上的姓氏统一乘
    m_other = (1 - Σ省榜) / (1 - Σ全国同名单)，保证省内份额合计仍为 1。
    """
    if prov not in PROV_RAW:
        return {}, 1.0
    known = PROV_RAW[prov]
    sp = sum(known.values())
    sn = sum(SURNAME_SHARE.get(k, FALLBACK_SURNAME) for k in known)
    other = max(0.05, (1 - sp) / max(1e-6, 1 - sn))
    fac = {k: v / max(1e-9, SURNAME_SHARE.get(k, FALLBACK_SURNAME)) for k, v in known.items()}
    return fac, other


def surname_share(surname: str, province: str = None) -> float:
    base = SURNAME_SHARE.get(surname, FALLBACK_SURNAME)
    if province and province in PROV_RAW:
        fac, other = _prov_factors(province)
        base = base * fac.get(surname, other)
    return base


def prov_multiplier(surname: str, province: str = None) -> float:
    base = SURNAME_SHARE.get(surname, FALLBACK_SURNAME)
    if not province or province not in PROV_RAW:
        return 1.0
    return surname_share(surname, province) / base


def prov_note(province: str = None) -> str:
    if not province or province not in PROV_RAW:
        return "全国口径"
    fac, other = _prov_factors(province)
    return "%s（%s；省榜 %d 姓，其余 ×%.2f）" % (province, PROV_META.get(province, ""), len(fac), other)


def u_hot(rank: int) -> float:
    return HOT_TOP * rank ** -HOT_ALPHA


T3_CAP = 0.0008          # 无任何榜单证据的字：用字占比上界（P32）


def u_other(scarce: float) -> float:
    return min(T3_CAP, OTHER_BASE * math.exp(-OTHER_DECAY * max(0.0, min(1.0, scarce))))


def u_char(ch: str, scarce: float = 0.5) -> tuple:
    if ch in HOT_RANK:
        return u_hot(HOT_RANK[ch]), "官方字榜第%d位" % HOT_RANK[ch]
    if ch in HOT_TIER2:
        return HOT_TIER2[ch], "名字榜估 %.4f" % HOT_TIER2[ch]
    return u_other(scarce), "按稀缺度 %.2f 估" % scarce


def boost(u1: float, u2: float) -> float:
    return min(1 + BOOST_K * min(u1, u2), BOOST_CAP)


def name_prob(us: list, q: float = Q_SINGLE) -> float:
    """P86：单字名不是「把两字名公式少填一格」。

    两字名 P=U1·U2·boost 里，U 的含义是「该字在全部名字用字位里出现的概率」。
    单字名只有一个字位，所以它的概率就是「这个字被选来当单字名的概率」，
    在「单字名选字偏好与两字名用字偏好同分布」这一条假设下就等于 U。
    唯一没被数据定住的是**单字名本身有多常见**——那是 q，不是 U。
    旧版写 0.5·U²（SINGLE_K）既没有 q 的含义、也没有 U 的量纲，纯拍，已废。
    """
    if len(us) == 1:
        return q * us[0]
    return us[0] * us[1] * boost(us[0], us[1])


def _pool():
    """名池 1,223 字：同音族只收名池内的字。

    否则「馥」的 fu 族会把「氟／腐／腑／袱」这类根本不是名字的字算进来，
    把「仁馥」的同音估到 458 人/年（真值接近 0），明显失真。
    """
    path = os.path.join(DATA, "taste.csv")
    if not os.path.exists(path):
        return set()
    with open(path, encoding="utf-8-sig") as f:
        return {r["字"] for r in csv.DictReader(f)}


POOL_SET = _pool()


def _families():
    """音节 → 名池内的同音字列表（按 U 降序）。"""
    fam = {}
    for ch, (syl, _) in HOMO_TAB.items():
        if POOL_SET and ch not in POOL_SET:
            continue
        fam.setdefault(syl, []).append(ch)
    for k in fam:
        fam[k].sort(key=lambda c: -u_of(c))
    return fam


def u_of(ch: str) -> float:
    """名池内单字用字占比；表外字按 0 处理。"""
    try:
        from .rarity import scarce
        return u_char(ch, scarce(ch))[0]
    except Exception:
        return 0.0


def sound_prob(given: str) -> float:
    """「听起来一样」的概率：对该音节族内的**所有字对**求和。

    这样「子涵／梓涵／紫涵」得到同一个数——本来就是同一个读音。
    boost 仍按每对字的 min(U) 取，避免族合计二次放大。
    """
    fams = []
    for c in given:
        syl = syllable_of(c)
        lst = list(_FAM.get(syl, [])) if syl else []
        if c not in lst:
            lst = [c] + lst          # 名池外的常用字（如「一」）：算它自己 + 名池同音字
        fams.append(lst)
    if len(fams) == 1:
        return sum(Q_SINGLE * u_of(a) for a in fams[0])
    return sum(u_of(a) * u_of(b) * pair_boost(u_of(a), u_of(b))
               for a in fams[0] for b in fams[1])


# ---------- P37 同音也开区间 ----------
# 同音/年的已知缺口：名池 1,223 字以外还有同音字没算（说明第 6 条早就写明「池外同音字没算、偏低」）。
# 这一轮不再用系数拍，而是**用 P32 已有的上界规则**把它补成上界：
#   池外同音字一律按「无证据字的上界 T3_CAP = 0.08%」计入 —— 这是我们模型可能给任何无证据字的最高值，
#   所以得到的是一个「够宽但不假精确」的上界。
ALL_SYL_N = {}
for _ch, (_syl, _u) in HOMO_TAB.items():
    ALL_SYL_N[_syl] = ALL_SYL_N.get(_syl, 0) + 1


def miss_mass(syl: str) -> float:
    """该音节里「名池外」同音字能贡献的用字占比上界（每个字按 T3_CAP）。"""
    if not syl:
        return 0.0
    pool_n = len(_FAM.get(syl, []))
    all_n = ALL_SYL_N.get(syl, pool_n)
    return max(0, all_n - pool_n) * T3_CAP


def sound_prob_iv(given: str) -> dict:
    """同音概率的区间：下界＝只算名池同音字（现状），上界＝池外字按 0.08% 上界补入。

    为什么上界不是「下界 × 固定倍数」：误差源头是**缺了哪些字**，缺多少字是每个音节各自的，
    用统一倍数会把「han 族缺 9 字」和「zhun 族缺 0 字」抹平成同一个宽度。
    """
    fams, miss, syls = [], [], []
    for c in given:
        syl = syllable_of(c)
        lst = list(_FAM.get(syl, [])) if syl else []
        if c not in lst:
            lst = [c] + lst
        fams.append(lst)
        miss.append(miss_mass(syl))
        syls.append({"ch": c, "syl": syl, "pool": len(lst), "all": ALL_SYL_N.get(syl, len(lst)),
                     "miss": round(miss[-1], 6)})
    lo = sound_prob(given)
    if len(fams) == 1:
        # P86：单字名的上界不再是「U² 补一块」，而是 q·(S+M)——族里缺的字按 T3_CAP 全补进来
        S, M = sum(u_of(a) for a in fams[0]), miss[0]
        hi = lo + Q_SINGLE * M
    else:
        S1 = sum(u_of(a) for a in fams[0]); S2 = sum(u_of(b) for b in fams[1])
        hi = lo + S1 * miss[1] + S2 * miss[0] + miss[0] * miss[1]
    return {"p_lo": lo, "p_hi": hi, "ratio": (hi / lo) if lo > 0 else 1.0, "per": syls}


def single_iv(ch: str, surname: str, province: str = None, births: int = BIRTHS_DEFAULT,
              scarce: float = None, q: float = Q_SINGLE) -> dict:
    """P86：单字名的同名区间——三层不确定性各自显式，不给假精确的点值。

    1) **q（单字名有多常见）**：官方没有公布「新生儿取单字名的比例」，只有老一辈的全龄存量。
       所以 q 只能是一个**假设**，默认 0.06，带 [0.03, 0.15]。它不进区间内部，
       而是单独报「把 q 换成 X，所有人数同比 ×X/q」——让使用者自己看见主导项在哪。
    2) **U（这个字有多热）**：与两字名同一张用字占比表；下界只算表里有证据的部分。
    3) **缺字（同音族里池外还有多少字）**：上界按 T3_CAP=0.08% 一个字把池外同音字全补进来，
       与 P37 的两字名同一条规则。
    区间 = [per·LO, per_hi·HI]，与两字名模型段同一条 [0.4, 2.5]。

    另给 all_age（全龄尺）：只有官方表 6 那 10 个单字名有人数，其余为 None。
    两把尺单位不同（人/年 vs 人/全国），**永不相加、不拼成一个区间**。
    """
    from .rarity import scarce as _scarce
    if scarce is None:
        try:
            scarce = float(_scarce(ch))
        except Exception:
            scarce = 0.5
    u, why = u_char(ch, scarce)
    syl = syllable_of(ch)
    miss = miss_mass(syl)
    ss = surname_share(surname, province)
    per = births * ss * q * u
    per_hi = births * ss * q * (u + miss)
    aa = AA_ANCHOR.get(ch) if AA_ANCHOR.get(ch, {}).get("kind") == "单字" else None
    all_age = (aa["n"] * ss) if aa else None
    return {
        "ch": ch, "surname": surname, "prov": province if province in PROV_RAW else None,
        "u": round(u, 6), "u_why": why, "syl": syl, "miss": round(miss, 6),
        "q": q, "q_band": list(Q_BAND), "surname_share": ss,
        "per_year": per, "per_year_hi": per_hi,
        "year": [per * LO, per_hi * HI], "year_band": [LO, HI],
        "level": level_of(per),
        "all_age": all_age,
        "all_age_band": [all_age * AA_BAND[0], all_age * AA_BAND[1]] if all_age else None,
        "all_age_note": ("全龄榜实测：全国单字名第 %d 名，各年龄段合计" % aa["rank"]) if aa else
                        "该字不在官方单字名榜（只有 10 个名额），全龄尺不适用",
    }


def sound_allage(given: str) -> dict:
    """P34：这个名字的每个字，在**上一代**是不是超高频读音（只提示，不进估算）。

    逐字给：全龄名次（在 50 字榜里才有）、同音节里的其它全龄字、以及族内已实测的全国人数。
    刻意**不**把全龄字塞进新生儿同音族去乘系数——两代人不共享同一张字表，
    硬凑出来的数既不属同龄也不属全龄。
    """
    per, floor = [], 0
    for c in given:
        syl = syllable_of(c) or AA_SYL.get(c)
        lst = AA_HOMO.get(syl, []) if syl else []
        me = next((x for x in lst if x[0] == c), None)
        others = [{"ch": x[0], "rank": x[1], "n": x[2]} for x in lst if x[0] != c]
        n = (me[2] or 0) if me else 0
        for o in others:
            n = max(n, o["n"] or 0)
        floor = max(floor, n)
        per.append({"ch": c, "syl": syl, "rank": (me[1] if me else None), "others": others, "n": n})
    return {"per": per, "floor": floor, "hit": any(p["rank"] for p in per)}


HOT_MIN = HOT_TOP * 50 ** -HOT_ALPHA      # 榜单第 50 名的用字占比，约 0.0019

# P33 里「全国姓名前 10」只给名次、没给人数，当时写的是「同档约 20—30 万」——P35 把这句开成区间端点
AA_RANK_BAND = (200000, 300000)


def interval(cohort: str, per_year: float, all_age: float, ss: float, aa_rank_pos=None) -> dict:
    """P35：把「同名」从单点改成区间——**两把尺各开各的区间，永不跨尺拼接**。

    这是本轮唯一的口径决定，先写死再动手：
      year（同龄同名，单位：人/年）
        - cohort == "nb"：点值来自官方新生儿人数 × 姓占比，唯一的误差是「姓与名独立」这一步 → × NB_BAND
        - 其余（模型 / 全龄回退）：模型点值本身 ±2—3 倍 → × LO—HI
      all（全国同名总人数，单位：人；**不是每年**）
        - cohort == "aa"：官方人数是准的，偏低的是「按姓分摊」这一步 → 只向上开 AA_BAND
        - cohort == "aa_rank"：官方档位 20—30 万人（只有名次时的诚实体现）
        - 其余：None —— 没有名字级人数就不拍上界（缺数据 ≠ 给个宽区间）
    两把尺单位不同（人/年 vs 人），所以永不相加、不取并、不拼成「1.3 到 6 万」这种假区间。
    """
    band = NB_BAND if cohort == "nb" else (LO, HI)
    y0, y1 = per_year * band[0], per_year * band[1]
    a0 = a1 = None
    abasis = None
    if cohort == "aa" and all_age:
        a0, a1 = all_age * AA_BAND[0], all_age * AA_BAND[1]
        abasis = "实测×姓分摊"
    elif cohort == "aa_rank" and aa_rank_pos:
        a0, a1 = float(AA_RANK_BAND[0]), float(AA_RANK_BAND[1])
        abasis = "官方档位"
    return {
        "kind": cohort,
        "year": (round(y0, 3), round(y1, 3)), "year_band": band,
        "year_basis": "实测×姓分摊" if cohort == "nb" else "模型带",
        "all": (round(a0, 1), round(a1, 1)) if a0 is not None else None,
        "all_basis": abasis,
        "mixed": False,   # 恒为 False：两把尺不拼。留着是为了在界面/测试里显式断言
    }



def pair_boost(u1: float, u2: float) -> float:
    """同音族求和时只对「两个字本身都是热门榜用字」的配对放大。

    boost 原本标定的是「父母真的会把这两个字凑一起」（子+涵、一+诺）。
    跨族求和时如果对每一对都放大，会把「芮瑜」这种读音算成 1,100 人/年——
    因为 yu 族里有 50 个字，每一对都被乘 45。改成只有双语都进榜才放大。
    """
    if min(u1, u2) < HOT_MIN:
        return 1.0
    return boost(u1, u2)


def name_prob_family(fs: list, us: list, q: float = Q_SINGLE) -> float:
    """同音口径：用音节族合计 fs 替代单字占比，但放大系数仍取**单字**的 min(U)。

    族合计本身已经吸收了「父母选字相关」，若再用族值去算 boost 会二次放大
    （实测会把「芷萱」抬到 2000 人/年，明显过高）。
    """
    if len(fs) == 1:
        return q * fs[0]
    return fs[0] * fs[1] * boost(us[0], us[1])


def sound_share(ch: str):
    """该字所在音节的用字占比总和；不在表里返回 None（退化为同字口径）。"""
    v = HOMO_TAB.get(ch)
    return v[1] if v else None


def syllable_of(ch: str):
    v = HOMO_TAB.get(ch)
    return v[0] if v else None


def level_of(v: float) -> str:
    for lim, name in LEVELS:
        if v < lim:
            return name
    return LEVELS[-1][1]


def estimate(name: str, surname: str, scarce_of=None, births: int = BIRTHS_DEFAULT,
             province: str = None, mode: str = "char", q: float = Q_SINGLE) -> dict:
    given = name[len(surname):] if name.startswith(surname) else name
    given = given[:2]
    if scarce_of is None:                     # P46：以前 None 会让每个字都退到 s=0.5 的均值，
        from .rarity import scarce as _scarce  # 同一个名字引擎算 1.7 人/年、网页算 12.9 人/年。
        scarce_of = _scarce                    # 现在两边都走「通用表分级落点」的稀缺度。
    detail, us = [], []
    for c in given:
        s = 0.5
        if scarce_of:
            try:
                s = float(scarce_of(c))
            except Exception:
                s = 0.5
        u, why = u_char(c, s)
        us.append(u)
        detail.append({"ch": c, "u": round(u, 6), "why": why})
    p = name_prob(us, q)
    # 同音口径（P17）：把每个字的用字占比换成同音节族合计，其余公式完全不变
    ps = sound_prob(given) if _FAM else p
    ss = surname_share(surname, province)
    e = births * ss * p
    es = births * ss * ps
    ec, esc = (e, es) if mode != "sound" else (es, e)
    # P33 双口径：官方点名的名字直接用实测人数，不再走模型
    nb = NB_ANCHOR.get(given)
    aa = AA_ANCHOR.get(given)
    per_year_anchor = (nb["n"] * ss) if nb else None       # 同龄同名（人/年，同姓）
    all_age = (aa["n"] * ss) if aa else None               # 全国同名总人数（同姓）
    all_age_note = None
    if nb:
        cohort = "nb"
        cohort_note = "新生儿榜实测：2021 年全国第%d名（%s）" % (nb["rank"], nb["sex"])
    elif aa:
        cohort = "aa"
        cohort_note = "全龄榜实测：全国%s名第%d名（各年龄段合计）" % (aa["kind"], aa["rank"])
    elif (surname + given) in AA_NAME10:
        cohort = "aa_rank"
        all_age_note = "全国姓名前 10（第 %d 位），官方未公布逐名人数；同档量级约 20—30 万人" % AA_NAME10[surname + given]
        cohort_note = "全龄姓名榜前 10，只有名次、没有人数"
    elif all(c in AA_CHAR for c in given):
        cohort = "aa_char"
        hit = ["「%s」全龄第 %d 常用字" % (c, AA_CHAR[c]) for c in given if c in AA_CHAR]
        all_age_note = "、".join(hit) + "，官方未公布该名人数（整名都是老一代常用字，同龄口径会低估）"
        cohort_note = "只命中全龄字序，没有名字级人数"
    else:
        cohort = "model"
        cohort_note = "按用字热度模型估（未进任何官方榜）"
        hit = ["「%s」全龄第 %d 常用字" % (c, AA_CHAR[c]) for c in given if c in AA_CHAR]
        if hit:
            all_age_note = "另注：" + "、".join(hit) + "（该名整体不在任何官方榜，仍按新生儿模型估）"
    final = per_year_anchor if per_year_anchor is not None else ec
    sa = sound_allage(given)
    siv = sound_prob_iv(given)
    s_lo, s_hi = births * ss * siv["p_lo"], births * ss * siv["p_hi"]
    iv = interval(cohort, final, all_age, ss, AA_NAME10.get(surname + given))
    return {
        "name": surname + given,
        "sound_allage": sa["per"], "sound_allage_floor": sa["floor"], "sound_allage_hit": sa["hit"], "surname": surname, "given": given,
        "per_year": final, "lo": final * LO, "hi": final * HI,
        "iv": iv,
        "per_year_model": ec, "per_year_anchor": per_year_anchor,
        "all_age": all_age, "all_age_kind": (aa["kind"] if aa else None),
        "all_age_note": all_age_note, "aa_char_hit": [c for c in given if c in AA_CHAR],
        "cohort": cohort, "cohort_note": cohort_note,
        "per_year_char": e, "per_year_sound": es,
        "sound_lo": s_lo, "sound_hi": s_hi, "sound_iv": siv,
        "sound_ratio": (es / e) if e > 0 else 1.0,
        "mode": mode, "level": level_of(final), "p": p, "p_sound": ps, "surname_share": ss,
        "q_single": q if len(given) == 1 else None, "q_band": list(Q_BAND),
        "prov": province if province in PROV_RAW else None,
        "prov_mult": round(prov_multiplier(surname, province), 3),
        "chars": detail, "births": births,
    }


def fmt(e: float) -> str:
    if e < 0.1:
        return "<0.1"
    if e < 10:
        return "%.1f" % e
    return "%d" % round(e)


def explain() -> str:
    return (
        "同名估算 = 年出生人口 × 姓占比 × 名字概率。姓占比按 2020 年公安部百家姓位次校准"
        "（Top5=30.8%）；名字概率取 2020 年 50 个热门用字位次的亚线性拟合，并用"
        "并以「一诺 ≈ 1 万人/年、冷门名 ≈ 0.2 人/年」两点校准组合放大系数。结果只表示量级（±2—3 倍），"
        "对 1970—90 年代的老名字会低估，也只算同字、不含同音。"
    )


if __name__ == "__main__":
    cases = [("李仁馥", "李"), ("李一诺", "李"), ("王子涵", "王"), ("李沐宸", "李"),
             ("张伟", "张"), ("欧阳沐宸", "欧阳"), ("陈芷萱", "陈")]
    for nm, sur in cases:
        r = estimate(nm, sur, scarce_of=lambda c: 0.35)
        print("%-7s 每年约 %-7s 人（%s—%s）%s" % (nm, fmt(r["per_year"]), fmt(r["lo"]), fmt(r["hi"]), r["level"]))


_FAM = _families() if HOMO_TAB else {}

# ---------- P21 爆款软惩罚 ----------
# 同名越多的名字扣分越多：E=5/年 起扣，E=200/年 扣满，权重由用户给（默认 0.03，0=关）。
DUP_E0, DUP_E1 = 5.0, 200.0


def penalty(per_year: float, weight: float = 0.03) -> float:
    """把「同名/年」映射成 0—weight 的扣分（对数刻度，避免把冷门名一路抬高）。"""
    if not weight or per_year <= DUP_E0:
        return 0.0
    x = math.log10(min(per_year, 1e6) / DUP_E0) / math.log10(DUP_E1 / DUP_E0)
    return round(weight * max(0.0, min(1.0, x)), 4)


PEN_N = 64   # P35 区间的数值积分点数（Python 与 JS 必须同点、同序，否则两边分数会差一点）


def penalty_iv(y0: float, y1: float, weight: float = 0.03) -> float:
    """P36：区间版爆款降权——把「同名/年」的区间 [y0, y1] 整个压进降权曲线再取平均。

    为什么不再用点值：4.2/年 和 5.8/年 在区间意义上没有区别，却会被阈值切成「不扣」和「扣」。
    规则（对数刻度上按对数均匀取点，与模型本身的误差结构一致）：
      · 上界都不到起扣线 → 0（连最坏情况都不算爆款，就不该扣）
      · 下界已过扣满线 → 满额 weight（连最好情况都是爆款，就扣满）
      · 跨阈值 → 按曲线在区间内的平均值扣，等于「落到曲线上的比例」
    """
    if not weight:
        return 0.0
    a, b = (y0 if y0 > 0 else 1e-6), y1
    if b <= a:
        return penalty(a, weight)
    if b <= DUP_E0:
        return 0.0
    if a >= DUP_E1:
        return round(weight, 4)
    la, lb = math.log10(a), math.log10(b)
    denom = math.log10(DUP_E1 / DUP_E0)
    acc = 0.0
    for i in range(PEN_N):
        t = la + (lb - la) * (i + 0.5) / PEN_N
        e = 10 ** t
        x = (math.log10(min(e, 1e6)) - math.log10(DUP_E0)) / denom
        acc += max(0.0, min(1.0, x))
    return round(weight * acc / PEN_N, 4)


def penalty_for(given: str, surname: str, province: str = None,
                mode: str = "char", weight: float = 0.03) -> dict:
    """给定名 + 姓 → {per_year, level, penalty}；weight=0 时直接返回 0，不查表。

    P36：char 口径改用区间平均（penalty_iv）；sound 口径的同音族误差结构不同（族内字数差 50 倍），
    仍按点值扣，不硬套 —— 宁可保守，也不给假精度。
    """
    if not weight:
        return {"per_year": None, "level": "", "penalty": 0.0}
    e = estimate(surname + given, surname, province=province, mode=mode)
    if mode == "char" and e.get("iv"):
        y = e["iv"]["year"]
        pen = penalty_iv(y[0], y[1], weight)
    elif mode == "sound":
        pen = penalty_iv(e["sound_lo"], e["sound_hi"], weight)   # P37：同音也按区间扣
    else:
        pen = penalty(e["per_year"], weight)
    return {"per_year": round(e["per_year"], 2), "level": e["level"], "penalty": pen,
            "iv": e.get("iv")}
