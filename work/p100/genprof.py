"""P100：导出一份「与 kernel.js 返回同构」的 prof（含三派与时辰敏感度），供前端预览与自检。

核心理由：kernel.js 里 _run 拼出来的字段，离线也要能一模一样地拼一次，
否则预览图上看到的东西就没法证明它和线上是同一份逻辑。
"""
import json
import os
import sys

from naming.bazi_adapter import _load_core
from work.p100.sens import sens


def build(y, m, d, h, mi, sex):
    ab = _load_core()
    out = ab(y=y, m=m, d=d, h=h, minute=mi, sex=sex)
    fin = out.get("final_xiyong") or {}
    favored = list(fin.get("favored") or [])
    caution = [w for w in (fin.get("caution") or []) if w not in favored]
    disliked = [w for w in (fin.get("disliked") or []) if w not in favored]
    prim = fin.get("primary_wuxings") or ([favored[0]] if favored else [])
    pw = prim[0] if prim else ""
    if pw and pw in favored:
        favored = [pw] + [w for w in favored if w != pw]
    WX = ("木", "火", "土", "金", "水")
    weights = {w: 0.3 for w in WX}
    for i, w in enumerate(favored):
        weights[w] = (1.0, 0.8, 0.7)[i] if i < 3 else 0.7
    for w in caution:
        weights[w] = -0.4
    for w in disliked:
        weights[w] = -1.0
    meta = out.get("paipan_meta") or {}
    ws = out.get("wangshuai") or {}
    gj = out.get("geju") or {}
    th = out.get("tiaohou") or {}
    arb = out.get("arbitration") or {}
    return {
        "ok": True, "bazi": meta.get("八字", ""),
        "dayGan": out.get("day_gan", ""), "dayWx": out.get("day_wuxing", ""),
        "tag": ws.get("tag", ""), "geju": gj.get("main_ge_name", ""), "geStatus": gj.get("ge_status", ""),
        "favored": favored, "caution": caution, "disliked": disliked,
        "neutral": list(fin.get("neutral") or []),
        "tiaohou": list(th.get("yongshen") or []), "weights": weights,
        "status": fin.get("decision_status", ""), "confidence": float(out.get("confidence") or 0.0),
        "version": out.get("engine_version", ""), "warnings": out.get("paipan_warnings") or [],
        "xiaoyongWangshuai": list((out.get("xiyong_wangshuai") or {}).get("favored") or []),
        "arbStatus": arb.get("decision_status", ""), "arbReason": arb.get("reason_code", ""),
        "sens": sens(y, m, d, h, mi, sex),
    }


def main():
    a = sys.argv[1:]
    y, m, d, h, mi = (int(x) for x in a[:5]) if len(a) >= 5 else (2026, 12, 21, 10, 50)
    sex = a[5] if len(a) > 5 else "female"
    tag = a[6] if len(a) > 6 else "p100"
    prof = build(y, m, d, h, mi, sex)
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "prof_%s.json" % tag)
    json.dump(prof, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: prof[k] for k in ("bazi", "favored", "tag", "geju", "status", "confidence")},
                     ensure_ascii=False), "→", p)
    print("sens:", json.dumps({k: prof["sens"][k] for k in ("setChanged", "leadChanged", "edgeInMin")},
                              ensure_ascii=False))


if __name__ == "__main__":
    main()
