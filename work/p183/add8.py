# -*- coding: utf-8 -*-
"""P183：扩字池——把上一轮被挡在门外的 8 个字正式并入（望 扶 桢 琰 琚 窈 呦 铄）。

依据链（每个字都能查）：
- 康熙笔画：玉部按 5 画（`玫 9 / 琚 13 / 琪 13` 同一把尺）、手部按 4 画（`扶 8`）、
  木部 4 画、金部 8 画（简体 铄 10 → 康熙 鑠 23）、穴部 5 画、口部 3 画。
- 五行：沿用本项目 P15①/P28① 字形部首口径——玉部→金、木部→木、金部→金；
  抽象义与拟声不落五行 → 无定向（P6/P20）。不照抄外部起名站的「望属水/琰属火」，
  因为那套与本项目已标注的 玫/瑶/琪 会互相打脸；差口径会写在交付说明的「真话边界」里。
- 层与雅度：S 层（精挑）＋雅度 5，只有「呦」给 A 层 4 分（拟声词，入名要克制）。

幂等：重复跑不会写重复行；已有行（望/扶/琚 在成品表主表里）一律不覆盖。
"""
import csv
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
os.chdir(ROOT)

D = "naming/data"

# 字, 拼音, 五行, 置信档, 依据, 康熙, 简体, 部首号, 部首, 义类, 义类依据,
# 音韵五行, 五音, 中古声母, 雅度, 层v3
NEW = [
    ("桢", "zhēn", "木", "A", "《说文》卷六木部「剛木也」·木本/木质属木（P15①）", 13, 10,
     75, "木", "树木", "kw:tree", "金", "商·齿", "章", 5, "S"),
    ("琰", "yǎn", "金", "B", "《说文》卷一玉部「璧上起美色也」·P28① 玉石金", 13, 12,
     96, "玉", "美玉", "kw:jade", "土", "宫·喉", "以", 5, "S"),
    ("窈", "yǎo", "无定向", "D", "《说文》卷七穴部「深遠也」·幽深为抽象义，P6 无定向", 10, 10,
     116, "穴", "穴部·其它", "kw:cave", "土", "宫·喉", "影", 5, "S"),
    ("呦", "yōu", "无定向", "D", "《说文》卷二口部「鹿鳴也」·拟声，音声不落五行（P20）", 8, 8,
     30, "口", "口部·其它", "kw:mouth", "土", "宫·喉", "影", 4, "A"),
    ("铄", "shuò", "金", "A", "《说文》卷十四金部「銷金也」·金属冶炼属金", 23, 10,
     167, "金", "金部·其它", "kw:metal", "金", "商·齿", "書", 5, "S"),
]

# 望/扶/琚：成品表主表里已有（望 无定向 D、扶 无定向 D、琚 金 A，康熙 11/8/13），
# 缺的只是「宜名字表」与雅度层——这里只补层，不重写五行。
IN_MAIN = [("望", 5, "S"), ("扶", 5, "S"), ("琚", 5, "S")]


def _rows(path):
    return list(csv.DictReader(open(path, encoding="utf-8-sig")))


def _append(path, fields, recs):
    have = {r.get("字") for r in _rows(path)}
    add = [r for r in recs if r["字"] not in have]
    if not add:
        print(os.path.basename(path), "无需新增")
        return 0
    with open(path, "a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        for r in add:
            w.writerow({k: r.get(k, "") for k in fields})
    print(os.path.basename(path), "+%d" % len(add))
    return len(add)


# 1) 字义路补标 批10（引擎 charlib 按 glob 收，导出脚本按批号收）
p10 = os.path.join(D, "字义路补标_批10_5字.csv")
if not os.path.exists(p10):
    with open(p10, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["字", "拼音", "五行值", "置信档", "依据", "status", "康熙笔画", "简体笔画",
                    "来源批次", "口径标记"])
        for ch, py, wx, conf, why, kx, jx, _r, _rn, _sc, _sy, _yy, _wy, _sm, _t, _lv in NEW:
            w.writerow([ch, py, wx, conf, why, "approved", kx, jx,
                        "批10 池外字扩池（P183，8 字：望 扶 桢 琰 琚 窈 呦 铄；"
                        "其中 望/扶/琚 已在 V1.5 主表，只补 5 字）",
                        "P183 康熙笔画按部首画数锚定（玉部 5、手部 4、木 4、金 8、穴 5、口 3）"
                        "＋同部首五行众数（P15①/P28①）"])
    print("字义路补标_批10_5字.csv 新建")

# 2) 笔画
_append(os.path.join(D, "strokes.csv"), ["字", "康熙笔画", "简体笔画", "笔画来源"],
        [{"字": c, "康熙笔画": kx, "简体笔画": jx, "笔画来源": "本字"}
         for c, _py, _w, _cf, _wh, kx, jx, *_ in NEW])

# 3) 部首 / 义类
_append(os.path.join(D, "radical.csv"), ["字", "部首号", "部首"],
        [{"字": c, "部首号": rn, "部首": rd} for c, _py, _w, _cf, _wh, _kx, _jx, rn, rd, *_ in NEW])
_append(os.path.join(D, "semclass.csv"), ["字", "部首号", "部首", "义类", "依据"],
        [{"字": c, "部首号": rn, "部首": rd, "义类": sc, "依据": sy}
         for c, _py, _w, _cf, _wh, _kx, _jx, rn, rd, sc, sy, *_ in NEW])

# 4) 音韵路（五音由中古声母定：章/書=齿→商金，影/以=喉→宫土）
_append(os.path.join(D, "yinyun.csv"), ["字", "音韵五行", "五音", "中古声母", "音韵证据等级"],
        [{"字": c, "音韵五行": yy, "五音": wy, "中古声母": sm, "音韵证据等级": "部首锚定"}
         for c, _py, _w, _cf, _wh, _kx, _jx, _rn, _rd, _sc, _sy, yy, wy, sm, _t, _lv in NEW])

# 5) 同音密度：按表内同音节字数现算（不编数）
homo = _rows(os.path.join(D, "homophone.csv"))
tot = len(homo)
from collections import Counter
cnt = Counter(r["音节"] for r in homo)
PY_BASE = {"桢": "zhen", "琰": "yan", "窈": "yao", "呦": "you", "铄": "shuo"}
recs = []
for c, _py, _w, _cf, _wh, _kx, _jx, *_rest in NEW:
    syl = PY_BASE[c]
    n = cnt[syl] + 1
    recs.append({"字": c, "音节": syl, "同音字数": n, "同音占比": round(n / (tot + 1), 6)})
_append(os.path.join(D, "homophone.csv"), ["字", "音节", "同音字数", "同音占比"], recs)

# 6) 雅度层（taste.csv）
taste_new = [{"字": c, "原层": lv, "层v2": lv, "层v3": lv, "雅度": t,
              "来源": "human-p183", "复核": "P183 扩字池人工定层"}
             for c, _py, _w, _cf, _wh, _kx, _jx, _rn, _rd, _sc, _sy, _yy, _wy, _sm, t, lv in NEW]
taste_new += [{"字": c, "原层": lv, "层v2": lv, "层v3": lv, "雅度": t,
               "来源": "human-p183", "复核": "P183 主表已有字，补层"}
              for c, t, lv in IN_MAIN]
_append(os.path.join(D, "taste.csv"), ["字", "原层", "层v2", "层v3", "雅度", "来源", "复核"], taste_new)

# 7) 名池分层表
_append(os.path.join(D, "pool_tiers.csv"), ["字", "层", "判定", "备注"],
        [{"字": r["字"], "层": r["层v3"],
          "判定": ("精挑：直接可入名" if r["层v3"] == "S" else "次选：明确适合入名"),
          "备注": "P183 扩字池"} for r in taste_new])

print("done")
