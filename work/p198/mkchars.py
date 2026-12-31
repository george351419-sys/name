# -*- coding: utf-8 -*-
"""P198：把 8 个「在 3603 主表里有五行、且笔画/音韵齐」的池外字补进名池。

口径（与前几轮一致）：
- 五行、康熙/简体笔画、中古声母全部取自主表 字义路成品表_V1.5_3603字.csv / yinyun.csv / strokes.csv，不另造。
- 层与雅度是人工判定，按同部首义类锚定（与 P194 同法）。
- 只补「能算得出来」的：缺笔画或中古音韵的字（卉 倩 洵 炜 猗 琇 茵 菀 骁）一律挂起，不硬并。
- 词义不宜入名的 4 字（伯 则 庸 离）不进池，理由逐条写在 SKIP 里。
"""
import csv, os, io

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)

# 字: (层, 雅度, 部首号, 部首, 义类, 备注)
ADD = {
    "美": ("A", 4, 123, "羊", "容貌美", "常用美字；五行无定向（甘味属土，主表判 D）"),
    "青": ("A", 4, 174, "青", "色彩", "东方色；主表五行木（B 档升 A：网络清单高频，字义无歧义）"),
    "霏": ("A", 4, 173, "雨", "雨雪", "雨雪貌；五行水"),
    "木": ("B", 3, 75, "木", "树木", "本字入名偏物象，只放 B 档，不进机选"),
    "含": ("B", 3, 30, "口", "口部·其它", "动作字，无物类依托（主表判 D），B 档"),
    "吟": ("B", 3, 30, "口", "口部·其它", "声音义，主表判 D，B 档"),
    "自": ("B", 2, 132, "自", "自部·其它", "自指代词，取名偏弱，B 档慎用"),
    "因": ("B", 2, 31, "囗", "囗部·其它", "本义依就，取名偏弱，B 档慎用"),
}
SKIP_EVIDENCE = "卉 倩 洵 炜 猗 琇 茵 菀 骁".split()   # 缺康熙/简体笔画 或 缺中古声母
SKIP_MEANING = {"伯": "称谓字（伯仲），不宜作名", "则": "虚词性（法则/裁断）",
                "庸": "贬义（平庸）", "离": "离别义，取名禁忌"}

def app(path, row):
    seen = set()
    with open(path, encoding="utf-8-sig") as f:
        for r in csv.reader(f):
            if r: seen.add(r[0])
    if row[0] in seen:
        return False
    with open(path, "a", encoding="utf-8", newline="") as f:
        csv.writer(f).writerow(row)
    return True

n = 0
for ch, (tier, taste, rno, rad, sem, note) in ADD.items():
    src = "P198 人工判定（同部首义类锚定）"
    n += app("naming/data/taste.csv", [ch, tier, tier, tier, taste, "p198-human", note])
    app("naming/data/pool_tiers.csv", [ch, tier,
        {"S": "精挑：直接可入名", "A": "可用：读音与语义均可入名", "B": "慎用：偏物象/动作，只在优质字不足时兜底"}[tier], note])
    app("naming/data/radical.csv", [ch, rno, rad])
    app("naming/data/semclass.csv", [ch, rno, rad, sem, src])
print("补进", n, "字")
print("挂起（缺依据）", len(SKIP_EVIDENCE), "字：", " ".join(SKIP_EVIDENCE))
print("不进池（词义）", len(SKIP_MEANING), "字：", " ".join(SKIP_MEANING))
