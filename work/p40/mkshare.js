/* P40：重建分享链接与站点示例（原 /tmp 脚本已丢失，改为随工程保存） */
const fs=require("fs");global.window=global;
eval(fs.readFileSync("web/data.js","utf8"));const D=global.DATA;
eval(fs.readFileSync("web/app.js","utf8"));eval(fs.readFileSync("web/report.js","utf8"));global.DATA=D;
function ctxOf(profFile,birth,sex){
 const prof=JSON.parse(fs.readFileSync(profFile,"utf8"));
 const list=APP.generate("陈",prof,{sex,top:12,tier:"s",radQ:4,semQ:3,dupW:0.03,nat:1,dual:true});
 return {surname:"陈",birth,sex,mode:"kx",tier:"s",dialect:0.05,dupW:0.03,dual:true,compare:false,prov:"",dupMode:"char",prof,list};
}
(async()=>{
 const a=ctxOf("work/p40/prof_m.json","2026-05-20 08:30","male");
 const b=ctxOf("work/p40/prof_f.json","2026-12-21 10:00","female");
 fs.writeFileSync("work/p40/share_p26.txt", await REPORT.link(a));
 fs.writeFileSync("work/p40/share_p33.txt", await REPORT.link(b));
 fs.writeFileSync("naming-report-site/reports/demo_s.html", REPORT.build(a));
 fs.writeFileSync("naming-report-site/reports/card_s.html", REPORT.card(a,0));
 fs.writeFileSync("naming-report-site/reports/demo_p33.html", REPORT.build(b));
 console.log("m", a.list.map(s=>s.name).join(" "));
 console.log("f", b.list.map(s=>s.name).join(" "));
})();
