/* 量各段高度（屏幕态，.sheet 固定 210mm 宽，与打印近似）：node work/p83/measure.js family_0_1 */
const fs=require("fs"),path=require("path"),{execFileSync}=require("child_process");
const ROOT=path.resolve(__dirname,"../..");
global.window=global;
eval(fs.readFileSync(path.join(ROOT,"web/data.js"),"utf8")); const D=global.DATA;
eval(fs.readFileSync(path.join(ROOT,"web/app.js"),"utf8"));
eval(fs.readFileSync(path.join(ROOT,"web/report.js"),"utf8")); global.DATA=D;
(async()=>{
  const ctx=await REPORT.decode(fs.readFileSync(path.join(ROOT,"work/p40/share_p26.txt"),"utf8").trim());
  const tag=process.argv[2]||"family_0_1";
  let html = tag==="report"?REPORT.build(ctx): tag.startsWith("card_")?REPORT.card(ctx,+tag.split("_")[1]):REPORT.family(ctx,tag.split("_").slice(1).map(Number));
  const probe=`<script>window.addEventListener("load",function(){
    var s=document.querySelector(".sheet")||document.body, out=[];
    var mm=function(px){return Math.round(px/(96/25.4)*10)/10};
    [].forEach.call(s.children,function(el){
      var st=getComputedStyle(el);
      if(st.display==="none")return;
      out.push((el.className||el.id||el.tagName)+":"+mm(el.getBoundingClientRect().height));
    });
    var pre=document.createElement("pre");pre.id="M";
    pre.textContent="TOTAL "+mm(s.scrollHeight)+"mm | "+out.join(" | ");
    document.body.appendChild(pre);});<\/script>`;
  html=html.replace("</head>",probe+"</head>");
  const h=path.join(__dirname,"out/html/_m_"+tag+".html"); fs.mkdirSync(path.dirname(h),{recursive:true}); fs.writeFileSync(h,html);
  const dom=execFileSync("chromium",["--headless","--disable-gpu","--no-sandbox","--virtual-time-budget=4000","--dump-dom","file://"+h],{encoding:"utf8",timeout:90000});
  const m=dom.match(/<pre id="M">([\s\S]*?)<\/pre>/);
  console.log(m?m[1].replace(/&gt;/g,">"):"没抓到");
})();
