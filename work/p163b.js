/** P163 交付图：手机 390 分页/五行列 + 桌面雅名库展开。 */
const puppeteer = require('/home/user/pptools/node_modules/puppeteer-core');
(async () => {
  const b = await puppeteer.launch({ executablePath: '/usr/local/bin/chromium', headless: 'new',
    args: ['--no-sandbox', '--disable-dev-shm-usage'], protocolTimeout: 900000 });
  const fill = (p) => p.evaluate(() => {
    document.getElementById('surname').value = '陶';
    document.getElementById('fsurname').value = '陈';
    document.getElementById('msurname').value = '王';
    document.getElementById('date').value = '2026-12-21';
    document.getElementById('time').value = '10:00';
    document.getElementById('sex').value = 'female';
    document.getElementById('top').value = '50';
    document.querySelectorAll('input,select').forEach(e => e.dispatchEvent(new Event('input', { bubbles: true })));
  });

  for (const [w, h, out] of [[390, 900, 'work/p163_mobile.png'], [1420, 1150, 'work/p163_ya.png']]) {
    const p = await b.newPage();
    await p.setViewport({ width: w, height: h, deviceScaleFactor: w < 500 ? 2 : 1.5 });
    await p.goto('http://127.0.0.1:8899/index.html', { waitUntil: 'domcontentloaded' });
    await p.evaluate(() => { try { localStorage.clear(); } catch (e) {} });
    await p.reload({ waitUntil: 'domcontentloaded' });
    await fill(p);
    await p.click('#go');   // 第一次点：触发内核加载
    await p.waitForFunction('window.KERNEL && window.KERNEL.ready===true', { timeout: 300000 });
    await p.evaluate(() => document.getElementById('go').click());
    await p.waitForFunction('document.querySelectorAll("#mainTb tr.row").length>0', { timeout: 180000 });
    if (w > 500) {
      await p.evaluate(() => {
        const d = [...document.querySelectorAll('details')].find(x => /雅名库/.test(x.innerText));
        if (d) d.open = true;
      });
      await new Promise(r => setTimeout(r, 300));
    }
    await p.evaluate(() => { const el = document.getElementById('pageNav'); if (el) el.scrollIntoView({ block: 'start' }); });
    await new Promise(r => setTimeout(r, 400));
    await p.screenshot({ path: out, fullPage: false });
    const info = await p.evaluate(() => ({ sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth }));
    console.log(out, JSON.stringify(info));
    await p.close();
  }
  await b.close();
})();
