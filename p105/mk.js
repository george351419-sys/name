/* P105 预览：比较卡（A5 一张） */
const fs=require("fs"),path=require("path");
const ROOT=path.resolve(__dirname,"../..");
global.window=global;global.globalThis=global;
eval(fs.readFileSync(path.join(ROOT,"web/data.js"),"utf8"));const D=global.DATA;
eval(fs.readFileSync(path.join(ROOT,"web/app.js"),"utf8"));global.DATA=D;
eval(fs.readFileSync(path.join(ROOT,"web/report.js"),"utf8"));
const prof=JSON.parse(fs.readFileSync(path.join(ROOT,"work/p100/prof_edge.json"),"utf8"));
const list=APP.generate("李",prof,{sex:"female",top:12,tier:"s",radQ:4,semQ:3,dupW:0.03,nat:1,dual:true});
const ctx={prof,list,surname:"李",birth:"2026年12月21日 10:50",dialect:0.05,dupW:0.03};
fs.writeFileSync(path.join(ROOT,"web/_p105.html"),REPORT.tieCard(ctx,0));
const ti=APP.tieIndex(list);
console.log("档:",ti.map(o=>o.rank+(o.tieN>1?"×"+o.tieN:"")).join(" "),"| 卡",(fs.readFileSync(path.join(ROOT,"web/_p105.html"),"utf8").length/1024).toFixed(1)+"KB");
