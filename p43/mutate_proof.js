/**
 * P43 负向自检：把 P42 那两个 bug 在内存里「重演」一遍，确认金标真的会红。
 * 只读 web/data.js，不写盘。
 * 用法：node work/p43/mutate_proof.js
 */
const fs = require("fs");
const path = require("path");
const ROOT = path.join(__dirname, "..", "..");
global.window = global;
eval(fs.readFileSync(path.join(ROOT, "web/data.js"), "utf8"));
const D = window.DATA;
const G = JSON.parse(fs.readFileSync(path.join(__dirname, "golden.json"), "utf8"));

function strokesBad() {
  let n = 0;
  for (const c in G.chars) {
    const d = D.chars.find(x => x.c === c);
    if (!d) { n++; continue; }
    if (d.kx !== G.chars[c][0] || d.cn !== G.chars[c][1]) n++;
  }
  return n;
}
function surnameBad() {
  let n = 0;
  for (const s in D.surnameChar) {
    const g = G.surnames[s];
    if (!g) continue;
    if (D.surnameChar[s][0] !== g[0] || D.surnameChar[s][1] !== g[1]) n++;
  }
  return n;
}

const base = [strokesBad(), surnameBad()];
console.log("改之前：字表不一致", base[0], "处｜姓氏不一致", base[1], "处");

// 重演 bug ①：批7 的字笔画归零
const h = D.chars.find(x => x.c === "潇");
h.kx = 0;
// 重演 bug ②：姓氏一律 10 画
D.surnameChar["李"] = [10, 10];

const after = [strokesBad(), surnameBad()];
console.log("重演之后：字表不一致", after[0], "处｜姓氏不一致", after[1], "处");
if (after[0] > 0 && after[1] > 0) {
  console.log("✓ 金标能抓住重演（字笔画归零 / 姓氏 10 画兜底）");
  process.exit(0);
}
console.log("✗ 金标没抓住，护栏形同虚设");
process.exit(1);
