/**
 * P161 截图：① 桌面「先看代价」两档摆出来；② 桌面已开「大凶＋小凶」；③ 手机 390 已开档位。
 * 注意：puppeteer 多视口循环必须用 evaluateOnNewDocument 清 localStorage，否则两张图会一模一样（P160 踩过）。
 */
const puppeteer = require('/home/user/pptools/node_modules/puppeteer-core');

(async () => {
  const b = await puppeteer.launch({ executablePath: '/usr/local/bin/chromium', headless: 'new',
    args: ['--no-sandbox', '--disable-dev-shm-usage'], protocolTimeout: 900000 });
  const shot = async (w, h, dpr, file, act) => {
    const p = await b.newPage();
    await p.setViewport({ width: w, height: h, deviceScaleFactor: dpr });
    await p.evaluateOnNewDocument(() => { try { localStorage.removeItem('name_dibad'); } catch (e) {} });
    await p.goto('http://127.0.0.1:8899/index.html', { waitUntil: 'domcontentloaded' });
    await p.evaluate(() => {
      document.getElementById('surname').value = '李';
      document.getElementById('fsurname').value = '陈';
      document.getElementById('msurname').value = '王';
      document.getElementById('date').value = '2026-12-21';
      document.getElementById('time').value = '10:00';
      document.getElementById('sex').value = '女';
      document.querySelectorAll('input,select').forEach(e => e.dispatchEvent(new Event('input', { bubbles: true })));
    });
    await p.click('#go');
    await p.waitForFunction('window.KERNEL && window.KERNEL.ready===true', { timeout: 300000 });
    await p.evaluate(() => document.getElementById('go').click());
    await p.waitForFunction('document.querySelectorAll("#mainTb tr.row").length>0', { timeout: 120000 });
    await new Promise(r => setTimeout(r, 700));
    if (act) await act(p);
    await new Promise(r => setTimeout(r, 900));
    // 把代价块 / 说明行滚进视野（不裁切、不混坐标：只滚 window）
    await p.evaluate(() => {
      const t = document.getElementById('diAsk') || document.getElementById('diWarn');
      if (t) { const y = t.getBoundingClientRect().top + window.scrollY - 190; window.scrollTo(0, Math.max(0, y)); }
    });
    await new Promise(r => setTimeout(r, 400));
    await p.screenshot({ path: file });
    const ov = await p.evaluate(() => ({ sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth }));
    console.log(file, JSON.stringify(ov));
    await p.close();
  };

  // ① 桌面：点「拦掉 ▸」→ 代价块
  await shot(1420, 1120, 1.5, 'work/p161_ask.png', async p => {
    await p.evaluate(() => { const e = document.querySelector('#sumBar [data-di-on]'); if (e) e.click(); });
    await p.waitForFunction('(document.getElementById("diAskRows")||{}).innerText && !/正在算/.test(document.getElementById("diAskRows").innerText)', { timeout: 180000 });
  });
  // ② 桌面：开「大凶＋小凶」
  await shot(1420, 1120, 1.5, 'work/p161_badwarn.png', async p => {
    await p.select('#dibad', 'badwarn');
    await p.waitForFunction('document.getElementById("diWarn") && /大凶＋小凶/.test(document.getElementById("diWarn").innerText)', { timeout: 180000 });
    await p.evaluate(() => { const e = document.getElementById('diListBtn'); if (e) e.click(); });
  });
  // ③ 手机 390：代价块
  await shot(390, 844, 2, 'work/p161_mobile.png', async p => {
    await p.evaluate(() => { const e = document.querySelector('#sumBar [data-di-on]'); if (e) e.click(); });
    await p.waitForFunction('(document.getElementById("diAskRows")||{}).innerText && !/正在算/.test(document.getElementById("diAskRows").innerText)', { timeout: 180000 });
  });
  await b.close();
})();
