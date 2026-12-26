/* P106：勾选后的结论——三种状态截图（未勾 / 勾两条 / 勾满） */
const fs=require("fs"),path=require("path"),cp=require("child_process");
const ROOT=path.resolve(__dirname,"../..");
const src=path.join(ROOT,"web/_p105.html");
let h=fs.readFileSync(src,"utf8");
const tick=(arr)=>h.replace(/<\/body>/, `<script>window.addEventListener("load",function(){[${arr.map(k=>`'${k}'`).join(",")}].forEach(function(k){var b=document.querySelector('input[data-k="'+k+'"]');if(b){b.checked=true;b.dispatchEvent(new Event("change"));}});});</script></body>`);
fs.writeFileSync(path.join(ROOT,"web/_p106_a.html"),tick([]));
fs.writeFileSync(path.join(ROOT,"web/_p106_b.html"),tick(["k_ph","k_cant"]));
const all=[...h.matchAll(/data-k="([a-z_]+)"/g)].map(m=>m[1]);
fs.writeFileSync(path.join(ROOT,"web/_p106_c.html"),tick(all));
console.log("选项：",all.join(" "));
