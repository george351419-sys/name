/* P104 预览：档内比较器（第 1 名这一档 3 个名字并排，含「换简体口径」一行） */
const fs = require("fs"), path = require("path");
const ROOT = path.resolve(__dirname, "../..");
global.window = global; global.globalThis = global;
eval(fs.readFileSync(path.join(ROOT, "web/data.js"), "utf8")); const D = global.DATA;
eval(fs.readFileSync(path.join(ROOT, "web/app.js"), "utf8")); global.DATA = D;
eval(fs.readFileSync(path.join(ROOT, "web/report.js"), "utf8"));
const prof = JSON.parse(fs.readFileSync(path.join(ROOT, "work/p100/prof_edge.json"), "utf8"));
const list = APP.generate("李", prof, { sex: "female", top: 12, tier: "s", radQ: 4, semQ: 3, dupW: 0.03, nat: 1, dual: true });
const cnCtx = APP.mkCtx("李", { favored: prof.favored, weights: prof.weights }, { mode: "cn", dialect: 0.05, dupW: 0.03 });
const box = APP.tieCompare(list, 0, { surname: "李", cnCtx });
const html = `<!doctype html><meta charset=utf-8><title>P104</title><style>${REPORT.CSS}
body{font:14px/1.7 -apple-system,system-ui,sans-serif;background:#f6f7f9}
.wrap{max-width:1000px;margin:22px auto;background:#fff;padding:16px 18px;border:1px solid #e6e9ef;border-radius:10px}
.mini{color:#8b95a6;font-size:12px}
</style><body><div class="wrap">
<div class="mini" style="margin-bottom:6px">生成页结果区 · 点「并列3·比一比」展开的样子 · 李姓 2026-12-21 10:50 女</div>
${box}</div></body>`;
fs.writeFileSync(path.join(ROOT, "web/_p104.html"), html);
console.log("→ web/_p104.html", (html.length / 1024).toFixed(1) + "KB");
