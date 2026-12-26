// P152 对账台：JS 排盘层 vs Python 排盘层（ref.json 为唯一真值）
const fs = require("fs");
const path = require("path");
const dir = __dirname;
global.window = global;
global.Solar = require(path.join(dir, "../../web-js-simple/lib/lunar.js")).Solar;
require(path.join(dir, "../../web/jieqi_table.js"));
require(path.join(dir, "../../web/lunar_table.js"));
require(path.join(dir, "../../web/bazi_js.js"));

const ref = JSON.parse(fs.readFileSync(path.join(dir, process.argv[2] || "ref.json"), "utf8"));
let ok = 0, bad = [];
const F = ["bazi", "rizhu", "gongli", "nongli", "shengxiao", "tsMin", "dst", "sect", "hourOff", "jie"];
function j(x) { return JSON.stringify(x); }
for (const it of ref) {
  const q = it.q, e = it.e;
  let g;
  try { g = BAZIJS.analyze({ y: q.y, m: q.m, d: q.d, h: q.h, mi: q.mi, sex: q.sex, lon: q.lon, truesun: q.truesun, time_basis: q.time_basis }); }
  catch (err) { g = { ok: false, error: err.message }; }
  if (!e.ok) {
    if (!g.ok && g.error === e.error) { ok++; continue; }
    bad.push({ q, want: e.error, got: g.ok ? "OK(不该成功)" : g.error }); continue;
  }
  if (!g.ok) { bad.push({ q, want: "OK", got: g.error }); continue; }
  const diff = [];
  for (const k of F) {
    let a = e[k], b = g[k];
    if (k === "jie") {
      if (a === null || b === null) { if (j(a) !== j(b)) diff.push("jie"); continue; }
      for (const kk of ["day", "name", "time", "exact", "curName", "curTime"]) if (j(a[kk]) !== j(b[kk])) diff.push("jie." + kk + ":" + a[kk] + "≠" + b[kk]);
      continue;
    }
    if (k === "bazi") { a = [].concat(a).join(" "); b = [].concat(b).join(" "); }
    if (j(a) !== j(b)) diff.push(k + ":" + j(a) + "≠" + j(b));
  }
  if (diff.length) bad.push({ q, diff }); else ok++;
}
console.log("一致 " + ok + "/" + ref.length + "，不一致 " + bad.length);
const byKey = {};
for (const b of bad) {
  const key = (b.diff ? b.diff[0].split(":")[0] : "err");
  byKey[key] = (byKey[key] || 0) + 1;
}
console.log("不一致分布：", JSON.stringify(byKey));
for (const b of bad.slice(0, 12)) console.log(j(b));
