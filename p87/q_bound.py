# -*- coding: utf-8 -*-
"""P87：q（这一代取单字名的比例）——从官方数字里推出一个**有出处**的上界。

为什么能做：2021 年报告公布了新生儿女/男 **top10 的名字与绝对人数**（我们存在
given_anchor.csv，20 行实测）。这 20 个名字**全是双字名，一个单字名都没有**。

榜单是按人数排的，所以：任何没上榜的名字，人数一定低于该性别的第 10 名门槛 T_g。
若单字名「字 x」当年有 N_g·q·U_x 人（U_x 为该字用字占比），且这个数 ≥ T_g，
它就**必须**出现在 top10 里。既然没出现，就有：

    q < T_g / (N_g · U_max)        （取最热的字 U_max 当最坏情况）

U_max 取名池里用字占比最高的字（泽 0.020）。男榜更紧，女榜更松，两者都要满足，
所以取**更松的那个**当上界（宁可宽，不漏报重名）。

下界：官方数据给不出来——单字名若都用冷字，人数低于门槛就永远不登榜，
任何 q 都不与数据冲突。所以下界只能保留常识带 0.03，并明写「无出处」。

用法：PYTHONPATH=. python3 work/p87/q_bound.py [--check]
产物：naming/data/q_bound.json
"""
import csv
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)

BIRTHS_2021 = 10_620_000          # 国家统计局：2021 年出生人口 1,062 万
SEX_RATIO_M = 111.9               # 2021 年出生人口性别比（男/女）
OUT = os.path.join("naming", "data", "q_bound.json")


def main(check_only=False):
    rows = [r for r in csv.DictReader(open("naming/data/given_anchor.csv", encoding="utf-8-sig"))
            if r["口径"].startswith("新生儿")]
    singles = [r for r in rows if len(r["名字"]) == 1]
    assert not singles, "新生儿榜里出现了单字名，推导前提变了：%s" % singles

    thr = {}
    for r in rows:
        thr[r["性别"]] = min(thr.get(r["性别"], 10 ** 9), int(float(r["人数"])))
    # 性别比 111.9 表示 男:女 = 111.9:100，男占比 = R/(R+100)
    n_m = BIRTHS_2021 * SEX_RATIO_M / (SEX_RATIO_M + 100)
    n_f = BIRTHS_2021 - n_m

    # U_max：名池里用字占比最高的字
    from naming.duplication import u_char
    from naming.rarity import scarce
    pool = [r["字"] for r in csv.DictReader(open("naming/data/taste.csv", encoding="utf-8-sig"))]
    umax, umax_ch = 0.0, ""
    for c in pool:
        u = u_char(c, scarce(c))[0]
        if u > umax:
            umax, umax_ch = u, c

    b_m = thr["男"] / (n_m * umax)
    b_f = thr["女"] / (n_f * umax)
    hi = max(b_m, b_f)                     # 取更松的一侧：宁可宽，不漏报
    import math
    hi_round = math.ceil(hi * 100) / 100   # 向上取到 0.01，绝不把上界说小
    data = {
        "q_hi": hi_round, "q_lo": 0.03,
        "detail": {
            "男": {"threshold": thr["男"], "births": round(n_m), "bound": round(b_m, 5)},
            "女": {"threshold": thr["女"], "births": round(n_f), "bound": round(b_f, 5)},
        },
        "umax": round(umax, 6), "umax_ch": umax_ch,
        "births2021": BIRTHS_2021, "sex_ratio": SEX_RATIO_M,
        "why": ("2021 年新生儿女/男 top10（共 20 个名字）全是双字名，无一个单字名；"
                "榜单按人数排，所以任何单字名都低于该性别第 10 名门槛。"
                "q < 门槛 / (出生数 × 最热字用字占比)，男 %.1f%%、女 %.1f%%，取更松的一侧。"
                % (b_m * 100, b_f * 100)),
        "lo_why": "下界官方给不出：单字名若都用冷字，人数低于门槛就永不登榜，任何 q 都不与数据冲突",
    }
    s = json.dumps(data, ensure_ascii=False, indent=1)
    if check_only:
        old = open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else ""
        assert old.strip() == s.strip(), "q_bound.json 已过期：重跑 python3 work/p87/q_bound.py"
        print("q 上界留档：与推导一致（q ≤ %.2f，男 %.3f%%／女 %.3f%%）"
              % (hi_round, b_m * 100, b_f * 100))
        return data
    open(OUT, "w", encoding="utf-8").write(s)
    print("写出 %s：q ∈ [0.03, %.2f]" % (OUT, hi_round))
    print("  男：门槛 %d 人/年，出生 %d，U_max(%.3f) → q < %.2f%%"
          % (thr["男"], round(n_m), umax, b_m * 100))
    print("  女：门槛 %d 人/年，出生 %d，U_max(%.3f) → q < %.2f%%"
          % (thr["女"], round(n_f), umax, b_f * 100))
    print("  取更松的一侧 → 上界 %.2f" % hi_round)
    return data


if __name__ == "__main__":
    main(check_only="--check" in sys.argv)
