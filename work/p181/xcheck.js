/* P181：X 层「两层份数统一」后的两端逐组对账。
   只验一件事：引擎（py _scan_row）与前端（js scanRow）在 12 个 X 值 × 有/无父母姓上，
   每一个点的 value/fortune/w 与最终 score 完全同值。 */
const fs = require('fs');
const vm = require('vm');
const src = fs.readFileSync('/home/user/Doubao/chats/38461192043542018/web/nameeval.js', 'utf8');
const g = {};
vm.createContext(g);
g.window = undefined;
g.global = g;
vm.runInContext(src, g);
const NE = g.NAME_EVAL;
const out = [];
for (const [sSt, zn, fsSt, msSt] of [[8, 7, 16, 4], [8, 7, 0, 0], [25, 10, 12, 10]]) {
  for (let x = 1; x <= 12; x++) {
    const r = NE.scanRow(x, sSt, zn, fsSt, msSt);
    out.push([sSt, zn, fsSt, msSt, x, r.score, r.w5, r.nine,
      r.points.map(p => p.key + ':' + p.value + ':' + p.fortune + ':' + p.w).join('|')]);
  }
}
console.log(JSON.stringify(out));
