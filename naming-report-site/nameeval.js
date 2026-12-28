/* 五格·梅花（P139）：NameEvaluation 那套算法的 JS 版，与 naming/nameeval.py 逐条同口径。
   来源 https://github.com/george351419-sys/NameEvaluation
   与熊崎氏五格的区别：地格＝第二字笔画、总格＝姓+名+字+生肖数、灵格＝生肖数、财格＝姓+名+字。
   P176：按用户给的 24 点算式表实现（23 点能算、1 点缺孩子属相）。
   吉凶→分数换算（大吉1/吉0.8/小吉0.6/小凶0.4/凶0.2/大凶0）是本仓库补充，源码只给吉凶档。
   要父母信息的点没填就不进分母（不算，不是算成吉）。 */
(function (global) {
  const TG = { 1: "甲", 2: "乙", 3: "丙", 4: "丁", 5: "戊", 6: "己", 7: "庚", 8: "辛", 9: "壬", 0: "癸" };
  const DZ = { 1: "子", 2: "丑", 3: "寅", 4: "卯", 5: "辰", 6: "巳", 7: "午", 8: "未", 9: "申", 10: "酉", 11: "戌", 0: "亥" };
  const DZWX = { 子: "水", 丑: "土", 寅: "木", 卯: "木", 辰: "土", 巳: "火", 午: "火", 未: "土", 申: "金", 酉: "金", 戌: "土", 亥: "水" };
  const SHENG = { 金: "水", 水: "木", 木: "火", 火: "土", 土: "金" };
  const KE = { 金: "木", 木: "土", 土: "水", 水: "火", 火: "金" };
  const ZODIAC_NUM = { 鼠: 1, 牛: 2, 虎: 3, 兔: 4, 龙: 5, 蛇: 6, 马: 7, 羊: 8, 猴: 9, 鸡: 10, 狗: 11, 猪: 12 };
  const ZODIAC_BY_ZHI = { 子: "鼠", 丑: "牛", 寅: "虎", 卯: "兔", 辰: "龙", 巳: "蛇", 午: "马", 未: "羊", 申: "猴", 酉: "鸡", 戌: "狗", 亥: "猪" };
  const BAGUA_WX = { 乾: "金", 兑: "金", 离: "火", 震: "木", 巽: "木", 坎: "水", 艮: "土", 坤: "土" };
  const LINES = { 乾: [1, 1, 1], 兑: [0, 1, 1], 离: [1, 0, 1], 震: [0, 0, 1], 巽: [1, 1, 0], 坎: [0, 1, 0], 艮: [1, 0, 0], 坤: [0, 0, 0] };
  const R2B = { 1: "乾", 2: "兑", 3: "离", 4: "震", 5: "巽", 6: "坎", 7: "艮", 0: "坤" };

  const HEX = {
    乾乾: "乾为天", 乾兑: "天泽履", 乾离: "天火同人", 乾震: "天雷无妄", 乾巽: "天风姤", 乾坎: "天水讼", 乾艮: "天山遁", 乾坤: "天地否",
    兑乾: "泽天夬", 兑兑: "兑为泽", 兑离: "泽火革", 兑震: "泽雷随", 兑巽: "泽风大过", 兑坎: "泽水困", 兑艮: "泽山咸", 兑坤: "泽地萃",
    离乾: "火天大有", 离兑: "火泽睽", 离离: "离为火", 离震: "火雷噬嗑", 离巽: "火风鼎", 离坎: "火水未济", 离艮: "火山旅", 离坤: "火地晋",
    震乾: "雷天大壮", 震兑: "雷泽归妹", 震离: "雷火丰", 震震: "震为雷", 震巽: "雷风恒", 震坎: "雷水解", 震艮: "雷山小过", 震坤: "雷地豫",
    巽乾: "风天小畜", 巽兑: "风泽中孚", 巽离: "风火家人", 巽震: "风雷益", 巽巽: "巽为风", 巽坎: "风水涣", 巽艮: "风山渐", 巽坤: "风地观",
    坎乾: "水天需", 坎兑: "水泽节", 坎离: "水火既济", 坎震: "水雷屯", 坎巽: "水风井", 坎坎: "坎为水", 坎艮: "水山蹇", 坎坤: "水地比",
    艮乾: "山天大畜", 艮兑: "山泽损", 艮离: "山火贲", 艮震: "山雷颐", 艮巽: "山风蛊", 艮坎: "山水蒙", 艮艮: "艮为山", 艮坤: "山地剥",
    坤乾: "地天泰", 坤兑: "地泽临", 坤离: "地火明夷", 坤震: "地雷复", 坤巽: "地风升", 坤坎: "地水师", 坤艮: "地山谦", 坤坤: "坤为地"
  };
  const POS = { 1: 6, 2: 7, 3: 9, 4: 3, 5: 4, 6: 1, 7: 8, 8: 2 };
  const STARS = {};
  const put = (codes, name, wx, f) => codes.forEach(c => { STARS[c] = [name, wx, f]; });
  put(["14", "41", "67", "76", "28", "82", "39", "93"], "生气", "木", "吉");
  put(["19", "91", "78", "87", "34", "43", "26", "62"], "延年", "金", "吉");
  put(["13", "31", "86", "68", "72", "27", "49", "94"], "天医", "土", "吉");
  put(["11", "22", "33", "44", "55", "66", "77", "88", "99"], "伏位", "木", "吉");
  put(["17", "71", "98", "89", "46", "64", "32", "23"], "祸害", "土", "凶");
  put(["16", "61", "47", "74", "38", "83", "92", "29"], "六煞", "水", "凶");
  put(["18", "81", "79", "97", "36", "63", "42", "24"], "五鬼", "火", "凶");
  put(["12", "21", "69", "96", "84", "48", "37", "73"], "绝命", "金", "凶");

  const DZREL = {};
  const pairs = {
    "子丑": "六合（化土）", "子卯": "无礼之刑", "子辰": "半三合水", "子午": "相冲", "子未": "相害", "子亥": "半三会水",
    "丑寅": "同宫", "丑巳": "半三合金", "丑午": "相害", "丑未": "相冲", "丑戌": "半三刑", "丑亥": "拱会水",
    "寅卯": "半三会木", "寅巳": "相害", "寅午": "半三合火", "寅申": "相冲", "寅戌": "半三合火", "寅亥": "六合（化木）",
    "卯卯": "自刑", "卯辰": "相害", "卯酉": "相冲", "卯戌": "六合（化火）", "卯亥": "半三合木",
    "辰辰": "自刑", "辰巳": "同宫", "辰申": "半三合水", "辰酉": "六合（化金）", "辰戌": "相冲",
    "巳申": "六合（化水）", "巳酉": "半三合金", "巳亥": "相冲", "巳午": "半三会火",
    "午午": "自刑", "午未": "六合（化火土）", "午戌": "半三合火",
    "未申": "同宫", "未戌": "半三刑",
    "申酉": "半三会金", "申亥": "相害",
    "酉酉": "自刑", "酉戌": "相害",
    "戌亥": "同宫",
    "亥亥": "自刑"
  };
  for (const k in pairs) { DZREL[k] = pairs[k]; DZREL[k[1] + k[0]] = pairs[k]; }

  const REL_F = {
    体用比肩: ["大吉", "外界环境与命主亲密无间"], 用生体: ["吉", "外界环境主动帮助命主"],
    体克用: ["小吉", "命主能克服外界环境的困难"], 体生用: ["凶", "外界环境消耗命主"],
    用克体: ["大凶", "外界环境阻碍命主发展"]
  };
  const FS = { 大吉: 1, 吉: 0.8, 小吉: 0.6, 小凶: 0.4, 凶: 0.2, 大凶: 0 };
  /* P146：卦象本身的分级（第二轴）。依据各卦卦辞的断占辞：
     元亨利贞/元吉 > 亨 > 利·无咎 > 厉·吝 > 凶；传统「四大难卦」直接压到「凶」。
     这是引擎整理的招，别家会给得不一样——报告里标了可核可改。 */
  const HEXA_GRADE_SCORE = { 大吉: 1.0, 吉: 0.8, 平: 0.6, 小凶: 0.4, 凶: 0.2 };
  const HEXA_GRADE = {
    乾为天: "大吉", 坤为地: "大吉", 地天泰: "大吉", 地山谦: "大吉",
    火天大有: "大吉", 风雷益: "大吉", 地风升: "大吉", 火风鼎: "大吉",
    水雷屯: "小凶", 坎为水: "凶", 水山蹇: "凶", 泽水困: "凶",
    天地否: "凶", 山地剥: "凶", 雷泽归妹: "凶",
    天水讼: "小凶", 泽风大过: "小凶", 地火明夷: "小凶", 火泽睽: "小凶",
    泽天夬: "小凶", 天风姤: "小凶", 雷山小过: "小凶", 火水未济: "小凶",
    水天需: "吉", 水地比: "吉", 天火同人: "吉", 雷地豫: "吉",
    泽雷随: "吉", 地泽临: "吉", 地雷复: "吉", 山天大畜: "吉",
    离为火: "吉", 泽山咸: "吉", 雷风恒: "吉", 雷天大壮: "吉",
    火地晋: "吉", 雷水解: "吉", 山泽损: "吉", 泽地萃: "吉",
    泽火革: "吉", 风山渐: "吉", 雷火丰: "吉", 兑为泽: "吉",
    风水涣: "吉", 风泽中孚: "吉"
    /* 余下为「平」，不写即平 */
  };
  const HEXA_HARD = ["水雷屯", "坎为水", "水山蹇", "泽水困"];
  const HARD_CAP = 0.55, STAGE_KE = 0.70, STAGE_GX = 0.30;
  const SPLIT_DIGE_W = 0.25, SPLIT_PLUM_W = 0.70, SPLIT_SHU81_W = 0.05;

  /* P146：81 数理吉凶（用户 2026-12-26 提供的《81吉凶数.xlsx》，1—81 逐数照抄） */
  const SHU81 = ["吉", "凶", "吉", "凶", "吉", "吉", "吉", "半吉半凶", "凶", "凶", "吉", "凶", "吉", "凶", "吉", "吉", "半吉半凶", "半吉半凶", "凶", "凶", "吉", "凶", "吉", "吉", "半吉半凶", "凶", "凶", "凶", "吉", "半吉半凶", "吉", "吉", "吉", "凶", "吉", "半吉半凶", "吉", "半吉半凶", "半吉半凶", "凶", "吉", "凶", "凶", "凶", "吉", "凶", "吉", "吉", "半吉半凶", "半吉半凶", "半吉半凶", "吉", "凶", "凶", "半吉半凶", "凶", "吉", "半吉半凶", "凶", "凶", "吉", "凶", "吉", "凶", "吉", "凶", "吉", "吉", "凶", "凶", "半吉半凶", "半吉半凶", "半吉半凶", "凶", "凶", "凶", "半吉半凶", "凶", "凶", "凶", "吉"];
  const SHU81_SCORE = { 吉: 1.0, 半吉半凶: 0.5, 凶: 0.0 };

  function shu81Of(n) {
    if (!n) return { n, grade: "", score: null };
    let m = n; while (m > 81) m -= 80;
    const g = SHU81[m - 1] || "";
    return { n, idx: m, grade: g, score: SHU81_SCORE[g] === undefined ? null : SHU81_SCORE[g] };
  }
  /* 千分位四舍五入成整数：与 Python naming/nameeval.py 的 _r3 同一个算法（Math.floor(x*1000+0.5)），
     两端必须一字不差，否则同一个名字在网页与引擎会差 0.001。 */
  const r3 = x => Math.floor(x * 1000 + 0.5);

  const dz = v => DZ[v % 12];
  const bg = v => { const r = v % 8; return r === 0 ? 8 : r; };
  function cmpWx(pw, rw) {
    if (pw === rw) return "大吉";
    if (SHENG[pw] === rw) return "吉";
    if (KE[rw] === pw) return "小吉";
    if (SHENG[rw] === pw) return "小凶";
    if (KE[pw] === rw) return "大凶";
    return "吉";
  }
  function star(pb, rb) { return STARS[String(POS[pb]) + String(POS[rb])] || null; }
  function rel(bw, uw) {
    if (bw === uw) return "体用比肩";
    if (SHENG[uw] === bw) return "用生体";
    if (KE[bw] === uw) return "体克用";
    if (KE[uw] === bw) return "用克体";
    if (SHENG[bw] === uw) return "体生用";
    return "体用比肩";
  }
  function hx(u, l) { return { name: HEX[u + l] || (u + l), upper: u, lower: l }; }
  function lines(u, l) { const lo = LINES[l], up = LINES[u]; return [lo[2], lo[1], lo[0], up[2], up[1], up[0]]; }
  function byLines(a) {
    for (const k in LINES) { const b = LINES[k]; if (b[0] === a[0] && b[1] === a[1] && b[2] === a[2]) return k; }
    return "乾";
  }
  function mutual(u, l) { const a = lines(u, l); return hx(byLines([a[2], a[3], a[4]]), byLines([a[1], a[2], a[3]])); }
  function changed(u, l, mv) { const a = lines(u, l); a[mv - 1] ^= 1; return hx(byLines([a[3], a[4], a[5]]), byLines([a[0], a[1], a[2]])); }
  function stage(label, type, h, inUp) {
    const body = inUp ? h.lower : h.upper, use = inUp ? h.upper : h.lower;
    const r = rel(BAGUA_WX[body], BAGUA_WX[use]);
    const f = REL_F[r];
    /* P146：一卦定分 = 7 成体用生克 + 3 成卦象本身；四大难卦封顶（生克再好也压住）。 */
    const grade = HEXA_GRADE[h.name] || "平";
    const keS = FS[f[0]], gxS = HEXA_GRADE_SCORE[grade];
    let sc = STAGE_KE * keS + STAGE_GX * gxS;
    const hard = HEXA_HARD.indexOf(h.name) >= 0;
    if (hard && sc > HARD_CAP) sc = HARD_CAP;
    return { stage: label, type, hexagram: h.name, body, use, bodyWx: BAGUA_WX[body], useWx: BAGUA_WX[use],
             relation: r, fortune: f[0], interp: f[1],
             hexaGrade: grade, hexaHard: hard, keScore: keS, gxScore: gxS, stageScore: r3(sc) / 1000 };
  }

  function plum(sSt, gSt, zn) {
    const u = R2B[gSt % 8], l = R2B[(sSt + gSt) % 8];
    let mv = zn % 6; if (mv === 0) mv = 6;
    const inUp = mv >= 4;
    const stages = [stage("早年", "本卦", hx(u, l), inUp), stage("中年", "互卦", mutual(u, l), inUp), stage("晚年", "变卦", changed(u, l, mv), inUp)];
    const s = stages.reduce((a, x) => a + x.stageScore, 0) / 3;
    return { upper: u, lower: l, moving: mv, stages, score: r3(s) / 1000 };
  }

  /* P176：能量点按份数加权——核心格各 1 份、配偶／事业宫各 1 份、天格与三项关系点各 0.5 份。
     核心格：人格／地格／财格／灵格／总格／机缘宫／财帛宫；天格只沾姓，降为半份。
     配偶（母格+生肖）与事业宫（父格+母格+名+字+生肖）都要父母信息，份数不看性别都给 1 份，
     只有标签不同：女孩「配偶」标 core、「事业宫」标 one；男孩反过来。
     opt = { fsN, msN, sex }：fsN/msN 是父格／母格（姓笔画＋该亲生肖地支序数）。
     没填父母姓时只算 6 个核心 + 天格（7 个点），与旧版数值不同——这是 P176 明确改的份数，不是漂移。 */
  const W_PT_CORE = 1.0, W_PT_SEX = 1.0, W_PT_HALF = 0.5;
  function points(sSt, gSt, g2St, zn, opt) {
    const fsN = (opt && opt.fsN) || 0, msN = (opt && opt.msN) || 0;
    const sx = String((opt && opt.sex) || "").trim().toLowerCase();
    const female = ["male", "m", "男", "男孩", "男宝"].indexOf(sx) < 0;
    /* 算式按用户给的那张「关系点计算表」：字＝第二字（＝地格），名＝名首（名+字 − 字）。 */
    const m1St = Math.max(0, gSt - g2St);
    const items = [
      ["人格", "中年运势，六亲关系中代表自己", gSt, W_PT_CORE, "core", "名＋字"],
      ["地格", "晚年运势", g2St, W_PT_CORE, "core", "字（＝第二字）"],
      ["财格", "自己的财运", sSt + gSt, W_PT_CORE, "core", "姓＋名＋字"],
      ["灵格", "与外界总体关系", zn, W_PT_CORE, "core", "出生年份（取出生年地支序数 1—12）"],
      ["总格", "总体运势", sSt + gSt + zn, W_PT_CORE, "core", "姓＋名＋字＋属相"],
      ["机缘宫", "自己的机遇情况", zn + gSt, W_PT_CORE, "core", "属相＋名＋字"],
      ["天格", "早年运势（只沾姓，算半份）", sSt, W_PT_HALF, "half", "姓"]
    ];
    if (fsN && msN) {
      items.push(
        ["财帛宫", "看财帛与家底", fsN + msN + gSt, W_PT_CORE, "core", "父格＋母格＋名＋字"],
        ["配偶", "看婚姻（配偶宫）", msN + zn, W_PT_SEX, female ? "sexcore" : "one", "母亲姓＋自己属相"],
        ["事业宫", "看事业与志向", fsN + msN + gSt + zn, W_PT_SEX,
          female ? "one" : "sexcore", "父格＋母格＋名＋字＋自己属相"],
        ["父亲", "看父亲的助力与缘分", fsN, W_PT_HALF, "half", "父亲姓＋父亲属相"],
        ["母亲", "看母亲的助力与缘分", msN, W_PT_HALF, "half", "母亲姓＋母亲属相"],
        ["长辈", "看与长辈的缘分", fsN + msN, W_PT_HALF, "half", "父亲姓＋母亲姓"],
        ["兄弟", "看兄弟（同性同辈）缘分", fsN + m1St, W_PT_HALF, "half", "父亲姓＋自己名"],
        ["姊妹", "看姊妹（异性同辈）缘分", msN + m1St, W_PT_HALF, "half", "母亲姓＋自己名"],
        ["兄妹", "看兄弟姐妹整体缘分", fsN + msN + m1St, W_PT_HALF, "half", "父亲姓＋母亲姓＋自己名"],
        ["同事", "看同事、平辈的助力", zn + m1St, W_PT_HALF, "half", "自己属相＋自己名"],
        ["儿子", "看儿子的缘分", fsN + g2St, W_PT_HALF, "half", "父亲姓＋自己字"],
        ["女儿", "看女儿的缘分", msN + g2St, W_PT_HALF, "half", "母亲姓＋自己字"],
        ["长辈与子女", "看长辈对子女的照拂", fsN + msN + g2St, W_PT_HALF, "half", "父亲姓＋母亲姓＋自己字"],
        ["异性缘", "看异性缘厚薄", fsN + msN + zn, W_PT_HALF, "half", "父亲姓＋母亲姓＋自己属相"],
        ["情人", "看感情／桃花", fsN + zn, W_PT_HALF, "half", "父亲姓＋自己属相"]);
    }
    /* P179：孩子属相＝出生年地支序数（输入端的出生日期就能定），所以要父母信息也一样算。 */
    items.push(["孩子与其朋友", "看孩子与朋友的相处", zn + g2St, W_PT_HALF, "half", "孩子属相＋自己字"]);
    const rd = dz(gSt), rdw = DZWX[rd], rb = bg(gSt);
    const rs = star(rb, rb), rsw = rs ? rs[1] : "木";
    const out = [];
    for (const [key, meaning, v, w, role, formula] of items) {
      if (!v || v <= 0) continue;
      const d = dz(v), dw = DZWX[d];
      const f = key === "人格" ? "大吉" : cmpWx(dw, rdw);
      const rl = key === "人格" ? "无" : (DZREL[d + rd] || "无");
      const b = bg(v), st = star(b, rb);
      const sw = st ? st[1] : null;
      out.push({ key, meaning, value: v, dizhi: d, dizhiWx: dw, fortune: f, relation: rl, bagua: b,
        star: st ? st[0] : null, starWx: sw, starFortune: sw ? (key === "人格" ? "大吉" : cmpWx(sw, rsw)) : null,
        w, role, formula });
    }
    let den = 0, num = 0;
    for (const p of out) { den += p.w; num += FS[p.fortune] * p.w; }
    const s = den ? num / den : 0;
    return { renDizhi: rd, renDizhiWx: rdw, points: out, score: r3(s) / 1000,
             wCore: W_PT_CORE, wExt: W_PT_HALF, wSex: W_PT_SEX,
             fsN: fsN || null, msN: msN || null,
             hasParent: !!(fsN && msN), sex: female ? "female" : "male" };
  }

  /* zodiacOf(年柱)：「丙午」→ 7（马）。没生辰时返回 null。 */
  function zodiacOf(pillar) {
    if (!pillar || pillar.length < 2) return null;
    const z = ZODIAC_BY_ZHI[pillar[1]];
    return z ? ZODIAC_NUM[z] : null;
  }

  /* score：strokeOf(ch, mode) 由调用方给（web 侧是 MAP[ch]._kx/_cn）。 */
  function score(surname, given, zodiac, strokeOf, mode, parent) {
    const chars = Array.from(given || "");
    if (chars.length !== 2) return { ok: false, why: "这套算法要求一个「名」一个「字」，单字名不适用" };
    const st = ch => strokeOf(ch, mode) || 0;
    const miss = [surname, ...chars].filter(c => !st(c));
    if (miss.length) return { ok: false, why: "缺笔画数据：" + miss.join("、") };
    if (!zodiac) return { ok: false, why: "这套算法要生肖（立春为界）才能算灵格、总格、机缘宫与动爻" };
    const sSt = Array.from(surname).reduce((a, c) => a + st(c), 0);
    const gSt = chars.reduce((a, c) => a + st(c), 0);
    const ep = points(sSt, gSt, st(chars[1]), zodiac, parent || null);
    const pl = plum(sSt, gSt, zodiac);
    return { ok: true, score: r3((ep.score + pl.score) / 2) / 1000, energy: ep, plum: pl, x: gSt, mode: mode || "kx" };
  }

  /* ── 笔画带（P140）：源码 namingSuggestion.ts 的前半段 ──────────────────
     扫描 x＝名+字总笔画 1—12 → 按吉凶计数取前 3 → 再取「前 3」与「前 3+12」共 6 个
     → 梅花三卦再取前 2。与 naming/nameeval.py recommend() 同一份口径。
     两处口径差（同 Python）：① 源码扫描 9 点含配偶/财帛宫/事业宫（要父母姓与母亲生肖），
     这里只算 6 点；② 地格＝第二字笔画，扫描时 x 没拆成两个字，这一层算不了。 */
  const SCAN_KEYS = ["天格", "人格", "财格", "灵格", "总格", "机缘宫"];
  /* P181：配偶／财帛宫／事业宫在 X 层是算的（填了父母姓就算），旧文案把它们列在这里是 P131 残留 */
  const SCAN_SKIPPED = ["地格", "兄弟", "姊妹", "兄妹", "同事", "儿子", "女儿",
    "长辈与子女", "孩子与其朋友", "父亲", "母亲"];

  /* P181：份数与能量层逐项对齐（用户上一轮点名要「两层同一套系数」）。
     整份 1：人格／财格／灵格／总格／机缘宫／财帛宫／配偶／事业宫
     半份 0.5：天格／长辈／异性缘／情人
     改之前这里反着来——天格 1 份、财帛宫/配偶/事业宫只 0.5 份，同一个「份数」两层含义不同。 */
  const W_CORE = 1.0, W_EXT = 0.5, W_NINE = 0.2;
  function nineOf(v, renBagua, renStarWx) {
    const st = star(bg(v), renBagua);
    return st ? cmpWx(st[1], renStarWx) : null;
  }
  function scanRow(x, sSt, zn, fsSt, msSt) {
    const core = [["天格", sSt, W_EXT], ["人格", x, W_CORE], ["财格", sSt + x, W_CORE],
      ["灵格", zn, W_CORE], ["总格", sSt + x + zn, W_CORE], ["机缘宫", zn + x, W_CORE]];
    if (fsSt && msSt) core.push(["财帛宫", fsSt + msSt + x, W_CORE], ["配偶", msSt + zn, W_CORE],
      ["事业宫", fsSt + msSt + x + zn, W_CORE], ["长辈", fsSt + msSt, W_EXT],
      ["异性缘", fsSt + msSt + zn, W_EXT], ["情人", fsSt + zn, W_EXT]);
    const rw = DZWX[dz(x)], rb = bg(x);
    const rs = star(rb, rb), rsw = rs ? rs[1] : "木";
    const fc = {}, pts = [];
    let num = 0, den = 0;
    for (const [key, v, w] of core) {
      const f = key === "人格" ? "大吉" : cmpWx(DZWX[dz(v)], rw);
      const nf = key === "人格" ? "大吉" : nineOf(v, rb, rsw);
      fc[f] = (fc[f] || 0) + 1;
      num += w * FS[f]; den += w;
      pts.push({ key, value: v, fortune: f, w, nine: nf });
    }
    const w5 = den ? num / den : 0;
    const n9a = pts.filter(p => p.nine).map(p => FS[p.nine]);
    const n9 = n9a.length ? n9a.reduce((a, b) => a + b, 0) / n9a.length : w5;
    const sc = (1 - W_NINE) * w5 + W_NINE * n9;
    return { x, points: pts, fc, w5: r3(w5) / 1000, nine: r3(n9) / 1000, score: r3(sc) / 1000 };
  }

  function sortKey(fc) {
    const g = k => fc[k] || 0;
    return [g("小凶") + g("凶") + g("大凶"), g("大凶"), -g("大吉"), -g("吉"), -g("小吉")];
  }
  function cmpKeys(a, b) {
    for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return a[i] - b[i];
    return 0;
  }
  function topN(items, n) {
    const s = items.slice().sort((a, b) => cmpKeys(sortKey(a.fc), sortKey(b.fc)));
    const out = [];
    for (const it of s) {
      if (out.length < n || cmpKeys(sortKey(it.fc), sortKey(s[n - 1].fc)) === 0) out.push(it.x);
      else break;
    }
    return out;
  }

  /* recommend(surnameStrokes, zodiac)：返回 {ok,x:[…],top3:[…],rows:[…],plum:[…]} */
  function recommend(surnameStrokes, zodiac) {
    if (!surnameStrokes || !zodiac) return { ok: false, why: "笔画带要姓氏笔画与生肖" };
    const rows = [];
    for (let x = 1; x <= 12; x++) rows.push(scanRow(x, surnameStrokes, zodiac));
    const top3 = topN(rows, 3);
    const pc = [];
    for (const x of top3) {
      for (const y of [x, x + 12]) {
        const pl = plum(surnameStrokes, y, zodiac), fc = {};
        for (const st of pl.stages) fc[st.fortune] = (fc[st.fortune] || 0) + 1;
        pc.push({ x: y, plum: pl, fc });
      }
    }
    return { ok: true, surnameStrokes, zodiac, rows, top3,
      plum: pc.map(c => ({ x: c.x, score: c.plum.score, hex: c.plum.stages.map(s => s.hexagram), fc: c.fc })),
      x: topN(pc, 2), scanKeys: SCAN_KEYS, skipped: SCAN_SKIPPED };
  }


  /* ── P144：1—24 全扫 + 把 X 拆成「名 a ／ 字 b」────────────────────
     用户要求：先用 1—24 分别测算找「名+字」总笔画，再用梅花找出名与字各自的笔画。
     scan24  = X 层（6 个能量点；地格要拆开才算，所以这层不含地格）
     splitOfX= 拆分层（7 个点，含地格=字 b）＋整体梅花（上卦=X，同源码）
             ＋分卦梅花（上卦=名 a、下卦=字 b）——**分卦这一步源码没有**，是本引擎为「名/字各自笔画」新增
     recommend2 = 两层合起来，给出若干 (a,b) 对 */
  function scan24(sSt, zn, fsSt, msSt) {
    const rows = [];
    for (let x = 1; x <= 24; x++) rows.push(scanRow(x, sSt, zn, fsSt, msSt));
    return rows;
  }
  function plumAB(a, b, zn) {
    const u = R2B[a % 8], l = R2B[b % 8];
    let mv = zn % 6; if (mv === 0) mv = 6;
    const inUp = mv >= 4;
    const stages = [stage("早年", "本卦", hx(u, l), inUp), stage("中年", "互卦", mutual(u, l), inUp), stage("晚年", "变卦", changed(u, l, mv), inUp)];
    const sc = stages.reduce((a, x) => a + x.stageScore, 0) / 3;
    return { upper: u, lower: l, moving: mv, stages, score: r3(sc) / 1000 };
  }
  function splitOfX(x, sSt, zn) {
    /* P146：X 定住后，天格/人格/财格/灵格/总格/机缘宫全是常数，只有地格＝b 会变，
       所以 7 点平均会把差别稀释成 1/7。改三轴：地格 0.25 ＋ 梅花 0.70 ＋ 81 数理 0.05。 */
    const renWx = DZWX[dz(x)];
    const out = [];
    for (let a = 1; a < x; a++) {
      const b = x - a;
      if (b < 1) continue;
      const ep = points(sSt, x, b, zn);
      const diWx = DZWX[dz(b)];
      /* P147：地格与人格的刑冲合害优先于五行档（合＝吉、刑/冲＝大凶、害＝小凶） */
      const diRel = DZREL[dz(b) + dz(x)] || "无";
      let diGrade, diScore;
      if (diRel.indexOf("六合") >= 0) { diGrade = "大吉（六合）"; diScore = 1.0; }
      else if (diRel.indexOf("半三合") >= 0 || diRel.indexOf("半三会") >= 0 || diRel.indexOf("拱会") >= 0) { diGrade = "吉（半合）"; diScore = 0.8; }
      else if (diRel.indexOf("同宫") >= 0) { diGrade = "吉（同宫）"; diScore = 0.8; }
      else if (diRel.indexOf("冲") >= 0) { diGrade = "大凶（冲）"; diScore = 0.0; }
      else if (diRel.indexOf("刑") >= 0) { diGrade = "大凶（刑）"; diScore = 0.0; }
      else if (diRel.indexOf("害") >= 0) { diGrade = "小凶（害）"; diScore = 0.4; }
      else { diGrade = (b === x) ? "大吉" : cmpWx(diWx, renWx); diScore = FS[diGrade]; }
      const pa = plumAB(a, b, zn);
      const s81 = shu81Of(b);
      const sc = SPLIT_DIGE_W * diScore + SPLIT_PLUM_W * pa.score
        + SPLIT_SHU81_W * (s81.score === null ? 0.5 : s81.score);
      out.push({ a, b, x, energy: ep.score, plumAb: pa.score,
                 dige: diScore, digeGrade: diGrade, digeRel: diRel, digeDizhi: dz(b), digeWx: diWx,
                 shu81: s81, plumAbHex: pa.upper + pa.lower, plumAbStages: pa.stages,
                 score: r3(sc) / 1000 });
    }
    out.sort((p, q) => (q.score - p.score) || (p.a - q.a));
    return out;
  }
  function recommend2(sSt, zn, topX, perX, fsSt, msSt) {
    if (!sSt || !zn) return { ok: false, why: "笔画带要姓氏笔画与生肖" };
    topX = topX || 2; perX = perX || 2;
    const rows = scan24(sSt, zn, fsSt, msSt);
    const xs = topN(rows, topX);
    const pairs = [], detail = [];
    for (const x of xs) {
      const sp = splitOfX(x, sSt, zn);
      if (!sp.length) continue;
      const cut = sp.length >= perX ? sp[perX - 1].score : sp[sp.length - 1].score;
      const best = sp.filter(r => r.score >= cut).slice(0, 6);
      detail.push({ x, xScore: (rows.find(r => r.x === x) || {}).score, splits: best, all: sp.length });
      for (const r of best) pairs.push([r.a, r.b]);
    }
    const seen = new Set(), uniq = [];
    for (const p of pairs) { const k = p[0] + "," + p[1]; if (!seen.has(k)) { seen.add(k); uniq.push(p); } }
    return { ok: true, surnameStrokes: sSt, zodiac: zn, rows, xs, pairs: uniq, detail, scanKeys: SCAN_KEYS, skipped: SCAN_SKIPPED };
  }

  /* ── P154：X 层只扫 1—12，再把前三名展开 X／X+12／X+24 ──────────────
     用户观察（对）：X 与 X+12 在多数项上同结果——地支循环 12、五行循环 12、
     三才／九星按 8、81 数理按 81，所以 +12 真正会变的是梅花上卦（X%8）与 81 数理（X%81）。
     于是：1—12 初筛 → 前三名各扩三档 → 重算「梅花＋81」→ 拆 a+b → 三轴打分
     → 取前 n 组笔画组合（每个 X 最多 2 组，不够再放宽）→ 拿这 n 组去组字。
     与 Python 侧 naming/nameeval.py:recommend3 同口径（权重 0.55／0.30／0.15）。 */
  const X_EXPAND = [0, 12, 24], X_BASE_W = 0.55, X_PLUM_W = 0.30, X_SHU81_W = 0.15, N_PAIRS = 10;
  function xRecheck(y, sSt, zn) {
    const base = scanRow(y, sSt, zn), pl = plum(sSt, y, zn), s81 = shu81Of(y);
    const s81v = s81.score === null ? 0.5 : s81.score;
    const sc = X_BASE_W * base.score + X_PLUM_W * pl.score + X_SHU81_W * s81v;
    return { x: y, score: r3(sc) / 1000, base: base.score, plum: pl.score,
             plumHex: pl.stages.map(st => st.hexagram), shu81: s81v, shu81Grade: s81.grade };
  }
  function recommend3(sSt, zn, topX, nPairs, fsSt, msSt) {
    if (!sSt || !zn) return { ok: false, why: "笔画带要姓氏笔画与生肖" };
    topX = topX || 3; nPairs = nPairs || N_PAIRS;
    const rows = [];
    for (let x = 1; x <= 12; x++) rows.push(scanRow(x, sSt, zn, fsSt, msSt));
    const xs12 = topN(rows, topX), baseOf = {};
    rows.forEach(r => { baseOf[r.x] = r.score; });
    const expanded = [];
    for (const x of xs12) {
      for (const d of X_EXPAND) {
        const y = x + d;
        if (y < 1 || y > 48) continue;
        const r = xRecheck(y, sSt, zn);
        r.x12 = x; r.delta = d; r.xScore = baseOf[x];
        expanded.push(r);
      }
    }
    expanded.sort((p, q) => (q.score - p.score) || (p.x - q.x));
    const pool = [];
    for (const c of expanded) {
      const sp = splitOfX(c.x, sSt, zn).filter(r => r.a >= 2 && r.a <= 24 && r.b >= 2 && r.b <= 24);
      sp.slice(0, 6).forEach((r, i) => {
        pool.push({ a: r.a, b: r.b, x: c.x, xScore: c.score, rankInX: i, score: r.score,
                    dige: r.dige, digeGrade: r.digeGrade, digeRel: r.digeRel,
                    plumAb: r.plumAb, plumAbHex: r.plumAbHex,
                    shu81: r.shu81 && r.shu81.grade, shu81Score: r.shu81 && r.shu81.score });
      });
    }
    pool.sort((p, q) => (q.score - p.score) || (p.a - q.a));
    const pairs = [], detail = [];
    for (const cap of [2, 3, 6]) {
      const perX = {};
      detail.forEach(r => { perX[r.x] = (perX[r.x] || 0) + 1; });
      for (const r of pool) {
        if (pairs.length >= nPairs) break;
        if (pairs.some(q => q[0] === r.a && q[1] === r.b)) continue;
        if ((perX[r.x] || 0) >= cap) continue;
        pairs.push([r.a, r.b]); detail.push(r); perX[r.x] = (perX[r.x] || 0) + 1;
      }
      if (pairs.length >= nPairs) break;
    }
    const xs = [];
    pairs.forEach(([a, b]) => { if (xs.indexOf(a + b) < 0) xs.push(a + b); });
    return { ok: true, surnameStrokes: sSt, zodiac: zn, rows, xs12, expanded, xs,
             pairs, detail, nPairs, scanKeys: SCAN_KEYS, skipped: SCAN_SKIPPED };
  }

  global.NAME_EVAL = { score, zodiacOf, FS, FORTUNE_SCORE: FS, recommend, SCAN_KEYS, SCAN_SKIPPED,
    scan24, splitOfX, plumAB, recommend2, recommend3, xRecheck,
    SHU81, shu81Of, HEXA_GRADE, HEXA_HARD, HARD_CAP,
    SPLIT_W: { dige: SPLIT_DIGE_W, plum: SPLIT_PLUM_W, shu81: SPLIT_SHU81_W },
    SCAN_W: { core: W_CORE, ext: W_EXT, nine: W_NINE }, scanRow, DZREL };
})(typeof window !== "undefined" ? window : global);
