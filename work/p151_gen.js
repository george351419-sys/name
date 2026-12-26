// P151：线上验证修复后的加载 + 生成（等就绪 → 填表 → 生成 → 截候选表）
const puppeteer = require('/home/user/pptools/node_modules/puppeteer-core');

(async () => {
  const b = await puppeteer.launch({
    executablePath: '/usr/local/bin/chromium',
    args: ['--no-sandbox', '--disable-dev-shm-usage']
  });
  const p = await b.newPage();
  await p.setViewport({ width: 1200, height: 1000 });
  await p.goto('https://george351419-sys.github.io/name/', { waitUntil: 'domcontentloaded', timeout: 120000 });

  let ok = false;
  const t0 = Date.now();
  let last = '';
  while (Date.now() - t0 < 300000) {
    await new Promise(r => setTimeout(r, 4000));
    const s = await p.evaluate(() => {
      const g = document.getElementById('go');
      const bm = (document.getElementById('bootmsg') || {}).textContent || '';
      return { dis: g ? g.disabled : true, bm: bm.replace(/\s+/g, ' ').slice(0, 70) };
    }).catch(() => ({ dis: true, bm: 'evalfail' }));
    last = s.bm;
    if (!s.dis) { ok = true; break; }
  }
  console.log('READY', ok, Math.round((Date.now() - t0) / 1000) + 's', '| boot:', last);
  if (!ok) { await b.close(); process.exit(2); }

  await p.evaluate(() => {
    const s = document.getElementById('surname');
    s.value = '林';
    s.dispatchEvent(new Event('input', { bubbles: true }));
    document.getElementById('sex').value = 'male';
    document.getElementById('date').value = '2026-12-18';
    document.getElementById('time').value = '08:30';
    document.getElementById('date').dispatchEvent(new Event('change', { bubbles: true }));
    document.getElementById('time').dispatchEvent(new Event('change', { bubbles: true }));
  });
  await p.click('#go');

  let rows = 0;
  const t1 = Date.now();
  while (Date.now() - t1 < 150000) {
    await new Promise(r => setTimeout(r, 2500));
    rows = await p.evaluate(() => document.querySelectorAll('#result table tr').length).catch(() => 0);
    if (rows > 3) break;
  }
  const first = await p.evaluate(() => {
    const tr = document.querySelector('#result table tr:nth-child(2)');
    return tr ? tr.textContent.replace(/\s+/g, ' ').slice(0, 70) : '';
  }).catch(() => '');
  console.log('ROWS', rows, '| FIRST', first);

  const box = await p.evaluate(() => {
    const all = [...document.querySelectorAll('div')];
    const t = all.filter(e => /候选\s*\d+\s*个/.test(e.textContent || '')).pop();
    if (!t) return null;
    const r = t.getBoundingClientRect();
    return { x: Math.max(0, r.x), y: r.y + window.scrollY, w: r.width, h: 700 };
  }).catch(() => null);
  await p.screenshot({ path: 'work/p151_live_result.png', clip: box || { x: 0, y: 0, width: 1200, height: 700 } });
  console.log('SHOT ok');
  await b.close();
})();
