# -*- coding: utf-8 -*-
"""P44：区间双端核对的金标——同名区间、同音区间，由引擎现算，前端一个值不抄。

比三样（都只用引擎能独立算出的量，不做近似）：
  1. 同名区间（同龄尺，人/年）：iv.year 的上下界
  2. 同名的全龄尺（人，不是每年）：iv.all（没有就不给，缺数据 ≠ 给个宽区间）
  3. 同音区间（人/年）：sound_iv 的上下界

用法：PYTHONPATH=. python3 work/p44/mkiv.py
产物：work/p44/iv_golden.json
"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from naming.duplication import estimate, surname_share     # noqa: E402
from naming.rarity import scarce                            # noqa: E402

OUT = os.path.join(ROOT, "work/p44")

# 覆盖口径分支：新生儿榜实测(nb)、全龄榜实测(aa)、只命中全龄字(aa_char)、纯模型(model)
NAMES = [("陈", "沐清"), ("张", "伟"), ("陈", "爱梅"), ("陈", "秀兰"),
         ("陈", "仁馥"), ("王", "思远"), ("李", "梅菡"), ("陈", "潇川")]
PROVS = [None, "浙江", "广东"]


def main():
    os.makedirs(OUT, exist_ok=True)
    cases = []
    for sn, gv in NAMES:
        for pv in PROVS:
            d = estimate(sn + gv, sn, scarce_of=scarce, province=pv)
            iv = d["iv"]
            cases.append({
                "surname": sn, "given": gv, "prov": pv,
                "cohort": d["cohort"],
                "ss": round(surname_share(sn, pv), 8),
                "per_year": round(d["per_year"], 4),
                "year": [round(iv["year"][0], 3), round(iv["year"][1], 3)],
                "all": None if iv["all"] is None else [round(iv["all"][0], 1), round(iv["all"][1], 1)],
                "sound": [round(d["sound_lo"], 3), round(d["sound_hi"], 3)],
            })
    data = {"meta": {"version": __import__("naming").__version__, "cases": len(cases),
                     "names": len(NAMES), "provs": len(PROVS)},
            "cases": cases}
    p = os.path.join(OUT, "iv_golden.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    print(f"区间金标写出：{p}（{len(cases)} 例）")
    for c in cases[:3]:
        print("  ", c["surname"] + c["given"], c["prov"], c["cohort"],
              "year", c["year"], "all", c["all"], "sound", c["sound"])


if __name__ == "__main__":
    main()
