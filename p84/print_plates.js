/* P84：多盘打印回归。每盘打 4 份：内容最长的两张定稿卡 + 这两个名字的一页纸（未勾/勾满）。
   判据：全部必须 1 页。产出 work/p84/pages_plates.json。 */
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

function one(html, tag) {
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

const plates = JSON.parse(fs.readFileSync(path.join(__dirname, "plates.json"), "utf8")).filter(p => !p.skip);
const rows = [], bad = [];
for (const pl of plates) {
  const prof = JSON.parse(fs.readFileSync(path.join(ROOT, pl.prof), "utf8"));
  const ctx = {
    surname: pl.surname, birth: pl.sex === "male" ? "2026-05-20 08:30" : "2026-12-21 10:00", sex: pl.sex,
    mode: "kx", tier: "s", dialect: 0.05, dupW: 0.03, dual: true, compare: false, prov: "", dupMode: "char", prof,
    list: APP.generate(pl.surname, prof, { sex: pl.sex, top: 12, tier: "s", radQ: 4, semQ: 3, dupW: 0.03, nat: 1, dual: true })
  };
  const [a, b] = pl.top, tag = pl.surname + pl.sex[0];
  const jobs = [
    ["card_" + tag + "_" + a, () => REPORT.card(ctx, a)],
    ["card_" + tag + "_" + b, () => REPORT.card(ctx, b)],
    ["fam_" + tag, () => REPORT.family(ctx, [a, b])],
    ["famT_" + tag, () => tick(REPORT.family(ctx, [a, b]))]
  ];
  for (const [t, fn] of jobs) {
    const r = one(fn(), t);
    r.surname = pl.surname; r.sex = pl.sex; r.pages_note = r.pages;
    rows.push(r);
    if (r.pages !== 1) { bad.push(r); console.log("  ✗ " + t + "  " + r.pages + " 页（末页 " + r.tailChars + " 字）"); }
  }
  process.stdout.write(".");
}
const res = {
  engine: (fs.readFileSync(path.join(ROOT, "naming/__init__.py"), "utf8").match(/__version__\s*=\s*"([^"]+)"/) || [])[1] || "?",
  checked: new Date().toISOString().slice(0, 10),
  plates: plates.length, docs: rows.length,
  surnameCount: new Set(plates.map(p => p.surname)).size,
  bad: bad.map(r => ({ tag: r.tag, pages: r.pages, tail: r.tailChars })),
  rows: rows.map(r => ({ tag: r.tag, pages: r.pages, surname: r.surname, sex: r.sex }))
};
fs.writeFileSync(path.join(__dirname, "pages_plates.json"), JSON.stringify(res, null, 1));
console.log("\n" + plates.length + " 个盘 / " + rows.length + " 份：都 1 页 ✓".replace("都", bad.length ? "有 " + bad.length + " 份不是 1 页，" : "都"));
process.exit(bad.length ? 1 : 0);
