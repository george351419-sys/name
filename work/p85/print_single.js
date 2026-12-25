/* P85：单字名（姓＋1 字）的可打印体检。每盘打：最长两张卡、首尾两对各一页纸（未勾/勾满）。
   判据：全部 1 页。产出 work/p85/pages_single.json。 */
const fs = require("fs"), path = require("path"), { execFileSync } = require("child_process");
const ROOT = path.resolve(__dirname, "../..");
const OUT = path.join(__dirname, "out");
global.window = global;
eval(fs.readFileSync(path.join(ROOT, "web/data.js"), "utf8")); const D = global.DATA;
eval(fs.readFileSync(path.join(ROOT, "web/app.js"), "utf8"));
eval(fs.readFileSync(path.join(ROOT, "web/report.js"), "utf8")); global.DATA = D;

const pages = f => (fs.readFileSync(f).toString("latin1").match(/\/Type\s*\/Page[^s]/g) || []).length;
const tailChars = (f, n) => {
  try { return execFileSync("pdftotext", ["-f", String(n), "-l", String(n), f, "-"], { encoding: "utf8" }).replace(/\s/g, "").length; }
  catch (e) { return -1; }
};
const tick = h => h.replace("</body>", '<script>window.addEventListener("load",function(){[].forEach.call(document.querySelectorAll(".boxes input"),function(i){i.checked=true;i.dispatchEvent(new Event("change",{bubbles:true}))});});<\/script></body>');

function print(html, tag) {
  fs.mkdirSync(path.join(OUT, "html"), { recursive: true });
  const h = path.join(OUT, "html", tag + ".html"), p = path.join(OUT, tag + ".pdf");
  fs.writeFileSync(h, html);
  try { fs.unlinkSync(p); } catch (e) {}
  execFileSync("chromium", ["--headless", "--disable-gpu", "--no-sandbox", "--hide-scrollbars",
    "--no-pdf-header-footer", "--run-all-compositor-stages-before-draw", "--virtual-time-budget=4000",
    "--print-to-pdf=" + p, "file://" + h], { stdio: "ignore", timeout: 90000 });
  const n = pages(p);
  return { tag, pages: n, tailChars: tailChars(p, n) };
}

const row = [], bad = [], plates = [];
const PROFS = [["work/p40/prof_m.json", "male"], ["work/p40/prof_f.json", "female"]];
for (const sn of ["陈", "欧阳", "林", "赵"]) for (const [pf, sex] of PROFS) {
  const prof = JSON.parse(fs.readFileSync(path.join(ROOT, pf), "utf8"));
  const list = APP.generate(sn, prof, { sex, top: 12, tier: "s", len: 1, radQ: 4, semQ: 3, dupW: 0.03, nat: 1, dual: true });
  const ctx = { surname: sn, birth: sex === "male" ? "2026-05-20 08:30" : "2026-12-21 10:00", sex, mode: "kx", tier: "s", dialect: 0.05, dupW: 0.03, dual: true, compare: false, prov: "", dupMode: "char", prof, list };
  const ranked = list.map((s, i) => ({ i, n: REPORT.card(ctx, i).length })).sort((a, b) => b.n - a.n);
  const tag = sn + sex[0];
  plates.push({ plate: tag, n: list.length, longest: list[ranked[0].i].name });
  const jobs = [
    ["c1_" + tag, () => REPORT.card(ctx, ranked[0].i)],
    ["c2_" + tag, () => REPORT.card(ctx, ranked[1].i)],
    ["c3_" + tag, () => REPORT.card(ctx, ranked[ranked.length - 1].i)],
    ["f0_" + tag, () => REPORT.family(ctx, [0, 1])],
    ["f0T_" + tag, () => tick(REPORT.family(ctx, [0, 1]))],
    ["fN_" + tag, () => REPORT.family(ctx, [list.length - 2, list.length - 1])],
    ["r_" + tag, () => REPORT.build(ctx)]
  ];
  for (const [t, fn] of jobs) {
    const r = print(fn(), t);
    r.plate = tag; r.must = t[0] === "r" ? 0 : 1;
    row.push(r);
    if (r.must && r.pages !== 1) { bad.push(r); console.log("  ✗ " + t + " " + r.pages + " 页（末页 " + r.tailChars + "）"); }
  }
  process.stdout.write(".");
}
const res = {
  engine: (fs.readFileSync(path.join(ROOT, "naming/__init__.py"), "utf8").match(/__version__\s*=\s*"([^"]+)"/) || [])[1] || "?",
  checked: new Date().toISOString().slice(0, 10),
  plates: plates.length, docs: row.length,
  bad: bad.map(r => ({ tag: r.tag, pages: r.pages })),
  rows: row.map(r => ({ tag: r.tag, pages: r.pages, must: r.must }))
};
fs.writeFileSync(path.join(__dirname, "pages_single.json"), JSON.stringify(res, null, 1));
console.log("\n" + plates.length + " 个单字名盘 / " + row.length + " 份：" + (bad.length ? "有 " + bad.length + " 份不合格 ✗" : "卡与一页纸都 1 页 ✓"));
process.exit(bad.length ? 1 : 0);
