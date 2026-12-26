/* P80 预览：把真实 ctx 渲染成两份 HTML，供截图验收（不是产品页，故以 _ 开头、不进站点） */
const fs = require("fs");
global.window = global;
eval(fs.readFileSync("web/data.js", "utf8"));
const D = global.DATA;
eval(fs.readFileSync("web/app.js", "utf8"));
eval(fs.readFileSync("web/report.js", "utf8"));
global.DATA = D;
(async () => {
  const ctx = await REPORT.decode(fs.readFileSync("work/p40/share_p26.txt", "utf8").trim());
  fs.writeFileSync("web/_p80_preview_report.html", REPORT.build(ctx));
  fs.writeFileSync("web/_p80_preview_family.html", REPORT.family(ctx, [0, 1]));
  console.log("写出两份预览");
})();
/* 单独预览 credCard（报告很长，整页截图看不清这一节） */
const fs2 = require("fs");
eval(fs2.readFileSync("web/data.js", "utf8"));
const D2 = global.DATA;
eval(fs2.readFileSync("web/app.js", "utf8"));
eval(fs2.readFileSync("web/report.js", "utf8"));
global.DATA = D2;
fs2.writeFileSync("web/_p80_preview_cred.html",
  '<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><style>' + REPORT.CSS +
  '</style></head><body><div class="wrap" style="max-width:860px;margin:24px auto">' +
  REPORT.credCard() + '</div></body></html>');

/* P81：再渲染一份「带口径快照」的 credCard（老链接 vs 快照，说明行不同） */
const fs3 = require("fs");
eval(fs3.readFileSync("web/data.js", "utf8"));
const D3 = global.DATA;
eval(fs3.readFileSync("web/app.js", "utf8"));
eval(fs3.readFileSync("web/report.js", "utf8"));
global.DATA = D3;
(async () => {
  const c3 = await REPORT.decode(fs3.readFileSync("work/p40/share_p26.txt", "utf8").trim());
  const withSnap = REPORT.unpack(REPORT.pack(c3));
  fs3.writeFileSync("web/_p81_preview_cred.html",
    '<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><style>' + REPORT.CSS +
    '</style></head><body><div class="wrap" style="max-width:860px;margin:24px auto">' +
    REPORT.credCard(withSnap) + '</div></body></html>');
  console.log("写出 credCard 预览");
})();
