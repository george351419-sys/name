/** P166 交付图：①扩池后结果表（新字现身）②按「字库」筛选与池规模 ③雅名库期刊表仍在 ④手机。 */
const puppeteer = require('/home/user/pptools/node_modules/puppeteer-core');
(async () => {
  const b = await puppeteer.launch({ executablePath: '/usr/local/bin/chromium', headless: 'new',
    args: ['--no-sandbox', '--disable-dev-shm-usage'], protocolTimeout: 900000 });
  const go = async (p, zod) => {
    await p.evaluate((zod) => {
      document.getElementById('surname').value = '陶';
      document.getElementById('fsurname').value = '陈';
      document.getElementById('msurname').value = '王';
      if (zod) { document.getElementById('fzod').value = '虎'; document.getElementById('mzod').value = '牛'; }
      document.getElementById('date').value = '2026-12-21';
      document.getElementById('time').value = '10:00';
      document.getElementById('sex').value = 'female';
      document.getElementById('top').value = '50';
      document.querySelectorAll('input,select').forEach(e => e.dispatchEvent(new Event('input', { bubbles: true })));
    }, zod);
    await p.click('#go');
    await p.waitForFunction('window.KERNEL && window.KERNEL.ready===true', { timeout: 300000 });
    await p.evaluate(() => document.getElementById('go').click());
    await p.waitForFunction('document.querySelectorAll("#mainTb tr.row").length>0', { timeout: 180000 });
    await new Promise(r => setTimeout(r, 500));
  };
  const shot = async (w, h, out, fn) => {
    const p = await b.newPage(); await p.setCacheEnabled(false);
    await p.setViewport({ width: w, height: h, deviceScaleFactor: w < 500 ? 2 : 1.4 });
    await p.goto('http://127.0.0.1:8899/index.html', { waitUntil: 'domcontentloaded' });
    await p.evaluate(() => { try { localStorage.clear(); } catch (e) {} });
    await p.reload({ waitUntil: 'domcontentloaded' });
    await go(p, true);
    await p.evaluate(fn);
    await new Promise(r => setTimeout(r, 400));
    await p.screenshot({ path: out, fullPage: false });
    console.log(out, JSON.stringify(await p.evaluate(() => ({ sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth }))));
    await p.close();
  };
  // ① 结果表前排（扩池后新字进榜）
  await shot(1420, 1000, 'work/p166_table.png', () => {
    const t = document.getElementById('mainTbl');
    window.scrollTo(0, t.getBoundingClientRect().top + window.scrollY - 150);
  });
  // ② 高级设置里的字库/池规模与「为什么只出这么几个」
  await shot(1420, 980, 'work/p166_pool.png', () => {
    const adv = document.getElementById('advbox');
    if (adv) adv.open = true;
    const note = document.getElementById('pickNote') || document.getElementById('bandreach');
    window.scrollTo(0, (note ? note.getBoundingClientRect().top + window.scrollY : 0) - 260);
  });
  // ③ 三路五行统计（meta.wx 现算：485／260／83.7%）
  await shot(1420, 980, 'work/p166_wx.png', () => {
    const d = [...document.querySelectorAll('details')].find(x => /三条路/.test(x.innerText || ""));
    if (d) d.open = true;
    const row = document.querySelector('#mainTb tr.row');
    if (row) window.scrollTo(0, row.getBoundingClientRect().top + window.scrollY - 620);
  });
  // ④ 手机
  await shot(390, 1100, 'work/p166_mobile.png', () => {
    const row = document.querySelector('#mainTb tr.row');
    if (row) window.scrollTo(0, row.getBoundingClientRect().top + window.scrollY - 90);
  });
  await b.close();
})();
