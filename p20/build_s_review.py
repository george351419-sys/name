# -*- coding: utf-8 -*-
"""P20 S 层精挑复核：把「可用性」从「雅度」里分出来，单独做一层门。

背景：P11 的层v2 = f(雅度)，雅度衡量的是「诗意」。实测发现 S 层里堆了一批
诗意够、但挂不到孩子名上的字 —— 陈文黛 / 陈文澹 / 陈文浣 / 陈露霜 / 陈沐涵 ×N，
一个姓氏下连着出 水部 30+ 字、雨部 8 字、玉部 33 字，精挑层就不「精挑」了。

做法：不动雅度（它是诗意分，也是 13% 的评分项），新增「层v3」＝可用性门：
  · 降级：偏旁超配（水/雨/玉/女）、生僻古奥、字感不宜 → A（仍可选，只是不进机选默认池）
  · 升级：A 层里雅度 3 分的常用正字 → S（这批字被压在 A 只是因为 P11 的「原层不是 S」）
理由逐字落到 naming/data/p20_review.csv，方便后面继续推翻。

输出：
  naming/data/taste.csv        增加 层v3 / 复核 两列
  naming/data/p20_review.csv   逐字动作与理由
"""
import csv, os
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)

# ---------- 1. 降级：S → A（可用性不够，不是诗意不够） ----------
DEMOTE = {}
def _d(chars, reason):
    for c in chars.split():
        assert c not in DEMOTE, c
        DEMOTE[c] = reason

# 水部超配：S 层原有 30+ 个 氵/水部字，同一个姓下会连着出 沐/润/涵/清/溪/潇/澄/澜
# 保留：沐 泽 涵 清 溪 湘 潇 澄 澜 浩 海 润 沁 淇 洁（14+1）
_d("淑 淳 湄 澹 沚 泉 泊 浚 浣 淡 淮 渊 渚 温 溢 溱", "水部超配（语义近义、字感偏冷）")
_d("汝 添 滋 津 溯", "水部超配（口语/生僻，字感弱）")
# 雨部：雪 霖 霞 雨 保留
_d("霓 霜 露", "雨部超配＋意象偏寒")
# 玉部器物：琳 瑶 瑾 璐 琦 琪 瑞 玥 瑜 珊 珍 琼 璇 瑛 瑄 璟 保留
_d("珮 琬 瑗 珪 璎 璋 瑰 珏 璨 珞 珠 环 瑟 璧", "玉部器物字（指物，不作德义）")
# 女部古奥／俗气：妍 婉 婷 娅 娜 妮 婧 婕 妙 媛 嫣 姝 妤 姿 保留
_d("娇 娟 娴 婳 婵 姮 娑 姗", "女部古奥或俗气")
# 生僻古奥：单看诗意很高，实际没人这么取名
_d("彧 蘅 荇 葳 藻 萼 榛 滟 滢 灏 骞 鹄 谌 谅 恂 悌 祜 祚 祉 缇 笺 楹 皎 晞 曙 岫",
   "生僻古奥（日常不用）")
# 字感偏寒／不宜入名
_d("凛 幽 苍 苔", "字感偏寒／不宜入名")
# 边界项：黛（青黑颜料、画眉）雅度 5，但字义指物且生僻，实测会在同一姓氏下反复进前排
_d("黛", "字义指物（青黑颜料）＋生僻")

# ---------- 2. 升级：A → S（雅度 3 的常用正字） ----------
PROMOTE = {}
def _p(chars, reason):
    for c in chars.split():
        assert c not in PROMOTE, c
        PROMOTE[c] = reason

_p("启 尚 川 帆 庭 时 果 柯 真 知 信 成 学 宏 闻 礼 华 健 唯 予",
   "A 层常用正字（高频、书写不怪、寓意正面）")
_p("培 磊 鼎 悟 典 廷 尧 允 豫 丰 义 汉 洪 均 玄 镜 冠 暖 亭",
   "A 层常用正字（高频、书写不怪、寓意正面）")

# ---------- 3. 读表、校验、写表 ----------
rows = list(csv.DictReader(open("naming/data/taste.csv", encoding="utf-8-sig")))
assert len(rows) == 1223, len(rows)
by = {r["字"]: r for r in rows}
assert len(by) == 1223

for c in DEMOTE:
    assert c in by, c
    assert by[c]["层v2"] == "S", (c, by[c]["层v2"])
for c in PROMOTE:
    assert c in by, c
    assert by[c]["层v2"] == "A", (c, by[c]["层v2"])

review = []
for c in sorted(DEMOTE):
    by[c]["层v3"] = "A"; by[c]["复核"] = "P20 降级：" + DEMOTE[c]
    review.append({"字": c, "原层v2": "S", "层v3": "A", "动作": "降级", "理由": DEMOTE[c],
                   "雅度": by[c]["雅度"]})
for c in sorted(PROMOTE):
    by[c]["层v3"] = "S"; by[c]["复核"] = "P20 升级：" + PROMOTE[c]
    review.append({"字": c, "原层v2": "A", "层v3": "S", "动作": "升级", "理由": PROMOTE[c],
                   "雅度": by[c]["雅度"]})
for r in rows:
    if "层v3" not in r or not r["层v3"]:
        r["层v3"] = r["层v2"]
        r["复核"] = ""

with open("naming/data/taste.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["字", "原层", "层v2", "层v3", "雅度", "来源", "复核"])
    w.writeheader()
    for r in rows:
        w.writerow({k: r.get(k, "") for k in w.fieldnames})

with open("naming/data/p20_review.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["字", "原层v2", "层v3", "动作", "理由", "雅度"])
    w.writeheader()
    for r in review:
        w.writerow(r)

c3 = Counter(r["层v3"] for r in rows)
c2 = Counter(r["层v2"] for r in rows)
print("层v2：", dict(c2))
print("层v3：", dict(c3))
print(f"降级 {len(DEMOTE)} 字，升级 {len(PROMOTE)} 字，净 {c3['S'] - c2['S']:+d}")
print("S 层剩余：", "".join(r["字"] for r in rows if r["层v3"] == "S"))
