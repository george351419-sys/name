// 验证：bazi_core 能否原样（零改动）在 Pyodide（CPython/WebAssembly）里跑
// 做法：把源码目录按文件写进 Pyodide 的虚拟文件系统，然后 import
const fs = require("fs");
const path = require("path");
const { loadPyodide } = require("/tmp/pyo/node_modules/pyodide");

const CODE = `
import traceback, sys, time
try:
    sys.path.insert(0, "/src")
    sys.path.insert(0, "/site")
    from bazi_core.paipan import analyze_birth
    t1 = time.time()
    out = analyze_birth(y=1990, m=5, d=11, h=7, minute=30, sex="male")
    t2 = time.time()
    prof = out.get("final_xiyong") or {}
    keys = [k for k in out.keys()]
    print("顶层键 =", keys[:12])
    print("喜用 =", prof.get("favored"), "慎用 =", prof.get("caution"))
    print("首次 %.1f ms" % ((t2 - t1) * 1000))
    for i in range(3):
        a = time.time(); analyze_birth(y=2001, m=3, d=8, h=14, minute=20, sex="female"); print("热跑 %d = %.1f ms" % (i + 1, (time.time() - a) * 1000))
except Exception:
    traceback.print_exc()
`;

function walk(dir, base, acc) {
  for (const name of fs.readdirSync(dir)) {
    const full = path.join(dir, name);
    const rel = path.join(base, name);
    if (fs.statSync(full).isDirectory()) {
      if (name === "__pycache__" || name.startsWith(".")) continue;
      walk(full, rel, acc);
    } else if (name.endsWith(".py") || name.endsWith(".json")) {
      acc.push([rel, full]);
    }
  }
  return acc;
}

(async () => {
  const t0 = Date.now();
  const py = await loadPyodide({ indexURL: "/tmp/pyo/node_modules/pyodide/" });
  console.log("pyodide 启动", Date.now() - t0, "ms; python", py.runPython("import sys; sys.version.split()[0]"));
  await py.loadPackage("tzdata", { messageCallback: () => {} });
  console.log("tzdata 就绪", Date.now() - t0, "ms");

  const files = [
    ...walk("/home/user/Doubao/chats/38461192043542018/bazixiyong/bazi_core", "/src/bazi_core", []),
    ...walk("/home/user/.local/lib/python3.12/site-packages/lunar_python", "/site/lunar_python", []),
  ];
  let bytes = 0;
  for (const [rel, full] of files) {
    const data = fs.readFileSync(full);
    bytes += data.length;
    const dir = rel.split("/").slice(0, -1).join("/");
    py.FS.mkdirTree(dir);
    py.FS.writeFile(rel, new Uint8Array(data));
  }
  console.log("注入", files.length, "个文件", (bytes / 1024).toFixed(0), "KB");

  const t1 = Date.now();
  py.runPython(CODE);
  console.log("总耗时", Date.now() - t0, "ms");
})().catch(e => { console.error("外层失败：", e && (e.stack || e.toString())); process.exit(1); });
