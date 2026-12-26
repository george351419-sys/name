const puppeteer = require('/home/user/pptools/node_modules/puppeteer-core');
const URL0 = process.argv[2] || 'http://127.0.0.1:8899/index.html';
const TAG = process.argv[3] || 'local';
(async () => {
  const b = await puppeteer.launch({ executablePath: '/usr/local/bin/chromium', headless: 'new',
    args: ['--no-sandbox', '--disable-dev-shm-usage'] });
  const p = await b.newPage();
  await p.setViewport({ width: 1400, height: 1100, deviceScaleFactor: 1 });
  const t0 = Date.now();
  await p.goto(URL0, { waitUntil: 'load', timeout: 60000 });
  await p.waitForFunction('window.QUICK && document.getElementById("bazi").style.display==="block"', { timeout: 30000 });
  console.log('速览就绪', Math.round((Date.now() - t0) / 1000) + 's');
  const q = await p.$('#bazi'); await q.screenshot({ path: `work/p152_${TAG}_quick.png` });
  await p.waitForFunction('window.KERNEL && window.KERNEL.ready === true', { timeout: 300000 });
  console.log('内核就绪', Math.round((Date.now() - t0) / 1000) + 's');
  await p.evaluate(() => {
    document.getElementById('surname').value = '李';
    document.getElementById('date').value = '2026-12-21';
    document.getElementById('time').value = '10:00';
    document.getElementById('go').click();
  });
  await new Promise(r => setTimeout(r, 5000));
  const rows = await p.evaluate(() => document.querySelectorAll('#result tbody tr').length);
  const bz = await p.evaluate(() => document.getElementById('bazi').innerText.split('\n')[0]);
  console.log('结果行数', rows, '| 命盘卡首行', bz);
  const r = await p.$('#result'); await r.screenshot({ path: `work/p152_${TAG}_result.png` });
  const z = await p.$('#bazi'); await z.screenshot({ path: `work/p152_${TAG}_bazi.png` });
  await b.close();
})().catch(e => { console.error('ERR', e.message); process.exit(1); });
