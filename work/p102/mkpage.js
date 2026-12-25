/**
 * P102：读音与字形——「选了会怎样」。
 *   ① 顺口度九条规则逐条实测触发率（前端 euphN 与 naming/euphony.py 逐条同值）
 *   ② 康熙 / 简体双口径：名池笔画差 + 32 盘实排差分（前 10 重叠、名次变动、分差）
 * 数据全部现算，不抄第二份。用法：node work/p102/mkpage.js [--check]
 */
const fs = require("fs"), path = require("path");
const ROOT = path.resolve(__dirname, "../..");
global.window = global; global.globalThis = global;
eval(fs.readFileSync(path.join(ROOT, "web/data.js"), "utf8")); const D = global.DATA;
eval(fs.readFileSync(path.join(ROOT, "web/app.js"), "utf8"));
global.DATA = D;

const SURNAMES = ["陈", "欧阳", "张", "黄", "李", "王", "刘", "赵", "吴", "周", "郑", "徐", "孙", "朱", "高", "林"];
const PROFS = [["work/p40/prof_m.json", "male"], ["work/p40/prof_f.json", "female"]];
const r3 = x => Math.round(x * 1000) / 1000;

/* ---------- 规则表（文案与系数都要能被源码校验） ---------- */
const RULES = [
  ["平仄·三音节全交替", "+0.16", "0.16", "平仄全交替"],
  ["平仄·三音节一处相同", "+0.06", "0.06", "平仄一处相同"],
  ["平仄·三音节全同", "−0.20", "0.20", "全名同平或同仄"],
  ["平仄·两音节（复姓）", "+0.04／−0.10", "0.04", "两音节相间 +0.04／相同 −0.10", "平仄相间"],
  ["同调·三字同调", "−0.08", "0.08", "三字同调"],
  ["同调·相邻同调", "−0.07/处", "0.07", "相邻同调"],
  ["同调·上声连读", "−0.06/处", "0.06", "上声连读要变调"],
  ["收尾·去声干脆", "+0.06", "0.06", "去声收尾，喊起来干脆"],
  ["收尾·上声被吞", "−0.05", "0.05", "上声收尾，尾音容易被吞"],
  ["声韵·同音节重复", "−0.25/处", "0.25", "同音节重复"],
  ["声韵·双声", "−0.09/处", "0.09", "双声"],
  ["声韵·叠韵", "−0.09/处", "0.09", "叠韵"],
  ["开口度·开口收尾", "+0.08", "0.08", "开口收尾"],
  ["开口度·鼻音收尾", "+0.01", "0.01", "鼻音收尾"],
  ["开口度·细音收尾", "−0.03", "0.03", "细音收尾"],
  ["鼻音·全名鼻音连缀", "−0.05", "0.05", "全名鼻音连缀"],
  ["五音·同五音叠加（euphN 之外，scoreOne 里）", "−0.05", "0.05", "五音同值"],
];

const plates = [];
for (const [pf, sex] of PROFS) {
  const prof = JSON.parse(fs.readFileSync(path.join(ROOT, pf), "utf8"));
  for (const sn of SURNAMES) {
    const list = APP.generate(sn, prof, { sex, top: 40, tier: "s", radQ: 4, semQ: 3, dupW: 0.03, nat: 1, dual: true });
    if (!list || list.length < 6) continue;
    const given = list.map(x => x.given || null).filter(Boolean);
    const names = list.map(x => x.name || x.given).filter(Boolean);
    plates.push({ sn, sex, prof, given, names });
  }
}

/* ---------- ① 顺口规则触发统计 ---------- */
const hit = RULES.map(() => 0);
let cand = 0, sumPh = 0, phMin = 1, phMax = 0;
const patCnt = {};
for (const pl of plates) {
  const ctx = APP.mkCtx(pl.sn, { favored: pl.prof.favored, weights: pl.prof.weights },
    { mode: "kx", dialect: 0.05, dupW: 0.03 });
  for (let i = 0; i < pl.given.length; i++) {
    const g = pl.given[i]; if (!g) continue;
    const a = APP.CH[g[0]], b = APP.CH[g[1]]; if (!a || !b) continue;
    const r = APP.scoreOne(pl.sn, a, b, ctx);
    cand++;
    const ph = r.euph.score;
    sumPh += ph; phMin = Math.min(phMin, ph); phMax = Math.max(phMax, ph);
    patCnt[r.euph.pattern] = (patCnt[r.euph.pattern] || 0) + 1;
    const notes = r.euph.notes || [];
    RULES.forEach((rule, k) => {
      if (k === RULES.length - 1) {
        // 五音同值：不出现在 notes 里，靠判定重算
        const wa = (a.v || "").split("·")[0], wb = (b.v || "").split("·")[0];
        if (wa && wa === wb) hit[k]++;
        return;
      }
      if (notes.some(t => t.indexOf(rule[4] || rule[3]) >= 0)) hit[k]++;
    });
  }
}
const phAvg = sumPh / cand;

/* ---------- ② 双口径：名池笔画差 ---------- */
const chDiff = D.chars.filter(c => c.kx !== c.cn).length;
const wxDiff = D.chars.filter(c => c.mw !== c.mn).length;

/* ---------- ② 双口径：32 盘实排差分 ---------- */
let ov10 = [], rankMove = [], dTotal = [], dShape = [], sancaiChg = 0, renChg = 0, n = 0, zeroDiff = 0;
let tieTop10 = [], gapTop10 = [];
for (const pl of plates) {
  const base = { favored: pl.prof.favored, weights: pl.prof.weights };
  const rowOf = mode => {
    const ctx = APP.mkCtx(pl.sn, base, { mode, dialect: 0.05, dupW: 0.03 });
    return pl.given.map((g, i) => {
      const a = APP.CH[g[0]], b = APP.CH[g[1]];
      const r = APP.scoreOne(pl.sn, a, b, ctx);
      return { i, name: pl.names[i], total: r.total, shape: r.parts.shape, sancai: r.sancai, ren: r.renWx };
    }).filter(x => x);
  };
  const kx = rowOf("kx").sort((x, y) => y.total - x.total);
  const cn = rowOf("cn").sort((x, y) => y.total - x.total);
  const setK = new Set(kx.slice(0, 10).map(x => x.i)), setC = new Set(cn.slice(0, 10).map(x => x.i));
  let ov = 0; setK.forEach(i => { if (setC.has(i)) ov++; });
  ov10.push(ov);
  // 同分并列规模：前 10 名里与相邻名次同分的有几个；以及前 10 名的分差跨度
  let tie = 0;
  for (let k = 1; k < Math.min(10, kx.length); k++) {
    if (Math.abs(kx[k].total - kx[k - 1].total) < 1e-9) tie++;
  }
  tieTop10.push(tie);
  if (kx.length >= 10) gapTop10.push(r3(kx[0].total - kx[9].total));
  const posK = {}, posC = {};
  kx.forEach((x, k) => posK[x.i] = k + 1); cn.forEach((x, k) => posC[x.i] = k + 1);
  let mv = 0;
  kx.forEach(x => { mv = Math.max(mv, Math.abs(posK[x.i] - posC[x.i])); });
  rankMove.push(mv);
  const mK = new Map(kx.map(x => [x.i, x])), mC = new Map(cn.map(x => [x.i, x]));
  mK.forEach((x, i) => {
    const y = mC.get(i); if (!y) return;
    n++;
    const dt = Math.abs(x.total - y.total);
    dTotal.push(dt); if (dt < 1e-9) zeroDiff++;
    dShape.push(Math.abs(x.shape - y.shape));
    if (x.sancai !== y.sancai) sancaiChg++;
    if (x.ren !== y.ren) renChg++;
  });
}
const med = a => { const b = [...a].sort((x, y) => x - y); return b.length ? b[Math.floor(b.length / 2)] : 0; };
const S = {
  ver: D.meta.engine,
  plates: plates.length, cand, phAvg: r3(phAvg), phMin, phMax,
  hit,
  chDiff, wxDiff, poolN: D.chars.length,
  ov10avg: r3(ov10.reduce((a, b) => a + b, 0) / ov10.length), ov10min: Math.min(...ov10),
  rankMoveMax: Math.max(...rankMove), rankMoveAvg: r3(rankMove.reduce((a, b) => a + b, 0) / rankMove.length),
  dTotalMed: r3(med(dTotal)), dTotalMax: r3(Math.max(...dTotal)),
  dShapeMed: r3(med(dShape)),
  zeroDiffPct: r3(100 * zeroDiff / n),
  tieAvg: r3(tieTop10.reduce((a, b) => a + b, 0) / tieTop10.length), tieMax: Math.max(...tieTop10),
  gapMed: r3(med(gapTop10)),
  sancaiPct: r3(100 * sancaiChg / n), renPct: r3(100 * renChg / n), pairN: n,
  patCnt,
};

/* ---------- 页面 ---------- */
const pct = x => (100 * x / S.cand).toFixed(1) + "%";
const f1 = x => x.toFixed(1), f2 = x => x.toFixed(2);
const ruleRows = RULES.map((r, k) =>
  `<tr><td>${r[0]}</td><td class="c"><b>${r[1]}</b></td><td class="c">${S.hit[k]}` +
  `${S.hit[k] === 0 ? ' <span class="mini">本批 0 次</span>' : ""}</td>` +
  `<td class="c">${pct(S.hit[k])}</td><td class="mini">${r[3]}</td></tr>`).join("");
const html = `<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>读音与字形：选了会怎样 · v${S.ver}</title>
<style>
body{margin:0;background:#f6f7f9;color:#1f2430;font:15px/1.75 -apple-system,"PingFang SC","Microsoft YaHei",sans-serif}
.wrap{max-width:1000px;margin:0 auto;padding:28px 20px 60px}
h1{font-size:23px;margin:0 0 4px}.sub{color:#6b7688;font-size:13px;margin-bottom:18px}
h2{font-size:17px;margin:26px 0 8px;padding-left:9px;border-left:3px solid #2b6cf6}
.card{background:#fff;border:1px solid #e6e9ef;border-radius:10px;padding:14px 16px;margin:10px 0}
table{width:100%;border-collapse:collapse;font-size:13px}
th,td{text-align:left;padding:6px 8px;border-bottom:1px solid #eef0f4;vertical-align:top}
th{color:#6b7688;font-weight:600;font-size:12px;background:#fafbfc}
td.c{text-align:center}.mini{color:#8b95a6;font-size:12px}
.big{font-size:24px;font-weight:700;color:#111}
.note{background:#fffbe8;border:1px solid #f2e2b0;border-radius:8px;padding:10px 12px;font-size:13px;color:#6b5a1f;margin:10px 0}
a{color:#2b6cf6;text-decoration:none}code{background:#f1f3f7;border-radius:4px;padding:1px 4px;font-size:12px}
</style></head><body><div class="wrap">
<h1>读音与字形：选了会怎样</h1>
<div class="sub">引擎 ${S.ver} · 由 <code>work/p102/mkpage.js</code> 现算 · ${S.plates} 盘 / ${S.cand} 个候选</div>

<div class="card"><b>一句话：</b>读音（顺口度）是九条规则加减出来的，字形（五格三才）是两套笔画口径算出来的——
两者都不是感觉，也都能把「换个口径会怎样」算给你看。这一页把两件事的规则和实测后果摆出来。</div>

<h2>一、顺口度：九条规则，条条有系数</h2>
<div class="card">基准 <b>0.60</b>，上下限 0—1。系数与 <code>naming/euphony.py</code>、<code>web/app.js</code> 的 <code>euphN</code> 逐条同值（有测试钉住）。
<div class="mini" style="margin:6px 0">本批实测：${S.cand} 个候选，平均 <b>${S.phAvg.toFixed(2)}</b>，最低 ${S.phMin.toFixed(2)}、最高 ${S.phMax.toFixed(2)}。</div>
<table><thead><tr><th>规则</th><th class="c">系数</th><th class="c">本批触发</th><th class="c">占比</th><th>说明</th></tr></thead>
<tbody>${ruleRows}</tbody></table>
<div class="mini" style="margin-top:8px">「触发次数」是<b>名字个数</b>，不是处数：一个名字里有两处双声也只算一次。所以占比可以超过 100% 之和——同一个名字会同时踩好几条。
<br><b>注意最后一条</b>：五音同值 −0.05 不在 <code>euphN</code> 里，在 <code>scoreOne</code> 里，所以它不会出现在候选卡的「顺口度」明细行里——这是已知的呈现缺口，不是没算。</div></div>

<h2>二、顺口度回答不了什么</h2>
<div class="card">它只看声母、韵母、声调，<b>完全不看字义</b>。所以：
<div style="margin:6px 0">「诗婷」和「尸停」在它眼里是同一个分数；「王富贵」与「王一诺」也不因雅俗有别。它回答的是「念着顺不顺、喊得远不远」，不回答「像不像人名」。</div>
<div class="mini">这也是为什么它在总分里只占 <b>12%</b>（方言扣掉后为 0.114），而且明显低于五行契合的 38%。
如果两个名字分数只差 0.003 这个量级，别用顺口度去解释谁更好——那是误差带。</div></div>

<h2>三、字形：两套笔画口径差多少（名池 ${S.poolN} 字）</h2>
<div class="card">
<div class="k">康熙 ≠ 简体的笔画：<b class="big">${S.chDiff}</b> 字（${(100 * S.chDiff / S.poolN).toFixed(1)}%）</div>
<div class="k">数理五行随之不同：<b class="big">${S.wxDiff}</b> 字（${(100 * S.wxDiff / S.poolN).toFixed(1)}%）</div>
<div class="mini" style="margin-top:8px">原因不是谁算错：康熙口径按繁体字身算（为→爲 12 画、说→說 14 画），简体口径按今天写字的笔画（Unihan kTotalStrokes）。
两套都「对」，因为它们回答的是两个问题：字书上这个字几画 / 我今天签这个名字几画。</div></div>

<h2>四、换口径会怎样：${S.plates} 盘实排</h2>
<div class="card"><table><thead><tr><th>指标</th><th class="c">实测</th><th>怎么读</th></tr></thead><tbody>
<tr><td>前 10 名重叠（平均）</td><td class="c"><b>${f2(S.ov10avg)}/10</b></td><td class="mini">最差的一盘只剩 ${S.ov10min} 个重合——也就是换口径真会换掉一半榜单</td></tr>
<tr><td>单个名字名次最大变动</td><td class="c"><b>${S.rankMoveMax}</b> 位</td><td class="mini">平均 ${f1(S.rankMoveAvg)} 位；变动来自「三才生克」和「人格落喜用」两处</td></tr>
<tr><td>总分差：为 0 的占</td><td class="c"><b>${f1(S.zeroDiffPct)}%</b></td><td class="mini">中位 ${S.dTotalMed.toFixed(3)}、最大 ${S.dTotalMax.toFixed(3)}——多数名字换口径后<b>分数一模一样</b></td></tr>
<tr><td>前 10 名里同分并列（平均 / 最多）</td><td class="c"><b>${f1(S.tieAvg)}</b> 处 / ${S.tieMax} 处</td><td class="mini">前 10 名的总分跨度中位只有 <b>${S.gapMed.toFixed(3)}</b>——榜单本身就挤</td></tr>
<tr><td>三才组合变化</td><td class="c"><b>${f1(S.sancaiPct)}%</b></td><td class="mini">${S.pairN} 对同名校验里，三才（天人地）变了这么多次</td></tr>
<tr><td>人格数理五行变化</td><td class="c"><b>${f1(S.renPct)}%</b></td><td class="mini">人格是五格里唯一带「落喜用 +0.15」的位置，它一变，分就变</td></tr>
</tbody></table>
<div class="mini" style="margin-top:8px"><b>两个数字看着矛盾，读法要说清：</b>${f1(S.zeroDiffPct)}% 的名字换口径后总分<b>一分不差</b>，可单个名字的名次仍能挪 ${S.rankMoveMax} 位——
因为前 10 名里有 ${f1(S.tieAvg)} 处同分并列（最多 ${S.tieMax} 处），整张榜的总分跨度中位只有 ${S.gapMed.toFixed(3)}。
<b>在这么挤的榜上，名次是相对的、不稳的</b>；分差才是可比的量。
所以别把「${S.rankMoveMax} 位」读成「换口径把好名字判错了」，它读作「这个名字本来就和上下几位分不出高下」。
换口径不是修正错误，是换一套约定；要紧的是<b>知道自己在用哪套</b>——报告和定稿卡上都写明当前口径。</div></div>

<div class="note"><b>边界：</b>
① 两套笔画各有出处，但都没有「唯一正解」的地位；同一份地方志里两种写法并存是常态。
② 五格三才是日本传进来的姓名学（熊崎式），中国命理传统里没有这一套——它在这里只占 7%，且 81 数理权重为 0。
③ 顺口度是规则，不是语音学测量：它不管轻声、儿化、方言腔调，也不管连读变调（只在上声连读时扣一处）。
④ 本页所有数字都是本批 ${S.cand} 个候选的实测，换命盘、换姓氏池会变。</div>

<div class="mini" style="margin-top:22px"><a href="./">← 回生成页</a>　·　<a href="wx_basis.html">一个字的五行凭什么</a>　·　<a href="caliber.html">口径与边界</a>　·　<a href="pits.html">已知坑</a>　·　<a href="changelog.html">版本对照</a></div>
</div></body></html>`;

const out = path.join(ROOT, "web/read_shape.html");
const statPath = path.join(__dirname, "stats.json");
if (process.argv.includes("--check")) {
  const old = JSON.parse(fs.readFileSync(statPath, "utf8"));
  const bad = [];
  ["cand", "phAvg", "chDiff", "wxDiff", "ov10min", "rankMoveMax", "pairN"].forEach(k => {
    if (old[k] !== S[k]) bad.push(k + " " + old[k] + "≠" + S[k]);
  });
  if (JSON.stringify(old.hit) !== JSON.stringify(S.hit)) bad.push("规则触发数变了");
  const h = fs.readFileSync(out, "utf8");
  if (h.indexOf(S.ver) < 0) bad.push("版本不是 " + S.ver);
  if (h.indexOf(String(S.cand)) < 0) bad.push("页面缺候选数");
  if (h.indexOf(S.ov10min + "/10") >= 0) bad.push("最差重叠写法被判成平均");
  console.log("read_shape 自检：" + (bad.length ? bad.join("；") : "通过"));
  process.exit(bad.length ? 1 : 0);
}
fs.writeFileSync(statPath, JSON.stringify(S, null, 1));
fs.writeFileSync(out, html);
console.log(`写出 web/read_shape.html（${(Buffer.byteLength(html) / 1024).toFixed(1)} KB）｜${S.plates} 盘 / ${S.cand} 候选｜前10重叠 ${S.ov10avg}｜口径差 笔画 ${S.chDiff} 字 五行 ${S.wxDiff} 字`);
