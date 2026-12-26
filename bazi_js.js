// P152：排盘层 JS 版（历法 / 四柱 / 节气 / 节后天数 / 真太阳时 / 夏令时 / 晚子时）
// 口径来源：bazi_core/paipan.py 的 run_paipan + auto_solar_term_day 移植。
// 关键取舍：年柱/月柱/节气时刻不靠 JS 现算天文（与 CPython 有 2–8 秒浮点差），
// 改为查 web/jieqi_table.js —— 由 lunar_python 冻结的 24 节气表（1900–2100，4872 条），
// 因此与 Python 逐秒一致；日柱/时柱/农历/生肖仍走 lunar.js（同一作者的同一算法）。
// 对账：work/p152/ref.json（1356 例）+ work/p152/diff.js。
(function (global) {
  const VERSION = "1.0.0-p152";
  const JIE_BY_ZHI = { "寅": "立春", "卯": "惊蛰", "辰": "清明", "巳": "立夏", "午": "芒种", "未": "小暑",
    "申": "立秋", "酉": "白露", "戌": "寒露", "亥": "立冬", "子": "大雪", "丑": "小寒" };
  const ZHI_BY_JIE = {};
  for (const z in JIE_BY_ZHI) ZHI_BY_JIE[JIE_BY_ZHI[z]] = z;
  const GAN = "甲乙丙丁戊己庚辛壬癸", ZHI = "子丑寅卯辰巳午未申酉戌亥";
  const DST_RANGES = [["1986-05-04", "1986-09-14"], ["1987-04-12", "1987-09-13"],
    ["1988-04-17", "1988-09-11"], ["1989-04-16", "1989-09-17"],
    ["1990-04-15", "1990-09-16"], ["1991-04-14", "1991-09-15"]];

  function p2(n) { return (n < 10 ? "0" : "") + n; }
  /* 全程用 UTC 字段表示「北京时间的钟面值」：绝不能用本地时区，
     否则运行环境时区（含历史夏令时/殖民时期偏移）会把两个时刻的差算歪
     ——实测 Asia/Singapore 下 1942-02 差出 90 分钟。 */
  function ymdhms(d) { return d.getUTCFullYear() + "-" + p2(d.getUTCMonth() + 1) + "-" + p2(d.getUTCDate()) + " " +
    p2(d.getUTCHours()) + ":" + p2(d.getUTCMinutes()) + ":" + p2(d.getUTCSeconds()); }
  /* 固定宽度键：YYYYMMDDHHMMSS，可直接按字符串比较（等长、各段零填充） */
  function keyOf(d) { return "" + d.getUTCFullYear() + p2(d.getUTCMonth() + 1) + p2(d.getUTCDate()) +
    p2(d.getUTCHours()) + p2(d.getUTCMinutes()) + p2(d.getUTCSeconds()); }
  function keyToDate(k) { return new Date(Date.UTC(+k.slice(0, 4), +k.slice(4, 6) - 1, +k.slice(6, 8),
    +k.slice(8, 10), +k.slice(10, 12), +k.slice(12, 14), 0)); }
  function mkdt(y, m, d, h, mi, s) { return new Date(Date.UTC(y, m - 1, d, h || 0, mi || 0, s || 0, 0)); }
  function addMin(d, n) { return new Date(d.getTime() + n * 60000); }

  /* ---------- 农历（查冻结月首表，不用 lunar.js 的朔算法） ---------- */
  const LDAY = ["初一","初二","初三","初四","初五","初六","初七","初八","初九","初十",
    "十一","十二","十三","十四","十五","十六","十七","十八","十九","二十",
    "廿一","廿二","廿三","廿四","廿五","廿六","廿七","廿八","廿九","三十"];
  const LMON = ["正","二","三","四","五","六","七","八","九","十","冬","腊"];
  const NUM = "〇一二三四五六七八九";
  let LM = null;
  function lunarTable() {
    if (LM) return LM;
    const raw = global.LUNAR_MONTHS;
    if (!raw) throw new Error("农历表未加载（lunar_table.js）");
    LM = raw.split("|").map(e => ({
      k: e.slice(0, 8), tag: e.slice(8, 11), ly: +e.slice(11, 15),
    }));
    return LM;
  }
  /* 公历日 → 农历（返回 {year, month, leap, day, text, shengxiao}） */
  function lunarOf(d) {
    const t = lunarTable(), k = keyOf(d).slice(0, 8);
    let lo = 0, hi = t.length - 1, pos = -1;
    while (lo <= hi) { const mid = (lo + hi) >> 1; if (t[mid].k <= k) { pos = mid; lo = mid + 1; } else hi = mid - 1; }
    if (pos < 0) throw new Error("农历表没覆盖这个日期：" + k);
    const leap = t[pos].tag.charAt(0) === "L";
    const month = leap ? +t[pos].tag.slice(1) : +t[pos].tag;
    const start = keyToDate(t[pos].k + "000000");
    const dk = keyToDate(k + "000000");                 // 只按「日期」相减，钟点不参与
    const dayN = Math.round((dk - start) / 86400000) + 1;
    const y = t[pos].ly;
    const yearCn = String(y).split("").map(c => NUM[+c]).join("");
    const text = yearCn + "年" + (leap ? "闰" : "") + LMON[month - 1] + "月" + LDAY[dayN - 1];
    return { year: y, month: month, leap: leap, day: dayN, text: text,
      shengxiao: "鼠牛虎兔龙蛇马羊猴鸡狗猪"[(((y - 4) % 12) + 12) % 12] };
  }

  /* ---------- 节气表（惰性解析一次） ---------- */
  let T = null;
  function table() {
    if (T) return T;
    const raw = global.JIEQI_TABLE, names = global.JIEQI_NAMES;
    if (!raw || !names) throw new Error("节气表未加载（jieqi_table.js）");
    const ke = [], ni = [];
    for (const it of raw.split(",")) { ke.push(it.slice(0, 14)); ni.push(+it.slice(14, 16)); }
    T = { ke: ke, ni: ni, names: names };
    return T;
  }
  /* 小于等于给定键的最后一条（jieOnly 时只认 12 个「节」） */
  function lastBefore(d, jieOnly) {
    const t = table(), k = keyOf(d);
    const isJie = n => ZHI_BY_JIE[t.names[n]] !== undefined;
    let lo = 0, hi = t.ke.length - 1, pos = -1;
    while (lo <= hi) {
      const mid = (lo + hi) >> 1;
      if (t.ke[mid] <= k) { pos = mid; lo = mid + 1; } else hi = mid - 1;
    }
    /* 先找「小于等于」的插入点，再往回走到最近的节（节与中气交替，最多退两步） */
    if (jieOnly) while (pos >= 0 && !isJie(t.ni[pos])) pos--;
    if (pos < 0) return null;
    return { key: t.ke[pos], name: t.names[t.ni[pos]] };
  }

  function dstRangeOf(d) {
    const s = d.getUTCFullYear() + "-" + p2(d.getUTCMonth() + 1) + "-" + p2(d.getUTCDate());
    for (const r of DST_RANGES) if (s >= r[0] && s <= r[1]) return r;
    return null;
  }
  /* apply_dst 等价实现；空档/重复抛错（与 Python 同文案） */
  function applyDst(d) {
    const r = dstRangeOf(d);
    if (!r) return { dt: d, applied: false };
    const mins = d.getUTCHours() * 60 + d.getUTCMinutes();
    const s = d.getUTCFullYear() + "-" + p2(d.getUTCMonth() + 1) + "-" + p2(d.getUTCDate());
    if (s === r[0]) {
      if (mins >= 120 && mins < 180) throw new Error("该钟点处于夏令时跳时空档");
      if (mins < 120) return { dt: d, applied: false };
      return { dt: addMin(d, -60), applied: true };
    }
    if (s === r[1]) {
      if (mins >= 60 && mins < 120) throw new Error("该钟点在夏令时转换时重复，请明确标准时刻");
      if (mins < 60) return { dt: addMin(d, -60), applied: true };
      return { dt: d, applied: false };
    }
    return { dt: addMin(d, -60), applied: true };
  }
  function trueSolar(d, lon, withEot) {
    let off = (lon - 120.0) * 4.0;
    if (withEot) {
      const jan1 = new Date(Date.UTC(d.getUTCFullYear(), 0, 1));
      const n = Math.floor((d - jan1) / 86400000) + 1;
      const b = 2 * Math.PI * (n - 81) / 364.0;
      off += 9.87 * Math.sin(2 * b) - 7.53 * Math.cos(b) - 1.5 * Math.sin(b);
    }
    return { dt: addMin(d, off), off: off };
  }
  /* Python 的 round(x,3) 语义：对双精度值本身做十进制四舍五入（不用 x*1000，
     那一步会把 15137.499999999998 抬成 15137.5，实测造成 0.001 的差） */
  function round3(x) {
    const neg = x < 0, s = Math.abs(x).toFixed(20);
    const dot = s.indexOf(".");
    const ip = s.slice(0, dot), fp = s.slice(dot + 1);
    let n = Number(ip + fp.slice(0, 3));
    if (fp.charAt(3) >= "5") n += 1;
    const v = n / 1000;
    return neg ? -v : v;
  }
  function ganZhi(i) { i = ((i % 60) + 60) % 60; return GAN[i % 10] + ZHI[i % 12]; }
  let LC = null;
  function lichunKey(y) {
    if (!LC) {
      LC = {};
      const t = table();
      for (let i = 0; i < t.ke.length; i++) if (t.names[t.ni[i]] === "立春") LC[+t.ke[i].slice(0, 4)] = t.ke[i];
    }
    return LC[y] || null;
  }
  /* 年柱：以立春为界；月柱：以「节」为界 + 五虎遁 */
  function yearMonthPillars(standardDt) {
    const lc = lastBefore(standardDt, true);
    if (!lc) throw new Error("节气表没覆盖这个日期：" + keyOf(standardDt));
    /* 年柱分界＝当年立春：查表取该公历年立春的时刻，比它早就算上一年 */
    let yYear = +lc.key.slice(0, 4);
    const lcKey = lichunKey(yYear);
    if (lcKey && lc.key < lcKey) yYear -= 1;
    const yGz = ganZhi(yYear - 1984);
    const zhi = ZHI_BY_JIE[lc.name];
    const order = (((ZHI.indexOf(zhi) - 2) + 12) % 12) + 1;   // 寅=1 … 丑=12
    const start = (GAN.indexOf(yGz[0]) * 2 + 2) % 10;
    return { year: yGz, month: GAN[(start + order - 1) % 10] + zhi, jie: lc };
  }
  function solarOf(d) {
    return global.Solar.fromYmdHms(d.getUTCFullYear(), d.getUTCMonth() + 1, d.getUTCDate(),
      d.getUTCHours(), d.getUTCMinutes(), d.getUTCSeconds());
  }
  /* 距上一个「节」的天数（auto_solar_term_day 等价，用冻结表） */
  function autoSolarTermDay(d) {
    try {
      const lc = lastBefore(d, true), LQ = lastBefore(d, false);
      if (!lc || !LQ) return null;
      const days = (d - keyToDate(lc.key)) / 1000 / 86400;
      if (days < 0 || days > 40) return null;
      return {
        day: Math.floor(days), jie_name: lc.name, jie_time: ymdhms(keyToDate(lc.key)),
        exact_days: round3(days),
        current_jieqi_name: LQ.name, current_jieqi_time: ymdhms(keyToDate(LQ.key)),
      };
    } catch (e) { return null; }
  }

  function runPaipan(q) {
    const sex = q.sex || "female";
    const truesun = !!q.truesun, eot = !!q.eot;
    const lon = (q.lon === null || q.lon === undefined) ? null : Number(q.lon);
    if (sex !== "male" && sex !== "female") throw new Error("sex需为male或female");
    if (lon !== null && (isNaN(lon) || lon < -180 || lon > 180)) throw new Error("lon越界");
    if (eot && (!truesun || lon === null)) throw new Error("eot需要truesun与经度");
    const sect = (q.sect === null || q.sect === undefined) ? 2 : Number(q.sect);
    const warnings = [];
    const civil = mkdt(q.y, q.m, q.d, q.h, q.mi, 0);
    let dt = civil, dstApplied = false;
    const basis = q.time_basis || (truesun ? "china_civil" : "china_standard");
    if (basis === "china_civil") { const r = applyDst(civil); dt = r.dt; dstApplied = r.applied; }
    const standardTime = dt;
    let tsOff = null;
    if (truesun) {
      if (lon !== null) { const r = trueSolar(dt, lon, eot); dt = r.dt; tsOff = r.off; }
      else warnings.push("未提供经度，未做经度时差校正");
    }
    const standardSolar = solarOf(standardTime);
    const correctedSolar = solarOf(dt);
    const ym = yearMonthPillars(standardTime);            // 年/月柱按北京时间节气表
    const ce = correctedSolar.getLunar().getEightChar(); ce.setSect(sect);
    const pillars = [ym.year, ym.month, ce.getDay(), ce.getTime()];
    const lunar = correctedSolar.getLunar();
    return {
      ok: true, 八字: pillars, 日主: pillars[2][0], 性别: sex,
      公历: correctedSolar.toYmdHms(), 节气参考公历: standardSolar.toYmdHms(),
      农历: lunarOf(dt).text, 生肖: lunarOf(dt).shengxiao,
      时间输入口径: basis, 原始公历: ymdhms(civil), 历法: "公历",
      真太阳时校正分钟: tsOff === null ? null : Math.round(tsOff * 10) / 10,
      夏令时回拨: dstApplied, 晚子时流派: sect,
      hour_stem_day_offset: (dt.getUTCHours() === 23 && sect === 2) ? 1 : 0,
      warnings: warnings, backend: "js_lunar",
      shishen: [ce.getYearShiShenGan(), ce.getMonthShiShenGan(), ce.getDayShiShenGan(), ce.getTimeShiShenGan()],
      hidegan: [ce.getYearHideGan(), ce.getMonthHideGan(), ce.getDayHideGan(), ce.getTimeHideGan()],
      nayin: [ce.getYearNaYin(), ce.getMonthNaYin(), ce.getDayNaYin(), ce.getTimeNaYin()],
    };
  }

  function analyze(q) {
    let r;
    try { r = runPaipan(q); } catch (e) { return { ok: false, error: e.message || String(e), stage: "paipan" }; }
    const t = r["节气参考公历"].split(/[-: ]/).map(Number);
    const raw = autoSolarTermDay(mkdt(t[0], t[1], t[2], t[3], t[4], t[5]));
    const info = raw ? { day: raw.day, name: raw.jie_name, time: raw.jie_time, exact: raw.exact_days,
      curName: raw.current_jieqi_name, curTime: raw.current_jieqi_time } : null;
    return {
      ok: true, bazi: r["八字"].join(" "), pillars: r["八字"], rizhu: r["日主"],
      gongli: r["公历"], nongli: r["农历"], shengxiao: r["生肖"], jie: info,
      tsMin: r["真太阳时校正分钟"], dst: r["夏令时回拨"], sect: r["晚子时流派"],
      hourOff: r["hour_stem_day_offset"], basis: r["时间输入口径"], warnings: r.warnings,
      shishen: r.shishen, hidegan: r.hidegan, nayin: r.nayin, engine: VERSION,
    };
  }

  global.BAZIJS = { analyze: analyze, runPaipan: runPaipan, autoSolarTermDay: autoSolarTermDay,
    version: VERSION };
})(typeof window !== "undefined" ? window : globalThis);
