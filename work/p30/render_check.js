/* P169：渲染真跑护栏。
   前两轮各漏过一次「页面在骗人」——①删一块 HTML 时连带删掉外层 IIFE 的收尾，
   页面 SyntaxError、点生成毫无反应；②手机 CSS 少一个右大括号，桌面表头被顶成一块深蓝按钮。
   两次 smoke 都全绿，因为它只做文本/静态断言，从没真正打开页面点一次。
   这个脚本只做一件事：真开浏览器、真点一次「开始起名」，然后检查
     ① 表里真的出了行、首行真有分数、姓名非空；
     ② 整页没有横向溢出（scrollWidth == clientWidth）；
     ③ 控制台没有 pageerror。
   桌面 1420 与手机 390 各跑一遍。
   退出码：0 通过 / 1 失败 / 3 跳过（环境没有 chromium 或 puppeteer-core）。
   设计要求：页面一崩就要马上说崩，不许把 300 秒等满；崩了之后剩下的断言标「未验」，不装作验过。
*/
const path = require("path");
const fs = require("fs");
const { spawn } = require("child_process");

const ROOT = process.cwd();
const CHROME = "/usr/local/bin/chromium";
const PP = "/home/user/pptools/node_modules/puppeteer-core";
const PORT = 8899;
const URL = `http://127.0.0.1:${PORT}/index.html`;
const KERNEL_WAIT = 180000;   // 首次要加载本地 Pyodide（14MB）
const ROW_WAIT = 120000;

if (!fs.existsSync(CHROME) || !fs.existsSync(PP)) {
  console.log("  — 跳过渲染真跑：当前环境没有 chromium 或 puppeteer-core（不是通过，是没跑）");
  process.exit(3);
}

const http = require("http");
const alive = () => new Promise(res => {
  const req = http.get(URL, r => { r.resume(); res(r.statusCode === 200); });
  req.on("error", () => res(false));
  req.setTimeout(1500, () => { req.destroy(); res(false); });
});

const sleep = ms => new Promise(r => setTimeout(r, ms));

/* P176：姓名格里会带「雅」这类徽标，取名字只取格里的 <b>，别把徽标当名字的一部分。 */
const nameOf = td => {
  if (!td) return "";
  const b = td.querySelector("b");
  return (b ? b.textContent : td.textContent.replace(/^[\d.、\s]+/, "")).trim();
};

(async () => {
  let server = null;
  if (!(await alive())) {
    server = spawn("python3", ["-m", "http.server", String(PORT), "--bind", "127.0.0.1"],
      { cwd: path.join(ROOT, "web"), stdio: "ignore" });
    for (let i = 0; i < 20 && !(await alive()); i++) await sleep(400);
  }
  if (!(await alive())) {
    console.log("  ✗ 本地服务起不来（" + URL + "），这一项没验成");
    if (server) server.kill();
    process.exit(1);
  }

  const puppeteer = require(PP);
  const browser = await puppeteer.launch({
    executablePath: CHROME, headless: "new",
    args: ["--no-sandbox", "--disable-dev-shm-usage"], protocolTimeout: 900000,
  });
  let fail = 0;
  const ok = (name, cond, extra) => {
    console.log((cond ? "  ✓ " : "  ✗ ") + name + (extra ? "  " + extra : ""));
    if (!cond) fail++;
  };
  const skip = name => console.log("  — " + name + "（页面已崩，没验成）");

  const cases = [
    { label: "桌面 1420", w: 1420, h: 900, dsf: 1 },
    { label: "手机 390", w: 390, h: 844, dsf: 2 },
  ];

  for (const c of cases) {
    const page = await browser.newPage();
    const errs = [];
    let crashed = false;
    page.on("pageerror", e => { errs.push(String(e).split("\n")[0].slice(0, 160)); crashed = true; });
    await page.setCacheEnabled(false);
    await page.setViewport({ width: c.w, height: c.h, deviceScaleFactor: c.dsf });

    /* 轮询式等待：页面崩了立刻返回失败，不靠 waitForFunction 干等满超时 */
    const poll = async (fn, ms) => {
      const t0 = Date.now();
      while (Date.now() - t0 < ms) {
        if (crashed) return { ok: false, why: "页面 JS 报错" };
        try {
          const v = await page.evaluate(fn);
          if (v) return { ok: true, v };
        } catch (e) { /* 导航中/上下文重建，下一轮再试 */ }
        await sleep(500);
      }
      return { ok: false, why: "等满 " + Math.round(ms / 1000) + " 秒" };
    };
    const safeEval = async (fn, dflt) => { try { return await page.evaluate(fn); } catch (e) { return dflt; } };

    let nav = null;
    try { nav = await page.goto(URL, { waitUntil: "domcontentloaded", timeout: 60000 }); } catch (e) { }
    ok(c.label + " 页面能打开", !!nav && nav.status() === 200);
    await safeEval(() => { try { localStorage.clear(); } catch (e) { } });
    try { await page.reload({ waitUntil: "domcontentloaded", timeout: 60000 }); } catch (e) { }

    const filled = await safeEval(() => {
      const set = (id, v) => { const e = document.getElementById(id); if (e) e.value = v; };
      set("surname", "陶"); set("fsurname", "陈"); set("msurname", "王");
      set("fzod", "虎"); set("mzod", "牛");
      set("date", "2026-12-21"); set("time", "10:00"); set("sex", "female"); set("top", "50");
      document.querySelectorAll("input,select").forEach(e => e.dispatchEvent(new Event("input", { bubbles: true })));
      return document.getElementById("go") ? true : false;
    }, false);
    ok(c.label + " 表单填得进去（DOM 没坏）", filled === true);

    try { await page.click("#go"); } catch (e) { }

    const k = await poll(() => !!(window.KERNEL && window.KERNEL.ready === true), KERNEL_WAIT);
    ok(c.label + " 计算内核就绪", k.ok, k.ok ? "" : k.why);

    if (k.ok) { await safeEval(() => document.getElementById("go").click()); }

    const r = await poll(() => document.querySelectorAll("#mainTb tr.row").length, ROW_WAIT);
    const rows = r.ok ? r.v : 0;
    ok(c.label + " 真的出了候选行（不是白屏）", rows > 0, rows + " 行");

    if (rows > 0) {
      const first = await safeEval(() => {
        const tr = document.querySelector("#mainTb tr.row");
        const sc = tr.querySelector("td.sc");
        const nm = tr.querySelector('td[data-l="姓名"]');
        return {
          score: sc ? sc.textContent.trim() : "",
          name: nm ? nm.textContent.replace(/\s+/g, "") : "",
          rowH: Math.round(tr.getBoundingClientRect().height),
        };
      }, null);
      const v = first ? parseFloat(first.score) : NaN;
      ok(c.label + " 首行有分数且在 0—1 之间", isFinite(v) && v > 0 && v <= 1, first ? (first.score || "空") : "取不到");
      ok(c.label + " 首行有姓名", !!first && first.name.length >= 2, first ? first.name : "");
      if (c.w <= 640) {
        ok(c.label + " 卡片被压成紧凑卡（≤320px 一行）", !!first && first.rowH <= 320, first ? first.rowH + "px" : "");

        /* P172：手机上「勾一个名字」是最常用的动作，也最容易坏——勾选框只有十几像素，
           手指点不准、或被旁边的分数盖住。这里量尺寸、查有没有被遮挡、再用真鼠标点一次。 */
        const sz = await safeEval(() => {
          const ck = document.querySelector("#mainTb tr.row input.ckn");
          if (!ck) return null;
          ck.scrollIntoView({ block: "center" });
          const r = ck.getBoundingClientRect();
          const hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
          return { w: Math.round(r.width), h: Math.round(r.height), hitOk: hit === ck };
        }, null);
        ok("手机 390 勾选框够大（≥20px）且中心没被别的元素盖住",
          !!sz && sz.w >= 20 && sz.h >= 20 && sz.hitOk,
          sz ? sz.w + "×" + sz.h + (sz.hitOk ? "" : "｜中心点被别的东西挡着") : "找不到勾选框");

        let oneOk = false, oneTxt = "";
        try {
          await page.click("#mainTb tr.row input.ckn");
          const st = await safeEval(() => ({
            checked: !!document.querySelector("#mainTb tr.row input.ckn").checked,
            txt: (document.getElementById("cmpBox") || {}).textContent || "",
          }), null);
          oneOk = !!st && st.checked && /已勾/.test(st.txt) && /再勾一个/.test(st.txt);
          oneTxt = st ? st.txt.replace(/\s+/g, " ").trim().slice(0, 42) : "";
        } catch (e) { oneTxt = "点不到：" + e.message.slice(0, 70); }
        ok("手机 390 只勾一个：真勾上了，并提示「再勾一个就出对比表」", oneOk, oneTxt);

        let twoOk = false, twoTxt = "";
        try {
          const cks = await page.$$("#mainTb tr.row input.ckn");
          if (cks[1]) await cks[1].click();
          const st2 = await safeEval(() => ({
            trs: document.querySelectorAll("#cmpBox table tr").length,
            txt: (document.getElementById("cmpBox") || {}).textContent || "",
          }), null);
          twoOk = !!st2 && /对比这\s*2\s*个/.test(st2.txt) && st2.trs >= 10;
          twoTxt = st2 && /对比这/.test(st2.txt) ? st2.trs + " 行表格" : "没出对比表：" + (st2 ? st2.txt.replace(/\s+/g, " ").slice(0, 36) : "");
        } catch (e) { twoTxt = e.message.slice(0, 70); }
        ok("手机 390 勾第二个：真出了 10 项对比表", twoOk, twoTxt);
      }
    } else {
      skip(c.label + " 首行分数/姓名/卡高");
    }

    /* P170：三条交互链真点一遍。它们以前只有文本断言（「函数存在」「代码里有这个名字」），
       而「按钮在、点了没反应」「弹窗出来是空的」正是最难靠读代码发现的那一类。
       只在桌面视口跑一遍（手机视口留着力气验排布）。 */
    if (c.w > 640 && rows > 0 && !crashed) {
      const clean = s => (s || "").replace(/^[\d.、\s]+/, "").trim();

      /* ① 勾两行 → 表下必须出那张 10 项对比表 */
      const pick = await safeEval(() => {
        const cks = [...document.querySelectorAll("#mainTb input.ckn")].slice(0, 2);
        if (cks.length < 2) return { ok: false, why: "主表里勾选框少于 2 个" };
        const names = cks.map(c => {
          const td = c.closest("tr").querySelector('td[data-l="姓名"]');
          return td ? td.textContent : "";
        });
        cks.forEach(c => { c.checked = true; if (c.onchange) c.onchange(); });
        const box = document.getElementById("cmpBox");
        const txt = box ? box.textContent : "";
        return {
          ok: true, names,
          said2: /对比这\s*2\s*个/.test(txt),
          trs: box ? box.querySelectorAll("table tr").length : 0,
          hasCard: !!document.getElementById("cmpCardBtn"),
        };
      }, null);
      ok("勾两行后出「对比这 2 个」+ 10 项对比表",
        !!pick && pick.ok && pick.said2 && pick.trs >= 10,
        pick && pick.ok ? (pick.said2 ? pick.trs + " 行表格" + (pick.hasCard ? "、有对比卡按钮" : "") : "文字不对：" + (pick.why || ""))
          : "拿不到勾选框");

      /* ② 点「导出报告」→ 真落一个 HTML 文件，且里面真有这份名单 */
      const dlDir = "/tmp/dl170";
      try { fs.rmSync(dlDir, { recursive: true, force: true }); } catch (e) { }
      fs.mkdirSync(dlDir, { recursive: true });
      let dlOk = false, dlWhy = "没等到文件（点了没反应？）";
      let topName = "";
      try {
        let cli = null;
        try { cli = await page.createCDPSession(); } catch (e) { cli = await page.target().createCDPSession(); }
        await cli.send("Browser.setDownloadBehavior", { behavior: "allow", downloadPath: dlDir });
        const nm = await safeEval(() => {
          const td = document.querySelector('#mainTb tr.row td[data-l="姓名"]');
          const b = td && td.querySelector("b"); return (b ? b.textContent : (td ? td.textContent.replace(/^[\d.、\s]+/, "") : "")).trim();
        }, "");
        topName = nm;
        await page.click("#expHtml");
        for (let i = 0; i < 80; i++) {
          const fs2 = fs.readdirSync(dlDir).filter(x => /\.html$/i.test(x));
          if (fs2.length) {
            const t = fs.readFileSync(path.join(dlDir, fs2[0]), "utf8");
            const kb = Math.round(t.length / 1024);
            if (t.length > 20000 && t.indexOf("起名报告") >= 0 && (!nm || t.indexOf(nm) >= 0)) {
              dlOk = true; dlWhy = fs2[0] + " · " + kb + "KB · 里面真有" + (nm || "名字");
            } else {
              dlWhy = fs2[0] + " 只有 " + kb + "KB 或没含姓名/标题（导出内容可疑）";
            }
            break;
          }
          await sleep(500);
        }
      } catch (e) { dlWhy = "下载没接住：" + e.message; }
      ok("点「导出报告」真的落下一个能用的 HTML", dlOk, dlWhy);

      /* ③ 点「复制分享链接」→ 真把链接打开，只读页必须解出同一个名字。
         「链接能生成、打开是空白」是最阴的一类坏：生成端断言全绿，读的人什么也看不到。 */
      await safeEval(() => { const b = document.getElementById("expShare"); if (b) b.click(); });
      let linkUrl = "", linkWhy = "等了 180 秒没出链接";
      const tL = Date.now();
      while (Date.now() - tL < 180000) {
        if (crashed) break;
        const u = await safeEval(() => {
          const inp = document.getElementById("shareUrl");
          const err = document.querySelector("#shareOut .warn.err");
          return { u: inp ? inp.value : "", err: err ? err.textContent.trim() : "" };
        }, null);
        if (u && u.err) { linkWhy = "生成失败：" + u.err.slice(0, 90); break; }
        if (u && u.u && u.u.indexOf("#r=") > 0) { linkUrl = u.u; break; }
        await sleep(1000);
      }

      if (!linkUrl) {
        ok("点「复制分享链接」生成了带 #r= 的只读链接", false, linkWhy);
        skip("打开这个链接解出同一个名字 / 只读页 JS 无报错");
      } else {
        const kLen = Math.round(linkUrl.length / 1024);
        ok("点「复制分享链接」生成了带 #r= 的只读链接", true, kLen + "KB");
        /* 链接里的 SHARE_BASE 指向线上站点；这里换成本地同一份 share.html（hash 不变），
           验的是「这份代码能不能把数据解回来」，不依赖线上部署状态。 */
        const shareLocal = URL.replace(/index\.html.*$/, "") + "share.html" + linkUrl.slice(linkUrl.indexOf("#"));
        const p2 = await browser.newPage();
        await p2.setCacheEnabled(false);
        await p2.setViewport({ width: 1100, height: 900, deviceScaleFactor: 1 });
        const e2 = [];
        p2.on("pageerror", e => e2.push(String(e).split("\n")[0].slice(0, 160)));
        try { await p2.goto(shareLocal, { waitUntil: "domcontentloaded", timeout: 60000 }); } catch (e) { }
        let got = false, txt = "";
        const t2 = Date.now();
        while (Date.now() - t2 < 90000) {
          if (e2.length) break;
          try { txt = await p2.evaluate(() => (document.body ? document.body.textContent : "")); } catch (e) { }
          if (txt && topName && txt.indexOf(topName) >= 0) { got = true; break; }
          await sleep(500);
        }
        ok("打开这个链接，只读页解出了同一份名单（首个名字对得上）",
          got,
          got ? "页面上有「" + topName + "」" :
            (e2.length ? "只读页报错：" + e2[0] : "页面上找不到「" + topName + "」（正文 " + txt.length + " 字）"));
        ok("只读页自己没报错", e2.length === 0, e2.slice(0, 2).join(" | "));
        try { await p2.close(); } catch (e) { }
      }

      /* ④ 点「换一批」→ 新一批与上一批零重叠、且说明行承认「已排掉 N 个」 */
      const before = await safeEval(() => [...document.querySelectorAll('#mainTb tr.row td[data-l="姓名"]')]
        .map(td => { const b = td && td.querySelector("b"); return (b ? b.textContent : (td ? td.textContent.replace(/^[\d.、\s]+/, "") : "")).trim(); }), []);
      await safeEval(() => { const b = document.getElementById("btnShuffle"); if (b) b.click(); });
      let shuffOk = false, overlap = -1, seenN = 0, shNote = "";
      const tSh = Date.now();
      while (Date.now() - tSh < ROW_WAIT) {
        if (crashed) break;
        const cur = await safeEval(() => ({
          names: [...document.querySelectorAll('#mainTb tr.row td[data-l="姓名"]')]
            .map(td => { const b = td && td.querySelector("b"); return (b ? b.textContent : (td ? td.textContent.replace(/^[\d.、\s]+/, "") : "")).trim(); }),
          seen: (window.__SEEN && window.__SEEN.size) || 0,
          note: (document.getElementById("shuffleNote") || {}).textContent || "",
        }), null);
        if (cur && cur.names.length && cur.seen > 0) {
          const bs = new Set(before);
          const ov = cur.names.filter(n => bs.has(n)).length;
          if (ov === 0 && cur.seen > 0) {
            shuffOk = true; overlap = ov; seenN = cur.seen; shNote = cur.note.trim(); break;
          }
          overlap = ov; seenN = cur.seen; shNote = cur.note.trim();
        }
        await sleep(500);
      }
      ok("点「换一批」真的换了新名单（与上一批零重叠）",
        shuffOk && overlap === 0,
        shuffOk ? "排掉 " + seenN + " 个｜" + shNote.slice(0, 26) : "旧名单重叠 " + overlap + " 个、__SEEN=" + seenN + "｜" + shNote.slice(0, 26));
    } else if (c.w > 640 && rows > 0 && crashed) {
      skip("勾选对比 / 导出报告 / 换一批");
    }

    const dim = await safeEval(() => ({
      sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
    }), null);
    if (dim) ok(c.label + " 整页没有横向溢出", Math.abs(dim.sw - dim.cw) <= 1, `scrollWidth ${dim.sw} / clientWidth ${dim.cw}`);
    else skip(c.label + " 整页没有横向溢出");

    ok(c.label + " 控制台没有 JS 报错", errs.length === 0, errs.slice(0, 2).join(" | "));

    try { await page.close(); } catch (e) { /* 页面已经崩了就别在这儿再抛一次 */ }
  }

  await browser.close();
  if (server) server.kill();
  console.log(fail ? "\n渲染真跑：" + fail + " 项未通过" : "\n渲染真跑通过（桌面＋手机各一次真点）");
  process.exit(fail ? 1 : 0);
})().catch(e => { console.log("  ✗ 渲染真跑自身出错：" + (e && e.message ? e.message : e)); process.exit(1); });
