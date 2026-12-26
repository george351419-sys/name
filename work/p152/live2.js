const puppeteer = require('/home/user/pptools/node_modules/puppeteer-core');
(async () => {
  const b = await puppeteer.launch({ executablePath: '/usr/local/bin/chromium', headless: 'new',
    protocolTimeout: 400000, args: ['--no-sandbox', '--disable-dev-shm-usage'] });
  const p = await b.newPage();
  await p.setViewport({ width: 1400, height: 1000 });
  const t0 = Date.now();
  await p.goto('https://george351419-sys.github.io/name/?v=' + Date.now(), { waitUntil: 'domcontentloaded', timeout: 90000 });
  console.log('DOMContentLoaded', Math.round((Date.now() - t0) / 1000) + 's');
  await p.waitForFunction('document.getElementById("bazi").style.display==="block"', { timeout: 120000 });
  console.log('速览卡', Math.round((Date.now() - t0) / 1000) + 's', '| 内核就绪?', await p.evaluate(() => window.KERNEL.ready));
  const el = await p.$('#bazi'); await el.screenshot({ path: 'work/p152_live_quick.png' });
  await p.screenshot({ path: 'work/p152_live_home.png' });
  await p.evaluate(() => document.getElementById('go').click());
  await p.waitForFunction('document.querySelectorAll("#result tbody tr").length>0', { timeout: 330000 });
  console.log('生成完成', Math.round((Date.now() - t0) / 1000) + 's 行数',
    await p.evaluate(() => document.querySelectorAll('#result tbody tr').length));
  const z = await p.$('#bazi'); await z.screenshot({ path: 'work/p152_live_bazi.png' });
  const r = await p.$('#result'); await r.screenshot({ path: 'work/p152_live_result.png' });
  await b.close();
})().catch(e => { console.error('ERR', e.message); process.exit(1); });
