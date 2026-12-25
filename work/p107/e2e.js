/* P107 端到端：从比较卡的真实数据生成短码 → 写进 tie.html 的链接里 → 浏览器打开截图 */
const fs=require("fs"),path=require("path");
const ROOT=path.resolve(__dirname,"../..");
global.window=global;global.globalThis=global;
eval(fs.readFileSync(path.join(ROOT,"web/data.js"),"utf8"));const D=global.DATA;
eval(fs.readFileSync(path.join(ROOT,"web/app.js"),"utf8"));global.DATA=D;
eval(fs.readFileSync(path.join(ROOT,"web/report.js"),"utf8"));
const prof=JSON.parse(fs.readFileSync(path.join(ROOT,"work/p100/prof_edge.json"),"utf8"));
const list=APP.generate("李",prof,{sex:"female",top:12,tier:"s",radQ:4,semQ:3,dupW:0.03,nat:1,dual:true});
const ctx={prof,list,surname:"李",birth:"2026年12月21日 10:50",dialect:0.05,dupW:0.03};
const html=REPORT.tieCard(ctx,0);
const M=JSON.parse(/var M = (\[[\s\S]*?\]);/.exec(html)[1]);
const CTX=JSON.parse(/var CTX = (\{[\s\S]*?\});/.exec(html)[1]);
const code=APP.tieCode({s:CTX.s,d:CTX.d,r:CTX.r,n:CTX.n,t:M,k:["k_ph","k_cant"],v:CTX.v});
fs.writeFileSync(path.join(ROOT,"work/p107/code.txt"),code);
console.log("码长",code.length,"字符｜开头",code.slice(0,24)+"…");
console.log("链接", "http://127.0.0.1:8899/tie.html#c="+encodeURIComponent(code));
console.log("篡改一位：",APP.tieParse(code.slice(0,-1)+"z")===null?"打不开（对）":"能打开（错！）");
// 只读页里也应该得到同一段话
console.log("同源检查：只读页源码含 tieSay →", fs.readFileSync(path.join(ROOT,"web/tie.html"),"utf8").indexOf("function tieSay")>0);
