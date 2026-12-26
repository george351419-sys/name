const fs = require("fs");
global.window = global;
eval(fs.readFileSync("web/data.js", "utf8"));
eval(fs.readFileSync("web/app.js", "utf8"));
const APP = global.APP;

const prof = { favored: ["木", "金", "火"], weights: { 木: 1.0, 金: 0.8, 火: 0.7, 土: -0.4, 水: 0.3 }, caution: ["土"], disliked: [] };
for (const sex of ["female", "male"]) {
  const A = APP.generate("李", prof, { tier: "s", mode: "kx", sex, dialect: 0, dual: true, top: 30 });
  const B = APP.generate("李", prof, { tier: "s", mode: "kx", sex, dialect: 0.20, dual: true, top: 30 });
  const pick = x => x.map(s => s.name).join(" ");
  console.log(`\n[${sex}] 池 ${A.poolSize}`);
  console.log("wd=0   :", pick(A).slice(0, 120));
  console.log("wd=0.20:", pick(B).slice(0, 120));
  const slim = x => x.map(s => s.name + "|" + s.parts.dialect);
  console.log("方言<1 的（wd=0）：", slim(A).filter(s => !s.endsWith("|1")).join(" ") || "无");
  console.log("下沉：", A.map(s => s.name).filter(n => !B.some(s => s.name === n)).join(" ") || "无");
  console.log("新进：", B.map(s => s.name).filter(n => !A.some(s => s.name === n)).join(" ") || "无");
}

// 定点：含粤语忌音节的字
const cases = ["书", "诗", "苏", "芃", "艺"];
for (const ch of cases) {
  const c = DATA.chars.find(x => x.c === ch);
  console.log(ch, "粤拼", c.j, "字义", c.w, "音韵", c.y, "方言扣", c._dpen, "命中", c._dhit ? c._dhit.kind + c._dhit.word : "无");
}
