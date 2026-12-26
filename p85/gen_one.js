/* P85：单字名夹具——用纯前端引擎出一份「姓＋一字」的一页纸与定稿卡，供打印/截图验收。 */
const fs = require("fs"), path = require("path");
const ROOT = path.resolve(__dirname, "../..");
global.window = global;
eval(fs.readFileSync(path.join(ROOT, "web/data.js"), "utf8")); const D = global.DATA;
eval(fs.readFileSync(path.join(ROOT, "web/app.js"), "utf8"));
eval(fs.readFileSync(path.join(ROOT, "web/report.js"), "utf8")); global.DATA = D;
const prof = JSON.parse(fs.readFileSync(path.join(ROOT, "work/p40/prof_m.json"), "utf8"));
const list = APP.generate("陈", prof, { sex: "male", top: 12, tier: "s", radQ: 4, semQ: 3, dupW: 0.03, nat: 1, dual: true, len: 1 });
const ctx = { surname: "陈", birth: "2026-05-20 08:30", sex: "male", mode: "kx", tier: "s", dialect: 0.05, dupW: 0.03, dual: true, compare: false, prov: "", dupMode: "char", prof, list };
fs.writeFileSync(path.join(__dirname, "family.html"), REPORT.family(ctx, [0, 1]));
fs.writeFileSync(path.join(__dirname, "card.html"), REPORT.card(ctx, 0));
console.log(list.map(s => s.name + " " + s.total.toFixed(3) + " 外格" + s.wuge.外格 + " 总格" + s.wuge.总格).join("\n"));
/* P86：顺手出一份报告，给截图用 */
fs.writeFileSync(path.join(__dirname, "report.html"), REPORT.build(ctx));
