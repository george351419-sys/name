/* P83 可打印体检：把「一页纸 / 定稿卡 / 报告」真打成 PDF，数页数。
   用法：node work/p83/print_check.js [--dry]
   产出：work/p83/pages.json（数据留档）+ work/p83/out/*.pdf
   判据：一页纸必须 1 页、定稿卡必须 1 页；报告记录页数（不设上限，但不许出现空白末页）。 */
const fs = require("fs");
const path = require("path");
const { execFileSync } = require("child_process");

const ROOT = path.resolve(__dirname, "../..");
const OUT = path.join(__dirname, "out");
const PNG = path.join(OUT, "html");
const DRY = process.argv.includes("--dry");

global.window = global;
eval(fs.readFileSync(path.join(ROOT, "web/data.js"), "utf8"));
const D = global.DATA;
eval(fs.readFileSync(path.join(ROOT, "web/app.js"), "utf8"));
eval(fs.readFileSync(path.join(ROOT, "web/report.js"), "utf8"));
global.DATA = D;

function pdfPages(file) {
  // 不引第三方：直接数 PDF 里的 /Type /Page（排除 /Pages）
  const buf = fs.readFileSync(file);
  const s = buf.toString("latin1");
  const m = s.match(/\/Type\s*\/Page[^s]/g);
  return m ? m.length : 0;
}

function lastPageChars(file, n) {
  // 用 pdftotext 数末页字符：比看 PDF 流里有没有 Tj 可靠（Skia 会把文字拆成 TJ 数组）
  try {
    const t = execFileSync("pdftotext", ["-f", String(n), "-l", String(n), file, "-"], { encoding: "utf8" });
    return t.replace(/\s/g, "").length;
  } catch (e) { return -1; }
}

function print(html, tag) {
  fs.mkdirSync(PNG, { recursive: true });
  const h = path.join(PNG, tag + ".html");
  fs.writeFileSync(h, html);
  const p = path.join(OUT, tag + ".pdf");
  try { fs.unlinkSync(p); } catch (e) {}
  execFileSync("chromium", [
    "--headless", "--disable-gpu", "--no-sandbox", "--hide-scrollbars",
    "--no-pdf-header-footer", "--run-all-compositor-stages-before-draw",
    "--virtual-time-budget=4000",
    "--print-to-pdf=" + p, "file://" + h
  ], { stdio: "ignore", timeout: 90000 });
  const n = pdfPages(p);
  const tail = lastPageChars(p, n);
  return { tag, pages: n, tailChars: tail, blankTail: n > 1 && tail >= 0 && tail < 20, size: fs.statSync(p).size };
}

const tkn = h => h.replace("</body>", '<script>window.addEventListener("load",function(){[].forEach.call(document.querySelectorAll(".boxes input"),function(i){i.checked=true;i.dispatchEvent(new Event("change",{bubbles:true}))});});<\/script></body>');

(async () => {
  const code = fs.readFileSync(path.join(ROOT, "work/p40/share_p26.txt"), "utf8").trim();
  const ctx = await REPORT.decode(code);
  const N = (ctx.list || []).length;
  console.log("盘：" + ctx.surname + "，候选 " + N + " 个");

  const jobs = [];
  for (let i = 0; i < N; i++) jobs.push(["card_" + i, () => REPORT.card(ctx, i), 1]);
  for (let i = 0; i + 1 < N; i++) jobs.push(["family_" + i + "_" + (i + 1), () => REPORT.family(ctx, [i, i + 1]), 1]);
  // 勾过三个框的版本：勾完 #out 会多出一段话，最容易把一页纸顶到第二页
  for (let i = 0; i + 1 < N; i++) jobs.push(["famT_" + i + "_" + (i + 1), () => tkn(REPORT.family(ctx, [i, i + 1])), 1]);
  jobs.push(["report", () => REPORT.build(ctx), 0]);

  if (DRY) { console.log("dry：共 " + jobs.length + " 份，未打印"); return; }

  const rows = [];
  for (const [tag, fn, must] of jobs) {
    const html = fn();
    if (!html) { rows.push({ tag, pages: 0, must, note: "渲染为空" }); continue; }
    const r = print(html, tag);
    r.must = must;
    rows.push(r);
    const flag = must && r.pages !== must ? "  ✗" : (r.blankTail ? "  ⚠空白末页" : "  ✓");
    console.log("  " + tag.padEnd(16) + r.pages + " 页" + flag);
  }

  const bad = rows.filter(r => (r.must && r.pages !== r.must) || r.blankTail || r.pages === 0);
  const out = {
    engine: (fs.readFileSync(path.join(ROOT, "naming/__init__.py"), "utf8").match(/__version__\s*=\s*"([^"]+)"/) || [])[1] || "?",
    checked: new Date().toISOString().slice(0, 10),
    src: "work/p40/share_p26.txt",
    arrow: "一页纸/定稿卡各 1 页；报告页数只记录",
    cards: rows.filter(r => r.tag.startsWith("card_")).length,
    families: rows.filter(r => r.tag.startsWith("family_")).length,
    famTicked: rows.filter(r => r.tag.startsWith("famT_")).length,
    report: (rows.find(r => r.tag === "report") || {}).pages || 0,
    bad: bad.map(r => ({ tag: r.tag, pages: r.pages, must: r.must })),
    rows: rows.map(r => ({ tag: r.tag, pages: r.pages, must: r.must || 0 }))
  };
  fs.writeFileSync(path.join(__dirname, "pages.json"), JSON.stringify(out, null, 1));
  console.log("\n报告 " + out.report + " 页；卡片 " + out.cards + " 份、一页纸 " + out.families + " 份，" +
    (bad.length ? "有 " + bad.length + " 份不合格 ✗" : "全部 1 页 ✓"));
  process.exit(bad.length ? 1 : 0);
})();
