/* P100 预览：把「为什么是这几个喜用」那块渲成静态页截图。
   数据来自 work/p100/prof_*.json（由 genprof.py 用 bazi_adapter 真排盘得到，与 kernel.js 的 _run 同构）。 */
const fs = require("fs");
const path = require("path");
const ROOT = path.resolve(__dirname, "../..");
global.window = global;
global.globalThis = global;
global.DATA = null;
eval(fs.readFileSync(path.join(ROOT, "web/data.js"), "utf8"));
eval(fs.readFileSync(path.join(ROOT, "web/app.js"), "utf8"));
eval(fs.readFileSync(path.join(ROOT, "web/report.js"), "utf8"));

const cases = [["edge", "出生 10:50（离换时辰只有 10 分钟）"], ["steady", "出生 10:00（稳在时辰中间）"]];
cases.forEach(([tag, desc]) => {
  const prof = JSON.parse(fs.readFileSync(path.join(__dirname, "prof_" + tag + ".json"), "utf8"));
  const blk = REPORT.xiyongBlock(prof).replace("<details", "<details open");
  const html = '<!doctype html><meta charset=utf-8><title>P100 喜用预览 ' + tag + "</title><style>" + REPORT.CSS +
    '</style><body><div style="max-width:960px;margin:26px auto;font:14px/1.8 -apple-system,system-ui,sans-serif">' +
    '<div style="font-size:13px;color:#8b95a6;margin-bottom:10px">生成页命盘区 · ' + desc + "</div>" +
    '<div><b>四柱</b>　' + prof.bazi + '　<span class="pill ok">精算</span> <span class="pill">' + prof.version + "</span></div>" +
    '<div class="kv" style="margin:8px 0 10px"><span>日主 <b>' + prof.dayGan + prof.dayWx + "</b></span>" +
    "<span>旺衰 <b>" + prof.tag + "</b></span><span>格局 <b>" + prof.geju + "</b></span>" +
    "<span>喜用 <b>" + prof.favored.join("、") + "</b></span>" +
    "<span>置信 <b>" + prof.confidence.toFixed(2) + "·" + prof.status + "</b></span></div>" +
    blk + "</div></body>";
  fs.writeFileSync(path.join(ROOT, "web/_p100_" + tag + ".html"), html);
  console.log(tag, "→ web/_p100_" + tag + ".html", (html.length / 1024).toFixed(1) + "KB");
});
