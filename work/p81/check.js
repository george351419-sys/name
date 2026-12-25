/* P81：验证「口径快照随链接走」——快照优先、老链接回落、体积可接受 */
const fs = require("fs");
global.window = global;
eval(fs.readFileSync("web/data.js", "utf8"));
const D = global.DATA;
eval(fs.readFileSync("web/app.js", "utf8"));
eval(fs.readFileSync("web/report.js", "utf8"));
global.DATA = D;
(async () => {
  const ctx = await REPORT.decode(fs.readFileSync("work/p40/share_p26.txt", "utf8").trim());
  const p = REPORT.pack(ctx);
  console.log("快照数组：", JSON.stringify(p.c));
  const back = REPORT.unpack(p);
  console.log("解回：", JSON.stringify(back.cred));
  console.log("有快照时的第一行：", REPORT.credLines(back)[0].slice(0, 60));
  // 模拟「历史链接」：抹掉 c
  const old = REPORT.unpack(Object.assign({}, p, { c: null }));
  console.log("老链接 cred：", old.cred, "｜回落第一行：", REPORT.credLines(old)[0].slice(0, 40));
  // 伪造一份旧口径（粤语 900 字），确认用的是快照而不是当前 data.js
  const fake = REPORT.unpack(Object.assign({}, p, { c: [900, 880, 1223, 20, 19, 12, 10, 2, 88, 1, 9917, "v1.20.0"] }));
  console.log("伪造快照第一行：", REPORT.credLines(fake)[0].slice(0, 40));
  console.log("伪造快照说明里带版本：", REPORT.credCard(fake).indexOf("v1.20.0") > 0);
})();
