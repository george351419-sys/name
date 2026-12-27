/** P164 交付图：①桌面结果表（验证列序）②雅名库漏斗 ③手机卡片。 */
const puppeteer = require('/home/user/pptools/node_modules/puppeteer-core');
(async () => {
  const b = await puppeteer.launch({ executablePath: '/usr/local/bin/chromium', headless: 'new',
    args: ['--no-sandbox', '--disable-dev-shm-usage'], protocolTimeout: 900000 });
  const go = async p => {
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
    await p.click('#go');
    await p.waitForFunction('window.KERNEL && window.KERNEL.ready===true', { timeout: 300000 });
    await p.evaluate(() => document.getElementById('go').click());
    await p.waitForFunction('document.querySelectorAll("#mainTb tr.row").length>0', { timeout: 180000 });
    await new Promise(r => setTimeout(r, 500));
  };
  const shot = async (w, h, out, fn) => {
    const p = await b.newPage();
    await p.setViewport({ width: w, height: h, deviceScaleFactor: w < 500 ? 2 : 1.5 });
    await p.goto('http://127.0.0.1:8899/index.html', { waitUntil: 'domcontentloaded' });
    await p.evaluate(() => { try { localStorage.clear(); } catch (e) {} });
    await p.reload({ waitUntil: 'domcontentloaded' });
    await go(p);
    await p.evaluate(fn);
    await new Promise(r => setTimeout(r, 400));
    await p.screenshot({ path: out, fullPage: false });
    console.log(out, JSON.stringify(await p.evaluate(() => ({ sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth }))));
    await p.close();
  };
  await shot(1420, 1000, 'work/p164_table.png', () => {
    const t = document.getElementById('mainTbl');
    window.scrollTo(0, t.getBoundingClientRect().top + window.scrollY - 70);
  });
  await shot(1420, 900, 'work/p164_ya.png', () => {
    const d = [...document.querySelectorAll('details')].find(x => /雅名库/.test(x.innerText));
    if (d) { d.open = true; window.scrollTo(0, d.getBoundingClientRect().top + window.scrollY - 120); }
  });
  await shot(390, 1100, 'work/p164_mobile.png', () => {
    const row = document.querySelector('#mainTb tr.row');
    if (row) window.scrollTo(0, row.getBoundingClientRect().top + window.scrollY - 90);
  });
  await b.close();
})();
