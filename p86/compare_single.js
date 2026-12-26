/* P86：单字名同名「两端对账」——前端 singleIv 与 Python single_iv 逐字比较。
   P85 时这一块只能前端自证；现在两端都有公式，就必须对，否则又是「两套尺」。
   判据：点值相对偏差 ≤0.2%（前端 U 只保留 6 位小数，允许这一点量化误差）。 */
const fs = require("fs"), path = require("path"), cp = require("child_process");
const ROOT = path.resolve(__dirname, "../..");
global.window = global;
eval(fs.readFileSync(path.join(ROOT, "web/data.js"), "utf8")); const D = global.DATA;
eval(fs.readFileSync(path.join(ROOT, "web/app.js"), "utf8"));
global.DATA = D;

const CHARS = ["沐", "潇", "涵", "清", "睿", "伟", "敏", "静", "杰", "丽", "勇", "涛", "艳", "军", "强",
               "泽", "梓", "子", "宇", "一", "宸", "嘉", "辰", "奕", "诺", "妍", "芷", "萱", "琪", "瑾"];
const SUR = ["陈", "欧阳", "张"];

const py = cp.execFileSync("python3", ["-c", `
import json,sys
from naming.duplication import single_iv
chars=json.loads(sys.argv[1]); surs=json.loads(sys.argv[2])
out={}
for s in surs:
    for c in chars:
        d=single_iv(c,s,None)
        out[s+"|"+c]={"per":d["per_year"],"hi":d["per_year_hi"],"lo":d["year"][0],"yhi":d["year"][1],"u":d["u"],"miss":d["miss"]}
print(json.dumps(out))
`, JSON.stringify(CHARS), JSON.stringify(SUR)], { cwd: ROOT, env: Object.assign({}, process.env, { PYTHONPATH: "." }), maxBuffer: 1 << 26 }).toString();
const P = JSON.parse(py);

let worst = 0, worstKey = "", n = 0, bad = [], off = 0, offBad = [];
for (const s of SUR) for (const c of CHARS) {
  const f = APP.singleIv(s, c, "");
  const p = P[s + "|" + c];
  if (!p) continue;
  const rel = Math.abs(f.per - p.per) / Math.max(p.per, 1e-9);
  const inPool = !!(APP.MAP[c] && APP.MAP[c].sh != null);
  if (!inPool) {
    // 池外字：前端没有该字的稀缺度，只能按「无证据字上界 0.08%」兜底 → 必然 ≥ 引擎。
    // 这不是 bug，是缺数据的方向；只要求「不偏低」，不要求相等。
    off++;
    if (f.per + 1e-9 < p.per) offBad.push(s + c + " 前端 " + f.per.toFixed(4) + " < 引擎 " + p.per.toFixed(4));
    continue;
  }
  n++;
  if (rel > worst) { worst = rel; worstKey = s + c + " 前端 " + f.per.toFixed(3) + " 引擎 " + p.per.toFixed(3); }
  if (rel > 0.002) bad.push(s + c + " 前端 " + f.per.toFixed(3) + " 引擎 " + p.per.toFixed(3) + " 差 " + (rel * 100).toFixed(3) + "%");
  // 上界与下界也必须对上（区间不能用同一个近似糊过去）
  const relHi = Math.abs(f.per_hi - p.hi) / Math.max(p.hi, 1e-9);
  if (relHi > 0.002) bad.push(s + c + " 上界 前端 " + f.per_hi.toFixed(3) + " 引擎 " + p.hi.toFixed(3));
  const relLo = Math.abs(f.year[0] - p.lo) / Math.max(p.lo, 1e-9);
  if (relLo > 0.002) bad.push(s + c + " 区间下界 前端 " + f.year[0].toFixed(2) + " 引擎 " + p.lo.toFixed(2));
}
console.log("单字名对账：" + n + " 个池内字，最大相对偏差 " + (worst * 100).toFixed(3) + "%（" + worstKey + "）");
console.log("池外字 " + off + " 个：前端按 0.08% 上界兜底，只要求不偏低 " + (offBad.length ? "✗ " + offBad.join("；") : "✓"));
if (bad.length) { console.log("不一致 " + bad.length + " 处：\n" + bad.slice(0, 10).join("\n")); process.exit(1); }
console.log("上下界也一致 ✓");
