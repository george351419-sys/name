/* P88：q 滑杆的截图夹具——同一份单字名，分别按 q=0.11 与 q=0.03 出一页纸，检验文案与数值是否跟着 q 走。 */
const fs = require("fs"), path = require("path");
const ROOT = path.resolve(__dirname, "../..");
global.window = global;
eval(fs.readFileSync(path.join(ROOT, "web/data.js"), "utf8")); const D = global.DATA;
eval(fs.readFileSync(path.join(ROOT, "web/app.js"), "utf8"));
eval(fs.readFileSync(path.join(ROOT, "web/report.js"), "utf8")); global.DATA = D;
const prof = JSON.parse(fs.readFileSync(path.join(ROOT, "work/p40/prof_m.json"), "utf8"));
const mk = q => {
  APP.setSingleQ(q);
  const list = APP.generate("陈", prof, { sex: "male", top: 12, tier: "s", radQ: 4, semQ: 3, dupW: 0.03, nat: 1, dual: true, len: 1 });
  return { list, ctx: { surname: "陈", birth: "2026-05-20 08:30", sex: "male", mode: "kx", tier: "s", dialect: 0.05, dupW: 0.03, dual: true, compare: false, prov: "", dupMode: "char", prof, list, singleQ: q } };
};
for (const q of [0.11, 0.03]) {
  const o = mk(q);
  const tag = q === 0.11 ? "hi" : "lo";
  fs.writeFileSync(path.join(__dirname, `family_${tag}.html`), REPORT.family(o.ctx, [0, 1]));
  fs.writeFileSync(path.join(__dirname, `report_${tag}.html`), REPORT.build(o.ctx));
  console.log(q, o.list.slice(0, 2).map(s => s.name + " 同名" + s.dup.toFixed(1) + " 区间" + (s.iv ? s.iv.year.map(v => v.toFixed(0)).join("—") : "")).join(" | "));
}
