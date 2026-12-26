"""P100：把「前后各 30 分钟重排一次盘」的实测结果导成 JSON，给前端预览与自检用。

为什么单独跑一遍：这段逻辑线上跑在 kernel.js 的 Pyodide 里（_sens），
离线要能核对同一件事，否则「三行真排出来的」就成了口说无凭。
用法：PYTHONPATH=. python3 work/p100/sens.py [yyyy m d hh mm sex]
"""
import datetime
import json
import os
import sys

from naming.bazi_adapter import _load_core


def sens(y, m, d, h, mi, sex):
    ab = _load_core()
    base = datetime.datetime(y, m, d, h, mi)

    def one(t):
        o = ab(y=t.year, m=t.month, d=t.day, h=t.hour, minute=t.minute, sex=sex)
        fin = o.get("final_xiyong") or {}
        f = list(fin.get("favored") or [])
        prim = list(fin.get("primary_wuxings") or [])
        pw = prim[0] if prim else (f[0] if f else "")
        if pw and pw in f:
            f = [pw] + [w for w in f if w != pw]
        return {"hhmm": t.strftime("%H:%M"), "bazi": (o.get("paipan_meta") or {}).get("八字", ""),
                "favored": f, "primary": pw,
                "status": fin.get("decision_status") or "", "conf": round(float(o.get("confidence") or 0), 3)}

    rows = []
    for lab, delta in (("前 30 分", -30), ("原时", 0), ("后 30 分", 30)):
        r = one(base + datetime.timedelta(minutes=delta))
        r["label"] = lab
        rows.append(r)
    mins = base.hour * 60 + base.minute
    best = 1440
    for hh in range(24):
        if hh % 2 == 1:
            b = hh * 60
            d1 = abs(mins - b)
            best = min(best, d1, 1440 - d1)
    return {"rows": rows,
            "setChanged": len(set(tuple(sorted(r["favored"])) for r in rows)) > 1,
            "leadChanged": len(set(r["primary"] for r in rows)) > 1,
            "edgeInMin": best}


def main():
    args = sys.argv[1:]
    if len(args) >= 5:
        y, m, d, h, mi = (int(x) for x in args[:5])
        sex = args[5] if len(args) > 5 else "female"
    else:
        y, m, d, h, mi, sex = 2026, 12, 21, 10, 0, "female"
    out = sens(y, m, d, h, mi, sex)
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sens.json")
    json.dump(out, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False))
    print("→ 写出", p)


if __name__ == "__main__":
    main()
