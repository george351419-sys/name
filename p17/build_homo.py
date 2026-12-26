# -*- coding: utf-8 -*-
"""P17：同音族（同音节）占比表。

产物 naming/data/homophone.csv：字,音节,同音字数,同音占比

口径
- 音节 = 拼音去掉声调（子 zǐ / 梓 zǐ / 紫 zǐ 同族；ü 记作 v，避免与 u 混）
- 同音占比 = 该音节下**名池内**所有字的用字占比 U 之和
- U 与「同名/年」模型完全一致（热门 50 字按位次，其余按稀缺度）
- 只统计名池 1,223 字：池外的同音字（如「子」族里的「籽」「仔」）未计入，方向上是低估
"""
import csv, os, sys, unicodedata
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)
sys.path.insert(0, ROOT)

from naming.duplication import u_char          # noqa: E402
from naming.rarity import scarce                # noqa: E402


def syllable(py: str) -> str:
    """去声调、归一化：zǐ→zi，lüè→lve，r2→r（保底）。"""
    s = (py or "").strip().lower().replace("u:", "v")
    for a, b in {"ü": "v", "ǖ": "v", "ǘ": "v", "ǚ": "v", "ǜ": "v"}.items():   # ü 的带调形式要先换
        s = s.replace(a, b)
    s = unicodedata.normalize("NFD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = "".join(ch for ch in s if not ch.isdigit())
    return s


def main():
    rows = {}
    for r in csv.DictReader(open("字义路成品表_V1.4_3590字.csv", encoding="utf-8-sig")):
        rows[r["字"]] = r["拼音"]
    for r in csv.DictReader(open("naming/data/字义路补标_批7_13字.csv", encoding="utf-8-sig")):
        if r["字"] not in rows and r.get("拼音"):
            rows[r["字"]] = r["拼音"]

    pool = [r["字"] for r in csv.DictReader(open("naming/data/taste.csv", encoding="utf-8-sig"))]
    # 音节族按「成品表 3,590 字 ∪ 名池」算，避免「一」这类不在名池的常用字查不到族
    chars_all = list(dict.fromkeys(list(rows) + pool))
    fam = defaultdict(list)
    u = {}
    miss = []
    for ch in chars_all:
        py = rows.get(ch)
        if not py:
            miss.append(ch)
            continue
        u[ch] = u_char(ch, scarce(ch))[0]
        fam[syllable(py)].append(ch)

    total = defaultdict(float)
    for syl, chars in fam.items():
        total[syl] = sum(u[c] for c in chars)

    out = []
    for syl in sorted(fam):
        chars = sorted(fam[syl], key=lambda c: -u[c])
        for c in chars:
            out.append([c, syl, len(chars), round(total[syl], 6)])

    with open("naming/data/homophone.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["字", "音节", "同音字数", "同音占比"])
        w.writerows(out)

    big = sorted(total.items(), key=lambda kv: -kv[1])[:12]
    print("名池 %d 字 → %d 个音节，写出 %d 行；缺拼音 %d" % (len(u), len(fam), len(out), len(miss)))
    print("最大的音节族：" + "、".join("%s %.4f(%d字)" % (k, v, len(fam[k])) for k, v in big))
    for c in "子梓紫涵寒诗书舒淑萱轩欣馨":
        if c in u:
            print("  %s U=%.5f 族=%.5f ×%.2f" % (c, u[c], total[syllable(rows[c])], total[syllable(rows[c])] / u[c]))


if __name__ == "__main__":
    main()
