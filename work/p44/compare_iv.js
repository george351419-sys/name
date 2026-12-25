/**
 * P44：区间双端核对。逐例把前端 ivOf / soundRiskIv 的结果与引擎金标比。
 * 用法：node work/p44/compare_iv.js
 */
const fs = require("fs");
const path = require("path");
const ROOT = path.join(__dirname, "..", "..");
global.window = global;
eval(fs.readFileSync(path.join(ROOT, "web/data.js"), "utf8"));
eval(fs.readFileSync(path.join(ROOT, "web/app.js"), "utf8"));
const A = global.APP;
const G = JSON.parse(fs.readFileSync(path.join(__dirname, "iv_golden.json"), "utf8"));

const r3 = x => Math.round(x * 1000) / 1000;
const r1 = x => Math.round(x * 10) / 10;
let badY = 0, badA = 0, badS = 0, rows = [];
for (const c of G.cases) {
  const g1 = c.given[0], g2 = c.given[1];
  const iv = A.ivOf(c.surname, g1, g2, c.prov);
  const sv = A.soundRiskIv(c.surname, g1, g2, c.prov);
  const dy = [r3(iv.year[0]) - c.year[0], r3(iv.year[1]) - c.year[1]];
  const da = (iv.all == null) !== (c.all == null) ? "尺度不同"
    : (iv.all == null ? 0 : [r1(iv.all[0]) - c.all[0], r1(iv.all[1]) - c.all[1]]);
  const ds = [r3(sv.lo) - c.sound[0], r3(sv.hi) - c.sound[1]];
  // 容差：相对 0.5% 或绝对 0.02，取宽者（两边都是同一模型，差别只来自前端 sh 保留 6 位的舍入）
  const tol = (js, py) => Math.max(0.02, 0.005 * Math.max(Math.abs(js), Math.abs(py), 1e-9));
  const diff = (js, py) => Math.abs(js - py) > tol(js, py);
  const isY = diff(iv.year[0], c.year[0]) || diff(iv.year[1], c.year[1]);
  const isA = da === "尺度不同" || (Array.isArray(da) && (diff(iv.all[0], c.all[0]) || diff(iv.all[1], c.all[1])));
  const isS = diff(sv.lo, c.sound[0]) || diff(sv.hi, c.sound[1]);
  if (isY) badY++;
  if (isA) badA++;
  if (isS) badS++;
  rows.push({
    name: c.surname + c.given, prov: c.prov || "全国", cohort: c.cohort,
    jsY: iv.year.map(r3), pyY: c.year, jsA: iv.all && iv.all.map(r1), pyA: c.all,
    jsS: [r3(sv.lo), r3(sv.hi)], pyS: c.sound, isY, isA, isS,
  });
}
let maxRel = 0;
for (const c of G.cases) {
  const iv = A.ivOf(c.surname, c.given[0], c.given[1], c.prov);
  const sv = A.soundRiskIv(c.surname, c.given[0], c.given[1], c.prov);
  for (const [a, b] of [[iv.year[0], c.year[0]], [iv.year[1], c.year[1]], [sv.lo, c.sound[0]], [sv.hi, c.sound[1]]]) {
    const rel = Math.abs(a - b) / Math.max(Math.abs(b), 1e-9);
    if (rel > maxRel) maxRel = rel;
  }
}
console.log("总例数", rows.length, "｜同龄区间不符", badY, "｜全龄尺不符", badA, "｜同音不符", badS,
  "｜最大相对偏差", (maxRel * 100).toFixed(3) + "%");
console.log("");
console.log("姓名       省   口径      同龄(JS)            同龄(引擎)          全龄(JS)        全龄(引擎)      同音(JS)           同音(引擎)");
for (const r of rows) {
  const f = (v) => v == null ? "—" : (Array.isArray(v) ? v.join("~") : String(v));
  console.log(
    (r.name + "        ").slice(0, 9),
    (r.prov + "     ").slice(0, 4),
    (r.cohort + "         ").slice(0, 9),
    (f(r.jsY) + "                  ").slice(0, 20),
    (f(r.pyY) + "                  ").slice(0, 20),
    (f(r.jsA) + "              ").slice(0, 16),
    (f(r.pyA) + "              ").slice(0, 16),
    (f(r.jsS) + "                 ").slice(0, 19), f(r.pyS));
}
process.exit(badY + badA + badS ? 1 : 0);
