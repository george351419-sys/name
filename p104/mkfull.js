/* P104 预览②：生成页结果区（带「并列N·比一比」按钮）+ 展开后的比较表，同一屏 */
const fs = require("fs"), path = require("path");
const ROOT = path.resolve(__dirname, "../..");
global.window = global; global.globalThis = global;
eval(fs.readFileSync(path.join(ROOT, "web/data.js"), "utf8")); const D = global.DATA;
eval(fs.readFileSync(path.join(ROOT, "web/app.js"), "utf8")); global.DATA = D;
eval(fs.readFileSync(path.join(ROOT, "web/report.js"), "utf8"));
const prof = JSON.parse(fs.readFileSync(path.join(ROOT, "work/p100/prof_edge.json"), "utf8"));
const list = APP.generate("李", prof, { sex: "female", top: 12, tier: "s", radQ: 4, semQ: 3, dupW: 0.03, nat: 1, dual: true });
const ti = APP.tieIndex(list);
const bt = n => `display:block;margin-top:2px;font:inherit;font-size:10.5px;padding:1px 5px;border:1px solid #c9d6ef;border-radius:5px;background:#fff;color:#1a4fa0;white-space:nowrap`;
const rows = list.map((s, i) => `<tr><td style="white-space:nowrap">${ti[i].rank}${ti[i].tieN > 1 ? `<button style="${bt()}" data-x="${i}">并列${ti[i].tieN}·比一比</button>` : ""}</td>
  <td><b>${s.name}</b></td><td class="mini">${s.wuge.天格}/${s.wuge.人格}/${s.wuge.地格}</td><td>${s.sancai}</td><td class="sc">${s.total.toFixed(3)}</td></tr>`).join("");
const cn = APP.mkCtx("李", { favored: prof.favored, weights: prof.weights }, { mode: "cn", dialect: 0.05, dupW: 0.03 });
const box = APP.tieCompare(list, 0, { surname: "李", cnCtx: cn });
const html = `<!doctype html><meta charset=utf-8><title>P104</title><style>${REPORT.CSS}
body{font:14px/1.7 -apple-system,system-ui,sans-serif;background:#f6f7f9}
.wrap{max-width:1040px;margin:20px auto;background:#fff;padding:16px 18px;border:1px solid #e6e9ef;border-radius:10px}
table{width:100%;border-collapse:collapse;font-size:13px}th,td{padding:5px 8px;border-bottom:1px solid #eef0f4;text-align:left}
th{font-size:12px;color:#6b7688;background:#fafbfc}.mini{color:#8b95a6;font-size:12px}.sc{text-align:right;font-variant-numeric:tabular-nums}
.hd{font-size:12.5px;color:#8b95a6;margin-bottom:6px}
</style><body><div class="wrap">
<div class="hd">生成页结果区 · 李姓 · 2026-12-21 10:50 女 · 12 个候选分成 6 档</div>
<table><thead><tr><th>#</th><th>姓名</th><th>五格（天/人/地）</th><th>三才</th><th>分</th></tr></thead><tbody>${rows}</tbody></table>
<div style="margin:6px 0 0;color:#6b7688;font-size:12.5px">${APP.tieNote(list, ti)}</div>
<div style="margin:10px 0 0;font-size:12.5px;color:#3145a5">↓ 点了「第 1 名 · 并列3·比一比」之后：</div>
${box}</div></body>`;
fs.writeFileSync(path.join(ROOT, "web/_p104_full.html"), html);
console.log("→ web/_p104_full.html", (html.length / 1024).toFixed(1) + "KB");
