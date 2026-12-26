const puppeteer = require('/home/user/pptools/node_modules/puppeteer-core');
(async () => {
  const b = await puppeteer.launch({ executablePath: '/usr/local/bin/chromium', args: ['--no-sandbox'] });
  const page = await b.newPage();
  await page.setViewport({ width: 1200, height: 1000, deviceScaleFactor: 1 });
  await page.goto('http://127.0.0.1:8899/index.html', { waitUntil: 'domcontentloaded', timeout: 60000 });
  for (let i = 0; i < 60; i++) { const g = await page.evaluate(() => { const x = document.getElementById('go'); return !!(x && !x.disabled); }); if (g) break; await new Promise(r => setTimeout(r, 3000)); }
  await page.evaluate(() => {
    const set = (id, v) => { const el = document.getElementById(id); if (el) { el.value = v; el.dispatchEvent(new Event('input')); el.dispatchEvent(new Event('change')); } };
    set('surname', '林'); set('date', '2026-12-18'); set('time', '08:30'); set('sex', 'male');
    set('fsurname', '陈'); set('msurname', '王');
    document.getElementById('fsurname').scrollIntoView({ block: 'center' });
  });
  await new Promise(r => setTimeout(r, 600));
  await page.screenshot({ path: 'work/p147_form.png' });
  await page.click('#go');
  for (let i = 0; i < 40; i++) { const n = await page.evaluate(() => document.querySelectorAll('#result tr.row').length); if (n > 0) break; await new Promise(r => setTimeout(r, 3000)); }
  await new Promise(r => setTimeout(r, 1200));
  const box = await page.evaluate(() => {
    const rows = [...document.querySelectorAll('#result tr.row')];
    if (!rows.length) return null;
    const a = rows[0].getBoundingClientRect(), z = rows[rows.length - 1].getBoundingClientRect();
    return { y: a.y + scrollY - 46, h: z.y + z.height - a.y + 96, x: a.x + scrollX - 8, w: Math.min(1000, a.width + 24) };
  });
  if (box) await page.screenshot({ path: 'work/p147_result.png', clip: { x: Math.max(0, box.x), y: Math.max(0, box.y), width: box.w, height: box.h } });
  const share = await page.evaluate(() => { document.getElementById('expShare').click(); return new Promise(r => setTimeout(() => r((document.getElementById('shareUrl') || {}).value || ''), 1500)); });
  const p2 = await b.newPage();
  await p2.setViewport({ width: 980, height: 1100, deviceScaleFactor: 1 });
  await p2.goto(share.replace('https://george351419-sys.github.io/name/share.html', 'http://127.0.0.1:8899/share.html'), { waitUntil: 'networkidle2', timeout: 90000 });
  await new Promise(r => setTimeout(r, 2500));
  const okd = await p2.evaluate(() => { const d = [...document.querySelectorAll('details')].find(x => /拆分三轴/.test(x.textContent)); if (!d) return false; d.open = true; return true; });
  console.log('DETAILS', okd);
  await new Promise(r => setTimeout(r, 600));
  const bb = await p2.evaluate(() => { const d = [...document.querySelectorAll('details')].find(x => /拆分三轴/.test(x.textContent)); const r = d.getBoundingClientRect(); return { y: r.y + scrollY, h: r.height }; });
  await p2.screenshot({ path: 'work/p147_split.png', clip: { x: 8, y: Math.max(0, bb.y - 12), width: 950, height: Math.min(880, bb.h + 30) } });
  console.log('DONE', share.slice(-20));
  await b.close();
})();
