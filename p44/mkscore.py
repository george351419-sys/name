# -*- coding: utf-8 -*-
"""P44：综合分金标——把引擎对 18 个定点的「总分 + 每个维度分」冻结下来，
供 work/p44/compare_score.js 与前端 scoreOne 逐维度对账。

注意：这一轮**只对账、不强制相等**。前端与引擎在若干维度上本来就是两套定义
（覆盖、雅度、字质、中性惩罚），先把差多少量出来，再决定怎么收。

用法：PYTHONPATH=. python3 work/p44/mkscore.py
"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from naming.bazi_adapter import analyze          # noqa: E402
from naming.scoring import score                 # noqa: E402
from naming.service import get_lib               # noqa: E402

OUT = os.path.join(ROOT, "work/p44")
CHARTS = [
    {"id": "f_tz", "birth": "2026-12-21 10:00", "sex": "female", "lon": 121.47},
    {"id": "m_sh", "birth": "2026-05-20 08:30", "sex": "male", "lon": 121.47},
    {"id": "c_ok", "chart": "丙午 庚子 丙寅 癸巳", "sex": "female"},
]
CASES = [("李", "梅菡"), ("李", "仁爵"), ("陈", "潇川"), ("陈", "磊然"), ("张", "秀兰"), ("王", "思远"),
         ("李", "琳菡"), ("李", "荷玉"), ("李", "柔映"), ("陈", "馥珍"), ("王", "馨燕"), ("张", "春凤")]
DUP_W = 0.03      # P46：爆款降权已进 score()，金标必须带上它，否则又是两套账


def main():
    os.makedirs(OUT, exist_ok=True)
    lib = get_lib()
    cases = []
    for c in CHARTS:
        kw = {"sex": c["sex"]}
        if c.get("birth"):
            kw.update(birth=c["birth"], lon=c["lon"], truesun=True)
        else:
            kw.update(chart=c["chart"])
        p = analyze(**kw)
        for sn, gv in CASES:
            chars = [lib.by_ch[ch] for ch in gv]
            # 先按引擎真实门槛判一次（element < 0.5 即整名走忌 → 引擎直接不给分）
            kw = dict(surname=sn, lib=lib, dup_w=DUP_W, dup_mode="char")
            gate_sc = score(gv, chars, p, **kw)
            gated = gate_sc is None
            # 再把门槛放到最低，只为拿到分项做对账（分数本身不对外用）
            sc = gate_sc if gate_sc is not None else score(gv, chars, p, min_element=-1.0, **kw)
            if sc is None:
                cases.append({"chart": c["id"], "name": sn + gv, "skipped": True,
                              "why": "谐音/字库"})
                continue
            d = sc.detail
            cases.append({
                "chart": c["id"], "name": sn + gv, "surname": sn, "given": gv,
                "bazi": p.bazi, "favored": list(p.favored),
                "weights": {k: round(v, 4) for k, v in p.weights.items()},
                "gated": gated,
                "total": sc.score,
                "detail": {
                    "element": d["element"],
                    "element01": round((d["element"] + 1) / 2, 3), "coverage": d["coverage"],
                    "phonetic": d["phonetic"], "quality": d["quality"],
                    "style": d["style_fit"], "shape": d["shape"],
                    "rarity": d["rarity"]["comfort"] if isinstance(d["rarity"], dict) else d["rarity"],
                    "colloc": d["collocation"]["score"] if isinstance(d["collocation"], dict) else d["collocation"],
                    "dialect": d["dialect"]["score"],
                    "neutral_share": d["neutral_share"],
                    "dual": d["dual"]["ratio"],
                    "dup_pen": (d.get("dup_pen") or {}).get("penalty"),
                },
            })
    data = {"meta": {"version": __import__("naming").__version__, "cases": len(cases),
                     "dup_w": DUP_W, "dup_mode": "char"},
            "cases": cases}
    p = os.path.join(OUT, "score_golden.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    print("综合分金标写出：", p, f"（{len(cases)} 例）")
    for c in cases[:3]:
        if c.get("skipped"):
            print("  ", c["name"], "引擎判为不合格（谐音/忌）")
        else:
            print("  ", c["chart"], c["name"], c["total"], c["detail"])


if __name__ == "__main__":
    main()
