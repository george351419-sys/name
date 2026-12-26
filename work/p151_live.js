// P151 线上验证：等内核就绪 → 生成 → 截图（验证 py_src.json 修复）
const puppeteer = require('/home/user/pptools/node_modules/puppeteer-core');
(async () => {
  const b = await puppeteer.launch({ executablePath: '/usr/local/bin/chromium', args: ['--no-sandbox', '--disable-dev-shm-usage'] });
  const p = await b.newPage();
  const logs = [];
  p.on('console', m => { const t = m.text(); if (/源码包|内核|失败|错误/.test(t)) logs.push(t.slice(0, 160)); });
  await p.setViewport({ width: 1200, height: 1000 });
  const t0 = Date.now();
  await p.goto('https://george351419-sys.github.io/name/', { waitUntil: 'domcontentloaded', timeout: 120000 });
  let ok = false;
  while (Date.now() - t0 < 480000) {
    const st = await p.evaluate(() => {
      const g = document.getElementById('go');
      const boot = (document.getElementById('bootmsg') || {}).textContent || '';
      return { dis: g ? g.disabled : true, boot: boot.slice(0, 120) };
    });
    if (!st.dis) { ok = true; break; }
    await new Promise(r => setTimeout(r, 5000));
  }
  console.log('READY', ok, Math.round((Date.now() - t0) / 1000) + 's');
  if (!ok) { console.log('LOG', JSON.stringify(logs.slice(0, 4))); await b.close(); process.exit(2); }
  await p.evaluate(() => {
    const s = document.getElementById('surname'); s.value = '林'; s.dispatchEvent(new Event('input', { bubbles: true }));
    document.getElementById('sex').value = 'male';
    document.getElementById('date').value = '2026-12-18';
    document.getElementById('time').value = '08:30';
    document.getElementById('date').dispatchEvent(new Event('change', { bubbles: true }));
    document.getElementById('time').dispatchEvent(new Event('change', { bubbles: true }));
  });
  await p.click('#go');
  const t1 = Date.now();
  let rows = 0;
  while (Date.now() - t1 < 180000) {
    rows = await p.evaluate(() => document.querySelectorAll('#result table tr').length);
    if (rows > 3) break;
    await new Promise(r => setTimeout(r, 2500));
  }
  console.log('ROWS', rows, Math.round((Date.now() - t1) / 1000) + 's');
  const first = await p.evaluate(() => {
    const tr = document.querySelector('#result table tr:nth-child(2)');
    return tr ? tr.textContent.replace(/\s+/g, ' ').slice(0, 60) : '';
  });
  console.log('FIRST', first);
  const box = await p.evaluate(() => {
    const all = [...document.querySelectorAll('div')];
    const t = all.filter(e => /候选\s*\d+\s*个/.test(e.textContent || '')).pop();
    if (!t) return null; const r = t.getBoundingClientRect();
    return { x: Math.max(0, r.x), y: r.y + window.scrollY, w: r.width, h: 700 };
  });
  await p.screenshot({ path: 'work/p151_live_result.png', clip: box || { x: 0, y: 0, width: 1200, height: 700 } });
  await b.close();
})();
