/** P165 交付图：①雅名库期刊表（勾选/五行/笔画和/声调型/带内外）②翻页条在表下 ③父母生肖算式 ④手机。 */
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
  const shot = async (w, h, out, fn, zod) => {
    const p = await b.newPage(); await p.setCacheEnabled(false);
    await p.setViewport({ width: w, height: h, deviceScaleFactor: w < 500 ? 2 : 1.4 });
    await p.goto('http://127.0.0.1:8899/index.html', { waitUntil: 'domcontentloaded' });
    await p.evaluate(() => { try { localStorage.clear(); } catch (e) {} });
    await p.reload({ waitUntil: 'domcontentloaded' });
    await go(p, zod);
    await p.evaluate(fn);
    await new Promise(r => setTimeout(r, 400));
    await p.screenshot({ path: out, fullPage: false });
    console.log(out, JSON.stringify(await p.evaluate(() => ({ sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth }))));
    await p.close();
  };
  // ①雅名库期刊表：展开、勾两条
  await shot(1420, 1080, 'work/p165_ya.png', () => {
    const d = [...document.querySelectorAll('details')].find(x => /雅名库/.test(x.innerText));
    if (d) d.open = true;
    const cs = [...document.querySelectorAll('input.cky')].slice(0, 2);
    cs.forEach(c => { c.checked = true; c.dispatchEvent(new Event('change', { bubbles: true })); });
    if (d) window.scrollTo(0, d.getBoundingClientRect().top + window.scrollY - 120);
  }, true);
  // ②翻页条在表下
  await shot(1420, 980, 'work/p165_page.png', () => {
    const pb = document.getElementById('pageBar');
    window.scrollTo(0, (pb ? pb.getBoundingClientRect().top + window.scrollY : 0) - 620);
  }, true);
  // ③父母生肖算式（表单区）
  await shot(1420, 720, 'work/p165_zod.png', () => {
    const el = document.getElementById('fzod');
    window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 200);
  }, true);
  // ④手机
  await shot(390, 1100, 'work/p165_mobile.png', () => {
    const row = document.querySelector('#mainTb tr.row');
    if (row) window.scrollTo(0, row.getBoundingClientRect().top + window.scrollY - 90);
  }, true);
  await b.close();
})();
