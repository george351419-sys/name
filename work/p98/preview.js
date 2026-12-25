/* P98 预览：真页面要 Pyodide 跑 bazi_core，无头里点不到「生成」，所以离线跑一遍前端引擎，
   只为了把「结果区候选数下面那两行」（方言查了多少字 + 撞忌讳音）原样渲出来截图。
   命盘离线算好（work/p94/prof.json），候选与文案全部走同一份 web/app.js 与 web/report.js。 */
const fs = require("fs");
const path = require("path");
const ROOT = path.resolve(__dirname, "../..");
global.window = global;
global.globalThis = global;
global.DATA = null;
eval(fs.readFileSync(path.join(ROOT, "web/data.js"), "utf8"));
eval(fs.readFileSync(path.join(ROOT, "web/app.js"), "utf8"));
eval(fs.readFileSync(path.join(ROOT, "web/report.js"), "utf8"));

const p = JSON.parse(fs.readFileSync(path.join(ROOT, "work/p94/prof.json"), "utf8"));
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

const cases = [["李", 0.05, "li"], ["陈", 0.05, "chen"], ["李", 0, "li0"]];
const out = [];
cases.forEach(([sn, wd, tag]) => {
  const list = APP.generate(sn, prof, {
    mode: "kx", sex: "female", avoid: "", top: 24, tier: "sa", dialect: wd,
    dual: "on", prov: "", dupMode: "char", gen: "", genPos: 0, dupW: 0.03, gate: "auto",
    len: 2, radQ: 4, semQ: 3, nat: 1,
  });
  const ctx = mkCtx(sn, list, wd);
  const head = '<div style="margin-bottom:8px"><b>候选 ' + list.length + ' 个</b>' +
    '<span class="mini">从 ' + list.poolSize + ' 个可用字里枚举 ' + (list.scanned / 1000).toFixed(0) +
    'k 组、按综合分排序，点一行看分项</span></div>';
  const html = head + REPORT.blindLine(list, ctx) + REPORT.tabooLine(list, ctx);
  fs.writeFileSync(path.join(ROOT, "web/_p98_" + tag + ".html"),
    '<!doctype html><meta charset=utf-8><title>P98 结果区 ' + tag + '</title><style>' + REPORT.CSS +
    '</style><body><div style="max-width:960px;margin:26px auto;font:14px/1.8 -apple-system,system-ui,sans-serif">' +
    '<div style="font-size:13px;color:#8b95a6;margin-bottom:10px">生成页结果区顶部（姓 ' + sn +
    '，方言权重 ' + wd + '）——这两行就是本轮新增的「本批现算」</div>' + html + "</div></body>");
  out.push({ tag: tag, n: list.length, hits: APP.tabooReach(list, wd).hits.length,
             pool: APP.tabooReach(list, wd).pool.length });
  console.log("\n【" + sn + " · 权重 " + wd + "】", REPORT.tabooLine(list, ctx).replace(/<[^>]+>/g, ""));
});
console.log("\n" + JSON.stringify(out));
