const puppeteer = require('/home/user/pptools/node_modules/puppeteer-core');
(async () => {
  const b = await puppeteer.launch({ executablePath: '/usr/local/bin/chromium', args: ['--no-sandbox', '--disable-dev-shm-usage'] });
  const p = await b.newPage();
  await p.setViewport({ width: 1200, height: 1000 });
  await p.goto('https://george351419-sys.github.io/name/', { waitUntil: 'domcontentloaded', timeout: 90000 });
  await new Promise(r => setTimeout(r, 3000));
  console.log('ver', await p.evaluate(() => (document.getElementById('verno') || {}).textContent));
  const qh = await p.evaluate(() => [...document.querySelectorAll('.qh')].map(b => b.dataset.tip));
  console.log('QH_LIVE', JSON.stringify(qh));
  await p.evaluate(() => {
    document.getElementById('advbox').open = true;
    document.querySelectorAll('.advbody details.grp')[1].open = true;
    const t = document.querySelector('.qh[data-tip="wxtip"]'); if (t) t.click();
  });
  await new Promise(r => setTimeout(r, 500));
  await p.reload({ waitUntil: 'domcontentloaded' });
  await new Promise(r => setTimeout(r, 2600));
  const st = await p.evaluate(() => ({
    adv: document.getElementById('advbox').open,
    grp: [...document.querySelectorAll('.advbody details.grp')].map(d => d.open),
    tips: [...document.querySelectorAll('.hint.on')].map(e => e.id)
  }));
  console.log('RESTORED_LIVE', JSON.stringify(st));
  const adv = await p.$('#advbox');
  if (adv) await adv.screenshot({ path: 'work/p150_live_adv.png' });
  const m = await b.newPage();
  await m.setViewport({ width: 390, height: 844, isMobile: true, deviceScaleFactor: 2 });
  await m.goto('https://george351419-sys.github.io/name/', { waitUntil: 'domcontentloaded', timeout: 90000 });
  await new Promise(r => setTimeout(r, 2200));
  await m.evaluate(() => { document.getElementById('advbox').open = true; });
  await new Promise(r => setTimeout(r, 400));
  const a2 = await m.$('#advbox');
  if (a2) await a2.screenshot({ path: 'work/p150_live_m.png' });
  console.log('MOBILE', JSON.stringify(await m.evaluate(() => ({ w: document.documentElement.clientWidth, sw: document.documentElement.scrollWidth }))));
  await b.close();
})();
