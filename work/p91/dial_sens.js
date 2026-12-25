/**
 * P91：方言权重的灵敏度实测——把「粤/港/澳建议 0.10—0.15」这个没有出处的区间，
 * 换成两件能复算的事：
 *   ① 方言权重在总分里的物理意义到底是什么（解析结论，不靠跑数）
 *   ② 取值不同，撞音的名字实际会掉几名（实测，32 盘）
 * 用法：node work/p91/dial_sens.js [--check]
 */
const fs = require("fs"), path = require("path");
const ROOT = path.resolve(__dirname, "../..");
global.window = global;
eval(fs.readFileSync(path.join(ROOT, "web/data.js"), "utf8")); const D = global.DATA;
eval(fs.readFileSync(path.join(ROOT, "web/app.js"), "utf8"));
global.DATA = D;

const SURNAMES = ["陈", "欧阳", "张", "黄", "李", "王", "刘", "赵", "吴", "周", "郑", "徐", "孙", "朱", "高", "林"];
const PROFS = [["work/p40/prof_m.json", "male"], ["work/p40/prof_f.json", "female"]];
const WDS = [0, 0.05, 0.10, 0.15, 0.20];
const TOPN = 10;

const plates = [];
for (const [pf, sex] of PROFS) {
  const prof = JSON.parse(fs.readFileSync(path.join(ROOT, pf), "utf8"));
  for (const sn of SURNAMES) {
    const list = APP.generate(sn, prof, { sex, top: 40, tier: "s", radQ: 4, semQ: 3, dupW: 0.03, nat: 1, dual: true });
    if (!list || list.length < 6) continue;
    plates.push({ sn, sex, prof, names: list.map(x => x.names || x.name || (x.given || "")).filter(Boolean),
                  given: list.map(x => x.given || null) });
  }
}

/* 同一份候选名单，只改方言权重，重新调 scoreOne 拿分并排序。
   名单固定是有意的：要看的是「权重改排序」，不是「权重改候选池」。 */
function rankAt(pl, wd) {
  const ctx = APP.mkCtx(pl.sn, { favored: pl.prof.favored, weights: pl.prof.weights },
    { mode: "kx", dialect: wd, dupW: 0.03 });
  const rows = [];
  for (let i = 0; i < pl.given.length; i++) {
    const g = pl.given[i];
    if (!g) continue;
    const r = APP.scoreOne(pl.sn, APP.CH[g[0]], APP.CH[g[1]], ctx);
    rows.push({ i, name: pl.names[i], total: r.total, dial: r.parts.dialect, dpen: r.parts.dupPen || 0 });
  }
  rows.sort((a, b) => b.total - a.total);
  rows.forEach((r, k) => { r.rank = k + 1; });
  return rows;
}

const perPlate = [];
for (const pl of plates) {
  const base = rankAt(pl, 0);
  const baseTop = new Set(base.slice(0, TOPN).map(r => r.i));
  const baseRank = {}; base.forEach(r => { baseRank[r.i] = r.rank; });
  const hitRows = base.filter(r => r.dial < 0.999);          // 撞音的候选（方言项 < 1）
  const rec = { sn: pl.sn, sex: pl.sex, n: base.length, hit: hitRows.length, at: {} };
  for (const wd of WDS) {
    const rows = rankAt(pl, wd);
    const top = new Set(rows.slice(0, TOPN).map(r => r.i));
    let ov = 0; top.forEach(i => { if (baseTop.has(i)) ov++; });
    // 撞音候选相对 wd=0 的平均名次下沉（正数=变差）
    let sumDrop = 0, cnt = 0, maxDrop = 0;
    for (const r of rows) {
      if (r.dial > 0.999) continue;
      const d = r.rank - baseRank[r.i];
      sumDrop += d; cnt++; maxDrop = Math.max(maxDrop, d);
    }
    rec.at[wd] = { top10Overlap: ov, hitDropAvg: cnt ? +(sumDrop / cnt).toFixed(2) : 0, hitDropMax: maxDrop };
  }
  perPlate.push(rec);
}

const agg = {};
for (const wd of WDS) {
  const ovs = perPlate.map(p => p.at[wd].top10Overlap);
  const drops = perPlate.map(p => p.at[wd].hitDropAvg).filter(x => x);
  agg[wd] = {
    top10OverlapAvg: +(ovs.reduce((a, b) => a + b, 0) / ovs.length).toFixed(2),
    top10OverlapMin: Math.min(...ovs),
    platesChanged: ovs.filter(v => v < TOPN).length,
    hitDropAvg: drops.length ? +(drops.reduce((a, b) => a + b, 0) / drops.length).toFixed(2) : 0,
    hitDropMax: Math.max(...perPlate.map(p => p.at[wd].hitDropMax)),
  };
}

const hitPlates = perPlate.filter(p => p.hit > 0);
const out = {
  engine: (fs.readFileSync(path.join(ROOT, "naming/__init__.py"), "utf8")
    .match(/__version__\s*=\s*"([^"]+)"/) || [])[1] || null,
  plates: perPlate.length,
  platesWithHit: hitPlates.length,
  hitShare: +(hitPlates.length / perPlate.length).toFixed(3),
  candWithHit: perPlate.reduce((a, p) => a + p.hit, 0),
  candAll: perPlate.reduce((a, p) => a + p.n, 0),
  topN: TOPN,
  wds: WDS,
  agg,
  perPlate,
};

const target = path.join(ROOT, "naming/data/dial_sens.json");
const body = JSON.stringify(out, null, 1) + "\n";
if (process.argv.includes("--check")) {
  const cur = fs.existsSync(target) ? fs.readFileSync(target, "utf8") : "";
  if (cur !== body) { console.error("✗ 方言灵敏度实测与留档不一致，请重跑 --write"); process.exit(1); }
  console.log("方言灵敏度实测：与留档一致");
} else {
  fs.writeFileSync(target, body);
  console.log(`写出 naming/data/dial_sens.json（${out.plates} 盘 · 撞音盘 ${out.platesWithHit} · 撞音候选 ${out.candWithHit}/${out.candAll}）`);
  for (const wd of WDS) {
    const a = agg[wd];
    console.log(`  wd=${wd.toFixed(2)}  top10 重叠 ${a.top10OverlapAvg}/10（最差 ${a.top10OverlapMin}）· 变了的盘 ${a.platesChanged}/${out.plates} · 撞音名平均下沉 ${a.hitDropAvg} 名（最深 ${a.hitDropMax}）`);
  }
}
