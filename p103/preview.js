/* P103 预览：并列名次在生成页表格与报告里的样子。用真生成的候选。 */
const fs = require("fs"), path = require("path");
const ROOT = path.resolve(__dirname, "../..");
global.window = global; global.globalThis = global;
eval(fs.readFileSync(path.join(ROOT, "web/data.js"), "utf8")); const D = global.DATA;
eval(fs.readFileSync(path.join(ROOT, "web/app.js"), "utf8"));
global.DATA = D;
eval(fs.readFileSync(path.join(ROOT, "web/report.js"), "utf8"));

const prof = JSON.parse(fs.readFileSync(path.join(ROOT, "work/p100/prof_edge.json"), "utf8"));
const list = APP.generate("李", prof, { sex: "female", top: 12, tier: "s", radQ: 4, semQ: 3, dupW: 0.03, nat: 1, dual: true });
const ti = APP.tieIndex(list);
const rows = list.map((s, i) => `<tr><td>${ti[i].rank}${ti[i].tieN > 1 ? `<span style="display:block;color:#8b95a6;font-size:11px">并列${ti[i].tieN}</span>` : ""}</td>
  <td><b>${s.name}</b></td><td class="mini">${s.wuge.天格}/${s.wuge.人格}/${s.wuge.地格}</td><td>${s.sancai}</td><td class="sc">${s.total.toFixed(3)}</td></tr>`).join("");
const html = `<!doctype html><meta charset=utf-8><title>P103</title><style>${REPORT.CSS}
body{font:14px/1.7 -apple-system,system-ui,sans-serif;background:#f6f7f9}
.wrap{max-width:960px;margin:22px auto;background:#fff;padding:18px 20px;border:1px solid #e6e9ef;border-radius:10px}
table{width:100%;border-collapse:collapse;font-size:13px}th,td{padding:5px 8px;border-bottom:1px solid #eef0f4;text-align:left}
th{font-size:12px;color:#6b7688;background:#fafbfc}.mini{color:#8b95a6;font-size:12px}.sc{text-align:right;font-variant-numeric:tabular-nums}
</style><body><div class="wrap">
<div style="font-size:13px;color:#8b95a6;margin-bottom:8px">生成页结果区 · 李姓 · 2026-12-21 10:50 女</div>
<table><thead><tr><th>#</th><th>姓名</th><th>五格（天/人/地）</th><th>三才</th><th>分</th></tr></thead><tbody>${rows}</tbody></table>
<div style="margin:8px 0 0;color:#6b7688;font-size:12.5px">${APP.tieNote(list, ti)}</div>
</div></body>`;
fs.writeFileSync(path.join(ROOT, "web/_p103.html"), html);
console.log("→ web/_p103.html", (html.length / 1024).toFixed(1) + "KB |", ti.map(o => o.rank + (o.tieN > 1 ? "×" + o.tieN : "")).join(" "));
