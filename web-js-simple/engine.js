/* 纯前端起名引擎 v0.1（原型）
 * 依赖：lib/lunar.js（6tail lunar-javascript, MIT）＋ data.js（S 精挑池 397 字）
 * 与 Python 引擎的关系：
 *   - 字库、笔画、字频、五行取值：同源，1:1 一致（data.js 从成品表 V1.4 导出）
 *   - 排盘：同为 lunar 家族（lunar.js / lunar_python），四柱一致
 *   - 旺衰与喜用：**简化版**（月令＋通根＋帮扶计数，扶抑法），不是 Python 端那套三派仲裁，
 *     因此同一八字的喜用可能与 Python 精算不同。界面上必须标明"简化路线"。
 */
(function (global) {
  const GAN = "甲乙丙丁戊己庚辛壬癸";
  const ZHI = "子丑寅卯辰巳午未申酉戌亥";
  const GAN_WX = { 甲: "木", 乙: "木", 丙: "火", 丁: "火", 戊: "土", 己: "土", 庚: "金", 辛: "金", 壬: "水", 癸: "水" };
  const ZHI_WX = { 子: "水", 丑: "土", 寅: "木", 卯: "木", 辰: "土", 巳: "火", 午: "火", 未: "土", 申: "金", 酉: "金", 戌: "土", 亥: "水" };
  const HIDE = {
    子: ["癸"], 丑: ["己", "癸", "辛"], 寅: ["甲", "丙", "戊"], 卯: ["乙"], 辰: ["戊", "乙", "癸"],
    巳: ["丙", "戊", "庚"], 午: ["丁", "己"], 未: ["己", "丁", "乙"], 申: ["庚", "壬", "戊"],
    酉: ["辛"], 戌: ["戊", "辛", "丁"], 亥: ["壬", "甲"],
  };
  const SHENG = { 木: "火", 火: "土", 土: "金", 金: "水", 水: "木" };   // 我生
  const KE = { 木: "土", 土: "水", 水: "火", 火: "金", 金: "木" };       // 我克
  const CONF_Q = { A: 1.0, B: 0.75, C: 0.5, D: 0.3 };
  const W = { element: 0.40, coverage: 0.15, phonetic: 0.12, quality: 0.07, shape: 0.07, rarity: 0.04, taste: 0.13 };
  const TONE = { "ā": 1, "á": 2, "ǎ": 3, "à": 4, "ē": 1, "é": 2, "ě": 3, "è": 4, "ī": 1, "í": 2, "ǐ": 3, "ì": 4, "ō": 1, "ó": 2, "ǒ": 3, "ò": 4, "ū": 1, "ú": 2, "ǔ": 3, "ù": 4, "ǖ": 1, "ǘ": 2, "ǚ": 3, "ǜ": 4, "ń": 2, "ň": 3 };

  const DATA = global.DATA;
  const MAP = {};                       // 字 → {kx, cn}，含名池字与姓氏用字
  Object.keys(DATA.surnameChar || {}).forEach(ch => {
    const [kx, cn] = DATA.surnameChar[ch];
    MAP[ch] = { kx, cn };
  });
  DATA.chars.forEach(c => { MAP[c.c] = Object.assign({}, MAP[c.c] || {}, c); });

  function toneOf(py) {
    for (const ch of py) if (TONE[ch]) return TONE[ch];
    return 0;                       // 轻声/无调
  }
  const INIT = { b: "b", p: "p", m: "m", f: "f", d: "d", t: "t", n: "n", l: "l", g: "g", k: "k", h: "h",
    j: "j", q: "q", x: "x", zh: "zh", ch: "ch", sh: "sh", r: "r", z: "z", c: "c", s: "s" };
  function splitPy(py) {
    // 去调 → 拆声母/韵母（y/w 视作零声母）
    let base = py.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
    let ini = "";
    for (const k of ["zh", "ch", "sh"]) if (base.startsWith(k)) { ini = k; break; }
    if (!ini) {
      const c0 = base[0];
      if (INIT[c0]) ini = c0;
    }
    const fin = base.slice(ini.length);
    return { ini: ini, fin: fin };
  }
  function phonScore(pys) {
    const parts = pys.map(splitPy);
    const tones = pys.map(toneOf);
    const uniq = a => new Set(a).size / a.length;
    const tDiv = uniq(tones);                       // 声调变化
    const iDiv = uniq(parts.map(x => x.ini));       // 声母不撞
    const fDiv = uniq(parts.map(x => x.fin));       // 韵母不撞
    let sc = 0.45 * tDiv + 0.3 * iDiv + 0.25 * fDiv;
    if (pys.length === 3 && tones[1] === tones[2]) sc -= 0.1;   // 双名同调拗口
    if (parts[1] && parts[2] && parts[1].fin === parts[2].fin) sc -= 0.1;  // 韵母重复
    return Math.max(0, Math.min(1, sc));
  }
  function strokeBalance(chars, mode) {
    const st = chars.map(c => (mode === "kx" ? c.kx : c.cn) || 10);
    const mean = st.reduce((a, b) => a + b, 0) / st.length;
    return Math.max(0, 1 - Math.abs(mean - 11) / 11);
  }
  function shuli(n) { return ["水", "木", "木", "火", "火", "土", "土", "金", "金", "水"][n % 10]; }

  /* ---------- 排盘 ---------- */
  /* 中国夏令时（1986—1991）：区间内出生减 1 小时，与 bazi_core 口径一致 */
  const DST = {          // [起始月, 起始日, 结束月, 结束日]，1986—1991 中国实行夏令时
    1986: [5, 4, 9, 14], 1987: [4, 12, 9, 13], 1988: [4, 10, 9, 11],
    1989: [4, 16, 9, 17], 1990: [4, 15, 9, 16], 1991: [4, 14, 9, 15],
  };
  function inDst(y, m, d, hh) {
    const r = DST[y];
    if (!r) return false;
    const t = m * 100 + d + hh / 100, a = r[0] * 100 + r[1], b = r[2] * 100 + r[3];
    return t >= a && t < b;
  }

  /* ---------- 谐音禁忌（移植 taboo.py） ---------- */
  function basePinyin(py) {
    if (!py) return "";
    return py.toLowerCase()
      .replace(/[üǖǘǚǜ]/g, "v")
      .normalize("NFD").replace(/[\u0300-\u036f]/g, "");
  }
  function surnameBase(surname) {
    const sb = DATA.surnameBase || {};
    if (sb[surname]) return sb[surname];
    if (surname.length === 2 && sb[surname[0]] && sb[surname[1]]) return sb[surname[0]] + sb[surname[1]];
    const py = (DATA.surnamePy || {})[surname];
    if (py) return basePinyin(py);
    if (surname.length === 2) {
      const a = (DATA.surnamePy || {})[surname[0]], b = (DATA.surnamePy || {})[surname[1]];
      if (a && b) return basePinyin(a) + basePinyin(b);
    }
    return "";
  }
  function homophone(surname, chars) {
    const base = surnameBase(surname);
    if (!base) return { blocked: false, note: "姓氏读音未收录，跳过谐音校验" };
    const joined = base + chars.map(c => basePinyin(c.p)).join("");
    for (const bad in DATA.taboo) {
      if (joined.includes(bad)) return { blocked: true, word: DATA.taboo[bad], joined: joined };
    }
    return { blocked: false, joined: joined };
  }

  function paipan(y, m, d, hh, mm, lon) {
    // 真太阳时：按经度做平太阳时修正（不校正均时差）
    const dst = inDst(y, m, d, hh) ? -60 : 0;
    const shift = Math.round((lon - 120) * 4) + dst;
    const dt = new Date(y, m - 1, d, hh, mm + shift);
    const solar = Solar.fromYmdHms(dt.getFullYear(), dt.getMonth() + 1, dt.getDate(), dt.getHours(), dt.getMinutes(), 0);
    const lunar = solar.getLunar();
    const ec = lunar.getEightChar();
    let dayPillar = ec.getDay(), timePillar = ec.getTime(), lateZi = false;
    if (dt.getHours() >= 23) {
      // 晚子时（23:00—24:00）：日柱仍属当日，时柱按「次日子时」起（bazi_core 口径）
      const nx = new Date(dt.getTime() + 86400000);
      const nextGan = Solar.fromYmdHms(nx.getFullYear(), nx.getMonth() + 1, nx.getDate(), 12, 0, 0)
        .getLunar().getEightChar().getDay()[0];
      const WUSHU = { 甲: "甲", 己: "甲", 乙: "丙", 庚: "丙", 丙: "戊", 辛: "戊", 丁: "庚", 壬: "庚", 戊: "壬", 癸: "壬" };
      timePillar = WUSHU[nextGan] + "子";
      lateZi = true;
    }
    return {
      year: ec.getYear(), month: ec.getMonth(), day: dayPillar, time: timePillar, lateZi,
      yHide: ec.getYearHideGan(), mHide: ec.getMonthHideGan(), dHide: ec.getDayHideGan(), tHide: ec.getTimeHideGan(),
      trueTime: dt, lunarText: lunar.toString(), dst: !!dst,
    };
  }

  /* ---------- 旺衰与喜用（简化扶抑） ---------- */
  function profile(pp) {
    const gz = [pp.year, pp.month, pp.day, pp.time];
    const dayGan = pp.day[0];
    const me = GAN_WX[dayGan];
    const monthWx = ZHI_WX[pp.month[1]];
    // 印＝生我，比＝同我
    const shengMe = Object.keys(SHENG).find(k => SHENG[k] === me);
    const woSheng = SHENG[me], woKe = KE[me];
    const keMe = Object.keys(KE).find(k => KE[k] === me);
    const support = { 印: shengMe, 比: me };
    const drain = { 官: keMe, 财: woKe, 食: woSheng };

    let score = 0, detail = [];
    // 月令：得令/失令
    if (monthWx === me) { score += 3; detail.push("月令同我（得令）"); }
    else if (monthWx === shengMe) { score += 2; detail.push("月令生我（得印）"); }
    else if (monthWx === keMe) { score -= 2; detail.push("月令克我（失令）"); }
    else { score -= 1; detail.push("月令非帮身"); }
    // 通根与帮扶：天干（年月时）＋地支本气/藏干
    const stems = [pp.year[0], pp.month[0], pp.time[0]];
    stems.forEach(g => {
      const w = GAN_WX[g];
      if (w === me) { score += 1; detail.push("天干比肩"); }
      else if (w === shengMe) { score += 1; detail.push("天干印"); }
      else if (w === keMe || w === woKe || w === woSheng) { score -= 1; }
    });
    const branchHides = [pp.yHide || [], pp.mHide || [], pp.dHide || [], pp.tHide || []];
    branchHides.forEach((hs, i) => {
      hs.forEach((g, j) => {
        const w = GAN_WX[g];
        const wgt = j === 0 ? 1.2 : 0.6;       // 本气重、中余气轻
        if (w === me) score += wgt;
        else if (w === shengMe) score += wgt;
        else score -= wgt * 0.8;
      });
    });
    // 五行实有分布（天干 1.0、地支本气 1.2、中余气 0.6）
    const wx = { 木: 0, 火: 0, 土: 0, 金: 0, 水: 0 };
    gz.forEach(p2 => wx[ZHI_WX[p2[1]]] += 1.2);
    gz.forEach(p2 => wx[GAN_WX[p2[0]]] += 1.0);
    branchHides.forEach(hs => hs.forEach((g, j) => { if (j > 0) wx[GAN_WX[g]] += 0.6; }));

    const strong = score >= 1.5;
    // 取用：身强取「克泄耗」里最缺的两行；身弱取「印比」里最缺的两行
    let cand = strong ? [keMe, woSheng, woKe] : [shengMe, me];
    cand.sort((a, b) => wx[a] - wx[b]);
    // 调候补位：冬月（亥子丑）先看火、夏月（巳午未）先看水——与三派仲裁里的调候派同向
    const mb = pp.month[1];
    const tiaohou = "亥子丑".includes(mb) ? "火" : ("巳午未".includes(mb) ? "水" : null);
    if (tiaohou && !cand.includes(tiaohou)) cand = [tiaohou].concat(cand);
    const favored = cand.slice(0, 2);
    const caution = strong ? [shengMe, me] : [keMe, woKe];
    const weight = {};
    ["木", "火", "土", "金", "水"].forEach(w => { weight[w] = 0; });
    favored.forEach((w, i) => { weight[w] = i === 0 ? 1.0 : 0.65; });
    return {
      dayGan, me, strong, score: Math.round(score * 10) / 10, favored, caution, weight, wx,
      monthWx, detail, pillar: gz.join(" "), tiaohou,
      route: "简化扶抑＋调候补位（月令／通根／帮扶计数）",
      confidence: 0.7,
    };
  }

  /* ---------- 五格 ---------- */
  function wuge(surname, given, mode) {
    const key = mode === "kx" ? "kx" : "cn";
    const st = ch => (MAP[ch] && MAP[ch][key] ? MAP[ch][key] : 0);
    const comp = surname.length === 2;
    const s1 = comp ? st(surname[0]) : 0;
    const s2 = st(surname[comp ? 1 : 0]);
    const g = [...given].map(st);
    const tian = comp ? s1 + s2 : s2 + 1;
    const ren = s2 + (g[0] || 0);
    const di = g.length >= 2 ? g[0] + g[1] : (g[0] || 0) + 1;
    const wai = comp ? (g[g.length - 1] + s1) : (g[g.length - 1] + 1);
    const zong = (comp ? s1 + s2 : s2) + g.reduce((a, b) => a + b, 0);
    return { 天格: tian, 人格: ren, 地格: di, 外格: wai, 总格: zong };
  }
  function sancai(w) {
    const a = shuli(w.天格), b = shuli(w.人格), c = shuli(w.地格);
    let s = 0.5;
    [[a, b], [b, c]].forEach(([x, y]) => {
      if (SHENG[x] === y || SHENG[y] === x) s += 0.25;
      else if (KE[x] === y || KE[y] === x) s -= 0.25;
    });
    return { sancai: a + b + c, score: Math.max(0, Math.min(1, s)) };
  }

  /* ---------- 打分 ---------- */
  function scoreName(surname, chars, p, mode) {
    const ws = chars.map(c => (p.weight[c.w] !== undefined ? p.weight[c.w] : 0));
    let element = ws.reduce((a, b) => a + b, 0) / ws.length;
    if (element < 0.4) return null;
    // 双字同气：补益上讲"缺什么补什么"，两字同一行不如分补两行，故略降
    const wxs = chars.map(c => c.w).filter(w => w !== "无定向");
    if (wxs.length === 2 && wxs[0] === wxs[1]) element *= 0.95;
    // 喜用覆盖＝"用神被满足的比例"：两字都补首用也算补足，补两行则略优
    const need = p.favored.reduce((a, w) => a + Math.max(0.01, p.weight[w]), 0);
    const got = chars.reduce((a, c) => a + Math.max(0, p.weight[c.w] || 0), 0);
    const distinct = new Set(chars.filter(c => (p.weight[c.w] || 0) > 0).map(c => c.w)).size;
    const cov = Math.min(1, got / need) * (distinct >= 2 ? 1.0 : 0.92);
    // 音韵：声调/声母/韵母三维，连姓一起算
    const sPy = (DATA.surnamePy && DATA.surnamePy[surname]) || "";
    const pys = (sPy ? [sPy] : []).concat(chars.map(c => c.p));
    const tones = (sPy ? [toneOf(sPy)] : []).concat(chars.map(c => toneOf(c.p)));
    const ph = phonScore(pys);
    // 字质：置信档
    const quality = chars.reduce((a, c) => a + CONF_Q[c.g], 0) / chars.length;
    // 字形
    const w = wuge(surname, chars.map(c => c.c).join(""), mode);
    const sc = sancai(w);
    const renWx = shuli(w.人格);
    const shape = Math.min(1, 0.55 * sc.score + 0.25 * strokeBalance(chars, mode) +
      0.2 * (p.favored.includes(renWx) ? 1 : 0));
    // 稀缺舒适度（非对称：太生僻扣得多）
    const sc2 = chars.reduce((a, c) => a + c.s, 0) / chars.length;
    const hi = Math.max(0, sc2 - 0.55) / 0.45, lo = Math.max(0, 0.55 - sc2) / 0.55;
    const comfort = Math.max(0, 1 - hi - lo * 0.5);
    const taste = chars.reduce((a, c) => a + ((c.t || 3) - 1) / 4, 0) / chars.length;   // 雅度 1-5 → 0-1
    const total = W.element * element + W.coverage * cov + W.phonetic * ph +
      W.quality * quality + W.shape * shape + W.rarity * comfort + W.taste * taste;
    return {
      name: surname + chars.map(c => c.c).join(""), given: chars.map(c => c.c).join(""),
      total: Math.round(total * 1000) / 1000,
      parts: { element: r2(element), coverage: r2(cov), phonetic: r2(ph), quality: r2(quality), shape: r2(shape), rarity: r2(comfort), taste: r2(taste) },
      wuge: w, sancai: sc.sancai, renWx, comfort: r2(comfort), tones,
    };
  }
  function r2(x) { return Math.round(x * 100) / 100; }

  /* ---------- 生成 ---------- */
  function generate(surname, p, opt) {
    opt = opt || {};
    const mode = opt.mode || "kx";
    const sex = opt.sex || "";
    const fem = new Set(global.DATA.fem), masc = new Set(global.DATA.masc);
    let pool = global.DATA.chars.filter(c => {
      if (sex === "male" && fem.has(c.c)) return false;
      if (sex === "female" && masc.has(c.c)) return false;
      return true;
    });
    if (opt.avoid) pool = pool.filter(c => !opt.avoid.includes(c.c));
    const out = [];
    const blocked = [];
    let blockedCount = 0;
    for (let i = 0; i < pool.length; i++) {
      for (let j = 0; j < pool.length; j++) {
        if (i === j) continue;
        const pair = [pool[i], pool[j]];
        const h = homophone(surname, pair);
        if (h.blocked) {
          blockedCount++;
          if (blocked.length < 5) blocked.push({ name: surname + pair[0].c + pair[1].c, word: h.word });
          continue;                                  // 硬剔除，不降权
        }
        const s = scoreName(surname, pair, p, mode);
        if (s) out.push(s);
      }
    }
    out.blockedCount = blockedCount;
    out.blockedSample = blocked;
    out.sort((a, b) => b.total - a.total || a.given.localeCompare(b.given));
    // 多样性：首字/末字各不超过 2 次
    const picked = [], f1 = {}, l1 = {};
    for (const s of out) {
      const f = s.given[0], l = s.given[s.given.length - 1];
      if ((f1[f] || 0) >= 2 || (l1[l] || 0) >= 2) continue;
      f1[f] = (f1[f] || 0) + 1; l1[l] = (l1[l] || 0) + 1;
      picked.push(s);
      if (picked.length >= (opt.top || 12)) break;
    }
    picked.blockedCount = blockedCount;
    picked.blockedSample = blocked;
    picked.surnamePyNote = basePinyin ? "" : "";
    return picked;
  }

  global.ENGINE = { paipan, profile, generate, wuge, sancai, toneOf, shuli, W };
})(typeof window !== "undefined" ? window : globalThis);
