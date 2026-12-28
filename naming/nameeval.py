# -*- coding: utf-8 -*-
"""五格·梅花（P139）：把用户指定的 NameEvaluation 那套算法搬进引擎。

来源：https://github.com/george351419-sys/NameEvaluation（app/lib/energyPoints.ts、
plumBlossom.ts、hexagrams.ts、namingSuggestion.ts、strokes.ts）。本文件是它的
Python 移植，表与公式逐条对着源码抄，没有「改得更合理」的地方。

这套算法与熊崎氏五格（本仓库 strokes.wuge）不是一回事，差别就在地格与总格：

    本套（NameEvaluation）          熊崎氏（strokes.wuge）
    天格 = 姓笔画                    天格 = 姓 + 1
    人格 = 名 + 字                   人格 = 姓末 + 名1
    地格 = 字（第二字）笔画          地格 = 名1 + 名2
    财格 = 姓 + 名 + 字              外格 = 名末 + 1
    灵格 = 生肖数                    总格 = 姓 + 名 + 字
    总格 = 姓 + 名 + 字 + 生肖数
    机缘宫 = 生肖 + 名 + 字

用户明确要求「天格地格用这一套」，所以进分的是本套；熊崎氏那一套只在
strokes.compare() 里留作口径对照，不进分。

打分口径（我们自己的换算，源码只给吉凶档，没给分）：
    大吉 1.00 / 吉 0.80 / 小吉 0.60 / 小凶 0.40 / 凶 0.20 / 大凶 0.00
    energy = 各能量点平均，plum = 本卦·互卦·变卦三阶段平均
    shape  = (energy + plum) / 2
这个换算是本文件的补充，无外部出处；它只影响「分数高低」，不影响「哪个吉哪个凶」。

父母姓相关的点（父亲/母亲/长辈/兄弟/姊妹/配偶/财帛宫/事业宫…）需要父母姓与父母生肖，
本引擎只有孩子姓与生辰，所以这些点一律跳过，不参与平均——**不是判成吉，是不算**。
实际参与的是 6 个点：天格、人格、地格、财格、灵格、总格，外加机缘宫 = 7 个。
（机缘宫只依赖生肖与名，不需要父母数据，所以留着。）
"""
from __future__ import annotations

import math
from typing import Dict, List, Optional

from .strokes import strokes as _strokes

# ── 基础表 ────────────────────────────────────────────────
TIAN_GAN = {1: "甲", 2: "乙", 3: "丙", 4: "丁", 5: "戊",
            6: "己", 7: "庚", 8: "辛", 9: "壬", 0: "癸"}
DI_ZHI = {1: "子", 2: "丑", 3: "寅", 4: "卯", 5: "辰", 6: "巳",
          7: "午", 8: "未", 9: "申", 10: "酉", 11: "戌", 0: "亥"}
DI_ZHI_WX = {"子": "水", "丑": "土", "寅": "木", "卯": "木",
             "辰": "土", "巳": "火", "午": "火", "未": "土",
             "申": "金", "酉": "金", "戌": "土", "亥": "水"}
SHENG = {"金": "水", "水": "木", "木": "火", "火": "土", "土": "金"}
KE = {"金": "木", "木": "土", "土": "水", "水": "火", "火": "金"}

ZODIAC_NUMBER = {"鼠": 1, "牛": 2, "虎": 3, "兔": 4, "龙": 5, "蛇": 6,
                 "马": 7, "羊": 8, "猴": 9, "鸡": 10, "狗": 11, "猪": 12}
ZODIAC_BY_ZHI = {"子": "鼠", "丑": "牛", "寅": "虎", "卯": "兔", "辰": "龙", "巳": "蛇",
                 "午": "马", "未": "羊", "申": "猴", "酉": "鸡", "戌": "狗", "亥": "猪"}

BAGUA_WX = {"乾": "金", "兑": "金", "离": "火", "震": "木",
            "巽": "木", "坎": "水", "艮": "土", "坤": "土"}
# BAGUA_LINES 存的是「从上到下」三爻：乾=111 兑=011 离=101 震=001 巽=110 坎=010 艮=100 坤=000
BAGUA_LINES = {"乾": (1, 1, 1), "兑": (0, 1, 1), "离": (1, 0, 1), "震": (0, 0, 1),
               "巽": (1, 1, 0), "坎": (0, 1, 0), "艮": (1, 0, 0), "坤": (0, 0, 0)}
REMAINDER_TO_BAGUA = {1: "乾", 2: "兑", 3: "离", 4: "震",
                      5: "巽", 6: "坎", 7: "艮", 0: "坤"}

HEXAGRAM_NAMES = {
    "乾乾": "乾为天", "乾兑": "天泽履", "乾离": "天火同人", "乾震": "天雷无妄",
    "乾巽": "天风姤", "乾坎": "天水讼", "乾艮": "天山遁", "乾坤": "天地否",
    "兑乾": "泽天夬", "兑兑": "兑为泽", "兑离": "泽火革", "兑震": "泽雷随",
    "兑巽": "泽风大过", "兑坎": "泽水困", "兑艮": "泽山咸", "兑坤": "泽地萃",
    "离乾": "火天大有", "离兑": "火泽睽", "离离": "离为火", "离震": "火雷噬嗑",
    "离巽": "火风鼎", "离坎": "火水未济", "离艮": "火山旅", "离坤": "火地晋",
    "震乾": "雷天大壮", "震兑": "雷泽归妹", "震离": "雷火丰", "震震": "震为雷",
    "震巽": "雷风恒", "震坎": "雷水解", "震艮": "雷山小过", "震坤": "雷地豫",
    "巽乾": "风天小畜", "巽兑": "风泽中孚", "巽离": "风火家人", "巽震": "风雷益",
    "巽巽": "巽为风", "巽坎": "风水涣", "巽艮": "风山渐", "巽坤": "风地观",
    "坎乾": "水天需", "坎兑": "水泽节", "坎离": "水火既济", "坎震": "水雷屯",
    "坎巽": "水风井", "坎坎": "坎为水", "坎艮": "水山蹇", "坎坤": "水地比",
    "艮乾": "山天大畜", "艮兑": "山泽损", "艮离": "山火贲", "艮震": "山雷颐",
    "艮巽": "山风蛊", "艮坎": "山水蒙", "艮艮": "艮为山", "艮坤": "山地剥",
    "坤乾": "地天泰", "坤兑": "地泽临", "坤离": "地火明夷", "坤震": "地雷复",
    "坤巽": "地风升", "坤坎": "地水师", "坤艮": "地山谦", "坤坤": "坤为地",
}

BAGUA_TO_POSITION = {1: 6, 2: 7, 3: 9, 4: 3, 5: 4, 6: 1, 7: 8, 8: 2}

_NINE_STAR: Dict[str, tuple] = {}
for _code in ("14", "41", "67", "76", "28", "82", "39", "93"):
    _NINE_STAR[_code] = ("生气", "木", "吉")
for _code in ("19", "91", "78", "87", "34", "43", "26", "62"):
    _NINE_STAR[_code] = ("延年", "金", "吉")
for _code in ("13", "31", "86", "68", "72", "27", "49", "94"):
    _NINE_STAR[_code] = ("天医", "土", "吉")
for _code in ("11", "22", "33", "44", "55", "66", "77", "88", "99"):
    _NINE_STAR[_code] = ("伏位", "木", "吉")
for _code in ("17", "71", "98", "89", "46", "64", "32", "23"):
    _NINE_STAR[_code] = ("祸害", "土", "凶")
for _code in ("16", "61", "47", "74", "38", "83", "92", "29"):
    _NINE_STAR[_code] = ("六煞", "水", "凶")
for _code in ("18", "81", "79", "97", "36", "63", "42", "24"):
    _NINE_STAR[_code] = ("五鬼", "火", "凶")
for _code in ("12", "21", "69", "96", "84", "48", "37", "73"):
    _NINE_STAR[_code] = ("绝命", "金", "凶")

# 刑冲合害（步骤五）：key = 关键点地支 + 人格地支
DI_ZHI_RELATION = {}
_PAIRS = {
    "子丑": "六合（化土）", "子卯": "无礼之刑", "子辰": "半三合水", "子午": "相冲",
    "子未": "相害", "子亥": "半三会水",
    "丑寅": "同宫", "丑巳": "半三合金", "丑午": "相害", "丑未": "相冲",
    "丑戌": "半三刑", "丑亥": "拱会水",
    "寅卯": "半三会木", "寅巳": "相害", "寅午": "半三合火", "寅申": "相冲",
    "寅戌": "半三合火", "寅亥": "六合（化木）",
    "卯卯": "自刑", "卯辰": "相害", "卯酉": "相冲", "卯戌": "六合（化火）",
    "卯亥": "半三合木",
    "辰辰": "自刑", "辰巳": "同宫", "辰申": "半三合水", "辰酉": "六合（化金）",
    "辰戌": "相冲",
    "巳申": "六合（化水）", "巳酉": "半三合金", "巳亥": "相冲", "巳午": "半三会火",
    "午午": "自刑", "午未": "六合（化火土）", "午戌": "半三合火",
    "未申": "同宫", "未戌": "半三刑",
    "申酉": "半三会金", "申亥": "相害",
    "酉酉": "自刑", "酉戌": "相害",
    "戌亥": "同宫",
    "亥亥": "自刑",
}
for _k, _v in _PAIRS.items():
    DI_ZHI_RELATION[_k] = _v
    DI_ZHI_RELATION[_k[::-1]] = _v

RELATION_FORTUNE = {
    "体用比肩": ("大吉", "外界环境与命主亲密无间，相得益彰"),
    "用生体": ("吉", "外界环境主动帮助命主，左右逢源"),
    "体克用": ("小吉", "命主能克服外界环境的困难，迎难而上"),
    "体生用": ("凶", "外界环境消耗命主，能量耗散"),
    "用克体": ("大凶", "外界环境阻碍命主发展，困难重重"),
}

FORTUNE_SCORE = {"大吉": 1.0, "吉": 0.8, "小吉": 0.6, "小凶": 0.4, "凶": 0.2, "大凶": 0.0}

# ── P146：卦象本身的分级（新增第二轴）──────────────────────────────
# 依据：《周易》各卦卦辞里的断占辞，按「元吉/元亨利贞 > 亨 > 利·无咎·悔亡 > 厉·吝 > 凶」
# 五级归并；另外把传统「四大难卦」（水雷屯、坎为水、水山蹇、泽水困）直接压到「凶」级。
# 这张表是本引擎整理的，不是唯一分法——别家会给得不一样，报告里标了可核可改。
HEXA_GRADE_SCORE = {"大吉": 1.0, "吉": 0.8, "平": 0.6, "小凶": 0.4, "凶": 0.2}
HEXA_GRADE: Dict[str, str] = {
    "乾为天": "大吉", "坤为地": "大吉", "地天泰": "大吉", "地山谦": "大吉",
    "火天大有": "大吉", "风雷益": "大吉", "地风升": "大吉", "火风鼎": "大吉",
    "水雷屯": "小凶", "坎为水": "凶", "水山蹇": "凶", "泽水困": "凶",
    "天地否": "凶", "山地剥": "凶", "雷泽归妹": "凶",
    "天水讼": "小凶", "泽风大过": "小凶", "地火明夷": "小凶", "火泽睽": "小凶",
    "泽天夬": "小凶", "天风姤": "小凶", "雷山小过": "小凶", "火水未济": "小凶",
    "水天需": "吉", "水地比": "吉", "天火同人": "吉", "雷地豫": "吉",
    "泽雷随": "吉", "地泽临": "吉", "地雷复": "吉", "山天大畜": "吉",
    "离为火": "吉", "泽山咸": "吉", "雷风恒": "吉", "雷天大壮": "吉",
    "火地晋": "吉", "雷水解": "吉", "山泽损": "吉", "泽地萃": "吉",
    "泽火革": "吉", "风山渐": "吉", "雷火丰": "吉", "兑为泽": "吉",
    "风水涣": "吉", "风泽中孚": "吉",
    # 余下为中平（卦辞无明显吉凶偏向）：蒙、师、小畜、履、蛊、观、噬嗑、贲、无妄、颐、
    # 遁、家人、井、震、艮、旅、巽、节、既济 —— 表里不写就是「平」，免得漏一条就 KeyError。
}
# 四大难卦：生克再好也要封顶（用户点名要求）
HEXA_HARD = ("水雷屯", "坎为水", "水山蹇", "泽水困")
HARD_CAP = 0.55          # 难卦单卦最高分（= 再好也只能算到「小吉偏上」）
STAGE_KE = 0.70          # 单卦内：体用生克占 7
STAGE_GX = 0.30          # 单卦内：卦象吉凶占 3

# ── P146：81 数理吉凶（用户 2026-12-26 提供的《81吉凶数.xlsx》）─────────
SHU81: Dict[int, str] = {}
try:                                        # 表随包发布；读不到就整体不生效
    import csv as _csv, os as _os
    _p81 = _os.path.join(_os.path.dirname(__file__), "data", "shu81.csv")
    with open(_p81, encoding="utf-8") as _f:
        for _r in _csv.DictReader(_f):
            SHU81[int(_r["n"])] = _r["grade"].strip()
except Exception:                           # noqa: BLE001
    SHU81 = {}
SHU81_SCORE = {"吉": 1.0, "半吉半凶": 0.5, "凶": 0.0}


def shu81_of(n: int) -> dict:
    """数 → 81 数理一档（超过 81 的按传统「减 80 归位」循环）。"""
    if not SHU81 or not n:
        return {"n": n, "grade": "", "score": None}
    m = n
    while m > 81:
        m -= 80
    g = SHU81.get(m, "")
    return {"n": n, "idx": m, "grade": g, "score": SHU81_SCORE.get(g)}

# ── P146：拆分层三轴权重（用户指定）────────────────────────────────
SPLIT_DIGE_W = 0.25      # 地格（第二字）单独一轴
SPLIT_PLUM_W = 0.70      # 梅花易数（含卦象吉凶）
SPLIT_SHU81_W = 0.05     # 81 数理


def _r3(x: float) -> int:
    """千分位四舍五入成整数（floor(x*1000+0.5)）。

    P139：不用内置 round —— 它是银行家舍入，0.6835 会给出 0.683，而前端 Math.round 给 0.684，
    两端就会差 0.001。这里两端都换成同一个整数运算。
    """
    return int(math.floor(x * 1000 + 0.5))


# ── 工具 ──────────────────────────────────────────────────
def _dizhi(v: int) -> str:
    return DI_ZHI[v % 12]


def _bagua(v: int) -> int:
    r = v % 8
    return 8 if r == 0 else r


def _compare_wx(point_wx: str, ref_wx: str) -> str:
    """能量点地支五行 vs 人格地支五行（源码 compareWuXing，五档）。"""
    if point_wx == ref_wx:
        return "大吉"
    if SHENG[point_wx] == ref_wx:
        return "吉"
    if KE[ref_wx] == point_wx:
        return "小吉"
    if SHENG[ref_wx] == point_wx:
        return "小凶"
    if KE[point_wx] == ref_wx:
        return "大凶"
    return "吉"


def di_fortune(name_strokes: int, second_char_strokes: int) -> Optional[str]:
    """地格吉凶——与 energy_points() 里那个「地格」同一条算式（P160）。

    地格＝第二字笔画，跟人格（名+字）的支五行比五档。这里单独抽出来，是因为生成侧要在
    挑选候选时判它（地格大凶硬筛），不可能为了一个格把 7 个能量点全算一遍。
    两处必须同源：改这里就得改 energy_points，否则「筛的时候说不凶、卡上写大凶」。
    """
    if not name_strokes or name_strokes <= 0 or not second_char_strokes or second_char_strokes <= 0:
        return None
    return _compare_wx(DI_ZHI_WX[_dizhi(second_char_strokes)], DI_ZHI_WX[_dizhi(name_strokes)])


def _nine_star(point_bagua: int, ren_bagua: int):
    code = "%d%d" % (BAGUA_TO_POSITION[point_bagua], BAGUA_TO_POSITION[ren_bagua])
    return _NINE_STAR.get(code)


def _relation(body_wx: str, use_wx: str) -> str:
    if body_wx == use_wx:
        return "体用比肩"
    if SHENG[use_wx] == body_wx:
        return "用生体"
    if KE[body_wx] == use_wx:
        return "体克用"
    if KE[use_wx] == body_wx:
        return "用克体"
    if SHENG[body_wx] == use_wx:
        return "体生用"
    return "体用比肩"


def _hexagram(upper: str, lower: str) -> dict:
    return {"name": HEXAGRAM_NAMES.get(upper + lower, upper + lower),
            "upper": upper, "lower": lower}


def _all_lines(upper: str, lower: str) -> List[int]:
    lo, up = BAGUA_LINES[lower], BAGUA_LINES[upper]
    return [lo[2], lo[1], lo[0], up[2], up[1], up[0]]


def _bagua_by_lines(l3) -> str:
    for name, b in BAGUA_LINES.items():
        if b == tuple(l3):
            return name
    return "乾"


def _mutual(upper: str, lower: str) -> dict:
    a = _all_lines(upper, lower)
    ml = _bagua_by_lines([a[1], a[2], a[3]])
    mu = _bagua_by_lines([a[2], a[3], a[4]])
    return _hexagram(mu, ml)


def _changed(upper: str, lower: str, moving: int) -> dict:
    a = _all_lines(upper, lower)
    a[moving - 1] ^= 1
    cl = _bagua_by_lines(a[0:3])
    cu = _bagua_by_lines(a[3:6])
    return _hexagram(cu, cl)


def _stage(label: str, typ: str, hexa: dict, moving_in_upper: bool) -> dict:
    """一卦定分 = 7 成看体用生克 + 3 成看卦象本身；四大难卦再封顶。

    P146：用户指出只看生克太粗——「四大凶卦即使生克是好的也要扣分」。
    所以这里加第二轴：卦象（卦德）自己一档，再对难卦做硬封顶。
    """
    body = hexa["lower"] if moving_in_upper else hexa["upper"]
    use = hexa["upper"] if moving_in_upper else hexa["lower"]
    rel = _relation(BAGUA_WX[body], BAGUA_WX[use])
    fortune, interp = RELATION_FORTUNE[rel]
    grade = HEXA_GRADE.get(hexa["name"], "平")
    ke_s = FORTUNE_SCORE[fortune]
    gx_s = HEXA_GRADE_SCORE[grade]
    sc = STAGE_KE * ke_s + STAGE_GX * gx_s
    hard = hexa["name"] in HEXA_HARD
    if hard:
        sc = min(sc, HARD_CAP)
    return {"stage": label, "type": typ, "hexagram": hexa["name"],
            "body": body, "use": use, "body_wx": BAGUA_WX[body], "use_wx": BAGUA_WX[use],
            "relation": rel, "fortune": fortune, "interpretation": interp,
            "hexa_grade": grade, "hexa_hard": hard,
            "ke_score": ke_s, "gx_score": gx_s, "stage_score": _r3(sc) / 1000}


# ── 主轴 ──────────────────────────────────────────────────
def plum(surname_strokes: int, name_strokes: int, zodiac_num: int) -> dict:
    """梅花易数：上卦 = 名+字，下卦 = 姓+名+字，动爻 = 生肖数 % 6。"""
    upper = REMAINDER_TO_BAGUA[(name_strokes) % 8]
    lower = REMAINDER_TO_BAGUA[(surname_strokes + name_strokes) % 8]
    yao = zodiac_num % 6
    yao = 6 if yao == 0 else yao
    in_upper = yao >= 4
    ben, mu, ch = _hexagram(upper, lower), _mutual(upper, lower), _changed(upper, lower, yao)
    stages = [_stage("早年", "本卦", ben, in_upper),
              _stage("中年", "互卦", mu, in_upper),
              _stage("晚年", "变卦", ch, in_upper)]
    s = sum(st["stage_score"] for st in stages) / 3.0
    return {"upper": upper, "lower": lower, "moving": yao,
            "stages": stages, "score": _r3(s) / 1000}


def energy_points(surname_strokes: int, name_strokes: int, second_char_strokes: int,
                  zodiac_num: int, fs_st: Optional[int] = None, ms_st: Optional[int] = None,
                  fz: Optional[str] = None, mz: Optional[str] = None,
                  sex: Optional[str] = None) -> dict:
    """能量点：核心格 1 份、配偶／事业宫各 1 份、天格与三项关系点 0.5 份；按份数加权平均。

    P176 起核心格（各 W_PT_CORE＝1 份）：人格 = 名+字；地格 = 第二字；财格 = 姓+名+字；
      灵格 = 生肖数；总格 = 姓+名+字+生肖数；机缘宫 = 生肖+名+字；财帛宫 = 父格+母格+名+字。
      天格（= 姓）从核心降为半份：它只沾姓、不沾名，不该和人格同权。
    配偶（= 母格+生肖）与事业宫（= 父格+母格+名+字+生肖）各 1 份，且不看性别都给满：
      女孩子「配偶」标为核心、「事业宫」标为同权 1 份；男孩子反过来。份数一样，只是标签不同。
    半份（W_PT_HALF＝0.5，要父母姓且都要有笔画才算，缺一个就整组不进分母）：
      天格、长辈（父格+母格）、异性缘（长辈+生肖）、情人（父格+生肖）。
    P179：「自己与孩子」按用户要求去掉（它要看孙辈属相，本系统没有）；
      「孩子与其朋友」＝孩子属相＋自己字，孩子属相就是出生年的地支序数，改为照算（0.5 份）。
      其中父格 = 父姓笔画+父生肖序数，母格同理（与 X 层 _scan_row 同一算式）。
    财帛宫／配偶／事业宫也要父母信息；没填时它们连分母都不进，只算 6 个核心 + 天格。
    """
    ren_dz = _dizhi(name_strokes)
    ren_dz_wx = DI_ZHI_WX[ren_dz]
    ren_bagua = _bagua(name_strokes)
    ren_star = _nine_star(ren_bagua, ren_bagua)
    ren_star_wx = ren_star[1] if ren_star else "木"
    fs_n, ms_n = parent_num(fs_st or 0, fz), parent_num(ms_st or 0, mz)
    # 「自己名」与「自己字」是两个不同的量：字＝第二字（＝地格），名＝名首（名+字 − 字）。
    m1_st = max(0, int(name_strokes) - int(second_char_strokes))
    female = str(sex or "").strip().lower() not in ("male", "m", "男", "男孩", "男宝")

    # (key, meaning, value, w, role, formula)　role: core / sexcore / one / half
    # P176：算式一律按用户给的那张「关系点计算表」写，前端同名函数逐字一致。
    items = [
        ("人格", "中年运势，六亲关系中代表自己", name_strokes, W_PT_CORE, "core", "名＋字"),
        ("地格", "晚年运势", second_char_strokes, W_PT_CORE, "core", "字（＝第二字）"),
        ("财格", "自己的财运", surname_strokes + name_strokes, W_PT_CORE, "core", "姓＋名＋字"),
        ("灵格", "与外界总体关系", zodiac_num, W_PT_CORE, "core", "出生年份（取出生年地支序数 1—12）"),
        ("总格", "总体运势", surname_strokes + name_strokes + zodiac_num, W_PT_CORE, "core", "姓＋名＋字＋属相"),
        ("机缘宫", "自己的机遇情况", zodiac_num + name_strokes, W_PT_CORE, "core", "属相＋名＋字"),
        ("天格", "早年运势（只沾姓，算半份）", surname_strokes, W_PT_HALF, "half", "姓"),
    ]
    if fs_n and ms_n:
        items += [
            ("财帛宫", "看财帛与家底", fs_n + ms_n + name_strokes, W_PT_CORE, "core",
             "父格＋母格＋名＋字"),
            ("配偶", "看婚姻（配偶宫）", ms_n + zodiac_num, W_PT_SEX,
             "sexcore" if female else "one", "母亲姓＋自己属相"),
            ("事业宫", "看事业与志向",
             fs_n + ms_n + name_strokes + zodiac_num, W_PT_SEX,
             "one" if female else "sexcore", "父格＋母格＋名＋字＋自己属相"),
            ("父亲", "看父亲的助力与缘分", fs_n, W_PT_HALF, "half", "父亲姓＋父亲属相"),
            ("母亲", "看母亲的助力与缘分", ms_n, W_PT_HALF, "half", "母亲姓＋母亲属相"),
            ("长辈", "看与长辈的缘分", fs_n + ms_n, W_PT_HALF, "half", "父亲姓＋母亲姓"),
            ("兄弟", "看兄弟（同性同辈）缘分", fs_n + m1_st, W_PT_HALF, "half", "父亲姓＋自己名"),
            ("姊妹", "看姊妹（异性同辈）缘分", ms_n + m1_st, W_PT_HALF, "half", "母亲姓＋自己名"),
            ("兄妹", "看兄弟姐妹整体缘分", fs_n + ms_n + m1_st, W_PT_HALF, "half",
             "父亲姓＋母亲姓＋自己名"),
            ("同事", "看同事、平辈的助力", zodiac_num + m1_st, W_PT_HALF, "half", "自己属相＋自己名"),
            ("儿子", "看儿子的缘分", fs_n + second_char_strokes, W_PT_HALF, "half", "父亲姓＋自己字"),
            ("女儿", "看女儿的缘分", ms_n + second_char_strokes, W_PT_HALF, "half", "母亲姓＋自己字"),
            ("长辈与子女", "看长辈对子女的照拂", fs_n + ms_n + second_char_strokes, W_PT_HALF, "half",
             "父亲姓＋母亲姓＋自己字"),
            ("异性缘", "看异性缘厚薄", fs_n + ms_n + zodiac_num, W_PT_HALF, "half",
             "父亲姓＋母亲姓＋自己属相"),
            ("情人", "看感情／桃花", fs_n + zodiac_num, W_PT_HALF, "half", "父亲姓＋自己属相"),
        ]
    # P179：「孩子与其朋友＝孩子属相＋自己字」现在能算了——孩子属相不用另外问，
    # 它就是输入端那个出生日期算出来的生肖（zodiac_num）。它只要名字与属相，不要父母信息，
    # 所以放在 if 之外，没填父母姓也照算。
    items.append(("孩子与其朋友", "看孩子与朋友的相处", zodiac_num + second_char_strokes,
                  W_PT_HALF, "half", "孩子属相＋自己字"))

    pts = []
    for key, meaning, value, w, role, formula in items:
        if value is None or value <= 0:
            continue
        dz = _dizhi(value)
        dz_wx = DI_ZHI_WX[dz]
        fortune = "大吉" if key == "人格" else _compare_wx(dz_wx, ren_dz_wx)
        relation = "无" if key == "人格" else DI_ZHI_RELATION.get(dz + ren_dz, "无")
        bg = _bagua(value)
        star = _nine_star(bg, ren_bagua)
        star_wx = star[1] if star else None
        star_fortune = ("大吉" if key == "人格" else _compare_wx(star_wx, ren_star_wx)) if star_wx else None
        pts.append({"key": key, "meaning": meaning, "value": value,
                    "dizhi": dz, "dizhi_wx": dz_wx, "fortune": fortune,
                    "relation": relation, "bagua": bg,
                    "star": star[0] if star else None, "star_wx": star_wx,
                    "star_fortune": star_fortune, "w": w, "role": role,
                    "formula": formula})

    den = sum(p["w"] for p in pts)
    s = (sum(FORTUNE_SCORE[p["fortune"]] * p["w"] for p in pts) / den) if den else 0.0
    return {"ren_dizhi": ren_dz, "ren_dizhi_wx": ren_dz_wx,
            "points": pts, "score": _r3(s) / 1000,
            "w_core": W_PT_CORE, "w_ext": W_PT_HALF, "w_sex": W_PT_SEX,
            "fs_n": fs_n or None, "ms_n": ms_n or None,
            "has_parent": bool(fs_n and ms_n), "sex": "female" if female else "male"}


def zodiac_of(stem_branch: str) -> Optional[int]:
    """从年柱（如「丙午」）取生肖数：午→马→7。"""
    if not stem_branch or len(stem_branch) < 2:
        return None
    z = ZODIAC_BY_ZHI.get(stem_branch[1])
    return ZODIAC_NUMBER.get(z) if z else None


# ── 笔画带扫描（P140）：源码 namingSuggestion.ts 的前半段 ──────────────────
# 源码是「给定姓，扫描 x = 名+字 的总笔画 1—12 → 取 top3 → 再取 top3+12 覆盖 1—24
# → 用梅花三卦再筛 top2」。本引擎原来只做了它的后半段（给定名字打分），这里补上前半段。
#
# 两处必须交代的口径差：
#   ① 源码扫描 9 个点（含配偶／财帛宫／事业宫），这三点要父母姓笔画 + 母亲生肖。
#      本引擎只有孩子姓与生辰，所以只能用 6 个点（天格／人格／财格／灵格／总格／机缘宫）。
#      → 同一盘算出来的「推荐带」可能与原作者站上给的不同，这是缺数据、不是算错。
#   ② 地格＝第二字笔画，扫描时 x 还没拆成「名」和「字」，所以地格在扫描层无法参与
#      （源码的扫描定义里也没有地格）。到了具体名字打分那一步，地格才补上。
SCAN_KEYS = ("天格", "人格", "财格", "灵格", "总格", "机缘宫")
# P181：配偶／财帛宫／事业宫**在 X 层是算的**（只要填了父姓母姓），不是「跳过」——
# 旧文案把它们写在 SCAN_SKIPPED 里，是 P131 的残留，会让人以为 X 分没吃父母信息。
SCAN_SKIPPED = ("地格", "兄弟", "姊妹", "兄妹", "同事", "儿子", "女儿",
                "长辈与子女", "孩子与其朋友", "父亲", "母亲")


# P176：能量点的份数——核心 6 点与财帛宫/配偶/事业宫各 1 份，其余关系点各 0.5 份。
# 与下面 X 层扫描的 W_CORE=2.0 / W_EXT=0.5 是同一套系数（一处口径，别分两处写）。
W_PT_CORE = 1.0     # P176：核心格（人格/地格/财格/灵格/总格/机缘宫/财帛宫）各 1 份
W_PT_EXT = 0.5      # 半份：天格、长辈、异性缘、情人
W_PT_SEX = 1.0      # 配偶与事业宫各 1 份（份数不看性别，只有标签不同）
W_PT_HALF = W_PT_EXT  # 半份的别名（天格/长辈/异性缘/情人）

# P147：X 层的三档权重（用户指定）
W_CORE = 1.0      # P178：核心点与关系点统一成「整份 1／半份 0.5」，与能量层同一套系数
W_EXT = 0.5       # 关系点各 0.5 份
W_NINE = 0.2      # 九星吉凶轴占总分 2 成


def _nine_of(v: int, ren_bagua: int, ren_star_wx: str) -> Optional[str]:
    """一个数 → 九星 → 与人格九星比五行（沿用 _compare_wx 五档）。"""
    st = _nine_star(_bagua(v), ren_bagua)
    if not st:
        return None
    return _compare_wx(st[1], ren_star_wx)


# P165：亲生肖 → 地支序数（子鼠 1 … 亥猪 12）。父格＝父姓笔画＋父生肖序数，母格同理。
# 前端 web/app.js 里有同名常量与同一条算式（模块级 ZOD_N），两边必须一致；
# 不填生肖时序数取 0，父格／母格就退回「纯姓笔画」，与旧版分数完全一致。
ZOD_NUM = {"鼠": 1, "牛": 2, "虎": 3, "兔": 4, "龙": 5, "蛇": 6,
           "马": 7, "羊": 8, "猴": 9, "鸡": 10, "狗": 11, "猪": 12}


def parent_num(strokes: int, zod: Optional[str]) -> int:
    """父格／母格：姓笔画 + 生肖序数（填了才算序数，没填＝0）。"""
    if not strokes:
        return 0
    return int(strokes) + ZOD_NUM.get((zod or "").strip(), 0)


def _scan_row(x: int, s_st: int, zn: int,
              fs_st: Optional[int] = None, ms_st: Optional[int] = None) -> dict:
    """X 层一行。

    P181：份数与能量层（energy_points）逐项对齐——这是用户上一轮点名要的「两层同一套系数」。
      整份（1）：人格／财格／灵格／总格／机缘宫／财帛宫／配偶／事业宫
      半份（0.5）：天格／长辈／异性缘／情人
    改之前 X 层是「天格也 1 份、财帛宫/配偶/事业宫只 0.5 份」，与能量层正好相反，
    同一个「份数」在两个层里含义不同；现在两层用的是同一张表（CORE_KEYS / HALF_KEYS）。
    再叠一条九星吉凶轴（每点的九星与人格九星比五行）占总分 0.2。
    关系点要父母姓：填了才算，没填就不进分母（不是算 0）。
    依赖「名首／末字」的关系点（兄弟／姊妹／儿子／女儿／同事／孩子与其朋友…）在 X 层
    还没拆名，算不了 —— 它们到拆分层／单名打分才补。
    """
    core = [("天格", s_st, W_EXT), ("人格", x, W_CORE), ("财格", s_st + x, W_CORE),
            ("灵格", zn, W_CORE), ("总格", s_st + x + zn, W_CORE), ("机缘宫", zn + x, W_CORE)]
    half = []
    if fs_st and ms_st:
        core += [("财帛宫", fs_st + ms_st + x, W_CORE), ("配偶", ms_st + zn, W_CORE),
                 ("事业宫", fs_st + ms_st + x + zn, W_CORE)]
        half += [("长辈", fs_st + ms_st, W_EXT), ("异性缘", fs_st + ms_st + zn, W_EXT),
                 ("情人", fs_st + zn, W_EXT)]
    defs, ext = core, half      # 留着给下文按老名字取（与 core/half 同一对象）
    ren_dz = _dizhi(x)
    ren_wx = DI_ZHI_WX[ren_dz]
    ren_bagua = _bagua(x)
    ren_star = _nine_star(ren_bagua, ren_bagua)
    ren_star_wx = ren_star[1] if ren_star else "木"

    fc: Dict[str, int] = {}
    pts = []
    num = den = 0.0
    for key, v, w in core + half:
        f = "大吉" if key == "人格" else _compare_wx(DI_ZHI_WX[_dizhi(v)], ren_wx)
        nf = "大吉" if key == "人格" else _nine_of(v, ren_bagua, ren_star_wx)
        fc[f] = fc.get(f, 0) + 1
        num += w * FORTUNE_SCORE[f]
        den += w
        pts.append({"key": key, "value": v, "fortune": f, "w": w, "nine": nf})
    w5 = num / den if den else 0.0
    n9s = [FORTUNE_SCORE[p["nine"]] for p in pts if p["nine"]]
    n9 = sum(n9s) / len(n9s) if n9s else w5
    sc = (1.0 - W_NINE) * w5 + W_NINE * n9
    return {"x": x, "points": pts, "fc": fc, "w5": _r3(w5) / 1000,
            "nine": _r3(n9) / 1000, "score": _r3(sc) / 1000}


def _sort_key(fc: Dict[str, int]) -> tuple:
    """源码 sortScore：凶数少 → 大凶少 → 大吉多 → 吉多 → 小吉多。"""
    g = lambda k: fc.get(k, 0)          # noqa: E731
    return (g("小凶") + g("凶") + g("大凶"), g("大凶"), -g("大吉"), -g("吉"), -g("小吉"))


def _top_n(items: list, n: int) -> List[int]:
    """源码 selectTopN：取前 n，第 n 名同分的一律带上（所以可能多于 n 个）。"""
    scored = sorted(items, key=lambda it: _sort_key(it["fc"]))
    out: List[int] = []
    for it in scored:
        if len(out) < n or _sort_key(it["fc"]) == _sort_key(scored[n - 1]["fc"]):
            out.append(it["x"])
        else:
            break
    return out


def recommend(surname_strokes: int, zodiac_num: int) -> dict:
    """返回「名+字 总笔画」的推荐带（1—24 里的若干个 x）与整张扫描表。

    recommended 是源码 Step 4 的产物（最多 2 个、并列会多）；top3 是 Step 2 的产物。
    """
    rows = [_scan_row(x, surname_strokes, zodiac_num) for x in range(1, 13)]
    top3 = _top_n(rows, 3)
    pc = []
    for x in top3:
        for y in (x, x + 12):
            pl = plum(surname_strokes, y, zodiac_num)
            fc: Dict[str, int] = {}
            for st in pl["stages"]:
                fc[st["fortune"]] = fc.get(st["fortune"], 0) + 1
            pc.append({"x": y, "plum": pl, "fc": fc})
    rec = _top_n(pc, 2)
    return {"ok": True, "surname_strokes": surname_strokes, "zodiac": zodiac_num,
            "rows": rows, "top3": top3,
            "plum_candidates": [{"x": c["x"], "score": c["plum"]["score"],
                                 "hex": [s["hexagram"] for s in c["plum"]["stages"]],
                                 "fc": c["fc"]} for c in pc],
            "recommended": rec,
            "scan_keys": list(SCAN_KEYS), "skipped": list(SCAN_SKIPPED)}


def score(surname: str, given: str, zodiac_num: Optional[int], mode: str = "kx",
          fs_st: Optional[int] = None, ms_st: Optional[int] = None,
          fz: Optional[str] = None, mz: Optional[str] = None,
          sex: Optional[str] = None) -> dict:
    """名+字 → 这套算法的分（0—1）与全部明细。

    zodiac_num 缺（没给生辰）时，灵格/总格/机缘宫/梅花动爻都算不了 —— 直接返回
    ok=False，由上层决定「不参与打分」还是「提示补生辰」，绝不悄悄按鼠年算。
    """
    chars = list(given)
    if len(chars) != 2:
        return {"ok": False, "why": "这套算法要求一个「名」一个「字」，单字名不适用"}
    miss = [c for c in [surname, *chars] if _strokes(c, mode) <= 0]
    if miss:
        return {"ok": False, "why": "缺笔画数据：" + "、".join(miss)}
    if not zodiac_num:
        return {"ok": False, "why": "这套算法要生肖（立春为界）才能算灵格、总格、机缘宫与动爻"}

    s_st = sum(_strokes(c, mode) for c in surname)
    g_st = sum(_strokes(c, mode) for c in chars)
    ep = energy_points(s_st, g_st, _strokes(chars[1], mode), zodiac_num,
                       fs_st=fs_st, ms_st=ms_st, fz=fz, mz=mz, sex=sex)
    pl = plum(s_st, g_st, zodiac_num)
    total = _r3((ep["score"] + pl["score"]) / 2.0) / 1000
    return {"ok": True, "score": total, "energy": ep, "plum": pl,
            "x": g_st, "surname_strokes": s_st, "mode": mode}


# ── P144：1—24 全扫，以及把 X 拆成「名 a ／ 字 b」────────────────────
# 原仓库（NameEvaluation）只扫 X=1…12，再用「前 3 与 +12」凑 6 个候选；
# 用户要求「先用 1—24 分别测算找最佳名+字总笔画，再用梅花找出名与字各自的笔画」，
# 所以这里把两层拆开：
#   scan24()      X 层：1…24 每个 X 算 6 个能量点（天/人/财/灵/总/机缘），按源码 sortScore 排序
#   split_of_x()  拆分层：X 固定，a+b=X（名 a 画、字 b 画），算 7 点（多一个「地格=字 b」）
#                 ＋整体梅花（上卦=X，下卦=姓+X，与源码一致）
#                 ＋分卦梅花（上卦=名 a，下卦=字 b）——**这一步原仓库没有**，是本次为「名/字各自笔画」新增，
#                  报告里会注明是引擎自定用法。
def scan24(surname_strokes: int, zodiac_num: int,
           fs_st: Optional[int] = None, ms_st: Optional[int] = None) -> List[dict]:
    return [_scan_row(x, surname_strokes, zodiac_num, fs_st, ms_st) for x in range(1, 25)]


def plum_ab(a: int, b: int, zodiac_num: int) -> dict:
    """分卦：上卦 = 名（a 画）、下卦 = 字（b 画）、动爻 = 生肖数。"""
    upper = REMAINDER_TO_BAGUA[a % 8]
    lower = REMAINDER_TO_BAGUA[b % 8]
    yao = zodiac_num % 6
    yao = 6 if yao == 0 else yao
    in_upper = yao >= 4
    ben, mu, ch = _hexagram(upper, lower), _mutual(upper, lower), _changed(upper, lower, yao)
    stages = [_stage("早年", "本卦", ben, in_upper),
              _stage("中年", "互卦", mu, in_upper),
              _stage("晚年", "变卦", ch, in_upper)]
    s = sum(st["stage_score"] for st in stages) / 3.0
    return {"upper": upper, "lower": lower, "moving": yao,
            "stages": stages, "score": _r3(s) / 1000}


def split_of_x(x: int, surname_strokes: int, zodiac_num: int) -> List[dict]:
    """把 X 拆成 (名 a, 字 b)。

    P146 改口径（用户指定）：X 一旦定住，天格（姓）、人格（＝X）、财格（姓+X）、灵格（生肖）、
    总格（姓+X+生肖）、机缘宫（生肖+X）**全部是常数**，唯一随拆分变的就是地格＝b。
    所以再拿 7 点平均去比「谁的拆分更好」，等于 6 个常数把差别稀释成 1/7——没有区分度。
    改成三轴：

        拆分分 = 0.25 × 地格（b 与人格 X 的五行关系）
               + 0.70 × 分卦梅花（三卦：7 成生克 + 3 成卦象，难卦封顶）
               + 0.05 × 81 数理（地格数 b 的吉凶档）

    energy 字段仍返回 7 点平均，供报告对照，但**不再进这一层的分**。
    """
    ren_wx = DI_ZHI_WX[_dizhi(x)]
    out = []
    for a in range(1, x):
        b = x - a
        if b < 1:
            continue
        ep = energy_points(surname_strokes, x, b, zodiac_num)
        di_wx = DI_ZHI_WX[_dizhi(b)]
        # P147：地格与人格之间的刑冲合害优先于五行档（用户指定：合＝吉、刑＝大凶、冲＝大凶、害＝小凶）
        di_rel = DI_ZHI_RELATION.get(_dizhi(b) + _dizhi(x), "无")
        if "六合" in di_rel:
            di_grade, di_score = "大吉（六合）", 1.0
        elif "半三合" in di_rel or "半三会" in di_rel or "拱会" in di_rel:
            di_grade, di_score = "吉（半合）", 0.8
        elif "同宫" in di_rel:
            di_grade, di_score = "吉（同宫）", 0.8
        elif "冲" in di_rel:
            di_grade, di_score = "大凶（冲）", 0.0
        elif "刑" in di_rel:
            di_grade, di_score = "大凶（刑）", 0.0
        elif "害" in di_rel:
            di_grade, di_score = "小凶（害）", 0.4
        else:
            di_grade = "大吉" if b == x else _compare_wx(di_wx, ren_wx)
            di_score = FORTUNE_SCORE[di_grade]
        pa = plum_ab(a, b, zodiac_num)
        s81 = shu81_of(b)
        sc = (SPLIT_DIGE_W * di_score + SPLIT_PLUM_W * pa["score"]
              + SPLIT_SHU81_W * (s81["score"] if s81["score"] is not None else 0.5))
        out.append({"a": a, "b": b, "x": x,
                    "energy": ep["score"], "plum_ab": pa["score"],
                    "dige": di_score, "dige_grade": di_grade, "dige_rel": di_rel,
                    "dige_dizhi": _dizhi(b),
                    "dige_wx": di_wx, "shu81": s81,
                    "plum_ab_top": pa["stages"][1]["hexagram"], "plum_ab_hex": pa["upper"] + pa["lower"],
                    "plum_ab_stages": pa["stages"],
                    "score": _r3(sc) / 1000})
    out.sort(key=lambda r: (-r["score"], r["a"]))
    return out


def recommend2(surname_strokes: int, zodiac_num: int, top_x: int = 2,
               per_x: int = 2, fs_st: Optional[int] = None,
               ms_st: Optional[int] = None) -> dict:
    """两层推荐：X 层取前 top_x（并列带上），每个 X 取拆分层前 per_x（并列带上）。"""
    rows = scan24(surname_strokes, zodiac_num, fs_st, ms_st)
    xs = _top_n(rows, top_x)
    pairs, detail = [], []
    for x in xs:
        sp = split_of_x(x, surname_strokes, zodiac_num)
        if not sp:
            continue
        cut = sp[per_x - 1]["score"] if len(sp) >= per_x else sp[-1]["score"]
        best = [r for r in sp if r["score"] >= cut][:6]
        detail.append({"x": x, "x_score": next(r["score"] for r in rows if r["x"] == x),
                       "splits": best, "all": len(sp)})
        for r in best:
            pairs.append((r["a"], r["b"]))
    # 去重保持顺序
    seen, uniq = set(), []
    for p in pairs:
        if p not in seen:
            seen.add(p); uniq.append(p)
    return {"ok": True, "surname_strokes": surname_strokes, "zodiac": zodiac_num,
            "rows": rows, "xs": xs, "pairs": uniq, "detail": detail,
            "scan_keys": list(SCAN_KEYS), "skipped": list(SCAN_SKIPPED)}

# ── P154：X 层只扫 1—12，再把前三名展开 X／X+12／X+24 ─────────────────────
# 用户的观察（正确）：X 与 X+12 在多数项上结果一样——地支循环 12、五行循环 12、
# 三才／九星按 8 循环、81 数理按 81 循环，所以「+12」真正变的是
# **梅花上卦（X%8）** 与 **81 数理（X%81）**，其余全是同一个地支。
# 既然两者同余，扫 1—24 就是白扫一遍：只扫 1—12，再把前三名各扩成三档
# （X、X+12、X+24），对这九个 X 重算「梅花＋81」，然后拆 a+b、按三轴打分，
# 汇总取前 n 组笔画组合去组字——多样性来自「十组不同笔画」而不是「一个 X 硬撑」。
X_EXPAND = (0, 12, 24)
X_BASE_W, X_PLUM_W, X_SHU81_W = 0.55, 0.30, 0.15   # X 层复算：六点＋九星 0.55／梅花 0.30／81 数理 0.15
DEFAULT_N_PAIRS = 10


def x_recheck(y: int, s_st: int, zn: int) -> dict:
    """X 层复算：把 1—12 里筛出来的 X 扩到 X／X+12／X+24 后重算分。

    六点＋九星那条（_scan_row）占 0.55，它随 +12 几乎不变（地支同余）；
    梅花（上卦 = y%8）占 0.30、81 数理（人格数 y）占 0.15——这两条才会真的变。
    """
    base = _scan_row(y, s_st, zn)
    pl = plum(s_st, y, zn)
    s81 = shu81_of(y)
    s81v = s81["score"] if s81["score"] is not None else 0.5
    sc = X_BASE_W * base["score"] + X_PLUM_W * pl["score"] + X_SHU81_W * s81v
    return {"x": y, "score": _r3(sc) / 1000, "base": base["score"],
            "plum": pl["score"], "plum_hex": [st["hexagram"] for st in pl["stages"]],
            "shu81": s81v, "shu81_grade": s81.get("grade")}


def recommend3(surname_strokes: int, zodiac_num: int, top_x: int = 3,
               n_pairs: int = DEFAULT_N_PAIRS, fs_st: Optional[int] = None,
               ms_st: Optional[int] = None, lo: int = 2, hi: int = 24) -> dict:
    """1—12 初筛 → 前三名扩成 X／X+12／X+24 → 重算梅花与 81 → 拆 a+b → 取前 n 组笔画。

    lo／hi：单字可用笔画区间（默认 2—24，字库里 1 画没有字、25 画只有 3 个字）。
    组字时再去掉池子里真的凑不出的组合，所以这里只做粗筛。
    每个 X 最多出 2 组（不够 10 组时放宽到 3 组），否则一个高分 X 会把 10 个名额吃满，
    十组笔画全挤在同一对相近数字上，多样性反而更差。
    """
    rows = [_scan_row(x, surname_strokes, zodiac_num, fs_st, ms_st) for x in range(1, 13)]
    xs12 = _top_n(rows, top_x)
    base_of = {r["x"]: r["score"] for r in rows}
    expanded = []
    for x in xs12:
        for d in X_EXPAND:
            y = x + d
            if y < 1 or y > 48:
                continue
            r = x_recheck(y, surname_strokes, zodiac_num)
            r["x12"] = x
            r["delta"] = d
            r["x_score"] = base_of.get(x)
            expanded.append(r)
    expanded.sort(key=lambda r: (-r["score"], r["x"]))
    pool = []
    for c in expanded:
        sp = split_of_x(c["x"], surname_strokes, zodiac_num)
        sp = [r for r in sp if lo <= r["a"] <= hi and lo <= r["b"] <= hi]
        for i, r in enumerate(sp[:6]):
            pool.append({"a": r["a"], "b": r["b"], "x": c["x"], "x_score": c["score"],
                         "rank_in_x": i, "score": r["score"], "dige": r["dige"],
                         "dige_grade": r["dige_grade"], "dige_rel": r["dige_rel"],
                         "plum_ab": r["plum_ab"], "plum_ab_hex": r["plum_ab_hex"],
                         "shu81": (r["shu81"] or {}).get("grade"),
                         "shu81_score": (r["shu81"] or {}).get("score")})
    pool.sort(key=lambda r: (-r["score"], r["a"]))
    pairs, detail = [], []
    for cap in (2, 3, 6):
        per_x: Dict[int, int] = {}
        for r in detail:
            per_x[r["x"]] = per_x.get(r["x"], 0) + 1
        for r in pool:
            if len(pairs) >= n_pairs:
                break
            if (r["a"], r["b"]) in pairs:
                continue
            if per_x.get(r["x"], 0) >= cap:
                continue
            pairs.append((r["a"], r["b"]))
            detail.append(r)
            per_x[r["x"]] = per_x.get(r["x"], 0) + 1
        if len(pairs) >= n_pairs:
            break
    xs = []
    for a, b in pairs:
        if a + b not in xs:
            xs.append(a + b)
    return {"ok": True, "surname_strokes": surname_strokes, "zodiac": zodiac_num,
            "rows": rows, "xs12": xs12, "expanded": expanded, "xs": xs,
            "pairs": pairs, "detail": detail, "n_pairs": n_pairs,
            "scan_keys": list(SCAN_KEYS), "skipped": list(SCAN_SKIPPED)}
