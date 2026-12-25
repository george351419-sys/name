/**
 * P93：核实「方言项到底跟不跟姓有关」。
 * 起因：P92 的下一步建议是「按姓氏给撞音率」，但这个建议有个前提——方言项随姓变化。
 * 读代码看，dialectHit(c) 只吃单字的粤拼，不看姓。所以这里用跑数确认一遍，
 * 免得又拿一个读错的结论去改产品。
 * 用法：node work/p93/sur_indep.js
 */
const fs = require("fs"), path = require("path");
const ROOT = path.resolve(__dirname, "../..");
global.window = global;
eval(fs.readFileSync(path.join(ROOT, "web/data.js"), "utf8")); const D = global.DATA;
eval(fs.readFileSync(path.join(ROOT, "web/app.js"), "utf8"));
global.DATA = D;

const prof = JSON.parse(fs.readFileSync(path.join(ROOT, "work/p40/prof_m.json"), "utf8"));
const CTXOPTS = { mode: "kx", dialect: 0.05, dupW: 0.03 };
const GIVENS = ["嘉言", "子涵", "逸之", "承宇", "瑞霖", "清和", "知远", "景行", "书白", "亦安"];
const SUR = ["陈", "吴", "莫", "毕", "武", "徐"];

function dialOf(sn, g1, g2) {
  const ctx = APP.mkCtx(sn, { favored: prof.favored, weights: prof.weights }, CTXOPTS);
  return APP.scoreOne(sn, APP.CH[g1], APP.CH[g2], ctx).parts.dialect;
}

let diff = 0, total = 0;
const base = {};
for (const g of GIVENS) {
  base[g] = dialOf("陈", g[0], g[1]);
  for (const sn of SUR) {
    const v = dialOf(sn, g[0], g[1]);
    total++;
    if (Math.abs(v - base[g]) > 1e-12) { diff++; console.log("  差异：", sn, g, base[g], "→", v); }
  }
}
console.log(`方言项 × 姓：${SUR.length} 个姓 × ${GIVENS.length} 个名 = ${total} 次比对，差异 ${diff} 处`);
console.log(diff === 0
  ? "→ 方言项完全不看姓：撞音只由「名里的字」决定，「按姓氏给撞音率」这个建议在当前实现下会退化成同一个数。"
  : "→ 方言项确实随姓变，按姓统计成立。");

// 真正与姓有关的那层（姓名连读不是忌讳）由 clash 负责，且不进分——顺带确认它不混进 dialect
const ctx = APP.mkCtx("吴", { favored: prof.favored, weights: prof.weights }, CTXOPTS);
const r = APP.scoreOne("吴", APP.CH["广"], APP.CH["德"], ctx);
console.log(`\n吴广德：方言项 ${r.parts.dialect}（1＝没撞单个字的忌讳音），连读提示 ${JSON.stringify(r.clash || null)}`);
console.log("→ 「唔讲得」属于姓名连读的语义层，本系统在方言项里查不到它。");
