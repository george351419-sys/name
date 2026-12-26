/* P84：量「最坏情况还剩多少毫米」。给一份产物尾部加一块已知高度的空 div，二分找最大不出第二页的 PAD。
   用法：node work/p84/slack.js 陈 male        （card 与 famT 各量一次）
   意义：余量 = 后面再加多少毫米内容才会翻页；余量越小，说明这版压得越紧。 */
const fs = require("fs"), path = require("path"), { execFileSync } = require("child_process");
const ROOT = path.resolve(__dirname, "../..");
global.window = global;
eval(fs.readFileSync(path.join(ROOT, "web/data.js"), "utf8")); const D = global.DATA;
eval(fs.readFileSync(path.join(ROOT, "web/app.js"), "utf8"));
eval(fs.readFileSync(path.join(ROOT, "web/report.js"), "utf8")); global.DATA = D;

const pages = f => (fs.readFileSync(f).toString("latin1").match(/\/Type\s*\/Page[^s]/g) || []).length;
const tick = h => h.replace("</body>", '<script>window.addEventListener("load",function(){[].forEach.call(document.querySelectorAll(".boxes input"),function(i){i.checked=true;i.dispatchEvent(new Event("change",{bubbles:true}))});});<\/script></body>');

function print(html, tag, pad) {
  if (process.env.NO_MINH) html = html.replace("</style>", ".sheet{min-height:0!important}\n</style>");
  if (pad) html = html.replace("</body>", '<div style="height:' + pad + 'mm"></div></body>');
  const h = path.join(__dirname, "out/html/_s_" + tag + ".html"), p = path.join(__dirname, "out/_s_" + tag + ".pdf");
  fs.mkdirSync(path.dirname(h), { recursive: true });
  fs.writeFileSync(h, html);
  try { fs.unlinkSync(p); } catch (e) {}
  execFileSync("chromium", ["--headless", "--disable-gpu", "--no-sandbox", "--hide-scrollbars",
    "--no-pdf-header-footer", "--run-timeout", "--virtual-time-budget=4000",
    "--print-to-pdf=" + p, "file://" + h].filter(a => a !== "--run-timeout"), { stdio: "ignore", timeout: 90000 });
  return pages(p);
}

function maxPad(html, tag) {
  let lo = 0, hi = 40;
  if (print(html, tag, 0) !== 1) return -1;      // 本来就翻页
  while (hi - lo > 1) { const mid = Math.floor((lo + hi) / 2); if (print(html, tag, mid) === 1) lo = mid; else hi = mid; }
  return lo;
}

const [sn, sex] = process.argv.slice(2);
const pl = JSON.parse(fs.readFileSync(path.join(__dirname, "plates.json"), "utf8")).find(o => o.surname === sn && o.sex === sex);
if (!pl) { console.error("plates.json 里没有这个盘：" + sn + " " + sex); process.exit(2); }
const prof = JSON.parse(fs.readFileSync(path.join(ROOT, pl.prof), "utf8"));
const ctx = {
  surname: pl.surname, birth: pl.sex === "male" ? "2026-05-20 08:30" : "2026-12-21 10:00", sex: pl.sex,
  mode: "kx", tier: "s", dialect: 0.05, dupW: 0.03, dual: true, compare: false, prov: "", dupMode: "char", prof,
  list: APP.generate(pl.surname, prof, { sex: pl.sex, top: 12, tier: "s", radQ: 4, semQ: 3, dupW: 0.03, nat: 1, dual: true })
};
const [a, b] = pl.top;
console.log(sn + pl.sex + "  卡(" + ctx.list[a].name + ") 余量 " + maxPad(REPORT.card(ctx, a), "c") + "mm" +
  "　卡(" + ctx.list[b].name + ") 余量 " + maxPad(REPORT.card(ctx, b), "d") + "mm" +
  "　一页纸(勾满) 余量 " + maxPad(tick(REPORT.family(ctx, [a, b])), "f") + "mm");
