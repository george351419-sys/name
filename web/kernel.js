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

  /* P130：内核改为「多源 + 超时 + 说清失败」
     为什么：GitHub Pages 的 CDN 会在短时间内连续要几个大文件时返回 503 或把
     传输截断（实测 python_stdlib.zip 2341872 字节只下来 601088，浏览器报
     ERR_CONTENT_LENGTH_MISMATCH），页面就永远停在「初始化排盘模块…」。
     现在：本地同源优先（离线可用），不通自动换 jsdelivr / fastly 的同版本内核；
     每一步都有超时，失败会把「卡在哪一步、试过哪些源」原样写出来。
     注意：内核版本必须与 web/lib/pyodide 完全一致，否则 lock 文件对不上。 */
  const VER = "0.26.4";
  const LOCAL_BASE = "lib/pyodide/";
  /* 远程源用「我们自己仓库的 gh-pages 分支」而不是官方包：版本锁死在这份代码里，
     官方包哪天更新也不会把这里的 lock 冲掉。实测同一份 wasm：Pages 20KB/s、
     jsDelivr 4.2MB/s，差 200 倍，所以联网时远程优先。 */
  /* 内核必须从 pyodide 官方包取：jsDelivr 对 gh 里的 .zip 会 301 到
     raw.githubusercontent.com（实测该域在这台机器直接 ERR_FAILED），
     于是 python_stdlib.zip 永远下不来。官方包的 zip 是 200 直出。 */
  /* P153：真正的瓶颈不是「内核大」，是「大文件从哪一个域名下来」。
     实测同一份 pyodide.asm.wasm（10,088,051 字节，只取前 2MB 测速）：
       cdn.jsdelivr.net        20 KB/s（要 8 分钟，浏览器早就超时了）
       registry.npmmirror.com  3.87 MB/s（阿里 npm 镜像，3 秒，且 CORS 按 Origin 回显）
       cdn.bootcdn.net         2.99 MB/s（备用）
     但 npmmirror 对 .zip / .whl 一律回 HTTP 451（法律原因下架二进制包），
     而 python_stdlib.zip(2.3MB) 与 tzdata 的 .whl(0.67MB) 正好是这两类。
     于是改成「按文件分流」：core 的 .js/.wasm/lock 走 npmmirror，
     .zip/.whl 走 jsDelivr（实测 1.2MB/s 够用），哪个源不成自动往下换。 */
  const MIRRORS = [
    "https://registry.npmmirror.com/pyodide/" + VER + "/files/",
    "https://cdn.jsdelivr.net/pyodide/v" + VER + "/full/",
    "https://cdn.bootcdn.net/ajax/libs/pyodide/" + VER + "/",
    "https://fastly.jsdelivr.net/pyodide/v" + VER + "/full/"
  ];
  const REMOTE = MIRRORS;
  /* P181：以前用 `$` 收尾，带 `?` 的 URL（pyodide 给 whl 加的 cache buster）就漏过了——
     实测 tzdata.whl 因此直连 jsDelivr → 301 raw → 浏览器里卡 135 秒。现在允许尾部 query。 */
  const REROUTE = /(pyodide\.m?js|pyodide\.asm\.js|pyodide\.asm\.wasm|python_stdlib\.zip|pyodide-lock\.json|[^/]+\.whl)(\?|$)/;
  /* P180：两个小文件改自托管，不再指望任何公网镜像。
     为什么：P179 收尾时实测 npmmirror 的 python_stdlib.zip(2.29MB) 已被 CORS 拒
     （浏览器侧 Failed to fetch，不是以前的 HTTP 451），而唯一能取到的 jsDelivr 同一份
     文件时快时慢（1.9s 到 88s），冷缓存访客点「生成」就可能一直转圈。
     现在：python_stdlib.zip 与 tzdata 的 .whl 跟着站点一起发（pyhost/，共 2.9MB，
     同源、可被 Pages CDN 缓存），pyodide.asm.wasm 这种大文件仍走 npmmirror(实测 835ms)。
     版本必须与 lib/pyodide 一致：tzdata 的 sha256 已与 lock 里那条对上。 */
  const SELF_BASE = (() => {
    try { return new URL("pyhost/", location.href).href; } catch (e) { return ""; }
  })();
  /* P180 第二刀：光让 shim 改地址不够——实测线上 stdlib 与 wasm 的请求根本不走 window.fetch
     （puppeteer 抓到的还是 npmmirror 直连），「小文件自托管」在线上一次都没生效。
     改成把 pyhost/ 直接当 indexURL：让 pyodide 用它自己的方式取，同源、不吃任何跨域限制。
     代价是首次要把完整 13MB 从 Pages 拉下来（实测同源 2.3MB 约 1.5—2.5 秒），比「偶发 88 秒
     甚至一直转圈」可预期；缓存过之后二次打开仍是 1 秒级。 */
  const SELF_IDX = "pyhost/";
  /* P180 第四刀：站内 13MB 从 Pages 下来，在境外机房实测 66 秒才 ready，国内家用宽带只会更久，
     所以顺序改成「快源先试、站内兜底」：
       FAST = jsDelivr → fastly（这两个在国内有节点，实测 1.9—6 秒；jsDelivr 曾出现 88 秒的偶发）
       SELF = pyhost（确定可用，慢；CDN 都挂了才落这里）
       SLOW = npmmirror（它把 .zip 用 CORS 拒了，单独用它必失败，只作为「哪天恢复了」的尾巴）
     超时也分开：公网源 60 秒换下一个，站内给 150 秒（它慢是正常，不是坏）。 */
  /* P180 第五刀：站内 13MB 从 Pages 下来太慢（实测 66—123 秒），但 jsDelivr 的「仓库分支镜像」
     能直接吃我们自己的文件：同一份 pyodide.asm.wasm 走 jsDelivr 4.3 秒、走 Pages 60 秒以上。
     所以首选源换成 jsDelivr 上的 gh-pages 分支镜像——内容仍然是我们的，只是换了条更快的路。
     用固定 tag（@kernel，一次打好永不移动）而不是每次发版的新 tag：pyhost 里是 pyodide 0.26.4
     的固定文件，不随版本变，这样这行字永远不用跟着发版改。（@gh-pages 分支 jsDelivr 会回 404，实测过。） */
  const SELF_CDN = "https://cdn.jsdelivr.net/gh/george351419-sys/name@kernel/naming-report-site/pyhost/";
  const FAST = [MIRRORS[1], MIRRORS[3]];
  const SLOW = [MIRRORS[0], MIRRORS[2]];
  const T_BOOT_CDN = 60000;
  const LOCAL_ABS = (() => {
    try { return new URL(LOCAL_BASE, location.href).href; } catch (e) { return ""; }
  })();
  /* 只有这两类文件自托管；lock 与 wasm/js 仍从镜像取（本地 lib/pyodide 里就有 lock） */
  const SELF_FILES = /^(python_stdlib\.zip|[^/]+\.whl)$/;
  /* P180：失败过的「源＋文件名」本页不再重试。
     以前每遇到一个 CORS 拒绝都要空等一次超时（2.3MB 的请求能干等到 8 秒），
     同一个会话里 pyodide 会反复要 stdlib，累加起来就是「转圈转到用户关页面」。 */
  const deadSrc = new Set();
  function basesFor(name) {
    const remote = MIRRORS.slice();
    if (!SELF_BASE) return remote;
    return SELF_FILES.test(name) ? [SELF_BASE].concat(remote) : remote.concat([SELF_BASE]);
  }
  /* ── P181：分流器重写（按文件名，与 URL 前缀无关）───────────────────────
     诊断出来的真问题（模拟线上站点 + CDP 抓发起者 + ResourceTiming，三次实测）：
       ① P180 的 fetch 分流器从来没接管过本站镜像的请求：BASES 里根本没放 SELF_CDN，
          所以 pyodide 取 stdlib 时一路 return orig，线上就是 301 → raw.githubusercontent
          → 浏览器里 ERR_FAILED 或卡 54—135 秒；
       ② pyodide 会把请求以 **Request 对象** 传进 fetch，`input.url` 在我们这版打出来是空串，
          于是「URL 以哪个 base 开头」这类判断全部失效——改成按**文件名**判断才稳；
       ③ 真正最慢的一环不是 stdlib，是 `pyodide.asm.wasm`：同一次实测里 stdlib 43ms、
          tzdata 29ms、py_src 22ms，而 wasm 从 jsDelivr 传了 **51.5 秒**（2.99MB）。
          所以「哪个源快」必须当场量，不能写死——本机站内快、别处镜像快，都有实测。
     现在的做法：
       · zip / whl（会 301 到 raw 的那两类）→ 永远先站内；
       · 其它 core 文件（wasm / js / lock）→ 先走 speedPick 量出来的快源，再兜另一个；
       · 所有请求统一 `orig(base + 文件名)` 重建，不再依赖 pyodide 传什么 URL 形态。 */
  let PICK_BASE = "";   // speedPick 量出来的 win32 快源（SELF_BASE 或 SELF_CDN）
  global.__fetchRaw = null;

  function installMirrorShim() {
    if (global.__pyShim) return;
    global.__pyShim = 1;
    const orig = global.fetch.bind(global);
    global.__fetchRaw = orig;      // speedPick 用原始 fetch，别再进分流器
    global.fetch = async function (input, init) {
      const u = (typeof input === "string" ? input
        : (input && (input.url || input.href)) || String(input)) + "";
      const file = u.split("?")[0].split("/").pop();
      if (!file || !REROUTE.test(file)) return orig(input, init);
      const other = (b) => (b === SELF_BASE ? SELF_CDN : SELF_BASE);
      /* 量速可能有 5 个源，order 里也要把镜像都带上，别只试两个 */
      let order;
      if (SELF_FILES.test(file)) {
        order = [SELF_BASE, SELF_CDN].filter(Boolean).concat(MIRRORS);
      } else {
        const first = PICK_BASE || SELF_CDN || SELF_BASE;
        order = [first, other(first), SELF_BASE, SELF_CDN].filter(Boolean)
          .concat(MIRRORS).filter((b, i, a) => a.indexOf(b) === i);
      }
      let last = null;
      for (const b of order) {
        if (!b || deadSrc.has(b + "|" + file)) continue;
        try {
          const r = await orig(b + file, init);
          if (r.ok || r.status === 206) return r;
          last = new Error("HTTP " + r.status + "：" + b + file);
          if (r.status === 404 || r.status === 403) deadSrc.add(b + "|" + file);
        } catch (e) {
          last = e;
          deadSrc.add(b + "|" + file);
        }
      }
      return orig(input, init).catch(() => { throw last || new Error("取不到 " + file); });
    };
  }

  /* 量一次速：站内 vs 本站镜像，各取 wasm 的头 512KB，2.5 秒内谁先回来谁算快。
     量不出（都超时）就不设 PICK_BASE，按 indexURL 那条走。 */
  async function speedPick() {
    const raw = global.__fetchRaw || global.fetch.bind(global);
    const test = (b) => withTimeout(
      raw(b + "pyodide.asm.wasm", { headers: { Range: "bytes=0-524287" }, cache: "no-store" })
        .then(r => { if (!r.ok && r.status !== 206) throw new Error("HTTP " + r.status); return r.arrayBuffer(); }),
      2500, "测速超时");
    const cands = [SELF_BASE, SELF_CDN].filter(Boolean).concat(MIRRORS);
    const scored = await Promise.all(cands.map(async b => {
      const t = Date.now();
      try { await test(b); return { b: b, ms: Date.now() - t }; } catch (e) { return { b: b, ms: 1e9 }; }
    }));
    scored.sort((x, y) => x.ms - y.ms);
    /* P181 第二刀：512KB 的头 512KB 测速**测不出** 10MB 的真实吞吐——线上实测出现过
       bootcdn 的头 512KB 最快（<1s），可 10MB wasm 从它那里拖到 60 秒；反过来站内
       （GitHub Pages）实测 10MB 只要 2.4—4.4 秒。所以规则改成：
       **站内只要 2.5 秒内能回（没超时）就用站内**，站内不行才用测得最快的镜像。 */
    const self = scored.find(x => x.b === SELF_BASE);
    if (self && self.ms < 1e9) { PICK_BASE = SELF_BASE; return scored; }
    if (scored[0] && scored[0].ms < 1e9) { PICK_BASE = scored[0].b; return scored; }
    return scored;
  }

  const T_PROBE = 9000, T_LOADER = 30000, T_BOOT = 150000, T_PKG = 90000, T_SRC = 60000;

  /* ── P181：按文件名分源（XHR 层）──────────────────────────────────────
     诊断（线上冷缓存实测，带请求时间线）：
       5.0s python_stdlib.zip → 301 → raw.githubusercontent.com → net::ERR_FAILED
       5.0s pyodide.asm.wasm  → 200（jsDelivr，压缩后 2.9MB，全程 2.4 秒）
     也就是说：wasm 走 jsDelivr 很快，可 .zip 在 jsDelivr 上被 301 到 raw，而 raw 在浏览器里
     直接失败（curl 能通、浏览器不能，跨域 301 后连接被断）。stdlib 拿不到 → 内核永远起不来，
     页面就一直转 —— 这就是「首访 82—123 秒甚至不出结果」的真正机制，不是「13MB 太大」。

     P180 第一版只拦了 window.fetch，线上一次都没生效：pyodide 取二进制走的是
     **XMLHttpRequest + arraybuffer**（pyodide.asm.js 里 grep 得到），根本不经 fetch。
     所以这一版真正要拦的是 XHR.open：把「会 301 的那几类文件」改到站内同源取，
     wasm/js/lock 继续走 jsDelivr（快的那条路）。
     哪几类：SELF_FILES（python_stdlib.zip 与 *.whl），实测 .whl 是 206 正常、.zip 才 301，
     但 .whl 只有 665KB，站内取不亏，一起改可少一次跨域往返。 */
  function installXhrShim() {
    if (global.__pyXhr || !global.XMLHttpRequest) return;
    global.__pyXhr = 1;
    const XO = global.XMLHttpRequest.prototype.open;
    global.XMLHttpRequest.prototype.open = function (m, u) {
      try {
        const url = String(u);
        const base = SELF_BASE;
        if (base && url.indexOf(SELF_CDN) === 0) {
          const name = url.slice(SELF_CDN.length).split("?")[0];
          if (SELF_FILES.test(name)) {
            const args = Array.prototype.slice.call(arguments);
            args[1] = base + name;
            return XO.apply(this, args);
          }
        }
      } catch (e) { /* 出错就按原样发，别把加载拦住 */ }
      return XO.apply(this, arguments);
    };
  }

  let py = null, ready = false, bootError = null, usedSrc = "";

  let stepHook = null;
  function step(t) { if (stepHook) stepHook(t); }

  function withTimeout(p, ms, msg) {
    return Promise.race([
      p,
      new Promise((_, rej) => setTimeout(() => rej(new Error(msg + "（" + Math.round(ms / 1000) + " 秒没完成）")), ms))
    ]);
  }

  function injectScript(src, ms) {
    return new Promise((res, rej) => {
      const s = document.createElement("script");
      const t = setTimeout(() => rej(new Error("脚本超时：" + src)), ms);
      s.src = src;
      s.onload = () => { clearTimeout(t); res(); };
      s.onerror = () => { clearTimeout(t); rej(new Error("脚本加载失败：" + src)); };
      document.head.appendChild(s);
    });
  }

  async function probeOnce(base) {
    const u = base + "pyodide-lock.json";
    const r = await withTimeout(fetch(u, { cache: "no-store" }), T_PROBE, "源探测失败：" + u);
    if (!r.ok) throw new Error("源不可用（HTTP " + r.status + "）：" + u);
    const j = await r.json();
    const v = (j.info || {}).version;
    if (v && v !== VER) throw new Error("源的内核版本是 " + v + "，这里要 " + VER + "：" + base);
    return true;
  }

  /* P132：探测失败先重试一次再换源。
     CDN 偶发一次取不到 lock.json 就把整条链降到「本地那份」（实测 20KB/s、要几分钟），
     代价比多等 800ms 大得多。 */
  async function probe(base, label) {
    for (let k = 0; k < 2; k++) {
      try {
        return await probeOnce(base);
      } catch (e) {
        if (k === 1) throw e;
        step("这个来源没应答，再试一次…（" + label + "）");
        await new Promise(r => setTimeout(r, 800));
      }
    }
  }

  async function boot(onStep) {
    if (ready) return;
    stepHook = onStep || null;
    const forced = (new URLSearchParams(location.search).get("src") || "").toLowerCase();
    const isLocal = /^(localhost|127\.0\.0\.1|0\.0\.0\.0|\[::1\])$/.test(location.hostname) ||
      location.protocol === "file:";
    let cands = isLocal ? [LOCAL_BASE, SELF_CDN, SELF_IDX].concat(FAST, SLOW)
      : [SELF_CDN, SELF_IDX].concat(FAST, SLOW, [LOCAL_BASE]);
    if (forced === "cdn1") cands = [REMOTE[0], SELF_IDX, LOCAL_BASE].concat(REMOTE.slice(1));
    if (forced === "cdn2") cands = [REMOTE[1], SELF_IDX, LOCAL_BASE].concat([REMOTE[0], REMOTE[2]]);
    if (forced === "local") cands = [LOCAL_BASE, SELF_IDX].concat(REMOTE);
    if (forced === "self" || forced === "pyhost") cands = [SELF_IDX].concat(REMOTE);

    /* P181：先量速（最多 2.5 秒），再决定 indexURL 谁打头。
       不量的话就是赌——同一次实测里站内 stdlib 43ms、镜像 wasm 51.5 秒，谁快完全看网络。 */
    step("先量一下哪个源快…");
    await speedPick().catch(() => null);
    if (PICK_BASE) {
      const first = (PICK_BASE === SELF_BASE) ? SELF_IDX : PICK_BASE;
      cands = [first].concat(cands.filter(b => b !== first));
    }

    const tried = [];
    let curBase = "";
    for (let i = 0; i < cands.length; i++) {
      const base = cands[i];
      const label = base === SELF_IDX ? "站内自带"
        : base === SELF_CDN ? "本站镜像（jsDelivr 加速）"
        : (base.startsWith("http") ? "公网镜像 " + (i + 1) : "本地");
      try {
        step("检查计算内核来源（" + label + "）…");
        await probe(base, label);
        step("加载计算内核（WebAssembly，约 13MB，仅首次；" + label + "）…");
        step("加载计算内核（WebAssembly，约 13MB，仅首次；" + label + " · 标准库走站内）…");
        installMirrorShim();
        installXhrShim();
        if (typeof global.loadPyodide !== "function") {
          let okLoader = false;
          for (const b of [SELF_CDN, SELF_IDX].concat(MIRRORS)) {
            try { await injectScript(b + "pyodide.js", T_LOADER); okLoader = true; break; }
            catch (e) { step("装载器没取到，换下一个源…"); }
          }
          if (!okLoader) throw new Error("pyodide.js 在所有镜像都没取到");
        }
        py = await withTimeout(global.loadPyodide({ indexURL: base }),
          (base === SELF_IDX || base === SELF_CDN) ? T_BOOT : T_BOOT_CDN,
          "内核下载超时（" + label + "）");
        curBase = base;
        break;
      } catch (e) {
        tried.push(label + "：" + (e && e.message ? e.message : e));
        py = null;
        if (i === cands.length - 1) {
          bootError = new Error("所有来源都没成 —— " + tried.join("；"));
          throw bootError;
        }
        step("这个来源不成，换下一个…（" + label + "）");
      }
    }
    if (!py) { bootError = new Error("内核未建立"); throw bootError; }
    usedSrc = curBase;

    try {
      step("内核就绪，加载时区数据…");
      await withTimeout(py.loadPackage("tzdata", { messageCallback: () => {} }), T_PKG, "时区数据加载超时");
      step("装载 bazi_core 与 lunar_python 源码…");
      const srcBase = (global.__BASE || "");
      /* P151：源码包以前直接 .json()，一旦服务器回 404/503 的 HTML 或纯文本，
         报出来的是「Unexpected token '<'/"Couldn't f"...」这种看不懂的话。
         现在先看 res.ok、再看正文第一个字符是不是「{」，都不对就换下一个地址（先 CDN 再同源），
         两次都不成就把「哪个地址、回了什么」原样报出来。 */
      async function fetchSrcJson(url) {
        const r = await fetch(url, { cache: "no-cache" });
        if (!r.ok) throw new Error("HTTP " + r.status);
        const t = await r.text();
        const head = t.trim().slice(0, 1);
        if (head !== "{") {
          throw new Error("返回的不是 JSON（开头是 " + JSON.stringify(t.trim().slice(0, 40)) + "）");
        }
        return JSON.parse(t);
      }
      let bundle = null, srcErr = null;
      const srcTries = [srcBase + "py_src.json", "py_src.json"].filter((u, i, a) => a.indexOf(u) === i);
      for (const u of srcTries) {
        try {
          bundle = await withTimeout(fetchSrcJson(u), T_SRC, "源码包读取超时");
          break;
        } catch (e) {
          srcErr = e;
          step("源码包没取到，换下一个地址…（" + u + "）");
        }
      }
      if (!bundle) {
        throw new Error("源码包 py_src.json 取不到：试过 " + srcTries.length + " 个地址，最后一个错是 " +
          (srcErr && srcErr.message ? srcErr.message : srcErr) + "。这不是网络慢，是那份文件没在服务器上。");
      }
      for (const p in bundle) {
        const dir = p.split("/").slice(0, -1).join("/");
        py.FS.mkdirTree("/src/" + dir);
        py.FS.writeFile("/src/" + p, bundle[p]);
      }
      step("初始化排盘模块…");
      py.runPython(PY_BOOT);
      ready = true;
      bootError = null;
    } catch (e) {
      bootError = new Error("内核已下载，但装源码这一步失败：" + (e && e.message ? e.message : e) +
        "。刷新页面重试即可（内核已进浏览器缓存）。");
      throw bootError;
    }
  }

  function analyze(y, m, d, h, mi, sex) {
    if (!ready) throw new Error("内核未就绪");
    py.globals.set("_q", JSON.stringify({ y, m, d, h, mi, sex }));
    const r = JSON.parse(py.runPython("_run(_q)"));
    if (!r.ok) throw new Error(r.error || "排盘失败");
    return r;
  }

  /* P181：顶层就把分流器装上——pyodide.js 那个 loader 会自己留一份 fetch 引用，
     等 boot 里再装就晚了（实测：zip 能被拦、tzdata.whl 拦不住，后者拖了 54 秒）。
     页面其它请求（data.js / py_src.json）不在 REROUTE 里，原样放行，不受影响。 */
  try { installMirrorShim(); installXhrShim(); } catch (e) { /* 装不上就按原样跑 */ }

  global.KERNEL = {
    boot, analyze,
    get ready() { return ready; },
    get error() { return bootError; },
    get source() { return usedSrc; }
  };
})(typeof window !== "undefined" ? window : globalThis);
