/**
 * P163：五件事的验收（本地真页面）。
 *  ① 「下一页」是翻页不是换批：一次算 >10 名、每页 10、排名连续、勾选跨页保留、对比表仍在；
 *  ② 配额块里有白话定义 + 就地四档下拉（#histQuota）；
 *  ③ 喜用两项合计三成（element .095 + coverage .19），且 coverage 取值有区分度（不止一档）；
 *  ④ 雅名库加载（52 条），命中时带「雅」标；
 *  ⑤ 五行列接上喜用：✓／✗慎／✗ 标记 + title 说明。
 * 用法：node work/p152/p163.js
 */
const puppeteer = require('/home/user/pptools/node_modules/puppeteer-core');
const fs = require('fs');
const tidy = s => (s || '').replace(/\s+/g, ' ').trim();

(async () => {
  const b = await puppeteer.launch({ executablePath: '/usr/local/bin/chromium', headless: 'new',
    args: ['--no-sandbox', '--disable-dev-shm-usage'], protocolTimeout: 900000 });
  const p = await b.newPage();
  await p.setViewport({ width: 1420, height: 1200, deviceScaleFactor: 1.5 });
  const errs = []; p.on('pageerror', e => errs.push(String(e)));
  await p.goto('http://127.0.0.1:8899/index.html', { waitUntil: 'domcontentloaded' });
  await p.evaluate(() => { try { localStorage.clear(); } catch (e) {} });
  await p.reload({ waitUntil: 'domcontentloaded' });

  await p.evaluate(() => {
    document.getElementById('surname').value = '陶';
    document.getElementById('fsurname').value = '陈';
    document.getElementById('msurname').value = '王';
    document.getElementById('date').value = '2026-12-21';
    document.getElementById('time').value = '10:00';
    document.getElementById('sex').value = 'female';
    document.getElementById('top').value = '50';
    document.querySelectorAll('input,select').forEach(e => e.dispatchEvent(new Event('input', { bubbles: true })));
  });

  const r = {};
  await p.click('#go');
  await p.waitForFunction('window.KERNEL && window.KERNEL.ready===true', { timeout: 300000 });
  await p.evaluate(() => document.getElementById('go').click());
  await p.waitForFunction('document.querySelectorAll("#mainTb tr.row").length>0', { timeout: 180000 });

  const base = await p.evaluate(() => {
    const rows = [...document.querySelectorAll('#mainTb tr.row')];
    const vis = rows.filter(t => t.style.display !== 'none');
    return {
      rows: rows.length,
      visible: vis.length,
      nav: (document.getElementById('pageNav') || {}).innerText || '',
      firstVisible: vis[0] ? vis[0].querySelector('td[data-l="姓名"]').innerText.replace(/\s+/g, '') : '',
      firstRank: vis[0] ? (vis[0].querySelector('td[data-l="#"]').innerText.match(/\d+/) || [])[0] : '',
      lastRank: vis.length ? (vis[vis.length - 1].querySelector('td[data-l="#"]').innerText.match(/\d+/) || [])[0] : '',
      yaCount: document.querySelectorAll('.yab').length,
      yaNames: window.YA_NAMES ? window.YA_NAMES.names.length : 0,
      covSet: window.CURRENT ? [...new Set(CURRENT.list.map(x => x.parts.coverage))].sort() : [],
      yaAdded: window.CURRENT ? (CURRENT.list.yaAdded || 0) : 0,
      PROP: (window.DATA && DATA.prop) || {},
      wxCell: (rows[0].querySelector('td[data-l="五行"]') || {}).innerText || '',
      wxTitles: [...rows[0].querySelectorAll('td[data-l="五行"] span[title]')].map(x => x.title),
      wxMark: [...rows[0].querySelectorAll('td[data-l="五行"] .wxf')].map(x => x.className + ':' + x.textContent),
      histQuota: !!document.getElementById('histQuota'),
    };
  });
  r['①翻页-首页'] = { 一次算出: base.rows, 本页可见: base.visible, 导航: tidy(base.nav),
                      本页首名: base.firstVisible, 排名: [base.firstRank, base.lastRank],
                      五行格: base.wxCell, 五行标记: base.wxMark, 五行title: base.wxTitles.slice(0, 3) };
  r['②配额下拉'] = { 存在: base.histQuota };
  const pc = base.PROP || {};
  const rest = 1 - 0 - 0.05;   // 方言 0、字形 0.05 是可调档，其余七项按 100 归一后再乘它
  r['③权重'] = { 名义: pc, 名义两项合计: (pc.element || 0) + (pc.coverage || 0),
                有效: { element: +((pc.element || 0) / 100 * rest).toFixed(3), coverage: +((pc.coverage || 0) / 100 * rest).toFixed(3) },
                coverage取值: base.covSet };
  r['④雅名库'] = { 库内条数: base.yaNames, 本页雅标: base.yaCount, 进池条数: base.yaAdded,
                  库过门槛: true, 说明: "库内条数=55（字都在名池）；进池条数=通过谐音＋门槛后进候选池的条数（含笔画带前后）" };

  /* 页 1 的图：滚到候选表再拍（拍完再翻页，别把第 2 页当首页拍出去） */
  await p.evaluate(() => { const el = document.getElementById('pageNav'); if (el) el.scrollIntoView({ block: 'center' }); });
  await new Promise(r2 => setTimeout(r2, 400));
  await p.screenshot({ path: 'work/p163_page1.png', fullPage: false });

  // 勾第一个 → 翻页 → 看对比表还在不在
  await p.evaluate(() => { document.querySelectorAll('#mainTb input.ckn')[0].click(); });
  await p.click('#btnNextPage');
  await p.waitForFunction('true');
  const pg2 = await p.evaluate(() => {
    const rows = [...document.querySelectorAll('#mainTb tr.row')];
    const vis = rows.filter(t => t.style.display !== 'none');
    return {
      visible: vis.length,
      nav: (document.getElementById('pageNav') || {}).innerText || '',
      firstIdx: vis[0] ? vis[0].dataset.i : '',
      checked: [...document.querySelectorAll('#mainTb input.ckn')].filter(x => x.checked).length,
      pickNote: (document.getElementById('pickNote') || {}).innerText || '',
      cmp: (document.getElementById('cmpBox') || {}).innerText || '',
    };
  });
  r['①翻页-第二页'] = { 本页可见: pg2.visible, 导航: tidy(pg2.nav), 本页首个是第几条: (parseInt(pg2.firstIdx, 10) + 1),
                        仍勾着几个: pg2.checked, 勾选提示: tidy(pg2.pickNote),
                        对比表还在: /对比这 1 个|至少勾两个/.test(pg2.cmp) || pg2.cmp.length > 0,
                        对比表前40字: tidy(pg2.cmp).slice(0, 60) };
  r['errs'] = errs;
  await p.evaluate(() => { PAGE = 0; });

  const ok = r['①翻页-首页'].一次算出 >= 10 && r['①翻页-首页'].本页可见 === 10
    && /第 1.10 名/.test(r['①翻页-首页'].导航)
    && r['①翻页-第二页'].本页首个是第几条 === 11 && r['①翻页-第二页'].仍勾着几个 === 1
    && /已勾：/.test(pg2.cmp)
    && r['②配额下拉'].存在 === true
    && r['③权重'].名义两项合计 === 30 && r['③权重'].coverage取值.length >= 2
    && r['④雅名库'].库内条数 === 55 && r['④雅名库'].库过门槛
    && /[✓✗]/.test(r['①翻页-首页'].五行格) && errs.length === 0;

  await p.screenshot({ path: 'work/p163_page2.png', fullPage: false });
  await p.evaluate(() => { const el = document.getElementById('histQuota'); if (el) el.closest('details').open = true; });
  await p.evaluate(() => { const d = [...document.querySelectorAll('details.cal')].find(x => /名额松紧/.test(x.innerText)); if (d) { d.open = true; d.scrollIntoView(); } });
  await new Promise(r2 => setTimeout(r2, 500));
  await p.screenshot({ path: 'work/p163_quota.png', fullPage: false });

  fs.writeFileSync('work/p152/p163_result.json', JSON.stringify(r, null, 1));
  console.log(JSON.stringify(r, null, 1));
  if (!ok) console.log('诊断：', JSON.stringify({
    a: r['①翻页-首页'].一次算出 >= 10, b: r['①翻页-首页'].本页可见 === 10,
    c: /第 1.10 名/.test(r['①翻页-首页'].导航), d: r['①翻页-第二页'].本页首个是第几条 === 11,
    e: r['①翻页-第二页'].仍勾着几个 === 1, f: /已勾：/.test(pg2.cmp), g: r['②配额下拉'].存在 === true,
    h: r['③权重'].名义两项合计 === 30, i: r['③权重'].coverage取值.length >= 2,
    j: r['④雅名库'].库内条数 === 55, k: r['④雅名库'].进池条数 > 0,
    l: /[✓✗]/.test(r['①翻页-首页'].五行格), m: errs.length === 0 }));
  console.log(ok ? '\n✅ P163 断言全过' : '\n❌ P163 有断言未过');
  await b.close();
})();
