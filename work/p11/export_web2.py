# -*- coding: utf-8 -*-
"""导出纯前端数据集：全库 1,223 字（S/A/B 三层 + 雅度 5 级）+ 姓氏笔画 + 谐音词表。

与 v1 的差别：
- 从 S 池 397 字 → 全库 1,223 字，逐字带 tier（S 精挑／A 可用／B 慎用）与 taste（1—5）。
- 雅度来自 naming/data/taste.csv（P11 扩表：397 人工 v1 + 826 人工 v2，覆盖率 100%）。
"""
import csv, json, os
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)

from naming.strokes import strokes                       # noqa: E402
from naming.rarity import freq, scarce                   # noqa: E402
from naming.gender import FEM, MASC                      # noqa: E402
from naming.nameable import T1, T2                        # noqa: E402  P142：名感层名单
from naming.taboo import BAD_PINYIN, SURNAME_PY, POLYPHONES  # noqa: E402
from naming.duplication import u_char, surname_share, BIRTHS_DEFAULT  # noqa: E402

rows = {r["字"]: r for r in csv.DictReader(
    open("字义路成品表_V1.5_3603字.csv", encoding="utf-8-sig"))}
# 批7 补标（13 字）：P42 起已并入 V1.5 主表，这里保留为幂等兜底（setdefault 不会覆盖）
for r in csv.DictReader(open("naming/data/字义路补标_批7_13字.csv", encoding="utf-8-sig")):
    rows.setdefault(r["字"], dict(r, 位次="9999", 音韵五行="", 五音="", 粤拼="", 中古声母="", ))

# 批9（63 字，P166 扩池）：抖音起名高频但整批在 3603 主表之外的字。
# 同样 setdefault——将来若并入主表，这里不会覆盖主表值。
import glob as _glob9
_p9 = _glob9.glob("naming/data/字义路补标_批9_*字.csv")
if _p9:
    _n9 = 0
    for r in csv.DictReader(open(_p9[0], encoding="utf-8-sig")):
        if r["字"] not in rows:
            rows[r["字"]] = dict(r, 位次="9999", 音韵五行="", 五音="", 粤拼="", 中古声母="",
                                 数理五行康熙="", 数理五行简体="", 音韵证据等级="")
            _n9 += 1
    print("批9 补入", _n9, "字")

# 批10（5 字，P183 扩池）：桢 琰 窈 呦 铄。望/扶/琚 本来就在 3603 主表里，无需补。
# 同样 setdefault；康熙笔画在补标里已按部首画数锚定，导出侧直接用，不再查 strokes。
_p10 = _glob9.glob("naming/data/字义路补标_批10_*字.csv")
if _p10:
    _n10 = 0
    for r in csv.DictReader(open(_p10[0], encoding="utf-8-sig")):
        if r["字"] not in rows:
            rows[r["字"]] = dict(r, 位次="9999", 音韵五行="", 五音="", 粤拼="", 中古声母="",
                                 数理五行康熙="", 数理五行简体="", 音韵证据等级="")
            _n10 += 1
    print("批10 补入", _n10, "字")

# 批11（6 字，P194 扩池）：屹 榆 聆 苓 荞 郁。前 9 个池外字（叙 听 序 微 栖 灵 疏 眠 迟）本在 3603 主表里，只缺雅度层。
_p11 = _glob9.glob("naming/data/字义路补标_批11_*字.csv")
if _p11:
    _n11 = 0
    for r in csv.DictReader(open(_p11[0], encoding="utf-8-sig")):
        if r["字"] not in rows:
            rows[r["字"]] = dict(r, 位次="9999", 音韵五行="", 五音="", 粤拼="", 中古声母="",
                                 数理五行康熙="", 数理五行简体="", 音韵证据等级="")
            _n11 += 1
    print("批11 补入", _n11, "字")

# 批12（9 字，P198 扩池）：卉 倩 洵 炜 猗 琇 茵 菀 骁——按用户要求「依据不全也先放进来、备注写清」。
# 五行按《广韵》反切上字的五音归行推定，置信档 D（最低），导出侧只用来算分，不作强断。
_p12 = _glob9.glob("naming/data/字义路补标_批12_*字.csv")
if _p12:
    _n12 = 0
    for r in csv.DictReader(open(_p12[0], encoding="utf-8-sig")):
        if r["字"] not in rows:
            rows[r["字"]] = dict(r, 位次="9999", 音韵五行="", 五音="", 粤拼="", 中古声母="",
                                 数理五行康熙="", 数理五行简体="", 音韵证据等级="")
            _n12 += 1
    print("批12 补入", _n12, "字")


# 批7 补标的粤拼（Unihan kCantonese）与音韵路（V2.2 8105 表）缺失字段回填
def _fill_lang():
    import sys
    sys.path.insert(0, os.path.join(ROOT, "work/p7"))
    import build7

    def parse(path, field):
        out = {}
        for line in open(path, encoding="utf-8"):
            if line.startswith("#") or not line.strip():
                continue
            p = line.rstrip("\n").split("\t")
            if len(p) >= 3 and p[1] == field:
                out[int(p[0][2:], 16)] = p[2]
        return out

    U15 = "/tmp/u15/Unihan_Readings.txt"
    if os.path.exists(U15):
        cant = parse(U15, "kCantonese")
    else:                      # 无 Unihan 时退回已建好的方言表（等价，免得重下 15MB）
        cant = {}
        for r in csv.DictReader(open(os.path.join(ROOT, "naming/data/dialect.csv"), encoding="utf-8-sig")):
            if r["粤拼"]:
                cant[ord(r["字"])] = r["粤拼"]
    yy = {}
    p7 = os.path.join(ROOT, "work/p7_yy8105.csv")
    if os.path.exists(p7):
        for r in list(csv.reader(open(p7, encoding="utf-8")))[2:]:
            if len(r) > 9 and len(r[1]) == 1:
                yy[r[1]] = {"音韵五行": r[8].strip(), "五音": r[7].strip(),
                            "中古声母": r[4].strip(), "音韵证据等级": r[9].strip()}
    n1 = n2 = 0
    for ch, r in rows.items():
        if not r.get("粤拼"):
            v = cant.get(ord(ch))
            if v:
                r["粤拼"] = v.split()[0]
                r["方言来源"] = "unihan_batch7"
                n1 += 1
        if not r.get("音韵五行") and ch in yy:
            r.update(yy[ch])
            n2 += 1
    print("回填：粤拼", n1, "字｜音韵五行", n2, "字")


_fill_lang()

taste = {r["字"]: r for r in csv.DictReader(
    open("naming/data/taste.csv", encoding="utf-8-sig"))}
# P22 部首（语义簇），来自 Unihan kRSUnicode
import os as _os
_rad = {}
if _os.path.exists("naming/data/radical.csv"):
    for _r in csv.DictReader(open("naming/data/radical.csv", encoding="utf-8-sig")):
        _k = _r["部首"]
        _rad[_r["字"]] = {"艸": "艹", "辵": "辶", "邑": "阝", "阜": "阝"}.get(_k, _k)
_sem = {}
if _os.path.exists("naming/data/semclass.csv"):
    for _r in csv.DictReader(open("naming/data/semclass.csv", encoding="utf-8-sig")):
        _sem[_r["字"]] = _r["义类"]
tiers = {r["字"]: r for r in csv.DictReader(
    open("naming/data/pool_tiers.csv", encoding="utf-8-sig"))}

POOL = sorted(taste, key=lambda ch: (int(rows[ch]["位次"]) if ch in rows else 9999))
from naming.scoring import tier_of as _tier_of     # noqa: E402  P45：字质项要与引擎同源

SHU_LI = ["水", "木", "木", "火", "火", "土", "土", "金", "金", "水"]   # 尾数 0..9


def _sl(n: int) -> str:
    """数理五行（尾数法），与 naming/shuli81 同一口径。"""
    return SHU_LI[n % 10]


skip = [ch for ch in POOL if ch not in rows]
chars = []
for ch in POOL:
    r = rows.get(ch)
    if not r:
        continue
    t = taste[ch]
    chars.append({
        "c": ch, "p": r["拼音"], "w": r["五行值"], "g": r["置信档"],
        "kx": int(r["康熙笔画"] or 0), "cn": int(r["简体笔画"] or 0),
        "f": freq(ch), "s": round(scarce(ch), 3),
        "vw": r["音韵五行"], "v": r["五音"], "j": r["粤拼"],   # P43：音韵五行另给 vw——原来写成 "y" 被下面的义类覆盖掉了
        "b": ((r["依据"] or "")[:58] + ("…" if len(r["依据"] or "") > 58 else "")),
        # P101：让每个字的五行归属可追溯——字形路两个数理口径、音韵证据等级、口径标记
        # 批9 补标的行没有这两列（成品表外的字），按同一套尾数法现算，别留空
        # ——留空会让「三路五行」统计把新字算成缺一路，P101/P102 的数字就跟着假。
        "mw": ((r.get("数理五行康熙") or "").strip()
               or (_sl(int(r["康熙笔画"])) if int(r["康熙笔画"] or 0) else "")),
        "mn": ((r.get("数理五行简体") or "").strip()
               or (_sl(int(r["简体笔画"])) if int(r["简体笔画"] or 0) else "")),
        "vq": (r.get("音韵证据等级") or "").strip(), "sf": (r.get("口径标记") or "").strip(),
        "t": int(t["雅度"]), "l": (t.get("层v3") or t["层v2"]), "r": _rad.get(ch, ""), "y": _sem.get(ch, ""),
        "sh": round(u_char(ch, scarce(ch))[0], 6),
        "tf": _tier_of(ch),        # P45：名感分层 T1 .40／T2 .20／其它 .05（与引擎 tier_of 同源）
    })

SINGLE = ("李王张刘陈杨黄赵吴周徐孙马朱胡林郭何高罗郑梁谢宋唐许韩冯邓曹彭曾萧田董袁潘于蒋蔡余杜"
          "叶程苏魏吕丁任沈姚卢姜崔钟谭陆汪范金石廖贾夏韦付方邹熊白孟秦邱侯江尹薛闫段雷黎史龙陶贺"
          "顾毛郝龚邵万钱严覃武戴莫孔向汤常温康施文牛樊葛邢安齐易乔伍庞颜倪庄聂章鲁岳翟殷詹申欧耿"
          "关兰焦俞左柳甘祝包宁尚符舒阮柯纪梅童凌毕单季裴霍涂成苗谷盛曲翁冉骆蓝路游辛靳管柴蒙鲍华"
          "喻祁蒲房滕屈饶解牟艾尤阳时穆农司卓古吉缪简车项连芦麦褚娄窦戚岑景党宫费卜冷晏席卫米柏宗"
          "瞿桂全佟应臧闵苟邬边卞姬师和仇栾隋商刁沙荣巫寇桑郎甄丛仲虞敖巩明佘池查麻苑迟邝")
COMPOUND = ("欧阳 太史 端木 上官 司马 东方 独孤 南宫 万俟 闻人 夏侯 诸葛 尉迟 公羊 赫连 澹台 皇甫 "
            "宗政 濮阳 公冶 太叔 申屠 公孙 慕容 仲孙 钟离 长孙 宇文 司徒 鲜于 司空 闾丘 子车 亓官 "
            "司寇 巫马 公西 颛孙 壤驷 公良 漆雕 乐正 宰父 谷梁 拓跋 夹谷 轩辕 令狐 段干 百里 呼延 "
            "东郭 南门 羊舌 微生 梁丘 左丘 西门 第五 公乘 东里 仲长").split()

surnames, surname_char, missing = {}, {}, []
for s in list(SINGLE) + COMPOUND:
    per = [(c, strokes(c, "kx"), strokes(c, "cn")) for c in s]
    for c, kx, cn in per:
        if kx and cn:
            surname_char[c] = [kx, cn]
    if all(kx and cn for _, kx, cn in per):
        surnames[s] = [sum(x[1] for x in per), sum(x[2] for x in per)]
    else:
        missing.append(s)

cnt = Counter(c["l"] for c in chars)
# 辈分字备用表（P19）：名池外 23 字，只允许出现在家长指定的辈分位置
GENEX = {}
_gp = os.path.join(ROOT, "naming/data/gen_extra.csv")
if os.path.exists(_gp):
    _lib = __import__("naming.service", fromlist=["get_lib"]).get_lib()
    for r in csv.DictReader(open(_gp, encoding="utf-8-sig")):
        ch = r["字"]
        GENEX[ch] = [r["拼音"], r["五行值"], r["置信档"], int(r["康熙笔画"] or 0), int(r["简体笔画"] or 0),
                     freq(ch), round(scarce(ch), 3), r["音韵五行"], r["五音"], r["粤拼"],
                     ((r["依据"] or "")[:58] + ("…" if len(r["依据"] or "") > 58 else "")), 2,
                     round(u_char(ch, scarce(ch))[0], 6)]

# P65：版本号不再手写。以前这里固定是 "web-1.2"，于是页面/说明页说 1.55、数据集说自己 web-1.2，
# 一个工具连「自己是什么版本」都对不上。现在直接取引擎的 __version__，导出时一次性写进去。
from naming import __version__ as ENGINE_VER            # noqa: E402
from naming import dialect_cover                        # noqa: E402

_libp = __import__("naming.service", fromlist=["get_lib"]).get_lib()   # P142：可达性池子

# P166：三路五行的统计（几个字三路不同／音韵众数覆盖多少）以前是 report.js 里写死的历史数，
# 扩池后全错。现在由 p101/mkwx.py 的同一个 stats() 现算，随 data.js 走，页面只许引用这份。
import importlib.util as _ilu                                             # noqa: E402
_wspec = _ilu.spec_from_file_location("mkwx", os.path.join("work", "p101", "mkwx.py"))
_wm = _ilu.module_from_spec(_wspec)
_wspec.loader.exec_module(_wm)
_WS = _wm.stats({"chars": chars})
WX = {"n": _WS["n"], "three": _WS["trip"].get("三个都不同", 0),
      "same": _WS["trip"].get("全同", 0), "none": _WS["trip"].get("弃权", 0),
      "syl": _WS["syl"], "sylMulti": _WS["sylMulti"], "sylCov": _WS["sylCov"],
      "A": _WS["conf"].get("A", 0), "B": _WS["conf"].get("B", 0),
      "C": _WS["conf"].get("C", 0), "D": _WS["conf"].get("D", 0),
      "doubt": _WS["doubt"], "tailN": len(_WS["wt"])}

data = {"meta": {"ver": "v" + ENGINE_VER, "engine": ENGINE_VER, "pool": len(chars), "tier": dict(cnt),
                 "wx": WX,
                 "surname": len(surnames), "taste": "P11＋P166 扩表 %s 字（P166 补 63 个抖音高频字）" % format(len(POOL), ","),
                 # P73：方言覆盖随数据一起走，页面里引用的覆盖率就不会和表脱节
                 "cover": {"cantN": dialect_cover.stats()["cant"]["n"],
                           "cantPct": dialect_cover.stats()["cant"]["pct"],
                           "cantSrc": dialect_cover.stats()["cant"]["src"],
                           "yinN": dialect_cover.stats()["yinyun"]["n"],
                           "yinPct": dialect_cover.stats()["yinyun"]["pct"],
                           "yinMiss": dialect_cover.stats()["yinyun"]["miss"],
                           "poolN": dialect_cover.stats()["pool"],
                           "none": [x["name"] for x in dialect_cover.stats()["none"]],
                           # P74：不只说「有值」，还说「对过」。全量口径走 caliber 页，这里只带数
                           "chk": {k: dialect_cover.stats()["check"][k]
                                   for k in ("seed", "n", "ok", "multi", "judgeable", "rate", "src")},
                           # P75：音韵路也核了，随数据走
                           "yChk": {k: dialect_cover.stats()["ycheck"][k]
                                    for k in ("seed", "n", "ok", "judgeable", "rate", "src")}
                           | {"diff": len(dialect_cover.stats()["ycheck"]["diff"]),
                              "bad": len(dialect_cover.stats()["ycheck"]["bad"])},
                           # P80：报告/一页纸里要内联一小段「字段可信度」，
                           # 最坏影响这个数是权重算出来的，不许在 report.js 里手写一个 0.0079
                           "cred": {"impact": round(
                                        __import__("naming.caliber", fromlist=["x"]).weights(
                                            __import__("naming.caliber", fromlist=["x"]).W_DEFAULT_DIALECT
                                        )["shape"] * 0.10 / 3.0
                                        + __import__("naming.caliber", fromlist=["x"]).weights(
                                            __import__("naming.caliber", fromlist=["x"]).W_DEFAULT_DIALECT
                                        )["phonetic"] * 0.05, 6),
                                    "dualN": dialect_cover.stats()["dualchk"]["n"],
                                    "dualBad": dialect_cover.stats()["dualchk"]["bad"],
                                    "dualSeed": dialect_cover.stats()["dualchk"]["seed"]}}},
        "surnamePy": {k: v for k, v in ((r["字"], r["拼音"]) for r in rows.values())
                      if k in set("".join(list(SINGLE) + COMPOUND))},
        "taboo": dict(sorted(BAD_PINYIN.items(), key=lambda kv: -len(kv[0]))),
        # P137：复姓也要有拼音——此前只导单姓表（186 条），复姓在浏览器里 surnameBase 返回空串，
        # 音韵链退化成「只看名字两字」，连「姓+名」谐音校验都少了姓这一段。
        "surnameBase": dict(list(SURNAME_PY.items()) +
                            list(__import__("naming.taboo", fromlist=["COMPOUND_PY"]).COMPOUND_PY.items())),
        "surnameSyl": {k: v.split() for k, v in
                       __import__("naming.surname_py", fromlist=["table"]).table().items()},
        "poly": sorted(c for c in POLYPHONES if c in set(POOL)),
        "surShare": {s: round(surname_share(s), 6) for s in surnames},
        "births": BIRTHS_DEFAULT,
        # P37：字榜要**全量**导出。原来只导池内字，导致「一」「诺」这类池外常用字在浏览器里
        # 只拿到 0.0003 的兜底值（Python 侧是 0.0068），同音/年两头差了 20 倍以上。
        "hotRank": dict(__import__("naming.duplication", fromlist=["HOT_RANK"]).HOT_RANK.items()),
        "homo": {k: [[c, round(__import__("naming.duplication", fromlist=["u_of"]).u_of(c), 6)] for c in v]
                 for k, v in __import__("naming.duplication", fromlist=["_FAM"])._FAM.items()},
        "syl": {c: v[0] for c, v in __import__("naming.duplication", fromlist=["HOMO_TAB"]).HOMO_TAB.items()},
        "sylAll": __import__("naming.duplication", fromlist=["ALL_SYL_N"]).ALL_SYL_N,
        "t3cap": __import__("naming.duplication", fromlist=["T3_CAP"]).T3_CAP,
        # P86 单字名：q＝单字名占全部名字的比例（**假设值**，非官方数），band 是它的假设带
        # P87：band 的上界已从官方榜反推（q_bound.json），下界仍无出处——两条都要带着走
        "qSingle": {"q": __import__("naming.duplication", fromlist=["Q_SINGLE"]).Q_SINGLE,
                    "band": list(__import__("naming.duplication", fromlist=["Q_BAND"]).Q_BAND),
                    "src": "假设：官方未公布新生儿取单字名的比例",
                    "bound": __import__("naming.duplication", fromlist=["Q_SRC"]).Q_SRC},
        # P38 口径总表：单一事实源（前端与报告都从这里渲染，不许再手写第二份）
        "caliber": __import__("naming.caliber", fromlist=["table"]).table(),
        # P39 权重唯一事实源：八项比例（合 100）与方言默认值，前端与报告都从这里算，不再手写 0.40/0.13
        # P40 系统规模：名池/分层/义类/姓氏/辈分备用表，全部现算，页面与自检同源
        "stats": __import__("naming.caliber", fromlist=["stats"]).stats(),
        "prop": __import__("naming.caliber", fromlist=["PROP_PCT"]).PROP_PCT,
        "propSum": __import__("naming.caliber", fromlist=["PROP_SUM"]).PROP_SUM,
        "dialectW": __import__("naming.caliber", fromlist=["W_DEFAULT_DIALECT"]).W_DEFAULT_DIALECT,
        # P174：字形与五行契合两档的默认值/上限（前端滑杆与报告权重都读这里，不许前端手写 0.05/0.15）
        "shapeW": __import__("naming.caliber", fromlist=["W_DEFAULT_SHAPE"]).W_DEFAULT_SHAPE,
        "shapeMaxW": __import__("naming.caliber", fromlist=["W_MAX_SHAPE"]).W_MAX_SHAPE,
        "elementW": __import__("naming.caliber", fromlist=["W_DEFAULT_ELEMENT"]).W_DEFAULT_ELEMENT,
        "elementMaxW": __import__("naming.caliber", fromlist=["W_MAX_ELEMENT"]).W_MAX_ELEMENT,
        # P92：方言权重的「后果表」——滑杆拖到哪一档，撞忌讳音的名字大约掉几名。
        # 数字来自 work/p91/dial_sens.js 的实测（32 盘 757 候选），这里只做瘦身导出，不重算。
        # P93：姓氏在粤语里自带的雷（只提示、不扣分）。方言项只查名里的字，查不出「吴广德＝唔讲得」这一层。
        "surCant": __import__("naming.dialect", fromlist=["_SUR"])._SUR,
        "surCantRows": __import__("naming.dialect", fromlist=["surname_rows"]).surname_rows(),
        "dialSens": (lambda s: {"wds": s.get("wds") or [],
                                "plates": s.get("plates"), "candAll": s.get("candAll"),
                                "candWithHit": s.get("candWithHit"), "platesWithHit": s.get("platesWithHit"),
                                "agg": {("%.2f" % float(k)): {"dropAvg": v["hitDropAvg"], "dropMax": v["hitDropMax"],
                                                      "ov": v["top10OverlapAvg"]}
                                        for k, v in (s.get("agg") or {}).items()}})
        (__import__("naming.caliber", fromlist=["DIAL_SENS"]).DIAL_SENS),
        "prov": __import__("naming.duplication", fromlist=["PROV_RAW"]).PROV_RAW,
        "provMeta": __import__("naming.duplication", fromlist=["PROV_META"]).PROV_META,
        "provOther": {k: round(v, 4) for k, v in
                      {p: __import__("naming.duplication", fromlist=["_prov_factors"])._prov_factors(p)[1]
                       for p in __import__("naming.duplication", fromlist=["PROVS"]).PROVS}.items()},
        "anchorNb": {k: v["n"] for k, v in __import__("naming.duplication", fromlist=["NB_ANCHOR"]).NB_ANCHOR.items()},
        "anchorAa": {k: v["n"] for k, v in __import__("naming.duplication", fromlist=["AA_ANCHOR"]).AA_ANCHOR.items()},
        "anchorAaChar": __import__("naming.duplication", fromlist=["AA_CHAR"]).AA_CHAR,
        "anchorAaName": __import__("naming.duplication", fromlist=["AA_NAME10"]).AA_NAME10,
        "aaHomo": {k: [[c, r, n] for (c, r, n) in v]
                   for k, v in __import__("naming.duplication", fromlist=["AA_HOMO"]).AA_HOMO.items()},
        "genEx": GENEX,
        "chars": chars, "surnames": surnames, "surnameChar": surname_char,
        # P142：笔画带可达性用的池子＝名感层 T1/T2 且「可用于起名」的字（1,007 字）。
        # 只输出一份名单，页面照着数组合，避免两端各按各的池子各算一套数。
        "tier12": "|".join("".join(sorted(c.ch for c in _libp.chars
                                          if c.usable and c.tier == tk)) for tk in ("T1", "T2")),
        "fem": sorted(c for c in FEM if c in set(POOL)),
        "masc": sorted(c for c in MASC if c in set(POOL))}

p = "web/data.js"
with open(p, "w", encoding="utf-8") as f:
    f.write("window.DATA=" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n")
print("导出", p, round(os.path.getsize(p) / 1024, 1), "KB")
print("字", len(chars), "层", dict(cnt), "姓", len(surnames), "缺笔画姓", "".join(missing) or "无")
print("缺成品表行", "".join(skip) or "无")
