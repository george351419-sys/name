const puppeteer = require('/home/user/pptools/node_modules/puppeteer-core');
const U = process.argv[2] || 'http://127.0.0.1:8899/index.html';
(async () => {
  const b = await puppeteer.launch({ executablePath: '/usr/local/bin/chromium', headless: 'new',
    args: ['--no-sandbox', '--disable-dev-shm-usage'] });
  const p = await b.newPage();
  await p.setViewport({ width: 1400, height: 1000 });
  const t0 = Date.now();
  await p.goto(U, { waitUntil: 'load', timeout: 120000 });
  console.log('load 事件', Math.round((Date.now() - t0) / 1000) + 's');
  await p.waitForFunction('document.getElementById("bazi").style.display==="block"', { timeout: 60000 });
  console.log('速览卡', Math.round((Date.now() - t0) / 1000) + 's',
    '| 内核已就绪?', await p.evaluate(() => window.KERNEL.ready),
    '| 按钮', await p.evaluate(() => document.getElementById('go').textContent + '/' + document.getElementById('go').disabled));
  await p.screenshot({ path: 'work/p152_lazy_home.png' });
  await p.evaluate(() => document.getElementById('go').click());
  await p.waitForFunction('document.querySelectorAll("#result tbody tr").length>0', { timeout: 300000 });
  console.log('生成完成', Math.round((Date.now() - t0) / 1000) + 's',
    '行数', await p.evaluate(() => document.querySelectorAll('#result tbody tr').length));
  const z = await p.$('#bazi'); await z.screenshot({ path: 'work/p152_lazy_bazi.png' });
  await b.close();
})().catch(e => { console.error('ERR', e.message); process.exit(1); });
