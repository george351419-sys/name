// 读取 stdin 的 JSON（[{y,m,d,h,mi,sex}]），输出纯前端喜用结果
globalThis.window = globalThis;
const L = require("../../web/lib/lunar.js");
globalThis.Solar = L.Solar;
const fs = require("fs"), vm = require("vm"), path = require("path");
const WEB = path.join(__dirname, "..", "..", "web");
vm.runInThisContext(fs.readFileSync(path.join(WEB, "data.js"), "utf8"));
vm.runInThisContext(fs.readFileSync(path.join(WEB, "engine.js"), "utf8"));

let buf = "";
process.stdin.on("data", d => { buf += d; });
process.stdin.on("end", () => {
  const cases = JSON.parse(buf);
  const out = cases.map(c => {
    const pp = ENGINE.paipan(c.y, c.m, c.d, c.h, c.mi, 120);
    const p = ENGINE.profile(pp);
    return {
      bazi: [pp.year, pp.month, pp.day, pp.time].join(" "),
      day_gan: p.dayGan, day_wx: p.me,
      strong: p.strong, favored: p.favored, caution: p.caution, score: p.score,
      wx: p.wx,
    };
  });
  process.stdout.write(JSON.stringify(out));
});
