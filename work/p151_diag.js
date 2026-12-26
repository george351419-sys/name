const puppeteer = require('/home/user/pptools/node_modules/puppeteer-core');
(async () => {
  const b = await puppeteer.launch({ executablePath: '/usr/local/bin/chromium', args: ['--no-sandbox', '--disable-dev-shm-usage'] });
  const p = await b.newPage();
  const fails = [];
  p.on('requestfailed', r => fails.push(r.url().split('/').pop() + ' :: ' + (r.failure() || {}).errorText));
  const st = { 400: [], 500: [] };
  p.on('response', r => { if (r.status() >= 400) st[400].push(r.status() + ' ' + r.url().slice(0, 90)); });
  await p.setViewport({ width: 1200, height: 900 });
  await p.goto('https://george351419-sys.github.io/name/', { waitUntil: 'domcontentloaded', timeout: 120000 });
  for (let i = 0; i < 14; i++) {
    await new Promise(r => setTimeout(r, 12000));
    const s = await p.evaluate(() => {
      const bm = (document.getElementById('bootmsg') || {}).textContent || '';
      const go = document.getElementById('go');
      const err = [...document.querySelectorAll('div')].some(d => /内核没加载成功|装源码/.test(d.textContent || ''));
      return { bm: bm.replace(/\s+/g, ' ').slice(0, 90), dis: go ? go.disabled : true, err };
    });
    console.log((i * 12) + 's', JSON.stringify(s));
    if (!s.dis) { console.log('READY'); break; }
    if (/失败/.test(s.bm)) { console.log('BOOT_FAIL'); break; }
  }
  console.log('REQFAIL', JSON.stringify(fails.slice(0, 6)));
  console.log('HTTP4XX', JSON.stringify(st[400].slice(0, 6)));
  await b.close();
})();
