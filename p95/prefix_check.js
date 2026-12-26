/**
 * P95：先验「姓音节＋名首音节 能否自动判成一句忌讳话」——结论是判不了，并留下证据。
 *
 * 上一轮建议的设想：把「姓的音节 + 名首字的音节」拼成串，去比对已知的「唔／冇」开头
 * 两字忌讳词，从而把「10 个字全没查」细化成「其中 k 个更可疑」。
 *
 * 这个设想要求三样东西同时成立：
 *   ① 有一张「粤语两字短语」词表，能查到某两音节串是不是词；      → 本项目只有单字表
 *   ② 该词表还带「是不是忌讳词」的标注；                          → 没有
 *   ③ 忌讳能由前两个音节决定，与第三个字无关。                    → 与金标反例矛盾
 *
 * ③ 是最致命的：sur_cant.csv 里的真例全是**整名**才成话——
 *   「吴广」在粤语里不是词，是「吴广德」＝唔讲得才成话。也就是说问题出在第 3 个音节，
 *   只取前两音节必然漏掉它。这不是数据不够，是切分位置错了。
 *
 * 所以本脚本不改产品判定，只做两件事：
 *   A. 把上面 ①②③ 逐条验成数（金标 18 条里，能只靠前两音节判出来的有几条）；
 *   B. 算出一个**真的可数、且不退化**的量：已知坑对「名首字」的覆盖率——
 *      即在这些实测候选里，有多少个候选的首字是我们已经有真实例句的。
 *      这个数不是风险大小，是「已知的坑还差多远」。
 *
 * 用法：node work/p95/prefix_check.js [--check]
 */
const fs = require("fs"), path = require("path");
const ROOT = path.resolve(__dirname, "../..");
global.window = global;
eval(fs.readFileSync(path.join(ROOT, "web/data.js"), "utf8")); const D = global.DATA;
eval(fs.readFileSync(path.join(ROOT, "web/app.js"), "utf8"));
global.DATA = D;

const SURNAMES = ["陈", "欧阳", "张", "黄", "李", "王", "刘", "赵", "吴", "周", "郑", "徐", "孙", "朱", "高", "林",
  // P95：把 7 个「前缀姓」里能上盘的也加进来，否则覆盖率永远测不到
  "毕", "莫"];
const PROFS = [["work/p40/prof_m.json", "male"], ["work/p40/prof_f.json", "female"]];

/* ---- sur_cant.csv：7 个前缀姓 + 真实例句（原样读，不在这里另编） ---- */
const sur = fs.readFileSync(path.join(ROOT, "naming/data/sur_cant.csv"), "utf8")
  .replace(/^\uFEFF/, "").trim().split(/\r?\n/);
const head = sur[0].split(",");
const rows = sur.slice(1).map(l => {
  const a = l.split(","); const o = {};
  head.forEach((h, i) => { o[h] = a[i]; });
  return o;
});
const PREFIX = rows.map(r => ({
  sn: r["姓"], syl: r["粤拼"], word: r["同音字"],
  // 例句形如「吴正＝唔正派；吴全＝唔全；吴广德＝唔讲得」——按「；」切开，取每条「姓＋X」的 X
  firsts: (r["例句"] || "").split(/[；;]/).map(s => (s.split("＝")[0] || "").trim())
    .filter(s => s.indexOf(r["姓"]) === 0 && s.length > r["姓"].length)
    .map(s => s.slice(r["姓"].length)),
}));

/* ---- 实测候选：与 P91 同一套 32 盘 ---- */
const given = [];
for (const [pf, sex] of PROFS) {
  const prof = JSON.parse(fs.readFileSync(path.join(ROOT, pf), "utf8"));
  for (const sn of SURNAMES) {
    const list = APP.generate(sn, prof, { sex, top: 40, tier: "s", radQ: 4, semQ: 3, dupW: 0.03, nat: 1, dual: true });
    if (!list || list.length < 6) continue;
    list.forEach(x => { if (x.given) given.push({ sn: sn, g: x.given, name: x.names || x.name || x.given }); });
  }
}

/* A①：能不能只靠「姓＋首字」判？先看判定源存不存在 */
const hasPhraseTable = false;   // 本项目无粤语短语词表（只有 naming/data/dialect.csv 单字表）
const hasTabooMark = false;     // 更没有「这个短语是不是忌讳」的标注

/* A③：金标反测——18 条真例里，有几条只靠前两音节就能判出来
   判据：把「姓＋该例子的首字」当成被查串，看它是否等于某条真例的「姓＋首字」。
   若金标例子本身就要求第 3 个音节参与（吴广德 vs 吴广），则仅取前两音节必然既不命中也不排除。 */
let totalExamples = 0, prefixOnly = 0, needThird = 0;
PREFIX.forEach(p => {
  p.firsts.forEach(f => {
    totalExamples++;
    // 「吴广德」这种：首字之外还有字 → 这个坑不是「姓+首字」就能说完的
    if (f.length > 1) needThird++; else prefixOnly++;
  });
});

/* B：已知坑对首字的覆盖率（真的可数、不退化） */
const firstSyl = new Set();
given.forEach(o => { firstSyl.add(o.g[0]); });
const cover = PREFIX.map(p => {
  /* 只算「候选自己的姓就是这个前缀姓」的——上一版漏了这句，把陈姓候选也拿去跟「毕坚」比，
     于是报出一个假的「毕姓命中 9」。这类错不会报错，只会给出一个好看但假的数。 */
  const hitNames = given.filter(o => o.sn === p.sn && p.firsts.some(f => o.g.indexOf(f) === 0));
  return {
    sn: p.sn, syl: p.syl, word: p.word, knownFirsts: p.firsts.length,
    knownChars: p.firsts.join(""), candHit: hitNames.length,
  };
});

const out = {
  engine: (fs.readFileSync(path.join(ROOT, "naming/__init__.py"), "utf8")
    .match(/__version__\s*=\s*"([^"]+)"/) || [])[1] || null,
  prefixSur: PREFIX.length,
  candidates: given.length,
  distinctFirstChars: firstSyl.size,
  phraseTable: hasPhraseTable,
  tabooMark: hasTabooMark,
  examples: totalExamples,
  examplesPrefixOnly: prefixOnly,
  examplesNeedThirdSyllable: needThird,
  cover: cover,
  verdict: "只取「姓＋名首字」不可能判出忌讳：无短语词表、无忌讳标注，且 18 条真例里 " +
           needThird + " 条要第 3 个音节才成话；切分位置错了，不是数据不够。",
};

const body = JSON.stringify(out, null, 1) + "\n";
const target = path.join(ROOT, "naming/data/prefix_check.json");
if (process.argv.includes("--check")) {
  const cur = fs.existsSync(target) ? fs.readFileSync(target, "utf8") : "";
  if (cur !== body) { console.error("✗ 前缀判定实测与留档不一致，请重跑 --write"); process.exit(1); }
  console.log("前缀判定实测：与留档一致");
} else {
  fs.writeFileSync(target, body);
  console.log(`写出 naming/data/prefix_check.json`);
  console.log(`7 个前缀姓｜实测候选 ${given.length}｜不同名首字 ${firstSyl.size}`);
  console.log(`真例 ${totalExamples} 条：只需前两音节 ${prefixOnly} 条、需要第 3 个音节 ${needThird} 条`);
  cover.forEach(c => console.log(`  ${c.sn}(${c.syl}=${c.word}) 已知坑首字 ${c.knownFirsts} 个，实测候选命中 ${c.candHit} 个`));
}
