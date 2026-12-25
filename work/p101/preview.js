/* P101 预览：把「这些字的五行是怎么定的」那块渲成静态页截图。
   用真生成的候选（APP.generate 跑一次），再用 REPORT.card 渲卡片——与线上同一份代码。 */
const fs = require("fs");
const path = require("path");
const ROOT = path.resolve(__dirname, "../..");
global.window = global;
global.globalThis = global;
global.DATA = null;
global.navigator = { userAgent: "node" };
eval(fs.readFileSync(path.join(ROOT, "web/data.js"), "utf8"));
eval(fs.readFileSync(path.join(ROOT, "web/app.js"), "utf8"));
eval(fs.readFileSync(path.join(ROOT, "web/report.js"), "utf8"));

const prof = JSON.parse(fs.readFileSync(path.join(ROOT, "work/p100/prof_edge.json"), "utf8"));
const r = APP.generate("李", 2, { prof: prof, poolSize: 40, top: 6 });
const list = r.list || r;
const ctx = { prof: prof, list: list, surname: "李", gen: null, dual: "kx", dialect: 0.05 };
const pick = (process.argv[2] || "馨瑾").split("");
const chars = pick.map(c => DATA.chars.find(x => x.c === c) || { c: c });
const body = '<div style="font-size:13px;color:#8b95a6;margin-bottom:8px">候选卡里的那一块 · 「' + pick.join("") + '」</div>' +
  REPORT.wxBasis(chars).replace(/<details/g, "<details open");
const css = REPORT.CSS;
const html = '<!doctype html><meta charset=utf-8><title>P101 五行依据</title><style>' + css +
  '</style><body><div id="p101" style="max-width:980px;margin:22px auto;font:14px/1.7 -apple-system,system-ui,sans-serif">' +
  body + '</div></body>';
fs.writeFileSync(path.join(ROOT, "web/_p101_card.html"), html);
console.log("card → web/_p101_card.html", (html.length / 1024).toFixed(1) + "KB", "| 字:", pick.join(""));
