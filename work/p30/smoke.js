/* P30 冒烟：不起浏览器，直接校验渲染层产物是否含 NaN/undefined/空表 */
const fs = require("fs");
const R = process.cwd() + "/";
global.window = global;
eval(fs.readFileSync(R + "web/data.js", "utf8"));
const D = global.DATA;
/* P139：字形换成 NameEvaluation 那套后，app.js 里的 shapeOf 要调 global.NAME_EVAL。
   漏了这一行，冒烟里的字形分会全部落回 0、五格·梅花明细永远不出现（线上是好的，测试是瞎的）。 */
eval(fs.readFileSync(R + "web/nameeval.js", "utf8"));
eval(fs.readFileSync(R + "web/app.js", "utf8"));
eval(fs.readFileSync(R + "web/report.js", "utf8"));
global.DATA = D;

const IV = JSON.parse(fs.readFileSync("work/p44/iv_golden.json", "utf8"));
const share = fs.readFileSync("work/p40/share_p26.txt", "utf8").trim();
let fail = 0;
const ok = (name, cond, extra) => { console.log((cond ? "  ✓ " : "  ✗ ") + name + (extra ? "  " + extra : "")); if (!cond) fail++; };

(async () => {
  const ctx = await REPORT.decode(share);
  ok("decode: 姓与候选数", ctx.surname === "陈" && ctx.list.length >= 10, ctx.list.length + " 名");
  ok("decode: 命盘字段", !!ctx.prof.bazi && ctx.prof.favored.length > 0, ctx.prof.bazi);

  const body = REPORT.body(ctx);
  const full = REPORT.build(ctx);
  for (const [n, h] of [["body", body], ["build", full]]) {
    ok(n + ": 无 NaN", !/NaN/.test(h));
    ok(n + ": 无 undefined", !/undefined/.test(h));
    ok(n + ": 含横评表", h.indexOf("候选横评") >= 0);
    ok(n + ": 含逐个看", h.indexOf("逐个看") >= 0);
  }
  ok("build: 说明 9 条", (full.match(/<b>\d\. /g) || []).length === 9, (full.match(/<b>\d\. /g) || []).length + " 条");

  // P47：爆款降权写成独立一行（为什么扣/扣多少/扣在哪个口径上），门槛三态写进报告正文
  ok("P47 报告含「爆款降权」独立行", (body.match(/爆款降权 <b>−?[0-9<]/g) || []).length >= ctx.list.length,
    (body.match(/爆款降权 <b>−?[0-9<]/g) || []).length + " 行");
  ok("P47 报告含「走忌门槛」一行", /走忌门槛 (自动放宽|严格剔除|完全不筛)/.test(body));
  const packT = REPORT.pack(Object.assign({}, ctx, { gate: "strict" }));
  ok("P47 门槛随分享码往返", (packT.gt === "strict") && REPORT.unpack(packT).gate === "strict", "gt=" + packT.gt);
  ok("P47 对比位不再被 cp 覆盖", REPORT.unpack(REPORT.pack(Object.assign({}, ctx, { compare: true }))).compare === true);

  // P48：池子漏斗统计对得上（枚举规模=used×(used−1)、各闸之和 ≤ 枚举、留下的=名单长度），报告能把它们说出来
  const p48 = JSON.parse(fs.readFileSync("work/p40/prof_m.json", "utf8"));
  const l48 = APP.generate("陈", p48, { sex: "male", top: 48, tier: "sa", radQ: 4, semQ: 3, dupW: 0.03, nat: 1, prov: "", dual: true, gate: "auto" });
  const st = l48.stat;
  ok("P48 统计：枚举规模自洽", st.scanned === st.used * (st.used - 1), st.scanned + " vs " + (st.used * (st.used - 1)));
  ok("P48 统计：漏斗逐级不增", st.tier <= st.all && st.sex <= st.tier && st.avoid <= st.sex && st.used <= st.avoid,
    [st.all, st.tier, st.sex, st.avoid, st.used].join(">="));
  ok("P48 统计：留下的等于名单长度", st.picked === l48.length, st.picked + " vs " + l48.length);
  ok("P48 统计：配额拦数是真数（不是 0）", st.quotaBlocked > 0 && st.gateBlocked > 0, "配额 " + st.quotaBlocked + "／门槛 " + st.gateBlocked);
  const wb = REPORT.whyBlock(st, null);
  ok("P48 报告：折叠块含漏斗与结论", wb.indexOf("字库漏斗") >= 0 && wb.indexOf("最后留下") >= 0 && wb.indexOf("不是估计") >= 0);
  // P49：放宽走「配额筛完仍不满」；递归那一遍门槛真的不筛；放宽买不到名字时如实标 futile
  // P163：大名单（>20）默认不再自动放宽门槛，所以回归用例显式打开放宽，专门测「放宽无收益」这条机制
  const o49 = { sex: "female", top: 48, tier: "sa", radQ: 4, semQ: 3, dupW: 0.03, nat: 1, prov: "", dual: true, relaxAlways: true };
  const r49 = APP.generate("李", JSON.parse(fs.readFileSync("work/p40/prof_f.json", "utf8")), Object.assign({ gate: "auto" }, o49));
  const f49 = APP.generate("李", JSON.parse(fs.readFileSync("work/p40/prof_f.json", "utf8")), Object.assign({ gate: "off" }, o49));
  const x49 = APP.generate("李", JSON.parse(fs.readFileSync("work/p40/prof_f.json", "utf8")), Object.assign({ gate: "auto", __relaxed: true }, o49));
  ok("P49 __relaxed 真的不筛门槛", x49.stat.gate === -1, "gate=" + x49.stat.gate);
  // P97：撤掉「异调近音 −0.3」后，几个候选不再被误扣，李姓女过配额闸的从 22 变 23（仍远小于 48，闸的结论不变）
  // P137：再变 23 → 24。原因是前端补了 y / w 声母（「耀 yào」原来被拆成 ini="" fin="yao"，
  // 现在 y + ao），这批以 y/w 起头的字叠韵、开口、细音判定全部归正，配额边界上
  // 「李嘉耀」被「李嘉祚」挤出、补进「李翠兰」。闸的结论不变：24 仍远小于 48。
  // P138：五行契合占比 38→15 后，配额边界又挪一位，24 → 23。断言不写死这个数，
  // 只钉住真正要守的两件事：远小于 48（配额才是闸）、放宽（门槛不筛）一个也没多出来。
  ok("P49 要 48 只出得了二十来个（配额是闸）", r49.length < 30 && r49.length === f49.length, r49.length + "/" + f49.length);
  ok("P49 放宽无收益时标 futile 且不放宽", !!r49.relaxFutile && r49.gateRelaxed === false && r49.relaxFutile.relaxedPicked === r49.length,
    r49.relaxFutile ? r49.relaxFutile.relaxedPicked + " vs " + r49.relaxFutile.strictPicked : "无");
  ok("P49 报告写明「门槛放宽也没用」", REPORT.whyBlock(r49.stat, null, r49.relaxFutile).indexOf("门槛放宽也没用") >= 0);
  ok("P49 满足额时不放宽不标 futile", (() => {
    const q = APP.generate("李", JSON.parse(fs.readFileSync("work/p40/prof_f.json", "utf8")), Object.assign({ gate: "auto" }, o49, { top: 10 }));
    return q.length === 10 && !q.relaxFutile && !q.gateRelaxed;
  })());

  // P50：配额试算表——6 档、当场跑、当前档标出来、放宽确实能多出名字且代价被写出来
  const pr50 = APP.quotaProbe("李", JSON.parse(fs.readFileSync("work/p40/prof_f.json", "utf8")),
    { sex: "female", top: 48, tier: "sa", radQ: 4, semQ: 3, dupW: 0.03, nat: 1, prov: "", dual: true });
  ok("P50 试算：6 档都跑了", pr50.rows.length === 6, pr50.rows.length + " 档");
  ok("P50 试算：当前档被标出且名数一致", pr50.rows.filter(x => x.isCur).length === 1
    && pr50.rows.find(x => x.isCur).got === pr50.current.got, "当前 " + pr50.current.got);
  ok("P50 试算：放宽能多出名字（配额确实是闸）",
    pr50.rows.find(x => x.lb === "不限").got === 48 && pr50.rows.find(x => x.lb === "不限").got > pr50.current.got,
    pr50.current.got + " → 48");
  ok("P50 试算：代价被记下来（不限档同部首堆到 ≥8）",
    pr50.rows.find(x => x.lb === "不限").radMax >= 8, "部首最多 " + pr50.rows.find(x => x.lb === "不限").radMax);
  const t50 = REPORT.probeTable(pr50);
  ok("P50 报告表：含档位、代价与「不是估算」", t50.indexOf("不限") >= 0 && t50.indexOf("同质化") >= 0 && t50.indexOf("当场跑") >= 0);

  // P51：名额约束随分享码往返、写进权重行；旧码没这两个字段时如实说「未记录」
  const c51 = Object.assign({}, ctx, { quota: { radQ: 4, semQ: 3 } });
  const p51 = REPORT.pack(c51);
  ok("P51 分享码带 rq/sq", p51.rq === 4 && p51.sq === 3, "rq=" + p51.rq + " sq=" + p51.sq);
  const u51 = REPORT.unpack(p51);
  ok("P51 解码还原名额约束", u51.quota && u51.quota.radQ === 4 && u51.quota.semQ === 3);
  const b51 = REPORT.body(c51);
  ok("P51 权重行写名额约束", b51.indexOf("名额约束 同义类 ≤3／同部首 ≤4") >= 0);
  const old51 = Object.assign({}, ctx); delete old51.quota;
  const p51o = REPORT.pack(old51); delete p51o.rq; delete p51o.sq;
  const b51o = REPORT.body(REPORT.unpack(p51o));
  ok("P51 旧码如实说未记录", b51o.indexOf("未记录") >= 0 && b51o.indexOf("旧版分享码") >= 0);

  // P52：试算表可点重排（页面带按钮、导出报告不带）、上一版对照数字自洽
  const t52 = REPORT.probeTable(pr50, true), t52e = REPORT.probeTable(pr50, false);
  ok("P52 试算表带「用这一档重排」按钮", t52.indexOf("probeUse") >= 0 && t52.indexOf("data-rq='6'") >= 0);
  ok("P52 导出报告不带按钮（点了没反应不如不给）", t52e.indexOf("probeUse") < 0);
  const pv52 = { quota: { radQ: 4, semQ: 3 }, count: 22, given: pr50.rows && ["柔瑗", "薇瑗", "珠菡"] };
  const c52 = Object.assign({}, ctx, { quota: { radQ: 6, semQ: 3 }, prev: pv52 });
  const l52 = REPORT.prevLine(c52, ctx.list);
  ok("P52 对照行：重合数不超过两版较小者", /两版重合 <b>0<\/b> 名/.test(l52) || /两版重合 <b>\d+<\/b>/.test(l52));
  ok("P52 对照行：掉出/新增与总数自洽", (() => {
    const m = l52.match(/出 <b>(\d+)<\/b> 名；两版重合 <b>(\d+)<\/b> 名，旧版有 <b>(\d+)<\/b> 名掉出、新版多 <b>(\d+)<\/b> 名/);
    if (!m) return false;
    const [cur, keep, out, add] = m.slice(1).map(Number);
    return keep + out === 22 && keep + add === cur;
  })());

  // P53：会话内对照清单一——≥2 条才进报告，基线行标出来，重合数照抄不重算
  const h53 = [{ semQ: 3, radQ: 4, count: 22, top5: ["柔瑗", "薇瑗"], overlap: 22 },
               { semQ: 3, radQ: 6, count: 26, top5: ["柔瑗"], overlap: 20 },
               { semQ: 3, radQ: 8, count: 28, top5: ["柔瑗"], overlap: 16 }];
  const th53 = REPORT.histTable(h53);
  ok("P53 清单表：基线+两条，重合数照抄", th53.indexOf("基线") >= 0 && th53.indexOf("20 名") >= 0 && th53.indexOf("16 名") >= 0);
  const c53a = Object.assign({}, ctx, { hist: h53.slice(0, 1) });
  const c53b = Object.assign({}, ctx, { hist: h53 });
  ok("P53 只有一条时不进报告", REPORT.build(c53a).indexOf("把名额松紧换几档试过的记录") < 0);
  ok("P53 两条以上才进报告", REPORT.build(c53b).indexOf("把名额松紧换几档试过的记录") >= 0);
  ok("P53 报告里不带「清空清单」按钮", th53.indexOf("清空清单") < 0);

  // P54：清单每行一句最短归因（只用当场计数，够名额时不编理由）
  ok("P54 归因：卡在配额并列出三道闸", (() => {
    const t = REPORT.whyShort({ count: 22, want: 48, quotaBlocked: 1178, homoBlocked: 146, gateBlocked: 84985, futile: true });
    return t.indexOf("卡在配额") === 0 && t.indexOf("1,178") > 0 && t.indexOf("放宽无收益") > 0;
  })());
  ok("P54 归因：够名额时不啰嗦", REPORT.whyShort({ count: 48, want: 48 }) === "够名额");
  ok("P54 归因：放宽补了几名要说出来", REPORT.whyShort({ count: 26, want: 48, quotaBlocked: 900, relaxed: true, relaxedIn: 3 }).indexOf("放宽补 3 名") > 0);
  const th54 = REPORT.histTable([{ semQ: 3, radQ: 4, count: 22, want: 48, top5: ["甲"], overlap: 22, quotaBlocked: 1178, homoBlocked: 146 },
                                 { semQ: 3, radQ: 6, count: 26, want: 48, top5: ["甲"], overlap: 20, quotaBlocked: 900 }]);
  ok("P54 清单表带归因列", th54.indexOf("为什么是这么多") > 0 && th54.indexOf("卡在配额") > 0);

  // P57：指纹补 dual / dupMode；超 5 组的旧对照折叠进「更早」而不是删除
  ok("P57 并表与同名口径进指纹",
    REPORT.fpKey({ dialect: 0.05, dupW: 0.03, gate: "auto", dual: true, dupMode: "char" })
    !== REPORT.fpKey({ dialect: 0.05, dupW: 0.03, gate: "auto", dual: true, dupMode: "sound" })
    /* P138：指纹末尾多了「两字同补」一段（默认 off），所以这里不再钉整串结尾，
       只钉「关并表会换一个指纹」这一件事。 */
    && REPORT.fpKey({ dialect: 0.05, dupW: 0.03, gate: "auto", dual: false, dupMode: "char" })
      !== REPORT.fpKey({ dialect: 0.05, dupW: 0.03, gate: "auto", dual: true, dupMode: "char" })
    && REPORT.fpKey({ dialect: 0.05, dupW: 0.03, gate: "auto", dual: true, dupMode: "char", both: "only" })
      !== REPORT.fpKey({ dialect: 0.05, dupW: 0.03, gate: "auto", dual: true, dupMode: "char" }));
  const h57 = [
    { radQ: 4, semQ: 3, count: 10, top5: ["甲"], overlap: 10, dl: 5, dw: 3, gt: "auto", du: 1, dm: "char", base: true, k: 0 },
    { radQ: 4, semQ: 3, count: 10, top5: ["甲"], overlap: 10, dl: 15, dw: 3, gt: "auto", du: 1, dm: "char", arch: true, k: 1 },
    { radQ: 4, semQ: 3, count: 10, top5: ["甲"], overlap: 10, dl: 5, dw: 3, gt: "auto", du: 1, dm: "sound", arch: true, k: 1 }
  ];
  const t57 = REPORT.histTable(h57, { quota: { radQ: 4, semQ: 3 }, dialect: 0.05, dupW: 0.03, gate: "auto", dual: true, dupMode: "char" }, { btn: true });
  ok("P57 旧组折叠进「更早」不删除", t57.indexOf("更早（已折叠 2 组、2 档）") > 0 && (t57.match(/参数组/g) || []).length === 3);
  ok("P57 折叠区仍可跳回", (t57.match(/histGo/g) || []).length === 2);
  ok("P57 组标题写出并表与同名口径", REPORT.histTable(h57, { quota: { radQ: 4, semQ: 3 }, dialect: 0.05, dupW: 0.03, gate: "auto", dual: true, dupMode: "char" }, {}).indexOf("同名 含同音") > 0);

  // P56：清单键＝配额＋参数指纹——同配额不同参数不再互相覆盖，分组成可折叠的参数组
  /* P138：默认指纹末尾多了一段「两字同补 off」；改成按段比对，不再整串写死。 */
  ok("P56 默认指纹", (() => {
    const k = REPORT.fpKey({ dialect: 0.05, dupW: 0.03, gate: "auto", dual: true, dupMode: "char" });
    const k2 = REPORT.fpKey({ dialect: 0.05, dupW: 0.03, gate: "auto", dual: true, dupMode: "char", both: "off" });
    // 旧记录没有 both 字段 → 写 "-"（不猜成 off）；显式 off → "off"。两者必须不同，这就是 P56 的规矩。
    return k.startsWith("5|3|auto|1|char") && k.endsWith("|-") && k2.endsWith("|off");
  })());
  const h56 = [
    { radQ: 4, semQ: 3, count: 22, want: 48, top5: ["甲"], overlap: 22, dl: 5, dw: 3, gt: "auto", base: true, k: 0 },
    { radQ: 6, semQ: 3, count: 26, want: 48, top5: ["甲"], overlap: 20, dl: 5, dw: 3, gt: "auto", base: false, k: 1 },
    { radQ: 6, semQ: 3, count: 26, want: 48, top5: ["乙"], overlap: 12, dl: 15, dw: 3, gt: "auto", base: false, k: 1 }
  ];
  const g56 = REPORT.histGroups(h56);
  ok("P56 同配额不同方言分成两组", g56.length === 2 && g56[0].rows.length === 2 && g56[1].rows.length === 1);
  const t56 = REPORT.histTable(h56, { quota: { radQ: 6, semQ: 3 }, dialect: 0.15, dupW: 0.03, gate: "auto" }, { btn: true });
  ok("P56 当前参数组被标出", t56.indexOf("参数组 2") > 0 && t56.indexOf("（当前参数）") > 0 && (t56.match(/← 当前/g) || []).length === 1);
  ok("P56 两组各自成表", (t56.match(/<table/g) || []).length === 2 && (t56.match(/<details class='hgrp'/g) || []).length === 2);
  ok("P56 按钮带参数指纹", t56.indexOf("data-dl='5'") > 0 && t56.indexOf("data-gt='auto'") > 0);

  // P58：静态守护——「先记清单、再拍 CURRENT」，否则导出的报告永远缺最新一行（P52 起的旧账）
  const pageSrc = fs.readFileSync(R + "web/index.html", "utf8");
  const iRec = pageSrc.indexOf("recordHist(list, {"), iCur = pageSrc.indexOf("CURRENT = {");
  ok("P58 先记清单再拍 CURRENT", iRec > 0 && iCur > 0 && iRec < iCur);
  ok("P58 作废提示与历史条件都在页面上", pageSrc.indexOf("histVoidHtml") > 0 && pageSrc.indexOf("cxOf(surname, prof, tier, prov)") > 0);

  // P58：命盘指纹——跨姓氏／命盘／字库的旧对照必须被标出来，不能混着当同一次比较
  const cxA = "李|丙午 庚子 己巳 己巳|sa|-", cxB = "陈|丙午 庚子 己巳 己巳|sa|-";
  const h58 = [
    { radQ: 4, semQ: 3, count: 10, top5: ["甲"], overlap: 10, dl: 5, dw: 3, gt: "auto", du: 1, dm: "char", cx: cxA, cxTxt: "李姓 · 丙午…", base: true, k: 0 },
    { radQ: 3, semQ: 2, count: 8, top5: ["乙"], overlap: 6, dl: 5, dw: 3, gt: "auto", du: 1, dm: "char", cx: cxB, cxTxt: "陈姓 · 丙午…", k: 1 }
  ];
  const t58 = REPORT.histTable(h58, { quota: { radQ: 3, semQ: 2 }, dialect: 0.05, dupW: 0.03, gate: "auto", dual: true, dupMode: "char", cx: cxB }, { btn: true });
  ok("P58 跨命盘的行被标 ⚠", t58.indexOf("⚠ 跨命盘对照") > 0 && t58.indexOf("⚠ 基线") > 0);
  const h58b = h58.map(r => Object.assign({}, r, { cx: cxA }));
  const t58b = REPORT.histTable(h58b, { quota: { radQ: 3, semQ: 2 }, dialect: 0.05, dupW: 0.03, gate: "auto", dual: true, dupMode: "char", cx: cxA }, {});
  ok("P58 同盘时不乱报警", t58b.indexOf("跨命盘") < 0);
  ok("P58 告警只说档数不猜分数", /下面有 <b>1<\/b> 档/.test(t58));
  // P59：作废的行可以「仍然要和它比」——摆上桌但只读，不给跳档按钮
  const h59 = h58.concat([{ radQ: 6, semQ: 3, count: 12, top5: ["丙"], overlap: 5, dl: 5, dw: 3, gt: "auto", du: 1, dm: "char", cx: cxB, cxTxt: "陈姓 · 丙午…", k: 2 }]);
  const t59 = REPORT.histTable(h59, { quota: { radQ: 3, semQ: 2 }, dialect: 0.05, dupW: 0.03, gate: "auto", dual: true, dupMode: "char", cx: cxB }, { btn: true });
  ok("P59 fpShort 已导出（页面作废摘要要用）", typeof REPORT.fpShort === "function" && REPORT.fpShort({ dl: 5, dw: 3, gt: "auto", du: 0, dm: "sound" }) === "・并表 关・同名 含同音");
  // P60：每档记最高分与时刻——能看「这一档最高 0.959」，但跨盘不许拿来比大小
  const h60 = [
    { radQ: 4, semQ: 3, count: 10, want: 10, top5: ["甲"], overlap: 10, dl: 5, dw: 3, gt: "auto", du: 1, dm: "char", cx: cxA, cxTxt: "李姓 · 丙午…", base: true, k: 0, best: 0.9594, at: "10:21:07" },
    { radQ: 3, semQ: 2, count: 8, want: 10, top5: ["乙"], overlap: 6, dl: 5, dw: 3, gt: "auto", du: 1, dm: "char", cx: cxA, cxTxt: "李姓 · 丙午…", k: 1, best: 0.9412, at: "10:22:31" }
  ];
  const t60 = REPORT.histTable(h60, { quota: { radQ: 3, semQ: 2 }, dialect: 0.05, dupW: 0.03, gate: "auto", dual: true, dupMode: "char", cx: cxA }, {});
  ok("P60 每档显示最高分（三位小数）", t60.indexOf("最高 0.959") > 0 && t60.indexOf("最高 0.941") > 0);
  ok("P60 记录时刻进悬停", t60.indexOf("记于 10:21:07") > 0);
  const t60b = REPORT.histTable([{ radQ: 4, semQ: 3, count: 3, top5: ["甲"], dl: 5, dw: 3, gt: "auto", du: 1, dm: "char", base: true, k: 0 }], {}, {});
  ok("P60 没记过分的老数据不显示 NaN", t60b.indexOf("最高") < 0 && t60b.indexOf("NaN") < 0);
  ok("P59 跨盘行不会被误标「当前」", (t59.match(/← 当前/g) || []).length === 1 && t59.indexOf("档 2　← 当前") < 0);
  ok("P59 跨盘行不给「回到这一档」", t59.indexOf("跨盘·只读") > 0 && (t59.match(/histGo/g) || []).length === 1);

  // P55：清单行可跳回任意一档（页面按钮）、报告里标出「← 当前」且只有一处
  const h55 = [{ semQ: 3, radQ: 4, count: 22, want: 48, top5: ["甲"], overlap: 22 },
               { semQ: 3, radQ: 6, count: 26, want: 48, top5: ["甲"], overlap: 20 }];
  const t55a = REPORT.histTable(h55, { radQ: 6, semQ: 3 });
  ok("P55 当前档被标出", (t55a.match(/← 当前/g) || []).length === 1 && t55a.indexOf("第 2 条　← 当前") > 0);
  const t55b = REPORT.histTable(h55, { radQ: 4, semQ: 3 });
  ok("P55 切到基线时标记跟着走", t55b.indexOf("基线　← 当前") > 0 && (t55b.match(/← 当前/g) || []).length === 1);
  ok("P55 报告里不给「回到这一档」按钮", t55a.indexOf("histGo") < 0);

  ok("P48 报告：没有统计时如实说明", (() => {
    const c2 = Object.assign({}, ctx, { fromCode: true, stat: null });
    const h2 = REPORT.build(c2);
    return h2.indexOf("分享码") >= 0 && h2.indexOf("没带") >= 0;
  })());

  const card = REPORT.card(ctx, 0);
  ok("card: 无 NaN/undefined", !/NaN|undefined/.test(card));
  ok("card: 含姓名与赠言", card.indexOf(ctx.list[0].name) >= 0 && card.indexOf("赠") >= 0);
  ok("card: A4 页面规则", card.indexOf("@page{size:A4;margin:0}") >= 0);

  const c1 = REPORT.voteCode("陈沐清", "三姑");
  const c2 = REPORT.voteCode("陈溪沁", "");
  ok("vote: 编解码往返", REPORT.voteParse(c1).name === "陈沐清" && REPORT.voteParse(c1).nick === "三姑");
  ok("vote: 坏码被拒", REPORT.voteParse("NZ1.broken.zz") === null && REPORT.voteParse("") === null);
  const t = REPORT.voteTally([c1, c2, c1, "NZ1.broken.zz"], ctx.list);
  // P36：区间降权的数值必须与 Python penalty_iv 逐个相同（两边同点、同序积分）
  const par = [[0.03, 0.16, 0], [770, 1387, 0.03], [50, 50, 0.0187], [180, 260, 0.0299], [1.06, 6.6, 0.0002]];
  const bad = par.filter(r => Math.abs(APP.dupPenIv(r[0], r[1], 0.03) - r[2]) > 1e-9);
  ok("P36 区间降权与 Python 同值", bad.length === 0, bad.length ? JSON.stringify(bad) : "5/5");
  // P37：同音区间两端也要与 Python 一致（池外字 U 已统一走官方字榜）
  const sv = [["子涵", 2316.0, 2421.2], ["一诺", 925.9, 997.2], ["仁馥", 1.9, 60.0]];
  const sbad = sv.filter(r => {
    const g = r[0], v = APP.soundRiskIv("陈", g[0], g[1] || "");
    return Math.abs(v.lo - r[1]) > Math.max(0.3, r[1] * 0.005) || Math.abs(v.hi - r[2]) > Math.max(0.3, r[2] * 0.005);
  });
  ok("P37 同音区间与 Python 同值", sbad.length === 0, sbad.length ? JSON.stringify(sbad) : "3/3");
  // P38 口径总表：数据必须齐、且报告里渲染成表；每个区间行都有上下界说明
  const CAL = (global.DATA && global.DATA.caliber) || [];
  ok("P38 口径总表 18 行", CAL.length === 18, CAL.length + " 行");
  ok("P38 每行都有 unit/lo/hi/use", CAL.every(r => r.unit && r.lo && r.hi && r.use));
  ok("P38 报告含口径总表", full.indexOf("口径总表（18 行）") >= 0 && full.indexOf("属于哪把尺") >= 0);
  ok("P38 单位不许混", (CAL.find(r => r.key === "dup_all") || {}).unit.indexOf("不是每年") >= 0);
  ok("vote: 计票", t.rows[0].name === "陈沐清" && t.rows[0].votes === 2 && t.rows.length === 2 && t.bad.length === 1);

  // 生成器：默认 12 名、分数降序、无重复名
  const prof = Object.assign({}, ctx.prof, { weights: { 水: 0.62, 土: 0.55, 金: 0.50 } });
  const list = APP.generate("陈", prof, { sex: "female", top: 12, tier: "s", radQ: 4, semQ: 3, dupW: 0.03, nat: 1 });
  ok("generate: 返回 12 名", list.length === 12, list.length + "");
  ok("generate: 分数降序", list.every((s, i) => i === 0 || list[i - 1].total >= s.total));
  ok("generate: 名字不重复", new Set(list.map(s => s.name)).size === list.length);

  // P39 活文档：权重只有一份，且页面/报告显示的数加起来必须是 1.00
  const P = D.prop || {}, PS = D.propSum || 100;
  const psum = Object.keys(P).reduce((a, k) => a + P[k], 0);
  /* P178：六项固定比例合计换成 80（PROP_SUM=80），字形档默认 20% 才是第 100 个百分点。 */
  const SHW = Math.round(((D.shapeW == null ? 0.20 : D.shapeW)) * 100);
  ok("P39 权重比例合计 100", psum + SHW === 100 && PS === 80, psum + "+" + SHW + "/" + PS);
  /* P139：p40 那条旧分享链没有字形权重（老码不带 sw），权重行会诚实写「未记录」。
     所以「九项合计＝1」要用一条带 shapeW 的报告来测——顺带验证「字形调到 5% 时分母仍然归 1」。 */
  const fullW = REPORT.build(Object.assign({}, ctx, { shapeW: 0.05, dialect: 0.05 }));
  const wl = /打分权重：([^<]*)</.exec(fullW) || /打分权重：([^<]*)</.exec(full);
  const wn = wl ? (wl[1].match(/\d\.\d\d/g) || []).map(Number) : [];
  /* P139：权重行现在是「七项固定 ＋ 方言 ＋ 字形」共 9 个数（字形 0 时也写成 0.00，后缀注明不进分），
     九个数直接相加必须等于 1——不能再像以前那样另加一个默认方言值，那会把方言算两遍。 */
  const wsum = wn.slice(0, 9).reduce((a, b) => a + b, 0);
  ok("P39 报告权重行合计 ≈1.00", wn.length >= 9 && Math.abs(wsum - 1) <= 0.021,
    wn.slice(0, 9).join("+") + "=" + wsum.toFixed(3));
  /* P139：字形换成 NameEvaluation 之后，两个只在真机上才暴露的坑各钉一条——
     ① 明细里的三卦字段名是 stage/type/hexagram/fortune（差点写成 name/kind/hex → 满屏 undefined）；
     ② 分享码必须带每个能量点的笔画数，否则远端只读页只能显示吉凶、显示不了「天 8／人 26」。 */
  /* P156：这条守卫原来要求整行逐字相同，一改就误报。改成「四个必填键存在、且没被写成旧名」——
     要守的是「别把 stage 写成 name」这件事，不是守那一行的排版。 */
  ok("P139 三卦字段名映射对（NAME_EVAL 用 stage/hexagram/fortune）", (() => {
    const src = fs.readFileSync("web/app.js", "utf8");
    const m = src.match(/stages: ne\.plum\.stages\.map\(g => \(\{([\s\S]{0,400}?)\}\)\)/);
    if (!m) return false;
    const body = m[1];
    return /name: g\.stage/.test(body) && /hex: g\.hexagram/.test(body) && /f: g\.fortune/.test(body)
      && /kind: g\.type/.test(body)
      /* 旧错写法是「name: g.name」（把 stage 接错字段），不是「hex: g.hex」——
         后者会误伤正确的「hex: g.hexagram」（`hex: g.hex` 是它的前缀）。 */
      && !/name: g\.name\b|stage: g\.stage\b/.test(body);
  })());
  ok("P139 分享码带五格·梅花每点笔画数",
    /s\.shapeNE\.pts\.map\(p => p\.v\)\.join\("\/"\)/.test(fs.readFileSync("web/report.js", "utf8")));
  {
    const ctx2 = Object.assign({}, ctx, { list: list, shapeW: 0.05 });
    const b2 = REPORT.body(ctx2);
    /* 注意：report.js 源码里本来就有「typeof APP !== "undefined"」这种句子，
       所以不能拿 /undefined/ 全篇找——只看「渲染出来会让人看见的 undefined」：
       >undefined< 这种裸标签，或「undefined 大吉/卦名」这种拼进句子的。 */
    ok("P139 详情里有五格·梅花且看不到 undefined",
      /五格·梅花，NameEvaluation/.test(b2) && !/>undefined</.test(b2)
      && !/undefined (大吉|吉|小吉|小凶|大凶)/.test(b2),
      (() => { const m = b2.match(/.{40}undefined.{40}/); return m ? m[0].replace(/\s+/g, " ") : "无"; })());
  }
  /* P140：笔画带——① 两端 recommend 同序（JS 与 Python 都算出 17/5）；
     ② 三态真起作用（only 的 x 全在带内、prefer 首位在带内、off 不动）；
     ③ 详情里必须交代「6 个点／缺地格」这句缺口，不然家长会以为与原作者站一致。 */
  {
    /* Python 侧同一组数在 naming/tests.py 的 t_band_scan 里钉着（8 画＋生肖 7 → 11/5/2 与 17/5） */
    const rec0 = global.NAME_EVAL.recommend(8, 7);
    ok("P140 笔画带扫描 top3 与推荐带同序", JSON.stringify(rec0.top3) === "[11,5,2]" && JSON.stringify(rec0.x) === "[17,5]",
      JSON.stringify(rec0.top3) + " / " + JSON.stringify(rec0.x));
    const S = ctx.surname, PR = ctx.prof;
    const st = c => ((APP.MAP[c] && APP.MAP[c]._kx) || 0);
    const xOf = g => Array.from(g).reduce((a, c) => a + st(c), 0);
    /* P154：生成侧改用 recommend3（1—12 初筛＋前三扩三档＋前 10 组笔画），断言跟着换口径 */
    const _sSt = Array.from(S).reduce((a, c) => a + st(c), 0);
    const _zn = global.NAME_EVAL.zodiacOf(String(PR.bazi || "").split(/\s+/)[0]);
    const rec = Object.assign({}, global.NAME_EVAL.recommend(_sSt, _zn),
      { x: global.NAME_EVAL.recommend3(_sSt, _zn, 3, 10).xs });
    const base = { sex: "male", tier: "s", top: 6, dialect: 0.05, dual: true };
    const rOff = APP.generate(S, PR, Object.assign({}, base, { band: "off" }));
    const rNone = APP.generate(S, PR, Object.assign({}, base));
    const rPre = APP.generate(S, PR, Object.assign({}, base, { band: "prefer" }));
    const rOnly = APP.generate(S, PR, Object.assign({}, base, { band: "only" }));
    const set = new Set(rec.x);
    ok("P140 only 全在带内 / prefer 首位在带内 / off 与不传等价",
      rOnly.every(s => set.has(xOf(s.given))) && set.has(xOf(rPre[0].given))
      && rNone.map(s => s.given).join() === rOff.map(s => s.given).join()
      && rPre[0].total <= rOff[0].total,
      "带=" + rec.x.join("、") + " off=" + rOff[0].given + " pre=" + rPre[0].given
      + " pre分=" + rPre[0].total.toFixed(3) + " off分=" + rOff[0].total.toFixed(3));
    const b3 = REPORT.body(Object.assign({}, ctx, { list: rOff, band: "off",
      bandInfo: { mode: "off", x: rec.x, top3: rec.top3 } }));
    /* P144：带子改成「名 a／字 b」两层后，正文开头变成「…前半段：先扫 1—24…」，
       但三句实话（6 点、缺地格、分卦无出处）必须还在，所以按更关键的那几句判。 */
    /* P147：X 层换成「核心 6 点×2＋关系点×0.5＋九星轴 0.2」，原「只用 6 个能量点」改成新口径，
       三句实话换成：核心 6 点各 2 份、关系点要父母姓、九星轴 0.2。 */
    /* P181：X 层份数与能量层统一后，正文不再说「核心 6 点各 2 份」（那是 P147 的口径），
       改成逐项列「各算 1 份／各 0.5 份」。断言跟着口径走，但仍钉住三句实话。 */
    ok("P140 详情有笔画带且写明 X 层三档权重",
      /笔画带（NameEvaluation 前半段/.test(b3) && /两层同一张表/.test(b3)
      && /各算 1 份/.test(b3) && /各 0\.5 份/.test(b3) && /九星吉凶轴占总分 0\.2/.test(b3),
      "份数口径：" + (/两层同一张表/.test(b3) ? "已写明两层同表" : "缺失"));
    /* P142：可达性刻度——数字必须与 Python naming/tests.py 的 t_band_span 四个数完全一致，
       否则「两端同口径」这句话在这里就破了。 */
    const sp0 = APP.spanOf("kx");
    ok("P142 池子规模与笔画和分布两端一致",
      sp0.n === 1056 && sp0.total === 557040 && sp0.byX[17] === 22186 && (sp0.byX[5] || 0) === 8 && !sp0.byX[2],
      "n=" + sp0.n + " total=" + sp0.total + " x17=" + sp0.byX[17] + " x5=" + (sp0.byX[5] || 0));
    const bp0 = APP.bandPoints(rec.x, "kx");
    ok("P142 带宽刻度按组数从多到少排、窄的那一档被标出来",
      bp0.points.length === rec.x.length
      && bp0.points.every((p, i) => i === 0 || bp0.points[i - 1].n >= p.n)
      && bp0.points.some(p => p.thin === (p.n < 50)),
      JSON.stringify(bp0.points));
    const b4 = REPORT.body(Object.assign({}, ctx, { list: rOnly, band: "only",
      bandInfo: { mode: "only", x: rec.x, top3: rec.top3 } }));
    /* P154：带子从 5 组放宽到 10 组后，每一对都够宽，「几乎出不了名字」这句可能不出现，只钉结构 */
    ok("P142 报告里写明池子有多宽", /池子有多宽/.test(b4) && /两字组合/.test(b4));
    /* P142b：带内试算——前端 bandFunnel 必须与 Python naming/bandfunnel.py 的六个级数一模一样
       （林·男·2026-12-18 08:30·带内 ＝ 1049/907/91841/53876/53852/53217，P183 扩池后整体上移）。 */
    /* 分享码里的 prof 不带 weights（老码），这里补一份真权重再数；
       带权重的六个数「与 Python 逐字一致」已由 naming/tests.py 的 t_band_funnel
       和生成页／只读页两处实测钉住，这里只钉结构：池子恒定、四道闸越拦越少。 */
    const profW = Object.assign({}, ctx.prof, { weights: { 水: 0.62, 土: 0.55, 金: 0.50 } });
    const fn0 = APP.bandFunnel(ctx.surname || "林", profW,
      { sex: ctx.sex || "male", mode: "kx", dialect: 0.05 }, rec.x);
    ok("P142b 带内试算：池子 1,056、四道闸越拦越少、末级 = 真候选来源",
      fn0.pool === 1056 && fn0.sexed > 0 && fn0.sexed <= 1056
      && fn0.gated > 0 && fn0.elem > 0 && fn0.elem <= fn0.gated
      && fn0.homo <= fn0.elem && fn0.tab <= fn0.homo, JSON.stringify(fn0));
    ok("P142b 方言权重 0 时末级不减、带子为空时不数",
      APP.bandFunnel("林", profW, { sex: "male", mode: "kx", dialect: 0 }, rec.x).tab
        === APP.bandFunnel("林", profW, { sex: "male", mode: "kx", dialect: 0 }, rec.x).homo
      && APP.bandFunnel("林", profW, { sex: "male", mode: "kx", dialect: 0.05 }, []).gated === 0);
    const b5 = REPORT.body(Object.assign({}, ctx, { list: rOnly, band: "only",
      bandInfo: { mode: "only", x: rec.x, top3: rec.top3, hitPicked: 10 } }));
    ok("P142b 报告里带内试算那一行也在（含进榜几个）",
      /带内试算/.test(b5) && /过姓氏连读谐音/.test(b5) && /进榜/.test(b5));
  }
  /* P178：口径页写的是「默认档真权重」＝相对比例 ×(1−方言默认−字形默认−五行默认)，
     所以要拿 weightsOf 的真权重来比，不能再拿 P[k]/PS（那是六项之间的相对份额）。 */
  const WDEF = APP.weightsOf(D.dialectW || 0, D.shapeW == null ? 0.20 : D.shapeW, false, D.elemW || 0);
  ok("P39 口径表「打分」数字 = 权重表", CAL.filter(r => /^打分 [0-9.]+$/.test(r.use)).every(r => {
    const v = Number(r.use.replace("打分 ", ""));
    return Object.keys(P).some(k => Math.abs(WDEF[k] - v) < 0.005);
  }), CAL.filter(r => /^打分 /.test(r.use)).map(r => r.key + "=" + r.use.replace("打分 ", "")).join(" "));

  // P40 系统规模：页面引用的「字库/分层/义类」必须等于字表实数
  const ST = D.stats || {};
  const CN = Object.keys(D.chars || {}).length;
  ok("P40 名池规模与字表一致", ST.pool === CN && (D.meta || {}).pool === CN, ST.pool + "/" + CN);
  const cnt = { S: 0, A: 0, B: 0 };
  for (const k in D.chars) { const l = D.chars[k].l; if (cnt[l] != null) cnt[l]++; }
  ok("P40 三层计数与字表一致", cnt.S === ST.S && cnt.A === ST.A && cnt.B === ST.B && cnt.S + cnt.A + cnt.B === CN,
    `S${cnt.S} A${cnt.A} B${cnt.B} vs ${ST.S}/${ST.A}/${ST.B}`);
  const semNo = new Set(Object.keys(D.chars).map(k => D.chars[k].y).filter(Boolean)).size;
  ok("P40 义类数与字表一致", ST.sem === semNo, ST.sem + "/" + semNo);
  const poolTxt = String(ST.pool).replace(/\B(?=(\d{3})+(?!\d))/g, ",");
  ok("P40 口径表引用现算规模", CAL.some(r => r.note.indexOf(poolTxt) >= 0) && CAL.some(r => r.lo.indexOf(poolTxt) >= 0), poolTxt);


  // P42 防幽灵字与 0 笔画：字表里每个字都必须有正笔画；批7 那 13 字必须在线
  const noStroke = Object.keys(D.chars).filter(k => !(D.chars[k].kx > 0 && D.chars[k].cn > 0));
  ok("P42 字表无 0 笔画字", noStroke.length === 0, noStroke.length + " 个" + (noStroke.slice(0, 8).join("") || ""));
  const cs = new Set(Object.keys(D.chars).map(k => D.chars[k].c || k));
  const ghost = "岚岫潇岑崧磊屿岐峤桐崟嶙暐".split("").filter(c => !cs.has(c));
  ok("P42 批7 13 字在前端", ghost.length === 0, ghost.join("") || "13/13");

  /* ---- P43 金标对账：界面上的数必须有「期望值」，不能只有自己跟自己比 ----
     金标由 Python 引擎算（work/p43/mkgolden.py），前端一个值都不抄；
     今天这种「姓氏一律 10 画」的单侧偏差，在这一块会直接红。 */
  const G = require("../p43/golden.json");
  let badC = [];
  for (const c in G.chars) {
    const d = D.chars.find(x => x.c === c);
    if (!d) { badC.push(c + ":缺"); continue; }
    if (d.kx !== G.chars[c][0] || d.cn !== G.chars[c][1]) badC.push(c + `:${d.kx}/${d.cn}≠${G.chars[c].join("/")}`);
  }
  ok("P43 逐字笔画 = 引擎（" + Object.keys(G.chars).length + " 字）", badC.length === 0,
    badC.length ? badC.slice(0, 6).join(" ") : "0 处不一致");

  let badS = [];
  for (const s in D.surnameChar || {}) {
    const g = G.surnames[s];
    if (!g) continue;                        // 金标里没有的姓（引擎无笔画）不参与
    const [kx, cn] = D.surnameChar[s];
    if (kx !== g[0] || cn !== g[1]) badS.push(s + `:${kx}/${cn}≠${g.join("/")}`);
  }
  ok("P43 逐姓笔画 = 引擎（" + Object.keys(G.surnames).length + " 姓）", badS.length === 0,
    badS.length ? badS.slice(0, 8).join(" ") : "0 处不一致");

  let badK = [];
  for (const c of G.cases) {
    const tag = c.chart + " " + c.name;
    for (const mode of ["kx", "cn"]) {
      const w = APP.wuge(c.surname, c.given, mode);
      const exp = mode === "kx" ? c.wuge_kx : c.wuge_cn;
      for (const k of ["天格", "人格", "地格", "外格", "总格"]) {
        if (w[k] !== exp[k]) badK.push(`${tag} ${mode} ${k} ${w[k]}≠${exp[k]}`);
      }
      const sc = APP.sancai(w);
      const eS = mode === "kx" ? c.sancai_kx : c.sancai_cn;
      const eSc = mode === "kx" ? c.sancai_score_kx : c.sancai_score_cn;
      if (sc.sancai !== eS) badK.push(`${tag} ${mode} 三才 ${sc.sancai}≠${eS}`);
      if (Math.abs(sc.score - eSc) > 1e-6) badK.push(`${tag} ${mode} 三才分 ${sc.score}≠${eSc}`);
      const a = APP.CH[c.given[0]], b = APP.CH[c.given[1]];
      const sh = APP.shapeOf(c.surname, a, b, mode, c.favored);
      const eSh = mode === "kx" ? c.shape_kx : c.shape_cn;
      const eRen = mode === "kx" ? c.ren_wx_kx : c.ren_wx_cn;
      if (Math.abs(sh.score - eSh) > 2e-3)   // 引擎 shape 先四舍五入到 3 位，容差留 0.002 badK.push(`${tag} ${mode} 字形 ${sh.score.toFixed(6)}≠${eSh}`);
      if (sh.renWx !== eRen) badK.push(`${tag} ${mode} 人格数理 ${sh.renWx}≠${eRen}`);
    }
  }
  ok("P43 定点金标（" + G.cases.length + " 例 × 双口径）", badK.length === 0,
    badK.length ? badK.slice(0, 6).join(" / ") : "五格/三才/数理/字形 全部一致");

  // P44：区间双端核对（同龄尺度 / 全龄尺度 / 同音尺度），金标由 work/p44/mkiv.py 现算
  let badI = [], maxRel = 0;
  for (const c of IV.cases) {
    const A2 = APP;
    const iv = A2.ivOf(c.surname, c.given[0], c.given[1], c.prov);
    const sv = A2.soundRiskIv(c.surname, c.given[0], c.given[1], c.prov);
    const tol = (js, py) => Math.max(0.02, 0.005 * Math.max(Math.abs(js), Math.abs(py), 1e-9));
    const chk = (js, py, tag) => {
      const rel = Math.abs(js - py) / Math.max(Math.abs(py), 1e-9);
      if (rel > maxRel) maxRel = rel;
      if (Math.abs(js - py) > tol(js, py)) badI.push(`${c.surname}${c.given}${c.prov || "全国"} ${tag} ${js}≠${py}`);
    };
    chk(iv.year[0], c.year[0], "同龄下限"); chk(iv.year[1], c.year[1], "同龄上限");
    chk(sv.lo, c.sound[0], "同音下限"); chk(sv.hi, c.sound[1], "同音上限");
    if ((iv.all == null) !== (c.all == null)) badI.push(`${c.surname}${c.given} 全龄尺度有无不一致`);
    else if (iv.all) { chk(iv.all[0], c.all[0], "全龄下限"); chk(iv.all[1], c.all[1], "全龄上限"); }
  }
  ok("P44 区间双端核对（" + IV.cases.length + " 例，最大相对偏差 " + (maxRel * 100).toFixed(3) + "%）",
    badI.length === 0, badI.length ? badI.slice(0, 6).join(" / ") : "同龄/全龄/同音 全部对上");

  // P45：综合分端到端——前端「口径分」(不含爆款降权) 必须与引擎分一致，且忌神门槛判定要一致
  const SG = JSON.parse(fs.readFileSync("work/p44/score_golden.json", "utf8"));
  let badT = [], badG = [];
  for (const c of SG.cases) {
    const tag = c.chart + " " + c.name;
    // P144：字形默认 5% 进分后，前端必须拿得到生肖（否则五格·梅花算不了、shape 分挂 0，与引擎差 0.027）
    const ctx2 = APP.mkCtx(c.surname, { favored: c.favored, weights: c.weights, bazi: c.bazi },
      { mode: "kx", dupW: (SG.meta && SG.meta.dup_w) || 0 });
    const r2 = APP.scoreOne(c.surname, APP.CH[c.given[0]], APP.CH[c.given[1]], ctx2);
    // P46：爆款降权已进引擎 score()，两边都含，直接比分（不再需要「口径分」这个中间量）
    if (Math.abs(r2.total - c.total) > 0.002) badT.push(`${tag} ${r2.total}≠${c.total}`);
    if (!!r2.gated !== !!c.gated) badG.push(`${tag} 门槛判定 ${r2.gated}≠${c.gated}`);
  }
  ok("P46 综合分 = 引擎（含爆款降权，" + SG.cases.length + " 例，容差 ±0.002）", badT.length === 0,
    badT.length ? badT.slice(0, 5).join(" / ") : "逐例总分一致（降权已同源）");
  ok("P45 忌神门槛判定 = 引擎（" + SG.cases.length + " 例）", badG.length === 0,
    badG.length ? badG.slice(0, 5).join(" / ") : "哪 10 例该挡、哪 8 例该过，两端一致");
  // P61：差一条——把总分拆开给你看，逐项相加能回到总分差；同分/单名不许编故事
  {
    let worst = 0;
    for (let i = 0; i < list.length - 1; i++) {
      const ca = REPORT.contribs(list[i], 0.05), cb = REPORT.contribs(list[i + 1], 0.05);
      const sa = ca.reduce((x, y) => x + y.c, 0), sb = cb.reduce((x, y) => x + y.c, 0);
      worst = Math.max(worst, Math.abs((sa - sb) - (list[i].total - list[i + 1].total)));
    }
    ok("P61 分项相加回到总分差（" + (list.length - 1) + " 对，最大偏差 " + worst.toFixed(4) + "）", worst < 0.003);
    const d61 = REPORT.diffLine(list, { dialect: 0.05 });
    /* P166：这一条原来直接拿真实榜的第 1、2 名验「赢在」，可扩池后前两名恰好同分
       （陈宇雯／陈宥洁都是 0.919），diffLine 走的是「同分只说并列」那条正确分支——
       断言于是拿「不该出现的东西」判它失败。现在改成两段验：
       ① 合成一对不同分的样例，必须给出差项；② 真实榜按它自己的情况判（同分说并列、
       差得够大说赢在哪、差得极小就说等于并列），三种都是设计内的行为。 */
    /* P174：原来拿「五行契合 1 vs 0.5」造差，可五行自本版起默认权重 0（不进分），
       这一对就变成「分项全同却差 0.05」的假样例。改成差在雅度（权重 0.2295 的实项）上，
       总分差与「雅度差 × 权重」对得上：0.5 × 0.2295 ≈ 0.115。 */
    const dPair = REPORT.diffLine([
      { name: "甲", total: 0.900, parts: { element: 1, coverage: 1, phonetic: 1, quality: 1, shape: 1, taste: 1, rarity: 1, colloc: 1, dialect: 1, neutral: 0, dupPen: 0 } },
      { name: "乙", total: 0.785, parts: { element: 1, coverage: 1, phonetic: 1, quality: 1, shape: 1, taste: 0.5, rarity: 1, colloc: 1, dialect: 1, neutral: 0, dupPen: 0 } }
    ], { dialect: 0.05, shapeW: 0.15, elementW: 0 });
    ok("P61 给出「赢在哪／输在哪」（不同分样例）",
      dPair.indexOf("第 1 vs 第 2") > 0 && dPair.indexOf("赢在") > 0 && !/NaN|undefined/.test(dPair),
      dPair.replace(/<[^>]+>/g, " ").replace(/\s+/g, " ").slice(0, 120));
    const gap = Math.abs(list[0].total - list[1].total);
    ok("P61 真实榜的措辞与两头差距对得上（" + gap.toFixed(3) + "）",
      gap < 1e-9 ? (d61.indexOf("同分") > 0 && d61.indexOf("赢在") < 0)
        : gap < 0.003 ? (d61.indexOf("实际等于并列") > 0 || d61.indexOf("赢在") > 0)
          : (d61.indexOf("赢在") > 0 || d61.indexOf("输在") > 0),
      d61.replace(/<[^>]+>/g, " ").replace(/\s+/g, " ").slice(0, 120));
    ok("P61 单名不硬凑（没有第 2 名就不输出）", REPORT.diffLine([list[0]], { dialect: 0.05 }) === "");
    const tie = [{ name: "甲", total: 0.9, parts: { element: 1, coverage: 1, phonetic: 1, quality: 1, shape: 1, taste: 1, rarity: 1, colloc: 1, dialect: 1, neutral: 0, dupPen: 0 } },
                 { name: "乙", total: 0.9, parts: { element: 1, coverage: 1, phonetic: 1, quality: 1, shape: 1, taste: 1, rarity: 1, colloc: 1, dialect: 1, neutral: 0, dupPen: 0 } }];
    const dt61 = REPORT.diffLine(tie, { dialect: 0.05 });
    ok("P61 同分只说「并列」，不编「赢在哪」", dt61.indexOf("同分") > 0 && dt61.indexOf("赢在") < 0);
    const tiny = [{ name: "甲", total: 0.9001, parts: { element: 1, coverage: 1, phonetic: 1, quality: 1, shape: 1, taste: 1, rarity: 1, colloc: 1, dialect: 1, neutral: 0, dupPen: 0 } },
                  { name: "乙", total: 0.8995, parts: { element: 1, coverage: 1, phonetic: 0.99, quality: 1, shape: 1, taste: 1, rarity: 1, colloc: 1, dialect: 1, neutral: 0, dupPen: 0 } }];
    ok("P61 差距极小就说「等于并列」", REPORT.diffLine(tiny, { dialect: 0.05 }).indexOf("实际等于并列") > 0);
  }
  // P62：报告顶部三句推荐语——先说推荐谁，再说为什么，最后一句是「差一条」；门道与免责都摆明
  {
    const prof62 = Object.assign({}, prof);
    const ctx62 = { surname: "陈", prof: prof62, birth: "2026-12-21 10:20 女", sex: "female", mode: "kx", tier: "s",
      dialect: 0.05, dual: true, list, dupW: 0.03, quota: { radQ: 4, semQ: 3 } };
    const b62 = REPORT.body(ctx62);
    ok("P62 报告顶部有推荐语（①②③）", b62.indexOf('class="rec"') > 0 && b62.indexOf("①") > 0 && b62.indexOf("②") > 0 && b62.indexOf("③") > 0);
    ok("P62 推荐的就是第 1 名", b62.indexOf(list[0].given) > 0 && b62.indexOf("按当前口径分最高") > 0);
    ok("P62 没有「人/年 人/年」重复单位", b62.indexOf("人/年 人/年") < 0);
    const rec1 = REPORT.recBlock([list[0]], ctx62);
    ok("P62 只有 1 名时说明没有第 2 名", rec1.indexOf("没有第 2 名可比") > 0);
    const fake = Object.assign({}, list[0], { belowGate: true, parts: Object.assign({}, list[0].parts, { elementRaw: 0.15 }) });
    const rec2 = REPORT.recBlock([fake, list[1]], ctx62);
    ok("P62 放宽门槛进来的名会自己承认", rec2.indexOf("放宽门槛") > 0 && rec2.indexOf("整名偏忌") > 0);
  }
  // P63：定稿卡上的「为什么是它」——只放不带分数名次的事实，别把报告的「差一条」抄进送人的卡
  {
    const ctx63 = { surname: "陈", prof, birth: "2026-12-21 10:20 女", sex: "female", mode: "kx", tier: "s",
      dialect: 0.05, dual: true, list, dupW: 0.03, quota: { radQ: 4, semQ: 3 } };
    const c63 = REPORT.card(ctx63, 0);
    ok("P63 卡上有「为什么是它」", c63.indexOf("为什么是它") > 0);
    ok("P63 卡上不出现「领先/赢在」这类排名话", c63.indexOf("领先") < 0 && c63.indexOf("赢在") < 0);
    ok("P63 卡上不出现总分小数", c63.indexOf(list[0].total.toFixed(3)) < 0);
    const heavy = Object.assign({}, list[0], { dupChar: 320 });
    ok("P63 同名偏多时卡上照实说「家长已知」", REPORT.cardWhy(heavy, ctx63).indexOf("偏多这一条家长已知") > 0);
    const c63b = REPORT.card(ctx63, 2);
    ok("P63 卡做第 3 名也一样成立（不冒充第 1）", c63b.indexOf("为什么是它") > 0);
  }
  // P65：版本号不许手写——数据集里那个「引擎版本」必须等于 naming/__init__.py 的 __version__
  {
    const vPy = (/__version__ = "([^"]+)"/.exec(fs.readFileSync("naming/__init__.py", "utf8")) || [])[1] || "";
    const mv = (D.meta && D.meta.engine) || "", mv2 = (D.meta && D.meta.ver) || "";
    ok("P65 数据集版本 = 引擎 __version__（" + vPy + "）", !!vPy && mv === vPy, "meta.engine=" + mv);
    ok("P65 meta.ver 带 v 前缀且同源", mv2 === "v" + vPy, "meta.ver=" + mv2);
    /* P145：站点根 index.html 从「说明页」换成了「生成器」——用户要的是打开就能填姓氏算，
       说明页挪到 about.html。断言随之改：根页查生成器特征，说明页查 about.html。 */
    const site = fs.readFileSync("naming-report-site/index.html", "utf8");
    const about = fs.readFileSync("naming-report-site/about.html", "utf8");
    ok("P65 说明页（about.html）写着同一个版本", about.indexOf(">" + vPy + "<") > 0, "查找 >" + vPy + "<");
    /* P152：内核改为按需加载后，首屏不再 document.write pyodide.js，
       所以判据从「引 Pyodide」改成「引速览模块 quick.js + 仍能起内核」。 */
    ok("P145/P152 站点根页就是生成器（有 #surname、有速览模块、有结果区、内核按需起）",
       site.indexOf('id="surname"') > 0 && site.indexOf("quick.js") > 0 &&
       site.indexOf('id="result"') > 0 && site.indexOf("window.__ensureKernel") > 0);
    ok("P145 生成器根页带着定向五行控件", site.indexOf("按位定向五行") > 0);
    ok("P145 说明页从根页让位，且明确写「生成器就在本站首页」",
       about.indexOf("生成器就在本站首页") > 0 && about.indexOf('href="./"') > 0);
    ok("P145 说明页不再自指「搬家到 /name/」（那曾是本站自己）",
       about.indexOf("这个站已经搬家了") < 0);
    const gen = fs.readFileSync("web/index.html", "utf8");
    ok("P65 生成页不再手写版本号", gen.indexOf("id=\"verno\"") > 0 && !/verno[^>]*>\s*v?1\.\d+\.\d+</.test(gen));
  }
  // P66：只读站只该有「一个说明页 + 一个只读页」，不留冻结在旧口径的孤儿 demo 页
  {
    const dir = "naming-report-site";
    const files = fs.readdirSync(dir).filter(f => f !== ".git").sort();
    const allow = ["README.md", "about.html", "app.js", "bazi_js.js", "caliber.html", "caliber_cases.html", "changelog.html", "cred.html", "data.js", "dial_syll.html", "index.html", "jieqi_table.js", "kernel.js", "lunar.js", "lunar_table.js", "nameeval.js", "num_audit.html", "pits.html", "py_src.json", "pyhost", "qr.js", "qr_tables.js", "quick.js", "read_shape.html", "report.js", "share.html", "tie.html", "wx_basis.html", "ya_names.js"];
    ok("P66 站点根目录只有白名单文件", JSON.stringify(files) === JSON.stringify(allow), files.join(","));
    ok("P66 孤儿目录 reports/ 已删除", !fs.existsSync(dir + "/reports"));
    // 站内引用的本地文件必须真实存在（别只证明「页面能开」，要证明「每个 script 都落得住」）
    const html = ["index.html", "about.html", "share.html", "caliber.html", "cred.html", "caliber_cases.html", "changelog.html", "num_audit.html"].map(f => fs.readFileSync(dir + "/" + f, "utf8")).join("\n");
    /* P131：页面改成「document.write 拼 script 标签」后，HTML 里会出现
       src="' + B + f + '" 这种片段，会被当成一个叫 ' 的文件。含引号/加号/尖括号的一律跳过。 */
    const refs = [...html.matchAll(/(?:src|href)="([^"#:?]+)"/g)].map(m => m[1])
      .filter(r => !/['"+<>$ ]/.test(r));
    const missing = [...new Set(refs)].filter(r => !fs.existsSync(dir + "/" + r));
    ok("P66 站内每个本地引用都真实存在", missing.length === 0, "缺：" + missing.join(","));
    const rd = fs.readFileSync(dir + "/README.md", "utf8");
    ok("P66 README 说明 reports/ 已删除、且不再把它当现存文件",
       rd.indexOf("已删除") > 0 && rd.indexOf("离线单文件报告示例") < 0);
  }
  // P67：口径页必须是从 naming/caliber.py 生成的，且说明页真能走到它
  {
    const dir = "naming-report-site";
    const cal = fs.readFileSync(dir + "/caliber.html", "utf8");
    const vPy = (/__version__ = "([^"]+)"/.exec(fs.readFileSync("naming/__init__.py", "utf8")) || [])[1] || "";
    ok("P67 口径页写着当前引擎版本", cal.indexOf("引擎 <b>" + vPy + "</b>") > 0, "找 引擎 <b>" + vPy + "</b>");
    // 17 行口径，每行的 key 都要在页面上（页面上 key 出现在项目名下面的一行小字里）
    const keys = ["bazi","element","coverage","taste","phonetic","quality","shape","rarity",
                  "colloc","dialect","dup_char","dup_all","dup_sound","sage","dup_pen","wuge","clash"];
    const missKey = keys.filter(k => cal.indexOf(">" + k + "<") < 0);
    ok("P67 口径页 18 行齐全", missKey.length === 0, "缺：" + missKey.join(","));
    ok("P67 口径页不依赖 JS（纯表格，可打印）", cal.indexOf("<script") < 0);
    const landing = fs.readFileSync(dir + "/about.html", "utf8");   // P145：说明页已挪到 about.html
    ok("P67 说明页有去口径页的入口", landing.indexOf('href="caliber.html"') > 0);
    ok("P67 口径页写着「只说明/不进分」的项权重为 0", cal.indexOf("权重恒 0") > 0 || cal.indexOf("权重 0") > 0);
  }
  // P67：报告里要指得到公网口径页，且那个地址真的在站点上
  {
    ok("P67 报告含口径页链接", full.indexOf("naming-report/caliber.html") > 0);
    ok("P67 报告里口径页链接不裸露 https://", full.indexOf(">george351419-sys.github.io/naming-report/caliber.html<") > 0);
    ok("P67 口径页在站点里", fs.existsSync("naming-report-site/caliber.html"));
  }
  // P68：反例集是「说自己在什么情况下不可靠」的那一页，六条必须齐、必须互链
  {
    const dir = "naming-report-site";
    const cs = fs.readFileSync(dir + "/caliber_cases.html", "utf8");
    const titles = ["老名字会被", "同音区间有多宽", "五格数整组变成另一套",
                    "粤语这一项只扣分", "不是「略好」，是并列", "买不到更好的名字"];
    const miss = titles.filter(t => cs.indexOf(t) < 0);
    ok("P68 反例集六条齐全", miss.length === 0, "缺：" + miss.join(","));
    ok("P68 反例集不依赖 JS", cs.indexOf("<script") < 0);
    ok("P68 反例集写明「模型的分辨率边界」而非 bug", cs.indexOf("分辨率边界") > 0);
    ok("P68 反例集有回口径页的链接", cs.indexOf('href="caliber.html"') > 0);
    const cal = fs.readFileSync(dir + "/caliber.html", "utf8");
    ok("P68 口径页链到反例集", cal.indexOf('href="caliber_cases.html"') > 0);
  ok("P79 口径页链到字段可信度卡", cal.indexOf('href="cred.html"') > 0);
  const cred = fs.readFileSync(dir + "/cred.html", "utf8");
  ok("P79 可信度卡在站里且分三节", cred.indexOf("一、核过的字段") > 0 && cred.indexOf("三、总判决") > 0);
  const cl = fs.readFileSync(dir + "/changelog.html", "utf8");
  ok("P82 版本对照页在站里、条目数与 status.csv 一致", cl.count === undefined ? (cl.match(/class="cl-item"/g) || []).length === fs.readFileSync("work/p82/status.csv", "utf8").trim().split("\n").length - 1 : false);
  ok("P82 三种状态都有、且带搜索框", /成立/.test(cl) && /已被覆盖/.test(cl) && /仅历史/.test(cl) && cl.indexOf('id="q"') > 0);
  ok("P82 说明页链到版本对照", fs.readFileSync(dir + "/index.html", "utf8").indexOf('href="changelog.html"') > 0);
  // ---- P90 数字户口本 ----
  const na = fs.readFileSync(dir + "/num_audit.html", "utf8");
  ok("P90 数字户口本在站里", na.indexOf("数字户口本") > 0 && na.indexOf("裸数队列") > 0);
  ok("P90 户口本写着引擎版本", na.indexOf("引擎 " + process.env.SMOKE_VER || "") >= 0 || /引擎 \d+\.\d+\.\d+/.test(na));
  ok("P90 说明页链到户口本", fs.readFileSync(dir + "/about.html", "utf8").indexOf('href="num_audit.html"') > 0);
  const pj = JSON.parse(fs.readFileSync("work/p83/pages.json", "utf8"));
  ok("P83 打印留档里一页纸/定稿卡全是 1 页", pj.rows.every(r => !r.must || r.pages === r.must) && pj.cards >= 12 && pj.families >= 11 && pj.famTicked >= 11);
  ok("P83 打印留档的版本与页面版本一致", pj.engine === (fs.readFileSync(dir + "/share.html", "utf8").match(/report\.js\?v=([0-9.]+)/) || [])[1]);
  const rj = fs.readFileSync("web/report.js", "utf8");
  ok("P83 两处打印态压缩规则都在", /\.wrong \.ws\{column-count:2/.test(rj) && /\.chbox\{padding:6mm\}/.test(rj));
  const p4 = JSON.parse(fs.readFileSync("work/p84/pages_plates.json", "utf8"));
  ok("P84 32 个盘 128 份全是 1 页", p4.rows.length >= 120 && p4.rows.every(r => r.pages === 1) && p4.surnameCount >= 16);
  ok("P84 多盘留档版本与页面一致", p4.engine === (fs.readFileSync(dir + "/share.html", "utf8").match(/report\.js\?v=([0-9.]+)/) || [])[1]);
    const landing = fs.readFileSync(dir + "/about.html", "utf8");   // P145：说明页已挪到 about.html
    ok("P68 说明页有反例集入口", landing.indexOf('href="caliber_cases.html"') > 0);
  }
  // P69：可信度标尺——三条必须都吃这一次的 ctx，不许写成文档里的一句空话
  {
    const c0 = ctx;
    const h = REPORT.credBlock(c0.list, c0);
    ok("P69 build 里有可信度标尺", full.indexOf("这份报告能信到什么程度") > 0);
    ok("P69 标尺在推荐语之后", full.indexOf("推 荐 · 按这一版口径") < full.indexOf("这份报告能信到什么程度"));
    ok("P69 置信档写的就是 prof.confidence", h.indexOf(c0.prof.confidence.toFixed(2)) > 0, "conf=" + c0.prof.confidence);
    ok("P69 三条都在", /喜用置信/.test(h) && /补位|无补位/.test(h) && /前[三两]名差/.test(h));

    // 误报回归：用户自己选「全库 S/A/B」时，非 S 层字不算补位
    const allTier = Object.assign({}, c0, { tier: "all" });
    ok("P69 选全库时不把非 S 字算补位", REPORT.credBlock(allTier.list, allTier).indexOf("个字非 S 层") < 0);

    // 三黄 → 当参考；只黄一项 → 可以用但别挑名次
    const bad = Object.assign({}, c0, {
      prof: Object.assign({}, c0.prof, { confidence: 0.41 }),
      list: c0.list.map((x, i) => Object.assign({}, x, { total: 0.9 - i * 0.0005, belowGate: i === 0 }))
    });
    const hb = REPORT.credBlock(bad.list, bad);
    ok("P69 三黄说「当参考」", hb.indexOf("当参考") > 0);
    ok("P69 低置信标红", hb.indexOf("chip bad") > 0);

    const good = Object.assign({}, c0, {
      // 全绿必须同时满足「仲裁已闭合」与「置信 ≥0.8」——只改数字不改状态是骗自己
      prof: Object.assign({}, c0.prof, { confidence: 0.86, status: "committed" }),
      list: c0.list.map((x, i) => Object.assign({}, x, { total: 0.95 - i * 0.01, belowGate: false }))
    });
    const hg = REPORT.credBlock(good.list, good);
    ok("P69 全绿说「可以用」且不出现「别挑名次」", hg.indexOf("可以用") > 0 && hg.indexOf("别挑名次") < 0);

    // 回退保护：置信高但仲裁未闭合，不许标绿（第一版踩过：0.85 + heuristic 被判成绿）
    const highOpen = Object.assign({}, c0, {
      prof: Object.assign({}, c0.prof, { confidence: 0.85, status: "heuristic" })
    });
    const hh = REPORT.credBlock(highOpen.list, highOpen);
    ok("P69 置信高但未闭合不许标绿", hh.indexOf("仲裁未闭合") > 0 && hh.indexOf("chip ok\">喜用置信") < 0);
    // 结论句里也要说清是哪一条黄了——第一版芯片改了、结论句没改，读者只看到「别挑名次」看不到原因
    ok("P69 结论句点明「喜用仲裁未闭合」", hh.indexOf("喜用仲裁未闭合；") > 0);

    // ---- P70 来源标记 ----
    const h70 = REPORT.build(c0);   // 全文档（含 CSS），不是 credBlock 那一段
    const n70 = re => (h70.match(re) || []).length;
    ok("P70 四种来源标记都出现了", n70(/s-core/g) > 0 && n70(/s-stat/g) > 0 && n70(/s-est/g) > 0 && n70(/s-cal/g) > 0,
      "core " + n70(/s-core/g) + " / stat " + n70(/s-stat/g) + " / est " + n70(/s-est/g) + " / calc " + n70(/s-cal/g));
    ok("P70 每个标记都带 title 说明", n70(/<sup class="src s-\w+" title="/g) === n70(/class="src s-/g));
    ok("P70 有「每个数字是谁说的」表", h70.indexOf("每个数字是谁说的") > 0 && h70.indexOf("srctab") > 0);
    ok("P70 表里四类都有软处说明", h70.indexOf("bazi_core 精算") > 0 && h70.indexOf("换权重就变") > 0 && h70.indexOf("±2—3 倍") > 0);
    ok("P70 候选表头挂了 est／calc", h70.indexOf("同名/年（区间）<sup") > 0 && h70.indexOf("分<sup") > 0);
    ok("P70 口径说明第 10 条在第 9 条之后", h70.indexOf("10. 每个数字都标了是谁说的") > h70.indexOf("9. 常用度"));
    ok("P70 打印时标记不隐藏", h70.indexOf(".src{display:none}") < 0);

    // 缓存键：share.html 的脚本必须带当前版本号，否则浏览器永远拿旧 JS（P70 踩过；P183 补上 ya_names.js）
    const sh = fs.readFileSync("naming-report-site/share.html", "utf8");
    const ver = JSON.parse(fs.readFileSync("web/data.js", "utf8").replace(/^[^=]*=\s*/, "").replace(/;\s*$/, "")).meta.engine;
    ok("站点脚本带版本缓存键", sh.indexOf("report.js?v=" + ver) > 0 && sh.indexOf("data.js?v=" + ver) > 0, "v=" + ver);

    // ---- P71 一页纸家人版 ----
    /* P80：字段可信度必须跟着产物走，不能只留在站点上 */
  const cred = REPORT.credCard();
  ok("P80 报告里有字段可信度一节、且不与 P69 标尺撞标题", cred.indexOf("字段可信度：哪些能当真") > 0 && body.indexOf("字段可信度：哪些能当真") > 0 && (body.match(/这份报告能信到什么程度/g) || []).length === 1);
  ok("P80 可信段落带现算数字、无 NaN/undefined", /双值声母 98 字全查、真不一致 0/.test(cred) && !/NaN|undefined/.test(cred));
  ok("P80 可信段落写明「没查的」与「没有外部标准」", cred.indexOf("没查的：") > 0 && cred.indexOf("没有外部标准的：") > 0);
  /* P138：影响上限随权重一起变了（0.0079 → 0.0127），所以不再写死数值：
     判据变成「页面上的四位小数就是 data.js 里那个数」。 */
  ok("P80 影响上限来自 data.js 而非手写", (() => {
    const v = DATA.meta.cover.cred.impact;
    return v > 0 && cred.indexOf(Number(v).toFixed(4)) > 0;
  })());
  ok("P80 这一节在口径/来源之后、页脚之前", body.indexOf("字段可信度：哪些能当真") > body.lastIndexOf("口径总表") && body.indexOf("字段可信度：哪些能当真") < body.indexOf("由「起名助手"));

  const fam = REPORT.family(c0, [0, 1]);
  ok("P80 一页纸尾部也有可信度四行", fam.indexOf("核过的：") > 0 && fam.indexOf("没有外部标准的：") > 0);
  /* P80 顺手修的旧链接：P65 把站点根换成说明页后，旧 root#r=… 分享链接全落到说明页 */
  const landing = fs.readFileSync("web/_landing.html", "utf8");
  ok("P80 说明页会把 root#r=… 转到 share.html", /location\.replace\("share\.html" \+ location\.hash\)/.test(landing));
  ok("P80 说明页有可信度卡入口", landing.indexOf('href="cred.html"') > 0);

  /* P81：口径快照随链接走——快照优先、老链接回落、体积可接受、真能过一轮编解码 */
  const pk = REPORT.pack(ctx);
  ok("P81 pack 带口径快照（12 个数）", Array.isArray(pk.c) && pk.c.length === 12, JSON.stringify(pk.c));
  const back = REPORT.unpack(pk);
  ok("P81 快照解回后可读", back.cred && back.cred.cantN === 1310 && back.cred.chk.ok === 30 && back.cred.cred.dualN === 98);
  const oldLink = REPORT.unpack(Object.assign({}, pk, { c: null }));
  ok("P81 老链接没快照时回落当前 data.js、不报错", oldLink.cred === null && REPORT.credLines(oldLink)[0].indexOf("1,324") > 0);
  const fake = REPORT.unpack(Object.assign({}, pk, { c: [900, 880, 1223, 20, 19, 12, 10, 2, 88, 1, 9917, "v1.20.0"] }));
  ok("P81 快照优先：旧链接不会被新版本改写", REPORT.credLines(fake)[0].indexOf("900／1,223 字（88%）") > 0);
  ok("P81 快照说明写明生成时版本", REPORT.credCard(fake).indexOf("v1.20.0") > 0 && REPORT.credCard(fake).indexOf("不是打开时现算的") > 0);
  const url = await REPORT.link(ctx);
  const rt = await REPORT.decode(url.slice(url.indexOf("#")));
  ok("P81 分享链接里真带着快照（解码仍在）", rt.cred && rt.cred.cred.dualBad === 0 && rt.cred.v.length > 0);
  ok("P81 快照体积可控（≤200 字符）", JSON.stringify(pk.c).length <= 200, JSON.stringify(pk.c).length + " 字符");
    ok("P71 一页纸能生成", !!fam && fam.length > 3000, (fam.length / 1024).toFixed(1) + " KB");
    ok("P71 无分数无排名", fam.indexOf("推荐") < 0 && fam.indexOf("综合分") < 0 && fam.indexOf("排名：") < 0);
    ok("P71 三组对照齐", fam.indexOf("<b>写法</b>") > 0 && fam.indexOf("<b>读法</b>") > 0 && fam.indexOf("<b>本义</b>") > 0);
    ok("P71 每个名字一句代价", (fam.match(/要接受的一点/g) || []).length === 2, (fam.match(/要接受的一点/g) || []).length + " 句");
    ok("P71 三条勾选框", (fam.match(/type="checkbox" data-k="/g) || []).length === 3);
    ok("P71 勾选后由脚本拼话而不是打分", fam.indexOf("box" ) > 0);
    // 只出 1 名时不该硬撑两栏
    ok("P71 只给 1 名时返回空", REPORT.family(Object.assign({}, c0, { list: [c0.list[0]] }), [0, 1]) === "");

    // ---- P72 一页纸的反向区 ----
    ok("P72 有「会错在哪」区", fam.indexOf("如果这几条判断错了") > 0);
    ok("P72 三条都写了", (fam.match(/<p>/g) || []).length >= 3 && fam.indexOf("真太阳时") > 0 &&
      (fam.indexOf("非 S 层字数") > 0 || fam.indexOf("没有区分度") > 0) && fam.indexOf("粤语") > 0);
    // 时间离时辰交界 10 分钟 → 必须报风险；居中 60 分钟 → 必须说不受影响
    const near = REPORT.family(Object.assign({}, c0, { birth: "2026-05-20 08:50" }), [0, 1]);
    const mid  = REPORT.family(Object.assign({}, c0, { birth: "2026-05-20 08:00" }), [0, 1]);
    ok("P72 靠近时辰交界时报警", near.indexOf("结论可能翻") > 0 && near.indexOf("巳时") > 0);
    ok("P72 时辰中间时说不受影响", mid.indexOf("结论基本不变") > 0 && mid.indexOf("结论可能翻") < 0);
    // 有粤语撞音时，方言必须被抬到最前
    const hitCtx = Object.assign({}, c0, { list: [Object.assign({}, c0.list[0], { cantHit: ["輸"] }), c0.list[1]] });
    const hit = REPORT.family(hitCtx, [0, 1]);
    ok("P72 有撞音时方言优先", hit.indexOf("直接出局") > 0);

    // ---- P73 方言覆盖 ----
    const cv = REPORT.coverTxt();
    ok("P73 覆盖句带数", cv.indexOf("1,310／1,324") > 0 && cv.indexOf("98.9%") > 0, cv.slice(0, 34));
    ok("P73 覆盖句点名没查的方言", cv.indexOf("闽南语") > 0 && cv.indexOf("0%") > 0);
    ok("P73 报告口径第 3 条引用覆盖", REPORT.build(c0).indexOf("语料来自 Unihan") > 0);
    ok("P73 一页纸声明只覆盖粤语", fam.indexOf("方言这一条只对粤语成立") > 0);

    // 只有 1 名 / 2 名的措辞
    ok("P69 只出 1 名时说明排不出前三", REPORT.credBlock([c0.list[0]], c0).indexOf("排不出前三") > 0);
    ok("P69 只出 2 名时说「前两名」", REPORT.credBlock(c0.list.slice(0, 2), c0).indexOf("前两名") > 0);

    // ---- P88：q 从常数变滑杆 ----
    const qDef = APP.getSingleQ();
    ok("P88 默认 q 仍是 0.06", Math.abs(qDef - 0.06) < 1e-9, String(qDef));
    ok("P88 上界钳在 0.11", Math.abs(APP.setSingleQ(0.5) - 0.11) < 1e-9, String(APP.getSingleQ()));
    ok("P88 下界钳在 0.03", Math.abs(APP.setSingleQ(-1) - 0.03) < 1e-9, String(APP.getSingleQ()));
    ok("P88 非数字不炸", Math.abs(APP.setSingleQ("abc") - 0.03) < 1e-9, String(APP.getSingleQ()));
    APP.setSingleQ(0.11);
    const ivHi = APP.singleIv("陈", "沐", "");
    APP.setSingleQ(0.06);
    const ivDef = APP.singleIv("陈", "沐", "");
    APP.setSingleQ(0.03);
    const ivLo = APP.singleIv("陈", "沐", "");
    ok("P88 q 对同名等比", Math.abs(ivHi.per / ivDef.per - 0.11 / 0.06) < 1e-9 && Math.abs(ivLo.per / ivDef.per - 0.5) < 1e-9,
       (ivHi.per / ivDef.per).toFixed(4) + " / " + (ivLo.per / ivDef.per).toFixed(4));
    ok("P88 区间两端与 q 同号缩放", Math.abs(ivHi.year[1] / ivDef.year[1] - 0.11 / 0.06) < 1e-9);
    // 报告文案要看的是「单字名那一栏」，所以得真造一份单字名 ctx——两字名走不到那段
    // iv 是在 generate 时按当时的 q 算好塞进 s.iv 的，所以要「先拨 q 再生成」两份
    const _mk = q => { APP.setSingleQ(q); return APP.generate("陈", c0.prof, { sex: "male", top: 8, tier: "s", radQ: 4, semQ: 3, dupW: 0.03, dual: true, len: 1 }); };
    const oneHi = _mk(0.11), oneDf = _mk(0.06);
    ok("P88 单字名夹具出得来", oneHi.length >= 2 && oneDf.length >= 2, oneHi.length + " 名");
    ok("P88 q 不同 → 同名人数真变了", oneHi[0].dup > oneDf[0].dup * 1.5, oneDf[0].dup.toFixed(1) + " → " + oneHi[0].dup.toFixed(1));
    const ctxHi = Object.assign({}, c0, { singleQ: 0.11, list: oneHi });
    const repHi = REPORT.build(ctxHi);
    const ctxDf = Object.assign({}, c0, { singleQ: 0.06, list: oneDf });
    const repDf = REPORT.build(ctxDf);
    ok("P88 调过 q 的报告会说「你把 q 调到了」", repHi.indexOf("你把 q 调到了") > 0 && repDf.indexOf("你把 q 调到了") < 0);
    ok("P88 报告写明滑杆边界", repDf.indexOf("只能在 0.03—0.11 之间动") > 0);
    // 打包/解包：q 必须跟着链接走，否则分享页按默认重算会串
    const pkq = REPORT.pack(ctxHi);
    const ub = REPORT.unpack(pkq);
    ok("P88 分享码带 q", Math.abs(ub.singleQ - 0.11) < 1e-9, String(ub.singleQ));
    APP.setSingleQ(0.06);

    // ---- P89：出处贴在手边（滑杆旁那句随位置变，数字不许硬写） ----
    const nHi = APP.qNoteText(APP.Q_HI), nLo = APP.qNoteText(APP.Q_LO), nDf = APP.qNoteText(APP.Q_DEFAULT), nMid = APP.qNoteText(0.08);
    ok("P89 上界那句说出了处", nHi.indexOf("有出处") > 0 && nHi.indexOf("2021") > 0 && nHi.indexOf("再往右") > 0);
    ok("P89 下界那句说没出处", nLo.indexOf("没有出处") > 0 && nLo.indexOf("纯猜") > 0);
    ok("P89 默认那句承认是常识值", nDf.indexOf("不是算出来的") > 0 && nDf.indexOf("1.00 倍") > 0);
    ok("P89 中间那句给倍数", nMid.indexOf("1.33 倍") > 0 && nMid.indexOf("有出处") > 0);
    ok("P89 数字跟着常数走", nHi.indexOf(APP.Q_HI.toFixed(2)) > 0 && nLo.indexOf(APP.Q_LO.toFixed(2)) > 0);
    ok("P89 表单里挂了这条提示", fs.readFileSync("web/index.html", "utf8").indexOf('id="qnote"') > 0);

    // ---- P91：撤掉方言「建议区间」，换成实测口径（防文案复辟） ----
    const idx = fs.readFileSync("web/index.html", "utf8");
    // 页脚第 83 条在叙述「撤掉了什么」，所以历史原话允许留着；这里盯的是表单旁那句
    ok("P91 方言「建议区间」已撤掉", idx.indexOf("粤/港/澳 0.10—0.15") < 0);
    ok("P91 方言滑杆上界与常量同源", fs.readFileSync("web/app.js", "utf8").indexOf("W_MAX_DIALECT = 0.20") > 0
      && APP.W_MAX_DIALECT === 0.2 && idx.indexOf('id="dialect" type="range" min="0" max="20"') > 0);
    // P92 起这句话由 JS 现算，所以断言从「静态文案」移到「函数输出」
    // P97 改口径：只判完全同音后，32 盘 753 候选里 0 个撞音，所以这句话改说「没人可掉」
    // P137：姓氏音节纳入方言扫描后，留档从「32 盘 753 候选、0 撞音」变成「754 候选、2 撞音」——
    // 0 撞音本来就是漏算姓才得到的假象（姓「舒」名带「瑞/书」这类撞音以前看不到）。
    ok("P97 界面写出了扣分公式与实测", (() => {
      const c = (DATA.dialSens || {}).candAll || 0, h = (DATA.dialSens || {}).candWithHit || 0;
      const t = APP.dialNoteText(0.05);
      return t.indexOf(c + " 个候选") > 0 && t.indexOf("只有 " + h + " 个撞音") > 0 && t.indexOf("2.5 分") > 0;
    })());
    ok("P91 灵敏度实测有留档且带 --check", fs.existsSync("naming/data/dial_sens.json")
      && JSON.parse(fs.readFileSync("naming/data/dial_sens.json", "utf8")).plates === 32);

    // ---- P92：方言滑杆改成「后果刻度」（显示掉几名，不显示裸数） ----
    const de = APP.dialEff(0.05), de0 = APP.dialEff(0), deHi = APP.dialEff(0.20);
    /* P138：候选数与下沉名次随权重一起变了（754 → 801 等），所以断言「界面与留档同源」，不再写死数值。 */
    ok("P97 实测留档与界面同源", (() => {
      const ds = DATA.dialSens || {};
      const a = (ds.agg || {})["0.05"] || {};
      return de.dropAvg === a.dropAvg && de.dropMax === a.dropMax
        && APP.DSENS.candAll === ds.candAll && APP.DSENS.candWithHit === ds.candWithHit;
    })());
    /* P138：权重改动后实测值变了（0.20 档 6.5 → 4.5），所以判据改成「等于 data.js 落盘的那两个数」。 */
    const _ds2 = (DATA.dialSens && DATA.dialSens.agg) || {};
    ok("P92 两端不过界", de0.dropAvg === 0 && isFinite(deHi.dropAvg)
      && deHi.dropAvg === ((_ds2["0.20"] || {}).dropAvg || 0));
    // 旧断言要求 0.08 插值后 dropAvg 仍是 0（那时全库 0 撞音）。P137 后 0.05 档就有 3 名下沉，
    // 插值本身仍必须有限、越界仍必须钳到两端。
    ok("P92 插值与越界钳位不炸", isFinite(APP.dialEff(0.08).dropAvg) && APP.dialEff(0.08).dropAvg > 0
      && APP.dialEff(-1).dropAvg === 0
      && APP.dialEff(9).dropAvg === ((_ds2["0.20"] || {}).dropAvg || 0));
    ok("P92 拖到 0 说「关」", APP.dialNoteText(0).indexOf("0＝关") > 0);
    // 原断言是「0 撞音时不许出现『平均掉 0.0 名』」。P137 把姓氏音节并入扫描后真有 2 个撞音，
    // 要求反过来：必须给出真实下沉名次（3.0 名 / 最深 5 名），并把「只有 2 个」说清。
    /* P138：数字不写死——从 data.js 现读，断言「界面说出来的就是留档里那个数」。 */
    ok("P97 有撞音时给真实名次、不拿 0.0 糊人", (() => {
      const a05 = (_ds2["0.05"] || {});
      const t = APP.dialNoteText(0.05);
      return a05.dropAvg > 0 && t.indexOf("平均掉 <b>" + Number(a05.dropAvg).toFixed(1) + " 名") > 0
        && t.indexOf("最深 " + a05.dropMax + " 名") > 0
        && APP.dialNoteText(0.20).indexOf("10.0 分") > 0;
    })());
    // P97：异调近音整档撤掉——seoi1(衰)在忌讳表里，seoi6(瑞)必须不判
    ok("P97 异调不再判近音", APP.dialectHit({ _cs: "syu1" }) !== null
      && APP.dialectHit({ _cs: "syu1" }).pen === 0.5
      && APP.dialectHit({ _cs: "seoi6" }) === null
      && APP.dialectHit({ _cs: "cau1" }) === null);
    ok("P97 触达表页存在且写死 11 条", fs.existsSync("web/dial_syll.html")
      && fs.readFileSync("web/dial_syll.html", "utf8").indexOf("永不触发") > 0);
    ok("P92 表单挂了这块显示区并带初始化", fs.readFileSync("web/index.html", "utf8").indexOf('id="dnote"') > 0
      && fs.readFileSync("web/index.html", "utf8").indexOf('$("dialect").oninput();') > 0);

    // ---- P103：名次改成并列制（分差 < 0.003 共享名次） ----
    {
      const mk = ts => ts.map((t, i) => ({ total: t, name: "N" + i, given: "甲乙" }));
      const ti = APP.tieIndex(mk([0.957, 0.955, 0.955, 0.951, 0.944, 0.943]));
      ok("P103 同档共享名次", ti[0].rank === 1 && ti[1].rank === 1 && ti[2].rank === 1 && ti[3].rank === 4, ti.map(o => o.rank).join(","));
      ok("P103 并列人数正确", ti[0].tieN === 3 && ti[3].tieN === 1 && ti[4].tieN === 2);
      ok("P103 用档首做锚不链式漂移", APP.tieIndex(mk([1.000, 0.9975, 0.995])).map(o => o.rank).join(",") === "1,1,3");
      ok("P103 分差 >= 0.003 立刻开新档", APP.tieIndex(mk([1.000, 0.9969])).map(o => o.rank).join(",") === "1,2");
      const note = APP.tieNote(mk([0.9, 0.9, 0.8]), APP.tieIndex(mk([0.9, 0.9, 0.8])));
      ok("P103 表下说明给出档数与被并列数", note.indexOf("3 个名字") >= 0 && note.indexOf("并列档") >= 0 && note.indexOf("并列的名字之间没有先后") >= 0, note.slice(0, 40));
      ok("P103 无并列时说清没有并列", APP.tieNote(mk([0.9, 0.8]), APP.tieIndex(mk([0.9, 0.8]))).indexOf("没有并列") > 0);
      ok("P103 生成页与报告都用了并列名次", fs.readFileSync("web/index.html", "utf8").indexOf("APP.tieIndex(list)") > 0
        && fs.readFileSync("web/report.js", "utf8").indexOf("APP.tieIndex(list)") > 0);
      ok("P103 定稿卡写明「不是排名证书」", fs.readFileSync("web/report.js", "utf8").indexOf("不是排名证书") > 0);
      ok("P103 容忍带与口径误差带同一个数", APP.TIE_BAND === 0.003);
    }

    // ---- P104：并列档里怎么挑（档内比较器，不排序不加总） ----
    {
      const prof = JSON.parse(fs.readFileSync("work/p100/prof_edge.json", "utf8"));
      const list = APP.generate("李", prof, { sex: "female", top: 12, tier: "s", radQ: 4, semQ: 3, dupW: 0.03, nat: 1, dual: true });
      const ti = APP.tieIndex(list);
      const k0 = ti.findIndex(t => t.tieN > 1);
      ok("P104 同一档才比：单名档返回空", (() => {
        const solo = ti.findIndex(t => t.tieN === 1);
        return solo >= 0 ? APP.tieCompare(list, solo, {}) === "" : true;
      })());
      const H = APP.tieCompare(list, k0, { surname: "李" });
      const n = ti[k0].tieN;
      ok("P104 列数 = 档内人数（表头一人一列）", (H.match(/<th style="background:#fafbfc"><b/g) || []).length === n, "n=" + n);
      ok("P104 档内那几个名字都在表里", list.filter((_, i) => ti[i].rank === ti[k0].rank).every(s => H.indexOf(s.name) > 0));
      ok("P104 明说总分这一行无意义", H.indexOf("无意义") > 0 && H.indexOf("总分故意不算") > 0);
      ok("P104 不参与打分的行都标出来了", (H.match(/不参与打分/g) || []).length >= 4, "次=" + (H.match(/不参与打分/g) || []).length);
      ok("P104 传 cnCtx 才有「换简体口径」行，不传就没有", H.indexOf("换简体口径") < 0
        && APP.tieCompare(list, k0, { surname: "李", cnCtx: APP.mkCtx("李", { favored: prof.favored, weights: prof.weights }, { mode: "cn", dialect: 0.05, dupW: 0.03 }) }).indexOf("换简体口径") > 0);
      const H2 = APP.tieCompare(list, k0, { surname: "李", cnCtx: APP.mkCtx("李", { favored: prof.favored, weights: prof.weights }, { mode: "cn", dialect: 0.05, dupW: 0.03 }) });
      ok("P104 全档同值标「N 个一样」且尾注数一致", (() => {
        const m = H2.match(/上面 <b>(\d+)<\/b> 行里，\s*<b>(\d+)<\/b> 行全档同值/);
        if (!m) return false;
        const markN = (H2.match(/（\d+ 个一样）/g) || []).length;
        return +m[2] === markN && +m[2] <= +m[1] && +m[2] >= 1;   // same 行数 == 「N 个一样」标记数
      })(), (H2.match(/上面 <b>\d+<\/b> 行里/g) || [""])[0]);
      ok("P104 比较器不排序、不给推荐、不加总", H.indexOf("推荐") < 0 && H.indexOf("综合") < 0 && H.indexOf("建议选") < 0);
      ok("P104 不改 list（长度/顺序/分数都不动）", (() => {
        const before = list.map(s => s.name + ":" + s.total.toFixed(3)).join(",");
        APP.tieCompare(list, k0, { surname: "李" });
        return list.map(s => s.name + ":" + s.total.toFixed(3)).join(",") === before;
      })());
      ok("P104 同名区间在档内用两位小数（别处取一位会糊掉宽窄）", H.indexOf("<0.1—") < 0 && /\d\.\d\d—\d\.\d\d/.test(H));
      ok("P104 生成页挂了按钮与容器", (() => {
        const I = fs.readFileSync("web/index.html", "utf8");
        return I.indexOf("button.tiebtn") > 0 && I.indexOf('id="tieBox"') > 0 && I.indexOf("APP.tieCompare") > 0;
      })());
      ok("P104 报告只指路不增表", fs.readFileSync("web/report.js", "utf8").indexOf("并列N·比一比") > 0);
    }

    // ---- P105：比较卡（A5 一张，能发微信） ----
    {
      const prof = JSON.parse(fs.readFileSync("work/p100/prof_edge.json", "utf8"));
      const list = APP.generate("李", prof, { sex: "female", top: 12, tier: "s", radQ: 4, semQ: 3, dupW: 0.03, nat: 1, dual: true });
      const ctx = { prof, list, surname: "李", birth: "2026年12月21日 10:50", dialect: 0.05, dupW: 0.03 };
      const ti = APP.tieIndex(list);
      const k0 = ti.findIndex(t => t.tieN > 1);
      const C = REPORT.tieCard(ctx, k0);
      ok("P105 卡在、标题只说「怎么挑」", C.indexOf("个名字怎么挑") > 0 && C.indexOf("A5") > 0);
      ok("P105 单名档不出卡", REPORT.tieCard(ctx, ti.findIndex(t => t.tieN === 1)) === "");
      ok("P105 不进分的行标「不进分」且四项写明终生不进", (C.match(/不进分/g) || []).length >= 1 && C.indexOf("终生不进总分") > 0);
      ok("P105 卡上明写「没有推荐」", C.indexOf("这张纸没有推荐") > 0);
      ok("P105 卡与宽表同源：一样的那几句逐字一致", (() => {
        const R = APP.tieRows(list, k0, { surname: "李" });
        const same = R.rows.filter(r => r.same).map(r => r.label);
        return same.length > 0 && same.every(L => C.indexOf(L) > 0);
      })());
      /* P144：默认参数一变，k0 那一组的五行组合就换了，所以不再钉死第一个并列组，
         而是在这张卡覆盖的所有组里找「确实存在一组同组异序」——断言的是口径，不是某组名字。 */
      /* P174：权重改口径后，李姓这一盘 12 个候选里未必再有「金/木 与 木/金」同档的一对。
         断言的是口径（同组异序判一样），不是某盘某组，所以扩到几个姓去找这一对；
         一个都找不到才算口径坏了。 */
      ok("P105 五行同组异序被判一样（金/木 vs 木/金 不再算差别）", (() => {
        const tries = [["李", prof], ["陈", prof], ["王", prof], ["林", prof], ["张", prof], ["郭", prof]];
        for (const [sur, pf] of tries) {
          let l2, t2;
          try {
            l2 = APP.generate(sur, pf, { sex: "female", top: 12, tier: "s", radQ: 4, semQ: 3, dupW: 0.03, nat: 1, dual: true });
            t2 = APP.tieIndex(l2);
          } catch (e) { continue; }
          const c2ctx = { prof: pf, list: l2, surname: sur, birth: "2026年12月21日 10:50", dialect: 0.05, dupW: 0.03 };
          for (let i = 0; i < t2.length; i++) {
            if (!t2[i] || t2[i].tieN <= 1) continue;
            let R = null, C2 = "";
            try { R = APP.tieRows(l2, i, { surname: sur }); C2 = REPORT.tieCard(c2ctx, i); } catch (e) { continue; }
            const r = R && R.rows && R.rows.find(x => x.label === "字义五行");
            if (r && r.same === true && C2.indexOf("同组异序") > 0) return true;
          }
        }
        return false;
      })());
      ok("P105 同档超过 4 个时脚注说清只排前 4", (() => {
        const prof2 = JSON.parse(fs.readFileSync("work/p100/prof_steady.json", "utf8"));
        for (const sur of ["郭", "王", "张", "陈", "林"]) {
          const l2 = APP.generate(sur, prof2, { sex: "female", top: 12, tier: "s", radQ: 4, semQ: 3, dupW: 0.03, nat: 1, dual: true });
          const t2 = APP.tieIndex(l2), c2 = {};
          t2.forEach(t => c2[t.rank] = (c2[t.rank] || 0) + 1);
          const big = Object.keys(c2).find(r => c2[r] > 4);
          if (big) return REPORT.tieCard({ prof: prof2, list: l2, surname: sur, birth: "2026年12月21日 10:50", dialect: 0.05, dupW: 0.03 },
            t2.findIndex(t => t.rank === +big)).indexOf("卡上只排了前 4 个") > 0;
        }
        return true;   // 这一批里没有 >4 的档就不强求
      })());
      ok("P105 卡是 A5 单页不是 A4", C.indexOf("size:A5") > 0 && C.indexOf("size:A4") < 0);
      ok("P105 打印体检记录在（空/勾满各 32 份，全 1 页）", (() => {
        const P = JSON.parse(fs.readFileSync("work/p105/pages_card.json", "utf8"));
        return P.n >= 32 && P.worstPages === 1 && P.worstN >= 2;
      })());
      ok("P105 不改 list", (() => {
        const b = list.map(s => s.name + ":" + s.total.toFixed(3)).join(",");
        REPORT.tieCard(ctx, k0);
        return list.map(s => s.name + ":" + s.total.toFixed(3)).join(",") === b;
      })());
      ok("P105 生成页挂「比较卡」按钮且走 REPORT.tieCard", (() => {
        const I = fs.readFileSync("web/index.html", "utf8");
        return I.indexOf('id="tieCardBtn"') > 0 && I.indexOf("REPORT.tieCard(CURRENT, i)") > 0;
      })());
    }

    // ---- P106：比较卡能勾了（勾完给一段话，仍不是推荐） ----
    {
      const prof = JSON.parse(fs.readFileSync("work/p100/prof_edge.json", "utf8"));
      const list = APP.generate("李", prof, { sex: "female", top: 12, tier: "s", radQ: 4, semQ: 3, dupW: 0.03, nat: 1, dual: true });
      const ctx = { prof, list, surname: "李", birth: "2026年12月21日 10:50", dialect: 0.05, dupW: 0.03 };
      const ti = APP.tieIndex(list);
      const k0 = ti.findIndex(t => t.tieN > 1);
      const C = REPORT.tieCard(ctx, k0);
      ok("P106 勾选项只来自「真有差别」的维度", (() => {
        const R = APP.tieRows(list, k0, { surname: "李" });
        const keys = [...C.matchAll(/data-k="([a-z_]+)"/g)].map(m => m[1]);
        const sameLabels = R.rows.filter(r => r.same).map(r => r.label);
        // 「不重名」在本档同值 → 不该出现 k_dup
        return sameLabels.indexOf("同名/年") >= 0 ? keys.indexOf("k_dup") < 0 : true;
      })());
      ok("P106 卡上说明「只列这一档真能分出差别」", C.indexOf("只列这一档") > 0 && C.indexOf("勾了也只会得到") > 0);
      ok("P106 好写好认按简体笔画（不是康熙）", (() => {
        const m = /var M = (\[[\s\S]*?\]);/.exec(C);
        if (!m) return false;
        const M = JSON.parse(m[1]);
        const g = list[k0].given;
        const cn = [...g].reduce((a, c) => a + (+DATA.chars.find(x => x.c === c).cn || 0), 0);
        const kx = [...g].reduce((a, c) => a + (+DATA.chars.find(x => x.c === c).kx || 0), 0);
        return M[0].st === cn && cn !== kx;
      })());
      ok("P106 勾完仍写「占得多，不等于更好」", C.indexOf("占得多，不等于更好") > 0);
      ok("P106 勾完仍写「这张纸没有推荐」", C.indexOf("这张纸没有推荐") > 0);
      ok("P106 打平分两种写法（各有各的好）", C.indexOf("这不是打平，是各有各的好") > 0);
      ok("P106 选项人话映射在（念着顺/粤语不撞耳/换个算法也稳）", ["念着顺", "粤语不撞耳", "换个算法也稳"].every(x => C.indexOf(x) > 0));
      ok("P106 打印体检 64 份（空/勾满各一份）全 1 页", (() => {
        const P = JSON.parse(fs.readFileSync("work/p105/pages_card.json", "utf8"));
        return P.n === 64 && P.worstPages === 1;
      })());
      ok("P106 勾选不写进分享码/不落库（纯前端）", C.indexOf("localStorage") < 0 && C.indexOf("fetch(") < 0);
      ok("P106 不改 list", (() => {
        const b = list.map(s => s.name + ":" + s.total.toFixed(3)).join(",");
        REPORT.tieCard(ctx, k0);
        return list.map(s => s.name + ":" + s.total.toFixed(3)).join(",") === b;
      })());
    }

    // ---- P102：读音与字形「选了会怎样」（九条规则实测触发率 + 双口径实排差分） ----
    {
      const RS = JSON.parse(fs.readFileSync("work/p102/stats.json", "utf8"));
      const H = fs.readFileSync("web/read_shape.html", "utf8");
      ok("P102 页面在、版本与引擎一致", H.indexOf(RS.ver) > 0 && H.indexOf("读音与字形") > 0);
      ok("P102 九条规则都列了系数", ["+0.16", "−0.20", "−0.07/处", "−0.25/处", "+0.08", "−0.05"].every(x => H.indexOf(x) >= 0));
      ok("P102 5 位规则如实标『本批 0 次』", H.indexOf("本批 0 次") > 0);
      ok("P102 双口径差分有数", RS.ov10avg > 0 && RS.ov10min >= 0 && RS.pairN > 0 && H.indexOf(RS.ov10avg.toFixed(2)) > 0);
      ok("P102 同分并列的解释在页上", H.indexOf("同分并列") > 0 && H.indexOf("名次是相对的") > 0);
      ok("P102 名池笔画差与五行差同源", RS.chDiff === DATA.chars.filter(c => c.kx !== c.cn).length
        && RS.wxDiff === DATA.chars.filter(c => c.mw !== c.mn).length);
      ok("P102 说明页有入口", fs.readFileSync("web/_landing.html", "utf8").indexOf("read_shape.html") > 0);
    }

    // ---- P101：一个字为什么算这个五行（三条路摊开，只认字义路） ----
    {
      const chs = ["馨", "瑾"].map(c => DATA.chars.find(x => x.c === c));
      const blk = REPORT.wxBasis(chs);
      ok("P101 逐字给出四条路的取值", blk.indexOf("字义路（计分用）") > 0 && blk.indexOf("字形路·康熙") > 0
        && blk.indexOf("字形路·简体") > 0 && blk.indexOf("音韵路") > 0, blk.length + "");
      ok("P101 三条路取值确实不同（馨 木/水/土）", !!chs[0] && chs[0].w === "木" && chs[0].mw === "水" && chs[0].vw === "土");
      ok("P101 明说字形路为何不能当依据", blk.indexOf("笔画尾数") > 0 && blk.indexOf("没看字义") > 0);
      const WX = DATA.meta.wx;
      ok("P101 明说音韵路只作旁证", blk.indexOf(WX.syl + " 个读音") > 0 && blk.indexOf(WX.sylCov + "%") > 0);
      ok("P101 明说只有字义路会弃权", blk.indexOf("只有字义路会说") > 0 && blk.indexOf(WX.none + " 字标") > 0);
      ok("P101 无定向给解释", REPORT.wxBasis([DATA.chars.find(x => x.c === "婉")]).indexOf("字义路对这个字<b>弃权</b>") > 0);
      const W = fs.readFileSync("web/wx_basis.html", "utf8");
      ok("P101 全库统计页存在且数字同源",
        W.indexOf("三个都不同") > 0 && W.indexOf(String(WX.three)) > 0 && W.indexOf(WX.sylCov + "%") > 0,
        "three=" + WX.three + " sylCov=" + WX.sylCov);
      ok("P101 页面与 data.js 同一版本", W.indexOf(DATA.meta.engine) > 0);
      ok("P101 说明页有入口", fs.readFileSync("web/_landing.html", "utf8").indexOf("wx_basis.html") > 0);
      ok("P101 候选卡里挂上了这块", fs.readFileSync("web/report.js", "utf8").indexOf("${wxBasis(chars)}") > 0);
    }

    // ---- P100：喜用那块做成「一句话结论 + 可点开的依据 + 已知边界」 ----
    {
      const pEdge = JSON.parse(fs.readFileSync("work/p100/prof_edge.json", "utf8"));
      const pSteady = JSON.parse(fs.readFileSync("work/p100/prof_steady.json", "utf8"));
      const be = REPORT.xiyongBlock(pEdge), bs = REPORT.xiyongBlock(pSteady);
      ok("P100 折叠块里有三派与仲裁状态", be.indexOf("旺衰派") > 0 && be.indexOf("调候用神") > 0
        && be.indexOf("三派仲裁") > 0 && be.indexOf("pending") > 0, be.length + "");
      ok("P100 明说最终喜用不是取交集", be.indexOf("不是三派取交集") > 0
        && be.indexOf("direction_fusion") > 0 && be.indexOf("不给剂量") > 0);
      ok("P100 三行时辰表是真排出来的", be.indexOf("前 30 分") > 0 && be.indexOf("后 30 分") > 0
        && be.indexOf("10:20") > 0 && be.indexOf("11:20") > 0);
      ok("P100 首席变了要说出来", be.indexOf("首席变了") > 0 && be.indexOf("权重 1.0／0.8／0.7") > 0);
      ok("P100 置信在变要给一句人话", be.indexOf("置信在变") > 0 && be.indexOf("0.60") > 0);
      ok("P100 离边界近要给分钟数", be.indexOf("只有 <b>10 分钟") > 0);
      ok("P100 稳的时候给绿句", bs.indexOf("前后半小时喜用不变") > 0 && bs.indexOf("首席变了") < 0);
      ok("P100 没有 sens 也不炸", REPORT.xiyongBlock({ favored: ["水"], status: "heuristic" }).indexOf("为什么是这几个喜用") > 0);
      ok("P100 生成页与报告都挂了这块", fs.readFileSync("web/index.html", "utf8").indexOf("REPORT.xiyongBlock(prof)") > 0
        && fs.readFileSync("web/report.js", "utf8").indexOf("${xiyongBlock(prof)}") > 0);
      ok("P100 kernel 真排三次盘（不是估的）", fs.readFileSync("web/kernel.js", "utf8").indexOf("def _sens(q)") > 0
        && fs.readFileSync("web/kernel.js", "utf8").indexOf('"sens": _sens(d)') > 0);
    }

    // ---- P98：本批候选中撞了几个忌讳音（用眼前这批现算，不引用 32 盘留档） ----
    {
      const p98list = APP.generate("李", JSON.parse(fs.readFileSync("work/p40/prof_f.json", "utf8")),
        { sex: "female", top: 24, tier: "sa", radQ: 4, semQ: 3, dupW: 0.03, nat: 1, prov: "", dual: true, gate: "auto" });
      const tr = APP.tabooReach(p98list, 0.05);
      ok("P98 能撞的字正好是名池那 10 个", tr.pool.length === 10
        && tr.pool.map(x => x.ch).join("") === "府甫虎久九玖书姝枢舒", tr.pool.map(x => x.ch).join(""));
      ok("P98 这批候选确实 0 个撞音", tr.hits.length === 0 && tr.N === p98list.length);
      const tl = REPORT.tabooLine(p98list, { dialect: 0.05, surname: "李" });
      ok("P98 结果区那一行说清「0 个」和能撞的字", tl.indexOf("本批") > 0 && tl.indexOf("0</b> 个") > 0
        && tl.indexOf("10</b> 个字") > 0 && tl.indexOf("2.5 分") > 0);
      // 真撞了那一态：造一个带 cantHit 的候选，文案必须点名到人、并给扣分
      const fake = [{ name: "陈书瑶", cant: ["can4", "syu1", "jiu4"], cantHit: ["同音輸"] }];
      const tf = REPORT.tabooLine(fake, { dialect: 0.05, surname: "陈" });
      ok("P98 真撞了会点名到候选", tf.indexOf("陈书瑶") > 0 && tf.indexOf("1</b> 个") > 0
        && tf.indexOf("2.5 分") > 0);
      ok("P98 权重为 0 时说整项关", REPORT.tabooLine(p98list, { dialect: 0, surname: "李" }).indexOf("根本没查") > 0);
      // ---- P99：那 10 个字做成可点的（判断「值不值得为避这个音换字」要看层与雅度） ----
      const dt = APP.tabooDetail();
      ok("P99 详情正好 10 个字且带音节与同音字", dt.length === 10
        && dt.every(x => x.syl && x.word && x.ch) && dt[0].ch === "府");
      ok("P99 S 层三个字与雅度现算", dt.filter(x => x.tier === "S").map(x => x.ch + x.taste).join(",") === "书5,姝5,舒4");
      const tl9 = REPORT.tabooLine(p98list, { dialect: 0.05, surname: "李" });
      ok("P99 折叠表在结果区里", tl9.indexOf("<details") > 0 && tl9.indexOf("点开看这 10 个字") > 0
        && tl9.indexOf("同音于") > 0);
      ok("P99 说明只有 syu1 有出处", tl9.indexOf("买赢") > 0 && tl9.indexOf("没记谁因此改过名") > 0);
      ok("P99 把 S 层代价说清", tl9.indexOf("个是 S 层") > 0 && tl9.indexOf("是取舍，不是必须") > 0);
      ok("P99 字义列不露内部判据编号", tl9.indexOf("（P6）") < 0 && tl9.indexOf("P6") < 0);
      ok("P98 挂进了结果区", fs.readFileSync("web/index.html", "utf8").indexOf("REPORT.tabooLine(list, CURRENT)") > 0);
    }

    // ---- P93：姓氏粤语雷区（只提示、不进分；明说这一层查不出） ----
    ok("P93 姓在表里就提示、不在就空", APP.surCantNote("吴").indexOf("唔") > 0 && APP.surCantNote("陈") === "");
    ok("P93 明说这一层查不出", APP.surCantNote("吴").indexOf("查不出") > 0 && APP.surCantNote("吴", true).indexOf("查不出") > 0);
    ok("P93 短句给表单、长句给报告", APP.surCantNote("吴", true).length < APP.surCantNote("吴").length
      && APP.surCantNote("吴").indexOf("吴正") > 0);
    ok("P93 表里有几个姓就报几个", APP.surCantNote("吴").indexOf("共 " + DATA.surCantRows) >= 0
      && DATA.surCantRows === Object.keys(APP.SURCANT).length);
    // 反例：证明方言项真的不看姓（换姓后同一名字的方言项必须一模一样）
    {
      const pf = { favored: [], weights: {} };   // 方言项与喜用无关，空命盘就够对比
      const c1 = APP.mkCtx("陈", pf, { mode: "kx", dialect: 0.05, dupW: 0.03 });
      const c2 = APP.mkCtx("吴", pf, { mode: "kx", dialect: 0.05, dupW: 0.03 });
      const a = APP.scoreOne("陈", APP.CH["嘉"], APP.CH["言"], c1).parts.dialect;
      const b = APP.scoreOne("吴", APP.CH["嘉"], APP.CH["言"], c2).parts.dialect;
      ok("P93 方言项与姓无关（反例守卫）", Math.abs(a - b) < 1e-12);
    }

    // ---- P94：把「方言没查的那一层」变成可数的 ----
    {
      const L = [{ given: "广德", cantHit: ["gwong2"] }, { given: "正", cantHit: [] }, { given: "嘉言", cantHit: [] }];
      const b = APP.dialBlind(L, "吴", 0.05);
      ok("P94 计数自洽：实查＋未查＝总字数", b.checked + b.unchecked === b.total
        && b.total === b.N * b.surLen + b.nameChars);
      ok("P94 实查字数＝名里字数之和、未查＝每名的姓", b.checked === 5 && b.unchecked === 3 && b.N === 3);
      ok("P94 权重 0 时一个字都不查", APP.dialBlind(L, "吴", 0).checked === 0
        && APP.dialBlind(L, "吴", 0).unchecked === APP.dialBlind(L, "吴", 0).total
        && APP.blindText(L, "吴", 0).indexOf("一个都没查") > 0);
      ok("P94 姓在 7 表内就说「全部」", APP.blindText(L, "吴", 0.05).indexOf("全部") > 0);
      ok("P94 姓不在表内也不假装安全", APP.blindText(L, "陈", 0.05).indexOf("不在表里不等于安全") > 0
        && APP.blindText(L, "陈", 0.05).indexOf("全部") < 0);
      ok("P94 数出名字本身已撞音的几个", APP.blindText(L, "吴", 0.05).indexOf("1 个名字本身已撞") > 0
        && APP.dialBlind(L, "吴", 0.05).hit === 1);
      ok("P94 复姓照 2 字算未查", APP.dialBlind(L, "欧阳", 0.05).unchecked === 6);
      ok("P94 报告与候选表共用同一个函数", fs.readFileSync("web/report.js", "utf8").indexOf("APP.blindText") > 0
        && fs.readFileSync("web/index.html", "utf8").indexOf("REPORT.blindLine") > 0
        && fs.readFileSync("web/index.html", "utf8").indexOf('id="blindnote"') < 0);
    }

    // ---- P95：文献里记下的具体坑，逐候选撞一次（有据的那一层） ----
    {
      /* ---- P107：结论回传短码 ---- */
      const _prof7 = JSON.parse(fs.readFileSync("work/p100/prof_edge.json", "utf8"));
      const _l7 = APP.generate("李", _prof7, { sex: "female", top: 12, tier: "s", radQ: 4, semQ: 3, dupW: 0.03, nat: 1, dual: true });
      const _ctx7 = { prof: _prof7, list: _l7, surname: "李", birth: "2026年12月21日 10:50", dialect: 0.05, dupW: 0.03 };
      const _k7 = APP.tieIndex(_l7).findIndex(t => t.tieN > 1);
      const _M2 = [{ n: "甲", st: 20, stK: 20, ph: 0.90, cant: 1, cn: 0, dup: 0.2, cl: 0, pit: 0, g: 3, el: 0.9 },
                   { n: "乙", st: 22, stK: 22, ph: 0.70, cant: 0, cn: 0, dup: 0.2, cl: 0, pit: 0, g: 3, el: 0.9 }];
      const _segOf = (h, who) => { const i = h.indexOf(who); return i < 0 ? h : h.slice(Math.max(0, h.lastIndexOf("·", i)), i + who.length + 40); };
      ok("P107 勾哪条就夸哪条：勾「念着顺」时顺口的名字不能说成不占优", (() => {
        const h = APP.tieSay(_M2, ["k_ph"]);
        const a = h.slice(0, h.indexOf("乙") > 0 ? h.indexOf("乙") : h.length);
        return a.indexOf("甲") > 0 && a.indexOf("不占优") < 0;
      })());
      ok("P107 反过来也成立：勾「粤语不撞耳」时最脏的那个必须说自己不占优", (() => {
        const h = APP.tieSay(_M2, ["k_cant"]);
        const seg = _segOf(h, "甲");
        return seg.indexOf("不占优") > 0;
      })());
      ok("P107 结论里写明「占得多不等于更好」", APP.tieSay(_M2, ["k_ph", "k_cant"]).indexOf("占得多，不等于更好") > 0);
      ok("P107 一条都没勾时不编结论，只给一句怎么开始", (() => {
        const h = APP.tieSay(_M2, []);
        return h.indexOf("还没勾") > 0 && h.indexOf("不占优") < 0 && h.indexOf("占得多") < 0;
      })());
      const _cd = APP.tieCode({ s: "李", d: "2026年12月21日 10:50", r: 1, n: 2, t: _M2, k: ["k_ph"], v: "1.98.0" });
      ok("P107 短码往返：姓/名次/档内人数/数值/勾选都在", (() => {
        const b = APP.tieParse(_cd);
        return !!b && b.s === "李" && b.r === 1 && b.n === 2 && b.t.length === 2 && b.k.join(",") === "k_ph" && b.t[0].n === "甲";
      })());
      ok("P107 改一个字符就打不开（两位校验位）", APP.tieParse(_cd.slice(0, -1) + "z") === null && APP.tieParse(_cd.slice(5)) === null);
      ok("P107 码长 <= 700 字符（微信能直接发）", _cd.length <= 700);
      ok("P107 码里没有分数、没有生辰以外的隐私", (() => {
        const b = APP.tieParse(_cd);
        return !("total" in b.t[0]) && !("name" in b.t[0]) && Object.keys(b).sort().join(",") === "d,k,n,r,s,t,v,x";
      })());
      const _src = APP.tieSrc();
      ok("P107 六个函数能级联成一份源码（只读页没有 APP 也能跑）",
        ["tieSay", "tieCode", "tieParse"].every(f => _src.indexOf("function " + f) >= 0) && _src.length > 3000);
      ok("P107 只读页内联的是同一份源码，不是另抄一版", (() => {
        const TH = fs.readFileSync("web/tie.html", "utf8");
        return TH.indexOf(APP.tieSay.toString().slice(0, 180)) >= 0
          && TH.indexOf(APP.tieParse.toString().slice(0, 180)) >= 0;
      })());
      ok("P107 只读页说清「这一页没有推荐」与校验口径", (() => {
        const TH = fs.readFileSync("web/tie.html", "utf8");
        return TH.indexOf("这一页没有推荐") > 0 && TH.indexOf("码尾两位是校验位") > 0;
      })());
      ok("P107 不编不存在的校验（没有「第八十八字校验」这种说法）",
        fs.readFileSync("web/tie.html", "utf8").indexOf("第八十八") < 0);
      ok("P107 只读页把码带在 #c= 里就能直接打开", (() => {
        const TH = fs.readFileSync("web/tie.html", "utf8");
        return TH.indexOf("[#?&]c=") > 0 && TH.indexOf("location.href") > 0;
      })());
      ok("P107 比较卡有「发给对方」按钮与短码框，打印时都藏起来", (() => {
        const CC = REPORT.tieCard(_ctx7, _k7);
        return CC.indexOf("tieSend") > 0 && CC.indexOf("tieCodeBox") > 0
          && /#tieSend[^{]*\{[^}]*display:\s*none/.test(CC);
      })());
      /* P138：这条原来还要求「顺口一定要出现在选项里」，可顺口这一行在同档全同值时
         本来就不该出选项（P106 的规矩）。改成只钉真正要守的那件事：同名/年永不进勾选。 */
      ok("P107 勾选项里没有「勾了也不会改任何东西」的行（同名/年不进勾选）", (() => {
        const CC = REPORT.tieCard(_ctx7, _k7);
        const ks = CC.match(/data-k="[a-z_]+"/g) || [];
        return ks.indexOf('data-k="k_dup"') < 0 && ks.length >= 1;
      })());
      /* ---- P109：交接纸与二维码 ---- */
      const _goldQR = JSON.parse(fs.readFileSync("work/p109/qr_gold.json", "utf8"));
      ok("P109 二维码与 python-qrcode 金标逐模块一致（五例 · v1/v3/v9/v16/v21）", (() => {
        globalThis.QR_RS_L = JSON.parse(fs.readFileSync("web/qr_tables.js", "utf8").replace(/^[^=]*=/, "").replace(/;\s*$/, ""));
        eval(fs.readFileSync("web/qr.js", "utf8"));
        const crypto = require("crypto");
        let bad = [];
        for (const [k, g] of Object.entries(_goldQR)) {
          const q = QR.encode(g.text, { version: g.v, mask: 0 });
          let str = "";
          for (let y = 0; y < q.size; y++) for (let x = 0; x < q.size; x++) str += q.m[y][x] ? "1" : "0";
          const sha = crypto.createHash("sha256").update(str).digest("hex").slice(0, 16);
          if (sha !== g.sha) bad.push(k + " 期望 " + g.sha + " 实得 " + sha);
        }
        return bad.length === 0;
      })());
      ok("P109 二维码版本自选与金标一致（不传 version 也要选对）", (() => {
        const q = QR.encode(_goldQR.code.text, { mask: 0 });
        return q.v === _goldQR.code.v;
      })());
      ok("P109 二维码装得下最长的码、装不下时给一句人话", (() => {
        try { QR.encode("x".repeat(3000), { mask: 0 }); return false; }
        catch (e) { return String(e.message).indexOf("装不下") > 0; }
      })());
      ok("P109 只读页的脚本引用不带查询串（file:// 下 ?v= 会 404）", (() => {
        const TH = fs.readFileSync("web/tie.html", "utf8");
        return /<script src="qr\.js"><\/script>/.test(TH) && /<script src="qr_tables\.js"><\/script>/.test(TH)
          && TH.indexOf('qr.js?v=') < 0;
      })());
      ok("P109 交接纸是 body 直接子级（在 .wrap 里会被打印的 display:none 一起藏掉）", (() => {
        const TH = fs.readFileSync("web/tie.html", "utf8");
        const i = TH.indexOf('class="handoff"');
        const before = TH.slice(0, i);
        return i > 0 && before.lastIndexOf("</div>") > 0 && TH.indexOf("</body>") > i;
      })());
      ok("P109 交接纸有留白与「没有推荐」，且不写死勾选项", (() => {
        const TH = fs.readFileSync("web/tie.html", "utf8");
        return TH.indexOf("我们讨论后决定的是") > 0 && TH.indexOf("这张纸没有推荐") > 0
          && TH.indexOf("打印请用 100% 比例") > 0;
      })());
      ok("P109 打印体检记录了「不是白纸」（32 份、1 页、有字数）", (() => {
        const P = JSON.parse(fs.readFileSync("work/p109/pages_handoff.json", "utf8"));
        return P.n >= 32 && P.worstPages === 1 && P.worstChars >= 80;
      })());
      /* ---- P110：扫码直达 ---- */
      ok("P110 QR.svg 真的打了 mask（纸上那个码能解出来，不是只有 encode 能解）", (() => {
        const crypto = require("crypto");
        eval(fs.readFileSync("web/qr.js", "utf8"));
        const t = _goldQR.code.text;
        const svg = QR.svg(t, { width: 640 });
        const n = +/viewBox="0 0 (\d+) /.exec(svg)[1] - 8;
        const g = Array.from({ length: n }, () => new Array(n).fill("0"));
        for (const mt of svg.matchAll(/M(\d+),(\d+)h1v1h-1z/g)) g[+mt[2] - 4][+mt[1] - 4] = "1";
        const sha = crypto.createHash("sha256").update(g.map(r => r.join("")).join("")).digest("hex").slice(0, 16);
        return sha === _goldQR.code.sha;
      })());
      ok("P110 传了没实现的 mask 会当场报错，不悄悄画一张读不出的码", (() => {
        try { QR.encode("hello", { mask: 3 }); return false; } catch (e) { return /mask/.test(e.message); }
      })());
      ok("P110 纸上的码默认是「网址 + #c=码」", (() => {
        const TH = fs.readFileSync("web/tie.html", "utf8");
        return /var SITE = "https:\/\/george351419-sys\.github\.io\/naming-report\/tie\.html"/.test(TH)
          && TH.indexOf('SITE + "#c=" + code') > 0;
      })());
      ok("P110 扫开即展开：认 #c=、监听 hashchange、失败有专属话术", (() => {
        const TH = fs.readFileSync("web/tie.html", "utf8");
        return TH.indexOf("addEventListener(\"hashchange\", fromHash)") > 0
          && TH.indexOf("open(c, true)") > 0 && TH.indexOf("被聊天软件折行截断") > 0;
      })());
      ok("P110 「只放码」这条路还在（不联网也能看）", (() => {
        const TH = fs.readFileSync("web/tie.html", "utf8");
        return TH.indexOf('value="raw"') > 0 && TH.indexOf("出来的是一段以 NZ2. 开头的文本") > 0;
      })());
      ok("P110 体检覆盖了两种码，且每格不小于 0.33mm", (() => {
        const P = JSON.parse(fs.readFileSync("work/p109/pages_handoff.json", "utf8"));
        return P.urlN >= 32 && P.rawN >= 4 && P.qv <= 20 && P.perMod >= 0.33;
      })());
      ok("P110 印出来的每一张纸，码都能从渲染图里原样读回来（zxing）", (() => {
        const R = JSON.parse(fs.readFileSync("work/p110/scan_result.json", "utf8"));
        return R.n >= 36 && R.ok300 === R.n;
      })());
      /* ---- P111：纸上署名 ---- */
      ok("P111 名字能进码、能出来（不填就没有这个字段）", (() => {
        const base = { s: "李", d: "2026年12月21日 10:50", r: 1, n: 3, t: [{ n: "琳菡" }, { n: "柔玉" }], k: ["k_st"], v: "2.2.0" };
        const a = APP.tieParse(APP.tieCode(Object.assign({}, base, { f: " 小王 " })));
        const b = APP.tieParse(APP.tieCode(Object.assign({}, base, { f: "  " })));
        const c = APP.tieParse(APP.tieCode(base));
        return a.f === "小王" && b.f === undefined && c.f === undefined;
      })());
      ok("P111 名字过长截到 6 个字、中间空格去掉（码不能被一个名字撑爆）", (() => {
        const p = APP.tieParse(APP.tieCode({ s: "李", d: "x", r: 1, n: 1, t: [{ n: "a" }], k: ["k_st"], f: "阿卜杜拉提甫买买提" }));
        const q = APP.tieParse(APP.tieCode({ s: "李", d: "x", r: 1, n: 1, t: [{ n: "a" }], k: ["k_st"], f: "王 小 明" }));
        return p.f === "阿卜杜拉提甫" && q.f === "王小明";
      })());
      ok("P111 老码（没有名字字段）照旧能开", (() => {
        const old = APP.tieParse(APP.tieCode({ s: "李", d: "2026年12月21日 10:50", r: 1, n: 1, t: [{ n: "a" }], k: ["k_st"] }));
        return !!old && old.f === undefined;
      })());
      ok("P111 只读页按名字称呼，没名字就还是「他」", (() => {
        const TH = fs.readFileSync("web/tie.html", "utf8");
        return TH.indexOf('id="from"') > 0 && TH.indexOf("打给你的") > 0
          && TH.indexOf('(F || "他") + "勾的这几条') > 0
          && TH.indexOf('(F || "他") + "那边算出来的话"') > 0;
      })());
      ok("P111 纸上留了「这份是谁打的」签名栏", (() => {
        const TH = fs.readFileSync("web/tie.html", "utf8");
        return TH.indexOf("这份是谁打的 ______") > 0;
      })());
      ok("P111 比较卡可以填名字，不填也能发", (() => {
        const R = fs.readFileSync("web/report.js", "utf8");
        return R.indexOf('id="tieFrom"') > 0 && R.indexOf("名字、给谁都不填也能用") > 0 && R.indexOf("f: who && who.value") > 0;
      })());
      /* ---- P113：续页（一张纸接得上另一张纸） ---- */
      ok("P113 码里的轮次 rd 会清洗：1／0／负数／NaN／数组当没有，>99 夹到 99", (() => {
        const b = { s: "李", d: "x", r: 1, n: 1, t: [{ n: "a" }], k: ["k_st"] };
        const g = rd => { const q = APP.tieParse(APP.tieCode(Object.assign({}, b, { rd }))); return q ? q.rd : "PARSE_FAIL"; };
        return g(undefined) === undefined && g(1) === undefined && g(0) === undefined &&
               g(-5) === undefined && g("abc") === undefined && g([1, 2]) === undefined &&
               g(2) === 2 && g("3") === 3 && g(200) === 99 && g(99.7) === 99;
      })());
      ok("P113 第 2 轮起的纸多两栏「上一轮定下的」，第 1 轮的纸没有；页脚印轮次", (() => {
        const T = fs.readFileSync("work/p107/mktie.py", "utf8");
        return T.indexOf("上一轮定下的 ______") > 0 &&
               T.indexOf("if (cur.rd && cur.rd > 1) {") > 0 &&
               T.indexOf("'　·　谈第 ' + cur.rd + ' 轮'") > 0;
      })());
      /* ---- P114：一张纸记三步 ---- */
      ok("P114 第 3 轮起的纸多一行「第一轮定下的」，标题换「这几步」（仍受 rd>2 控制）", (() => {
        const T = fs.readFileSync("work/p107/mktie.py", "utf8");
        return T.indexOf("第一轮定下的 ________") > 0 &&
               T.indexOf("var R3 = (cur.rd && cur.rd > 2)") > 0 &&
               T.indexOf("这几步我们谈到哪") > 0 &&
               T.indexOf("var pads = R3") > 0;
      })());
      /* ---- P115：一张纸上的号 ---- */
      ok("P115 号只认「哪一摊事」：换轮次、换签发日号不变；改勾选或改名字号就变", (() => {
        const b = { s: "李", d: "2026年12月21日 10:50", r: 2, n: 3,
                    t: [{ n: "琳菡" }, { n: "柔玉" }], k: ["k_st", "k_ph"], v: "2.6.0", x: "261224" };
        const no = o => APP.tieNo(Object.assign({}, b, o));
        return no({}) === no({ rd: 2 }) && no({}) === no({ rd: 5 }) && no({}) === no({ x: "261231" }) &&
               no({}) !== no({ k: ["k_st"] }) && no({}) !== no({ t: [{ n: "琳菡" }, { n: "荷玉" }] }) &&
               /^[0-9A-Z]{4}$/.test(no({})) && APP.tieNo(null) === "";
      })());
      /* ---- P116：这摊事给谁挑的 ---- */
      ok("P116 w 会清洗：去空格、截 6 字、空与纯空白当没有；且 w 不进号（同内容换人挑仍同号）", (() => {
        const b = { s: "李", d: "x", r: 1, n: 1, t: [{ n: "a" }], k: ["k_st"] };
        const g = w => { const q = APP.tieParse(APP.tieCode(Object.assign({}, b, { w }))); return q ? q.w : "PARSE_FAIL"; };
        return g(undefined) === undefined && g("") === undefined && g("  ") === undefined &&
               g("老大") === "老大" && g("  老二  ") === "老二" && g("一二三四五六七") === "一二三四五六" &&
               APP.tieNo(APP.tieParse(APP.tieCode(Object.assign({}, b, { w: "老大" })))) ===
               APP.tieNo(APP.tieParse(APP.tieCode(Object.assign({}, b, { w: "老二" }))));
      })());
      ok("P116 「给谁挑的」这一行在纸面函数的 meta 之后，不在 drawCmp 里（上一版就是插错地方，断言全过而纸面错位）", (() => {
        const T = fs.readFileSync("work/p107/mktie.py", "utf8");
        const cmpStart = T.indexOf("function drawCmp()");
        const hdStart = T.indexOf("hd-meta");
        const cmpEnd = T.indexOf("function ", cmpStart + 10);
        const inCmp = T.slice(cmpStart, cmpEnd > 0 ? cmpEnd : T.length);
        const hdFn = T.indexOf("function drawHandoff");
        const hdBody = hdFn > 0 ? T.slice(hdFn, cmpStart > hdFn ? cmpStart : T.length) : "";
        const body = hdBody || T.slice(Math.max(0, hdStart - 4000));
        const forIdx = body.indexOf("这摊事是给 ");
        const metaIdx = body.indexOf("esc(age) + '</div>';");
        return inCmp.indexOf("这摊事是给") < 0 && forIdx > metaIdx && metaIdx > 0;
      })());
      /* ---- P117：纸上的有效期用人话 ---- */
      ok("P117 纸面常驻「寿命」行，过期整行变红；旧的黄条已删（同一件事只在一处说）", (() => {
        const T = fs.readFileSync("work/p107/mktie.py", "utf8");
        return T.indexOf("hd-life") > 0 && T.indexOf("hd-life dead") > 0 &&
               T.indexOf("现在就该重打") > 0 && T.indexOf("就别再拿它比") > 0 &&
               T.indexOf("expDay") > 0 &&
               T.indexOf('h += \'<div class="hd-old">') < 0;
      })());
      ok("P117 有效期写的是到期日而不是「7 天」：expDay 把 2026-12-24 加 7 天算成 12-31", (() => {
        const T = fs.readFileSync("work/p107/mktie.py", "utf8");
        const m = /var expDay = function\(dstr, n\)\{[\s\S]*?\};/.exec(T);
        if (!m) return false;
        const f = new Function("return " + m[0].replace(/^var expDay = /, "").replace(/;$/, ""))();
        return f("2026-12-24", 7) === "12-31" && f("2026-12-28", 7) === "1-4" && f("", 7) === "";
      })());
      ok("P121「接下来该谁」四句话都在，而且按优先级排：过期 > 改过 > 号不同 > 没写给谁 > 全绿", (() => {
        const T = fs.readFileSync("web/tie.html", "utf8");
        const need = ["让发起人用今天的页面重发一次码", "回一句「同意」或「不同意」",
                      "先问清中间改了什么", "先在这张纸上写明给哪个娃挑的", "这边没你的事了"];
        if (!need.every(x => T.includes(x))) return false;
        const i1 = T.indexOf("days > TIE_STALE_DAYS) {\n      nx ="), i2 = T.indexOf("} else if (p.ch) {\n      nx ="),
              i3 = T.indexOf("} else if (prev && prev !== NO) {"), i4 = T.indexOf("} else if (!p.w) {");
        return i1 > 0 && i2 > i1 && i3 > i2 && i4 > i3;
      })());
      ok("P121 这句话必须自述「随状态变、不是固定建议」，且写明不改任何数", (() => {
        const T = fs.readFileSync("web/tie.html", "utf8");
        return T.includes("这句话随上面的状态变，不是固定的建议") && T.includes("这一栏不改任何数");
      })());
      ok("P122「说到哪一步了」四格：问了/同意/不同意各推一句，只在本机记、按号作键", (() => {
        const T = fs.readFileSync("web/tie.html", "utf8");
        const need = ["说到哪一步了", "还没问", "问了，在等", "回了：同意", "回了：不同意",
                      "等对方回话，别重复问", "把定下的名字写进要办的那些手续", "回页面改主意、重发一次码",
                      "tieStep:", "localStorage.setItem", "localStorage.getItem",
                      "不进码、不传给对方、", "纸上看不出来"];
        return need.every(x => T.includes(x)) && /function stepKey\(p\)\{ return "tieStep:" \+ tieNo\(p\); \}/.test(T);
      })());
      ok("P122 记步绝不进码：tieCode 里没有 step 字段；不全绿就不给记，并写明为什么", (() => {
        const T = fs.readFileSync("web/tie.html", "utf8");
        const base = { s: "张", d: "x", r: 1, n: 3, t: [{ n: "甲" }, { n: "乙" }], k: ["k_st"], v: "2.12.0" };
        const p2 = APP.tieParse(APP.tieCode(base));
        if (!p2) return false;
        if ("step" in p2 || "st" in p2) return false;      // 记步绝不进码：解出来不能多出这两个键
        return T.includes("五条里还有要补的——那些补齐之前，管到第几步都白管") &&
               T.includes("if (green) {") && T.includes("var sg = stepGet(p), st = sg.v, hsp");
      })());
      ok("P122 纸上给一格四框手写，且不冒充「机器知道」：写明机器不读、两边不自动对上", (() => {
        const T = fs.readFileSync("web/tie.html", "utf8");
        return T.includes("说到哪了：") && T.includes("回了同意") && T.includes("回了不同意") &&
               T.includes("两边不会自动对上，得自己比");
      })());
      ok("P124 这一格能跟着纸走：sp/sd 往返、垃圾值丢掉、没有 sp 就没有 sd", (() => {
        const base = { s: "陈", d: "x", r: 1, n: 3, t: [{ n: "甲" }, { n: "乙" }], k: ["k_st"], v: "2.14.0" };
        const a = APP.tieParse(APP.tieCode(Object.assign({}, base, { sp: 2, sd: "261214" })));
        const b = APP.tieParse(APP.tieCode(Object.assign({}, base, { sp: 0, sd: "261214" })));
        const c = APP.tieParse(APP.tieCode(Object.assign({}, base, { sp: 9 })));
        const d = APP.tieParse(APP.tieCode(Object.assign({}, base, { sd: "261214" })));
        const e = APP.tieParse(APP.tieCode(Object.assign({}, base, { sp: 1, sd: "abc" })));
        return a.sp === 2 && a.sd === "261214"
            && !("sp" in b) && !("sd" in b)
            && !("sp" in c) && !("sd" in d)
            && e.sp === 1 && /^\d{6}$/.test(e.sd);   // 垃圾 sd 钉成今天
      })());
      ok("P124 sp/sd 不进号：同一批名字，带不带这一格，号都是同一个", (() => {
        const base = { s: "陈", d: "x", r: 1, n: 3, t: [{ n: "甲" }, { n: "乙" }], k: ["k_st"], f: "小王" };
        const n0 = APP.tieNo(base), n1 = APP.tieNo(Object.assign({}, base, { sp: 1, sd: "261214" })),
              n2 = APP.tieNo(Object.assign({}, base, { sp: 3, sd: "260101" }));
        return n0 && n0 === n1 && n1 === n2;
      })());
      ok("P124 页面永远标「他说的，机器没验过」，两边不一致要红字直说", (() => {
        const T = fs.readFileSync("web/tie.html", "utf8");
        const need = ["他说的，机器没验过", "两边记的不一样", "谁对不知道——问一句，比接着算有用",
                      "两边一样", "这是转述，不是凭证", "不是「他做了」"];
        return need.every(x => T.includes(x)) && T.includes("function drawShare") && T.includes('id="shareGo"');
      })());
      ok("P126 收到就能填上：不一致或未记时出「照他记的填上」，填完带 a 痕迹并写明是抄的", (() => {
        const T = fs.readFileSync("web/tie.html", "utf8");
        const need = [
          'his && mine.v !== his ?',
          '照他记的填上（',
          '这一格是照他记的填的，不是你自己问到的',
          'stepSet(cur, h2, true, cur.sd);',
          '但这一格是你照他说的填的，不是你自己问到的'
        ];
        return need.every(x => T.includes(x));
      })());
      ok("P126 抄来的「一样」不当「你们俩」：a 标记时同态三句不覆盖，退回单边并点明「抄来的」", (() => {
        const T = fs.readFileSync("web/tie.html", "utf8");
        return T.includes("hsp === st && !sg.a") && T.includes("「两边一样」是") &&
               T.includes("抄来的，不是你问到的") && T.includes('+ (ad ? "|a');
      })());
      ok("P128 三种「没日子」分开：他没填 / 旧版没记 / 有日子，各说各的", (() => {
        const T = fs.readFileSync("web/tie.html", "utf8");
        const need = [
          'if (mm.old) return',
          "这格是上一版存的，他那天说的日子当时没记",
          "他那天没带日子，你 ",
          '(\\d{6}|-)',
          'old: /[|,]a$/.test(v)'
        ];
        return need.every(x => T.includes(x));
      })());
      ok("P128 新版一律写第四段：没日子写占位「-」，不再留空跟旧记录混在一起", (() => {
        const T = fs.readFileSync("web/tie.html", "utf8");
        return T.includes('(ad ? "|a|" + (/^\\d{6}$/.test(String(hd || "")) ? hd : "-") : "")');
      })());
      ok("P127 抄的时候记两个日子：他哪天说的、你哪天抄的，页面上分得开", (() => {
        const T = fs.readFileSync("web/tie.html", "utf8");
        const need = [
          "function adoptTxt(mm){",
          "他 ' + him + ' 说的，你 ' + you + ' 抄的'",
          "他那天没带日子，你 ",
          "a(?:[|,](\\d{6}|-))?"
        ];
        return need.every(x => T.includes(x));
      })());
      ok("P127 没带日子不替他凑：他无 sd 时绝不用你的今天冒充他的日子", (() => {
        const T = fs.readFileSync("web/tie.html", "utf8");
        const i = T.indexOf("function adoptTxt(mm){");
        const seg = T.slice(i, i + 420);
        return i > 0 && seg.includes("if (him) return") && !/him \|\|/.test(seg);
      })());
      ok("P129 抄来的不能靠重发洗白：a 时重发要说明「对方看不见它是抄的」", (() => {
        const T = fs.readFileSync("web/tie.html", "utf8");
        return T.includes("对方收到只会看见") && T.includes("看不见它是抄来的") && T.includes("mm.a");
      })());
      ok("P129「两边一样」两处口径一致：曲线段与自检层都标明「抄来的」", (() => {
        const T = fs.readFileSync("web/tie.html", "utf8");
        return T.includes("但<b>你这格是照他记的填的</b>，这个「一样」是抄来的") &&
               T.includes("「两边一样」是抄来的，不是你问到的");
      })());
      ok("P129 他后来改了：不一致且 a 时补「你抄的是他哪一版」", (() => {
        const T = fs.readFileSync("web/tie.html", "utf8");
        return T.includes("照他 <b>") && T.includes("他现在的码已经不一样了，可能是他后来改过");
      })());
      ok("P125 两边记到同一步才说「你们俩」：三态各有专句，且都不是原来那句自己视角的话", (() => {
        const T = fs.readFileSync("web/tie.html", "utf8");
        const need = [
          "hsp = p.sp ? +p.sp : 0",
          "你们俩都在等对方——这一格最容易烂在半路：谁都以为对方会先动。挑一个人先开口（纸或码在谁手里，谁先去问）",
          "两边都记着「同意」——那就往下走：把定下的名字写进要办的那些手续",
          "两边都记着「不同意」——这次就是没谈成。回页面改一次主意，或换个名字重开一摊",
          "if (hsp && st && hsp === st && !sg.a) {"
        ];
        return need.every(x => T.includes(x));
      })());
      ok("P125 不同态不抢：按自己那句走，只补一句「他记的是X，跟你不一样」；他没记我记也各有一句", (() => {
        const T = fs.readFileSync("web/tie.html", "utf8");
        const need = [
          "，跟你不一样（下面那一节写了）",
          "，你这边还没记",
          "if (hsp && st && hsp !== st) why +=",
          "if (!st && hsp) why +="
        ];
        return need.every(x => T.includes(x));
      })());
      ok("P125 同态压不过五条前置：双人层写在 green 分支之内，green 之外不出现", (() => {
        const T = fs.readFileSync("web/tie.html", "utf8");
        const i = T.indexOf("if (green) {");
        const j = T.indexOf("hsp && st && hsp === st");
        const k = T.indexOf("if (!st && hsp) why +=");
        return i > 0 && j > i && k > j && T.indexOf("var hsp") < i;
      })());
      ok("P123 每格带日子：存「步|YYMMDD」，旧纯数字照读但标明没日子", (() => {
        const T = fs.readFileSync("web/tie.html", "utf8");
        const need = ['v + "|" + _tieToday() + (ad ? "|a',
                      'if (/^[0-3]$/.test(v)) return { v: +v, d: "", a: false, hd: ""',
                      "这格是上一版记的，没带日子",
                      "（\" + dd + \" 天前点的）", "（今天点的）"];
        return need.every(x => T.includes(x));
      })());
      ok("P123 停太久这一格自己说「旧了」：三种状态各有各的话，且 7 天线标成助手定的", (() => {
        const T = fs.readFileSync("web/tie.html", "utf8");
        const need = ["天前点的，旧了", "先去问一句，再回头改这一格",
                      "还没去办？这一步机器不管、也不催", "别让这一格一直停在旧的那次不同意上",
                      "天这条线是助手定的，不是规矩"];
        return need.slice(0,4).every(x => T.includes(x)) && T.includes("TIE_STALE_DAYS + ' 天这条线是助手定的");
      })());
      ok("P123 纸上多一格「哪天圈的」，且没为它把纸撑到第 2 页（55 份 1 页、最坏 1120 字）", (() => {
        const T = fs.readFileSync("web/tie.html", "utf8");
        const H = JSON.parse(fs.readFileSync("work/p109/pages_handoff.json", "utf8"));
        return T.includes("哪天圈的") && H.worstPages === 1 && H.n >= 55;
      })());
      ok("P120 纸上五条自检清单都印出来：有「这纸还作数吗」，方框 ≥5（55 份逐份验）", (() => {
        const T = fs.readFileSync("work/p109/print_handoff.js", "utf8");
        return T.includes("这纸还作数吗") && T.includes("/□/g");
      })());
      ok("P120 页面有「帮我判一下」：五条各出一行，判不了的说判不了，且不改任何数", (() => {
        const T = fs.readFileSync("web/tie.html", "utf8");
        const need = ["这张纸现在还作数吗", "帮我判一下", "上一张纸上的号", "判不了就说判不了", "这一栏不改任何数"];
        return need.every(x => T.includes(x)) && T.includes("function drawAudit") && T.includes('id="auditGo"');
      })());
      ok("P120 自检结论分三档：全绿说「可以接着用」、只有判不了说「靠你自己看」、有要补说「有 N 条要补」", (() => {
        const T = fs.readFileSync("web/tie.html", "utf8");
        return T.includes("五条都对得上，这张纸可以接着用") && T.includes("得靠你自己看一眼") && T.includes("条要补");
      })());
      ok("P119 ch 会清洗：首尾去空、连续空白并成一个、截 20 字、空当没有；cd 缺省钉今天、垃圾值也钉今天", (() => {
        const base = { s: "陈", d: "x", r: 1, n: 3, t: [{ n: "甲" }, { n: "乙" }], k: ["k_st"], v: "2.9.0" };
        const a = APP.tieParse(APP.tieCode(Object.assign({}, base, { ch: "  爷爷  改主意  " })));
        const b = APP.tieParse(APP.tieCode(Object.assign({}, base, { ch: "一".repeat(40) })));
        const c = APP.tieParse(APP.tieCode(Object.assign({}, base, { ch: "改成第二个", cd: "9x9" })));
        const d = APP.tieParse(APP.tieCode(Object.assign({}, base, { ch: "   " })));
        return a.ch === "爷爷 改主意" && b.ch.length === 20 && /^\d{6}$/.test(c.cd) && d.ch === undefined && d.cd === undefined;
      })());
      ok("P119 「改过」不进号：加不加 ch，号都一样（号是同一批名字与勾选，改主意没换名字）", (() => {
        const base = { s: "陈", d: "x", r: 1, n: 3, t: [{ n: "甲" }, { n: "乙" }], k: ["k_st"] };
        const a = APP.tieParse(APP.tieCode(Object.assign({}, base)));
        const b = APP.tieParse(APP.tieCode(Object.assign({}, base, { ch: "爷爷改主意", cd: "261224" })));
        return APP.tieNo(a) === APP.tieNo(b);
      })());
      ok("P119 纸上有「后来改过」这一行：带 ch 印出那句话、不带留手写三格（55 份里 3 份带）", (() => {
        const C = JSON.parse(fs.readFileSync("work/p110/cases.json", "utf8"));
        const P = JSON.parse(fs.readFileSync("work/p109/pages_handoff.json", "utf8"));
        return C.filter(c => c.chg).length === 3 && P.n === C.length && P.worstPages === 1;
      })());
      ok("P119 页面有「改过」入口与橙条，并且说明「改的是主意，不是数」", (() => {
        const T = fs.readFileSync("web/tie.html", "utf8");
        return T.includes('id="chgGo"') && T.includes('id="chg"') && T.includes("改的是主意，不是数") &&
          /\.card \.chg\{/.test(T);
      })());
      ok("P117 页面也劝重打：旧码那条说「现在就该重打」，且页面不再出现「就别再拿它比了」", (() => {
        const T = fs.readFileSync("web/tie.html", "utf8");
        return T.includes("现在就该重打") && T.includes("数会跟上今天") &&
          (T.match(/现在就该重打/g) || []).length >= 2;
      })());
      ok("P117 页面码龄条有样式（上一版只有文字没有 CSS，肉眼在页面上看不见）", (() => {
        const T = fs.readFileSync("web/tie.html", "utf8");
        return /\.card \.age\{[^}]*display:none/.test(T) && /\.card \.age\.old\{[^}]*#fdf0ee/.test(T);
      })());
      ok("P116 体检 52 份：带 w 的印出该词、不带的留白且写「不填也行」，全 1 页、码都能读回", (() => {
        const P = JSON.parse(fs.readFileSync("work/p109/pages_handoff.json", "utf8"));
        const R = JSON.parse(fs.readFileSync("work/p110/scan_result.json", "utf8"));
        return P.n >= 52 && P.worstPages === 1 && P.n === R.n && R.ok300 === R.n && R.ok150 === R.n;
      })());
      ok("P115 tieSrc 的源码单独在沙箱里跑，算号不抛错且与 APP.tieNo 同值（真执行，不靠字符串匹配）", (() => {
        const vm = require("vm");
        const ctx = {}; vm.createContext(ctx);
        vm.runInContext(APP.tieSrc() + "\nthis.__no = tieNo;", ctx);
        const b = { s: "李", d: "2026年12月21日 10:50", r: 2, n: 3,
                    t: [{ n: "琳菡" }, { n: "柔玉" }], k: ["k_st", "k_ph"], f: "小王", rd: 3, x: "261224" };
        return ctx.__no(b) === APP.tieNo(b) && /^[0-9A-Z]{4}$/.test(ctx.__no(b));
      })());
      ok("P115 tieSrc 外带的每个函数都不引用外部常量（上一轮就是这条把 49 份纸打成了白纸）", (() => {
        const src = APP.tieSrc();
        return src.indexOf("function tieNo") > 0 && src.indexOf("const NB = \"0123456789ABCDEFGHJKMNPQRSTVWXYZ\"") > 0 &&
               src.indexOf("TIE_NB") < 0;
      })());
      ok("P114 体检 49 份里 9 份续页（含 2 份第 3 轮、1 份第 6 轮），全 1 页且码都能读回", (() => {
        const P = JSON.parse(fs.readFileSync("work/p109/pages_handoff.json", "utf8"));
        const R = JSON.parse(fs.readFileSync("work/p110/scan_result.json", "utf8"));
        return P.n >= 49 && P.roundN >= 9 && P.worstPages === 1 && P.n === R.n && R.ok300 === R.n && R.ok150 === R.n;
      })());
      ok("P113 体检里 6 份续页纸都出现轮次与两栏、其余纸都没有，且仍全 1 页", (() => {
        const P = JSON.parse(fs.readFileSync("work/p109/pages_handoff.json", "utf8"));
        const R = JSON.parse(fs.readFileSync("work/p110/scan_result.json", "utf8"));
        return P.roundN >= 6 && P.n === R.n && R.ok300 === R.n && R.ok150 === R.n;
      })());
      ok("P111 一半的纸带名字、一半不带，两种都 1 页且码都能读回", (() => {
        const P = JSON.parse(fs.readFileSync("work/p109/pages_handoff.json", "utf8"));
        const R = JSON.parse(fs.readFileSync("work/p110/scan_result.json", "utf8"));
        return P.namedN >= 16 && P.plainN >= 4 && P.worstPages === 1 && P.perMod >= 0.33 && R.ok300 === R.n;
      })());
      /* ---- P112：双时标 ---- */
      ok("P112 纸上同时印「这张纸打于」和「码 X 签」（两个时标，不只一个）", (() => {
        const TH = fs.readFileSync("web/tie.html", "utf8");
        return TH.indexOf("这张纸打于 ' + stamp") > 0 && TH.indexOf("'　·　码 ' + signed + ' 签'") > 0;
      })());
      ok("P112 码比纸老 7 天以上，纸上自己说出来（P117 起改由常驻「寿命」行变红承担，黄条已删）", (() => {
        const TH = fs.readFileSync("web/tie.html", "utf8");
        return TH.indexOf("days > TIE_STALE_DAYS") > 0 && TH.indexOf("现在就该重打") > 0 &&
               TH.indexOf("注意这张纸的时间") < 0;
      })());
      ok("P112 抽了 4 份旧码纸，且它们真的有提示、新码纸没有", (() => {
        const P = JSON.parse(fs.readFileSync("work/p109/pages_handoff.json", "utf8"));
        return P.staleN === 4 && P.worstPages === 1;
      })());
      ok("P109 体检的勾选项来自卡的 data-k，不是手写", fs.readFileSync("work/p109/print_handoff.js", "utf8").indexOf("data-k") > 0);
      /* ---- P108：码的寿命 ---- */
      ok("P108 签发时自动钉今天的日期（调用方不用改）", (() => {
        const b = APP.tieParse(_cd);
        return /^\d{6}$/.test(b.x) && APP._tieDays(b.x) === 0;
      })());
      ok("P108 码龄按日历天算，不是按毫秒", (() => {
        const d = new Date(), p = n => ("0" + n).slice(-2);
        const ago = (n) => { const t = new Date(d.getFullYear(), d.getMonth(), d.getDate() - n);
          return String(t.getFullYear()).slice(2) + p(t.getMonth() + 1) + p(t.getDate()); };
        return APP._tieDays(ago(30)) === 30 && APP._tieDays(ago(0)) === 0 && APP._tieDays("bad") === null;
      })());
      ok("P108 1.98 及更早的无日期码照样能打开（不为新字段把旧码废掉）", (() => {
        const b = Object.assign({}, APP.tieParse(_cd)); delete b.x;
        return !!APP.tieParse(APP.tieCode(b)) && APP.tieParse(_cd) !== null;
      })());
      ok("P108 只读页：7 天内不打扰、超过 7 天才说「它旧了」", (() => {
        const TH = fs.readFileSync("web/tie.html", "utf8");
        return TH.indexOf("TIE_STALE_DAYS") > 0 && TH.indexOf("它没坏，只是旧了") > 0
          && TH.indexOf("days <= TIE_STALE_DAYS") > 0;
      })());
      ok("P108 同版本不说「引擎改过」（那是把判据写成默认值）", (() => {
        const TH = fs.readFileSync("web/tie.html", "utf8");
        return TH.indexOf("p.v === VER") > 0 && TH.indexOf("引擎还是同一个版本") > 0;
      })());
      ok("P108 无日期 / 未来日期 都给「不知道多旧」的话，不假装知道", (() => {
        const TH = fs.readFileSync("web/tie.html", "utf8");
        return TH.indexOf("没带签发日期") > 0 && TH.indexOf("在今天之后") > 0;
      })());
      ok("P108 码长仍 <= 700（多六位日期也不该变长到发不出去）", _cd.length <= 700 || APP.tieCode(APP.tieParse(_cd)).length <= 700);
      ok("P107 同名/年这一行用的是名字层区间（不再是三格全同的姓氏基准）", (() => {
        const R = APP.tieRows(_l7, _k7, { surname: "李" });
        const r = R.rows.find(x => x.label === "同名/年");
        return !!r && (r.same === false ? new Set(r.short).size > 1 : r.same === true);
      })());
      ok("P95 记了多少条坑与 CSV 现算一致", APP.pitCount() === 15 && APP.pitCount() > 0);
      ok("P95 前两字命中：毕坚毅 撞上「毕坚＝不坚」", APP.knownPit("毕", "坚毅").rhs === "不坚");
      // P96：吴广德/吴好缇 是《九品芝麻官》角色名（报道引来解释机制，不是避讳建议），已移出判定集
      ok("P96 电影角色不当坑：吴广德 不命中", APP.knownPit("吴", "广德") === "");
      ok("P96 补进来的 A 级：吴刚 撞上「唔刚强」", APP.knownPit("吴", "刚").rhs.indexOf("刚强") >= 0);
      // 边界守卫：这个名字要第 3 个音节才成话，前两字判不出来——必须不命中，别假装抓到
      ok("P95 边界：吴广 不命中（坑在第三音节）", APP.knownPit("吴", "广") === "");
      ok("P95 只记了姓本身的不算名字的坑（米＝咪）", APP.knownPit("米", "小") === "");
      ok("P95 姓不在表里恒为空", APP.knownPit("陈", "志远") === "");
      const L = [{ given: "坚毅", cantHit: [] }, { given: "志远", cantHit: [] }];
      ok("P95 汇总说清撞了几个", APP.dialBlind(L, "毕", 0.05).pit === 1
        && APP.blindText(L, "毕", 0.05).indexOf("1 个") > 0);
      ok("P95 没撞上时给「坑只有 15 条」的边界", APP.blindText(L, "吴", 0.05).indexOf("总共只有 15 条") > 0);
      ok("P95 报告卡片有「已知坑」一行", fs.readFileSync("web/report.js", "utf8").indexOf("APP.knownPit") > 0
        && fs.readFileSync("web/report.js", "utf8").indexOf("已知坑：") > 0);
    }
  }
  /* P169 渲染真跑：上面全是文本/静态断言，看不见「页面 SyntaxError 白屏」和「CSS 少括号把按钮撑大」。
     这一项真开 chromium、真点一次「开始起名」，桌面 1420 与手机 390 各一遍。
     退出码 3 表示环境里没有 chromium/puppeteer——那算「跳过」，会明确打印，不算通过。
     SMOKE_FAST=1 可跳过（只做纯静态断言）。 */
  if (process.env.SMOKE_FAST === "1") {
    console.log("  — 跳过渲染真跑（SMOKE_FAST=1）");
  } else {
    const rr = require("child_process").spawnSync(process.execPath,
      ["work/p30/render_check.js"], { stdio: "inherit", timeout: 1200000 });
    if (rr.status === 0) console.log("  ✓ 渲染真跑通过（桌面 1420＋手机 390 各真点一次，明细见上）");
    else if (rr.status === 3) console.log("  — 跳过渲染真跑（这台环境没有 chromium，没跑不等于通过）");
    else { console.log("  ✗ 渲染真跑未通过（退出码 " + rr.status + "）"); fail++; }
  }
  console.log(fail ? "\n有 " + fail + " 项未通过" : "\n冒烟通过");
  process.exit(fail ? 1 : 0);
})();
