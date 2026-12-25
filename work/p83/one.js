/* 单页复测：node work/p83/one.js family_0_1 card_11 …（只打这几份，报页数与末行是否有字） */
const fs = require("fs"), path = require("path"), { execFileSync } = require("child_process");
const ROOT = path.resolve(__dirname, "../..");
global.window = global;
eval(fs.readFileSync(path.join(ROOT, "web/data.js"), "utf8"));
const D = global.DATA;
eval(fs.readFileSync(path.join(ROOT, "web/app.js"), "utf8"));
eval(fs.readFileSync(path.join(ROOT, "web/report.js"), "utf8"));
global.DATA = D;

const pages = f => (fs.readFileSync(f).toString("latin1").match(/\/Type\s*\/Page[^s]/g) || []).length;

(async () => {
  const ctx = await REPORT.decode(fs.readFileSync(path.join(ROOT, "work/p40/share_p26.txt"), "utf8").trim());
  const tags = process.argv.slice(2);
  for (const tag of tags) {
    let html;
    if (tag === "report") html = REPORT.build(ctx);
    else if (tag.startsWith("card_")) html = REPORT.card(ctx, +tag.split("_")[1]);
    else { const [a, b] = tag.split("_").slice(1).map(Number); html = REPORT.family(ctx, [a, b]); }
    if (process.env.P83_TICK) html = html.replace("</body>", '<script>window.addEventListener("load",function(){[].forEach.call(document.querySelectorAll(".boxes input"),function(i){i.checked=true;i.dispatchEvent(new Event("change",{bubbles:true}))});});<\/script></body>');
    if (process.env.P83_PAD) html = html.replace("</body>", '<div style="height:' + process.env.P83_PAD + 'mm"></div></body>');
    if (process.env.P83_CSS) html = html.replace("</style>", process.env.P83_CSS + "\n</style>");
    const h = path.join(__dirname, "out/html/" + tag + ".html"), p = path.join(__dirname, "out/" + tag + ".pdf");
    fs.mkdirSync(path.dirname(h), { recursive: true });
    fs.writeFileSync(h, html);
    try { fs.unlinkSync(p); } catch (e) {}
    execFileSync("chromium", ["--headless", "--disable-gpu", "--no-sandbox", "--hide-scrollbars",
      "--no-pdf-header-footer", "--run-all-compositor-stages-before-draw", "--virtual-time-budget=4000",
      "--print-to-pdf=" + p, "file://" + h], { stdio: "ignore", timeout: 90000 });
    const n = pages(p);
    let tail = "";
    try { tail = execFileSync("pdftotext", ["-f", String(n), "-l", String(n), p, "-"], { encoding: "utf8" }).trim(); } catch (e) {}
    console.log(tag.padEnd(14) + n + " 页　末页字数 " + tail.replace(/\s/g, "").length + "　末20字：" + tail.replace(/\s/g, "").slice(-20));
  }
})();
