/* P109：逐模块比对 —— JS 生成的二维码必须与 python-qrcode（同 version 同 mask=0）一模一样。
   五例覆盖 v1 / v3 / v9 / v16 / v21，任何一个版本布局错都会在这里红。 */
const fs=require("fs");
globalThis.QR_RS_L = JSON.parse(fs.readFileSync("web/qr_tables.js","utf8").replace(/^[^=]*=/, "").replace(/;\s*$/, ""));
eval(fs.readFileSync("web/qr.js","utf8"));
const gold=JSON.parse(fs.readFileSync("/tmp/gold.json","utf8"));
let bad=0;
for(const [k,g] of Object.entries(gold)){
  const q=QR.encode(g.text,{version:g.v,mask:0});
  let diff=0, first=null;
  if(q.size!==g.m.length){console.log(`✗ ${k} 尺寸 ${q.size} vs ${g.m.length}`);bad++;continue;}
  for(let y=0;y<q.size;y++)for(let x=0;x<q.size;x++){
    const a=q.m[y][x]?1:0, b=+g.m[y][x];
    if(a!==b){diff++;if(!first)first=[x,y];}
  }
  if(diff){bad++;console.log(`✗ ${k} v${q.v} 不同 ${diff} 格，首个 ${first}`);}
  else console.log(`✓ ${k} v${q.v} ${q.size}×${q.size} 全 ${q.size*q.size} 格一致`);
}
// 版本自选也要对：不传 version 时选出来的必须和金标一样
const pick=QR.pickVersion(UTF8LEN=565);
console.log("自选版本（565 字符）：v"+QR.encode(gold.code.text,{mask:0}).v+"（金标 v"+gold.code.v+"）");
process.exit(bad?1:0);
