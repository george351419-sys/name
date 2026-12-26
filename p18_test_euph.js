/* P18 顺口度对拍：node work/p18_test_euph.js
 * 页面里的 APP 取不到（隔离世界），所以在这里把 data.js/app.js 直接 eval 进 Node。 */
global.window = global;
const fs = require("fs"), path = require("path");
const ROOT = path.join(__dirname, "..");
eval(fs.readFileSync(path.join(ROOT, "web/data.js"), "utf8"));
eval(fs.readFileSync(path.join(ROOT, "web/app.js"), "utf8"));
const APP = global.APP;

const cases = JSON.parse(fs.readFileSync(process.argv[2] || "/tmp/p18_cases.json", "utf8"));
let bad = 0;
for (const c of cases) {
  const t = [c.sT, c.aT, c.bT], i = [c.sI, c.aI, c.bI], f = [c.sF, c.aF, c.bF];
  const got = APP.euphN(t, i, f, c.n, true);
  const ok = Math.abs(got.score - c.score) < 1e-9 && got.pattern === c.pattern;
  if (!ok) { bad++; console.log("✗", c.name, "py", c.score, c.pattern, "js", got.score, got.pattern); }
  else console.log("✓", c.name, got.score, got.pattern, got.items.map(x => `${x[1] > 0 ? "+" : ""}${x[1].toFixed(2)} ${x[0]}`).join("；"));
}
console.log(bad ? `\n${bad} 例不一致` : "\n全部一致");
process.exit(bad ? 1 : 0);
