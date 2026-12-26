const puppeteer = require('/home/user/pptools/node_modules/puppeteer-core');
(async () => {
  const b = await puppeteer.launch({ executablePath: '/usr/local/bin/chromium', headless: 'new',
    args: ['--no-sandbox', '--disable-dev-shm-usage'] });
  const p = await b.newPage();
  await p.setViewport({ width: 1400, height: 1000 });
  const t0 = Date.now();
  await p.goto('https://george351419-sys.github.io/name/?v=' + Date.now(), { waitUntil: 'load', timeout: 90000 });
  const tLoad = Math.round((Date.now() - t0) / 1000);
  await p.waitForFunction('document.getElementById("bazi").style.display==="block"', { timeout: 60000 });
  const tQuick = Math.round((Date.now() - t0) / 1000);
  const txt = await p.evaluate(() => document.getElementById('bazi').innerText.replace(/\s+/g, ' ').slice(0, 160));
  console.log(`首屏 ${tLoad}s｜速览卡 ${tQuick}s｜${txt}`);
  const el = await p.$('#bazi'); if (el) await el.screenshot({ path: 'work/p152_live_quick.png' });
  await p.screenshot({ path: 'work/p152_live_home.png' });
  await b.close();
})().catch(e => { console.error('ERR', e.message); process.exit(1); });
