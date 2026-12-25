// 精算内核：把 bazi_core 放进 Pyodide 跑，结果与命令行 Python 完全一致
(function (global) {
  const PY_BOOT = `
import sys, json
sys.path.insert(0, "/src")
from bazi_core.paipan import analyze_birth

WX = ("木", "火", "土", "金", "水")

def _one(t, sex):
    o = analyze_birth(y=t.year, m=t.month, d=t.day, h=t.hour, minute=t.minute, sex=sex)
    fin = o.get("final_xiyong") or {}
    f = list(fin.get("favored") or [])
    prim = list(fin.get("primary_wuxings") or [])
    pw = prim[0] if prim else (f[0] if f else "")
    if pw and pw in f:
        f = [pw] + [w for w in f if w != pw]
    return {"hhmm": t.strftime("%H:%M"), "bazi": (o.get("paipan_meta") or {}).get("八字", ""),
            "favored": f, "primary": pw,
            "status": (fin.get("decision_status") or ""), "conf": round(float(o.get("confidence") or 0.0), 3)}


def _sens(q):
    """P100：出生时间前后各 30 分钟，喜用会不会变。
    为什么要算：年龄差半小时很常见（家长记的是整点前后的模糊时间），而时柱一变，
    喜用可能从「木金火」变「火木金」——集合相同但首席变了，权重 1.0/0.8/0.7 就换位，名字排序跟着变。
    所以这里给三行实测 + 两个布尔（集合变了/首席变了）+ 距最近时辰边界几分钟。"""
    import datetime
    base = datetime.datetime(q["y"], q["m"], q["d"], q["h"], q.get("mi") or 0)
    sex = q.get("sex") or "female"
    rows = []
    for lab, delta in (("前 30 分", -30), ("原时", 0), ("后 30 分", 30)):
        r = _one(base + datetime.timedelta(minutes=delta), sex)
        r["label"] = lab
        rows.append(r)
    sets = set(tuple(sorted(r["favored"])) for r in rows)
    prims = set(r["primary"] for r in rows)
    mins = base.hour * 60 + base.minute
    best = 1440
    for hh in range(0, 24):
        if hh % 2 == 1:
            b = hh * 60
            d1 = abs(mins - b)
            best = min(best, d1, 1440 - d1)
    return {"rows": rows, "setChanged": len(sets) > 1, "leadChanged": len(prims) > 1, "edgeInMin": best}


def _run(q):
    d = json.loads(q)
    kw = dict(y=d["y"], m=d["m"], d=d["d"], h=d["h"], minute=d.get("mi") or 0, sex=d.get("sex") or "female")
    out = analyze_birth(**kw)
    if not out.get("ok", True):
        return json.dumps({"ok": False, "error": str(out.get("error"))}, ensure_ascii=False)
    fin = out.get("final_xiyong") or {}
    favored = list(fin.get("favored") or [])
    caution = [w for w in (fin.get("caution") or []) if w not in favored]
    disliked = [w for w in (fin.get("disliked") or []) if w not in favored]
    prim = fin.get("primary_wuxings") or ([favored[0]] if favored else [])
    pw = prim[0] if prim else ""
    if pw and pw in favored:
        favored = [pw] + [w for w in favored if w != pw]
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
    return json.dumps({
        "ok": True,
        "bazi": meta.get("八字", ""),
        "dayGan": out.get("day_gan", ""), "dayWx": out.get("day_wuxing", ""),
        "tag": ws.get("tag", ""), "geju": gj.get("main_ge_name", ""),
        "favored": favored, "caution": caution, "disliked": disliked,
        "neutral": list(fin.get("neutral") or []),
        "tiaohou": list(th.get("yongshen") or []),
        "weights": weights,
        "status": fin.get("decision_status", ""),
        "confidence": float(out.get("confidence") or 0.0),
        "version": out.get("engine_version", ""),
        "warnings": out.get("paipan_warnings") or [],
        "xiaoyongWangshuai": list((out.get("xiyong_wangshuai") or {}).get("favored") or []),
        "geStatus": (out.get("geju") or {}).get("ge_status", ""),
        "arbStatus": (out.get("arbitration") or {}).get("decision_status", ""),
        "arbReason": (out.get("arbitration") or {}).get("reason_code", ""),
        "sens": _sens(d),
    }, ensure_ascii=False)
`;

  let py = null, ready = false, bootError = null;

  async function boot(onStep) {
    if (ready) return;
    const step = (t) => { if (onStep) onStep(t); };
    step("加载计算内核（WebAssembly，约 13MB，仅首次）…");
    py = await loadPyodide({ indexURL: "lib/pyodide/" });
    step("加载时区数据…");
    await py.loadPackage("tzdata", { messageCallback: () => {} });
    step("装载 bazi_core 与 lunar_python 源码…");
    const bundle = await (await fetch("py_src.json")).json();
    for (const p in bundle) {
      const dir = p.split("/").slice(0, -1).join("/");
      py.FS.mkdirTree("/src/" + dir);
      py.FS.writeFile("/src/" + p, bundle[p]);
    }
    step("初始化排盘模块…");
    py.runPython(PY_BOOT);
    ready = true;
  }

  function analyze(y, m, d, h, mi, sex) {
    if (!ready) throw new Error("内核未就绪");
    py.globals.set("_q", JSON.stringify({ y, m, d, h, mi, sex }));
    const r = JSON.parse(py.runPython("_run(_q)"));
    if (!r.ok) throw new Error(r.error || "排盘失败");
    return r;
  }

  global.KERNEL = { boot, analyze, get ready() { return ready; }, get error() { return bootError; } };
})(typeof window !== "undefined" ? window : globalThis);
