/* P109/P110 打印体检：交接纸必须真的落在一张 A5 内（32 份：16 姓 × 男女，挑同档人数最多的那档）。
   四条硬要求，少一条这份体检就是假的：
   ① 页数 = 1；
   ② PDF 里必须有字（P106 那次「1 页」其实是白纸，页数对、内容空）；
   ③ 勾选项必须取卡上真的给了勾选项（data-k）——手写一list 会造出对方根本勾不到的维度；
   ④ P110：纸上印的二维码必须真的能扫出「网址+码」（默认）或「只有码」（raw），
      期望内容写进 work/p110/cases.json，由 work/p110/scan.py 用解码库从 PDF 渲染图上读回来。
      这一条是补 P109 的漏：那次只验了 QR.encode（传了 mask:0），而纸上走的是 QR.svg（没传 mask），
      两者不是同一条路——纸上印的码根本解不出来。 */
const fs = require("fs"), path = require("path"), cp = require("child_process");
const ROOT = path.resolve(__dirname, "../..");
global.window = global; global.globalThis = global;
eval(fs.readFileSync(path.join(ROOT, "web/data.js"), "utf8")); const D = global.DATA;
eval(fs.readFileSync(path.join(ROOT, "web/app.js"), "utf8")); global.DATA = D;
eval(fs.readFileSync(path.join(ROOT, "web/report.js"), "utf8"));
const profM = JSON.parse(fs.readFileSync(path.join(ROOT, "work/p40/prof_m.json"), "utf8"));
const profF = JSON.parse(fs.readFileSync(path.join(ROOT, "work/p40/prof_f.json"), "utf8"));
const RULE = fs.readFileSync(path.join(ROOT, "web/tie.html"), "utf8");
const SITE = (/var SITE = "([^"]+)"/.exec(RULE) || [])[1];
if (!SITE) { console.log("✗ tie.html 里找不到 SITE，没法知道纸上的码指向哪里"); process.exit(1); }
const OUT = path.join(ROOT, "work/p109/out");
fs.rmSync(OUT, { recursive: true, force: true }); fs.mkdirSync(OUT, { recursive: true });
// 交接纸要真的画二维码：把两个脚本拷进 out，否则相对路径 404，纸上永远印「二维码装不下」
for (const f of ["qr.js", "qr_tables.js"]) fs.copyFileSync(path.join(ROOT, "web", f), path.join(OUT, f));
function pdfPages(f) { const s = fs.readFileSync(f, "latin1"); const m = s.match(/\/Type\s*\/Page[^s]/g); return m ? m.length : 0; }
const SUR = ["李", "王", "张", "陈", "刘", "欧阳", "林", "黄", "周", "吴", "徐", "孙", "马", "朱", "胡", "郭"];
const cases = [];
let n = 0, bad = [], worst = null, kmax = 0;

let caseNo = 0;
function runCase(sur, sex, pf, MODE, withName, staleDays, round, whom, chg) {
  const list = APP.generate(sur, pf, { sex, top: 12, tier: "s", radQ: 4, semQ: 3, dupW: 0.03, nat: 1, dual: true });
  if (!list || !list.length) return;
  const ti = APP.tieIndex(list);
  const cnt = {}; ti.forEach(t => cnt[t.rank] = (cnt[t.rank] || 0) + 1);
  let bestRank = null, bestN = 0;
  Object.keys(cnt).forEach(r => { if (cnt[r] > bestN) { bestN = cnt[r]; bestRank = +r; } });
  if (bestN < 2) return;
  const i = ti.findIndex(t => t.rank === bestRank);
  const ctx = { prof: pf, list, surname: sur, birth: "2026年12月21日 10:50", dialect: 0.05, dupW: 0.03 };
  const html = REPORT.tieCard(ctx, i);
  const M = JSON.parse(/var M = (\[[\s\S]*?\]);/.exec(html)[1]);
  const C = JSON.parse(/var CTX = (\{[\s\S]*?\});/.exec(html)[1]);
  const allK = [...new Set([...html.matchAll(/data-k="([a-z_]+)"/g)].map(m => m[1]))];
  kmax = Math.max(kmax, allK.length);
  /* P111：一半的纸带名字、一半不带——两种都得能落在一页里，不能只验舒服的那种 */
  /* P112：抽 4 份用「15 天前签的码」打纸——纸上必须自己说出这件事，否则「旧码的数」会被当成「今天算的」 */
  let x;
  if (staleDays) { const t = new Date(); t.setDate(t.getDate() - staleDays);
    x = String(t.getFullYear()).slice(2) + ("0" + (t.getMonth() + 1)).slice(-2) + ("0" + t.getDate()).slice(-2); }
  const code = APP.tieCode({ s: C.s, d: C.d, r: C.r, n: C.n, t: M, k: allK, v: C.v,
                             f: withName ? "小王" : undefined, x: x, rd: round, w: whom, ch: chg });

  /* 注入必须**同步**放在 </body> 前：--print-to-pdf 不等 setTimeout。
     用 load+setTimeout 会打出一张白纸，而页数仍是 1——那是最容易骗过自己的假通过。 */
  const inj = '<script>(' +
    'function(){' +
    'var m=document.querySelector(\'input[name="hMode"][value="' + MODE + '"]\');' +
    'if(m){m.checked=true;m.dispatchEvent(new Event("change"));}' +
    'var bx=document.querySelectorAll(".boxes input");' +
    'for(var i=0;i<bx.length;i++){bx[i].checked=true;bx[i].dispatchEvent(new Event("change"));}' +
    'window.dispatchEvent(new Event("beforeprint"));})();<\/script>';
  const page = RULE.replace("</body>", inj + "</body>");

  const tag = `${sur}_${sex}_n${bestN}` + (MODE === "raw" ? "_raw" : "") + (staleDays ? "_old" + staleDays : "") + (round ? "_r" + round : "") + (whom ? "_w_" + whom : "") + (chg ? "_ch" : "");
  const h = path.join(OUT, tag + ".html"), pdf = path.join(OUT, tag + ".pdf");
  fs.writeFileSync(h, page);
  cp.execFileSync("chromium", ["--headless", "--disable-gpu", "--no-sandbox", "--no-pdf-header-footer",
    "--virtual-time-budget=9000", "--print-to-pdf=" + pdf, "file://" + h + "#c=" + encodeURIComponent(code)], { stdio: "ignore" });

  const p = pdfPages(pdf); n++;
  let txt = "";
  try { txt = cp.execFileSync("pdftotext", [pdf, "-"], { encoding: "utf8" }); } catch (e) { txt = ""; }
  const nchar = (txt || "").replace(/\s/g, "").length;
  if (p !== 1) bad.push(tag + " → " + p + " 页");
  else if (nchar < 80) bad.push(tag + " 是白纸（PDF 里只有 " + nchar + " 个字）");
  // 纸上必须自述「扫了会发生什么」，两种 mode 的话不一样
  if (MODE === "url" && txt.indexOf("直接打开这一页") < 0) bad.push(tag + " 纸上没写「扫了直接打开」");
  if (MODE === "raw" && txt.indexOf("出来的是一段") < 0) bad.push(tag + " 纸上没写「扫出来是一段文本」");
  // P111：带了名字，纸上就要用名字称呼；没带，就要留「这份是谁打的」那一栏
  if (withName && txt.indexOf("小王 打给你的") < 0) bad.push(tag + " 纸上没写是谁打给你的");
  if (withName && txt.indexOf("他勾的") >= 0) bad.push(tag + " 纸上有名字却还写着「他勾的」");
  if (!withName) {
    if (txt.indexOf("打给你的") >= 0) bad.push(tag + " 没填名字却印出了名字");
    if (txt.indexOf("他勾的") < 0 && txt.indexOf("两边勾的一样") < 0) bad.push(tag + " 纸上既没「他勾的」也没「两边勾的一样」");
  }
  if (txt.indexOf("这份是谁打的") < 0) bad.push(tag + " 纸上没有「这份是谁打的」签名栏");
  // P112：两个时标都得在纸上；旧码还得自己说出来
  if (txt.indexOf("这张纸打于") < 0) bad.push(tag + " 纸上没印「这张纸打于」");
  // P117：常驻「纸的寿命」行——新码写「还有 N 天」+ 到期日，旧码变红写「现在就该重打」
  if (staleDays) {
    if (txt.indexOf("现在就该重打") < 0) bad.push(tag + " 旧码的纸没有「现在就该重打」");
    if (txt.indexOf("天前算的") < 0) bad.push(tag + " 旧码的纸没写「N 天前算的」");
  } else {
    if (txt.indexOf("现在就该重打") >= 0) bad.push(tag + " 新码的纸却冒出「现在就该重打」");
    if (txt.indexOf("就别再拿它比") < 0) bad.push(tag + " 新码的纸没有常驻的寿命提醒");
    if (txt.indexOf("还有 ") < 0 && txt.indexOf("刚好 7 天") < 0) bad.push(tag + " 新码的纸没写还剩几天");
  }

  // P113：续页——第 N 轮要印出来并多两栏；第 1 轮不许冒出这两栏
  if (round && round > 1) {
    if (txt.indexOf("谈第 " + round + " 轮") < 0) bad.push(tag + " 纸上没印「谈第 " + round + " 轮」");
    if (txt.indexOf("上一轮定下的") < 0) bad.push(tag + " 第 " + round + " 轮的纸缺「上一轮定下的」");
  } else {
    if (txt.indexOf("上一轮定下的") >= 0) bad.push(tag + " 第 1 轮的纸却冒出「上一轮定下的」");
  }
  // P114：第 3 轮起要往前多留一格「第一轮定下的」，标题也换成「这几步」；第 2 轮不许有多余那行
  // P116：这摊事给谁挑的——有就印名字，没有就得留一条横线（不是把这一行整行省掉）
  if (txt.indexOf("这摊事是给") < 0 || txt.indexOf("挑的") < 0) bad.push(tag + " 纸上没有「这摊事是给…挑的」这一行");
  var forRe = /是给\s*([^\s]{1,8})\s*挑的/;
  var forM = forRe.exec(txt);
  if (whom) { if (!forM || forM[1] !== whom) bad.push(tag + " 纸上有 w 却没印「给 " + whom + " 挑的」"); }
  else {
    if (forM) bad.push(tag + " 纸上没给谁，却印了「给 " + forM[1] + " 挑的」");
    if (txt.indexOf("不填也行") < 0) bad.push(tag + " 纸上没给谁，也没有「不填也行」的留白提示");
  }
  if (round && round > 2) {
    if (txt.indexOf("第一轮定下的") < 0) bad.push(tag + " 第 " + round + " 轮的纸缺「第一轮定下的」");
    if (txt.indexOf("这几步我们谈到哪") < 0) bad.push(tag + " 第 " + round + " 轮的标题没换成「这几步」");
  } else {
    if (txt.indexOf("第一轮定下的") >= 0) bad.push(tag + " 第 " + (round || 1) + " 轮的纸却冒出「第一轮定下的」");
    if (txt.indexOf("这几步我们谈到哪") >= 0) bad.push(tag + " 第 " + (round || 1) + " 轮的标题却换成「这几步」");
  }
  /* P120：这张纸还作数吗——五条方框必须都印出来（少一个就是少一条要对的） */
  if (txt.indexOf("这纸还作数吗") < 0) bad.push(tag + " 纸上没有「这纸还作数吗」自检清单");
  if ((txt.match(/□/g) || []).length < 5) bad.push(tag + " 自检清单的方框不足 5 个");
  /* P119：后来改过没有——纸上一行；有 ch 印出那句话，没 ch 留手写三格（不许整行省掉） */
  if (txt.indexOf("后来") < 0 || (txt.indexOf("改过") < 0)) bad.push(tag + " 纸上没有「后来改过没有」这一行");
  if (chg) {
    if (txt.indexOf(chg) < 0) bad.push(tag + " 带了「改过」却没印出那句话：" + chg.slice(0, 8));
    if (txt.indexOf("改了什么") >= 0) bad.push(tag + " 带了「改过」却还印着手写空格");
    if (txt.indexOf("改的是主意") < 0) bad.push(tag + " 带了「改过」却没说清「改的是主意，不是数」");
  } else {
    if (txt.indexOf("改了什么") < 0) bad.push(tag + " 没带「改过」却缺手写三格");
  }
  const mv = /码：v(\d+)／每格约 ([\d.]+)mm/.exec(txt);
  if (!mv) bad.push(tag + " 纸上没印码的版本与每格毫米");
  if (!worst || bestN > worst.bestN) worst = { tag, n: p, bestN: bestN, nchar: nchar, qv: mv ? +mv[1] : 0, perMod: mv ? +mv[2] : 0 };
  cases.push({ tag, mode: MODE, named: !!withName, stale: !!staleDays, round: round || 1, chg: !!chg, pdf: path.relative(ROOT, pdf),
               expect: MODE === "url" ? SITE + "#c=" + code : code,
               qv: mv ? +mv[1] : 0, perMod: mv ? +mv[2] : 0 });
}

for (const sur of SUR) for (const [sex, pf] of [["male", profM], ["female", profF]]) runCase(sur, sex, pf, "url", caseNo++ % 2 === 0);
/* raw 只抽 4 份：它改的是纸上的文案与载荷，不是版面；不必把 32 份再打一遍 */
for (const [sur, sex, pf] of [["李", "male", profM], ["王", "female", profF], ["欧阳", "male", profM], ["郭", "female", profF]])
  runCase(sur, sex, pf, "raw", false);
/* P112：抽 4 份用 15 天前的码打——验「纸上自己说出时间差」 */
for (const [sur, sex, pf] of [["陈", "male", profM], ["周", "female", profF], ["孙", "male", profM], ["胡", "female", profF]])
  runCase(sur, sex, pf, "url", false, 15);
/* P113：抽 4 份第 2 轮、2 份第 4 轮——续页的两栏必须出现，且第 1 轮的纸不许出现 */
runCase("吴", "male", profM, "url", true, 0, 2);
runCase("徐", "female", profF, "url", false, 0, 2);
runCase("林", "male", profM, "url", false, 0, 2);
runCase("黄", "female", profF, "url", true, 0, 2);
runCase("郭", "male", profM, "url", false, 0, 4);
runCase("马", "female", profF, "url", true, 0, 4);
/* P114：再加 2 份第 3 轮、1 份第 6 轮——三行与换标题都要真打出来看 */
runCase("罗", "female", profF, "url", true, 0, 3);
runCase("谢", "male", profM, "url", false, 0, 3);
runCase("何", "female", profF, "url", true, 0, 6);
/* P116：3 份带「给谁」（老大/老二/还没生），其余保持不填——两摊事并排放也分得清 */
runCase("吴", "male", profM, "url", true, 0, 0, "老大");
runCase("林", "male", profM, "url", false, 0, 2, "老二");
runCase("何", "female", profF, "url", true, 0, 4, "还没生");
/* P119：3 份「后来改过」——一句话要真印在纸上；最紧的那份（马_female_n4_r4）也带一句，验不破页 */
runCase("张", "male", profM, "url", true, 0, 2, null, "爷爷改主意，要第二个");
runCase("朱", "female", profF, "url", false, 0, 0, null, "妈妈说再等一胎");
runCase("马", "female", profF, "url", true, 0, 4, "还没生", "外婆要第一个");

console.log(`${n} 份交接纸（两边勾满；url ${cases.filter(c => c.mode === "url").length} 份 + raw ${cases.filter(c => c.mode === "raw").length} 份）· 最多同档 ${worst ? worst.bestN : 0} 个（${worst ? worst.tag : ""}）· 最多可勾 ${kmax} 条`);
console.log(`最坏那份：${worst ? worst.n : 0} 页 / PDF 里 ${worst ? worst.nchar : 0} 个字 · 码 v${worst ? worst.qv : 0} · 每格 ${worst ? worst.perMod : 0}mm`);
if (bad.length) { console.log("✗ " + bad.slice(0, 6).join("；") + (bad.length > 6 ? " 等 " + bad.length + " 条" : "")); process.exit(1); }
console.log("✓ 全部 1 页，都不是白纸，纸上都写明了扫了会发生什么");
fs.writeFileSync(path.join(ROOT, "work/p109/pages_handoff.json"),
  JSON.stringify({ n: n, worstPages: worst.n, worstTag: worst.tag, worstN: worst.bestN, worstChars: worst.nchar,
                   kmax: kmax, qv: worst.qv, perMod: worst.perMod,
                   urlN: cases.filter(c => c.mode === "url").length, rawN: cases.filter(c => c.mode === "raw").length,
                   namedN: cases.filter(c => c.named).length, plainN: cases.filter(c => !c.named).length,
                   staleN: cases.filter(c => c.stale).length,
                   roundN: cases.filter(c => c.round > 1).length }, null, 1));
fs.mkdirSync(path.join(ROOT, "work/p110"), { recursive: true });
fs.writeFileSync(path.join(ROOT, "work/p110/cases.json"), JSON.stringify(cases, null, 1));
