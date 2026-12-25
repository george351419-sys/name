/* P94 预览：用真实命盘（work/p94/prof.json）在 node 里跑一遍前端引擎，
   产「结果区顶部·方言查了多少字」与「报告第 4 节」的静态 HTML，供无头 chromium 截图。
   为什么不用真页面：真页面要 Pyodide 加载 bazi_core，无头截图里点不到「生成」按钮。
   这里除了命盘是离线算好的，候选、分数、文案全部走同一份 web/app.js 与 web/report.js。 */
const fs = require("fs");
const path = require("path");
const ROOT = path.resolve(__dirname, "../..");
global.window = global;
global.globalThis = global;
global.DATA = null;
eval(fs.readFileSync(path.join(ROOT, "web/data.js"), "utf8"));
eval(fs.readFileSync(path.join(ROOT, "web/app.js"), "utf8"));
eval(fs.readFileSync(path.join(ROOT, "web/report.js"), "utf8"));

const p = JSON.parse(fs.readFileSync(path.join(__dirname, "prof.json"), "utf8"));
const prof = {
  bazi: p.bazi, dayGan: p.day_gan, dayWx: p.day_wx, sex: p.sex,
  favored: p.favored, caution: p.caution, disliked: p.disliked,
  weights: p.weights, confidence: p.confidence, status: p.decision_status,
  tag: p.wangshuai_tag, geju: p.geju_name, tiaohou: p.tiaohou_yongshen,
};

function mkCtx(surname, list, dialect) {
  return {
    prof: prof, list: list, mode: "kx", surname: surname, tier: "sa", top: list.length,
    dialect: dialect, dual: "on", sex: "female", prov: "", dupMode: "char", gen: "", genPos: 0,
    dupW: 0.03, quota: list.quota || null, gate: "auto",
    birth: "2026年12月21日 10:00",
    stat: list.stat || null, strictStat: list.strictStat || null, relaxFutile: list.relaxFutile || null,
    singleQ: null, prev: null, cx: null, cxTxt: "", voidInfo: null, hist: [],
  };
}

const out = {};
[["毕", 0.05, "bi"], ["吴", 0.05, "wu"]].forEach(([sn, wd, tag]) => {
  const list = APP.generate(sn, prof, {   // bi 取全量，才有命中坑的卡片可截
    mode: "kx", sex: "female", avoid: "", top: (tag === "bi" ? 27 : 10), tier: "sa", dialect: wd,
    dual: "on", prov: "", dupMode: "char", gen: "", genPos: 0, dupW: 0.03, gate: "auto",
    len: 2, radQ: 4, semQ: 3, nat: 1,
  });
  const ctx = mkCtx(sn, list, wd);
  const line = REPORT.blindLine(list, ctx);
  const b = APP.dialBlind(list, sn, wd);
  out[tag] = { n: list.length, line: line, blind: b };
  fs.writeFileSync(path.join(__dirname, "rep_" + tag + ".html"),
    "<!doctype html><meta charset=utf-8><style>" + REPORT.CSS + "</style><body>" +
    '<div style="max-width:900px;margin:24px auto;font:14px/1.8 -apple-system,system-ui,sans-serif">' +
    line + "</div></body>");
  // 完整报告（与「导出报告（HTML）」同一份 build），用来查方言那一节与候选卡片上的新小字
  const full = REPORT.build(ctx);
  fs.writeFileSync(path.join(ROOT, "web/_p95_full_" + tag + ".html"),
    '<!doctype html><meta charset=utf-8><title>P94 报告预览 ' + tag + "</title>" + full);
});
console.log(JSON.stringify(Object.keys(out).map(k => ({ tag: k, n: out[k].n, blind: out[k].blind })), null, 1));
console.log("\n吴（0.05）：", out.wu.line.replace(/<[^>]+>/g, ""));
console.log("\n陈（0.05）：", out.chen.line.replace(/<[^>]+>/g, ""));
console.log("\n吴（0，关）：", out.wu0.line.replace(/<[^>]+>/g, ""));
