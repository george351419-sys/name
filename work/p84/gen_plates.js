/* P84：多盘打印回归——换姓氏、换男女盘，挑「内容最长」的两个名字去打印。
   为什么挑最长：一页纸/定稿卡的高度由文本量决定，名字不同只是字不同；
   把每个盘里字义＋代价最长的名字挑出来打，等于打每个盘的最坏情况。 */
const fs = require("fs"), path = require("path");
const ROOT = path.resolve(__dirname, "../..");
global.window = global;
eval(fs.readFileSync(path.join(ROOT, "web/data.js"), "utf8")); const D = global.DATA;
eval(fs.readFileSync(path.join(ROOT, "web/app.js"), "utf8"));
eval(fs.readFileSync(path.join(ROOT, "web/report.js"), "utf8")); global.DATA = D;

const SURNAMES = ["陈", "欧阳", "张", "黄", "李", "王", "刘", "赵", "吴", "周", "郑", "徐", "孙", "朱", "高", "林"];
const PROFS = [["work/p40/prof_m.json", "male"], ["work/p40/prof_f.json", "female"]];

function ctxOf(surname, profFile, sex) {
  const prof = JSON.parse(fs.readFileSync(path.join(ROOT, profFile), "utf8"));
  const list = APP.generate(surname, prof, { sex, top: 12, tier: "s", radQ: 4, semQ: 3, dupW: 0.03, nat: 1, dual: true });
  if (!list || list.length < 2) return null;
  return {
    surname, birth: sex === "male" ? "2026-05-20 08:30" : "2026-12-21 10:00", sex, mode: "kx", tier: "s",
    dialect: 0.05, dupW: 0.03, dual: true, compare: false, prov: "", dupMode: "char", prof, list
  };
}

const out = [];
for (const sn of SURNAMES) for (const [pf, sex] of PROFS) {
  const ctx = ctxOf(sn, pf, sex);
  if (!ctx) { out.push({ surname: sn, sex, skip: "候选不足 2 个" }); continue; }
  // 用「定稿卡 HTML 的长度」当高度代理：文本越长，卡越高
  const ranked = ctx.list.map((s, i) => ({ i, name: s.name, n: REPORT.card(ctx, i).length })).sort((a, b) => b.n - a.n);
  out.push({
    surname: sn, sex, prof: pf, n: ctx.list.length,
    worst: ranked.slice(0, 3).map(x => x.name + ":" + x.n),
    top: [ranked[0].i, ranked[1].i], names: ctx.list.map(s => s.name)
  });
}
fs.writeFileSync(path.join(__dirname, "plates.json"), JSON.stringify(out, null, 1));
console.log(out.filter(o => !o.skip).map(o => o.surname + "(" + o.sex[0] + ") 最长两个：" + o.top.map(i => o.names[i]).join("/")).join("\n"));
