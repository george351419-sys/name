/* P105 打印体检：比较卡必须真的落在一张 A5 内。
   不只看李姓那一个盘——把 16 个姓 × 男女两盘全排一遍，挑「同档人数最多」的档去打，
   因为同档人越多、列越窄、行越高，最坏情况在那里。 */
const fs=require("fs"),path=require("path"),cp=require("child_process");
const ROOT=path.resolve(__dirname,"../..");
global.window=global;global.globalThis=global;
eval(fs.readFileSync(path.join(ROOT,"web/data.js"),"utf8"));const D=global.DATA;
eval(fs.readFileSync(path.join(ROOT,"web/app.js"),"utf8"));global.DATA=D;
eval(fs.readFileSync(path.join(ROOT,"web/report.js"),"utf8"));
const profM=JSON.parse(fs.readFileSync(path.join(ROOT,"work/p40/prof_m.json"),"utf8"));
const profF=JSON.parse(fs.readFileSync(path.join(ROOT,"work/p40/prof_f.json"),"utf8"));
const OUT=path.join(ROOT,"work/p105/out"); fs.rmSync(OUT,{recursive:true,force:true}); fs.mkdirSync(OUT,{recursive:true});
function pdfPages(f){const s=fs.readFileSync(f,"latin1");const m=s.match(/\/Type\s*\/Page[^s]/g);return m?m.length:0;}
const SUR=["李","王","张","陈","刘","欧阳","林","黄","周","吴","徐","孙","马","朱","胡","郭"];
let worst=null, npdf=0, bad=[];
for(const sur of SUR){
  for(const [sex,pf] of [["male",profM],["female",profF]]){
    const list=APP.generate(sur,pf,{sex,top:12,tier:"s",radQ:4,semQ:3,dupW:0.03,nat:1,dual:true});
    if(!list||!list.length) continue;
    const ti=APP.tieIndex(list);
    // 同档人数最多的那一档
    const cnt={}; ti.forEach(t=>cnt[t.rank]=(cnt[t.rank]||0)+1);
    let bestRank=null,bestN=0; Object.keys(cnt).forEach(r=>{if(cnt[r]>bestN){bestN=cnt[r];bestRank=+r;}});
    if(bestN<2) continue;
    const i=ti.findIndex(t=>t.rank===bestRank);
    const ctx={prof:pf,list,surname:sur,birth:"2026年12月21日 10:50",dialect:0.05,dupW:0.03};
    const html=REPORT.tieCard(ctx,i);
    // 勾满态也要打：勾选会加一段结论，最长的形态才可能撑破一页（P83 的老教训）
    const allK=[...html.matchAll(/data-k="([a-z_]+)"/g)].map(m=>m[1]);
    const ticked=html.replace(/<\/body>/,'<script>[' + allK.map(function(k){return "'"+k+"'";}).join(",") + '].forEach(function(k){var b=document.querySelector(\'input[data-k="\'+k+\'"]\');if(b){b.checked=true;b.dispatchEvent(new Event("change"));}});<\/script></body>');
    const tag=`${sur}_${sex}_n${bestN}`;
    const h=path.join(OUT,tag+".html"), pdf=path.join(OUT,tag+".pdf");
    fs.writeFileSync(h,html);
    cp.execFileSync("chromium",["--headless","--disable-gpu","--no-sandbox","--no-pdf-header-footer",
      "--print-to-pdf="+pdf,"file://"+h],{stdio:"ignore"});
    const h2=path.join(OUT,tag+"_tick.html"), pdf2=path.join(OUT,tag+"_tick.pdf");
    fs.writeFileSync(h2,ticked);
    cp.execFileSync("chromium",["--headless","--disable-gpu","--no-sandbox","--no-pdf-header-footer",
      "--print-to-pdf="+pdf2,"file://"+h2],{stdio:"ignore"});
    const n2=pdfPages(pdf2); npdf++;
    if(n2!==1) bad.push(tag+"(勾满) → "+n2+" 页");
    const n=pdfPages(pdf); npdf++;
    if(n!==1) bad.push(tag+" → "+n+" 页");
    if(!worst||bestN>worst.n) worst={tag,n:n,bestN:bestN};
  }
}
console.log(`${npdf} 份（空/勾满各一份）比较卡 / 最多同档 ${worst?worst.bestN:0} 个（${worst?worst.tag:""}）→ ${worst?worst.n:0} 页`);
if(bad.length){console.log("✗ 超过一页：",bad.join("；"));process.exit(1);}
console.log(bad.length?"":"✓ 全部 1 页");
const pages={n:npdf,worstN:worst?worst.bestN:0,worstPages:worst?worst.n:0,ver:D.meta.engine};
fs.writeFileSync(path.join(ROOT,"work/p105/pages_card.json"),JSON.stringify(pages,null,1));
