// 线上验收截图：折叠态 / 展开态 / 生成结果
const puppeteer = require('/home/user/pptools/node_modules/puppeteer-core');
const URL = 'https://george351419-sys.github.io/name/';
(async () => {
  const b = await puppeteer.launch({ executablePath: '/usr/local/bin/chromium', args: ['--no-sandbox', '--disable-dev-shm-usage'] });
  const p = await b.newPage();
  await p.setViewport({ width: 1200, height: 1000, deviceScaleFactor: 1 });
  await p.goto(URL, { waitUntil: 'domcontentloaded', timeout: 90000 });
  // 等内核：每 6 秒看 #go.disabled
  let t0 = Date.now(), ok = false;
  while (Date.now() - t0 < 420000) {
    const dis = await p.evaluate(() => { const g = document.getElementById('go'); return g ? g.disabled : true; });
    if (!dis) { ok = true; break; }
    await new Promise(r => setTimeout(r, 6000));
  }
  console.log('go ready', ok, 'waited', Math.round((Date.now() - t0) / 1000), 's');
  if (!ok) { await b.close(); process.exit(2); }
  await new Promise(r => setTimeout(r, 1200));
  await p.screenshot({ path: 'work/p148_live_form.png', clip: { x: 0, y: 0, width: 1200, height: 560 } });
  await p.evaluate(() => { document.getElementById('advbox').open = true; });
  await new Promise(r => setTimeout(r, 300));
  const adv = await p.$('#advbox');
  await adv.screenshot({ path: 'work/p148_live_adv.png' });
  // 填表：林 / 男 / 2026-12-18 08:30
  await p.evaluate(() => { document.getElementById('advbox').open = false; });
  await p.click('#surname', { clickCount: 3 }); await p.type('#surname', '林');
  await p.select('#sex', 'm').catch(() => {});
  await p.evaluate(() => {
    const d = document.getElementById('date'), t = document.getElementById('time');
    if (d) d.value = '2026-12-18';
    if (t) t.value = '08:30';
    d && d.dispatchEvent(new Event('change', { bubbles: true }));
    t && t.dispatchEvent(new Event('change', { bubbles: true }));
  });
  await p.click('#go');
  let rok = false; t0 = Date.now();
  while (Date.now() - t0 < 240000) {
    const n = await p.evaluate(() => document.querySelectorAll('#result tbody tr').length);
    if (n > 0) { rok = true; break; }
    await new Promise(r => setTimeout(r, 3000));
  }
  console.log('result rows', rok, 'waited', Math.round((Date.now() - t0) / 1000), 's');
  await new Promise(r => setTimeout(r, 1500));
  const res = await p.$('#result');
  if (res) await res.screenshot({ path: 'work/p148_live_result.png' });
  else await p.screenshot({ path: 'work/p148_live_result.png' });
  await b.close();
})();
