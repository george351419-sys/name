/* 起名报告：一页自包含 HTML（可打印成 PDF、可直接发给家人），以及「只读报告链接」所需的数据编解码。
 * 不依赖任何外部资源，图片/字体都用系统字体，双击即可打开；手机窄屏也能读。
 *
 * 对外接口：
 *   REPORT.CSS                 报告样式（字符串）
 *   REPORT.body(ctx)           报告正文 HTML（不含 <html>，给在线只读页复用）
 *   REPORT.build(ctx)          完整单文件 HTML（离线发家人）
 *   REPORT.link(ctx)           生成只读报告页链接（数据压进 URL#，返回 Promise<string>）
 *   REPORT.SHARE_BASE          只读页地址前缀
 *   REPORT.unpack(hashstr)     只读页里用：把 #r=… 解回 ctx 需要的设备
 */
(function (global) {
  const TASTE = ["", "弱", "偏冷", "稳妥", "雅", "极雅"];
  const TIER = { S: "精挑", A: "可用", B: "慎用" };
  const CONF = { A: "A 说文本义明确", B: "B 通行字书本义明确", C: "C 仅常用义可推", D: "D 弃权" };
  // P63：分享链接必须落在「只读报告页」上，不是生成页——生成页要等 Pyodide，手机上只会卡在「正在准备计算内核…」
  /* P138：分享链接原来指向老站 naming-report/share.html，而老站停在 v2.19.0 —— 等于
     每分享一次，收到的人看到的都是一份「两字同补」「复姓音韵」全都没有的旧报告。
     新站 name/share.html 的脚本走 CDN tag、跟着发版走，所以把链接改到新站。 */
  const SHARE_BASE = "https://george351419-sys.github.io/name/share.html";
  const CAL_URL = "https://george351419-sys.github.io/naming-report/caliber.html";   // P67 口径页
  const CRED_URL = "https://george351419-sys.github.io/naming-report/cred.html";   // P80 字段可信度卡

  function fmtDup(v) {
    if (v == null) return "—";
    return v < 0.1 ? "<0.1" : v < 10 ? v.toFixed(1) : String(Math.round(v));
  }

  /* P33 分年代双口径：把候选的官方口径说明写成一句话 */
  function residAnc(s, sur) {
    if (s.anc) return s.anc;
    if (typeof APP !== "undefined" && APP.anchorOf) {
      const g = String(s.given || "");
      return APP.anchorOf(sur || "", g[0], g[1] || "");
    }
    return null;
  }

  function sageTxt(s) {
    let sa = s.sage;
    if (!sa && typeof APP !== "undefined" && APP.soundAgeOf) sa = APP.soundAgeOf(s.given || "");
    if (!sa || !sa.hit) return "";
    const parts = (sa.per || []).filter(function (p) { return p.rank; })
      .map(function (p) { return p.ch + " 全龄第 " + p.rank + " 常用字"; });
    let t = "同音分年代：" + parts.join("、");
    if (sa.floor) t += "；同族「伟」全国单字名就有 " + (sa.floor / 10000).toFixed(1) + " 万人";
    return t + "——这些读音在上一代是超高频，真实同音名远多于上面的数（只提示，不并入估算）";
  }

  /* P35 同名区间：两把尺各开各的区间（人/年 vs 人），永不相加、不拼成假区间 */
  function fmtW(v) {
    if (v == null) return "—";
    if (v >= 10000) return (v / 10000).toFixed(1) + " 万";
    return v < 0.1 ? "<0.1" : (v < 10 ? v.toFixed(1) : String(Math.round(v)));
  }
  function isOne(s) {                                // P85：单字名（dupl 未校准；解包后 dupWhy 会丢，故兼看字数）
    return !!(s && (s.dupWhy || String(s.given || "").length < 2));
  }
  function ivOf(s, sur) {
    // P86：单字名不再是「不给数」，而是「q·U 假设口径」——区间宽，但每一项都能指着说清。
    // 分享码解包会丢掉 iv，所以这里必须能现算一份，不能只靠 s.iv。
    if (isOne(s)) {
      if (s && s.iv && s.iv.kind === "single") return s.iv;
      const g = String((s && s.given) || "");
      if (typeof APP !== "undefined" && APP.singleIv && g.length === 1) return APP.singleIv(sur || "", g, "");
      return null;
    }
    if (s && s.iv) return s.iv;
    if (typeof APP !== "undefined" && APP.ivOf) {
      const g = String((s && s.given) || "");
      return APP.ivOf(sur || "", g[0], g[1] || "");
    }
    return null;
  }
  function ivYr(s, sur) {
    const v = ivOf(s, sur);
    if (!v) return "";
    return fmtW(v.year[0]) + "—" + fmtW(v.year[1]) + " 人/年";
  }
  function fmtPair(a, b) {
    if (a >= 10000 && b >= 10000) return (a / 10000).toFixed(1) + "—" + (b / 10000).toFixed(1) + " 万人";
    return fmtW(a) + "—" + fmtW(b) + " 人";
  }
  function ivAll(s, sur) {
    const v = ivOf(s, sur);
    if (!v) return "缺数据";
    if (v.all) return "全国同名 " + fmtPair(v.all[0], v.all[1]) + "（" + (v.all_basis || "") + "）";
    if (v.kind === "aa_char") return "只知是老一代常用字、没有名字级人数 → 全龄尺不给上界";
    return "全龄尺不适用（未进任何官方榜）";
  }
  function ivTxt(s, sur) {
    const v = ivOf(s, sur);
    if (!v) return "";
    var t = "同名区间（P35）：同龄 " + ivYr(s, sur) + "（" + (v.year_basis || "") + "）；" + ivAll(s, sur);
    return t + "。两把尺单位不同，不相加、不拼成一个区间。";
  }

  /* P37 同音区间：池外同音字按「无证据字上界 0.08%」补成上界 */
  function sivOf(s, sur) {
    if (s && s.sIv) return s.sIv;
    if (typeof APP !== "undefined" && APP.soundRiskIv) {
      const g = String((s && s.given) || "");
      return APP.soundRiskIv(sur || "", g[0], g[1] || "");
    }
    return null;
  }
  function sivTxt(s, sur) {
    const v = sivOf(s, sur);
    if (!v) return "";
    var fam = (v.per || []).map(function (p) { return p.ch + " 的 " + p.syl + " 族池内 " + p.pool + "/" + p.all + " 字"; }).join("、");
    return "同音区间（P37）：" + fmtW(v.lo) + "—" + fmtW(v.hi) + " 人/年（×" + v.ratio.toFixed(2) + "）。下界只算名池同音字，上界把池外同音字按「无证据字上界 0.08%」全补进来（" + fam + "）；上界是规则允许的最大值，族越不完整它越宽。";
  }

  function ancTxt(s, sur) {
    const a = residAnc(s, sur);
    if (!a) return "未进任何官方榜，只按新生儿模型估";
    const per = fmtDup(s.dupChar != null ? s.dupChar : s.dup);
    if (a.kind === "nb") return "官方新生儿榜实测 " + fmtDup(a.perYear) + " 人/年";
    if (a.kind === "aa") return "老名字：全国同名约 " + (a.total / 10000).toFixed(1) + " 万人（全龄实测）；同龄口径 " + per + " 人/年 明显偏低";
    if (a.kind === "aa_rank") return "老名字：" + a.note + "第 " + a.rank + " 位，同档约 20—30 万人；同龄口径 " + per + " 人/年 不可当真";
    return "老一代常用字（" + a.chars.map(function (c) { return c[0] + " 第" + c[1] + " 位"; }).join("、") + "），官方无该名人数；同龄口径会低估";
  }

  /* P38 口径总表：与页面共用 DATA.caliber 这一份数据，不手写第二份 */
  /* P70 来源标记：四种标签，一个数字挂了什么标，就读作什么可信度 */
  const SRC_DEF = {
    core: ["core", "bazi_core 精算", "四柱、旺衰、格局、调候、喜用、置信都是 bazi_core 在浏览器里原样跑出来的（WebAssembly 里跑同一份 Python，与命令行同源同值）。算法是确定的；但结论本身可能是启发式——看报告开头第一条。"],
    stat: ["stat", "本项目统计表", "名池 1,223 字的人工标注：康熙/简体笔画、字义五行、义类、声调粤拼、常用度分层，加上官方榜单换算。表是人标的，会有个别错条；而且换口径会变（同一个字康熙 11 画、简体 8 画）。"],
    est:  ["est", "估算", "同名/年、同音/年、分年代区间。误差约 ±2—3 倍，只做量级提醒，不进总分。它是「大概这个量级」，不是「多少人」。"],
    cal:  ["calc", "算出来的分", "总分与各分项，由上面三类数据按公开权重加权得来（权重在「口径总表」里全列着）。换权重就变，不是名字本身的属性。"]
  };
  function srcTag(k) {
    const d = SRC_DEF[k] || ["", "", ""];
    const tip = d[1] + "：" + d[2];
    return '<sup class="src s-' + k + '" title="' + esc(tip) + '" data-t="' + esc(tip) + '">' + esc(d[0]) + "</sup>";
  }
  // P73 方言覆盖：数字随 data.js 走，不在文案里手写
  function coverTxt() {
    var c = (global.DATA && DATA.meta && DATA.meta.cover) || null;
    if (!c) return "";
    var pool = c.poolN || c.cantN;
    var none = (c.none || []).join("、");
    var ck = c.chk || null;
    var t = "粤语覆盖名池 " + c.cantN.toLocaleString() + "／" + pool.toLocaleString() + " 字（" + c.cantPct +
      "%），语料来自 " + (c.cantSrc === "unihan" ? "Unihan 字表"
        : (c.cantSrc && c.cantSrc.indexOf("汉典") >= 0 ? "Unihan 字表（主体）与汉典「广东话」栏（P166 新增字）" : c.cantSrc))
        + "的粤拼字段，不是方言词典；";
    if (ck && ck.rate != null) {
      t += "有值不等于对，所以我们定种子 " + ck.seed + " 抽 " + ck.n + " 字，逐个去汉典对读音：" + ck.ok +
        " 字一致（一致率 " + ck.rate + "%，其中 " + ck.multi + " 字是多音字、只命中其中之一）；";
    }
    var yk = c.yChk || null;
    if (yk && yk.rate != null) {
      t += "音韵路的中古声母另抽 " + yk.n + " 字核过：" + yk.ok + " 字完全一致" +
        (yk.diff ? "、" + yk.diff + " 字是轻唇归重唇的口径差异（五行不变）" : "") +
        (yk.bad ? "、" + yk.bad + " 字真不一致" : "、0 字真不一致") + "；";
    }
    return t + (none ? none + "覆盖 0%——" : "") +
      "讲" + (none ? "这几种话" : "其他方言") + "的家庭，这一项等于没查，不是没查出问题。";
  }

  /* P93 姓氏雷区：方言项查不出「姓＋名」连读的意思，这条把它明说。
     文案与示例都来自 data.js 的 surCant（= naming/data/sur_cant.csv），报告里不手写例子。 */
  function surTxt(surname) {
    var t = (typeof APP !== "undefined" && APP.surCantNote) ? APP.surCantNote(surname) : "";
    if (!t) return "";
    return "<b>姓氏本身也有雷——</b>" + t;
  }

  /* P94 把「方言没查的那一层」变成可数的（不再只是一句「这一层查不出」）。
     数与文案都来自 APP.dialBlind / APP.blindText，报告里不手写个数。
     放在候选表正上方：用户看名单时就该知道「这批名字有几个真踩在盲区上」。 */
  function blindLine(list, ctx) {
    if (!list || !list.length || !(typeof APP !== "undefined" && APP.blindText)) return "";
    var wd = (ctx && ctx.dialect != null) ? ctx.dialect : 0.05;
    var t = APP.blindText(list, (ctx && ctx.surname) || "", wd);
    if (!t) return "";
    var b = APP.dialBlind(list, (ctx && ctx.surname) || "", wd);
    var tone = (wd > 0 && !b.inTable) ? "note" : "note";
    var bar = wd > 0
      ? "粤语实查 <b>" + b.checked + "</b>／<b>" + b.total + "</b> 字"
      : "粤语实查 <b>0</b>／<b>" + b.total + "</b> 字（整项关闭）";
    return '<div class="' + tone + '" style="margin-bottom:8px">' +
      '<b>方言查了多少字：</b>' + bar + "。 " + t + "</div>";
  }

  /* P100：喜用那块也做成「一句话结论 + 可点开的依据 + 已知边界」。
     为什么：方言那一路做完了才看清——用户要的不是一个词（「喜用 水、火、土」），
     而是「凭什么」「换个时间会不会变」「这个结论有多硬」。三件事原来一件都没给。
     数据全部来自 KERNEL.analyze 的返回（sens 是在 Pyodide 里真排了三次盘），这里不编任何数。 */
  /* P101：一个字为什么算这个五行——三条路给的答案常常不一样，这里把三条都摊开，
     再说明为什么只认字义路。不摊开的话，「婉属土」就是一句没有出处的话，
     而整个五行打分（喜用权重 1.0／0.8／0.7）全压在这个值上。 */
  var WX_LU = { 1: "木", 2: "木", 3: "火", 4: "火", 5: "土", 6: "土", 7: "金", 8: "金", 9: "水", 0: "水" };
  function wxBasis(chars) {
    /* P166：这几个数（1,223／229／174／84.1%／A 525…）原来是写死的 P93 快照，扩池后全错。
       现在唯一来源是 data.js 的 meta.wx（由 p101/mkwx.py 的 stats() 现算后导出），
       report.js 一个数都不自己数——它没有「音韵众数覆盖」这种统计的实现。 */
    var WX = (global.DATA && DATA.meta && DATA.meta.wx) || {
      n: (global.DATA && DATA.chars || []).length, three: 0, same: 0, none: 0,
      syl: 0, sylMulti: 0, sylCov: 0, A: 0, B: 0, C: 0, D: 0, doubt: 0, tailN: 10
    };
    var WXN = String(WX.n).replace(/\B(?=(\d{3})+(?!\d))/g, ",");
    if (!chars || !chars.length) return "";
    var rows = [], anyDiff = false;
    chars.forEach(function (c) {
      var w = c.w || "无定向", mw = c.mw || "—", mn = c.mn || "—", vw = c.vw || "—";
      var set = {}; [w, mw, mn, vw].forEach(function (x) { if (x && x !== "—" && x !== "无定向") set[x] = 1; });
      if (Object.keys(set).length >= 3) anyDiff = true;
      rows.push('<tr><td><b>' + esc(c.c) + '</b> <span class="mini">' + esc(c.p || "") + '</span></td>' +
        '<td><b>' + esc(w) + '</b> <span class="mini">置信 ' + esc(c.g || "—") + '</span></td>' +
        '<td class="mini">' + esc(mw) + '（' + (c.kx == null ? "—" : c.kx) + ' 画）</td>' +
        '<td class="mini">' + esc(mn) + '（' + (c.cn == null ? "—" : c.cn) + ' 画）</td>' +
        '<td class="mini">' + esc(vw) + (c.v ? '（' + esc(c.v) + '）' : "") + '</td>' +
        '<td class="mini">' + esc(c.b || "—") + '</td></tr>');
    });
    return '<details style="margin:6px 0 2px"><summary style="cursor:pointer;font-size:11.5px;color:#133c9a">这些字的五行是怎么定的（三条路各给什么、为什么只认字义路）</summary>' +
      '<div class="tw" style="margin-top:6px"><table class="xv"><thead><tr>' +
      '<th>字</th><th>字义路（计分用）</th><th>字形路·康熙</th><th>字形路·简体</th><th>音韵路</th><th>字义依据</th>' +
      '</tr></thead><tbody>' + rows.join("") + '</tbody></table></div>' +
      '<div class="mini" style="margin-top:6px">' +
      '<b>只认字义路的理由，不是偏好：</b>' +
      '① <b>字形路（数理五行）不可能错，因为它没看字义</b>——它是「笔画尾数→五行」的机械映射（尾数 1/2 木、3/4 火、5/6 土、7/8 金、9/0 水）。' +
      '名池 ' + WXN + ' 字按康熙尾数只分 ' + WX.tailN + ' 组，每组五行恒定，无一例外；所以「和」是 8 画、必给金，跟它什么意思无关。' +
      '② <b>音韵路只作旁证</b>：它按中古五音配五行，' + WX.syl + ' 个读音里有 ' + WX.sylMulti + ' 个组内不唯一（同一个读音的字互相不一致），' +
      '组内众数只覆盖 ' + WX.sylCov + '%——当参考可以，当依据不够。' +
      '③ <b>只有字义路会说「不知道」</b>：名池 ' + WXN + ' 字里 ' + WX.none + ' 字标「无定向」（按中性 0.15 计、不占喜用额度），' +
      '而另外两路对每个字都给了确定值，一个「不知道」都没有。全给答案的那两路，是过度自信，不是更可靠。' +
      (anyDiff ? '<br>这几个字里就有三路给出三个不同五行的情形——不是谁算错了，是三条路的定义本来就不同。' : '') +
      '<br><b>边界：</b>字义路也不是终审。依据来自《说文》等字书的人工判读，置信 A ' + WX.A + '／B ' + WX.B + '／C ' + WX.C + '／D ' + WX.D + '，' +
      '其中 ' + WX.doubt + ' 条依据自己就带「？」或「存疑」；换一本字典或换一个流派，个别字会改判。所以它给的是「可复核的取舍」，不是「唯一正解」。' +
      (chars.some(function (c) { return c.w === "无定向"; })
        ? '<br><b>「无定向」是什么意思：</b>字义路对这个字<b>弃权</b>了——不是「属什么都行」，是我们判不出来（多半是女部情态、名号、美称这类没有物类本义的常用字）。' +
          '打分时按中性 0.15 计，<b>不拿它去凑喜用</b>。这也是它和另外两路的区别：那两路从不说「不知道」。' : '') +
      '<br><a href="wx_basis.html">看全库 ' + WXN + ' 字的三路分布与统计（' + WX.three + ' 字三路给出三个不同五行）→</a></div></details>';
  }

  function xiyongBlock(prof) {
    if (!prof) return "";
    var esc0 = function (x) { return String(x == null ? "" : x); };
    var s = prof.sens || null;
    var rows = (s && s.rows) ? s.rows : [];
    var tbl = "";
    if (rows.length) {
      tbl = '<div style="overflow-x:auto;margin-top:6px"><table style="font-size:12px;border-collapse:collapse">' +
        '<thead><tr><th style="text-align:left;padding:3px 10px 3px 0">时点</th>' +
        '<th style="text-align:left;padding:3px 10px 3px 0">时刻</th>' +
        '<th style="text-align:left;padding:3px 10px 3px 0">四柱</th>' +
        '<th style="text-align:left;padding:3px 10px 3px 0">喜用（首席加粗）</th>' +
        '<th style="text-align:left;padding:3px 0">置信</th></tr></thead><tbody>' +
        rows.map(function (r) {
          var f = (r.favored || []).map(function (w, i) {
            return (w === r.primary) ? "<b>" + esc0(w) + "</b>" : esc0(w);
          }).join("、") || "—";
          return "<tr><td style='padding:3px 10px 3px 0'>" + esc0(r.label) + "</td>" +
            "<td style='padding:3px 10px 3px 0'>" + esc0(r.hhmm) + "</td>" +
            "<td style='padding:3px 10px 3px 0'>" + esc0(r.bazi) + "</td>" +
            "<td style='padding:3px 10px 3px 0'>" + f + "</td>" +
            "<td style='padding:3px 0'>" + (r.conf == null ? "—" : r.conf) + "</td></tr>";
        }).join("") + "</tbody></table></div>";
    }
    var verdict = "", vcolor = "#1f7a3f";
    if (s && s.setChanged) {
      var f0 = (rows[0].favored || []).join("、"), f2 = (rows[2].favored || []).join("、");
      verdict = "<b>差半小时，喜用就变了</b>：" + f0 + " → " + f2 +
        "。说明这个盘对时柱敏感——如果出生时间可能记错半小时，名字的五行取舍要重新想，不是换个字就能补。";
      vcolor = "#a2540a";
    } else if (s && s.leadChanged) {
      verdict = "集合没变，但 <b>首席变了</b>（" + (rows[0].primary || "—") + " → " + (rows[2].primary || "—") +
        "）：权重 1.0／0.8／0.7 会换位，候选排序跟着变，方向不变。";
      vcolor = "#a2540a";
    } else if (rows.length) {
      verdict = "<b>前后半小时喜用不变</b>——这个盘对时辰不敏感，出生时间记个大概也不影响方向。";
    }
    /* 置信掉下来这件事要说出来：用户看不出「0.85 → 0.60」意味着什么，得给他一句人话。 */
    if (rows.length >= 3 && rows[0].conf != null && rows[2].conf != null
        && Math.abs(rows[2].conf - rows[0].conf) >= 0.05) {
      verdict += "<br>顺带注意<b>置信在变</b>：" + rows[0].label + " " + rows[0].conf.toFixed(2) +
        " → " + rows[2].label + " " + rows[2].conf.toFixed(2) + "——系统自己也在说这个时辰它拿不准。";
    }
    var edge = (s && s.edgeInMin != null && s.edgeInMin <= 30)
      ? '<div style="color:#a2540a">你的出生时间离最近一次换时辰只有 <b>' + s.edgeInMin +
        ' 分钟</b>——再往后一点时柱就换了，这也是为什么上面要给你看三行。' + "</div>" : "";
    var sch = [];
    if ((prof.xiaoyongWangshuai || []).length) sch.push("旺衰派 → " + prof.xiaoyongWangshuai.join("、"));
    if ((prof.tiaohou || []).length) sch.push("调候用神 → " + prof.tiaohou.join("、") + "（给的是天干，起名按五行用）");
    if (prof.geju) sch.push("格局 → " + prof.geju + (prof.geStatus ? "（" + prof.geStatus + "）" : ""));
    if (prof.arbStatus) sch.push("三派仲裁 → " + prof.arbStatus + (prof.arbReason ? "（原因码 " + prof.arbReason + "）" : ""));
    return '<details class="cal" style="margin:8px 0 0"><summary style="cursor:pointer;font-size:13px;color:#133c9a">' +
      "为什么是这几个喜用（三派怎么说、前后半小时会不会变）</summary>" +
      '<div class="mini" style="margin:6px 0 4px;line-height:1.8">' +
      (sch.length ? sch.join("<br>") : "") +
      (sch.length ? "<br>" : "") +
      "<b>最终喜用：" + (prof.favored || []).join("、") + "</b>，置信 " + (prof.confidence != null ? prof.confidence.toFixed(2) : "—") +
      "，状态 <code>" + esc0(prof.status || "") + "</code>。" +
      '<div style="margin-top:6px"><b>最终喜用不是三派取交集</b>，而是把三维度的支持度按方向规则排一遍、取前三' +
      '（<code>direction_fusion</code>；源码自己的说明是「工程方向规则；扶抑分歧不等于已验证的结构失败」）' +
      '——所以它可能和单看旺衰派不一样，这不是矛盾，是加权之后的结果。' +
      (prof.arbStatus ? "仲裁本身<b>没闭合</b>（<code>" + esc0(prof.arbStatus) +
        (prof.arbReason ? "／" + esc0(prof.arbReason) : "") + "</code>），所以退到方向规则，只给方向、不给剂量。" : "") +
      "</div></div>" +
      (tbl ? "<div class='mini' style='margin:6px 0 2px'><b>把出生时间前后各挪 30 分钟，重排一次盘（下面三行是真排出来的，不是估的）：</b></div>" + tbl : "") +
      (verdict ? '<div class="mini" style="margin-top:6px;color:' + vcolor + '">' + verdict + "</div>" : "") +
      edge +
      '<div class="mini" style="margin-top:8px;color:#8b95a6;line-height:1.75">' +
      "<b>已知边界：</b>喜用是<b>方向</b>不是剂量——三派未闭合时（状态 != committed）给的是交集启发式，" +
      "只承诺「往哪边偏」，不承诺分数刻度；分数本身的误差带是 ±0.003，不改变名次。" +
      "调候用神是天干不是五行，所以它不直接进权重，只作为「这一盘冷不冷/燥不燥」的旁证。" +
      "</div></details>";
  }

  /* P98：把「本批撞没撞忌讳音」写在候选表正上方，用当前这批现算（不是引用 32 盘留档）。
     三种状态都要说：权重为 0（整项关）／这批 0 个（列出能撞的那几个字）／真撞了（点名）。 */
  function tabooLine(list, ctx) {
    if (!list || !list.length || !(typeof APP !== "undefined" && APP.tabooReach)) return "";
    var wd = (ctx && ctx.dialect != null) ? ctx.dialect : 0.05;
    var r = APP.tabooReach(list, wd);
    var pts = (50 * Number(wd)).toFixed(1);
    if (!(Number(wd) > 0)) {
      return '<div class="note" style="margin-bottom:8px"><b>撞忌讳音：</b>方言权重 <b>0</b>＝关，这批 ' +
        r.N + ' 个候选一个都没查——所以这里不是「查了没问题」，是<b>根本没查</b>。把滑杆往右拖就恢复。</div>';
    }
    if (!r.hits.length) {
      var bySyl = {};
      r.pool.forEach(function (p) { (bySyl[p.syl] = bySyl[p.syl] || []).push(p.ch); });
      var grp = Object.keys(bySyl).map(function (k) { return bySyl[k].join("") + "＝" + k; }).join("、");
      /* P99：把这 10 个字做成可点的——用户要判断「值不值得为避这个音换一个字」，
         需要看到它是什么层、雅度几分，而不是一个字数。 */
      var det = (typeof APP !== "undefined" && APP.tabooDetail) ? APP.tabooDetail() : [];
      var tbl = "";
      if (det.length) {
        var sN = det.filter(function (x) { return x.tier === "S"; });
        var td = "padding:3px 10px 3px 0;text-align:left";
        tbl = '<details style="margin-top:6px"><summary style="cursor:pointer;font-size:13px;color:#133c9a">' +
          '点开看这 ' + det.length + ' 个字：粤拼、同音于、库层与雅度</summary>' +
          '<div style="overflow-x:auto;margin-top:6px"><table style="font-size:12px;border-collapse:collapse">' +
          '<thead><tr><th style="' + td + '">字</th><th style="' + td + '">粤拼</th><th style="' + td + '">同音于</th>' +
          '<th style="' + td + '">库层·雅度</th><th style="' + td + '">字义五行</th><th style="' + td + '">字义</th></tr></thead><tbody>' +
          det.map(function (d) {
            /* 字义字段里带着内部判据编号（「无定向（P6）：…」「寅虎属木（P7）」），
               那是给核对用的，不该出现在给家长的表格里——统一抹掉，前面保留「无定向：」提示。 */
            var nt = String(d.note || "").replace(/<[^>]+>/g, "")
              .replace(/无定向（P\d+）：/g, "无定向：").replace(/（P\d+）/g, "").replace(/[（(]P\d+[）)]/g, "");
            if (nt.length > 18) nt = nt.slice(0, 18) + "…";
            return "<tr><td style='" + td + "'><b>" + esc(d.ch) + "</b></td>" +
              "<td style='" + td + "'>" + esc(d.syl) + "</td>" +
              "<td style='" + td + "'>" + esc(d.word) + "</td>" +
              "<td style='" + td + "'>" + esc(d.tier) + " · " + (d.taste == null ? "—" : d.taste + "/5") + "</td>" +
              "<td style='" + td + "'>" + esc(d.wx) + "</td>" +
              "<td style='" + td + "color:#667'>" + esc(nt) + "</td></tr>";
          }).join("") + "</tbody></table></div>" +
          '<div class="mini" style="margin-top:8px;color:#8b95a6;line-height:1.75">' +
          '「同音于」这一列是<b>同音字</b>，不是「一定会被那样理解」。有出处的只到 syu1：书→輸，' +
          '港人买书说「买赢」正是避这个音（香港文汇 2026-05-05）；fu2（苦）／gau2（狗）表里只记了同音字，' +
          '没记谁因此改过名。' +
          (sN.length ? "这 " + det.length + " 个字里有 <b>" + sN.length + "</b> 个是 S 层（" +
            sN.map(function (x) { return x.ch + " 雅度 " + x.taste; }).join("、") +
            "）——为避一个音换掉一个 S 层字，是取舍，不是必须。" : "") +
          "更细的逐条触达与撤档理由见 <code>dial_syll.html</code>。</div></details>";
      }
      return '<div class="note" style="margin-bottom:8px"><b>撞忌讳音：本批 ' + r.N + ' 个候选里 <b>0</b> 个。</b>' +
        '能撞的就名池这 <b>' + r.pool.length + '</b> 个字（' + grp + '）——不是我挑得巧，' +
        '是五行／性别／配额先把它们拦在外面了。撞一次扣 ' + pts + ' 分。' + tbl + '</div>';
    }
    var names = r.hits.slice(0, 5).map(function (h) { return h.name + '（' + h.hit.join("、") + '）'; }).join("、");
    return '<div class="warn" style="margin-bottom:8px"><b>撞忌讳音：本批 ' + r.N + ' 个候选里 <b>' + r.hits.length + '</b> 个。</b>' +
      names + (r.hits.length > 5 ? " 等" : "") + '，每个在方言项上扣 ' + pts + ' 分。不想看到它们：把方言权重拖到 0。</div>';
  }

  /* P80 字段可信度：把 P79 那张卡压成「离线也能读的四行」。
   * 为什么塞进产物：卡片留在站点上，用户要自己去找；一页纸发给家人时那条链根本点不开。
   * 可解释性必须跟着产物走——导出的 HTML 里就得有这几行字。
   * 所有数字取 DATA.meta.cover（导出时现算），本文件里不写字面量。 */
  function credLines(ctx) {
    /* P81：链接里带了生成当时的「口径快照」（ctx.cred）就用它——后面版本改了核对结论，
       不该把历史链接里的数字一起改掉；老链接（P81 之前发出的）没有快照，回落到当前 data.js。 */
    var c = (ctx && ctx.cred) || (global.DATA && DATA.meta && DATA.meta.cover) || null;
    if (!c) return [];
    var pool = c.poolN || c.cantN, L = [];
    var ck = c.chk || {}, yk = c.yChk || {}, cr = c.cred || {};
    L.push("核过的：" +
      "粤语读音 " + c.cantN.toLocaleString() + "／" + pool.toLocaleString() + " 字（" + c.cantPct + "%），抽 " +
      (ck.n || "?") + " 字比汉典「广东话」栏、一致 " + (ck.ok != null ? ck.ok : "?") + "；" +
      "中古声母抽 " + (yk.n || "?") + " 字、完全一致 " + (yk.ok != null ? yk.ok : "?") +
      (yk.diff ? "（另 " + yk.diff + " 字轻唇归重唇，五行不变）" : "") + "；" +
      "双值声母 " + (cr.dualN || "?") + " 字全查、真不一致 " + (cr.dualBad != null ? cr.dualBad : "?") + "。");
    L.push("没查的：" + ((c.none || []).join("、") || "其他方言") +
      "覆盖 0%——报告里不出现相关提示，因为根本没查，不是查了没问题。");
    L.push("没有外部标准的：字义五行、笔画（康熙/简体）、重名估算、顺口规则。" +
      "它们决定名字好不好，但没有一份公开标准能校对，所以本报告只把它们写成「本工具的口径」，不写成「事实」。");
    if (cr.impact != null) {
      L.push("最坏情况：音韵这一路若判错，三字名一个字翻转的分数影响上限约 " +
        Number(cr.impact).toFixed(4) + "（两字同翻约 " + (Number(cr.impact) * 2).toFixed(4) + "）。");
    }
    return L;
  }

  function credCard(ctx) {
    var L = credLines(ctx);
    if (!L.length) return "";
    var snap = !!(ctx && ctx.cred);
    var cur = (global.DATA && DATA.meta && DATA.meta.verb) || (global.DATA && DATA.meta && DATA.meta.ver) || "";
    var note = snap
      ? "这一份是链接里带的口径快照（生成时 " + esc((ctx.cred.v) || cur) + "），不是打开时现算的——后面版本改了结论，这份也不会跟着变。"
      : "这一份按当前版本的口径现算（老链接没带快照，只能如此）。";
    return '<h2>字段可信度：哪些能当真、哪些其实没查</h2><div class="card mini">' +
      '<div style="color:#5b6572;margin-bottom:6px">' + note + "</div>" +
      L.map(function (t) { return "<div>" + esc(t) + "</div>"; }).join("") +
      '<div style="margin-top:8px">逐字段的覆盖／核对／影响三列，见字段可信度卡：' +
      '<a href="' + CRED_URL + '">' + CRED_URL.replace(/^https?:\/\//, "") + "</a></div>" +
      '<div style="margin-top:4px;color:#8b95a6">上面这几行都是文字，离线打开也在；链接只是给想深究的人。</div></div>';
  }

  function srcTable() {
    const rows = ["core", "stat", "est", "cal"].map(function (k) {
      const d = SRC_DEF[k];
      return "<tr><td>" + srcTag(k) + "</td><td><b>" + esc(d[1]) + "</b></td><td>" + esc(d[2]) + "</td></tr>";
    }).join("");
    return '<h2>每个数字是谁说的</h2>' +
      '<div class="card mini" style="padding:4px 6px"><table class="srctab">' +
      "<thead><tr><th>标记</th><th>哪一类</th><th>含义与它的软处</th></tr></thead><tbody>" + rows + "</tbody></table></div>" +
      '<div class="mini" style="margin:-4px 0 4px">没有第五种。报告里没有一个数字来自「专家经验」或「感觉」：要么是 bazi_core 算的，要么是查表查的，要么是估的区间，要么是按权重加权算出来的分。四类混在一起看，就会把估算当成事实——这就是标它的原因。</div>';
  }
  function calTable() {
    const C = (typeof DATA !== "undefined" && DATA.caliber) || [];
    if (!C.length) return "";
    const rows = C.map(function (r) {
      return "<tr><td><b>" + esc(r.name) + "</b></td><td>" + esc(r.unit) + "</td><td>" + esc(r.ruler) +
        "</td><td>" + esc(r.lo) + "</td><td>" + esc(r.hi) + "</td><td>" + esc(r.use) + "</td></tr>";
    }).join("");
    return "<h2>口径总表（" + C.length + " 行）</h2><div class=\"card\"><div class=\"mini\" style=\"margin-bottom:6px\">" +
      "每个数字属于哪把尺、上下界怎么来、用在哪。凡写「只说明／不进分」的行，权重恒为 0——它们存在是为了让人看懂，不是为了算分。这一张表是唯一事实源，页面与报告同源。</div>" +
      "<div class=\"tw\"><table style=\"font-size:12px\"><thead><tr><th>数字</th><th>单位</th><th>属于哪把尺</th><th>下界怎么来</th><th>上界怎么来</th><th>用在哪</th></tr></thead><tbody>" +
      rows + "</tbody></table></div>" +
      // P67：报告是会被转发给家人的文件，一份 PDF/HTML 里说「这一张表是唯一事实源」，
      // 却指不到那份表，读者只能信我。这里给一个公开的、不用登录的口径页。
      "<div class=\"mini\" style=\"margin-top:10px\">这张表的网页版（不用登录、不用 JS，可直接打印）：" +
      "<a href=\"" + CAL_URL + "\">" + CAL_URL.replace(/^https?:\/\//, "") + "</a>" +
      "　—— 上面逐行写了单位、用哪把尺、上下界、权重和每条的边界。</div></div>";
  }

  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  }
  function bars(v, n) {
    const k = Math.round(Math.max(0, Math.min(1, v)) * n);
    return "●".repeat(k) + "○".repeat(n - k);
  }

  const CSS = `
:root{--ink:#1b2433;--sub:#5b6675;--line:#e3e8ef;--brand:#133c9a;--bg:#fff}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.7 -apple-system,"PingFang SC","Microsoft YaHei",serif}
.wrap{max-width:860px;margin:0 auto;padding:32px 22px 60px}
h1{font-size:24px;margin:0 0 4px}
.lead{color:var(--sub);font-size:13px;margin-bottom:22px}
/* P69 可信度标尺：三行小字，跟在推荐语下面，不抢主体 */
.cred{border:1px solid #e3e8ef;border-radius:10px;padding:11px 14px;margin:-6px 0 18px;background:#fcfdff}
.cred .ct{font-size:11.5px;letter-spacing:.14em;color:#5b6572;margin-bottom:7px}
.cred .chips{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:7px}
.chip{display:inline-block;font-size:11.5px;line-height:1.5;padding:2px 9px;border-radius:999px;border:1px solid transparent}
.chip.ok{background:#e7f6ec;color:#1f7a3f;border-color:#cfe9d8}
.chip.mid{background:#fdf3e3;color:#8a5410;border-color:#f0e0c4}
.chip.bad{background:#fdecea;color:#a12a1d;border-color:#f3cfca}
.cred .cv{font-size:12.5px;color:#2a3341;line-height:1.7}
/* P70 来源标记：每个数字后面挂一个小标签，说明它是谁算的 */
.src{display:inline-block;font:600 8.5px/1.4 ui-sans-serif,system-ui;padding:0 3px;border-radius:3px;vertical-align:2px;margin-left:3px;letter-spacing:.04em;cursor:help;border:1px solid transparent;white-space:nowrap}
.src.s-core{background:#e9f0fc;color:#2c5aa8;border-color:#cddcf5}
.src.s-stat{background:#e9f3eb;color:#3b7550;border-color:#cee4d4}
.src.s-est{background:#fdf3e1;color:#8f5c12;border-color:#f1dfb6}
.src.s-cal{background:#f2ecfa;color:#5c4390;border-color:#ded3f1}
.srctab{width:100%;border-collapse:collapse;font-size:12px}
.srctab th,.srctab td{border-bottom:1px solid #e8ecf2;padding:7px 9px;vertical-align:top;line-height:1.7}
.srctab th{font-weight:600;color:#3a4353;background:#f7f9fc;text-align:left;white-space:nowrap}
.srctab td:first-child{white-space:nowrap}
@media print{.srctab tr{page-break-inside:avoid}}
/* P62 报告顶部推荐语：给家人第一眼看的那三句 */
.rec{border:1px solid #cfd9ee;background:linear-gradient(180deg,#f5f8ff,#fff);border-radius:12px;padding:16px 18px;margin:0 0 18px;page-break-inside:avoid;break-inside:avoid}
.rec .top{font-size:12px;letter-spacing:.18em;color:var(--brand);margin-bottom:6px}
.rec .nm{font-size:26px;font-weight:700;letter-spacing:.04em;line-height:1.35}
.rec .nm .s{font-size:15px;color:var(--brand);margin-left:12px;font-variant-numeric:tabular-nums}
.rec .sy{font-size:13.5px;margin-top:8px;line-height:1.8}
.rec .cav{font-size:12px;color:#a2540a;margin-top:8px;line-height:1.7}
.rec .tail{font-size:12px;color:var(--sub);margin-top:8px}
h2{font-size:16px;margin:26px 0 10px;padding-bottom:6px;border-bottom:1px solid var(--line)}
.card{border:1px solid var(--line);border-radius:12px;padding:16px;margin-bottom:14px;page-break-inside:avoid;break-inside:avoid}
.kv{display:flex;flex-wrap:wrap;gap:6px 20px;font-size:13px;color:var(--sub)}
.kv b{color:var(--ink)}
.pill{display:inline-block;padding:1px 8px;border-radius:999px;font-size:12px;background:#eef2fb;color:var(--brand);margin-right:6px}
.tw{overflow-x:auto;-webkit-overflow-scrolling:touch}
table{width:100%;border-collapse:collapse;font-size:13px}
th,td{padding:7px 6px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
th{color:var(--sub);font-weight:600;font-size:12px}
.sc{font-variant-numeric:tabular-nums;color:var(--brand);font-weight:700}
td.po{font-variant-numeric:tabular-nums;white-space:nowrap;color:#3145a5;font-size:12px}
td.po.dim{color:#8b95a6}
th:nth-last-child(1):not(:first-child){white-space:nowrap}
.mini{font-size:12px;color:var(--sub);line-height:1.65}
.name{font-size:19px;font-weight:700;margin-bottom:8px}
.name span{margin-left:10px}
.why{margin-top:8px;font-size:13px}
.why div{padding:3px 0}
.tag{font-size:11px;padding:0 6px;border-radius:6px;background:#f1f4f9;color:var(--sub);margin-left:6px}
.foot{margin-top:28px;padding-top:14px;border-top:1px solid var(--line);font-size:12px;color:var(--sub)}
  .xv{font-size:12px;min-width:640px}
  .xv th,.xv td{padding:6px 8px;border-bottom:1px solid var(--line);text-align:left;white-space:nowrap}
  .xv th{font-weight:600;color:var(--sub);font-size:11.5px}
  .xv td .mini{font-size:10.5px;color:var(--sub)}
  .xv-wrap{page-break-inside:avoid}
@media (max-width:640px){
  .tw table.xv,.xv{min-width:0;font-size:11px;table-layout:fixed}
  .xv th,.xv td{padding:5px 4px;white-space:normal;word-break:break-all}
  .xv th:nth-child(4),.xv td:nth-child(4),.xv th:nth-child(5),.xv td:nth-child(5),
  .xv th:nth-child(7),.xv td:nth-child(7),.xv th:nth-child(9),.xv td:nth-child(9){display:none}
  .wrap{padding:18px 14px 44px}
  h1{font-size:20px}
  .lead{font-size:12px;line-height:1.6}
  h2{font-size:15px;margin-top:20px}
  .card{padding:12px;border-radius:10px}
  .name{font-size:17px}
  .kv{gap:4px 14px;font-size:12.5px}
  .tw table{min-width:480px}
  .cand{min-width:0!important}
  .cand thead{display:none}
  .cand tbody tr{display:flex;flex-wrap:wrap;align-items:baseline;padding:9px 0;border-bottom:1px solid var(--line)}
  .cand td{border:0;padding:0}
  .cand td:nth-child(1){width:22px;color:var(--sub);font-size:12px}
  .cand td:nth-child(2){flex:1;font-size:15px;white-space:nowrap}
  .cand td.rk{width:auto!important;min-width:52px!important;white-space:nowrap!important;font-size:12px}
  .cand td.po{order:3!important;font-size:11.5px;color:#3145a5;white-space:nowrap;border-top:1px dashed #f0f3f8;padding-top:4px;margin-top:4px;padding-right:10px}
  .cand td.po.dim{color:#8b95a6}
  /* 手机端：没多音字的那 51 行不要各留一条孤零零的「—」占一整行 */
  .cand td.po.na{display:none}
  .cand td:nth-child(7){font-size:15px;margin-left:6px;white-space:nowrap}
  .cand td:nth-child(3),.cand td:nth-child(4),.cand td:nth-child(5),.cand td:nth-child(6){order:3;font-size:11.5px;color:var(--sub);padding-right:10px;border-top:1px dashed #f0f3f8;padding-top:4px;margin-top:4px}
  .cand tbody tr::after{content:"";order:2;flex-basis:100%;height:0}
  .cmp{min-width:0!important;table-layout:fixed}
  .cmp th{font-weight:600}
  .cmp thead th{text-align:left}
  .cmp tbody th{color:var(--sub);font-weight:500;font-size:12px}
  .cmp td,.cmp th{word-break:break-all}
  .chr{min-width:0!important}
  .chr thead{display:none}
  .chr tbody tr{display:flex;flex-wrap:wrap;align-items:baseline;padding:9px 0;border-bottom:1px dashed var(--line)}
  .chr thead{display:none}
  .chr td{border:0;padding:0 8px 0 0;font-size:12px}
  .chr td:nth-child(1){font-size:17px;font-weight:700;min-width:24px}
  .chr td:nth-child(2){color:var(--sub);min-width:44px}
  .chr td:nth-child(3){font-weight:600}
  .chr td:nth-child(4),.chr td:nth-child(5),.chr td:nth-child(6),.chr td:nth-child(7){order:1;font-size:11px;color:var(--sub);padding-top:2px}
  .chr td:nth-child(4)::before{content:"证据 "}
  .chr td:nth-child(5)::before{content:"· "}
  .chr td:nth-child(6)::before{content:"· "}
  .chr td:nth-child(7)::before{content:"· "}
  .chr td:nth-child(8){order:9;flex-basis:100%;font-size:11.5px;line-height:1.55;color:var(--sub);padding-top:3px}
  .cand td:nth-child(3)::before{content:"五格 "}
  .cand td:nth-child(4)::before{content:"· 三才 "}
  .cand td:nth-child(5)::before{content:"· 调型 "}
  .cand td:nth-child(6)::before{content:"· 同名/年 "}
  .mini{font-size:11.5px}
  .why{font-size:12.5px}
}
@media print{body{font-size:12.5px}.wrap{padding:0 0 20px}h2{margin-top:16px}.card{border-color:#ddd}}`;

  /* P39 权重唯一事实源：页面/报告都不再手写 0.40、0.13 这些数，全部从 DATA.prop 算 */
  var _WP = (global.DATA && global.DATA.prop) || { element: 38, coverage: 14, taste: 13, phonetic: 12, quality: 7, shape: 7, rarity: 4, colloc: 5 };
  var _WS = (global.DATA && global.DATA.propSum) || 100;
  /* P139：表格里的「五格」列改指 NameEvaluation 那套（天=姓／人=名+字／地=第二字／总=姓+名+字+生肖），
     旧熊崎氏五格挪到逐名详情作对照——用户明确要求用的是这一套。 */
  function neWu(s) {
    const ne = s.shapeNE;
    if (!ne || ne.ok === false || !ne.pts) return null;
    const g = k => { const p = ne.pts.find(x => x.k === k); return p && p.v != null ? p.v : null; };
    const w = { tian: g("天格"), ren: g("人格"), di: g("地格"), zong: g("总格"), ling: g("灵格"), cai: g("财格"), ji: g("机缘宫") };
    return (w.tian == null || w.ren == null || w.di == null) ? null : w;   // 缺值就整列给「—」，不拿 undefined 冒充数
  }
  function neWuTxt(s, withZong) {
    const w = neWu(s);
    if (!w) return "<span class=\"mini\" style=\"color:#a2540a\">—</span>";
    return "<span class=\"mini\">" + w.tian + "/" + w.ren + "/" + w.di + (withZong ? "/" + w.zong : "") + "</span>";
  }
  /* P139：吉凶档 → 单字符码，分享码里只存这一位（中文串不能逐字拆） */
  function FT_CODE(f) { return ({ "大吉": "4", "吉": "3", "小吉": "2", "小凶": "1", "大凶": "0" })[f] || "0"; }
  function FT_TXT(c) { return ({ "4": "大吉", "3": "吉", "2": "小吉", "1": "小凶", "0": "大凶" })[String(c)] || "—"; }
  /* P139：五格·梅花一行的完整交代——七个能量点各自吉凶 + 梅花本/互/变三卦。
     不适用（单字名、缺笔画、没生辰）时把「为什么不算」直接说出来，不静默给 0。 */
  function nevTxt(s) {
    const ne = s.shapeNE;
    if (ne == null) return "";
    if (ne.ok === false) return `<div>字形（五格·梅花）：<span style="color:#a2540a">本次没算——${esc(ne.why)}。字形权重为 0 时不影响总分。</span></div>`;
    const pts = (ne.pts || []).map(p => `${esc(p.k)} <b>${p.v == null ? "—" : p.v}</b> ${FT_TXT(p.f)}`).join("　");
    const gh = String(ne.gzGua || "");
    const st = (ne.stages || []).map(g => `${esc(g.hex == null ? "卦名待补" : g.hex)} ${FT_TXT(g.f)}`).join("／");
    return `<div>字形（五格·梅花，NameEvaluation 口径）：${pts}　→ 能量 ${ne.energy.toFixed(3)}`
      + `　·　梅花：上${esc(gh[0] || "")}下${esc(gh[1] || "")} 动爻第 ${ne.moving} 爻，${st} → ${ne.plum.toFixed(3)}`
      + `　·　合计 ${ne.score.toFixed(3)}<span class="mini">（吉凶→分数换算 大吉1／吉0.8／小吉0.6／小凶0.4／凶0.2／大凶0 是本仓库补的，原仓库只给吉凶档；每个数字都是「这个字段的笔画数」直接查表，不是五行相生推的）</span></div>`;
  }
  /* P140：笔画带——这个名的 x（名＋字总笔画）在不在推荐带里。带子优先用生成页算好的（ctx.bandInfo），
     分享页没有就当场按姓名笔画 + 年柱生肖重算（与引擎 recommend() 同一份代码路径）。 */
  function bandStrokes(chs, mode, map) {
    const M = map || (global.APP && APP.MAP) || {};
    let sum = 0;
    for (const c of chs) {
      const m = M[c];
      if (!m) return null;
      const v = mode === "kx" ? (m._kx != null ? m._kx : m.kx) : (m._cn != null ? m._cn : m.cn);
      if (!v) return null;
      sum += v;
    }
    return sum;
  }
  function bandInfoOf(ctx) {
    if (ctx && ctx.bandInfo) return ctx.bandInfo;
    // P141：分享页只装了 data/app/report，没装 nameeval.js —— 带子直接取自分享码
    if (ctx && ctx.band && ctx.band.fromCode && (ctx.band.x || []).length) return ctx.band;
    if (!(global.NAME_EVAL && NAME_EVAL.recommend)) return null;
    const sur = (ctx && ctx.surname) || "";
    const zn = NAME_EVAL.zodiacOf(String((ctx && ctx.prof && ctx.prof.bazi) || "").split(/\s+/)[0]);
    const sSt = bandStrokes(Array.from(sur), (ctx && ctx.mode) || "kx", ctx && ctx.MAP);
    const rec = NAME_EVAL.recommend(sSt, zn);
    if (!rec.ok) return null;
    return { mode: ((ctx && ctx.band && ctx.band.mode) || "off"), x: rec.x, top3: rec.top3, recomputed: true };
  }
  /* ===== P147：拆分三轴的展开小表 =====
     数据来源两种：① 生成页 ctx.bandInfo.split（Python/JS 的 r2.detail 原样）；
     ② 分享码 bi.sp（压缩：每格 ×1000 存整数）。两者都缺就不画这张表，不猜。 */
  var REL_CODE = { "六合": "L", "半三合": "H", "半三会": "H", "拱会": "H", "同宫": "S", "冲": "C", "刑": "X", "害": "A" };
  var REL_TXT = { L: "六合 → 大吉 1.00", H: "半合 → 吉 0.80", S: "同宫 → 吉 0.80",
    C: "冲 → 大凶 0.00", X: "刑 → 大凶 0.00", A: "害 → 小凶 0.40", "": "无刑冲合害 → 按五行档" };
  var SH_CODE = { "吉": "G", "半吉半凶": "B", "凶": "X" };
  var SH_TXT = { G: "吉 1.00", B: "半吉半凶 0.50", X: "凶 0.00" };
  /* 注意：Python 端键是 dige_rel / plum_ab / plum_ab_stages，JS 端是 digeRel / plumAbStages
     且 JS 端没有 plum_ab 这个总分（要用 stage_score 平均）——两路都要认，否则表里三列全空。 */
  function keGxOf(stages) {
    var k = 0, g = 0, t = 0, n = 0;
    (stages || []).forEach(function (st) {
      /* JS 端 stage 对象是驼峰（keScore／gxScore／stageScore），Python 端是下划线，两套都认 */
      var ks = (st && (st.ke_score != null ? st.ke_score : st.keScore));
      if (ks == null) return;
      var gs = (st.gx_score != null ? st.gx_score : st.gxScore);
      var ts = (st.stage_score != null ? st.stage_score : st.stageScore);
      k += ks; g += (gs == null ? 0.5 : gs); t += (ts == null ? 0.5 : ts); n++;
    });
    return n ? [k / n, g / n, t / n] : [null, null, null];
  }
  function spPack(splits) {
    return (splits || []).map(function (sp) {
      var kg = keGxOf(sp.plum_ab_stages || sp.plumAbStages);
      var plum = (sp.plum_ab != null) ? sp.plum_ab : (kg[2] == null ? 0 : kg[2]);
      /* 关系串是「六合（化火）」这种带注解的长串，不能直接当键查（上一版就这么丢的） */
      var rel = sp.dige_rel || sp.digeRel || "";
      var rc = "";
      if (rel && rel !== "无") {
        if (rel.indexOf("六合") >= 0) rc = "L";
        else if (rel.indexOf("半三合") >= 0 || rel.indexOf("半三会") >= 0 || rel.indexOf("拱会") >= 0) rc = "H";
        else if (rel.indexOf("同宫") >= 0) rc = "S";
        else if (rel.indexOf("冲") >= 0) rc = "C";
        else if (rel.indexOf("刑") >= 0) rc = "X";
        else if (rel.indexOf("害") >= 0) rc = "A";
      }
      return [sp.a, sp.b, Math.round((sp.dige || 0) * 1000), rc,
        kg[0] == null ? null : Math.round(kg[0] * 1000),
        kg[1] == null ? null : Math.round(kg[1] * 1000),
        Math.round(plum * 1000),
        SH_CODE[(sp.shu81 && sp.shu81.grade) || ""] || "",
        Math.round((sp.score || 0) * 1000)];
    });
  }
  function splitGroups(ctx) {
    var bi = (ctx && ctx.bandInfo) || (ctx && ctx.band) || null;
    if (bi && bi.split && bi.split.length) {
      return bi.split.map(function (d) { return { x: d.x, rows: spPack(d.splits) }; });
    }
    if (bi && bi.sp && bi.sp.length) return bi.sp;
    return null;
  }
  function splitTbl(ctx) {
    var g = null;
    try { g = splitGroups(ctx); } catch (e) { return ""; }
    if (!g || !g.length) return "";
    var th = "padding:4px 6px;border-bottom:1px solid #e6e8ee;font-weight:600;white-space:nowrap";
    var td = "padding:3px 6px;border-bottom:1px solid #f0f1f5;white-space:nowrap";
    var body = "";
    g.forEach(function (grp) {
      var rows = grp.rows || [];
      var best = rows.length ? rows[0][8] : null;
      body += "<tr><td style=\"" + td + "font-weight:600\" rowspan=\"" + rows.length + "\">x＝" + grp.x + "</td>";
      rows.forEach(function (r, i) {
        if (i > 0) body += "<tr>";
        var dgWx = (r[2] >= 1000 ? "大吉 1.00" : r[2] >= 800 ? "吉 0.80" : r[2] >= 600 ? "小吉 0.60" : r[2] >= 400 ? "小凶 0.40" : r[2] >= 200 ? "凶 0.20" : "大凶 0.00");
        var dg = r[3] ? REL_TXT[r[3]] : ("无刑冲合害→五行 " + dgWx);
        var ke = r[4] == null ? "—" : (r[4] / 1000).toFixed(2);
        var gx = r[5] == null ? "—" : (r[5] / 1000).toFixed(2);
        var pl = (r[6] / 1000).toFixed(3);
        var sh = r[7] ? SH_TXT[r[7]] : "—";
        var sc = (r[8] / 1000).toFixed(3);
        var hi = (r[8] === best) ? "background:#fff8e8;font-weight:700" : "";
        body += "<td style=\"" + td + "\">名 " + r[0] + " ＋ 字 " + r[1] + "</td>"
          + "<td style=\"" + td + "\">" + dg + "</td>"
          + "<td style=\"" + td + "\">" + ke + "</td><td style=\"" + td + "\">" + gx + "</td>"
          + "<td style=\"" + td + "\">" + pl + "</td>"
          + "<td style=\"" + td + "\">" + sh + "</td>"
          + "<td style=\"" + td + hi + "\">" + sc + "</td></tr>";
      });
    });
    return "<details style=\"margin:8px 0 4px\"><summary style=\"cursor:pointer;color:#0b62c4;font-size:13px\">"
      + "展开「拆分三轴」明细（X 定住之后，每个「名／字」怎么拆、三轴各得多少）</summary>"
      + "<div style=\"overflow-x:auto;margin-top:6px\"><table style=\"border-collapse:collapse;font-size:12px\">"
      + "<thead><tr><th style=\"" + th + "\">X</th><th style=\"" + th + "\">拆分</th>"
      + "<th style=\"" + th + "\">地格档（占 0.25）</th><th style=\"" + th + "\">三卦生克<br><span style=\"font-weight:400;color:#8b95a6\">梅花内占 7 成</span></th>"
      + "<th style=\"" + th + "\">三卦卦象<br><span style=\"font-weight:400;color:#8b95a6\">梅花内占 3 成</span></th><th style=\"" + th + "\">梅花合成<br><span style=\"font-weight:400;color:#8b95a6\">占 0.70</span></th>"
      + "<th style=\"" + th + "\">81 数理<br><span style=\"font-weight:400;color:#8b95a6\">占 0.05</span></th><th style=\"" + th + "\">拆分分</th></tr></thead>"
      + "<tbody>" + body + "</tbody></table></div>"
      + "<div class=\"mini\" style=\"color:#8b95a6;margin-top:4px\">读法：地格＝字（b）的笔画，"
      + "先看它与人格（＝X）的刑冲合害——六合判大吉、半合/同宫判吉、冲与刑判大凶、害判小凶，"
      + "都不占才退回五行生克五档；梅花分＝三卦（本/互/变）各 7 成生克＋3 成卦象再平均；"
      + "81 数理查的是地格数 b（>81 减 80 归位）；拆分分＝0.25×地格＋0.70×梅花＋0.05×81。"
      + "黄底那一行是这个 X 下的最优拆分。</div></details>";
  }
  function bandTxt(s, ctx) {
    const bi = bandInfoOf(ctx);
    if (!bi) return "";
    const cs = Array.from(s.given || "");
    const x = bandStrokes(cs, (ctx && ctx.mode) || "kx", ctx && ctx.MAP);
    /* P144：带子细化到「名 a ／ 字 b」之后，只报总和 x 会自相矛盾（宇泽 6+17=23，而旧带写 17、5）。
       有笔画对就按对判、按对写；没有（老分享码）才退回总和口径。 */
    const mk = (ctx && ctx.mode) === "cn" ? "cn" : "kx";
    /* 单字笔画要按 bandStrokes 同一套取（先 _kx 再 kx）——只读页的 ctx.MAP 是精简副本，
       直接读 _kx 会全落 0，那行就印成「名 0 画＋字 0 画」。 */
    const stOf = ch => {
      const M = (ctx && ctx.MAP) || (global.APP && APP.MAP) || {};
      const m = M[ch] || ((global.APP && APP.CH) ? APP.CH[ch] : null);
      if (!m) return 0;
      const v = mk === "kx" ? (m._kx != null ? m._kx : m.kx) : (m._cn != null ? m._cn : m.cn);
      return v || 0;
    };
    const ab = cs.length >= 2 ? [stOf(cs[0]), stOf(cs[1])] : null;
    const hasPair = !!(bi.pairs && bi.pairs.length);
    const inb = hasPair && ab ? bi.pairs.some(p => p[0] === ab[0] && p[1] === ab[1]) : (x != null && (bi.x || []).indexOf(x) >= 0);
    const modeTxt = ({ off: "不干预", prefer: "带内优先", only: "只看带内" })[bi.mode] || "不干预";
    const pairTxt2 = hasPair ? `名 ${ab ? ab[0] : "—"} 画＋字 ${ab ? ab[1] : "—"} 画（合计 x＝${x == null ? "—" : x}）` : `x＝名＋字＝<b>${x == null ? "—" : x}</b>`;
    const bandList = hasPair ? bi.pairs.map(p => `名${p[0]}＋字${p[1]}`).join("、") : (bi.x || []).join("、");
    /* P147 修「旧分享链接的分数会变」：带子只有在码里冻结过（bi.x / bi.ps）才敢下「在/不在带内」的断语。
       老码没有冻结就现算，等于拿今天的算法去解释昨天的分数，看起来就像分数变了。 */
    const frozen = !!(bi.pairs && bi.pairs.length) || !!(bi.x && bi.x.length);
    const stale = !frozen;
    return `<div>笔画带（NameEvaluation 前半段：先扫 1—24 取总笔画，再拆成「名／字」各自笔画）：${pairTxt2}，`
      + (stale
        ? `<span style="color:#a2540a">这份链接生成于笔画带算法定型之前，带子没有随链接冻结，这里<b>不按现在的算法重算</b>（否则会显示一个与当初不同的结论）；分数与分项已冻结在链接里，不受影响</span>`
        : `${inb ? "落在推荐带" : "不在推荐带"}（带：${bandList}；本次取「${modeTxt}」）`)
      + `<span class="mini">X 层扫 1—12 时：份数与下面单名详情逐项一致（P181 起两层同一张表）——`
      + `人格／财格／灵格／总格／机缘宫与财帛宫／配偶／事业宫各算 1 份（后三个要父姓母姓，填了才进分母），`
      + `天格／长辈／异性缘／情人各 0.5 份，`
      + `再加一条九星吉凶轴占总分 0.2；X 定住之后各拆分按「地格 0.25（含刑冲合害）＋ 梅花 0.70（7 成生克、3 成卦象，四大难卦封顶）＋ 81 数理 0.05」比较；这一项上面那一层默认不参与排序，也不改主分</span>`
      + spanTxt(ctx) + `</div>` + splitTbl(ctx);
  }
  /* P142：带子宽不宽。数据取自 data.js 的名感层名单（与生成页、Python 三处同一份池子），
     分享页没有生成页那份缓存，现算一次（五十多万次加法，本地实测几十毫秒）。 */
  /* P144：按「名 a ／ 字 b」这一对报可达性（与页面同一函数 APP.pairSpan，口径完全一致）
     注意：本文件另有一个 P62 的 pairTxt(c, rival) 是「并列差值」文案，两个名字不能撞。 */
  function bandPairTxt(ctx) {
    if (!(typeof APP !== "undefined" && APP.pairSpan)) return "";
    const bi = bandInfoOf(ctx) || {};
    if (!bi.pairs || !bi.pairs.length) return "";
    let ps = null;
    try { ps = APP.pairSpan(bi.pairs, (ctx && ctx.mode) || "kx"); } catch (e) { return ""; }
    if (!ps || !ps.pairs || !ps.pairs.length) return "";
    const one = ps.pairs.map(p => `名${p.a}＋字${p.b} 有 <b>${p.n.toLocaleString("en-US")}</b> 组（${p.pct >= 0.01 ? p.pct + "%" : "＜0.01%"}）${p.thin ? "——几乎出不了名字" : ""}`).join("　·　");
    return `<div class="mini" style="color:#8b95a6">笔画对有多宽（名感层 T1/T2 可用字 ${ps.n} 个，两字组合 ${ps.total.toLocaleString("en-US")} 组）：${one}。</div>`;
  }
  function spanTxt(ctx) {
    if (!(typeof APP !== "undefined" && APP.spanOf && APP.bandPoints)) return "";
    let sp = null;
    try { sp = APP.bandPoints((bandInfoOf(ctx) || {}).x, (ctx && ctx.mode) || "kx"); } catch (e) { return ""; }
    if (!sp || !sp.points || !sp.points.length) return "";
    const one = sp.points.map(p => `x＝${p.x} 有 <b>${p.n.toLocaleString("en-US")}</b> 组（${p.pct >= 0.01 ? p.pct + "%" : "＜0.01%"}）${p.thin ? "——几乎出不了名字" : ""}`).join("　·　");
    return bandPairTxt(ctx) + `<div class="mini" style="color:#8b95a6">池子有多宽（名感层 T1/T2 可用字 ${sp.n} 个，两字组合 ${sp.total.toLocaleString("en-US")} 组）：${one}。纯组合数，不含五行／谐音／性别门槛——「只看带内」常常只剩一个笔画数，是池子就长这样。</div>`
      + funnelTxt(ctx);
  }
  /* P142b：带内试算。生成页那颗按钮的结果，原样跟着报告走一遍——
     只读页没有生成页的缓存，但这几步都是现算的（十六万组两两相加，本地几十毫秒）。 */
  function funnelTxt(ctx) {
    if (!(typeof APP !== "undefined" && APP.bandFunnel)) return "";
    const bi = bandInfoOf(ctx) || {};
    if (!bi.x || !ctx || !ctx.prof) return "";
    /* 老分享码没带五行权重（P142b 之前的码），中性权重会把五行门槛算成「一个都过不了」，
       那不是真实数据，宁可少说一层，也不印一个假 0。 */
    const hasW = !!(ctx.prof.weights && ctx.prof.weights["木"] !== undefined);
    let f = null;
    try {
      f = APP.bandFunnel(ctx.surname || "", ctx.prof, {
        sex: ctx.sex || "", mode: ctx.mode || "kx",
        dialect: (ctx.dialect != null ? ctx.dialect : 0.05),
        gate: hasW ? (ctx.gate || "auto") : "off"
      }, bi.x);
    } catch (e) { return ""; }
    if (!f) return "";
    const n = v => Number(v).toLocaleString("en-US");
    const hit = bi.hitPicked == null ? null : bi.hitPicked;
    /* P144：这条漏斗是按「名＋字总和 X」数的（P142b 的算法），带子细化到笔画对之后口径不同，
       所以在这一行前面把口径写明白，不让人拿它跟上一行的「名 a＋字 b」直接对。 */
    const scopeNote = (bi.pairs && bi.pairs.length)
      ? "（口径：按<b>总笔画和 X</b> 数，不是按上一行的「名/字笔画对」；对的分法见上一行）" : "";
    return `<div class="mini" style="color:#8b95a6">带内试算${scopeNote}（${bi.x.join("、")} 这${bi.x.length > 1 ? "几" : ""}个笔画和，一组两字、字序不计）：可用字 ${n(f.pool)} 个 → 按性别／避讳 ${n(f.sexed)} 个 → 带内组合 <b>${n(f.gated)}</b> 组 → ${hasW ? "过五行硬门槛 <b>" + n(f.elem) + "</b> 组" : "<span title=\"这条链接是 P142b 之前的分享码，没带五行权重\">五行门槛未随链接携带，这一层跳过</span>"} → 过姓氏连读谐音 <b>${n(f.homo)}</b> 组 → 过方言忌讳 <b>${n(f.tab)}</b> 组${hit == null ? "" : ` → 再按多样性配额取，本次进榜 <b>${hit}</b> 个`}。配额那一步是贪心排序的结果，不是再筛一遍，所以「组数」和「个数」不能直接相减。</div>`;
  }
  /* P139：字形（五格·梅花）退出固定配额，变成与方言并列的可调档。
     一句话记法：七项固定项 × (1 − 方言 − 字形)，方言、字形各占自己那一份。 */
  /* P174：五行契合也成了可调档（默认 0、最高 0.05），和字形、方言并排单列；
     其余六项 × (1 − 方言 − 字形 − 五行)。 */
  function wEff(k, wd, ws, we) {
    if (k === "element") return (we == null ? 0 : Number(we)) || 0;
    return (_WP[k] || 0) / _WS * (1 - (wd || 0) - (ws || 0) - ((we == null ? 0 : Number(we)) || 0));
  }
  function wLine(wd, dupW, dual, qz, ws, wx, we) {
    /* P144：家长按位指定五行时，「喜用覆盖」不计分，它那份按比例补给其余六项——
       权重行必须跟着变，否则页面上写着「喜用覆盖 0.07」，跟「不计分」那句话自相矛盾。 */
    var dropCov = !!(wx && ((wx[0] && wx[0].length) || (wx[1] && wx[1].length)));
    var _covShare = (_WP.coverage || 0) / _WS;
    var q = function (k) {
      if (dropCov && k === "coverage") return "0.00";
      var base = wEff(k, wd, ws, we);
      return (dropCov ? base / (1 - _covShare) : base).toFixed(2);
    };
    var sw = ws == null ? null : Number(ws);
    return "打分权重：" + "五行 " + q("element") + "／喜用覆盖 " + q("coverage") + "／雅度 " + q("taste")
      + "／顺口 " + q("phonetic") + "／字质 " + q("quality")
      + "／稀缺 " + q("rarity") + "／搭配 " + q("colloc") + "／粤语方言 " + wd.toFixed(2)
      /* 字形单独写：它是「用户可调档」，与七项固定比例不是一类东西。 */
      + "／字形（五格·梅花）" + (sw == null ? "<b>未记录</b>" : sw.toFixed(2) + (sw > 0 ? "" : "（不进分）"))
      + "／五行契合 " + ((we == null ? 0 : Number(we)) || 0).toFixed(2)
      + (((we == null ? 0 : Number(we)) || 0) > 0 ? "" : "（默认不进分）")
      /* P139：九项各自按两位小数显示，四舍五入后相加可能比 1.00 差 0.01—0.02（精确值恒为 1）。 */
      + "<span style=\"color:#8b95a6\">（各项两位小数，逐个四舍五入后合计可能与 1.00 差 0.01—0.02；精确值恒为 1.00）</span>"
      + (dual ? "　·　音韵路 V2.2 并表已开（旁证）" : "　·　音韵路并表已关")
      /* P144：家长按位指定五行时，「喜用覆盖」不再计分（它的份额按比例分给其余六项），必须写清楚 */
      + ((wx && (wx[0].length || wx[1].length))
        ? "　·　<b>五行由家长指定</b>（名1：" + (wx[0].length ? wx[0].join("／") : "不限")
          + "；名2：" + (wx[1].length ? wx[1].join("／") : "不限")
          + "）→ 「喜用覆盖」不计分，其份额按比例分给其余六项"
        : "")
      + (dupW ? "　·　爆款降权 −" + dupW.toFixed(2) + "（同名 5/年 起扣、200/年 扣满；按区间平均扣，不是按点值一刀切；<b>这一项已算进总分</b>，不是事后排序）"
              : "　·　爆款降权 关")
      + "　·　走忌门槛 " + GATE_TXT[gateOf()]
      + "　·　名额约束 " + (qz && (qz.radQ != null || qz.semQ != null)
        ? "同义类 ≤" + (qz.semQ || "不限") + "／同部首 ≤" + (qz.radQ || "不限")
        : "<b>未记录</b>（旧版分享码，生成时用的约束没带过来）")
      + (qz && qz.want ? "（要 " + qz.want + " 个，实出 " + qz.got + " 个）" : "")
      /* P138：两字同补三态随报告走——专榜的名字气质和通用榜完全不同（整批同部首），
         不写这一句，读者只会看到一串「海泽／浩泽／沐冬」以为系统只会取氵字。 */
      + "　·　两字同补 " + (qz && qz.both === "only"
        ? "<b>专榜</b>（两个字都取主用五行，部首配额已自动关掉）"
        : qz && qz.both === "allow" ? "允许（可以出「双补水」这类两个同属主用五行的名字）"
        : qz && qz.both === "off" ? "关（两个字不会同时落在主用五行）"
        : "<b>未记录</b>（旧版分享码）");
  }
  /* P47：门槛三态写进报告正文——以前它只是页面上的控件，报告里查不到「这次用的是哪一态」 */
  var GATE_TXT = { auto: "自动放宽（凑不够才放宽，放宽过的名单会标）", strict: "严格剔除（不出整名走忌的名）", off: "完全不筛（走忌的名字也上榜）" };
  var _gate = "auto";
  function gateOf() { return GATE_TXT[_gate] ? _gate : "auto"; }

  /* P47：爆款降权单独一行——为什么扣、扣多少、扣在什么口径上 */
  function dpLine(s, ctx) {
    var dp = (s.parts && s.parts.dupPen) || 0;
    var w = (ctx && ctx.dupW) || 0;
    var nm = ctx && ctx.dupMode === "sound" ? "同音" : "同名";
    var iv = null;
    try {
      iv = ctx && ctx.dupMode === "sound"
        ? (global.APP && s.sIv)
        : (s.iv || null);
    } catch (e) { iv = null; }
    var range = iv && iv.year ? fmtW(iv.year[0]) + "—" + fmtW(iv.year[1]) + " 人/年"
      : (iv && iv.lo != null ? fmtW(iv.lo) + "—" + fmtW(iv.hi) + " 人/年" : "—");
    if (!w) return '<div class="mini" style="color:#555">爆款降权：<b>已关闭</b>（滑杆 0）——这一项不参与总分。</div>';
    if (dp > 0) {
      return '<div class="mini" style="color:#a2540a">爆款降权 <b>−' + (dp < 0.001 ? "&lt;0.001" : dp.toFixed(3)) +
        '</b>：' + nm + ' ' + range + '，过了 5 人/年 的起扣线，按区间平均扣（不是按点值一刀切）。' +
        '这一笔<b>已经从总分里扣掉</b>，所以名次里已经含着它。</div>';
    }
    return '<div class="mini" style="color:#555">爆款降权 <b>0</b>：' + nm + ' ' + range + '，' +
      '连区间上界都没到 5 人/年的起扣线，不扣。</div>';
  }

  /* ---------- P61 差一条：第 1 名凭什么排第 1（逐项加权差，能原样加回总分差） ---------- */
  var PART_LB = {
    element: "五行契合", coverage: "喜用覆盖", phonetic: "顺口", quality: "字质", shape: "字形",
    taste: "雅度", rarity: "稀缺舒适", colloc: "搭配", dialect: "粤语不撞",
    neutral: "无定向字（罚）", dupPen: "爆款降权（罚）"
  };
  // 每一项在总分里的「实际得分额」＝权重×得分项。加起来必须等于总分，否则说明有一项没被拆开。
  function contribs(s, wd, ws, we) {
    var p = (s && s.parts) || {}, out = [];
    var w = Math.max(0, Math.min(0.2, wd == null ? 0.05 : wd));
    /* P144：字形默认 5% 进分后，「逐项相加回到总分」必须把字形那份也让出去，
       否则八项各乘 (1−方言) 的和会比总分多出 0.05×字形分，差一条就说不圆。 */
    var sw = Math.max(0, Math.min(0.2, ws == null ? 0.20 : ws));
    var ew = Math.max(0, Math.min(0.05, we == null ? 0 : we));
    ["element", "coverage", "phonetic", "quality", "shape", "taste", "rarity", "colloc"].forEach(function (k) {
      var t = (k === "colloc") ? (p.colloc == null ? 1 : p.colloc) : p[k];
      if (t == null) return;
      /* 字形不在这七项的 100 里（DATA.prop 只有 element/coverage/taste/phonetic/quality/rarity/colloc），
         它的权重就是用户那个滑杆本身，不能过 wEff，否则会被算成 0。 */
      out.push({ k: k, c: (k === "shape" ? sw : (k === "element" ? ew : wEff(k, w, sw, ew))) * t });
    });
    if (p.dialect != null) out.push({ k: "dialect", c: w * p.dialect });
    if (p.neutral != null) out.push({ k: "neutral", c: -0.10 * p.neutral });   // 引擎的中立惩罚，不进权重预算
    out.push({ k: "dupPen", c: -(p.dupPen || 0) });
    return out;
  }
  function _sg(v) {   // 带符号、三位小数；不到半个千分位就写 &lt;0.001，不假装有精度
    var a = Math.abs(v);
    if (a < 0.0005) return "0.000";
    return (v > 0 ? "+" : "−") + a.toFixed(3);
  }
  function diffCore(list, ctx) {
    if (!list || list.length < 2) return null;
    var a = list[0], b = list[1];
    var wd = (ctx && ctx.dialect != null) ? ctx.dialect : 0.05;
    var _ew = (ctx && ctx.elementW != null) ? ctx.elementW : 0;
    var ca = contribs(a, wd, (ctx && ctx.shapeW != null) ? ctx.shapeW : 0.20, _ew),
        cb = contribs(b, wd, (ctx && ctx.shapeW != null) ? ctx.shapeW : 0.20, _ew), mb = {};
    cb.forEach(function (x) { mb[x.k] = x.c; });
    var ds = ca.map(function (x) { return { k: x.k, d: x.c - (mb[x.k] == null ? x.c : mb[x.k]) }; })
      .filter(function (x) { return Math.abs(x.d) >= 0.0005; });
    var dt = a.total - b.total;
    var win = ds.filter(function (x) { return x.d > 0; }).sort(function (x, y) { return y.d - x.d; });
    var los = ds.filter(function (x) { return x.d < 0; }).sort(function (x, y) { return x.d - y.d; });
    var topW = win.slice(0, 2), topL = los.slice(0, 1);
    var used = 0; topW.concat(topL).forEach(function (x) { used += x.d; });
    return {
      a: a, b: b, dt: dt, ds: ds, win: win, los: los, topW: topW, topL: topL,
      rest: dt - used, restN: ds.length - topW.length - topL.length,
      tie: Math.abs(dt) < 0.0005, tiny: Math.abs(dt) < 0.003
    };
  }
  // P62：同一份差值，另给一句纯文本版（报告顶部的推荐语要用，不能塞折叠块）
  function pairTxt(c, rival) {
    if (!c) return "";
    var nmB = c.b.name || "";
    if (c.tie) return "与" + rival + " " + nmB + " 同分（" + c.a.total.toFixed(3) + "），名次只是枚举先后，不构成优劣。";
    var seg = [];
    if (c.topW.length) seg.push("赢在 " + c.topW.map(function (x) { return (PART_LB[x.k] || x.k) + " " + _sg(x.d); }).join("、"));
    if (c.topL.length) seg.push("输在 " + c.topL.map(function (x) { return (PART_LB[x.k] || x.k) + " " + _sg(x.d); }).join("、"));
    return "比" + rival + " " + nmB + (c.dt > 0 ? " 高 " : " 低 ") + Math.abs(c.dt).toFixed(3) + " 分"
      + (seg.length ? "：" + seg.join("；") : "")
      + (c.tiny ? "——这个差距比同名区间的误差还小，实际等于并列。" : "。");
  }
  function diffTxt(list, ctx) { return pairTxt(diffCore(list, ctx), "第 2 名"); }
  // 第 i 名跟上一名比（i=0 时就是 diffTxt）；卡上不用，留给以后「为什么不是第 3 名」这类问法
  function diffTxtAt(list, i, ctx) {
    if (!list || list.length < 2) return "";
    if (!i) return diffTxt(list, ctx);
    var c = diffCore([list[i], list[i - 1]], ctx);
    return c ? pairTxt(c, "第 " + i + " 名") : "";
  }
  function diffLine(list, ctx) {
    var c0 = diffCore(list, ctx);
    if (!c0) return "";
    var a = c0.a, b = c0.b, dt = c0.dt, ds = c0.ds;
    var win = c0.win, los = c0.los, topW = c0.topW, topL = c0.topL;
    var rest = c0.rest, restN = c0.restN;
    var nameA = a.name || "", nameB = b.name || "";
    // 同分：名次只是枚举先后，不构成优劣——这一句必须说出来
    if (c0.tie) {
      return '<div class="mini" style="margin:0 0 8px;color:#555">' + esc(nameA) + ' 与 ' + esc(nameB)
        + ' <b>同分</b>（' + a.total.toFixed(3) + '）：名次只是枚举先后，不构成优劣，别把这个顺序当结论。</div>';
    }
    function txt(x) { return '<b>' + (PART_LB[x.k] || x.k) + '</b> ' + _sg(x.d); }
    var seg = [];
    if (topW.length) seg.push("赢在 " + topW.map(txt).join("、"));
    if (topL.length) seg.push("输在 " + topL.map(txt).join("、"));
    if (restN > 0 && Math.abs(rest) >= 0.0005) seg.push("其余 " + restN + " 项净 " + _sg(rest));
    // 赢在「降权」= 对手那名字更爆款，这不是「我们的名字更好」，得单独点一句
    var note = [];
    if (win.concat(los).some(function (x) { return x.k === "dupPen"; })) {
      note.push('「爆款降权」这一项是扣「太常见」，它变了说明两个名字的重名量级不同，不代表哪个名字更好。');
    }
    if (win.some(function (x) { return x.k === "element"; })) {
      note.push('「五行契合」＝（喜用原始权重 + 1）／2，喜用 1.0 记 1.00、忌神 −1.0 记 0.00。');
    }
    return '<div class="mini" style="margin:0 0 8px;line-height:1.7;color:#33405a">'
      + '<b>第 1 vs 第 2</b>：' + esc(nameA) + ' 领先 ' + esc(nameB) + ' <b>' + dt.toFixed(3) + '</b> 分。'
      + (Math.abs(dt) < 0.003 ? '<b>这个差距比同名区间的误差还小，实际等于并列</b>——名次只是枚举先后。' : "")
      + (seg.length ? seg.join("；") + "。" : "两项差别都不到千分之一。")
      + '<details style="margin-top:4px"><summary style="cursor:pointer;font-size:11.5px;color:#133c9a">这些差是怎么加起来的（不是新算法）</summary>'
      + '<div style="margin-top:4px">每一项的实际得分额＝权重×得分项；两名的每一项相减，加起来就是 <b>' + dt.toFixed(3)
      + '</b>（分项留三位小数，末位可能差 0.001）——所以这只是在<b>拆同一个总分</b>给你看，没有引入任何新规则。'
      + (note.length ? note.join("") : "")
      + '差别在 0.003 这个量级时，本身就在同名区间（±2—3 倍）与降权口径的误差里：<b>名次只在同一版口径内成立</b>，别把它当精确排序。</div></details></div>';
  }
  /* ---------- P62 报告顶部：给家人第一眼看的三句推荐语 ---------- */
  function recBlock(list, ctx) {
    if (!list || !list.length) return "";
    var a = list[0], p = (a.parts || {}), sur = ctx.surname || "";
    var MAP = (global.APP && global.APP.MAP) || {};
    var chars = String(a.given || "").split("").map(function (c) { return MAP[c] || { c: c }; });
    var wxs = chars.map(function (c) { return "「" + c.c + "」" + (c.w || "无定向"); }).join("、");
    var toneTxt = (a.tones || []).join("-");
    var clTxt = (a.cl && a.cl.length) ? "有连读提示" : "无连读";
    // ivYr 自带「人/年」，没有区间时退回点值；两条路都统一成「数值 + 单位」再拼，避免出现「人/年 人/年」
    var dupTxt = ivYr(a, sur) || (fmtDup(a.dupChar != null ? a.dupChar : a.dup) + " 人/年");
    var lvl = (typeof APP !== "undefined" && APP.dupLevel)
      ? APP.dupLevel(a.dupChar != null ? a.dupChar : a.dup) : "";
    var fav = (ctx.prof && ctx.prof.favored || []).join("、") || "—";
    var s2 = "两字落 " + wxs + "，喜用是 " + fav + "，五行契合 <b>" + (p.element == null ? "—" : p.element.toFixed(2)) + "</b>" + srcTag("cal")
      + "（原始权重 " + (p.elementRaw == null ? (p.element == null ? "—" : (Math.round((p.element * 2 - 1) * 100) / 100)) : p.elementRaw) + "）；调型 <b>" + (toneTxt || "—") + "</b>、" + clTxt
      + "；同名 <b>" + dupTxt + "</b>" + (lvl ? "（" + lvl + "）" : "") + "。";
    // 真话：这里是「按当前口径分最高」，不是「最好的名字」；门槛/补位/并列都要摆在明面上
    var cav = [];
    if (a.belowGate) cav.push("⚠ 这一名整名平均原始权重 " + (p.elementRaw == null ? "—" : p.elementRaw) + " 低于 0.50（整名偏忌），是这一档<b>放宽门槛</b>之后才进来的——五行那一项本来就低分。");
    var weak = chars.filter(function (c) { return (c.l || "S") !== "S"; }).map(function (c) { return "「" + c.c + "」"; });
    if (weak.length) cav.push("⚠ 名内 " + weak.join("") + " 不在精挑 S 层（补位字），能看，但不算精挑。");
    if (list.length === 1) cav.push("这一档只出了 1 名，没有第 2 名可比。");
    return '<div class="rec">'
      + '<div class="top">推 荐 · 按这一版口径</div>'
      + '<div class="nm">' + esc(sur) + esc(a.given || "") + '<span class="s">' + a.total.toFixed(3) + '</span></div>'
      + '<div class="sy">① 这一版 ' + list.length + ' 名里，它的综合分最高。<br>'
      + '② ' + s2 + '<br>'
      + '③ ' + esc(diffTxt(list, ctx)) + '</div>'
      + (cav.length ? '<div class="cav">' + cav.join("<br>") + '</div>' : "")
      + '<div class="tail">推荐＝<b>按当前口径分最高</b>，不是「最好的名字」——顺口、字义好不好听、像不像自家人，笔在你们手上。'
      + '下面就是完整台账（命盘 → 候选 → 逐个分项 → 口径总表），想核对哪一条都能翻到。</div>'
      + '</div>';
  }

  /* P69 可信度标尺：把「这一份报告能信到什么程度」写成三行，不放在通用文档里。
     三件事都只吃这一次的 ctx，不引入新口径：
       ① 喜用的置信档（prof.confidence / status）——八字本身判得有多稳
       ② 这一版里有多少名是「补位」进来的（整名偏忌 / 名字里有非 S 层字）
       ③ 前三名的分差是否小于误差带（0.003，与页面「差一条」同一容忍）
     三条都黄时给「当参考」，有一条黄给「可以用但别挑名次」，全绿才说「可以用」。
     任何一条都不给「可信度高」这种绝对话——它只能说「这一次没那么脆」。 */
  function credBlock(list, ctx) {
    if (!list || !list.length) return "";
    var MAP = (global.APP && global.APP.MAP) || {};
    var p = ctx.prof || {};
    var conf = (p.confidence == null ? 0 : p.confidence);
    var status = p.status || "";
    var chips = [], warn = 0;

    // ① 喜用置信：先看仲裁状态，再看置信数。
    // 只有 status === "committed" 才代表三派仲裁闭合；其它（heuristic 等）是「按方向取舍」，
    // 这时置信数再高也不能标绿——第一版只看数字，把「0.85 + heuristic」判成了绿，自相矛盾。
    var closed = status === "committed";
    var c1;
    if (!closed && conf < 0.6) {
      c1 = '<span class="chip bad">喜用置信 ' + conf.toFixed(2) + "（" + esc(status || "未闭合") + "）· 八字本身判得不稳</span>";
    } else if (!closed) {
      c1 = '<span class="chip mid">喜用置信 ' + conf.toFixed(2) + "（" + esc(status || "未闭合") + "）· 仲裁未闭合，按方向取舍</span>";
    } else if (conf >= 0.8) {
      c1 = '<span class="chip ok">喜用置信 ' + conf.toFixed(2) + "（已闭合）</span>";
    } else if (conf >= 0.6) {
      c1 = '<span class="chip mid">喜用置信 ' + conf.toFixed(2) + "（已闭合）· 偏软</span>";
    } else {
      c1 = '<span class="chip bad">喜用置信 ' + conf.toFixed(2) + "（已闭合）· 八字本身判得不稳</span>";
    }
    if (!closed || conf < 0.8) warn++;

    // ② 补位
    // 只有「字库＝精挑 S」这一档，非 S 层字才算补位。用户主动选了 S＋A 或全库时，
    // 那是他自己的选择，不是补位——第一版没区分，选「全库」时会一片黄，属于误报。
    var below = 0, weakChars = {};
    var sOnly = ((ctx && ctx.tier) || "s") === "s";
    list.forEach(function (x) {
      if (x.belowGate) below++;
      if (!sOnly) return;
      String(x.given || "").split("").forEach(function (c) {
        var m = MAP[c];
        if (m && (m.l || "S") !== "S") weakChars[c] = 1;
      });
    });
    var nWeak = Object.keys(weakChars).length;
    var c2 = (below || nWeak)
      ? '<span class="chip mid">补位 ' + (below ? below + " 名整名偏忌" : "") + (below && nWeak ? "、" : "") +
        (nWeak ? nWeak + " 个字非 S 层" : "") + "</span>"
      : '<span class="chip ok">全是精挑 S 层，无补位</span>';
    if (below || nWeak) warn++;

    // ③ 前三名分差 vs 误差带
    var tol = 0.003;
    var gap = null;
    if (list.length >= 3) gap = list[0].total - list[2].total;
    else if (list.length === 2) gap = list[0].total - list[1].total;
    var c3;
    if (gap == null) c3 = '<span class="chip mid">只出了 ' + list.length + " 名，排不出前三</span>";
    else if (gap < tol) c3 = '<span class="chip mid">前' + (list.length >= 3 ? "三" : "两") + "名差 " + gap.toFixed(4) + " · 实际并列</span>";
    else c3 = '<span class="chip ok">前' + (list.length >= 3 ? "三" : "两") + "名差 " + gap.toFixed(3) + " · 排得开</span>";
    if (gap == null || gap < tol) warn++;

    var verdict = warn === 0
      ? "这一份<b>可以用</b>：喜用判得稳、名单没掺补位、前几名也排得开。"
      : (warn >= 3
        ? "这一份<b>当参考</b>：喜用偏软、名单里有补位、名次也排不开——三条同时不硬，别把排名当结论。"
        : "这一份<b>可以用，但别挑名次</b>：" +
          ((!closed || conf < 0.8) ? (closed ? "喜用本身偏软；" : "喜用仲裁未闭合；") : "") +
          ((below || nWeak) ? "名单里有补位字；" : "") + ((gap == null || gap < tol) ? "前几名差在误差里；" : "") +
          "把这三条读一遍再决定。");

    return '<div class="cred"><div class="ct">这份报告能信到什么程度</div><div class="chips">' +
      c1 + c2 + c3 + '</div><div class="cv">' + verdict + "</div></div>";
  }

  // P48：把「为什么只凑出这么几个」「为什么放宽了」写成可折叠的一段，数字全部来自 generate 的 stat
  function fmtK(n) { return (n || 0).toLocaleString("en-US"); }
  function whyBlock(st, strict, futile) {
    if (!st) return "";
    var rows = [];
    rows.push("引擎字库 1,324 字；下面这些数是本次按档位／性别／避讳筛过之后剩下的。");
    rows.push("字库漏斗：" + fmtK(st.all) + " 字名池 → 档位筛后 " + fmtK(st.tier) + " → 性别筛后 " + fmtK(st.sex)
      + " → 去避讳后 " + fmtK(st.avoid) + "；暖字集（喜用五行优先）" + fmtK(st.warm) + " 字"
      + (st.warmUsed ? "，本次用它组合" : "（不足 12 字，退回整池）") + "，实际参与 " + fmtK(st.used) + " 字");
    rows.push("枚举规模：" + fmtK(st.scanned) + " 组（有放回的两字排列）");
    rows.push("谐音踩雷先拦：−" + fmtK(st.homoBlocked) + " 组（陈道眉→倒霉 这类整名剔除）");
    if (st.gateMode !== "off") rows.push("整名走忌门槛再拦：−" + fmtK(st.gateBlocked) + " 组（整名平均原始权重低于 " + (st.gate > 0 ? st.gate : 0.5).toFixed(2) + "）");
    else rows.push("整名走忌门槛：已关闭（这一项不拦）");
    rows.push("进精算（完整打分）：" + fmtK(st.cands) + " 组（粗分排序后取前 1,200）");
    rows.push("多样性配额拦：" + fmtK(st.quotaBlocked) + " 组（同一字 ≤2 次、同部首 ≤4、同义类 ≤3）");
    rows.push("<b>最后留下 " + st.picked + " 名</b>，要了 " + st.want + " 名" + (st.picked < st.want ? "——<b>凑不满，不是出错</b>，是上面几道闸加起来只剩这么多。" : "。"));
    if (futile) {
      rows.push("<b>门槛放宽也没用</b>：把「整名走忌」门槛从 " + futile.gate.toFixed(2)
        + " 一路放到不筛，还是只有 " + futile.relaxedPicked + " 名（和严格口径的 " + futile.strictPicked + " 名一样）。"
        + "所以真正卡住名额的是<b>多样性配额</b>——同一字 ≤2 次、同部首 ≤4、同义类 ≤3；门槛在这一步之前就把低分对拦掉了，"
        + "但它们本来也排不进配额内。要更多选择，只能把配额调松（同部首 4→6、同义类 3→5）或换更宽的字库。");
    }
    var strictTxt = "";
    if (strict && strict.gate > 0) {
      strictTxt = "<div style=\"margin-top:6px;color:#a2540a\">放宽前那一遍（门槛 " + strict.gate.toFixed(2) + "）："
        + fmtK(strict.scanned) + " 组枚举，谐音拦 −" + fmtK(strict.homoBlocked) + "，走忌门槛拦 −" + fmtK(strict.gateBlocked)
        + "，能进精算的只有 " + fmtK(strict.cands) + " 组（要凑 " + strict.want + " 名就得放宽）。"
        + "所以名字里的「整名偏忌」标记，是这道闸放宽后才放进来的，五行那一项本来就是低分。</div>";
    }
    return '<details class="cal" style="margin:10px 0"><summary>这次为什么只凑出这么几个 / 为什么放宽了（点开看每道闸拦掉多少）</summary>'
      + '<div class="mini" style="margin-top:8px;line-height:1.7">' + rows.join("<br>") + strictTxt
      + '<div style="margin-top:6px;color:#666">这些数是本次运行当场数的，不是估计；换一个字库范围或配额，它们会整体变。</div></div></details>';
  }

  // P50：配额试算表——「配额放到多少能出几个」的实测结果（只在用户点过按钮后才有）
  function probeTable(pr, withBtn) {
    if (!pr || !pr.rows) return "";
    var cur = pr.current || {};
    var trs = pr.rows.map(function (r) {
      var mark = r.isCur ? ' style="background:#eef4ff;font-weight:600"' : "";
      var note = r.got >= pr.want ? "够名额"
        : (r.radMax >= 8 ? "同部首堆到 " + r.radMax + " 个，名字开始同质化" : "还差 " + (pr.want - r.got) + " 个");
      var act = withBtn && !r.isCur
        ? " <button class='probeUse' data-rq='" + r.radQ + "' data-sq='" + r.semQ + "' style='font-size:12px;padding:1px 6px;width:auto;min-width:0'>用这一档重排</button>"
        : "";
      return "<tr" + mark + "><td>" + esc(r.lb) + "（义类 ≤" + (r.semQ || "不限") + "／部首 ≤" + (r.radQ || "不限") + "）" + act + "</td>"
        + "<td class='sc'>" + r.got + "</td><td>" + (r.got >= pr.want ? "够" : "差 " + (pr.want - r.got)) + "</td>"
        + "<td>" + (r.isCur ? "当前这一版" : r.overlap + " 名") + "</td>"
        + "<td>" + r.radMax + "</td><td class='mini'>" + note + "</td></tr>";
    }).join("");
    return "<details class='cal' style='margin:10px 0' open><summary>配额放到多少能出几个（实测，不是估算）</summary>"
      + "<div class='mini' style='margin:8px 0 6px'>同一命盘、同一字库、同样要 " + pr.want + " 个，只换配额。当前是 "
      + "义类 ≤" + (cur.semQ || "不限") + "／部首 ≤" + (cur.radQ || "不限") + "，实测 " + cur.got + " 名。"
      + "</div>"
      + "<table class='tbl'><thead><tr><th>配额档</th><th>出几名</th><th>够不够</th><th>与当前名单重合</th><th>同部首最多重复</th><th>代价</th></tr></thead><tbody>"
      + trs + "</tbody></table>"
      + "<div class='mini' style='margin-top:6px;color:#666'>「不限」那行数字最漂亮，也是唯一要小心的：同部首重复到两位数，名字会看着像一串亲戚。谱系感是审美问题，不是算错——但界面上得让你先看见这个代价，再自己决定。</div>"
      + "<div class='mini' style='color:#666'>这组数字是当场跑出来的（每档重新枚举一遍），只描述本次命盘＋字库＋要几个；换盘就不同。</div></details>";
  }

  // P52：上一版对照（报告里是静态文字，不比页面上的按钮）
  function prevLine(ctx, list) {
    var pv = ctx && ctx.prev;
    if (!pv || !pv.given) return "";
    var qa = pv.quota || {}, qb = ctx.quota || {};
    var setB = {}; (list || []).forEach(function (x) { setB[x.given] = 1; });
    var keep = pv.given.filter(function (g) { return setB[g]; }).length;
    var qtxt = function (q) { return "义类 ≤" + (q.semQ || "不限") + "／部首 ≤" + (q.radQ || "不限"); };
    return '<div class="mini" style="margin-bottom:6px;color:#133c9a">对照上一版：配额 ' + qtxt(qa) + " 出 <b>" + pv.count
      + "</b> 名 → 这一版 " + qtxt(qb) + " 出 <b>" + (list || []).length + "</b> 名；两版重合 <b>" + keep
      + "</b> 名，旧版有 <b>" + (pv.count - keep) + "</b> 名掉出、新版多 <b>" + ((list || []).length - keep) + "</b> 名。</div>";
  }

  // P53：会话内对照清单（报告里是静态表，不带「清空」按钮）
  // P54：给清单每一行一句最短归因（为什么这一档只有这么多）——只用当场数出来的计数，不猜
  function fmtN(n) { return (n || 0).toLocaleString("en-US"); }
  function whyShort(r) {
    if (!r) return "";
    if (r.count >= (r.want || r.count)) return "够名额";
    var bits = [];
    if (r.quotaBlocked) bits.push("配额 " + fmtN(r.quotaBlocked));
    if (r.homoBlocked) bits.push("谐音 " + fmtN(r.homoBlocked));
    if (r.gateBlocked) bits.push("门槛 " + fmtN(r.gateBlocked));
    var main = "";
    if (r.quotaBlocked && r.quotaBlocked >= (r.homoBlocked || 0)) main = "卡在配额";
    else if (r.homoBlocked) main = "卡在谐音";
    else if (r.gateBlocked) main = "卡在走忌门槛";
    if (r.relaxed) main += "（放宽补 " + (r.relaxedIn || 0) + " 名）";
    if (r.futile) main += "；放宽无收益";
    return (main || "—") + (bits.length ? "：" + bits.join("／") : "");
  }

  // P56：清单从「配额的清单」升级成「配置的清单」——键＝配额＋参数指纹
  // P57：指纹补 dual（音韵路并表）与 dupMode（同字／同音）——这两项改了以前也会静默覆盖同一行
  function fpKey(p) {
    if (!p) return "-";
    // 旧版清单没记参数：两边都退回 "-"，才配得上（宁可说「未记录」，也不假装是默认参数）
    if (p.dl == null && p.dialect == null) return "-";
    var dl = p.dl != null ? p.dl : Math.round((p.dialect || 0) * 100);
    var dw = p.dw != null ? p.dw : Math.round((p.dupW || 0) * 100);
    var gt = p.gt || p.gate || "auto";
    var du = p.du != null ? p.du : (p.dual != null ? (p.dual ? 1 : 0) : null);
    var dm = p.dm || p.dupMode || "char";
    /* P138：两字同补也进指纹——它和方言／降权一样会换名单（专榜与通用榜零重合），
       不进指纹就会被静默覆盖在同一行里，那正是 P56 定的规矩要防的事。
       旧记录没有这个字段 → 记 "-"，不猜成 off。 */
    var bo = (p.both != null) ? p.both : (p.bo != null ? p.bo : "-");
    return dl + "|" + dw + "|" + gt + "|" + (du == null ? "-" : du) + "|" + dm + "|" + bo;
  }
  function fpShort(p) {   // 短标签，用在组标题后（省得标题太长）
    var parts = [];
    var gt = p.gt || p.gate || "auto";
    if (gt !== "auto") parts.push(({ strict: "门槛 严格", off: "门槛 不筛" })[gt] || ("门槛 " + gt));
    var du = p.du != null ? p.du : (p.dual != null ? (p.dual ? 1 : 0) : null);
    if (du === 0) parts.push("并表 关");
    var dm = p.dm || p.dupMode || "char";
    if (dm === "sound") parts.push("同名 含同音");
    var bo = (p.both != null) ? p.both : (p.bo != null ? p.bo : null);
    if (bo === "only") parts.push("两字同补 专榜");
    else if (bo === "allow") parts.push("两字同补 允许");
    return parts.length ? "・" + parts.join("・") : "";
  }
  function fpTxt(p) {
    if (!p) return "";
    if (p.dl == null && p.dialect == null) return "参数未记录（旧版清单）";
    var dl = p.dl != null ? p.dl : Math.round((p.dialect || 0) * 100);
    var dw = p.dw != null ? p.dw : Math.round((p.dupW || 0) * 100);
    var gt = p.gt || p.gate || "auto";
    var g = ({ auto: "自动放宽", strict: "严格剔除", off: "完全不筛" })[gt] || gt;
    var du = p.du != null ? p.du : (p.dual != null ? (p.dual ? 1 : 0) : null);
    var dm = p.dm || p.dupMode || "char";
    return "方言 " + dl + "%／降权 " + (dw ? "−" + (dw / 100).toFixed(2) : "关") + "／门槛 " + g
      + "／并表 " + (du === 0 ? "关" : "开") + "／同名 " + (dm === "sound" ? "含同音" : "只算同字")
      + (function () {
        var bo = (p.both != null) ? p.both : (p.bo != null ? p.bo : null);
        return bo === "only" ? "／两字同补 专榜" : bo === "allow" ? "／两字同补 允许" : "";
      })();
  }
  function fpDefault(p) {
    if (p.dl == null && p.dialect == null) return false;
    var dl = p.dl != null ? p.dl : Math.round((p.dialect || 0) * 100);
    var dw = p.dw != null ? p.dw : Math.round((p.dupW || 0) * 100);
    var gt = p.gt || p.gate || "auto";
    var du = p.du != null ? p.du : (p.dual != null ? (p.dual ? 1 : 0) : null);
    var dm = p.dm || p.dupMode || "char";
    var bo = (p.both != null) ? p.both : (p.bo != null ? p.bo : null);
    return dl === 5 && dw === 3 && gt === "auto" && du !== 0 && dm === "char" && (bo == null || bo === "off");
  }
  // 按指纹分组，保持第一次出现的顺序（同一组里的若干档＝同一个参数组合下改配额）
  function histGroups(h) {
    var out = [], map = {};
    (h || []).forEach(function (r) {
      var k = fpKey(r);
      // P138：bo 也要带进组，否则 fpShort／fpTxt／fpDefault 拿不到「两字同补」这一维，
      // 三个参数组会全写成「（默认）」、看起来像同一件事的三次重复。
      if (!map[k]) { map[k] = { key: k, dl: r.dl, dw: r.dw, gt: r.gt, du: r.du, dm: r.dm, bo: r.both || null, arch: !!r.arch, rows: [] }; out.push(map[k]); }
      map[k].rows.push(r);
    });
    out.forEach(function (g) { g.text = fpTxt(g); g.short = fpShort(g); g.dflt = fpDefault(g); });
    return out;
  }

  function histTable(h, cur, opt) {
    opt = opt || {};
    if (!h || !h.length) return "";
    var all = histGroups(h);
    var live = all.filter(function (g) { return !g.arch; });
    var arch = all.filter(function (g) { return g.arch; });
    var ckFp = cur ? fpKey(cur) : null;
    var cq = cur ? ((cur.radQ != null) ? (cur.radQ + "/" + cur.semQ)
      : (cur.quota ? (cur.quota.radQ + "/" + cur.quota.semQ) : null)) : null;
    var multi = all.length > 1;
    var hasBase = h.some(function (r) { return r.base; });   // 旧版清单没有 base 标记：第一条当基线
    // P58：命盘指纹——姓氏／四柱／字库／省份变了就不该横比，报告侧也要挡（页面侧会直接作废清单）
    var curCx = cur && cur.cx ? cur.cx : null;
    var crossN = 0;
    var head = "<thead><tr><th></th><th>配额</th><th>出几名</th><th>前 5 名</th><th>与基线重合</th><th>为什么是这么多</th>" + (opt.btn ? "<th></th>" : "") + "</tr></thead>";
    function groupHtml(g, gi, withSummary) {
      var isCurG = ckFp === g.key;
      var maxC = 0;
      g.rows.forEach(function (r) { if (r.count > maxC) maxC = r.count; });
      var rows = g.rows.map(function (r) {
        var isB = r.base || (!hasBase && h.indexOf(r) === 0);
        var cross = !!(curCx && r.cx && r.cx !== curCx);
        // 跨盘的行永远不是「当前」——配额撞上了也只是一串巧合
        var isCur = !cross && isCurG && cq === (r.radQ + "/" + r.semQ);
        if (cross) crossN++;
        var label = (cross ? "⚠ " : "") + (isB ? "基线" : (r.k != null ? "档 " + r.k : "第 " + (h.indexOf(r) + 1) + " 条"));
        var btn = "";
        if (opt.btn) {
          btn = cross ? "<td class='mini' style='color:#a33;white-space:nowrap'>跨盘·只读</td>"
            : isCur ? "<td>—</td>"
            : "<td><button class='histGo' data-rq='" + r.radQ + "' data-sq='" + r.semQ + "' data-dl='" + (r.dl != null ? r.dl : "") + "' data-dw='" + (r.dw != null ? r.dw : "") + "' data-gt='" + (r.gt || "") + "' data-du='" + (r.du != null ? r.du : "") + "' data-dm='" + (r.dm || "") + "' style='font-size:12px;padding:1px 6px;width:auto;min-width:0'>回到这一档</button></td>";
        }
        return "<tr" + (isCur ? " style='background:#eef4ff;font-weight:600'" : (isB ? " style='background:#f7f9ff'" : (cross ? " style='background:#fff7f7'" : ""))) + "><td title='" + esc((cross ? ("来自：" + (r.cxTxt || r.cx)) : "") + (r.at ? (cross ? "｜" : "") + "记于 " + r.at + "（本机时钟，无时区）" : "")) + "'>"
          + label + (isCur ? "　← 当前" : "") + "</td>"
          + "<td>义类 ≤" + (r.semQ || "不限") + "／部首 ≤" + (r.radQ || "不限") + "</td>"
          + "<td class='sc'>" + r.count + (r.best != null ? "<span class='mini' style='font-weight:400'> 最高 " + Number(r.best).toFixed(3) + "</span>" : "") + "</td>"
          + "<td class='mini'>" + esc((r.top5 || []).join("、") || "—") + "</td>"
          + "<td>" + (isB ? "—" : (r.overlap != null ? r.overlap + " 名" : "—")) + "</td>"
          + "<td class='mini'>" + esc(whyShort(r)) + "</td>" + btn + "</tr>";
      }).join("");
      var tbl = "<table class='tbl' style='margin-top:6px'>" + head + "<tbody>" + rows + "</tbody></table>";
      if (!withSummary) return "<div class='hgrp'>" + tbl + "</div>";
      return "<details class='hgrp'" + (isCurG || gi === 0 ? " open" : "") + "><summary>"
        + "参数组 " + (gi + 1) + "　" + esc(g.text) + (g.dflt ? "（默认）" : "")
        + "　" + g.rows.length + " 档 · 最多 " + maxC + " 名" + (isCurG ? "　<b>（当前参数）</b>" : "")
        + "</summary>" + tbl + "</details>";
    }
    var body = live.map(function (g, gi) { return groupHtml(g, gi, multi); }).join("");
    // P57：超出的组不再删除，折叠进「更早」区（以前的说法是「丢掉」，对照被悄悄吃掉）
    if (arch.length) {
      var nRow = 0; arch.forEach(function (g) { nRow += g.rows.length; });
      body += "<details class='hgrp'><summary style='color:#666'>更早（已折叠 " + arch.length + " 组、" + nRow + " 档）：参数不同的旧对照，点开可跳回</summary>"
        + arch.map(function (g, gi) { return groupHtml(g, live.length + gi, true); }).join("")
        + "<div class='mini' style='color:#666'>这里只留最近 5 组，再早的会被真的删掉（每组都带一份名单快照信息，留太多会吃内存）。</div></details>";
    }
    /* P163：用户问「这个配额是什么意思？好像也没地方可以调」——原来确实只有高级设置里一个
       「名额松紧」下拉，而这一块表头只写「义类 ≤3／部首 ≤4」，看不懂也够不着。
       这里就地给一句白话定义 + 一个四档下拉，改完直接按新配额重算。 */
    var _rq = (cur && cur.quota && cur.quota.radQ != null) ? cur.quota.radQ : 4;
    var _sq = (cur && cur.quota && cur.quota.semQ != null) ? cur.quota.semQ : 3;
    var _qVal = (_sq === 2 && _rq === 3) ? "strict" : (_sq === 0 && _rq === 0) ? "off"
      : (_sq === 4 && _rq === 5) ? "loose" : "std";
    var quotaPick = opt.page ? ("<div class='mini' style='margin:8px 0 2px;padding:8px 10px;background:#f7f9fd;border:1px solid #e3eaf6;border-radius:8px;line-height:1.8'>"
      + "<b>「配额」是什么</b>：挑这 " + (cur && cur.quota && cur.topAsked ? cur.topAsked : 10) + " 个名额时，<b>同一个部首最多能出现几个字</b>（部首 ≤" + _rq + "）、<b>同一个义类最多几个字</b>（义类 ≤" + _sq + "）。"
      + "它<b>不是分数</b>，不进总分——作用是「别让一批名字全是氵，看着像一串亲戚」。所以它调松会多出名字，但同质化也更重。"
      + "<br>现在就调：<select id='histQuota' style='font:inherit;font-size:12.5px;padding:2px 6px;margin-left:2px'>"
      + "<option value='strict'" + (_qVal === "strict" ? " selected" : "") + ">严格（义类 ≤2／部首 ≤3）</option>"
      + "<option value='std'" + (_qVal === "std" ? " selected" : "") + ">默认（义类 ≤3／部首 ≤4）</option>"
      + "<option value='loose'" + (_qVal === "loose" ? " selected" : "") + ">宽松（义类 ≤4／部首 ≤5）</option>"
      + "<option value='off'" + (_qVal === "off" ? " selected" : "") + ">不限（只看同字 ≤2）</option>"
      + "</select><span class='mini'>　改完会按新配额<b>重算一遍</b>（名单会换，已勾的对比会被清掉）</span></div>") : "";
    var foot = opt.page
      ? "「基线」是你这次会话第一次生成的那一档。<b>改了方言／降权／门槛／并表／同名口径就算换了一组参数</b>，会另起一组、不再互相覆盖；同一组里换配额才是同一行表格内的若干档。活跃组最多留 5 组、每组 5 档，更早的组折叠进「更早」而不是删除。换姓名／命盘／字库或刷新页面都会清空。"
      : "「基线」是这次会话第一次生成用的那一档；报告是当时的快照，不带按钮。";
    /* P154：这块以前默认展开、术语又密（配额／义类／部首／基线／跨盘），用户原话是
       「放这么多在这里，看不懂，反而不敢用」。改成默认收起，标题只说人话：
       它回答的只有一个问题——「换个名额松紧，能出几个、谁排前面」。 */
    return "<details class='cal' style='margin:10px 0'><summary>把名额松紧换几档试过的记录（" + h.length + " 档"
      + (all.length > 1 ? "，分 " + all.length + " 组参数" : "") + "）· 点开看每档出了几个</summary>"
      + "<div class='mini' style='margin:4px 0 2px'>这一块只回答一件事：<b>把「同部首最多几个／同义类最多几个」调松或收紧，会多出几个名字、谁排到前面</b>。它不影响你眼前这份名单，也不进分数——不想看可以一直收着。</div>"
      + (crossN ? "<div class='mini' style='color:#a33;margin:6px 0'>⚠ 跨命盘对照：下面有 <b>" + crossN + "</b> 档来自别的姓氏／命盘／字库／省份（悬停行首可看来源），分数不能横比——只能看各自「出几名／谁在前」与「为什么是这么多」；<b>最高分只作记录，别拿来比大小</b>。</div>" : "")
      + quotaPick + body + "<div class='mini' style='margin-top:6px'>" + foot
      + (opt.clear ? " <button id='histClear' style='margin-left:8px;font-size:12px;padding:1px 8px;width:auto;min-width:0'>清空清单</button>" : "")
      + "</div></details>";
  }

  /* ── P154：勾选对比表（只放用户点名的那 10 项）─────────────────────────
     地格／财格／灵格／总格／配偶／财帛宫／事业宫／机缘宫／梅花／总分。
     前四项＋机缘宫来自这名自己的七个能量点；配偶／财帛宫／事业宫要父母姓笔画，
     没填就给「—（填父母姓才算）」，不拿别的数冒充；梅花给本/互/变三卦的卦名与吉凶。 */
  function cmpPoint(s, k) {
    const ne = s && s.shapeNE;
    if (!ne || ne.ok === false || !ne.pts) return null;
    return ne.pts.find(p => p.k === k) || null;
  }
  function cmpCell(p) {
    if (!p || p.v == null) return '<span class="mini" style="color:#a2540a">—</span>';
    const rel = (p.rel && p.rel !== "无") ? '<span class="mini">（' + esc(p.rel) + '）</span>' : "";
    return "<b>" + p.v + "</b>·" + esc(p.f || "—") + rel;
  }
  /* P175：字形逐项对比用。每格给「数·吉凶（地支关系）＋得分／份数」，小计行给分与算式。 */
  const FS_SCORE = { "大吉": 1.0, "吉": 0.8, "小吉": 0.6, "小凶": 0.4, "凶": 0.2, "大凶": 0.0 };
  function cmpPt(s, k) {
    const p = cmpPoint(s, k);
    if (!p || p.v == null) return '<span class="mini" style="color:#8b95a6">—' + (SH_EXT_KEYS.indexOf(k) >= 0 ? "（要父母姓＋生肖）" : "") + "</span>";
    const rel = (p.rel && p.rel !== "无") ? '<span class="mini">（' + esc(p.rel) + '）</span>' : "";
    const sc = (FS_SCORE[p.f] == null ? "—" : FS_SCORE[p.f].toFixed(3));
    const w = (p.w == null ? "" : '<span class="mini">／' + p.w + " 份</span>");
    return "<b>" + p.v + "</b>·" + esc(p.f || "—") + rel + "<br><span class='mini'>得分 " + sc + w + "</span>";
  }
  const SH_EXT_KEYS = ["父亲", "母亲", "长辈", "兄弟", "姊妹", "兄妹", "儿子", "女儿",
                       "长辈与子女", "同事", "异性缘", "情人", "配偶", "财帛宫", "事业宫"];
  function cmpShSum(s, kind, ctx) {
    const ne = s && s.shapeNE;
    if (!ne || ne.ok === false) return '<span class="mini" style="color:#8b95a6">—</span>';
    const t3f = v => (v == null || !isFinite(v)) ? "—" : v.toFixed(3);
    if (kind === "energy") {
      const pts = ne.pts || [], den = pts.reduce((a, p) => a + (p.w || 0), 0);
      const num = pts.reduce((a, p) => a + (p.w || 0) * (FS_SCORE[p.f] || 0), 0);
      const nC = pts.filter(p => (p.w || 0) >= 1).length, nX = pts.length - nC;
      return "<b>" + t3f(ne.energy) + "</b><br><span class='mini'>Σ(得分×份数)÷" + den.toFixed(1) + " 份＝"
        + num.toFixed(3) + "÷" + den.toFixed(1) + "<br>整份 " + nC + " 格＋半份 " + nX + " 点</span>";
    }
    if (kind === "plum") {
      return "<b>" + t3f(ne.plum) + "</b><br><span class='mini'>三卦平均</span>";
    }
    const ws = (ctx && ctx.shapeW != null ? ctx.shapeW : 0.20);
    /* 贡献用未取整的字形分算，与第①段「0.710 × 15.0% ＝ 0.107」同源；拿三位小数的 0.710 去乘会差 0.001 */
    const shv = (s.parts && s.parts.shape != null) ? s.parts.shape : ne.score;
    return "<b>" + t3f(ne.score) + "</b><br><span class='mini'>（" + t3f(ne.energy) + "＋" + t3f(ne.plum) + "）÷2"
      + "<br>× 权重 " + (ws * 100).toFixed(1) + "% ＝ " + (Math.round(shv * ws * 1000) / 1000).toFixed(3) + "</span>";
  }
  function cmpStage(s, i) {
    const ne = s && s.shapeNE;
    if (!ne || ne.ok === false || !ne.stages || !ne.stages[i]) return '<span class="mini" style="color:#8b95a6">—</span>';
    const g = ne.stages[i];
    return "<b>" + esc(g.hex || "—") + "</b>·" + esc(g.f || "—")
      + "<br><span class='mini'>" + esc(g.body || "—") + (g.bw || "") + "→" + esc(g.use || "—") + (g.uw || "")
      + "　" + esc(g.rel || "—") + "　<b>" + (g.sc == null ? "—" : g.sc.toFixed(3)) + "</b></span>";
  }
  function cmpExt(s, ctx) {
    const bi = (ctx && ctx.bandInfo) || {};
    const NE = global.NAME_EVAL;
    const ren = cmpPoint(s, "人格");
    if (!NE || !NE.scanRow || !ren || !bi.surnameStrokes || !bi.zodiac || !bi.fs || !bi.ms) return null;
    try {
      const r = NE.scanRow(ren.v, bi.surnameStrokes, bi.zodiac, bi.fs, bi.ms);
      const g = k => (r.points || []).find(p => p.key === k) || null;
      return { spouse: g("配偶"), wealth: g("财帛宫"), career: g("事业宫") };
    } catch (e) { return null; }
  }
  function cmpPlum(s) {
    const ne = s && s.shapeNE;
    if (!ne || ne.ok === false || !ne.stages) return '<span class="mini" style="color:#a2540a">—</span>';
    return ne.stages.map(g => '<span class="mini">' + esc(g.kind || "") + "</span> " + esc(g.hex || "") + "·" + esc(g.f || "")).join("<br>");
  }
  function cmpTable(list, ctx) {
    const nm = list.map(s => "<th>" + esc(s.name) + '<br><span class="sc">' + s.total.toFixed(3) + "</span></th>").join("");
    const row = (label, fn) => "<tr><th style='width:92px'>" + label + "</th>" + list.map(s => "<td>" + fn(s) + "</td>").join("") + "</tr>";
    const ext = s => cmpExt(s, ctx);
    /* P174：勾选对比的第一段不再直接上「地格/财格…」，先给每个名字的<b>分数拆解</b>——
       得分 × 权重 ＝ 贡献，一行一项，最后一行小计对账。原来的对比项整段挪到下面（标题写明「原来的对比项」）。
       权重取数与总分同一个函数（APP.weightsOf），所以「逐项相加」必然回到总分附近的取整误差内。 */
    const W = (function () {
      try {
        if (typeof APP !== "undefined" && APP && APP.weightsOf) {
          const dropCov = !!(ctx && ((ctx.wx1 && ctx.wx1.length) || (ctx.wx2 && ctx.wx2.length)));
          return APP.weightsOf(ctx && ctx.dialect || 0,
            ctx && ctx.shapeW != null ? ctx.shapeW : 0.20,
            dropCov,
            ctx && ctx.elementW != null ? ctx.elementW : 0);
        }
      } catch (e) { }
      const wd = (ctx && ctx.dialect) || 0, ws = (ctx && ctx.shapeW != null ? ctx.shapeW : 0.20),
            we = (ctx && ctx.elementW != null ? ctx.elementW : 0);
      return { element: we, coverage: wEff("coverage", wd, ws, we), taste: wEff("taste", wd, ws, we),
        phonetic: wEff("phonetic", wd, ws, we), quality: wEff("quality", wd, ws, we),
        rarity: wEff("rarity", wd, ws, we), colloc: wEff("colloc", wd, ws, we),
        shape: ws, dialect: wd, neutral: -0.10 };
    })();
    const pc = w => (w == null ? "0%" : (w * 100).toFixed(1) + "%");
    const t3 = v => (v == null || !isFinite(v)) ? "—" : (Math.round(v * 1000) / 1000).toFixed(3);
    const sgn = v => (v >= 0 ? "" : "−") + t3(Math.abs(v));
    const prow = (label, key, get, opt) => {
      const w = (opt && opt.w != null) ? opt.w : W[key];
      return "<tr><th style='width:92px'>" + label + "</th>" + list.map(s => {
        const v = get(s);
        if (v == null) return "<td class='mini' style='color:#8b95a6'>—</td>";
        if (w == null || w === 0) return "<td class='mini'>" + t3(v) + " × 0% ＝ 0.000<br><span style='color:#8b95a6'>默认不进分</span></td>";
        return "<td class='sc'>" + t3(v) + " × " + pc(w) + " ＝ <b>" + sgn(v * w) + "</b></td>";
      }).join("") + "</tr>";
    };
    const getp = (s, k) => (s.parts && s.parts[k] != null) ? s.parts[k] : null;
    const subtotal = s => {
      let t = 0;
      ["element", "coverage", "phonetic", "quality", "shape", "taste", "rarity", "colloc"].forEach(k => {
        const v = getp(s, k); if (v != null && W[k]) t += v * W[k];
      });
      if (s.parts && s.parts.dialect != null) t += s.parts.dialect * (W.dialect || 0);
      if (s.parts && s.parts.neutral != null) t += s.parts.neutral * W.neutral;
      t -= (s.parts && s.parts.dupPen) || 0;
      return t;
    };
    const sec = (txt, note) => "<tr><th colspan='" + (list.length + 1) + "' style='text-align:left;background:#f4f7fb;color:#1a4fa0'>"
      + txt + (note ? "<span class='mini' style='color:#6b7688;font-weight:400'>　" + note + "</span>" : "") + "</th></tr>";
    return "<div class='tw'><table class='cmp'><thead><tr><th style='width:92px'>分数拆解</th>" + nm + "</tr></thead><tbody>"
      + sec("① 总分是怎么算出来的：得分 × 权重 ＝ 贡献", "权重与单名详情、报告权重行同一个函数")
      + prow("五行契合", "element", s => getp(s, "element"))
      + prow("喜用覆盖", "coverage", s => (W.coverage ? getp(s, "coverage") : null))
      + prow("顺口", "phonetic", s => getp(s, "phonetic"))
      + prow("字质", "quality", s => getp(s, "quality"))
      + prow("字形", "shape", s => getp(s, "shape"))
      + prow("雅度", "taste", s => getp(s, "taste"))
      + prow("稀缺舒适", "rarity", s => getp(s, "rarity"))
      + prow("搭配", "colloc", s => (W.colloc ? (getp(s, "colloc") == null ? 1 : getp(s, "colloc")) : null))
      + (W.dialect ? prow("粤语方言", "dialect", s => getp(s, "dialect")) : "")
      + "<tr><th>无定向字（罚）</th>" + list.map(s => {
        const v = getp(s, "neutral");
        return v == null ? "<td class='mini' style='color:#8b95a6'>—</td>"
          : "<td class='mini' style='color:#a2402f'>" + t3(v) + " × −10% ＝ " + sgn(-v * 0.10) + "<br><span style='color:#8b95a6'>不占权重预算</span></td>";
      }).join("") + "</tr>"
      + "<tr><th>爆款降权（罚）</th>" + list.map(s => {
        const v = (s.parts && s.parts.dupPen) || 0;
        return v >= 0.0005 ? "<td class='mini' style='color:#a2402f'>−" + t3(v) + "<br><span style='color:#8b95a6'>直接从总分减</span></td>"
          : "<td class='mini' style='color:#8b95a6'>0</td>";
      }).join("") + "</tr>"
      + "<tr><th>小计</th>" + list.map(s => {
        const t = subtotal(s), d = s.total - t;
        return "<td class='sc'><b>" + t3(t) + "</b><br><span class='mini' style='color:" + (Math.abs(d) <= 0.0021 ? "#14532d" : "#a2402f") + "'>"
          + (Math.abs(d) <= 0.0021 ? "对得上（差 " + sgn(d) + "）" : "对不上（差 " + sgn(d) + "）") + "</span></td>";
      }).join("") + "</tr>"
      + row("总分", s => '<span class="sc"><b>' + s.total.toFixed(3) + "</b></span>")
      + sec("② 字形那一分是怎么来的：逐格摊开对比（含份数）",
              "按你那 24 个点的表：核心 6 格与财帛宫／配偶／事业宫各 1 份，天格／父母手足／子女旁支／异性缘／情人各 0.5 份")
      + row("人格", s => cmpPt(s, "人格"))
      + row("地格", s => cmpPt(s, "地格"))
      + row("财格", s => cmpPt(s, "财格"))
      + row("灵格", s => cmpPt(s, "灵格"))
      + row("总格", s => cmpPt(s, "总格"))
      + row("机缘宫", s => cmpPt(s, "机缘宫"))
      + sec("财帛宫／配偶／事业宫（各 1 份，要父母姓＋父母生肖）",
              "份数不看性别：女孩配偶标核心、事业宫同权；男孩反过来。没填就不进分母")
      + row("财帛宫", s => cmpPt(s, "财帛宫"))
      + row("配偶", s => cmpPt(s, "配偶"))
      + row("事业宫", s => cmpPt(s, "事业宫"))
      + sec("父母与手足（各 0.5 份）", "父亲姓＋父亲属相／母亲姓＋母亲属相等，都要父母信息")
      + row("父亲", s => cmpPt(s, "父亲"))
      + row("母亲", s => cmpPt(s, "母亲"))
      + row("长辈", s => cmpPt(s, "长辈"))
      + row("兄弟", s => cmpPt(s, "兄弟"))
      + row("姊妹", s => cmpPt(s, "姊妹"))
      + row("兄妹", s => cmpPt(s, "兄妹"))
      + sec("子女与旁支（各 0.5 份）", "「孩子与其朋友」用孩子属相（＝出生日期算出的生肖）＋自己字；「自己与孩子」已按用户要求删除")
      + row("儿子", s => cmpPt(s, "儿子"))
      + row("女儿", s => cmpPt(s, "女儿"))
      + row("长辈与子女", s => cmpPt(s, "长辈与子女"))
      + row("孩子与其朋友", s => cmpPt(s, "孩子与其朋友"))
      + row("同事", s => cmpPt(s, "同事"))
      + sec("天格与其余关系点（各 0.5 份）", "天格只沾姓；异性缘／情人从父母那边推")
      + row("天格", s => cmpPt(s, "天格"))
      + row("异性缘", s => cmpPt(s, "异性缘"))
      + row("情人", s => cmpPt(s, "情人"))
      + row("能量（加权）", s => cmpShSum(s, "energy", ctx))
      + sec("梅花三卦（体用生克 0.7 ＋ 卦象档 0.3，各占三分之一）", "动爻＝生肖数 % 6")
      + row("本卦·早年", s => cmpStage(s, 0))
      + row("互卦·中年", s => cmpStage(s, 1))
      + row("变卦·晚年", s => cmpStage(s, 2))
      + row("梅花（三卦平均）", s => cmpShSum(s, "plum", ctx))
      + row("字形分 ＝（能量＋梅花）÷2", s => cmpShSum(s, "score", ctx))
      + "</tbody></table></div>"
      + "<div class='mini' style='margin:4px 0 0;color:#6b7688'>① 那一段每格是「得分 × 权重 ＝ 贡献」，权重按两位小数显示，乘积用未取整的权重算，所以个别乘积末位会差 0.001；"
      + "「小计」把各项贡献相加，与「总分」的差在 ±0.002 内即视为对得上（页面总分取三位小数）。"
      + "② 那一段把「字形」这一分整个摊开：先核心 6 格（各 <b>1 份</b>），再财帛宫／配偶／事业宫（各 <b>1 份</b>，份数不看性别、只标签不同），然后父母与手足 6 行、子女与旁支 5 行、天格／异性缘／情人 3 行（<b>各 0.5 份</b>），"
      + "每格写「数·吉凶（与人格的地支关系）＋这一格的得分／份数」；「能量（加权）」＝Σ(得分×份数)÷总份数，也就是全表 23 个格加权后的平均（「自己与孩子」已按用户要求删除，「孩子与其朋友」用孩子属相照算）。"
      + "梅花三行是早年/中年/晚年三卦（7 成体用生克＋3 成卦象档，四大难卦封顶），「梅花」＝三卦平均；"
      + "最后一行「字形分」＝（能量＋梅花）÷2，再乘权重才是进总分的贡献。"
      + "要父母信息的那几行没填就留「—」，<b>它是不进分母，不是按 0 分算</b>——按 0 分会把没填数据的名字冤枉低一截。"
      + "吉凶折分：大吉 1.0／吉 0.8／小吉 0.6／小凶 0.4／凶 0.2／大凶 0（P176 起小凶与凶不再同分）。</div>";
  }


  /* ── P155：勾选对比 → A5 一张「对比卡」───────────────────────────────
     沿用第 97 条比较卡三条被验证过的做法：
     ① 一处算、两处渲染：数值全在 cmpCells 里算一次，屏幕表与纸卡共用；
     ② 只留有差别的行，其余合并成一句（「这几个在这 8 项完全一样」本身就是答案）；
     ③ 卡最多排 4 个名字，多的写脚注。
     另外这条卡要说清一件数学事实：X（名+字总笔画）一旦相同，人格／财格／灵格／总格／
     机缘宫全是常数，只有地格（第二字笔画）与梅花会随「怎么拆」变——不写清，用户会以为卡坏了。 */
  function cmpCells(list, ctx) {
    const out = [];
    const put = (label, fn, note) => {
      const cells = list.map(s => { try { return fn(s) || "—"; } catch (e) { return "—"; } });
      /* 「一样」按<b>主值＋吉凶</b>比，不按括号里的地支关系比：
         灵格＝生肖数，两边都是 7·吉，只是「7 与各自人格」的合冲不同——照全串比会说这一项不一样，
         家长看到的却是同一个 7，那才是真的误导。关系照样显示在括号里，只是不参与判等。 */
      const key = c => String(c).replace(/（[^）]*）/g, "").trim();
      const uniq = new Set(cells.map(c => key(c).replace(/<[^>]+>/g, "")));
      const noData = cells.every(c => /^—/.test(String(c)));
      out.push({ label: label, cells: cells, same: uniq.size === 1, noData: noData, note: note || "" });
    };
    const P = (s, k) => {
      const p = cmpPoint(s, k);
      /* 关系写成「10·小凶（六合·化金）」：内层括号压平成 ·，否则「（六合（化金））」在 A5 里会串行，
         而且比对时括号一旦被渲染裁掉，就会把「关系不同」误判成「完全一样」（P106 踩过同一个坑）。 */
      const _r = (p.rel && p.rel !== "无") ? String(p.rel).replace(/[（）]/g, "·").replace(/·+$/, "") : "";
      const rel = _r ? "（" + _r + "）" : "";
      return p && p.v != null ? p.v + "·" + (p.f || "") + rel : "—";
    };
    put("地格", s => P(s, "地格"), "第二字笔画，随「怎么拆」变");
    put("财格", s => P(s, "财格"));
    put("灵格", s => P(s, "灵格"), "生肖，全批同一个");
    put("总格", s => P(s, "总格"));
    put("配偶", s => { const e = cmpExt(s, ctx); return e ? (e.spouse && e.spouse.v != null ? e.spouse.v + "·" + (e.spouse.f || "") : "—") : "—（缺父母姓）"; });
    put("财帛宫", s => { const e = cmpExt(s, ctx); return e ? (e.wealth && e.wealth.v != null ? e.wealth.v + "·" + (e.wealth.f || "") : "—") : "—（缺父母姓）"; });
    put("事业宫", s => { const e = cmpExt(s, ctx); return e ? (e.career && e.career.v != null ? e.career.v + "·" + (e.career.f || "") : "—") : "—（缺父母姓）"; });
    put("机缘宫", s => P(s, "机缘宫"));
    put("梅花", s => {
      const ne = s && s.shapeNE;
      if (!ne || ne.ok === false || !ne.stages) return "—";
      return ne.stages.map(g => (g.hex || "") + "·" + (g.f || "")).join(" → ");
    }, "本卦 → 互卦 → 变卦");
    put("总分", s => s.total.toFixed(3));
    return out;
  }
  function cmpCard(list, ctx) {
    if (!list || list.length < 2) return "";
    const MAXC = 4, shown = list.slice(0, MAXC), cut = list.length - shown.length;
    const esc = esc5r;
    const ver = (DATA.meta && DATA.meta.engine) || "";
    const rows = cmpCells(shown, ctx);
    /* 勾满 4 个时列窄，「10·小凶（六合·化金）」会被折成两行（截图实测）。4 个以上只留主值＋吉凶，
       括号里的地支关系省掉——判等本来就只按主值＋吉凶，省掉不改变「一样／不一样」的结论。 */
    const tight = shown.length >= 4;
    /* 「都没算」不能算「完全一样」——那样卡上会说「配偶这一项这几个一模一样」，
       其实是缺父母姓笔画、两边都是「—」。分成三类：有差别／完全一样／没算。 */
    const noData = rows.filter(r => r.noData), rest = rows.filter(r => !r.noData);
    const diff = rest.filter(r => !r.same && r.label !== "总分"), same = rest.filter(r => r.same);
    /* X 相同 → 8 项常数：拿人格值判（缺的五格·梅花时按 null 处理，不硬说） */
    const ren = shown.map(s => { const p = cmpPoint(s, "人格"); return p && p.v != null ? p.v : null; });
    const sameX = ren.every(v => v != null && v === ren[0]) ? ren[0] : null;
    const head = shown.map(s => '<th><span class="nm">' + esc(s.name.replace(ctx.surname || "", "")) + "</span>" +
      '<div class="py">' + s.total.toFixed(3) + "</div></th>").join("");
    /* 梅花那一格是「本卦→互卦→变卦」，塞进 24mm 列里会被折成三行、看不下去（P155 截图实测）；
       所以它不占一格，独占整宽：每个名字一行，左名右卦。行内小注也不进格子（挤没了），改成 title，鼠标停上去才看。
       小注在纸上本来就没用——纸上看到的是「10·小凶」，为什么是这一项，读的人不需要。 */
    const body = diff.map(r => {
      if (r.label === "梅花") {
        return '<tr class="blk"><th colspan="' + (shown.length + 1) + '">梅花<div class="mini">本卦 → 互卦 → 变卦</div></th></tr>' +
          shown.map((s, i) => '<tr class="blkx"><th class="lb">' + esc(s.name.replace(ctx.surname || "", "")) + "</th>" +
            '<td colspan="' + shown.length + '" style="text-align:left">' + esc(String(r.cells[i])) + "</td></tr>").join("");
      }
      return '<tr' + (r.note ? ' title="' + esc(r.note) + '"' : "") + '><th class="lb">' + esc(r.label) + "</th>" +
        r.cells.map(c => "<td>" + esc(tight ? String(c).replace(/（[^）]*）/g, "") : String(c)) + "</td>").join("") + "</tr>";
    }).join("");
    const tail = rows.filter(r => r.label === "总分").map(r => '<tr class="tot"><th class="lb">分数<div class="mini">仅供参考</div></th>' +
      r.cells.map(c => "<td>" + esc(String(c)) + "</td>").join("") + "</tr>").join("");
    return `<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><title>对比卡 · ${esc(ctx.surname || "")}姓</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{background:#eef1f6;display:flex;flex-direction:column;align-items:center;padding:8mm 4mm;font:13px/1.55 -apple-system,"PingFang SC","Microsoft YaHei",sans-serif;color:#20242c}
.sheet{background:#fff;width:148mm;padding:9mm 8mm 6mm;box-shadow:0 2px 14px rgba(30,45,80,.14)}
.k{font-size:8.6px;letter-spacing:.18em;color:#8b95a6}
h1{font-size:19px;margin:1.8mm 0 1.2mm;letter-spacing:.01em}
.meta{font-size:10px;color:#6b7688;margin-bottom:2.4mm}
.intro{background:#f4f7fd;border:1px solid #e2eaf8;border-radius:5px;padding:2.2mm 2.8mm;font-size:10.4px;line-height:1.66;color:#243043;margin-bottom:2.6mm}
table{width:100%;border-collapse:collapse}
th,td{text-align:left;padding:1.1mm 1.6mm;border-bottom:1px solid #eef1f6;font-size:10.6px;vertical-align:top}
thead th{border-bottom:1.5px solid #d8e0ee;padding-bottom:1.4mm}
thead th .nm{font-size:14px;font-weight:700}
thead th .py{font-size:9px;color:#8b95a6;font-weight:400}
.lb{width:24mm;color:#4a5568;font-weight:500}
tr.blk th{padding-top:2.2mm;color:#4a5568;font-weight:600}
tr.blkx th{font-weight:500;color:#6b7688;border-bottom:0;padding-bottom:0}
tr.blkx td{border-bottom:0;padding-bottom:0;font-size:10.2px;line-height:1.55}
tr.blk + tr.blkx + tr.blkx td{border-bottom:1px solid #eef1f6;padding-bottom:1.1mm}
.mini{font-size:8.2px;color:#9aa4b4;font-weight:400;line-height:1.4}
tr.tot th,tr.tot td{padding-top:2.2mm}
tr.tot td{font-family:ui-monospace,Menlo,monospace;color:#8b95a6}
.say{margin-top:3mm;padding-top:2.4mm;border-top:1px solid #e6ebf4;font-size:10.6px;line-height:1.78}
.say p{margin-bottom:1.2mm}
.norec{margin-top:2.6mm;font-size:11px;color:#20242c;background:#fff8ec;border:1px solid #f2e2c4;border-radius:5px;padding:2mm 2.6mm}
.foot{margin-top:2.6mm;padding-top:1.6mm;border-top:1px solid #eef1f6;font-size:7.8px;line-height:1.6;color:#9aa4b4}
.bar{padding:6px 0;text-align:center}
.bar button{font:inherit;font-size:12px;padding:5px 14px;border:1px solid #c9d6ef;background:#fff;color:#1a4fa0;border-radius:6px;cursor:pointer}
@media print{body{background:#fff;display:block;padding:0}.bar{display:none}.sheet{box-shadow:none;width:148mm;padding:8mm 8mm 5mm}
  h1{font-size:17px}.intro{font-size:9.4px;padding:1.8mm 2.4mm}th,td{padding:.8mm 1.3mm;font-size:9.6px}.say{font-size:9.6px}}
@page{size:A5;margin:0}
@media screen and (max-width:600px){.sheet{width:auto}}
</style></head><body>
<div class="bar"><button onclick="window.print()">打印 / 存为 PDF</button></div>
<div class="sheet">
  <div class="k">一 张 对 比 卡 · 不 排 名</div>
  <h1>这 ${shown.length} 个名字，差在哪</h1>
  <div class="meta">${esc(ctx.surname || "")}姓　·　${esc(ctx.birth || "")}　·　你勾的 ${shown.length} 个</div>
  <div class="intro">只摆<b>你点名的那 10 项</b>：地格·财格·灵格·总格·配偶·财帛宫·事业宫·机缘宫·梅花·总分。
    同一个字数的拆分下，很多格本来就是同一个数——<b>下面只留有差别的那几行</b>，一样的并成一句写在结论里。</div>
  <table>
    <thead><tr><th class="lb">比什么</th>${head}</tr></thead>
    <tbody>${body}${tail}</tbody>
  </table>
  <div class="say">
    <p><b>真正分出差别的</b>：${diff.length ? diff.map(r => r.label).join("、") : "没有——这几项在这几个名字上一模一样"}。</p>
    <p><b>完全一样的</b>：${same.length ? same.map(r => r.label).join("、") : "无"}${same.length ? "——并排看是同一个数，别在这些行里找区别。" : "。"}</p>
    ${noData.length ? `<p><b>没算的</b>：${noData.map(r => r.label).join("、")}——这几项要父母姓笔画才成立，这次没填，所以两边都是「—」；<b>它不表示「一样」，只是没有数</b>。</p>` : ""}
    ${diff.length === 0 && !noData.length ? `<p><b>这张卡只说明一件事</b>：它们在你点名的这 10 项上完全等价，机器这边挑不出高下——剩下就看念着顺不顺、写着顺不顺手。</p>` : ""}
    ${sameX != null ? `<p><b>为什么一样</b>：这几个名字的「名＋字」总笔画都是 <b>${sameX}</b>，人格＝${sameX}、财格＝姓＋${sameX}、灵格＝生肖、总格、机缘宫就全是常数，只有<b>地格（第二字笔画）</b>和<b>梅花</b>会随「怎么拆」变。想看真正拉开差距的对比，请勾<b>总笔画不同的</b>名字。</p>` : ""}
  </div>
  <div class="norec"><b>这张纸没有推荐。</b>它只把差别摊开，选哪个是你们的事。</div>
  ${cut > 0 ? `<div class="foot">你勾了 ${list.length} 个，卡上只排了前 ${MAXC} 个（顺序无意义）；其余在生成页的表里看。</div>` : ""}
  <div class="foot">引擎 ${esc(ver)}　·　配偶／财帛宫／事业宫要父母姓笔画才算，缺就留「—」　·　机器能给的到此为止。</div>
</div></body></html>`;
  }

  /* ---------- P207 读音调整块 ----------
     这一块只讲一件事：这一份报告里哪些读法是用户指定的、按规则读本来是多少。
     它必须能对账——所以「按规则读应为」不是另写公式，而是生成页在打包之前用同一把
     scoreOne 重算出来的（APP.ruleTotals，临时清空覆盖再还原），表里两列分直接相减就是差。 */
  function polyBlock(ctx) {
    var po = ctx.poly || null;
    if (!po || !Object.keys(po).length) return "";
    var chars = Object.keys(po);
    var rows = (ctx.list || []).filter(function (s) { return s.or != null; });
    var rd = function (ch) {
      var t = (typeof APP !== "undefined" && APP.DUOYIN) ? APP.DUOYIN[ch] : null;
      return t ? t[0] : "";
    };
    var pairs = function (given) {
      return [...String(given || "")].filter(function (c) { return po[c]; })
        .map(function (c) { return c + " " + (rd(c) || "—") + " → <b>" + po[c] + "</b>"; }).join("；");
    };
    var h = '<div class="card" style="border-color:#c9d6ef;background:#f7f9ff">'
      + '<div style="font-weight:600;margin-bottom:4px">读音调整：这一份里有 ' + chars.length + ' 个字的读法是你指定的</div>'
      + '<div class="mini" style="color:#5b6b8c;margin-bottom:6px">名字里的多音字本来按整名语境取读（规则表），你在生成页把它点成了另一读。'
      + '下面把两版都摆出来——「按规则读应为」是同一把尺在不覆盖时算出的分，与「这份的分数」一减就是差。</div>';
    if (!rows.length) {
      h += '<div class="mini" style="color:#a2540a">你改了 ' + chars.map(function (c) { return "「" + c + "」读 " + po[c]; }).join("、")
        + '，但这一批候选里没有名字用到这些字，所以这一份的分数与按规则读完全一样。</div></div>';
      return h;
    }
    /* P207：这里不用 table.cand——手机端那张表会被压成「五格／三才／调型」的卡片，
       列名对不上这张表（实测就是 0.708 顶着「五格」、差顶着「调型」）。
       改成一行一条的 flex 块：名字与改的字一行，三个数一行，窄屏自动折行。 */
    h += '<div style="margin:8px 0 2px">'
      + rows.map(function (s, i) {
        var d = s.total - s.or;
        var ds = (d > 0 ? "+" : d < 0 ? "−" : "") + Math.abs(d).toFixed(3);
        return '<div class="polyrow" style="padding:8px 0' + (i ? ';border-top:1px solid #e3e9f5' : '') + '">'
          + '<div style="display:flex;flex-wrap:wrap;gap:8px 12px;align-items:baseline">'
          + '<b style="font-size:16px">' + esc(s.name) + '</b>'
          + '<span class="mini">' + pairs(s.given) + '</span></div>'
          + '<div style="display:flex;flex-wrap:wrap;gap:4px 14px;margin-top:3px;font-size:13px;color:#3a4252">'
          + '<span>按规则读应为 <b>' + s.or.toFixed(3) + '</b></span>'
          + '<span>这份的分数 <b>' + s.total.toFixed(3) + '</b></span>'
          + '<span>差 <b style="color:' + (d < 0 ? "#a2540a" : "#2f6b3a") + '">' + ds + '</b></span>'
          + '</div></div>';
      }).join("") + '</div>'
      + '<div class="mini" style="margin-top:6px;color:#5b6b8c">差只从<b>顺口度这一路</b>来（本次这一路权重 '
      + (ctx.polyW == null ? '按当次权重' : (ctx.polyW * 100).toFixed(1) + '%') + '）：声调、声母、韵母变了，'
      + '「相邻同调」「姓与首字双声」这些加减项跟着变；五行契合、字形、字质、雅度、稀缺舒适、搭配一条都没动。'
      + '想让某个字回到规则读，回生成页点行首那条「全部还原」，或再点一次小标选「自动」，然后重新复制链接。</div>'
      + '<div class="mini" style="margin-top:4px;color:#8b95a6">边界：只读页不能改读法——这份链接里的读法是生成时定死的，'
      + '收到链接的人看到的是这里的两列数，改不了；P207 之前发出的老链接没有这一项，报告不会替你编一句「应为」。</div></div>';
    return h;
  }

  /* ---------- P208：只读页的「看哪一版」开关 ----------
     上一轮的边界是「只读页只能看两列数、不能切」。这一轮把它做成可切：
     码里已经带了每条名的 or（按规则读应为多少分），所以重排是纯前端的事，不需要引擎。
     三件必须做对：① 换的不只是数字，还有顺序与名次（否则「第 45 名」和「0.708」自相矛盾）；
     ② 并列按分差 < 0.003 共享名次（与生成页同一套），不能变成「谁先谁后」；
     ③ 报告其它段落（推荐语、口径块）仍是生成时那一版——必须写在开关旁边，不能让人以为整份都换了。 */
  /* P209：两版并排。上一轮要「点开关」才看得到另一版，可你想知道的其实是
     「哪几个名字被读音这件事动过」——这件事一列就能答，不需要切。
     口径与原样一致：or 为空的名字（没用到被改的字）就用总分本身，同属真值；
     名次用与引擎 tieIndex 同一套锚值判法（分差 < 0.003 共享名次）。 */
  /* P210：多音字第一眼就在台面上——名字里有多音字就挂一个小标，鼠标停上去列出全部读法与名用读。
     不依赖「你有没有手动改过」：改过有「读音已调」，没改过也有「多音」，两者并存不冲突。 */
  /* P210：「读音已调」只在真的改过时出现。以前判据是「or 不为空」，而 P210 起 or 对多音字名常年都有，
     照旧写就会把「一个字没改」的盘也标成改过——B 盘一跑就露了。 */
  function _ovHit(s, ctx) {
    const po = (ctx && ctx.poly) || {};
    return [...String(s.given || "")].some(c => po[c]);
  }

  function _polyTag(s) {
    if (!global.APP || !APP.polyHas || !APP.polyReads) return "";
    const hit = [...String(s.given || "")].filter(c => APP.polyHas(c));
    if (!hit.length) return "";
    const txt = hit.map(c => c + "（" + APP.polyReads(c).join("／") + "，名用读 " + APP.polyReads(c)[0] + "）").join("；");
    return '<span class="mini" title="' + esc(txt) + '" style="color:#8a5410;border:1px solid #f0e0c4;background:#fdf3e3;border-radius:4px;padding:0 4px;margin-left:4px">多音</span>';
  }

  function orCol(list) {
    if (!list || !list.some(s => s.or != null)) return null;
    const v = list.map(s => (s.or == null ? s.total : s.or));
    const order = v.map((x, i) => i).sort((a, b) => v[b] - v[a]);
    const rank = new Array(list.length);
    let base = null, r = 0;
    order.forEach((i, k) => { if (base === null || Math.abs(v[i] - base) >= 0.003) { r = k + 1; base = v[i]; } rank[i] = r; });
    const cnt = {}; rank.forEach(x => { cnt[x] = (cnt[x] || 0) + 1; });
    return { v: v, rank: rank, cnt: cnt, moved: v.filter((x, i) => Math.abs(x - list[i].total) > 1e-9).length };
  }

  function polySwitch(ctx) {
    var hit = (ctx.list || []).filter(function (s) { return s.or != null; });
    if (!hit.length) return "";
    var bst = 'font:inherit;font-size:12px;padding:4px 10px;border-radius:6px;border:1px solid #c9d6ef;background:#fff;color:#1a4fa0;cursor:pointer';
    return '<div id="pvSw" data-mode="total" style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:0 0 10px;padding:8px 10px;border:1px solid #c9d6ef;border-radius:8px;background:#f7f9ff">'
      + '<span style="font-size:12px;font-weight:600;color:#3145a5">看哪一版</span>'
      + '<button type="button" data-m="total" style="background:#1a4fa0;color:#fff;' + bst + '">生成时那一版</button>'
      + '<button type="button" data-m="or" style="' + bst + '">按规则读</button>'
      + '<span id="pvNote" style="flex:1 1 240px;font-size:12px;color:#5b6b8c">现在是生成时那一版：'
      + hit.length + ' 个名字按你指定的读音算，下面的顺序、名次、并列都按它。</span></div>';
  }

  /* 开关的绑定逻辑：写成自包含函数——
     · 只读页（share.html）用 REPORT.polySwitchBind() 显式调（innerHTML 里的 script 不会执行）；
     · 导出的报告是独立文件，build() 把这段函数源码内联成 <script>，照样能跑。 */
  function polySwitchBind() {
    var sw = document.getElementById('pvSw');
    if (!sw) return false;
    var body = document.getElementById('pvBody'), box = document.getElementById('pvCards');
    if (!body) return false;
    var rows = [].slice.call(body.querySelectorAll('tr.pvr'));
    var cards = box ? [].slice.call(box.querySelectorAll('.pvd')) : [];
    if (!rows.length) return false;
    var note = document.getElementById('pvNote');
    var mode = 'total';
    function val(e) { return parseFloat(e.getAttribute(mode === 'or' ? 'data-or' : 'data-total')) || 0; }
    function paint() {
      [].slice.call(sw.querySelectorAll('button')).forEach(function (b) {
        var on = b.getAttribute('data-m') === mode;
        b.style.background = on ? '#1a4fa0' : '#fff';
        b.style.color = on ? '#fff' : '#1a4fa0';
        b.style.fontWeight = on ? '600' : '400';
      });
      sw.setAttribute('data-mode', mode);
    }
    function apply(m) {
      mode = m;
      /* 这一盘真正因为改读音而变了分的名字有几个——不是 rows.length。
         第一版这里写成 rows.length，手机上一读就是「52 个名字用了指定读法」，与事实不符：
         实际只有 1 个名字（陈朝雨）的分数会变，其余 51 个两版一模一样。 */
      var useN = rows.filter(function (r) {
        return Math.abs(parseFloat(r.getAttribute('data-total')) - parseFloat(r.getAttribute('data-or'))) > 1e-9;
      }).length;
      /* 名次只从候选表算一遍：详情与表是同一批名、同一顺序，两边按各自排序后的位置对齐 */
      var sr = rows.slice().sort(function (a, b) { return val(b) - val(a); });
      /* 并列判断必须和引擎 tieIndex 一字不差：以「本档第一个值」为锚（anchor），
         不是与上一个相邻值比谁差 0.003 以内。差别在链式相邻上会翻面：
         0.835 / 0.835 / 0.833 / 0.831 这四名，按相邻比是一条链（全并成 9 并列4），
         按引擎的锚算是 9 并列3 ＋ 12 单列——第一版我就写成了链式，实跑一对账就露了。 */
      var ranks = [], anchor = null, r = 0;
      sr.forEach(function (e, i) { var v = val(e); if (anchor === null || Math.abs(v - anchor) >= 0.003) { r = i + 1; anchor = v; } ranks.push(r); });
      var cnt = {}; ranks.forEach(function (x) { cnt[x] = (cnt[x] || 0) + 1; });
      sr.forEach(function (e, i) {
        var rk = e.querySelector('.rk'); if (rk) rk.textContent = ranks[i] + (cnt[ranks[i]] > 1 ? ' 并列' + cnt[ranks[i]] : '');
        var sc = e.querySelector('td.sc'); if (sc) sc.textContent = val(e).toFixed(3);
        body.appendChild(e);
      });
      if (box) {
        var sca = cards.slice().sort(function (a, b) { return val(b) - val(a); });
        sca.forEach(function (e, i) {
          var rk = e.querySelector('.rk'); if (rk) rk.textContent = ranks[i] + '.';
          var s2 = e.querySelector('.sc'); if (s2) s2.textContent = val(e).toFixed(3);
          box.appendChild(e);
        });
      }
      if (note) note.innerHTML = mode === 'or'
        ? '现在按规则读重排：名次、并列、分数都换成「不覆盖」那一版（这一盘 ' + rows.length + ' 个名字里，有 ' + useN + ' 个分数真的变了）。<b>其实不用切：表最右边那一列本来就是两版并排</b>；这个开关只是把整张表的顺序也换成那一版。'
        : '现在是生成时那一版：下面的顺序、名次、并列都按「你指定的读音」算（这一盘 ' + useN + ' 个名字的分数与规则读不同）。';
      paint();
    }
    [].slice.call(sw.querySelectorAll('button')).forEach(function (b) {
      b.addEventListener('click', function () { apply(b.getAttribute('data-m') === 'or' ? 'or' : 'total'); });
    });
    paint();
    return true;
  }

  /* 单名详情里的一行：这一名为什么和规则读不一样 */
  function polyLine(s, ctx) {
    var po = (ctx && ctx.poly) || null;
    if (!po || s.or == null) return "";
    var chars = [...String(s.given || "")].filter(function (c) { return po[c]; });
    if (!chars.length) return "";
    var rd = function (ch) {
      var t = (typeof APP !== "undefined" && APP.DUOYIN) ? APP.DUOYIN[ch] : null;
      return t ? t[0] : "";
    };
    var d = s.total - s.or;
    return '<div>读音：这一名把' + chars.map(function (c) {
      return "「" + esc(c) + "」指定读 <b>" + po[c] + "</b>（规则读 " + (rd(c) || "—") + "）";
    }).join("、") + '；按规则读时这条是 <b>' + s.or.toFixed(3) + '</b>，现在是 <b>' + s.total.toFixed(3)
      + '</b>（差 ' + (d > 0 ? "+" : d < 0 ? "−" : "") + Math.abs(d).toFixed(3) + '，只从顺口度这一路来）。</div>';
  }

  function body(ctx) {
    const { surname, prof, list, mode, tier, dialect, dual, birth, sex, top } = ctx;
    const prov = ctx.prov || "";
    const MAP = (global.APP && global.APP.MAP) || {};
    const now = new Date();
    const stamp = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")} ${String(now.getHours()).padStart(2, "0")}:${String(now.getMinutes()).padStart(2, "0")}`;
    const rest = 1 - dialect;
    const tierTxt = { s: "精挑 S", sa: "S＋A 可用", all: "全库 S/A/B" }[tier] || tier;
    const modeTxt = mode === "kx" ? "康熙笔画" : "现代简体笔画";
    const sexTxt = sex === "male" ? "男" : "女";

    // 抬头
    let h = `<h1>起名报告 · ${esc(surname)}姓</h1>
<div class="lead">${esc(birth || "")}　${sexTxt}　${modeTxt}　字库：${tierTxt}　生成于 ${stamp}</div>`;

    // P62：先给推荐语，再进台账；P69：紧跟一条「这份报告能信到什么程度」
    h += recBlock(list, ctx);
    h += credBlock(list, ctx);
    /* P207：读音改动放在最前面两节旁边——这是「这份报告和别人看到的不一样」的唯一来源，
       藏在最后就等于不说。 */
    h += polyBlock(ctx);

    // 八字
    h += `<h2>一、命盘与喜用</h2><div class="card">
  <div style="font-size:17px;margin-bottom:6px"><b>${esc(prof.bazi)}</b>
    <span class="pill">bazi_core 精算</span></div>
  <div class="kv">
    <span>日主 <b>${esc(prof.dayGan)}${esc(prof.dayWx)}</b></span>
    <span>旺衰 <b>${esc(prof.tag)}</b></span>
    <span>格局 <b>${esc(prof.geju)}</b></span>
    <span>喜用 <b>${esc((prof.favored || []).join("、"))}</b>${srcTag("core")}</span>
    <span>慎用 <b>${esc(((prof.caution || []).concat(prof.disliked || [])).join("、"))}</b></span>
    <span>置信 <b>${(prof.confidence || 0).toFixed(2)}</b>（${esc(prof.status || "")}）${srcTag("core")}</span>
  </div>
  ${(prof.tiaohou || []).length ? `<div class="mini">调候用神：${esc(prof.tiaohou.join("、"))}</div>` : ""}
  ${ctx.gen ? `<div class="mini">家族辈分字：<b>${esc(ctx.gen)}</b>（${ctx.genPos === 1 ? "第 1 字" : ctx.genPos === 2 ? "第 2 字" : "不指定位置"}）——按家长指定固定，其余字照常按喜用与顺口度排序。</div>` : ""}
  <div class="mini">喜用权重：首用 1.0／次用 0.8／第三 0.7／中性 0.3／慎用 −0.4／忌神 −1.0。字义五行「无定向」按 0.15 计，不占喜用额度。</div>
  ${xiyongBlock(prof)}
</div>`;

    // 对比表（家人挑选后生成的对比链接才有）
    if (ctx.compare && list.length > 1) {
      const nm = list.map(s => `<th>${esc(s.name)}<br><span class="sc">${s.total.toFixed(3)}</span></th>`).join("");
      const row = (label, fn) => `<tr><th style="width:76px">${label}</th>${list.map(s => `<td>${fn(s)}</td>`).join("")}</tr>`;
      h += `<h2>二、对比（家人留下的 ${list.length} 个名字）</h2>
<div class="tw"><table class="cmp"><thead><tr><th style="width:76px">名字</th>${nm}</tr></thead><tbody>
${row("五格·梅花 天/人/地/总", s => neWuTxt(s, true))}
${row("三才", s => esc(s.sancai))}
${row("调型", s => `<span class="mini">${s.tones.join("-")}</span>`)}
${row("同名/年" + srcTag("est"), s => `<span class="mini">${fmtDup(s.dupChar != null ? s.dupChar : s.dup)}</span>`)}
${row("同名区间", function (s) { return '<span class="mini">' + ivYr(s, ctx.surname) + '</span>'; })}
${row("分年代口径", function (s) { return '<span class="mini">' + ancTxt(s, ctx.surname) + '</span>'; })}
${row("同音分年代", function (s) { const t = sageTxt(s); return '<span class="mini">' + (t || "无全龄同音字") + '</span>'; })}
${row("同音/年", s => `<span class="mini">${fmtDup(s.dupSound != null ? s.dupSound : s.dup)}</span>`)}
${row("同音区间", function (s) { var v = sivOf(s, ctx.surname); return '<span class="mini">' + (v ? fmtW(v.lo) + '—' + fmtW(v.hi) : '—') + '</span>'; })}
${row("五行契合" + srcTag("cal"), s => (s.parts.element || 0).toFixed(2))}
${row("喜用覆盖", s => (s.parts.coverage || 0).toFixed(2))}
${row("顺口", s => (s.parts.phonetic || 0).toFixed(2))}
${row("雅度", s => `${((s.parts.taste || 0) * 4 + 1).toFixed(1)}/5`)}
${row("字质·字形", s => `${(s.parts.quality || 0).toFixed(2)}·${(s.parts.shape || 0).toFixed(2)}`)}
${row("粤拼" + srcTag("stat"), s => `<span class="mini">${[...s.given].map((c, k) => esc((s.cant || [])[k] || "—")).join(" ")}</span>`)}
${row("忌音", s => (s.cantHit || []).length ? `<span style="color:#a2540a">${esc(s.cantHit.join("、"))}</span>` : '<span class="mini">无</span>')}
</tbody></table></div>`;
    }

    // 候选表（P103：名次用并列制——分差 < 0.003 共享名次，不印不存在的先后）
    const TI = (typeof APP !== "undefined" && APP.tieIndex) ? APP.tieIndex(list) : null;
    const ORC = orCol(list);
    const tRank = i => TI ? TI[i].rank : i + 1;
    const tTie = i => (TI && TI[i].tieN > 1) ? '<span class="mini" style="color:#8b95a6"> 并列' + TI[i].tieN + "</span>" : "";
    h += `<h2>${ctx.compare && list.length > 1 ? "三" : "二"}、候选（按综合分排序）</h2>
${prevLine(ctx, list)}
${diffLine(list, { dialect: dialect })}
<div class="mini" style="margin-bottom:6px">${wLine(dialect, ctx.dupW, dual, ctx.quota ? Object.assign({}, ctx.quota, { want: list.topAsked || list.length, got: list.length }) : null, ctx.shapeW, [ctx.wx1 || [], ctx.wx2 || []], ctx.elementW)}</div>
<div class="mini" style="margin:-2px 0 8px;color:#8b95a6">数字后面的 core／stat／est／calc 是来源标记（谁算的），逐条解释在下面「每个数字是谁说的」。</div>
${polySwitch(ctx)}
<div class="tw"><table class="cand"><thead><tr><th>#</th><th>姓名</th><th>五格·梅花 天/人/地/总${srcTag("stat")}</th><th>三才（旧·对照）</th><th>调型</th><th>${ctx.dupMode === "sound" ? "同音/年" : "同名/年（区间）"}${srcTag("est")}</th><th>分${srcTag("cal")}</th>${ORC ? '<th>不覆盖 分·#' + srcTag("cal") + '</th>' : ''}</tr></thead><tbody id="pvBody">`;
    /* P139：主表的「五格」换成 NameEvaluation 口径（天／人／地／总），旧熊崎氏五格（含外格）挪到详情。
       没算出来的（单字名、缺笔画、无生辰）直接给「—」，不拿旧数冒充新数。 */
    list.forEach((s, i) => {
      const _mv = ORC && Math.abs(ORC.v[i] - s.total) > 1e-9;
      h += `<tr class="pvr" data-total="${s.total.toFixed(6)}" data-or="${(s.or == null ? s.total : s.or).toFixed(6)}"${_mv ? ' style="background:#f2f7ff"' : ''}><td class="rk">${tRank(i)}${tTie(i)}</td><td><b>${esc(s.name)}</b>${_polyTag(s)}${_ovHit(s, ctx) ? '<span class="mini" style="color:#3145a5"> 读音已调</span>' : ''}</td>
<td class="mini">${(() => { const w = neWu(s); return w ? `${w.tian}/${w.ren}/${w.di}/${w.zong}` : "—"; })()}</td>
<td>${esc(s.sancai)}</td><td class="mini">${s.tones.join("-")}</td>
<td class="mini">${ctx.dupMode === "sound" ? fmtDup(s.dupSound != null ? s.dupSound : s.dup) : (ivYr(s, ctx.surname) || fmtDup(s.dup))}</td><td class="sc">${s.total.toFixed(3)}</td>${ORC ? `<td class="po${_mv ? "" : " dim"}${s.or == null ? " na" : ""}">${s.or == null ? "—" : ORC.v[i].toFixed(3) + " · " + ORC.rank[i] + (ORC.cnt[ORC.rank[i]] > 1 ? " 并列" + ORC.cnt[ORC.rank[i]] : "")}</td>` : ""}</tr>`;
    });
    h += `</tbody></table></div>`;
    if (TI) h += `<div class="mini" style="margin:4px 0 0;color:#6b7688">${APP.tieNote(list, TI)}</div>`;
    if (ORC) h += `<div class="mini" style="margin:4px 0 0;color:#5b6b8c">最右边那列「不覆盖」是<b>诊断</b>：这个名字在「不改任何读音」时会得多少分、排第几。<b>灰</b>＝与左边相同（读音对它是中性的），<b>蓝</b>＝不同（整行会带底色）。名字旁挂<b style="color:#8a5410">多音</b>标的，说明它含多音字——鼠标停上去能看到全部读法和「名用读」是哪一读。</div>`;
    // P104：并列档里怎么挑——纸上不给表（会多一页），指到生成页那个可点的比较器
    if (TI && TI.some(t => t.tieN > 1)) {
      h += `<div class="mini" style="margin:2px 0 0;color:#8b95a6">同一档里的名字，纸上只给分；要并排看它们在「同名量级／顺口明细／粤语收口／已知坑／换口径稳不稳」上的差别，到生成页点那个「并列N·比一比」。</div>`;
    }
    // P85：单字名不估同名人数——把「为什么不给数」写在表下面，而不是留一行「—」让人猜
    if (list.length && isOne(list[0])) {
      const iv0 = ivOf(list[0], ctx.surname) || {};
      const cc = iv0.year_core || iv0.year || [0, 0];
      const ww = iv0.year || cc;
      const qb = (typeof APP !== "undefined" && APP.Q_BAND) || [0.03, 0.11];
      const qDef = (typeof APP !== "undefined" && APP.Q_DEFAULT) || 0.06;
      const qNow = iv0.q || qDef;
      const qWho = Math.abs(qNow - qDef) < 1e-9
        ? `我们按默认 ${qNow.toFixed(2)} 当点值`
        : `你把 q 调到了 <b>${qNow.toFixed(2)}</b>（默认 ${qDef.toFixed(2)}）`;
      // 到了一端就别再说「换成这一端 ×1.0」——那种句子读起来像在绕人
      const qRel = [];
      if (Math.abs(qNow - qb[1]) > 1e-9) qRel.push(`换成上界 ${qb[1].toFixed(2)} 一起 ×${(qb[1] / qNow).toFixed(1)}`);
      else qRel.push(`你已经在上界 ${qb[1].toFixed(2)}（再大就与 2021 年榜冲突）`);
      if (Math.abs(qNow - qb[0]) > 1e-9) qRel.push(`换成下界 ${qb[0].toFixed(2)} 一起 ×${(qb[0] / qNow).toFixed(1)}`);
      else qRel.push(`你已经在下界 ${qb[0].toFixed(2)}（再小就没有任何依据）`);
      if (Math.abs(qNow - qDef) > 1e-9) qRel.push(`换回默认 ${qDef.toFixed(2)} 一起 ×${(qDef / qNow).toFixed(1)}`);
      h += `<div class="note" style="margin-top:8px">单字名的「同名」按 <b>E = 出生数 × 姓占比 × q × U</b> 估：U 是该字用字占比（与两字名同一张表），<b>q 是「新生儿里取单字名的比例」——官方没有直接公布，${qWho}</b>。表里这一栏是「只算有证据的同音字」：<b>${fmtW(cc[0])}—${fmtW(cc[1])} 人/年</b>；若把名池外同音字按 0.08% 全补进来，上界会到 <b>${fmtW(ww[1])} 人/年</b>——这条宽出来的部分不是估计，是「我们不知道还有多少同音字」的代价。<br>
<b>q 的上界 ${qb[1].toFixed(2)} 有出处，下界 ${qb[0].toFixed(2)} 没有</b>：2021 年报告公布了新生儿女/男 top10 共 20 个名字及其人数，<b>里面一个单字名都没有</b>；榜是按人数排的，所以任何单字名都低于该性别第 10 名门槛——拿门槛除以「出生数 × 最热字用字占比」，算得 q 必须小于 9.1%（男）／10.5%（女），取宽的一侧写 ${qb[1].toFixed(2)}。反过来，单字名若都用冷字，人数低于门槛就永远不登榜，<b>再大的 q 也不与数据冲突</b>，所以下界只能留常识值 ${qb[0].toFixed(2)}。<br>
q 的影响是<b>等比</b>的：现在这一栏按 ${qNow.toFixed(2)} 算；${qRel.join("；")}。想直接看那两端的数，回表单把「单字名同名假设」滑到最左／最右重新生成一次（滑杆只能在 ${qb[0].toFixed(2)}—${qb[1].toFixed(2)} 之间动：再往右就与 2021 年榜冲突，再往左没有任何依据）。所以单字名的同名只用来比「谁更重」，别拿它当人数报表。</div>`;
    }
    // P27 候选横评：一页并排看完，给家人一起挑
    const xvRow = s => {
      const cs = [...s.given].map(c => MAP[c] || { c: c, w: "" });
      const weak = cs.some(c => (c.l || "S") !== "S");
      const isGen = ctx.gen && s.given.indexOf(ctx.gen) >= 0;
      const p = s.parts || {};
      const clTxt = s.cl && s.cl.length ? (s.cl.some(t => t.indexOf("同音") >= 0) ? "黏连" : "略像") : "";
      return `<tr><td class="sc">${s.total.toFixed(3)}</td><td><b>${esc(s.name)}</b></td>
<td>${cs.map(c => `${esc(c.c)}<span class="mini">${esc(c.w || "—")}</span>`).join("·")}</td>
<td class="mini">${(() => { const w = neWu(s); return w ? w.ren + "/" + w.di + "/" + w.zong : "—"; })()}</td>
<td>${esc(s.sancai)}</td><td class="mini">${(p.phonetic == null ? "—" : p.phonetic.toFixed(2))}</td>
<td class="mini">${clTxt ? `<span style="color:#3145a5">${clTxt}</span>` : "—"}</td>
<td class="mini">${ctx.dupMode === "sound" ? fmtDup(s.dupSound != null ? s.dupSound : s.dup) : (ivYr(s, ctx.surname) || fmtDup(s.dupChar != null ? s.dupChar : s.dup))}</td>
<td class="mini">${weak ? '<span style="color:#a2540a">补位</span>' : ""}${isGen ? '<span style="color:#5b6b8c">·辈分</span>' : ""}${((residAnc(s, ctx.surname) || {}).kind || "").indexOf("aa") === 0 ? '<span style="color:#7a4ba8">·全龄</span>' : ""}</td></tr>`;
    };
    h += `<div class="xv-wrap">
<div class="mini" style="font-weight:600;color:var(--ink);margin:16px 0 4px">候选横评（${list.length} 名并排看，打印时单独一页）</div>
<div class="tw"><table class="xv"><thead><tr><th>分</th><th>姓名</th><th>字义五行</th><th>五格·梅花 人/地/总</th><th>三才（旧·对照）</th><th>顺口</th><th>连读</th><th>同名/年</th><th>标记</th></tr></thead>
<tbody>${list.map(xvRow).join("")}</tbody></table></div>
<div class="mini">标记列：「补位」＝名字里有 S 层之外的字（A/B 层，能看但不算精挑）；「辈分」＝含家长指定的辈分字。连读只提示、不进分（见「这些分数怎么来的」第 8 条）。<b>「五格·梅花」那一列是 P139 起的主口径</b>（天格＝姓、人格＝名+字、地格＝第二字笔画、总格＝姓+名+字+生肖数）；「三才」一列属于旧熊崎氏五格，只作对照、不进分。<span class="mini">手机上为免挤压，五格／三才／连读／标记四列隐藏，逐名详情里仍有。</span></div>
</div>`;
    if (list.capped) {
      h += `<div class="mini" style="margin-top:8px">本次要了 ${list.topAsked} 个候选，这一档只凑出 ${list.length} 个——受「同字不超过 2 次」＋部首／义类配额＋五行门槛限制，当前字库范围最多就这么点，不是程序出错。</div>`;
    }
    if (list.blockedCount) {
      h += `<div class="mini" style="margin-top:8px">已整名剔除 ${list.blockedCount} 个谐音踩雷组合（${(list.blockedSample || []).map(b => `${b.name}→${b.word}`).join("、")}…），剔除不降权。</div>`;
    }

    // 逐名详情
    h += `<h2>${ctx.compare && list.length > 1 ? "四" : "三"}、逐个看</h2><div id="pvCards">`;
    list.forEach((s, i) => {
      const chars = [...s.given].map(c => MAP[c] || { c: c });
      const p = s.parts || {};
      h += `<div class="card pvd" data-total="${s.total.toFixed(6)}" data-or="${(s.or == null ? s.total : s.or).toFixed(6)}">
  <div class="name"><span class="rk">${tRank(i)}.</span> ${esc(s.name)}<span class="sc">${s.total.toFixed(3)}</span>${TI && TI[i].tieN > 1 ? `<span class="mini" style="color:#8b95a6;margin-left:6px">与另外 ${TI[i].tieN - 1} 个名字并列（分差 &lt; 0.003，不分先后）</span>` : ""}</div>
  ${(s.cl && s.cl.length) ? `<div class="mini" style="color:#3145a5">连读提示（不参与打分）：${esc(s.cl.join("；"))}</div>` : ""}
  <div class="tw"><table class="chr"><thead><tr><th>字</th><th>拼音</th><th>字义五行</th><th>证据</th><th>库层</th><th>雅度</th><th>康/简</th><th>依据</th></tr></thead><tbody>
  ${chars.map(c => `<tr><td><b>${esc(c.c)}</b></td><td>${esc(c.p)}</td><td>${esc(c.w)}</td><td>${esc(c.g)}</td>
    <td class="mini">${esc(TIER[c.l] || c.l || "")}</td><td class="mini">${esc(TASTE[c.t] || "")}</td>
    <td class="mini">${c.kx == null ? "—" : c.kx}/${c.cn == null ? "—" : c.cn}</td><td class="mini">${esc(c.b)}</td></tr>`).join("")}
  </tbody></table></div>
  ${wxBasis(chars)}
  <div class="why">
    <div>分项：五行契合 <b>${p.element}</b>　喜用覆盖 <b>${p.coverage}</b>　顺口 <b>${p.phonetic}</b>　字质 <b>${p.quality}</b>　字形 <b>${p.shape}</b>　雅度 <b>${((p.taste || 0) * 4 + 1).toFixed(1)}/5</b>　稀缺舒适 <b>${p.rarity}</b>　搭配 <b>${p.colloc == null ? 1 : p.colloc.toFixed(2)}</b>　粤语 <b>${p.dialect}</b>${(s.cl && s.cl.length) ? `　连读 <b>${s.cl.length > 1 ? "两处" : "提示"}</b>` : ""}　同名 <b>${fmtDup(s.dupChar != null ? s.dupChar : s.dup)}</b>·同音 <b>${fmtDup(s.dupSound != null ? s.dupSound : s.dup)}</b></div>
    ${dpLine(s, ctx)}
    ${s.euph ? `<div>顺口度 ${s.euph.pattern}：${esc(s.euph.notes.join("、")) || "无特别加减"}</div>` : ""}
    ${polyLine(s, ctx)}
    <div>${ivTxt(s, ctx.surname)}</div>
    <div>${sivTxt(s, ctx.surname)}</div>
    <div>分年代（P33）：${ancTxt(s, ctx.surname)}</div>
    ${sageTxt(s) ? `<div>${sageTxt(s)}</div>` : ""}
    <div class="mini" style="color:#8b95a6">旧五格（熊崎氏，本版已不进分，只留作对照·${modeTxt}）：天 ${s.wuge.天格}／人 ${s.wuge.人格}／地 ${s.wuge.地格}／外 ${s.wuge.外格}／总 ${s.wuge.总格}　·　三才 ${esc(s.sancai)}</div>
    ${nevTxt(s)}
    ${bandTxt(s, ctx)}
    <div>粤拼：${chars.map((c, k) => `${esc(c.c)} ${esc((s.cant || [])[k] || c.j || "—")}`).join("｜")}${(s.cantHit || []).length ? `　<span style="color:#a2540a">忌讳命中：${esc(s.cantHit.join("、"))}</span>` : "　连读无撞音"}${(() => {
      if (!(typeof APP !== "undefined" && APP.dialBlind)) return "";
      const b = APP.dialBlind([s], ctx.surname || "", dialect);
      if (!(dialect > 0)) return '　<span class="mini" style="color:#a2540a">方言项已关闭（权重 0），这名的字一个都没查</span>';
      return `　<span class="mini" style="color:#8b95a6">姓${b.surLen > 1 ? "（" + b.surLen + " 字）" : ""}另有 ${b.unchecked} 字未查（「姓＋名」连读的意思）</span>`;
    })()}</div>
    ${(() => {   /* P95：文献里记下的具体坑，逐候选撞一次 */
      if (!(typeof APP !== "undefined" && APP.knownPit)) return "";
      const p = APP.knownPit(ctx.surname || "", s.given || "");
      if (!p) return "";
      return `<div style="color:#a2540a"><b>已知坑：</b>${esc(p.whole)}——这个名字的前几个字与它逐字相同，讲粤语的家人可能会那样听。这条不是我推的，是别人已经踩过、有报道记下来的。</div>`;
    })()}
    <div>音韵路：${chars.map((c, k) => `${esc(c.c)} 字义${esc(c.w)}·音韵${esc(c.y || "—")}(${esc((s.dualHit || [])[k] || "—")})`).join("｜")}</div>
  </div>
</div>`;
    });

    h += `</div>`;
    // P48：先给「为什么这么少」，再给口径总表；分享码不带统计时如实说明
    h += (ctx.stat ? whyBlock(ctx.stat, ctx.strictStat, ctx.relaxFutile)
      : (ctx.fromCode ? '<details class="cal" style="margin:10px 0"><summary>这次为什么只凑出这么几个（点开看）</summary><div class="mini" style="margin-top:8px;color:#666">这份报告是从分享码解出来的：码里只带名字、分数和命盘，没带「每道闸拦掉多少」的统计。想要那组数字，请在生成页重跑一次。</div></details>' : ""));

    // P53：会话内比过的几档
    if (ctx.hist && ctx.hist.length > 1) h += histTable(ctx.hist, ctx);

    // P50：点过「算一下」才有的配额试算表
    if (ctx.probe) h += probeTable(ctx.probe);

    // P38 口径总表（独立一节，放在分数说明之前）
    h += calTable();

    // P70：每个数字是谁说的
    h += srcTable();

    // 口径说明
    h += `<h2>${ctx.compare && list.length > 1 ? "五" : "四"}、这些分数怎么来的</h2><div class="card mini">
  <div><b>1. 喜用不是估算。</b>四柱、旺衰、格局、调候、喜用由 <code>bazi_core</code> 在浏览器里原样计算（调候／格局／旺衰三派仲裁，含从格识别），与命令行同源同值。</div>
  <div><b>2. 81 数理吉凶不做判定、不计分。</b>同一名字换一套笔画口径，五格数就变、吉凶结论跟着翻，说明它不是名字的属性；本工具只把它当书写习惯的副产品。</div>
  <div><b>3. 粤语方言只扣分、不加分。</b>完全同音忌讳 −0.5、名内粤拼重复 −0.3（<b>异调近音这一档已撤</b>：粤语异调即异词，实测会把瑞／珊／鸿这类字误判），用来避险，不用来选优。权重由用户调（本次 ${dialect.toFixed(2)}）。<br>${coverTxt()}${surTxt(ctx.surname) ? "<br>" + surTxt(ctx.surname) : ""}${(() => {
      if (!(typeof APP !== "undefined" && APP.blindText)) return "";
      const t = APP.blindText(list, ctx.surname || "", dialect, true);
      return t ? "<br><b>这一批到底查了多少：</b>" + t : "";
    })()}</div>
  <div><b>4. 音韵路只作旁证。</b>中古五音五行与字义五行同值才加 0.10×同值率；全库同值率仅 16.4%，所以绝不用它覆盖字义取值。</div>
  <div><b>5. 顺口度是算出来的，不是感觉。</b>只吃声母／韵母／声调：三音节平仄全交替 +0.16、全同 −0.20；相邻同调 −0.07、上声连读 −0.06（要变调）；字间双声／叠韵各 −0.09、同音节 −0.25；去声收尾 +0.06、上声收尾 −0.05；末字韵母开口（含 a/o/e）+0.08、细音 −0.03；全名鼻音连缀 −0.05。基线 0.60，每条加减都在「逐个看」里列出来。名字里的多音字先按整名语境取读；家长也可以在生成页把它点成另一读，那时这一项重算，报告开头「读音调整」把改动前后两版并排列出。</div>
  <div><b>6. 同名人数只是量级。</b>「同名/年」＝同龄同名约几人（另有「同音族」＝听起来一样，子涵＝梓涵＝紫涵，按音节族求和、不分声调），用 2020 年公安部姓名报告的用字热度 + 百家姓人口占比估，误差约 ±2—3 倍；它只做提醒，不进总分。老名字（张伟、王芳这类）会被低估；「同音/年」按音节族求和，只算名池内的同音字，池外的同音字没算（偏低）。${prov ? `本次按 <b>${prov}</b> 省姓氏集中度调整过（省榜姓氏按省/国占比放大，榜外姓氏按剩余份额统一缩放），省级数据年份与口径见数据文件，量级参考。` : "默认全国口径。"}用字占比分三层：<b>官方字榜</b>（2020／2021 双年 50 字榜，2021 优先、只有 2020 上榜的名次 +10，共 54 字）→ <b>官方名字榜反推</b>（2020／2021 男女 top10 + 2020—2022 名字 top30，共 10 字，上界压在字榜榜尾以下）→ <b>其余按稀缺度估</b>并硬卡 0.08% 上界。全国公开的只有 top50 字榜与 top10／30 名字榜，没有 300+ 字榜，所以这里不铺假精度：查不到证据的字一律按「不会更热」处理。<br><b>分年代双口径（P33）：</b>新生儿榜只描述「这一代怎么起名」，管不到上一代，所以「张伟」「王芳」在旧模型里只有 0.1 人/年。现在把官方<b>全龄</b>数据并列成第二把尺：<b>表6／表8</b>（全国最多的 10 个单字名／双字名，附绝对人数：伟 323.6 万、秀英 216.9 万）直接给「全国同名总人数」；<b>表2</b>（全国姓名前 10）只有名次没有人数，只报「同档约 20—30 万人」；<b>表3</b>（全龄名字 50 字）只说明「整名都是老一代常用字、同龄口径会低估」。反过来，新生儿榜实测（2021 表2／表3：沐宸 22,958 人/年）直接替换模型值——<b>有实测就不用估</b>。两把尺单位不同（人/年 vs 人），本报告并列显示、各自标注口径，<b>不做加权合并</b>。<br><b>同音也分年代（P34）：</b>「同音/年」只在 1,223 字名池内求和，所以「秀英／秀兰」这种上一代的名字，同音会被算成很小；而这些字的读音（英 全龄第 1、秀 第 5、芳 第 20）恰恰是上一代超高频。本轮把全龄 50 字的同音节成员单独列出来，只做提示、<b>不乘系数</b>——两代人不共享同一张字表，硬凑一个中间口径只会两头都不真。<br><b>区间化（P35）：</b>把单点改成区间，但<b>两把尺各开各的、永不拼成一个数</b>。同龄尺（人/年）：走官方实测的（新生儿榜）误差只剩「姓与名独立」这一步，给 ×0.75—1.35；走模型的给 ×0.4—2.5（就是上面说的 ±2—3 倍）。全龄尺（人，不是每年）：官方人数本身是准的，偏低的是「按姓分摊」这一步，所以只向上开 ×1.0—1.35；只有名次没有人数时照抄官方档位 20—30 万人；只知是老一代常用字、没有名字级人数时<b>宁可不给上界</b>——缺数据不等于可以给个宽区间。所以你不会在这里看到「1.3 到 6 万」这种数：单位不同，加不起来。<br><b>同音也开区间（P37）：</b>「同音/年」的已知缺口是名池外的同音字没算（正文早说过「偏低」）。这一轮不再用系数拍，改成用 P32 已有的上界规则补出上界：<b>池外同音字一律按「无证据字的上界 0.08%」计入</b>，加在池内求和之上。于是区间宽度由「这个音节到底缺多少字」自动决定——han 族池内 6／全表 15（缺 9 字，区间 ×1.05），fu 族池内 11／全表 43（缺 32 字，区间 ×34）。上界是<b>规则允许的最大值</b>，不是「我们估计真有这么多」：池外字越多它越宽，这是「缺字」的代价，宁可宽也不假精确。顺带修掉一个前后端不一致的旧 bug：池外常用字（「一」）在浏览器里只拿到 0.0003 的兜底值，Python 侧却是 0.0068（官方字榜第 6 位），同音/年两边差了 20 倍以上；现在两端都先查字榜再兜底。</div>
  <div><b>7. 证据档位。</b>A 说文本义明确／B 通行字书本义明确／C 仅常用义可推／D 弃权（无定向）。D 档不参与五行契合的分子，只按 0.15 的中性值存在。</div>
  <div><b>8. 姓名连读只提示、不进分。</b>姓与名首字同音节（陈辰 chén chén、李丽 lǐ lì）、同声母同调、或全名三字同调，只在候选表打「连读」标、在详情说一句。不给权重有三个理由：顺口度里本来就有「同音节 −0.25」；粤语 陈 can4／辰 san4 根本不同音；叠字小名本身合法。与谐音踩雷分开——踩雷整名剔除，连读照常排名。</div>
  <div><b>9. 常用度（稀缺舒适）主口径是《通用规范汉字表》。</b>一级（常用，3,500）／二级（次常用，3,000）／三级（姓氏地名科技，1,605）／表外，一级内部再用 Unihan <code>kFrequency</code> 细分。<b>为什么换</b>：旧口径只有语料字频一张表，1.8 万名之后被截断（字频记 0、稀缺度记 1.0），瑶／璐／璎／祎／芊／芮这些雅字全被当成「极生僻」，重名风险与舒适度两路同时偏；现在字频只留作报告里的辅助列，不参与打分。这一项只判「别人认不认得、打不打得出」，<b>不</b>对「太常见」扣分——满街感是第 6 条那一层的事，两处不重复罚同一件事。</div>
  <div><b>10. 每个数字都标了是谁说的。</b>报告里凡是关键数字后面都挂一个小标签：<b>core</b>＝bazi_core 算的、<b>stat</b>＝本项目统计表查的、<b>est</b>＝估算区间、<b>calc</b>＝按权重加权算出来的分。上面那张「每个数字是谁说的」表把这四类的软处逐条写了。<b>为什么要标</b>：不标的时候，「置信 0.85」「同名 0.2 人/年」「五行契合 0.95」看起来是同一种东西，其实一个是算法结论、一个是 ±2—3 倍的量级、一个是加权后的分——混着看就会把估算当事实。</div>
</div>`;

    h += credCard(ctx);

    h += `<div class="foot">由「起名助手 · 精算版」生成　·　${stamp}　·　字库 1,324 字（S/A/B 三层）　·　引擎 ${esc(prof.version || "")}　·　辩证参考，最终由家长决定</div>`;
    return h;
  }

  /* P208：导出的独立报告原来直接把 CURRENT 原样交进来，而 CURRENT.list 里的 Scored 并没有
     pack 里那两样（or 与 po）——所以「读音调整」块和「看哪一版」开关在导出文件里根本不出现。
     这里补一次：用页面上的 APP.ruleTotals 把 or 算出来、把这次生效的覆盖表挂到 ctx.poly 上。
     拷贝一层再写，不动 CURRENT 里的对象（否则用户撤掉覆盖后，页面上会留着一份过期的 or）。 */
  function hydrate(ctx) {
    if (!ctx || !ctx.list) return ctx;
    const out = Object.assign({}, ctx, { list: ctx.list.map(s => Object.assign({}, s)) });
    const po = (global.APP && APP.getPolyOv) ? APP.getPolyOv() : {};
    const _po = {};
    Object.keys(po).forEach(k => { if (po[k]) _po[k] = po[k]; });
    if (Object.keys(_po).length) {
      out.poly = _po;
      out.polyW = (global.APP && APP.rulePhonWeight) ? APP.rulePhonWeight() : null;
    }
    /* P210：即使一个字都没改过，含多音字的名字也要带 or——诊断列常年显示 */
    const polyHas = (global.APP && APP.polyHas) ? APP.polyHas : null;
    const hit = out.list.filter(s => [...String(s.given || "")].some(c => _po[c] || (polyHas && polyHas(c))));
    if (hit.length && global.APP && APP.ruleTotals) {
      let m = {};
      try { m = APP.ruleTotals(hit.map(s => s.name)) || {}; } catch (e) { m = {}; }
      out.list.forEach(s => { if (m[s.name] != null) s.or = Math.round(m[s.name] * 1000) / 1000; });
    }
    return out;
  }

  function build(ctx) {
    ctx = hydrate(ctx);
    _gate = (ctx && ctx.gate) || "auto";      // P47：报告里的门槛说明跟着这次实际用的那一态
    return `<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>起名报告 · ${esc(ctx.surname)}姓</title>
<style>${CSS}</style></head><body><div class="wrap">${body(ctx)}</div>${(ctx.list || []).some(s => s.or != null) ? `<script>(${polySwitchBind.toString()})();<\/script>` : ""}</body></html>`;
  }

  /* ---------- 只读页数据编解码 ---------- */
  const r2 = v => Math.round(v * 100) / 100;

  function pack(ctx) {
    const chars = {};
    /* P207：读音覆盖随码走，并且把「按规则读应为多少分」一起带上——
       只读页没有多音规则表以外的能力，也算不了「如果不覆盖是多少」，
       所以这个数必须在生成页算好放进码里，不能让收到链接的人自己去猜。 */
    const _pov = (global.APP && APP.getPolyOv) ? APP.getPolyOv() : {};
    const _po = {};
    Object.keys(_pov).forEach(k => { if (_pov[k]) _po[k] = _pov[k]; });
    /* P209 之前：只有「你手动改过读音」才把 or 带进码里。
       P210：改成「只要这个名字含多音字就带」——诊断列要常年显示，不能等用户动手才出现。 */
    let _ruleMap = {};
    if (global.APP && APP.ruleTotals && APP.polyHas) {
      const _hitNames = ctx.list.filter(s => [...String(s.given || "")].some(c => _po[c] || APP.polyHas(c))).map(s => s.name);
      if (_hitNames.length) { try { _ruleMap = APP.ruleTotals(_hitNames) || {}; } catch (e) { _ruleMap = {}; } }
    }
    const list = ctx.list.map(s => {
      [...s.given].forEach(c => {
        if (chars[c] || !(global.APP && global.APP.MAP)[c]) return;
        const d = global.APP.MAP[c];
        chars[c] = [d.c, d.p, d.w, d.g, d.l, d.t, d.kx, d.cn, d.b, d.y, d.j];
      });
      return {
        n: s.name, g: s.given, t: Math.round(s.total * 1000) / 1000,
        /* P207：不覆盖时这一名是多少分（只在有覆盖、且这名用到了被改的字时才带） */
        or: (_ruleMap[s.name] == null ? null : Math.round(_ruleMap[s.name] * 1000) / 1000),
        w: [s.wuge.天格, s.wuge.人格, s.wuge.地格, s.wuge.外格, s.wuge.总格],
        c: s.sancai, o: s.tones, r: s.renWx,
        p: { element: r2(s.parts.element), coverage: r2(s.parts.coverage), taste: s.parts.taste,
             phonetic: r2(s.parts.phonetic), quality: r2(s.parts.quality), shape: r2(s.parts.shape),
             rarity: r2(s.parts.rarity), dialect: r2(s.parts.dialect), dp: r2(s.parts.dupPen || 0), co: r2(s.parts.colloc == null ? 1 : s.parts.colloc),
             cl: (s.clash && s.clash.items && s.clash.items.length) ? s.clash.items.map(i => i.text) : null },
        k: s.cant, h: s.cantHit, d: s.dualHit,
        dp: s.dup == null ? null : Math.round(s.dup * 100) / 100,
        dc: s.dupChar == null ? null : Math.round(s.dupChar * 100) / 100,
        ds: s.dupSound == null ? null : Math.round(s.dupSound * 100) / 100,
        eu: s.euph ? [s.euph.score, s.euph.pattern, s.euph.notes] : null,
        /* P139：五格·梅花明细（吉凶档＋三卦），只存单字码，约 30 字节/名 */
        sn: !s.shapeNE ? null : (s.shapeNE.ok === false ? ["x", s.shapeNE.why]
          : [s.shapeNE.score, s.shapeNE.energy, s.shapeNE.plum,
             s.shapeNE.pts.map(p => FT_CODE(p.f)).join(""), s.shapeNE.pts.map(p => p.k).join("/"),
             s.shapeNE.upper + s.shapeNE.lower, s.shapeNE.moving,
             s.shapeNE.stages.map(g => g.hex + "|" + FT_CODE(g.f)).join("/"),
             /* 每个能量点的笔画数——只读页要显示「天 8／人 26」就必须把值也带上，
                否则远端 unpack 出来的点只有吉凶、没有数（P139 上线后第一眼就撞见）。 */
             s.shapeNE.pts.map(p => p.v).join("/")])
      };
    });
    const pr = ctx.prof;
    return {
      /* P147：算法版本号随码走，只读页用它区分「这份分数是哪一版算的」 */
      av: (global.DATA && DATA.meta && (DATA.meta.engine || DATA.meta.ver)) || null,
      /* P207：{"朝":"cháo"} —— 用户在这一盘里指定的读法（只收真实存在的读法） */
      po: Object.keys(_po).length ? _po : null,
      /* P207：这一盘顺口度实际权重——「差只从这一路来」这句话要能对上账，就不能写死 20% */
      pw: (Object.keys(_po).length && global.APP && APP.rulePhonWeight) ? APP.rulePhonWeight() : null,
      v: 1, s: ctx.surname, b: ctx.birth, x: ctx.sex, m: ctx.mode, t: ctx.tier,
      dl: ctx.dialect, dw: ctx.dupW || 0, du: ctx.dual ? 1 : 0, cq: ctx.compare ? 1 : 0, pv: ctx.prov || "", dm: ctx.dupMode || "char",
      gt: ctx.gate || "auto",
      sw: ctx.shapeW == null ? null : Math.round(ctx.shapeW * 100) / 100,   // P139：字形（五格·梅花）权重随码走
      we: ctx.elementW == null ? null : Math.round(ctx.elementW * 100) / 100,  // P174：五行契合权重随码走（老码没有 → null → 按 0 算）
      q1: ctx.singleQ == null ? null : Math.round(ctx.singleQ * 1000) / 1000,   // P88：q 随码走，否则分享页会按默认 0.06 重算
      rq: ctx.quota ? ctx.quota.radQ : null, sq: ctx.quota ? ctx.quota.semQ : null,   // P51：名额约束随码走
      b2: (ctx.quota && ctx.quota.both) || (ctx.both || null),   // P138：两字同补三态随码走（老码没有 → null → 报告写「未记录」）
      bd: typeof ctx.band === "string" ? ctx.band : ((ctx.band && ctx.band.mode) || null),
      /* P144：按位定向五行随码走。不带上，只读页会以为「喜用覆盖」还计入 → 分与名单都对不上。 */
      wx: (ctx.wx1 && ctx.wx1.length) || (ctx.wx2 && ctx.wx2.length) ? [ctx.wx1 || [], ctx.wx2 || []] : null,
      bi: (function () {   // P141：扫描结果随码走，只读页不再重算（它没装 nameeval.js）
        const b = ctx.bandInfo || (ctx.band && ctx.band.x ? ctx.band : null);
        if (!b) return null;
        return { m: (typeof ctx.band === "string" ? ctx.band : b.mode) || "off",
          x: b.x || [], t3: b.top3 || [], sk: b.skipped || [],
          h: b.hitPicked == null ? null : b.hitPicked, d: b.dist || null, f: !!b.fellBack,
          ps: b.pairs || null, x24: b.x24 || null,
          /* P147：拆分明细与父母姓笔画随码走——只读页没有 nameeval.js，不带上就只能显示一句空话 */
          sp: (function () {
            try {
              var g = splitGroups({ bandInfo: b, band: b });
              return g && g.length ? g : null;
            } catch (e) { return null; }
          })(),
          fsp: (b.fs || b.ms) ? [b.fs || null, b.ms || null] : null };
      })(),
      gx: ctx.gen ? [ctx.gen, ctx.genPos || 0] : null,
      pr: [pr.bazi, pr.version || "", pr.dayGan || "", pr.dayWx || "", pr.tag || "", pr.geju || "",
        pr.favored || [], ((pr.caution || []).concat(pr.disliked || [])), pr.tiaohou || [],
        pr.confidence || 0, pr.status || "",
        /* P142b：五行权重随码走。不带上，分享页只能按「全 0.3」的中性权重重算，
           带内试算的「过五行硬门槛」会一个都不剩（实测 16,181 → 0），那是假数。 */
        pr.weights || null],
      bl: [ctx.list.blockedCount || 0, (ctx.list.blockedSample || []).map(x => [x.name, x.word])],
      cp: [ctx.list.capped ? 1 : 0, ctx.list.topAsked || 0],
      // P81：口径快照随链接走（数字而已，约 +60 字节）。老链接没有这一项，unpack 后 cred=null，回落当前 data.js
      c: credSnap(ctx),
      ch: chars, l: list
    };
  }

  function unpack(p) {
    const pr = p.pr;
    const prof = {
      bazi: pr[0], version: pr[1], dayGan: pr[2], dayWx: pr[3], tag: pr[4], geju: pr[5],
      favored: pr[6], caution: pr[7], disliked: [], tiaohou: pr[8], confidence: pr[9], status: pr[10],
      weights: pr[11] || null
    };
    const MAP = {};
    Object.keys(p.ch).forEach(c => {
      const a = p.ch[c];
      MAP[c] = { c: a[0], p: a[1], w: a[2], g: a[3], l: a[4], t: a[5], kx: a[6], cn: a[7], b: a[8], y: a[9], j: a[10] };
    });
    const list = p.l.map(o => ({
      name: o.n, given: o.g, total: o.t,
      /* P207：按规则读应为多少（老码没有这一项 → null → 报告不编一句「应为」） */
      or: (o.or == null ? null : o.or),
      wuge: { 天格: o.w[0], 人格: o.w[1], 地格: o.w[2], 外格: o.w[3], 总格: o.w[4] },
      sancai: o.c, tones: o.o, renWx: o.r, parts: o.p,
      cant: o.k, cantHit: o.h, dualHit: o.d, dup: o.dp, dupChar: o.dc, dupSound: o.ds,
      cl: (o.p && o.p.cl) || null,
      shapeNE: !o.sn ? null : (o.sn[0] === "x" ? { ok: false, why: o.sn[1] }
        : { ok: true, score: o.sn[0], energy: o.sn[1], plum: o.sn[2],
            pts: (() => {
              const ks = String(o.sn[4] || "").split("/"), vs = String(o.sn[8] || "").split("/");
              return String(o.sn[3] || "").split("").map((f, i) => ({ f: f, k: ks[i] || "", v: vs[i] === "" || vs[i] == null ? null : Number(vs[i]) }));
            })(),
            gzGua: o.sn[5], moving: o.sn[6],
            stages: String(o.sn[7] || "").split("/").filter(Boolean).map(x => { const a = x.split("|"); return { hex: a[0], f: a[1] }; }) }),
      euph: o.eu ? { score: o.eu[0], pattern: o.eu[1], notes: o.eu[2] || [] } : null
    }));
    list.blockedCount = p.bl[0];
    if (p.cp) { list.capped = !!p.cp[0]; list.topAsked = p.cp[1]; }
    list.blockedSample = (p.bl[1] || []).map(a => ({ name: a[0], word: a[1] }));
    var cred = p.c ? credFromSnap(p.c) : null;
    return { surname: p.s, birth: p.b, sex: p.x, mode: p.m, tier: p.t, dialect: p.dl, dual: !!p.du, prov: p.pv || "", dupMode: p.dm || "char", dupW: p.dw || 0,
             poly: p.po || null, polyW: (p.pw == null ? null : p.pw),
             cred: cred,
             shapeW: p.sw == null ? null : p.sw,
             elementW: p.we == null ? 0 : p.we,
             gen: p.gx ? p.gx[0] : "", genPos: p.gx ? p.gx[1] : 0,
             compare: !!p.cq, gate: p.gt || "auto",
             singleQ: p.q1 == null ? null : p.q1,
             quota: (p.rq != null || p.sq != null || p.b2) ? { radQ: p.rq, semQ: p.sq, both: p.b2 || null } : null,
             wx1: (p.wx && p.wx[0]) || [], wx2: (p.wx && p.wx[1]) || [],
             av: p.av || null,
             band: (p.bi || p.bd) ? { mode: (p.bi && p.bi.m) || p.bd || "off", x: (p.bi && p.bi.x) || [],
               pairs: (p.bi && p.bi.ps) || null, x24: (p.bi && p.bi.x24) || null,
               sp: (p.bi && p.bi.sp) || null, fs: (p.bi && p.bi.fsp) ? p.bi.fsp[0] : null,
               ms: (p.bi && p.bi.fsp) ? p.bi.fsp[1] : null,
               top3: (p.bi && p.bi.t3) || [], skipped: (p.bi && p.bi.sk) || [],
               hitPicked: p.bi ? p.bi.h : null, dist: (p.bi && p.bi.d) || null,
               fellBack: !!(p.bi && p.bi.f), fromCode: true } : null,   // P141：分享页直接拿码里的带子
             prof, list, MAP };
  }

  /* P81 口径快照：只装「核对结论」用的数字，不装文案。
     顺序固定，长度固定；解码时不认识的尾巴一律忽略（向前兼容）。 */
  function credSnap(ctx) {
    var c = (ctx && ctx.cred) || (global.DATA && DATA.meta && DATA.meta.cover) || null;
    if (!c) return null;
    var ck = c.chk || {}, yk = c.yChk || {}, cr = c.cred || {};
    var ver = (global.DATA && DATA.meta && (DATA.meta.engine || DATA.meta.ver)) || "";
    return [c.cantN || 0, Math.round((c.cantPct || 0) * 10), c.poolN || c.cantN || 0,
            ck.n || 0, ck.ok || 0, yk.n || 0, yk.ok || 0, yk.diff || 0,
            cr.dualN || 0, cr.dualBad || 0, Math.round((cr.impact || 0) * 1e6), ver];
  }
  function credFromSnap(a) {
    if (!a || !a.length) return null;
    var z = function (i) { return a[i] == null ? 0 : a[i]; };
    return { cantN: z(0), cantPct: z(1) / 10, poolN: z(2), cantSrc: "unihan",
             chk: { n: z(3), ok: z(4) }, yChk: { n: z(5), ok: z(6), diff: z(7) },
             cred: { dualN: z(8), dualBad: z(9), impact: z(10) / 1e6 },
             none: ["闽南语", "吴语", "客家话"], v: a[11] || "" };
  }

  function b64url(u8) {
    let s = "";
    for (let i = 0; i < u8.length; i += 0x8000) s += String.fromCharCode.apply(null, u8.subarray(i, i + 0x8000));
    return btoa(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  }
  function unb64url(str) {
    const s = atob(str.replace(/-/g, "+").replace(/_/g, "/"));
    const u8 = new Uint8Array(s.length);
    for (let i = 0; i < s.length; i++) u8[i] = s.charCodeAt(i);
    return u8;
  }

  async function deflate(u8) {
    if (typeof CompressionStream === "undefined") return null;
    try {
      const cs = new CompressionStream("deflate-raw");
      const w = cs.writable.getWriter(); w.write(u8); w.close();
      const ab = await new Response(cs.readable).arrayBuffer();
      return new Uint8Array(ab);
    } catch (e) { return null; }
  }
  async function inflate(u8) {
    if (typeof DecompressionStream === "undefined") throw new Error("浏览器不支持解压");
    const ds = new DecompressionStream("deflate-raw");
    const w = ds.writable.getWriter(); w.write(u8); w.close();
    const ab = await new Response(ds.readable).arrayBuffer();
    return new Uint8Array(ab);
  }

  async function link(ctx) {
    const json = JSON.stringify(pack(ctx));
    const raw = new TextEncoder().encode(json);
    const z = await deflate(raw);
    const body = z ? "z" + b64url(z) : "0" + b64url(raw);
    return SHARE_BASE + "#r=" + body;
  }

  async function decode(hash) {
    const m = /[#&]r=([^&]+)/.exec(hash || "");
    if (!m) throw new Error("链接里没有报告数据");
    const tag = m[1][0], payload = unb64url(m[1].slice(1));
    const raw = tag === "z" ? await inflate(payload) : payload;
    return unpack(JSON.parse(new TextDecoder().decode(raw)));
  }


  /* ---------- P28 定稿卡：A4 竖版严格一页 ---------- */
  const PRAISE = {
    "滋润": "如清泉润物，润而不争", "清澄": "澄澈见底，心里不乱", "洗涤": "浣尽浮尘，干净自持",
    "流泉": "如活水长流，日渐有功", "海天": "胸有海域，眼里有天", "江河": "如江河有源，行远不竭",
    "水边地景": "临水而居，进退从容", "寒冽": "清冽自守，暑气不侵",
    "玉": "温润如琢玉，越磨越亮", "金": "铮然有骨，不媚不俗",
    "草本": "如草木向阳，稳稳生长", "花木": "如花木得时，开在该开的时候",
    "光明": "自带一盏灯，走到哪儿都亮", "天色": "天光在顶，抬头有方向",
    "云气": "行云无心，来去自在", "雨露": "如雨如露，润了自己也润了人",
    "山石": "如石之重，也如石之久", "德性": "守得住善，也守得住底线",
    "学识": "心里有字，遇事不慌", "文采": "文从心出，光华自来",
    "安宁": "处变不惊，安而能定", "喜悦": "肯笑的人运气不会太差",
    "器物": "手中有器，做事有着落", "动作": "肯动肯行，路是自己走宽的",
    "地名": "心怀故土，走得远也记得回来", "形体": "身正影直，不必多言"
  };
  function praiseFor(chars) {
    const a = (chars[0] || {}), b = (chars[1] || {});
    const p1 = PRAISE[a.y] || "", p2 = PRAISE[b.y] || "";
    if (p1 && p2) return `${p1}；${p2}。`;
    if (p1 || p2) return `${p1 || p2}。`;
    const wx = { "水": "如水之柔韧", "木": "如木之生长", "火": "如火之热忱", "土": "如土之厚载", "金": "如金之坚正" };
    const w1 = wx[a.w] || "", w2 = wx[b.w] || "";
    return w1 && w2 ? `愿${w1.replace("如", "")}，也愿${w2.replace("如", "")}。` : "愿其一生清朗，遇事有解。";
  }

  /* ---------- P63 定稿卡上的「为什么是它」 ----------
   * 注意：卡是送家人的，页脚第 20 条定过「卡里不放分数排名与雷点」。
   * 所以这里不是把报告里那条带分数的「差一条」抄过来，而是换成<b>不带总分、不带名次、不做横向比较</b>的
   * 三句可核对的事实（五行落位／调型是否拗口／同名量级）。数字留在报告里，卡上只留「看得懂的话」。 */
  function pageVer() {
    return (global.DATA && DATA.meta && (DATA.meta.engine || DATA.meta.ver)) || "";
  }

  function cardWhy(s, ctx) {
    var MAP = (global.APP && global.APP.MAP) || {};
    var chars = String((s && s.given) || "").split("").map(function (c) { return MAP[c] || { c: c }; });
    var fav = ((ctx && ctx.prof && ctx.prof.favored) || []).slice();
    var bits = [];
    var hit = chars.filter(function (c) { return fav.indexOf(c.w) >= 0; }).map(function (c) { return c.w; });
    var uniq = hit.filter(function (w, i) { return hit.indexOf(w) === i; });
    if (uniq.length) bits.push("两字落在喜用「" + uniq.join("、") + "」上");
    else if (chars.some(function (c) { return c.w === "无定向"; })) bits.push("字义五行有一字无定向，按中性计、不硬凑喜用");
    else bits.push("字义五行取的不是喜用，是家长另眼挑的");
    var t = (s.tones || []).join("-");
    var cl = (s.cl && s.cl.length);
    if (t) bits.push("调型 " + t + (cl ? "（有连读提示，家长已知）" : "，读起来不拗口"));
    var lvl = (typeof APP !== "undefined" && APP.dupLevel)
      ? APP.dupLevel(s.dupChar != null ? s.dupChar : s.dup) : "";
    if (lvl) {
      var heavy = ["偏多", "多", "爆款"].indexOf(lvl) >= 0;
      bits.push("同名量级属「" + lvl + "」" + (heavy ? "，偏多这一条家长已知" : "，不算满街"));
    }
    return bits.join("；");
  }

  function card(ctx, idx) {
    const list = ctx.list, s = list[idx || 0], prof = ctx.prof || {};
    const M = ctx.MAP || (global.APP && global.APP.MAP) || {};
    const chars = [...s.given].map(c => M[c] || { c: c, p: "", w: "", b: "" });
    /* P103：定稿卡上也印并列名次——它是给家人的纸，最容易被当成「第几名」 */
    const cTI = (global.APP && APP.tieIndex) ? APP.tieIndex(list) : null;
    const cRank = cTI ? cTI[idx || 0].rank : (idx || 0) + 1;
    const cTieN = cTI ? cTI[idx || 0].tieN : 1;
    const pron = ctx.sex === "male" ? "他" : ctx.sex === "female" ? "她" : "孩子";
    const spy = (global.DATA && DATA.surnamePy || {})[ctx.surname] || "";
    const py = [spy].concat(chars.map(c => c.p || "")).filter(Boolean).join(" ");
    const w = s.wuge, p = s.parts || {};
    const today = new Date();
    const stamp = `${today.getFullYear()}年${today.getMonth() + 1}月${today.getDate()}日`;
    const bz = (prof.bazi || "").split(/\s+/).filter(Boolean);
    const fav = (prof.favored || []).join("、") || "—";
    const caut = ((prof.caution || []).concat(prof.disliked || [])).join("、") || "—";
    const given = chars.map(c => c.c).join("、");
    const pr = praiseFor(chars);
    return `<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>定稿卡 · ${esc(s.name)}</title>
<style>
  *{box-sizing:border-box;margin:0;padding:0}
  body{background:#eef1f6;font-family:"Songti SC","Noto Serif SC",Georgia,"PingFang SC",serif;color:#20242c;-webkit-print-color-adjust:exact;print-color-adjust:exact}
  .bar{max-width:210mm;margin:14px auto 0;display:flex;gap:10px;justify-content:flex-end}
  .bar button{font:inherit;font-size:13px;padding:7px 14px;border-radius:8px;border:1px solid #c9d6ef;background:#fff;color:#1a4fa0;cursor:pointer}
  .sheet{width:210mm;min-height:297mm;margin:10px auto 30px;background:#fff;padding:15mm 16mm 12mm;display:flex;flex-direction:column;
         box-shadow:0 2px 18px rgba(20,30,50,.12)}
  .top{display:flex;justify-content:space-between;align-items:baseline;border-bottom:1px solid #d8dee9;padding-bottom:5mm}
  .top .k{font-size:9.5pt;letter-spacing:.22em;color:#7a869a}
  .top .d{font-size:9pt;color:#8b95a6}
  .hero{margin:11mm 0 0;text-align:center}
  .nm{font-size:62pt;line-height:1.08;letter-spacing:.06em;font-weight:600}
  .py{font-size:11.5pt;color:#6b7688;letter-spacing:.14em;margin-top:4mm}
  .meta{font-size:10pt;color:#4c5566;margin-top:3mm;letter-spacing:.02em}
  .sec{margin-top:10mm}
  .st{font-size:9.5pt;color:#1a4fa0;letter-spacing:.16em;border-left:2.4px solid #1a4fa0;padding-left:6px;margin-bottom:3mm}
  .four{display:flex;gap:3mm}
  .four div{flex:1;text-align:center;border:1px solid #e1e6ef;border-radius:5px;padding:3mm 0;font-size:12pt;letter-spacing:.1em}
  .four div span{display:block;font-size:8pt;color:#9aa4b4;letter-spacing:.1em;margin-top:1.6mm}
  .row{display:flex;gap:12px;font-size:10pt;color:#3a4252;line-height:1.75;flex-wrap:wrap}
  .row b{color:#111}
  .grid2{display:flex;gap:5mm}
  .chbox{flex:1;border:1px solid #e1e6ef;border-radius:6px;padding:8mm}
  .chbox .ch{font-size:36pt;line-height:1;letter-spacing:.04em}
  .chbox .cp{font-size:9.5pt;color:#7a869a;margin-top:1.6mm}
  .chbox .cw{display:inline-block;font-size:9pt;color:#fff;background:#1a4fa0;border-radius:3px;padding:.8mm 2.4mm;margin-top:2.2mm}
  .chbox .cb{font-size:9.5pt;color:#4c5566;line-height:1.7;margin-top:3mm;max-height:22mm;overflow:hidden}
  table.wg{width:100%;border-collapse:collapse;font-size:9.5pt;text-align:center}
  table.wg th,table.wg td{border:1px solid #e1e6ef;padding:3.2mm 0;font-size:10.5pt}
  table.wg th{background:#f6f8fc;color:#5d6878;font-weight:500;font-size:8.8pt}
  .praise{margin-top:auto;border-top:1px solid #d8dee9;padding-top:5mm}
  .praise .p{font-size:13pt;line-height:1.9;letter-spacing:.04em;text-align:center;color:#14181f}
  .praise .note{font-size:7.8pt;color:#9aa4b4;text-align:center;margin-top:2.4mm;letter-spacing:.04em}
  .foot{margin-top:7mm;padding-top:0;font-size:7.8pt;color:#9aa4b4;line-height:1.6;text-align:center;letter-spacing:.03em}
  /* P83：定稿卡承诺「A4 一页」，实测未压缩时整卡 300.3mm（差 3mm 就顶到第二页），故打印态收紧。 */
  @media print{body{background:#fff}.bar{display:none}.sheet{margin:0;box-shadow:none;min-height:290mm;padding:12mm 14mm 10mm}
    .hero{margin:8mm 0 0}.nm{font-size:54pt}.py{margin-top:3mm}.meta{margin-top:2.4mm}
    .sec{margin-top:7.5mm}.st{margin-bottom:2.4mm}.four div{padding:2.4mm 0}
    .row{line-height:1.65}.chbox{padding:6mm}.chbox .ch{font-size:31pt}.chbox .cb{margin-top:2.4mm;max-height:20mm}
    table.wg th,table.wg td{padding:2.4mm 0}
    .praise{padding-top:4mm}.praise .p{font-size:12pt;line-height:1.75}
    .foot{margin-top:5mm}}
  @page{size:A4;margin:0}
</style></head><body>
<div class="bar"><button onclick="window.print()">打印 / 存为 PDF</button></div>
<div class="sheet">
  <div class="top"><div class="k">起 名 定 稿 卡</div><div class="d">${stamp}　·　字义路 · 精算版</div></div>
  <div class="hero">
    <div class="nm">${esc(s.name)}</div>
    <div class="py">${esc(py)}</div>
    <div class="meta">${esc(ctx.birth || "")}　${ctx.sex === "male" ? "男" : ctx.sex === "female" ? "女" : ""}${ctx.gen ? `　·　辈分字「${esc(ctx.gen)}」` : ""}</div>
    <div class="meta" style="font-size:8.5pt;color:#8b95a6;margin-top:2mm">${list.length} 个候选里的第 <b>${cRank}</b> 名${cTieN > 1 ? `（与另外 ${cTieN - 1} 个并列，分差小于 0.003，不分先后）` : ""}　·　卡片是给家人看的纸，不是排名证书</div>
  </div>
  <div class="sec">
    <div class="st">四 柱 与 喜 用</div>
    <div class="four">${bz.length ? bz.map((x, i) => `<div>${esc(x)}<span>${["年", "月", "日", "时"][i] || ""}</span></div>`).join("") : `<div>—</div>`}</div>
    <div class="row" style="margin-top:3mm"><span>日主 <b>${esc(prof.dayGan || "")}${esc(prof.dayWx || "")}</b></span><span>${esc(prof.tag || "")}</span><span>喜用 <b>${esc(fav)}</b></span><span>慎忌 ${esc(caut)}</span></div>
  </div>
  <div class="sec">
    <div class="st">字 义</div>
    <div class="grid2">${chars.map(c => `<div class="chbox"><div class="ch">${esc(c.c)}</div>
      <div class="cp">${esc(c.p || "")}</div><div class="cw">${esc(c.w || "无定向")}</div>
      <div class="cb">${esc(c.b || "")}</div></div>`).join("")}</div>
  </div>
  <div class="sec">
    <div class="st">五 格 与 读 感</div>
    <table class="wg">
      <tr><th>天格</th><th>人格</th><th>地格</th><th>外格</th><th>总格</th><th>三才</th></tr>
      <tr><td>${w.天格}</td><td>${w.人格}</td><td>${w.地格}</td><td>${w.外格}</td><td>${w.总格}</td><td>${esc(s.sancai)}</td></tr>
    </table>
    <div class="row" style="margin-top:3mm">
      <span>调型 ${esc((s.tones || []).join("-"))}</span>
      <span>顺口 <b>${p.phonetic == null ? "—" : p.phonetic.toFixed(2)}</b></span>
      <span>${isOne(s) ? oneDupTxt(s, ctx) : "同名 " + esc(ivYr(s, ctx.surname) || (fmtDup(s.dupChar != null ? s.dupChar : s.dup) + " 人/年")) + "（" + esc(global.APP ? APP.dupLevel(s.dupChar != null ? s.dupChar : s.dup) : "") + "）"}</span>
      ${(s.cl || (s.clash && s.clash.items && s.clash.items.length)) ? `<span>连读 ${s.cl && s.cl.some(t => t.indexOf("同音") >= 0) ? "黏连（已提示，不建议）" : "略像"}</span>` : ""}
    </div>
    ${cardWhy(s, ctx) ? `<div class="row" style="margin-top:2.4mm"><span style="font-size:9pt;color:#4c5566">为什么是它：<b>${esc(cardWhy(s, ctx))}</b>。</span></div>` : ""}
  </div>
  <div class="praise">
    <div class="p">赠${pron}：${esc(pr)}</div>
    <div class="note">赠言依「${esc(given)}」二字字义自动拼句，可按下笔时的心里话自行改写</div>
  </div>
  <div class="foot">盘 ${esc(prof.version || "")}　·　本页 ${esc(pageVer())}　·　字库 1,324 字　·　辩证参考，最终由家长决定　·　本卡为 A4 一页，打印后可直接存档</div>
</div></body></html>`;
  }

  /* ---------- P71 一页纸家人版：无分数、无排名，只有三组对照 ＋ 三条勾选 ---------- */
  // 字义在字库里是「考据体」：「翠：《说文》卷四·羽部「青羽雀也」·P7 飞禽火」。
  // 家人版要的是能念出来的一句话，所以只留引文本身、去掉标注尾巴。
  function plainGloss(b) {
    var raw = String(b || "");
    var q = raw.match(/「([^」]+)」/);          // 先取引文：考据体里真正的人话在引号里
    if (q) {
      // 「天清也。从日安聲。烏」→「天清」：声训那截不是意思，去掉
      return q[1].split("。从")[0].split("。")[0].replace(/[也矣]$/, "");
    }
    var t = raw.split("；")[0].split("·")[0].replace(/^《[^》]+》/, "").replace(/^本义/, "").trim();
    return t || "（字库未收释义）";
  }

  /* P86：单字名的同名短说法——定稿卡/一页纸要能印在一页上，长解释放报告里 */
  function oneDupTxt(s, ctx, long) {
    const v = ivOf(s, ctx && ctx.surname);
    if (!v) return "同名 未校准（单字名）";
    const cc = v.year_core || v.year || [0, 0];
    const base = "同名 " + fmtW(cc[0]) + "—" + fmtW(cc[1]) + " 人/年（单字名·假设口径）";
    return long ? base : "同名 " + fmtW(cc[0]) + "—" + fmtW(cc[1]) + " 人/年";
  }

  function famFacts(s, ctx) {
    var M = (global.APP && global.APP.MAP) || {};
    var chars = [...s.given].map(function (c) { return M[c] || { c: c, p: "", w: "", b: "", cn: 0, l: "?" }; });
    var fav = ((ctx.prof && ctx.prof.favored) || []);
    var st = chars.reduce(function (a, c) { return a + (c.cn || 0); }, 0);
    var rare = chars.filter(function (c) { return c.l !== "S"; }).map(function (c) { return c.c; });
    var hit = chars.filter(function (c) { return fav.indexOf(c.w) >= 0; });
    // P86：单字名也有同名点值了，代价里该说就说——不能因为「是估的」就假装不重名
    var dupV = (s.dupChar != null ? s.dupChar : s.dup);
    var clash = !!(s.clash && s.clash.items && s.clash.items.length);
    var dupTxt = (global.APP && APP.dupLevel && dupV != null) ? APP.dupLevel(dupV) : "";
    var cost = "";
    if ((s.cantHit || []).length) cost = "说到粤语，「" + (s.cantHit || []).join("、") + "」会撞音，讲粤语的家人会觉得别扭。";
    else if (rare.length) cost = "「" + rare.join("、") + "」不算人人认得的字：有人会念错、有人打不出来。";
    else if (dupV != null && ["偏多", "多", "爆款"].indexOf(dupTxt) >= 0) cost = "这一代叫的「" + dupTxt + "」，约 " + fmtDup(dupV) + " 人/年——重名这一条得认。";
    else if (clash) cost = "姓和名读快了有点黏（" + ((s.clash && s.clash.items) || []).map(function (i) { return i.text; }).join("、") + "），得念慢一点。";
    else if (st >= 30) cost = "笔画多（" + st + " 画），孩子刚开始写名字会慢。";
    else cost = "没查出明显代价——这不是说它好，只是没发现问题。";
    return {
      n: s.name, given: s.given,
      py: [((global.DATA && DATA.surnamePy) || {})[ctx.surname] || ""].concat(chars.map(function (c) { return c.p || ""; })).filter(Boolean).join(" "),
      tones: (s.tones || []).join("-"),
      cant: (s.cant || []).filter(Boolean).join(" "),
      cantHit: (s.cantHit || []).slice(),
      st: st,
      per: chars.map(function (c) { return c.c + (c.cn || 0); }).join("、"),
      rare: rare,
      elHit: hit.length, elAll: chars.length,
      elTxt: chars.map(function (c) { return c.c + " " + (c.w || "无定向"); }).join("、"),
      dupV: dupV == null ? null : dupV, dupTxt: dupTxt,
      dupIv: isOne(s) ? oneDupTxt(s, ctx, true) : (ivYr(s, ctx.surname) || ""),
      mean: chars.map(function (c) { return c.c + "：" + plainGloss(c.b); }).join("；"),
      cost: cost
    };
  }

  // P72：这一页最可能错的三处。不是免责声明，是按「错的概率」排的三条反向陈述。
  var SHICHEN = ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"];
  function famWrong(F, ctx) {
    var out = [];
    // ① 出生时间：离时辰交界还有多久。挪过界，时柱变，喜用可能跟着变。
    var bt = String(ctx.birth || "").match(/(\d{1,2})\s*[:：]\s*(\d{2})/);
    if (bt) {
      var t = (+bt[1]) * 60 + (+bt[2]);
      var idx = Math.floor(((t + 60) % 1440) / 120);
      var cur = SHICHEN[idx];
      var best = 9999, next = "";
      for (var k = 0; k < 12; k++) {
        var b = ((k * 2 + 1) * 60) % 1440;             // 1、3、5…23 点这些交界
        var d = Math.abs(t - b); if (d > 720) d = 1440 - d;
        if (d < best) { best = d; next = SHICHEN[Math.floor(((b + 60) % 1440) / 120)]; }
      }
      if (best > 30) {
        out.push("若出生时间记错半小时以内，结论基本不变：现在是" + cur + "时，离最近交界还有 " + best + " 分钟，半小时内挪不出这个时辰，四柱不动。");
      } else {
        out.push("<b>若出生时间差十几分钟，结论可能翻</b>：现在是" + cur + "时，离交界只剩 " + best + " 分钟——再往后一点就进" + next + "时，时柱会变，喜用可能跟着变，「合五行」那一条要重算。");
      }
      out.push("若按真太阳时算（出生地经度校正），时刻会前后移动，西部最多差近 1 小时——相当于上面这条风险的放大版。这一页按输入的时刻直接算，没做经度校正。");
    } else {
      out.push("出生时间没填到分钟，时辰交界这一层没法判——四条柱里时柱最不稳，喜用要打折看。");
    }
    // ② 「别生僻」不等于「笔画少」
    var rareA = F[0].rare, rareB = F[1].rare;
    if (rareA.length || rareB.length) {
      out.push("若你真正在意的是「别生僻」，该看的是<b>非 S 层字数</b>（" + F[0].n + " " + rareA.length + " 个" + (rareA.length ? "：" + rareA.join("、") : "") + "；" + F[1].n + " " + rareB.length + " 个" + (rareB.length ? "：" + rareB.join("、") : "") + "），不是笔画总数——笔画多的字也可能人人认得，反过来笔画少也可能是生僻字。这两个数在这一页被放在同一行，容易被读成一件事。");
    } else {
      out.push("若你真正在意的是「别生僻」，这一条对这两个名字<b>没有区分度</b>：两边都是精挑 S 层的字，都是常用字。想拉开差距得换「不重名」那条看。");
    }
    // ③ 方言优先级
    var cantA = (F[0].cantHit || []), cantB = (F[1].cantHit || []);
    if (cantA.length || cantB.length) {
      out.push("若家里长辈讲粤语，<b>撞音比这一页其他任何一条都重要</b>：本次 " + (cantA.length ? F[0].n + " 撞「" + cantA.join("、") + "」" : F[0].n + " 无撞音") + "、" + (cantB.length ? F[1].n + " 撞「" + cantB.join("、") + "」" : F[1].n + " 无撞音") + "——有撞音的那个应该直接出局，不管笔画和五行。");
    } else {
      out.push("若家里长辈讲粤语，本次没有撞音（" + F[0].n + " " + (F[0].cant || "—") + "／" + F[1].n + " " + (F[1].cant || "—") + "），所以这一条不改变结论。但普通话的同音族（子涵／梓涵）不在这一页，要看报告第 6 条。");
      out.push("方言这一条只对粤语成立：" + coverTxt());
    }
    return '<div class="wrong"><div class="wt">如果这几条判断错了，会错在哪</div>' +
      '<div class="ws">' + out.map(function (x) { return "<p>" + x + "</p>"; }).join("") + "</div>" +
      '<div class="wn">这三条不是免责声明：它们按「最可能出错」排，第一条最要紧。</div></div>';
  }

  /* ---------- P105：比较卡（A5 一张，能截图发微信、也能打成纸） ----------
     为什么要有：定稿卡解决「选定之后怎么给家人看」，可真正卡住的是「还没选定、
     家里正在争」的那一段。那时没人看 0.956 和 0.955，他们争的是「菡要不要」。
     所以这张卡只做一件事：把同一档里几个名字，在**机器故意不算**的维度上并排摊开，
     并把「哪几行其实完全一样」也照实说出来——因为「三个一样」本身就是一个答案。 */
  function tieCard(ctx, i) {
    if (!APP.tieRows || !ctx || !ctx.list) return "";
    const R = APP.tieRows(ctx.list, i, {
      surname: ctx.surname || "",
      cnCtx: (APP.mkCtx && ctx.prof) ? APP.mkCtx(ctx.surname || "", { favored: ctx.prof.favored, weights: ctx.prof.weights },
        { mode: "cn", dialect: ctx.dialect, dupW: ctx.dupW || 0 }) : null,
    });
    if (R.n < 2) return "";
    const MAXC = 4;
    const shown = R.items.slice(0, MAXC);
    const cut = R.n - shown.length;
    const esc = esc5r;
    const idxs = R.items.map((_, k) => k).slice(0, MAXC);
    const diff = R.rows.filter(r => !r.same && r.label !== "总分").map(r => r.label);
    /* P106：勾选需要的数值，全部在这一处算完（页面上不再二次计算，避免两套数打架） */
    const GAD = { A: 3, B: 2, C: 1, D: 0 };
    const MAPo = (global.APP && global.APP.MAP) || {};
    const meta = shown.map(s => {
      const gs = [...(s.given || "")].map(c => (MAPo[c] || {}).g || "D");
      const cs = (s.cant || []).filter(Boolean);
      const sameTail = cs.length === 2 && R.tail(cs[0]) === R.tail(cs[1]);
      const cnR = R.rows.find(r => r.label === "换简体口径");
      let dtAbs = null;
      if (cnR) {
        const kk = R.items.indexOf(s);
        const t = cnR.short[kk] || "";
        const m = /（([+\-−]?[0-9.]+)）/.exec(t);
        if (m) dtAbs = Math.abs(parseFloat(m[1].replace("−", "-")));
        else if (t.indexOf("不变") >= 0) dtAbs = 0;
      }
      // 必须与卡上「同名/年」那一行同源（tieRows 用的是 APP.ivOf）；
      // 用 REPORT 自己的 ivOf 会因为优先吃 s.iv 而给出另一套区间，导致纸上说「一样」、码里却「有差别」
      const iv = (global.APP && global.APP.ivOfName) ? global.APP.ivOfName(s, ctx.surname || "") : ivOf(s, ctx.surname || "");
      const y = iv && iv.year ? iv.year : null;
      return {
        n: s.name.replace(ctx.surname || "", ""),
        // 「好写好认」按**简体笔画**（孩子日常写字看的就是它），与五格的康熙口径不是一回事
        st: [...(s.given || "")].reduce((a, c) => a + (+((MAPo[c] || {}).cn) || 0), 0),
        stK: [...(s.given || "")].reduce((a, c) => a + (+((MAPo[c] || {}).kx) || 0), 0),
        ph: Math.round((+(((s.euph || {}).score) || 0)) * 1000) / 1000,
        cant: (s.cantHit || []).length * 2 + (sameTail ? 1 : 0),   // 越小越好：忌音最重，同收次之
        cn: dtAbs,
        dup: y ? Math.round((y[0] + y[1]) / 2 * 1000) / 1000 : null,   // 三位小数就够：短码要短
        cl: (s.cl || []).length,
        pit: (typeof knownPit === "function" && knownPit(ctx.surname || "", s.given || "")) ? 1 : 0,
        g: Math.min.apply(null, gs.length ? gs.map(x => (GAD[x] == null ? 0 : GAD[x])) : [0]),
        el: +(((s.parts || {}).element) || 0),
      };
    });
    const same = R.rows.filter(r => r.same).map(r => r.label);
    const totalRow = R.rows.find(r => r.label === "总分");
    /* P106：可勾的项只来自「这一档真的分得出差别」的行——勾一条全档同值的维度，
       结果必然是「分不出来」，那是在浪费家里人的手。 */
    const HUMAN = {
      "顺口": "k_ph", "粤语": "k_cant", "换简体口径": "k_cn", "同名/年": "k_dup",
      "连读": "k_cl", "已知坑": "k_pit", "依据强度": "k_g", "喜用契合": "k_el",
    };
    const pickBoxes = [];
    R.rows.forEach(r => {
      // 只勾「参与打分」的行。同名/年（noScore）这类是给人看的参考数，
      // 勾了也不会改任何东西——给出一个勾了没用的选项，比不给更糟。
      if (r.same || r.noScore || r.label === "总分" || !HUMAN[r.label]) return;
      const t = { k_ph: "念着顺", k_cant: "粤语不撞耳", k_cn: "换个算法也稳", k_dup: "不重名",
        k_cl: "连读不别扭", k_pit: "没有已知的坑", k_g: "字义有据", k_el: "合五行" }[HUMAN[r.label]];
      pickBoxes.push({ k: HUMAN[r.label], t: t });
    });
    // 「好写好认」不在这张表里（表里没有笔画行），单独算：只按总笔画，不判断生僻
    if (new Set(meta.map(m => m.st)).size > 1) pickBoxes.push({ k: "k_st", t: "好写好认（按简体笔画）" });
    const ver = (DATA.meta && DATA.meta.engine) || "";
    const pyOf = s => (s.py && s.py.length) ? s.py
      : [...(s.given || "")].map(c => ((APP.MAP || MAP)[c] || {}).p || "").filter(Boolean).join(" ");
    const head = shown.map(s => `<th><div class="nm">${esc(s.name.replace(ctx.surname || "", ""))}</div>
      <div class="py">${esc(pyOf(s))}</div></th>`).join("");
    const bodyRows = R.rows.filter(r => r.label !== "总分" && (!r.same || r.label === "字义五行")).map(r =>
      `<tr><th class="lb">${esc(r.label)}${r.noScore ? '<span class="ns">不进分</span>' : ""}` +
      // 五行这一行被强行保留时，必须自己说明「为什么它出现在表里却被算作一样」
      (r.same && r.label === "字义五行" ? '<span class="ns" style="color:#8b95a6">同组异序</span>' : "") + "</th>" +
      idxs.map(k => `<td>${r.html[k] || r.short[k]}</td>`).join("") + "</tr>").join("");
    return `<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>比较卡 ${esc(ctx.surname || "")}姓</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{background:#eef0f4;font:12.5px/1.65 -apple-system,"PingFang SC","Microsoft YaHei",sans-serif;color:#20242c;
  display:flex;justify-content:center;padding:10px 0}
.sheet{background:#fff;width:148mm;min-height:210mm;padding:9mm 9mm 6mm;box-shadow:0 2px 14px rgba(20,30,60,.12)}
.k{font-size:9px;letter-spacing:.32em;color:#8b95a6}
h1{font-size:20px;line-height:1.35;margin:2.8mm 0 1.6mm;letter-spacing:.01em}
.meta{font-size:10px;color:#6b7688}
.intro{font-size:10.8px;line-height:1.75;margin:3.4mm 0 3mm;padding:2.4mm 3mm;background:#f5f8fe;border-left:2.5px solid #c5d3ee;color:#31405a}
.intro b{color:#1b3a6b}
table{width:100%;border-collapse:collapse;table-layout:fixed}
th,td{padding:1.3mm 1.6mm;border-bottom:1px solid #eceff5;vertical-align:top;text-align:left;font-size:10px;line-height:1.5}
thead th{background:#fafbfc;border-bottom:1.2px solid #dde3ec;padding-bottom:1.6mm}
thead th .nm{font-size:14.5px;font-weight:700;letter-spacing:.04em}
thead th .py{font-size:8.6px;color:#8b95a6;margin-top:.4mm}
td b{font-size:11px}
.lb{font-size:9.4px;color:#4a5568;font-weight:600;width:24mm;background:#fcfcfd}
.ns{display:block;font-size:7.6px;font-weight:400;color:#c07a2a;letter-spacing:.04em}
.mini{font-size:8.6px;color:#8b95a6}
tr.tot td{font-variant-numeric:tabular-nums;font-size:11px}
.totnote{font-size:8.4px;color:#9aa4b4;margin:.8mm 0 0}
.say{margin-top:4mm;padding-top:2.8mm;border-top:1px dashed #d8dee9;font-size:10.8px;line-height:1.82}
.say p{margin-bottom:1.8mm}
.say b{color:#1b3a6b}
.norec{margin-top:3mm;font-size:10.8px;color:#20242c}
.pick{margin-top:3.4mm;border-top:1px dashed #d8dee9;padding-top:2.6mm}
.pick .st{font-size:9.6px;color:#3145a5;letter-spacing:.04em;margin-bottom:1.8mm}
.boxes{display:flex;gap:2.6mm;flex-wrap:wrap}
.boxes label{display:flex;align-items:center;gap:1.8mm;font-size:9.8px;border:1px solid #e1e6ef;border-radius:5px;padding:1.3mm 2.4mm;cursor:pointer;background:#fff}
.boxes input{width:3.2mm;height:3.2mm}
#out{margin-top:2.4mm;font-size:10px;line-height:1.75;color:#20242c;min-height:9mm}
#out p{margin-bottom:1.2mm}
#out .hint{color:#8b95a6;font-size:9.4px}
.norec b{letter-spacing:.02em}
.foot{margin-top:3mm;padding-top:2mm;border-top:1px solid #eceff5;font-size:7.8px;line-height:1.6;color:#9aa4b4}
.bar{padding:6px 0;text-align:center}
.bar button{font:inherit;font-size:12px;padding:5px 14px;border:1px solid #c9d6ef;background:#fff;color:#1a4fa0;border-radius:6px;cursor:pointer}
@media print{body{background:#fff;display:block;padding:0}.bar{display:none}.sheet{box-shadow:none;width:148mm;min-height:auto;padding:8mm 8mm 5mm}
  h1{font-size:16.5px;margin:1.6mm 0 1mm}.intro{margin:2mm 0 1.6mm;font-size:9.4px;line-height:1.6;padding:1.8mm 2.4mm}
  .meta{font-size:9.2px}.k{font-size:8.4px}
  th,td{padding:.72mm 1.3mm;font-size:9.1px;line-height:1.42}td b{font-size:10px}.lb{width:22mm;font-size:8.8px}
  thead th{padding-bottom:1.1mm}thead th .nm{font-size:13px}thead th .py{font-size:8px}
  .say{margin-top:2mm;font-size:9.2px;line-height:1.62;padding-top:1.6mm}.say p{margin-bottom:.6mm}
  .norec{margin-top:1.8mm;font-size:9.4px}.foot{margin-top:1.8mm;padding-top:1.4mm;font-size:7px;line-height:1.45}
  .pick{margin-top:2mm;padding-top:1.6mm}.pick .st{font-size:8.4px;margin-bottom:1mm;display:inline}
  #tieSend,#tieCodeBox{display:none!important}
  .boxes{gap:1.6mm;display:inline-flex;margin-left:2mm}.boxes label{font-size:8.2px;padding:.8mm 1.6mm}
  #out{font-size:8.2px;line-height:1.45;min-height:3mm;margin-top:1.2mm}
  /* 打印时结论并成一段：勾满态原来 4 条各占一行，实测会把 19 份卡顶到第 2 页 */
  #out p{display:inline;margin:0}#out p::after{content:"　"}
  .say p{display:inline}.say{font-size:9.2px}}
@page{size:A5;margin:0}
@media screen and (max-width:600px){.sheet{width:auto;min-height:0}.lb{width:21mm}}
</style></head><body>
<div class="bar"><button onclick="window.print()">打印 / 存为 PDF</button></div>
<div class="sheet">
  <div class="k">一 张 比 较 卡 · 不 排 名</div>
  <h1>这 ${R.n} 个名字怎么挑</h1>
  <div class="meta">${esc(ctx.surname || "")}姓　·　${esc(ctx.birth || "")}　·　第 ${R.rank} 名这一档　·　同档 ${R.n} 个</div>
  <div class="intro">这几个名字<b>分数差不到 ${APP.TIE_BAND}</b>——机器分不出高下，所以这页不再比总分。
    下面只摆机器<b>故意不算</b>的那几项：它们没有权重，也<b>不该有</b>。</div>
  <table>
    <thead><tr><th class="lb">比什么</th>${head}</tr></thead>
    <tbody>
      <tr class="tot"><th class="lb">分数<div class="mini">仅供参考</div></th>${idxs.map(k => `<td>${totalRow ? totalRow.short[k] : "—"}</td>`).join("")}</tr>
      ${bodyRows}
    </tbody>
  </table>
  <div class="totnote">分数这一行请直接跳过：同档内的先后没有意义。</div>
  <div class="say">
    <p><b>真正分出差别的</b>：${diff.length ? diff.join("、") : "没有——这几个名字在下面这些维度上全都一样，差别只在字形和读音的喜好"}。</p>
    <p><b>完全一样的</b>：${same.length ? same.join("、") : "无"}${same.length ? "——这几行并排看是一模一样的，别在里面找区别。" : "。"}
      <span class="mini">同名量级、连读、粤语、已知坑这四项<b>终生不进总分</b>，表里标「不进分」。</span></p>
  </div>
  <div class="pick">
    <div class="st">你们最在意哪几条？勾上，下面给一段话（勾完仍不是推荐）</div>
    <div class="boxes">${pickBoxes.map(p => `<label><input type="checkbox" data-k="${p.k}">${esc(p.t)}</label>`).join("")}</div>
    <div class="mini" style="margin-top:1.2mm">只列这一档<b>真能分出差别</b>的几条——在这几个名字上，其余维度本来就一样，勾了也只会得到「分不出来」。</div>
    <div id="out"><p class="hint">还没勾：那就先念三遍，看哪个顺嘴。</p></div>
    <div style="margin-top:1.2mm;display:flex;gap:2mm;align-items:center;flex-wrap:wrap">
      <input id="tieFrom" maxlength="6" placeholder="你的名字" style="font:inherit;font-size:8.8px;padding:.9mm 1.6mm;border:1px solid #dfe6f2;border-radius:4px;width:24mm;color:#31405a">
      <input id="tieWhom" maxlength="6" placeholder="给谁挑的" style="font:inherit;font-size:8.8px;padding:.9mm 1.6mm;border:1px solid #dfe6f2;border-radius:4px;width:24mm;color:#31405a">
      <span class="mini" style="display:inline-flex;align-items:center;gap:.5mm;white-space:nowrap">第<select id="tieRound" style="font:inherit;font-size:8.4px;padding:0 .3mm;border:1px solid #dfe6f2;border-radius:3px;color:#31405a"><option>1</option><option>2</option><option>3</option><option>4</option><option>5</option><option>6</option></select>轮</span>
      <button id="tieSend" style="font:inherit;font-size:9.2px;padding:1.1mm 2.4mm;border:1px solid #c9d6ef;border-radius:5px;background:#fff;color:#1a4fa0;cursor:pointer;white-space:nowrap">发给对方（生成短码）</button></div>
    <div class="mini" style="margin-top:.4mm;color:#8b95a6">名字、给谁都不填也能用；上一张没谈成就选 2 轮。对方打开只读页贴进码，能看到同一段话、再勾一次对照。</div>
    <div id="tieCodeBox" style="display:none;margin-top:2mm">
      <textarea id="tieCodeVal" readonly style="width:100%;height:15mm;font:8.6px ui-monospace,Menlo,monospace;border:1px solid #dfe6f2;border-radius:4px;padding:1.4mm;resize:none;color:#31405a"></textarea>
      <div style="display:flex;gap:2mm;align-items:center;margin-top:1mm">
        <button id="tieCodeCopy" style="font:inherit;font-size:9px;padding:1mm 2.6mm;border:1px solid #c9d6ef;border-radius:4px;background:#fff;color:#1a4fa0;cursor:pointer;white-space:nowrap">复制</button>
        <span class="mini" id="tieCodeHint"></span>
        <span class="mini" id="tieCodeNo" style="margin-left:auto;color:#8b95a6"></span>
      </div>
    </div>
  </div>
  <div class="norec"><b>这张纸没有推荐。</b>它只把差别摊开，选哪个是你们的事。</div>
  ${cut > 0 ? `<div class="foot">这一档共 ${R.n} 个名字，卡上只排了前 ${MAXC} 个（顺序无意义）；其余在生成页里点「并列N·比一比」看。</div>` : ""}
  <div class="foot">引擎 ${esc(ver)}　·　分差 &lt; ${APP.TIE_BAND} 视为同一档、共享名次　·　同名量级、连读、粤语、已知坑这四项终生不进总分　·　机器能给的到此为止。</div>
</div>
<script>
${APP.tieSrc()}
(function(){
  var M = ${JSON.stringify(meta)};
  var CTX = ${JSON.stringify({ s: ctx.surname || "", d: ctx.birth || "", r: R.rank, n: R.n, v: ver })};
  var boxes = [].slice.call(document.querySelectorAll("input[data-k]"));
  var out = document.getElementById("out");
  if (!out) return;
  function on() { return boxes.filter(function(b){ return b.checked; }).map(function(b){ return b.getAttribute("data-k"); }); }
  function run(){ out.innerHTML = tieSay(M, on()); }
  boxes.forEach(function(b){ b.addEventListener("change", run); });
  var send = document.getElementById("tieSend");
  if (!send) return;
  send.onclick = function(){
    var k = on();
    if (!k.length) { alert("先勾至少一条，再发出去——一条都没勾，对方那边算出来的只是一句「还没勾」。"); return; }
    var who = document.getElementById("tieFrom");
    var rnd = document.getElementById("tieRound");
    var wh = document.getElementById("tieWhom");
    var code = tieCode({ s: CTX.s, d: CTX.d, r: CTX.r, n: CTX.n, t: M, k: k, v: CTX.v,
                         f: who && who.value ? who.value : undefined,
                         rd: rnd && rnd.value ? +rnd.value : undefined,
                         w: wh && wh.value ? wh.value : undefined });
    var box = document.getElementById("tieCodeBox");
    box.style.display = "block";
    document.getElementById("tieCodeVal").value = code;
    var noEl = document.getElementById("tieCodeNo");
    if (noEl) noEl.innerHTML = "这一摊事的号 <b>" + tieNo(tieParse(code) || {}) + "</b>";
    document.getElementById("tieCodeHint").textContent =
      "这串码里只有这几个名字的几项数值、你们勾的 " + k.length + " 条" +
      ((who && who.value && who.value.replace(/\s/g, "")) ? "，和你的名字（只为让他认得出是谁）" : "") +
      "；没有分数、没有报告。对方打开只读页贴进去，就能看到同一段话。";
  };
  var copy = document.getElementById("tieCodeCopy");
  if (copy) copy.onclick = function(){
    var inp = document.getElementById("tieCodeVal");
    inp.select();
    try { navigator.clipboard.writeText(inp.value); copy.textContent = "已复制"; }
    catch (e) { document.execCommand("copy"); copy.textContent = "已复制"; }
    setTimeout(function(){ copy.textContent = "复制"; }, 1600);
  };
})();
</script></body></html>`;
  }
  const esc5r = x => String(x == null ? "" : x).replace(/[&<>"]/g, ch => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[ch]));

  function family(ctx, ids) {
    var list = (ctx && ctx.list) || [];
    var pickIds = (ids && ids.length >= 2) ? ids : [0, 1];
    var two = pickIds.map(function (i) { return list[i]; }).filter(Boolean);
    if (two.length < 2) return "";   // 一页纸就是「两个并排」，凑不出两个就别硬出一张
    var F = two.map(function (s) { return famFacts(s, ctx); });
    var fav = ((ctx.prof && ctx.prof.favored) || []).join("、") || "—";
    var today = new Date();
    var stamp = today.getFullYear() + "年" + (today.getMonth() + 1) + "月" + today.getDate() + "日";
    var card = F.map(function (f, i) {
      return '<div class="who"><div class="h"><span class="nm">' + esc(f.n) + "</span>" +
        '<span class="py">' + esc(f.py) + "</span></div>" +
        '<div class="li"><b>写法</b>' + esc("共 " + f.st + " 画（" + f.per + "）" + (f.rare.length ? "；其中「" + f.rare.join("、") + "」不是人人认得" : "；都是常用字")) + "</div>" +
        '<div class="li"><b>读法</b>' + esc((f.tones ? "声调 " + f.tones + "；" : "") + (f.cant ? "粤拼 " + f.cant + "；" : "") + (f.dupIv ? (f.dupIv.indexOf("同名") === 0 ? f.dupIv : (f.dupIv.indexOf("未校准") === 0 ? "同名" + f.dupIv : "同名约 " + f.dupIv)) : "")) + "</div>" +
        '<div class="li"><b>本义</b>' + esc(f.mean) + "</div>" +
        '<div class="cost"><b>要接受的一点</b>' + esc(f.cost) + "</div></div>";
    }).join("");
    var data = JSON.stringify({ fav: fav, names: F.map(function (f) {
      return { n: f.n, st: f.st, rare: f.rare.length, dupV: f.dupV, elHit: f.elHit, elAll: f.elAll, elTxt: f.elTxt, dupIv: f.dupIv };
    }) });
    return `<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>一页纸 · ${esc((two[0] || {}).name || "")} / ${esc((two[1] || {}).name || "")}</title>
<style>
  *{box-sizing:border-box;margin:0;padding:0}
  body{background:#eef1f6;font-family:"Songti SC","Noto Serif SC",Georgia,"PingFang SC",serif;color:#20242c;-webkit-print-color-adjust:exact;print-color-adjust:exact}
  .bar{max-width:210mm;margin:14px auto 0;display:flex;gap:10px;justify-content:flex-end}
  .bar button{font:inherit;font-size:13px;padding:7px 14px;border-radius:8px;border:1px solid #c9d6ef;background:#fff;color:#1a4fa0;cursor:pointer}
  .sheet{width:210mm;min-height:297mm;margin:10px auto 30px;background:#fff;padding:14mm 15mm 10mm;box-shadow:0 2px 18px rgba(20,30,50,.12)}
  .top{display:flex;justify-content:space-between;align-items:baseline;border-bottom:1px solid #d8dee9;padding-bottom:4mm}
  .top .k{font-size:9.5pt;letter-spacing:.22em;color:#7a869a}
  .top .d{font-size:9pt;color:#8b95a6}
  .intro{margin:6mm 0 5mm;font-size:10pt;line-height:1.8;color:#4c5566}
  .intro b{color:#14181f}
  .two{display:flex;gap:5mm}
  .who{flex:1;border:1px solid #e1e6ef;border-radius:6px;padding:6mm 6mm 5mm}
  .who .h{border-bottom:1px dashed #e1e6ef;padding-bottom:3mm;margin-bottom:3mm}
  .who .nm{font-size:30pt;line-height:1.1;letter-spacing:.04em;font-weight:600;display:block}
  .who .py{font-size:10pt;color:#6b7688;letter-spacing:.1em;display:block;margin-top:2mm}
  .who .li{font-size:9.5pt;line-height:1.85;color:#3a4252;margin-top:2mm}
  .who .li b{display:inline-block;min-width:9mm;color:#1a4fa0;font-weight:500}
  .who .cost{margin-top:4mm;font-size:9pt;line-height:1.75;color:#8a5410;background:#fdf8ef;border-left:2px solid #e0b978;padding:2.5mm 3mm}
  .who .cost b{display:block;font-size:8pt;letter-spacing:.14em;color:#a5762a;margin-bottom:1mm}
  .mini-note{font-size:8.2pt;color:#9aa4b4;line-height:1.7;margin-top:3mm}
  .pick{margin-top:7mm;border-top:1px solid #d8dee9;padding-top:4mm}
  .pick .st{font-size:9.5pt;color:#1a4fa0;letter-spacing:.16em;margin-bottom:3mm}
  .boxes{display:flex;gap:5mm;flex-wrap:wrap}
  .boxes label{display:flex;align-items:center;gap:2.4mm;font-size:10pt;border:1px solid #e1e6ef;border-radius:5px;padding:2.6mm 4mm;cursor:pointer}
  .boxes input{width:3.6mm;height:3.6mm}
  #out{margin-top:5mm;font-size:10pt;line-height:1.95;color:#20242c;min-height:20mm}
  #out p{margin-bottom:2mm}
  #out .hint{color:#8b95a6;font-size:9.5pt}
  .wrong{margin-top:6mm;border-top:1px dashed #d8dee9;padding-top:4mm}
  .wrong .wt{font-size:9.5pt;color:#7a4a12;letter-spacing:.1em;margin-bottom:2.5mm}
  .wrong .ws{column-gap:6mm}
  .wrong p{font-size:9pt;line-height:1.85;color:#3a4252;margin-bottom:2mm;break-inside:avoid}
  .wrong p b{color:#8a5410}
  .wrong .wn{font-size:8pt;color:#9aa4b4;margin-top:2mm}
  .credline{margin-top:5mm;border-top:1px dashed #d8dee9;padding-top:3mm;font-size:7.6pt;line-height:1.7;color:#7a869a}
  .credline .cl-src{margin-top:1.6mm;color:#9aa4b4}
  .foot{margin-top:8mm;border-top:1px solid #d8dee9;padding-top:3mm;font-size:7.8pt;color:#9aa4b4;line-height:1.7;letter-spacing:.03em}
  /* P83：打印必须真的落在一张 A4 内。实测未压缩时整页高 431mm（1.45 页），故打印态单独收紧字号与留白，
     并把「反向三条」排成两栏——不是删内容，是把同一段话排得更密。 */
  @media print{body{background:#fff}.bar{display:none}.sheet{width:210mm;margin:0;box-shadow:none;min-height:auto;padding:8mm 11mm 5mm}
    .top{padding-bottom:2.2mm}.top .k{font-size:8.6pt}.top .d{font-size:8.2pt}
    .intro{margin:2.6mm 0 2mm;font-size:8.4pt;line-height:1.45}
    .two{gap:4mm}.who{padding:3mm 3.6mm 2.8mm}.who .h{padding-bottom:1.8mm;margin-bottom:1.8mm}
    .who .nm{font-size:20.5pt}.who .py{font-size:8.4pt;margin-top:1mm}
    .who .li{font-size:8.2pt;line-height:1.52;margin-top:1mm}
    .who .cost{margin-top:2mm;font-size:8pt;line-height:1.45;padding:1.6mm 2mm}
    .mini-note{font-size:6.7pt;line-height:1.35;margin-top:1.2mm}
    .pick{margin-top:2.6mm;padding-top:2.2mm}.pick .st{display:inline-block;font-size:8.8pt;margin:0 4mm 0 0;vertical-align:middle}
    .boxes{display:inline-flex;gap:3mm;vertical-align:middle;flex-wrap:nowrap}.boxes label{font-size:8.6pt;padding:1.4mm 2.6mm}
    #out{margin-top:2mm;min-height:5mm;font-size:8.2pt;line-height:1.5}
    .wrong{margin-top:3.4mm;padding-top:2.6mm}.wrong .wt{font-size:8.6pt;margin-bottom:1.8mm}
    .wrong .ws{column-count:2;column-gap:5mm}.wrong p{font-size:7.6pt;line-height:1.45;margin-bottom:1mm}
    .wrong .wn{font-size:7pt;margin-top:1.4mm}
    .credline{margin-top:2.2mm;padding-top:1.6mm;font-size:6.9pt;line-height:1.4;column-count:2;column-gap:5mm}
     .foot{margin-top:2.6mm;padding-top:1.8mm;font-size:7pt;line-height:1.45}}
  @media screen and (max-width:820px){.sheet{width:auto;min-height:0;margin:10px;padding:8mm}.two{flex-direction:column}.who .nm{font-size:26pt}}
  @page{size:A4;margin:0}
</style></head><body>
<div class="bar"><button onclick="window.print()">打印 / 存为 PDF</button></div>
<div class="sheet">
  <div class="top"><div class="k">一 页 纸 · 给 家 人</div><div class="d">${stamp}　·　${esc(ctx.surname)}姓　·　${esc(ctx.birth || "")}</div></div>
  <div class="intro">
    这一页<b>不进分数、不排名次</b>。下面两个名字是这一版里靠前的两个，它们的写法、读法、意思和各自的代价都摊开着——剩下的不是「谁更好」，是「你们更在意哪一条」。
  </div>
  <div class="two">${card}</div>
  <div class="mini-note">「本义」一栏取字库的考据义（多本《说文》），不是白话词典；拿不准就按你们平时的用法念，别硬信这一行。</div>
  ${F.some(function (f) { return String((f && f.given) || "").length < 2; })
    ? `<div class="mini-note">单字名的「同名」是估的：出生数 × 姓占比 × q × U，q＝这一代取单字名的比例（这次用 ${((ctx.singleQ != null ? ctx.singleQ : ((typeof APP !== "undefined" && APP.Q_DEFAULT) || 0.06))).toFixed(2)}；上界 ${((typeof APP !== "undefined" && APP.Q_HI) || 0.11).toFixed(2)} 由 2021 年榜「top10 无一个单字名」反推，下界 ${((typeof APP !== "undefined" && APP.Q_LO) || 0.03).toFixed(2)} 无出处，表单里可调）。q 换一倍，人数同倍变——所以它只能用来比「谁更重」，不是人数报表。</div>` : ""}
  <div class="pick">
    <div class="st">你们最在意哪三条？勾上，下面会给一段话</div>
    <div class="boxes">
      <label><input type="checkbox" data-k="easy">好写好认</label>
      <label><input type="checkbox" data-k="rare">不重名</label>
      <label><input type="checkbox" data-k="el">合五行（${esc(fav)}）</label>
    </div>
    <div id="out"><p class="hint">还没勾：那就先按眼缘，念三遍，看哪个顺嘴。</p></div>
  </div>
  ${famWrong(F, ctx)}
  <div class="credline">${credLines(ctx).map(function(t){return "<div>"+esc(t)+"</div>";}).join("")}
    <div class="cl-src">逐字段明细（覆盖／核对／影响三列）：${CRED_URL.replace(/^https?:\/\//, "")}　·　上面这段是文字，离线打开也在</div>
  </div>
  <div class="foot">盘 ${esc((ctx.prof && ctx.prof.version) || "")}　·　本页 ${esc(pageVer())}　·　这一页不参与打分：它只把你们勾的那几条摊开对照　·　名字最后是你们起的，不是它选的　·　可打印成 A4 一页</div>
</div>
<script>
(function(){
  var F = ${data};
  var A = F.names[0], B = F.names[1];
  if (!B) return;
  var boxes = [].slice.call(document.querySelectorAll('input[data-k]'));
  var out = document.getElementById('out');
  function cmpEasy(){
    if (A.rare !== B.rare) return [A.rare < B.rare ? A : B, "两字的字都更常见"];
    if (Math.abs(A.st - B.st) >= 4) return [A.st < B.st ? A : B, "笔画更少（" + Math.min(A.st,B.st) + " 画 vs " + Math.max(A.st,B.st) + " 画）"];
    return [null, "笔画和常用度都差不多（" + A.st + " 画 vs " + B.st + " 画），这一条分不出来"];
  }
  function cmpRare(){
    if (A.dupV == null || B.dupV == null) return [null, "同名量缺一侧数据，这一条不下结论"];
    var d = Math.abs(A.dupV - B.dupV);
    if (A.dupV === B.dupV) return [null, "两边同名量一样（" + A.dupIv + "）"];
    if (d / Math.max(A.dupV, B.dupV) < 0.15) return [null, "两边差得很少（" + A.dupIv + " vs " + B.dupIv + "），这一条基本分不出来"];
    return [A.dupV < B.dupV ? A : B, "同名更少（" + (A.dupV < B.dupV ? A : B).dupIv + "）"];
  }
  function cmpEl(){
    if (A.elHit === B.elHit) return [null, "两边落在喜用里的字数一样（" + A.elHit + "/" + A.elAll + "），这一条分不出来"];
    return [A.elHit > B.elHit ? A : B, "落在喜用里更多（" + (A.elHit > B.elHit ? A : B).elHit + "/" + (A.elHit > B.elHit ? A : B).elAll + " 字）"];
  }
  function run(){
    var on = boxes.filter(function(b){ return b.checked; }).map(function(b){ return b.getAttribute('data-k'); });
    if (!on.length) { out.innerHTML = '<p class="hint">还没勾：那就先按眼缘，念三遍，看哪个顺嘴。</p>'; return; }
    var lines = [], wins = {};
    wins[A.n] = 0; wins[B.n] = 0;
    if (on.indexOf('easy') >= 0) { var e = cmpEasy(); lines.push(["好写好认", e]); if (e[0]) wins[e[0].n]++; }
    if (on.indexOf('rare') >= 0) { var r = cmpRare(); lines.push(["不重名", r]); if (r[0]) wins[r[0].n]++; }
    if (on.indexOf('el') >= 0) { var g = cmpEl(); lines.push(["合五行", g]); if (g[0]) wins[g[0].n]++; }
    var html = '';
    lines.forEach(function(l){
      var w = l[1][0];
      html += '<p>· <b>' + l[0] + '</b>：' + (w ? '<b>' + w.n + '</b> ' + l[1][1] : l[1][1] + '。') + '</p>';
    });
    var a = wins[A.n], b = wins[B.n];
    if (a > b) html += '<p>你勾的这几条里，<b>' + A.n + '</b> 占 ' + a + ' 条、' + B.n + ' 占 ' + b + ' 条。但这不是打分：占得多只说明它更贴你勾的那几条，代价那一栏还在上面，得一起看。</p>';
    else if (b > a) html += '<p>你勾的这几条里，<b>' + B.n + '</b> 占 ' + b + ' 条、' + A.n + ' 占 ' + a + ' 条。同样，这不是打分——它只是更贴你勾的那几条。</p>';
    else html += '<p>两边打平（各占 ' + a + ' 条）。打平的意思是：你勾的这几条没有把两个名字分开，得换一条更在意的，或者干脆按眼缘。</p>';
    // 只有「各有胜负」时才提醒「三条不可能都赢」；2:0 时那句话是假的，别乱说
    if (on.length === 3 && a > 0 && b > 0) html += '<p class="hint">三条同时勾，通常不可能都由一个名字赢——真到这一步，说明该由人来定哪条最不能让。</p>';
    out.innerHTML = html;
  }
  boxes.forEach(function(b){ b.addEventListener('change', run); });
})();
</script></body></html>`;
  }


  /* ---------- P29 家族投票：无后端，靠回传码 ---------- */
  function _b64(s) { return btoa(unescape(encodeURIComponent(s))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, ""); }
  function _unb64(s) { return decodeURIComponent(escape(atob(s.replace(/-/g, "+").replace(/_/g, "/")))); }
  function _chk(s) { let h = 7; for (const c of s) h = (h * 31 + c.charCodeAt(0)) % 1296; return h.toString(36).padStart(2, "0"); }

  /** 一张票 → 短码，微信里一句话就能发。 */
  function voteCode(name, nick) {
    const body = _b64(JSON.stringify([name, nick || ""]));
    return "NZ1." + body + "." + _chk(body);
  }
  function voteParse(code) {
    const m = /^NZ1\.([A-Za-z0-9\-_]+)\.([0-9a-z]{2})$/.exec((code || "").trim());
    if (!m) return null;
    if (_chk(m[1]) !== m[2]) return null;
    try { const a = JSON.parse(_unb64(m[1])); return { name: a[0], nick: a[1] || "" }; } catch (e) { return null; }
  }
  /** codes: 字符串数组；list: ctx.list。返回按票数排序的行。 */
  function voteTally(codes, list) {
    const byName = {}, bad = [];
    (codes || []).forEach(raw => {
      const c = voteParse(raw);
      if (!c) { if ((raw || "").trim()) bad.push(raw.trim()); return; }
      if (!byName[c.name]) byName[c.name] = { name: c.name, nicks: [] };
      byName[c.name].nicks.push(c.nick || "未署名");
    });
    const rows = Object.keys(byName).map(n => {
      const s = (list || []).filter(x => x.name === n)[0] || null;
      return { name: n, votes: byName[n].nicks.length, nicks: byName[n].nicks, inList: !!s, item: s };
    });
    rows.sort((a, b) => b.votes - a.votes || a.name.localeCompare(b.name, "zh"));
    return { rows: rows, bad: bad };
  }

  global.REPORT = { CSS, body, build, card, praiseFor, link, decode, pack, unpack, voteCode, voteParse, voteTally, SHARE_BASE, esc, whyBlock, probeTable, prevLine, histTable, whyShort, histGroups, fpKey, fpTxt, fpShort, diffLine, diffTxt, diffTxtAt, recBlock, cardWhy, contribs, PART_LB, credBlock, family, famFacts, tieCard, coverTxt, credLines, credCard, credSnap, credFromSnap, blindLine, tabooLine, xiyongBlock, wxBasis, WX_LU, cmpTable, cmpCells, cmpCard, polyBlock, polyLine, polySwitch, polySwitchBind };
})(typeof window !== "undefined" ? window : globalThis);
