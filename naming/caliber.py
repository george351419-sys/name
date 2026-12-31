# -*- coding: utf-8 -*-
"""P38 口径总表 / P39 可自检的活文档：一份单一事实源。

为什么要有这个文件：到 P37 为止，界面上出现了 4 套区间（同名、全龄同名、同音、降权），
分散在详情、报告、页脚、说明五处，各自手写文案——早晚会自相矛盾。
这里把每个数字「属于哪把尺、单位、上下界怎么来、用在哪」写成一张表，前端与报告都从这张表渲染。

P39 起它不只是文档，而是「会自己报警的文档」：
  * 权重不是手写的——文案里的 0.38／0.14／… 由 PROP_PCT 生出来，前端与 Python 引擎读同一份；
  * 区间文案里的 ×0.75／×1.35／5／200／0.08% 由 duplication 的常数生出来；
  * 顺口、方言那几行的加减分（−0.25／−0.07／+0.16／−0.5…）被钉在 euphony.py、dialect.py 的源码字面量上，
    改了代码不改文案，check() 立刻报错；
  * 表里出现的每个数字都必须「有出处」：要么来自常数，要么在 FREE_NUM 里写清理由。
    出现一个没人认领的数字（比如手写的「约 30%」），单测直接失败。
"""
from __future__ import annotations

import collections
import csv
import os
import re
from functools import lru_cache

from .duplication import LO, HI, NB_BAND, AA_BAND, AA_RANK_BAND, DUP_E0, DUP_E1, T3_CAP, Q_SINGLE, Q_BAND

# ---- 系统规模：也是唯一事实源（P40）--------------------------------------
# 页面上那些「字库 1,223」「精挑 374」「S＋A 804」「全库 238 个义类」以前都是手写的，
# 补字、改分层之后没人记得改文案——P40 查出「全库 233 个义类」其实早就是 238 了。
# 现在一律从命名数据表现算，文档与代码对不上就报错。
@lru_cache(maxsize=1)
def stats() -> dict:
    base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

    def rows(name):
        with open(os.path.join(base, name), encoding="utf-8-sig") as f:
            return list(csv.DictReader(f))

    taste = rows("taste.csv")                      # 名池就是 taste.csv 的 1,223 行
    tier = collections.Counter((r.get("层v3") or r.get("层v2") or "").strip() for r in taste)
    sem = {r["义类"] for r in rows("semclass.csv") if r.get("义类")}
    return {
        "pool": len(taste),
        "S": tier["S"], "A": tier["A"], "B": tier["B"],
        "sa": tier["S"] + tier["A"],
        "sem": len(sem),
        "surname": len(rows("surname_share.csv")),
        "genEx": len(rows("gen_extra.csv")),
    }


_ST = stats()


def _n(v: int) -> str:
    return "{:,}".format(v)


# ---- 权重：唯一事实源 ----------------------------------------------------
# 八项固定比例，合 100。P39 修正：此前 40/15/13/12/7/7/4/5 合计 103，
# 前端按 (1−方言) 缩放后总权重是 1.0285，页面却写着「合计 1.00」——综合分最多被抬高了 2.85%。
# P138：五行那两项从 38/14 降到 15/6，省下的 31 个百分点给雅度/顺口/字质/字形/搭配。
# 理由不是「五行不重要」，而是实测出来的：22 个候选里五行契合的取值只有 0.93/0.95 两个点
# （名义 36% 只造成 0.0072 的分差），喜用覆盖恒等于 1（0 分差）——拿筛子的功劳占尺子的权重，
# 会让用户在权重表上看到 38%、在榜上却感觉不到它。权重该按「在候选集里还剩多少方差」给。
# P163：用户要「喜用这一块占到三成」。五行契合 + 喜用覆盖 = 10 + 20 = 30，
# 其余五项按原比例 30/27/16/6/8（＝87）压到 70：24/22/13/5/6。
# 为什么把大头给覆盖而不是契合：契合在候选集里只剩 0.93/0.95 两个点（方差≈0），
# 给再多权重也只是把同一批名字整体平移；覆盖是 0／0.4／0.6／1.0 四档，才有区分力。
# P174：五行契合从固定配额里退出，改成和字形、方言一样的「用户可调档」：
# 默认 0（不进分），最高 0.05。原来那 10 个百分点按原比例摊还给其余六项
# （20/24/22/13/5/6 共 90 → 22/27/24/14/6/7 共 100），谁的相对份额都没变。
# P178（用户指定默认比例）：喜用覆盖 20／顺口 20／字质 10／雅度 20／稀缺 5／搭配 5，
# 六项合计 80；字形 20 是可调档里的固定一份，两者相加正好 100。
# 于是 PROP_SUM 改成 80（六项的相对基数），weights() 里 rest=1−方言−字形−五行=0.80，
# 每一项落在 20/80×0.80＝0.20 这种整数点上，页面写的 20% 就是真权重，不再靠缩放「大概对上」。
PROP_PCT = {"element": 0, "coverage": 20, "taste": 20, "phonetic": 20,
            "quality": 10, "rarity": 5, "colloc": 5}
PROP_SUM = 80
# P156：方言权重默认 0——用户要求「粤语方言权重默认是 0%」。它保留可调（0—0.20），
# 但默认不进分：粤语区自己拖上来，其余地区不该被一条没有外部出处的规则分走 5% 预算。
W_DEFAULT_DIALECT = 0.00
W_MAX_DIALECT = 0.20
# P139：字形路（五格·梅花）退出固定配额，改成与方言同样的「用户可调档」，
# 默认 0（不进分），最高 0.05。理由见 caliber ROWS 里 shape 那一行。
W_DEFAULT_SHAPE = 0.20   # P178：用户指定默认 20%（P174 时是 15%，P144 时是 5%）
W_MAX_SHAPE = 0.20       # 上限 20：与默认值同档，用户仍可往下调，但不能再往上吃
# P174：五行契合也变成可调档，默认 0（不进分），最高 5%。
W_DEFAULT_ELEMENT = 0.00
W_MAX_ELEMENT = 0.05


def _dial_sens() -> dict:
    """方言权重的灵敏度实测（work/p91/dial_sens.js 产出）。

    P91：原来这里写「粤/港/澳建议 0.10—0.15」——那个数没有任何外部出处，是 P12 拍的。
    现在改成拿实测说话：候选里到底有多少个撞音、权重扫到 0.20 前十名动不动。
    读不到就退回 (0, 0)，文案会显得空，但不会崩。
    """
    import json
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "dial_sens.json")
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


DIAL_SENS = _dial_sens()
DIAL_CAND = DIAL_SENS.get("candAll") or 0
DIAL_HIT = DIAL_SENS.get("candWithHit") or 0


def weights(wd: float = W_DEFAULT_DIALECT, ws: float = W_DEFAULT_SHAPE,
            we: float = W_DEFAULT_ELEMENT) -> dict:
    """有效权重：六项固定比例 ×(1−方言−字形−五行)，三个可调档各占自己那一份，合计恒为 1。

    三个档都是「用户可调」：方言（减法，撞忌讳音只扣分）、字形（五格·梅花，加分）、
    五行契合（命理项的强度）。默认分别是 0.00／0.15／0.00——五行默认不进分，
    但它仍然通过「喜用覆盖」与走忌门槛起作用；调大任何一档，其余六项等比让出来。
    """
    wd = max(0.0, min(W_MAX_DIALECT, float(wd)))
    ws = max(0.0, min(W_MAX_SHAPE, float(ws)))
    we = max(0.0, min(W_MAX_ELEMENT, float(we)))
    rest = 1.0 - wd - ws - we
    out = {k: v / PROP_SUM * rest for k, v in PROP_PCT.items()}
    out["element"] = we
    out["dialect"] = wd
    out["shape"] = ws
    return out


def _w(key: str) -> str:
    """口径页写的「打分」是**默认档下的真权重**，不是六项之间的相对份额。

    P178 把 PROP_SUM 改成 80（六项之和）后，PROP_PCT/PROP_SUM 只是相对比例：
    覆盖 20/80＝0.25 是「占六项那 0.80 里的四分之一」，落到总分上是 0.25×0.80＝0.20。
    原来这里少乘一个 rest，页面就会写 0.25 而实际打 0.20——正是这一版 smoke 抓到的那条不一致。
    rest 用默认档算：1−方言默认−字形默认−五行默认＝1−0.00−0.20−0.00。
    """
    rest = 1.0 - W_DEFAULT_DIALECT - W_DEFAULT_SHAPE - W_DEFAULT_ELEMENT
    return "打分 %.2f" % (PROP_PCT[key] / PROP_SUM * rest)


# use：打分 / 提示 / 不进分 三档；权重为 0 的一律写「不进分」
ROWS = [
    {"key": "bazi", "name": "喜用／慎用", "unit": "五行标签", "ruler": "命理（bazi_core）",
     "lo": "原样运行 bazi_core，不做近似", "hi": "同上（无区间）", "use": "打分（喜用覆盖的分子）",
     "note": "从格／化气／格局／调候／三派仲裁全走 Python 结果；置信 <0.6 时界面标 heuristic"},
    {"key": "element", "name": "五行契合", "unit": "0—1", "ruler": "命理 × 字义五行",
     "lo": "无定向字按 0.15 中性值参与", "hi": "两个字等权平均，不分首末（旧文案写「末字≥首字」是错的，代码从来没实现过）",
     "use": "打分 0—%.2f（五行档·用户可调，默认 %.2f，默认不进分）" % (W_MAX_ELEMENT, W_DEFAULT_ELEMENT),
     "note": "唯一由八字直接决定的打分项。占比 38→15→5→10→**0**：这一项在候选集里只剩两个相邻的取值点"
             "（P138 实测跨度 0.07），给再高权重也只是整体平移，P174 起默认 0、最高 0.05，"
             "要不要它进分由用户自己拧；真正吃方差的是「喜用覆盖」那 %d 个百分点" % PROP_PCT["coverage"]},
    {"key": "coverage", "name": "喜用覆盖", "unit": "0—1", "ruler": "命理",
     "lo": "首用字缺席即 0（0.6 权重）", "hi": "首用 + 次用全覆盖即 1（0.4 权重）", "use": _w("coverage"),
     "note": "只判「用神有没有落到名字上」，不看用了几次、也不要求落在第一个字还是第二个字"
             "（本轮取消了「首用必须落在名里」的枚举约束）；取值只有 0／0.4／0.6／1.0 四档，"
             "是这批权重里唯一真有区分力的命理项，所以占 %d 个百分点" % PROP_PCT["coverage"]},
    {"key": "taste", "name": "雅度", "unit": "1—5 级", "ruler": "字义路（人工分级）",
     "lo": "B 层字默认 3 级", "hi": "S 层雅字 5 级", "use": _w("taste"),
     "note": "人工判，不是模型判；%s 字逐字标过" % _n(_ST["pool"])},
    {"key": "phonetic", "name": "顺口", "unit": "0—1",
     "ruler": "音韵（现代普通话：声母／韵母／四声；1、2 声为平、3、4 声为仄）",
     "lo": "同音节 −0.25、相邻同调 −0.07 等扣项累加",
     "hi": "平仄全交替 +0.16、开口收尾 +0.08 等加分累加", "use": _w("phonetic"),
     "note": "纯规则计算，可逐项复算，不含语感。中古《廣韻》音只用来定五行的五音归类"
             "（喉→宫→土、齿→商→金、牙→角→木…），不参与顺口度——顺口度从头到尾只看"
             "现代拼音的声母、韵母与四声（本轮明确写出来，避免被误读成中古四声）"},
    {"key": "quality", "name": "字质", "unit": "0—1", "ruler": "字义路（证据档位）",
     "lo": "C 档（仅常用义可推）低分", "hi": "A 档（说文本义明确）满分", "use": _w("quality"),
     "note": "D 档（无定向）不进分子，只按 0.15 存在"},
    {"key": "shape", "name": "字形（五格·梅花）", "unit": "0—1",
     "ruler": "字形路：NameEvaluation 那套（天格=姓／人格=名+字／地格=字／财格=姓+名+字／灵格=出生年份的地支序数／总格=姓+名+字+属相／机缘宫=属相+名+字）＋梅花易数本互变三卦",
     "lo": "能量点里小凶/大凶多，或三卦用克体多，折算低",
     "hi": "能量点多为大吉/吉，三卦多体用比肩、用生体，折算高",
     "use": "打分 0—%.2f（字形档·用户可调，默认 %.2f）" % (W_MAX_SHAPE, W_DEFAULT_SHAPE),
     "note": "口径按用户指定的 NameEvaluation 仓库实现（naming/nameeval.py 逐条移植），"
             "与熊崎氏五格不是一回事：本套地格＝第二字笔画、总格＝姓+名+字+生肖数；"
             "熊崎氏那一套只在 strokes.compare() 留作对照，不进分。"
             "能量点按用户那张表共 24 个：核心 6 个（人格/地格/财格/灵格/总格/机缘宫）与"
             "财帛宫/配偶/事业宫各 1 份；天格（只沾姓）、父母与手足 6 个（父亲/母亲/长辈/兄弟/姊妹/兄妹）、"
             "子女与旁支 5 个（儿子/女儿/长辈与子女/孩子与其朋友/同事）、异性缘/情人各 0.5 份。"
             "除核心 6 格与天格，其余都要父母姓笔画＋父母生肖才算，没填就不进分母——是「不算」，不是「算成吉」。"
             "「孩子与其朋友＝孩子属相＋自己字」现在照算（孩子属相＝出生日期算出的生肖）；"
             "「自己与孩子」按用户要求去掉（要看孙辈属相）。"
             "吉凶→分数的换算（大吉1.0/吉0.8/小吉0.6/小凶0.4/凶0.2/大凶0）是我们自己定的，"
             "源码只给吉凶档、没给分。P174 起默认 15%（用户要求）、上限 20%；"
             "这套算法没有大样本验证，所以仍是可调档，不写进固定配额。"},
    {"key": "rarity", "name": "稀缺舒适", "unit": "0—1", "ruler": "《通用规范汉字表》三级 + Unihan kFrequency",
     "lo": "表外字 / 三级字扣分", "hi": "一级 kf1 满分", "use": _w("rarity"),
     "note": "只判「别人认不认得、打不打得出」，不对「太常见」扣分"},
    {"key": "colloc", "name": "搭配自然度", "unit": "0—1", "ruler": "字义路（搭配表）",
     "lo": "义类相斥（如 冰×火）低分", "hi": "常见雅配满分", "use": _w("colloc"),
     "note": "补「单字都好、合起来别扭」这一层"},
    {"key": "dialect", "name": "粤语方言", "unit": "0—1", "ruler": "方言（粤拼，减法）",
     "lo": "撞忌讳音 −0.5／名内撞音 −0.3（累加封底 0）；异调**不判**", "hi": "无撞音即 1",
     "use": "打分 0—%.2f（方言档·用户可调，默认 %.2f，无外部出处）" % (W_MAX_DIALECT, W_DEFAULT_DIALECT),
     "note": "只扣分不加分；撞一次忌讳音＝扣 0.5×权重（权重 0.05 时＝2.5 分）。"
             "只认**完全同音**：P97 撤掉了「同声韵异调近音 −0.3」那一档——粤语 6 个声调，异调即异词，"
             "实测那一档把名池 22 个字判成忌讳，其中 12 个是 S/A 层高分字（瑞≈衰、珊≈散、鸿≈凶、芙≈苦、秋≈臭），"
             "是系统性误伤。另有 3 条忌讳音（蝕／死／柒）在名池内一个同音字都没有，永不触发，只作记录。"
             "没有「建议区间」：那个数没有任何外部出处，P91 已撤掉；实测 %d 个候选里 %s，"
             "权重在 0—%.2f 之间调，前十名最多动 1 个" % (
                 DIAL_CAND,
                 "只有 %d 个撞音，按「我要它掉几名」自己调" % DIAL_HIT if DIAL_HIT
                 else "**一个都没撞上**（撤掉异调近音后剩下的完全同音，这批候选里没人踩到）——"
                      "拖它只会按比例微调其它项的权重，不会让某个名字下沉",
                 W_MAX_DIALECT)},
    {"key": "dup_char", "name": "同名／年", "unit": "人/年", "ruler": "新生儿口径（同龄同名）",
     "lo": "模型段 ×%.1f；官方实测段 ×%.2f（只剩姓与名独立这一处误差）" % (LO, NB_BAND[0]),
     "hi": "模型段 ×%.1f；官方实测段 ×%.2f" % (HI, NB_BAND[1]),
     "use": "提示 + 爆款降权（按区间平均，见 dup_pen）",
     "note": "只算同字、不含同音；老名字会被低估，见 dup_all"},
    {"key": "dup_single", "name": "单字名同名／年", "unit": "人/年", "ruler": "新生儿口径（同龄同名）＋q 假设",
     "lo": "E＝出生数×姓占比×q×U 再 ×%.1f；U 只算表内有证据的同音字" % LO,
     "hi": "同式 ×%.1f，并把池外同音字按 %.2f%% 全补进来（缺字越多的音节上界越宽）" % (HI, T3_CAP * 100),
     "use": "提示 + 爆款降权（与两字名同一条降权曲线）",
     "note": "q＝这一代取单字名的比例，点值默认 %.2f（带 %.2f—%.2f，家长可在表单滑杆里调，只能在这个带里动）：换 q 人数等比缩放。上界 %.2f 有出处——2021 年新生儿女/男 top10 共 20 个名字全是双字名，若单字名更常见就会登榜；下界 %.2f 无出处（单字名都用冷字则永不登榜）。本表唯一一行由假设驱动，不当准数用" % (Q_SINGLE, Q_BAND[0], Q_BAND[1], Q_BAND[1], Q_BAND[0])},
    {"key": "dup_all", "name": "全国同名（全龄）", "unit": "人（不是每年）", "ruler": "全龄口径（各年龄段合计）",
     "lo": "全龄榜实测 ×%.2f；只有名次时照抄官方档位 %s 万" % (AA_BAND[0], int(AA_RANK_BAND[0] / 10000),),
     "hi": "全龄榜实测 ×%.2f；档位上界 %s 万；缺名字级人数时不给上界" % (AA_BAND[1], int(AA_RANK_BAND[1] / 10000)),
     "use": "只提示，不进分、不进降权",
     "note": "与 dup_char 单位不同，绝不相加、不拼成一个区间"},
    {"key": "dup_sound", "name": "同音／年", "unit": "人/年", "ruler": "同音口径（同音节、不分声调）",
     "lo": "名池 %s 字内同音节全字对求和（池外没算，必然偏低）" % _n(_ST["pool"]),
     "hi": "下界 + 池外同音字 ×%.2f%%（无证据字上界）" % (T3_CAP * 100,),
     "use": "提示 + 同音档降权（按区间平均）",
     "note": "族越不完整上界越宽：子涵 ×1.05，仁馥 ×34；上界是规则最大值，不是估计值"},
    {"key": "sage", "name": "全龄同音", "unit": "名次", "ruler": "全龄口径（上一代用字）",
     "lo": "只报名次，不折成人数", "hi": "同上（无区间）", "use": "只提示，不进分",
     "note": "两代人不共享同一张字表，不乘系数（P34）"},
    {"key": "dup_pen", "name": "爆款降权", "unit": "分（0—w）", "ruler": "由同名/同音区间推导",
     "lo": "区间上界都不到 %.0f/年 → 不扣" % DUP_E0,
     "hi": "区间下界已过 %.0f/年 → 扣满 w；跨阈值按落在曲线上的比例扣" % DUP_E1,
     "use": "扣分（默认 w=0.03，滑杆 0—0.08，0＝关）",
     "note": "区间平均恒 ≤ 点值（clamp 是凹函数），方向略放宽，不是调松阈值"},
    {"key": "wuge", "name": "五格／三才／81 数理", "unit": "数", "ruler": "字形路（康熙/简体，确定性计算）",
     "lo": "单姓：天=姓+1／人=姓+名1／地=名1+名2／外=名末+1／总=全部", "hi": "同上（无区间）", "use": "只说明，权重 0",
     "note": "换一套笔画口径五格就变、吉凶跟着翻，说明它不是名字的属性；81 数理只在「笔画带·拆分层」里占 5%，主分里仍是 0"},
    {"key": "clash", "name": "姓名连读", "unit": "提示", "ruler": "音韵（姓与名交界）",
     "lo": "同音节→黏连、同声母同调/三字同调→略像", "hi": "无撞音即不提示", "use": "不进分（权重 0）",
     "note": "顺口度里已有同音节扣分，这里只解释原因，不重复罚"},
]

KEYS = [r["key"] for r in ROWS]

# ---- 自检：文案里的数，必须钉在代码里的数上 ------------------------------

# (行, 文案里出现的数, 值) —— 值必须等于 duplication 里的常数
CONST_CLAIMS = [
    ("dup_char", "0.75", NB_BAND[0]), ("dup_char", "1.35", NB_BAND[1]),
    ("dup_char", "0.4", LO), ("dup_char", "2.5", HI),
    ("dup_all", "1.00", AA_BAND[0]), ("dup_all", "1.35", AA_BAND[1]),
    ("dup_all", "20", AA_RANK_BAND[0] / 10000), ("dup_all", "30", AA_RANK_BAND[1] / 10000),
    ("dup_sound", "0.08", T3_CAP * 100),
    ("dup_pen", "5", DUP_E0), ("dup_pen", "200", DUP_E1),
    ("dup_single", "0.06", Q_SINGLE), ("dup_single", "0.03", Q_BAND[0]), ("dup_single", "0.11", Q_BAND[1]),
]

# (行, 文案里出现的数, 必须能在哪个源文件里找到同形字面量)
# 这是「改了代码不改文案」最容易出事的地方：顺口/方言/五行的那一堆加减分
LITERAL_CLAIMS = [
    ("phonetic", "-0.25", "euphony.py"), ("phonetic", "-0.07", "euphony.py"),
    ("phonetic", "0.16", "euphony.py"), ("phonetic", "0.08", "euphony.py"),
    ("dialect", "0.5", "dialect.py"), ("dialect", "0.3", "dialect.py"),
    ("element", "0.15", "scoring.py"), ("coverage", "0.6", "scoring.py"),
    ("coverage", "0.4", "scoring.py"),
    ("dup_pen", "0.08", "app.js"), ("dup_pen", "0.03", "app.js"),
]

# (文件, 文案模板, stats 键)：页面/报告里引用「自己规模」的数字，必须等于现算值
# {n} 不带千分位，{n:,} 带千分位
# 只断「写死在文件里的字」；下拉框那句「精挑 374 字」是运行时从 DATA.meta 生成的，由冒烟脚本对账
STATS_CLAIMS = [
    ("index.html", "字库 {n:,}", "pool"),
    ("index.html", "字库扩到 {n:,} 字", "pool"),
    ("index.html", "全库 {n} 个义类", "sem"),
    ("index.html", "{n:,} 字名池", "pool"),
    ("report.js", "字库 {n:,} 字", "pool"),
]


# 文案里允许出现、但不来自常数的数（每一笔都要写清出处；测试会检查没有过期条目）
FREE_NUM = {
    "0": "权重 0／区间下界",
    "1": "满分 1",
    "3": "B 层默认 3 级",
    "5": "S 层 5 级",
    "0.00": "方言权重默认值（W_DEFAULT_DIALECT，P156 起为 0）",
    "0.15": "无定向中性值（UNDIRECT_W）",
    "34": "仁馥 ×34 的实测倍数（P37 记录）",
    "1.05": "子涵 ×1.05 的实测倍数（P37 记录）",
    "81": "81 数理（流派名，不是本表算出来的数）",
    "2": "五格公式里的 名1／名2 脚标",
    "2021": "官方新生儿榜年份（P87 推 q 上界用的那一版）",
    "91": "P91 期号（不是数）",
    "97": "P97 期号（不是数）",
    "6": "粤语声调数（六个）——语言学事实，不是本表算出来的",
    "22": "P97 实测：被撤掉的近音档曾判成忌讳的名池字数",
    "10": "官方榜 top10 的名额（P87）；也是「十个单字名」的计数",
    "38": "降权之前的 element 占比（本轮从 38 降到 15，文案要交代幅度）",
    "12": "P97 实测：撤掉异调近音档时，被误判成忌讳的 S/A 层字个数",
    "15": "P138 时的 element 占比（文案要交代 38→15→5 的降幅）",
    "0.07": "P138 实测：22 个候选里 element 的取值跨度，用来解释「为什么它不值这个权重」",
    "24": "用户给的那张表的能量点总数（6 核心＋15 关系＋财帛宫/事业宫/机缘宫）",
    "0.10": "字质默认 10% 权重（P178 用户指定：20/20/10+字形20+20/5/5）",
    "0.5": "半份项的份数（天格、长辈、异性缘、情人）——核心格与配偶/事业宫是 1 份",
    "0.2": "吉凶→分数换算：凶 0.2（P176 起与「小凶 0.4」分开，原来同分）",
    "1.0": "吉凶→分数换算：大吉 1.0（本仓库补的，原仓库只给吉凶档）",
    "0.8": "吉凶→分数换算：吉 0.8（同上）",
    "0.4": "吉凶→分数换算：小凶 0.4（P176 起从 0.3 提到 0.4）",
    "138": "轮次号（不是数）",
    "174": "轮次号（不是数）",
}

_NUM = re.compile(r"[-−+]?\d[\d,]*(?:\.\d+)?%?")


def _row_text(r: dict, ascii_minus: bool = False) -> str:
    t = " ".join(str(r.get(f, "")) for f in ("name", "unit", "ruler", "lo", "hi", "use", "note"))
    return t.replace("−", "-") if ascii_minus else t


def _tokens(text: str) -> list:
    out = []
    for m in _NUM.findall(text):
        t = m.replace("−", "-").replace("+", "").replace(",", "")
        if t.endswith("%"):
            t = t[:-1]
        out.append(t)
    return out


def _src(filename: str):
    here = os.path.dirname(os.path.abspath(__file__))
    for p in (os.path.join(here, filename), os.path.join(here, "..", "web", filename)):
        if os.path.exists(p):
            return open(p, encoding="utf-8").read()
    return None


def check() -> list:
    """返回问题清单；空列表＝文案与代码一致。由 tests.t_caliber 调用。"""
    fails = []
    rows = {r["key"]: r for r in ROWS}

    # 0) 权重合计必须正好 100；每个打分行的文案数字必须与 PROP_PCT 一致
    if sum(PROP_PCT.values()) != PROP_SUM:
        fails.append("权重合计 %d ≠ %d" % (sum(PROP_PCT.values()), PROP_SUM))
    if abs(sum(weights().values()) - 1.0) > 1e-9:
        fails.append("weights() 合计 %.6f ≠ 1" % sum(weights().values()))
    _rest = 1.0 - W_DEFAULT_DIALECT - W_DEFAULT_SHAPE - W_DEFAULT_ELEMENT
    for k, pct in PROP_PCT.items():
        r = rows.get(k)
        if r is None:
            fails.append("权重 %s 没有对应口径行" % k)
            continue
        _real = pct / PROP_SUM * _rest      # P178：文案写默认档真权重，见 _w()
        if ("%.2f" % _real) not in r["use"]:
            fails.append("%s 行文案没写 %.2f（实际写的是「%s」）" % (k, _real, r["use"]))

    # 1) 常数类：文案里的数必须存在，且等于代码里的常数
    for key, token, value in CONST_CLAIMS:
        r = rows.get(key)
        if r is None or token not in _row_text(r, ascii_minus=True):
            fails.append("%s 行文案里找不到「%s」" % (key, token))
            continue
        if abs(float(token) - float(value)) > 1e-6:
            fails.append("%s 行文案写 %s，代码常数是 %s" % (key, token, value))

    # 2) 源码字面量类：改了 euphony/dialect/scoring/app 不改文案 → 报错
    for key, token, fname in LITERAL_CLAIMS:
        r = rows.get(key)
        if r is None or token not in _row_text(r, ascii_minus=True):
            fails.append("%s 行文案里找不到「%s」" % (key, token))
            continue
        src = _src(fname)
        if src is None:
            continue                     # 前端文件不在当前环境时跳过（Python 侧仍然校验）
        if token not in src:
            fails.append("%s 行写「%s」，但 %s 里已经没有这个数——代码改了文案没改"
                         % (key, token, fname))

    # 2b) 规模类：页面/报告里引用自己规模的字，必须等于现算值
    for fname, tpl, key in STATS_CLAIMS:
        src = _src(fname)
        if src is None:
            continue
        want = tpl.replace("{n:,}", _n(_ST[key])).replace("{n}", str(_ST[key]))
        if want not in src:
            fails.append("%s 里找不到「%s」（现算 %s=%s）——文案过期或手写错" % (fname, want, key, _ST[key]))
    if _ST["S"] + _ST["A"] + _ST["B"] != _ST["pool"]:
        fails.append("S+A+B=%d ≠ 名池 %d" % (_ST["S"] + _ST["A"] + _ST["B"], _ST["pool"]))
    if _ST["sa"] != _ST["S"] + _ST["A"]:
        fails.append("S＋A 档合不上")

    # 3) 无主数字：表里出现的每个数都要有出处
    derived = set()
    for _, token, _v in CONST_CLAIMS:
        derived.add(token)
        derived.add("-" + token)
    for _, token, _f in LITERAL_CLAIMS:
        derived.add(token)
        derived.add("-" + token)          # 文案写「−0.5」、源码写「0.5」都算同一笔
    for pct in PROP_PCT.values():
        derived.add(str(pct))
        derived.add("%.2f" % (pct / PROP_SUM))
    derived.update({str(PROP_SUM), "%.2f" % W_DEFAULT_DIALECT, "%.2f" % W_MAX_DIALECT,
                    "%.2f" % W_DEFAULT_SHAPE, "%.2f" % W_MAX_SHAPE,
                    "%.2f" % W_DEFAULT_ELEMENT, "%.2f" % W_MAX_ELEMENT})
    derived.update({str(DIAL_CAND), str(DIAL_HIT)})
    for v in _ST.values():
        derived.add(str(v))              # 1223
        derived.add(_n(v))               # 1,223（token 已去逗号，两种都收）
    seen = set()
    for r in ROWS:
        for t in _tokens(_row_text(r)):
            seen.add(t)
            if t in derived or t in FREE_NUM:
                continue
            fails.append("%s 行出现无主数字「%s」（来自常数，或进 FREE_NUM 写清出处）" % (r["key"], t))

    # 4) FREE_NUM 不许有过期条目（写了却没人用，说明表已经变了）
    for t, why in FREE_NUM.items():
        if not why:
            fails.append("FREE_NUM 里「%s」没写理由" % t)
        if t not in seen:
            fails.append("FREE_NUM 里的「%s」已经没人用（过期条目）" % t)
    return fails


def table() -> list:
    """给前端/报告用的纯数据结构（JSON 可序列化）。"""
    return [dict(r) for r in ROWS]


def explain() -> str:
    return ("口径总表共 %d 行：%d 行参与打分，%d 行只作提示。"
            "凡「只说明／不进分」的项，权重恒为 0——它们存在是为了让人看懂，不是为了算分。"
            % (len(ROWS), sum(1 for r in ROWS if r["use"].startswith("打分")),
               sum(1 for r in ROWS if "不进分" in r["use"] or "只说明" in r["use"] or r["use"].startswith("只提示"))))


if __name__ == "__main__":
    bad = check()
    print("口径总表自检：%s" % ("通过" if not bad else "%d 处不一致" % len(bad)))
    for b in bad:
        print("  ✗", b)
