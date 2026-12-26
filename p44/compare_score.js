/**
 * P44：综合分对账（只报差，不判错）。
 * 逐维度比 front(scoreOne) 与 engine(scoring.score) 的分项，并给出「权重 × 分差」的贡献。
 * 用法：node work/p44/compare_score.js
 */
const fs = require("fs");
const path = require("path");
const ROOT = path.join(__dirname, "..", "..");
global.window = global;
eval(fs.readFileSync(path.join(ROOT, "web/data.js"), "utf8"));
/* P146：app.js 的 shapeOf 依赖 window.NAME_EVAL；这一行漏了，shape 会永远挂 0，
   于是「字形 0.05」这一项恒定少给 0.028，看着像前后端不一致，其实是没加载对文件。 */
eval(fs.readFileSync(path.join(ROOT, "web/nameeval.js"), "utf8"));
eval(fs.readFileSync(path.join(ROOT, "web/app.js"), "utf8"));
const A = global.APP;
const G = JSON.parse(fs.readFileSync(path.join(__dirname, "score_golden.json"), "utf8"));
const P = window.DATA.prop, PS = window.DATA.propSum || 100;
const wOf = k => (P[k] || 0) / PS;

const MAP_DIM = [
  ["element", "五行契合", wOf("element")],
  ["coverage", "喜用覆盖", wOf("coverage")],
  ["phonetic", "顺口", wOf("phonetic")],
  ["quality", "字质", wOf("quality")],
  ["shape", "字形", window.DATA.shapeW === undefined ? 0.05 : window.DATA.shapeW],
  ["taste", "雅度", wOf("taste")],
  ["rarity", "稀缺", wOf("rarity")],
  ["colloc", "搭配", wOf("colloc")],
  ["dialect", "方言", wOf("dialect")],
];

const rows = [];
for (const c of G.cases) {
  if (c.skipped) { rows.push({ name: c.name, skipped: true }); continue; }
  /* P146：必须把 bazi 传进 mkCtx，否则 ctx.zodiac 为空 → 五格·梅花的灵格/总格/机缘宫/动爻全算不了，
     shape 直接挂 0，而引擎是 0.05×真分，总分就会差一个恒定 0.028（不是算法不一致，是这里少传一个参数）。 */
  const ctx = A.mkCtx(c.surname, { favored: c.favored, weights: c.weights, bazi: c.bazi },
    { mode: "kx", dialect: window.DATA.dialectW, dupW: (G.meta && G.meta.dup_w) || 0 });
  const r = A.scoreOne(c.surname, A.CH[c.given[0]], A.CH[c.given[1]], ctx);
  const js = { element: r.parts.element, coverage: r.parts.coverage, phonetic: r.parts.phonetic,
    quality: r.parts.quality, shape: r.parts.shape, taste: r.parts.taste, rarity: r.parts.rarity,
    colloc: r.parts.colloc, dialect: r.parts.dialect };
  const py = c.detail;
  const per = {};
  const ALIAS = { taste: "style", element: "element01" };   // 引擎 element 存的是 −1…1 原始值
  for (const [k] of MAP_DIM) {
    const pk = ALIAS[k] || k;
    const pv = py[pk];
    per[k] = { js: js[k], py: pv, d: (pv == null ? NaN : js[k] - pv) };
  }
  rows.push({ name: c.name, chart: c.chart, gated: r.gated,
    total: { js: r.total, py: c.total, d: r.total - c.total }, per,
    neutral: { js: 0, py: (py.neutral_share || 0) * -0.10 } });
}

const med = a => { const b = [...a].sort((x, y) => x - y); return b.length ? b[Math.floor(b.length / 2)] : 0; };
const avg = a => a.length ? a.reduce((x, y) => x + y, 0) / a.length : 0;

console.log("== 逐维度平均分差（前端 − 引擎）与「权重 × 分差」==");
console.log("维度        权重    前端均值  引擎均值   平均分差   权重×分差");
for (const [k, name, w] of MAP_DIM) {
  const vv = rows.filter(r => !r.skipped).map(r => r.per[k]).filter(x => !isNaN(x.py));
  const js = vv.map(x => x.js), py = vv.map(x => x.py), d = vv.map(x => x.d);
  console.log((name + "        ").slice(0, 10),
    w.toFixed(2), "   ",
    avg(js).toFixed(3), "    ", avg(py).toFixed(3), "    ",
    (avg(d) >= 0 ? "+" : "") + avg(d).toFixed(3), "    ",
    (avg(d) * w >= 0 ? "+" : "") + (avg(d) * w).toFixed(4));
}
// 落盘，便于文档与后续轮次复用
const dump = { meta: { cases: rows.length,
    gated: rows.filter(r => r.gated).length },
  dims: MAP_DIM.map(([k, name, w]) => {
    const v = rows.filter(r => !r.skipped).map(r => r.per[k]).filter(x => !isNaN(x.py));
    return { key: k, name, weight: +w.toFixed(4),
      js: +avg(v.map(x => x.js)).toFixed(4), py: +avg(v.map(x => x.py)).toFixed(4),
      d: +avg(v.map(x => x.d)).toFixed(4), contrib: +(avg(v.map(x => x.d)) * w).toFixed(4) };
  }),
  rows: rows.map(r => r.skipped ? { name: r.name, skipped: true } :
    { name: r.name, chart: r.chart, gated: r.gated,
      js: r.total.js, py: r.total.py, d: +r.total.d.toFixed(4),
      dims: Object.fromEntries(Object.entries(r.per).map(([k, v]) => [k, +v.d.toFixed(4)])) }) };
fs.writeFileSync(path.join(__dirname, "score_diff.json"), JSON.stringify(dump));

const tot = rows.filter(r => !r.skipped).map(r => r.total.d);
console.log("\n总分：平均差", (avg(tot) >= 0 ? "+" : "") + avg(tot).toFixed(4),
  "｜中位差", med(tot).toFixed(4),
  "｜范围", Math.min(...tot).toFixed(4), "~", Math.max(...tot).toFixed(4),
  "｜被引擎忌神门槛挡住", rows.filter(r => r.gated).length, "例",
  "（仍给了分项，分数不作对外用）");

console.log("\n== 逐例 ==");
for (const r of rows) {
  if (r.skipped) { console.log((r.name + "        ").slice(0, 9), "引擎判不合格（谐音/字库）"); continue; }
  console.log((r.name + "        ").slice(0, 9), r.chart, r.gated ? "挡" : "过",
    "前端", r.total.js.toFixed(3), "引擎", r.total.py.toFixed(3),
    "差", (r.total.d >= 0 ? "+" : "") + r.total.d.toFixed(3),
    "｜雅度差", (r.per.taste.d >= 0 ? "+" : "") + r.per.taste.d.toFixed(2),
    "｜覆盖差", (r.per.coverage.d >= 0 ? "+" : "") + r.per.coverage.d.toFixed(2),
    "｜字质差", (r.per.quality.d >= 0 ? "+" : "") + r.per.quality.d.toFixed(2));
}
