/* P103 第二张图：定稿卡上那行「第 k 名（与另外 m 个并列）· 不是排名证书」 */
const fs = require("fs"), path = require("path");
const ROOT = path.resolve(__dirname, "../..");
global.window = global; global.globalThis = global;
eval(fs.readFileSync(path.join(ROOT, "web/data.js"), "utf8")); const D = global.DATA;
eval(fs.readFileSync(path.join(ROOT, "web/app.js"), "utf8")); global.DATA = D;
eval(fs.readFileSync(path.join(ROOT, "web/report.js"), "utf8"));
const prof = JSON.parse(fs.readFileSync(path.join(ROOT, "work/p100/prof_edge.json"), "utf8"));
const list = APP.generate("李", prof, { sex: "female", top: 12, tier: "s", radQ: 4, semQ: 3, dupW: 0.03, nat: 1, dual: true });
const ctx = { prof, list, surname: "李", sex: "female", birth: "2026-12-21 10:50", dual: "kx", dialect: 0.05, dupW: 0.03 };
fs.writeFileSync(path.join(ROOT, "web/_p103_card.html"), REPORT.card(ctx, 0));
console.log("→ web/_p103_card.html", list[0].name, list[0].total.toFixed(3));
