const puppeteer = require('/home/user/pptools/node_modules/puppeteer-core');
(async () => {
  const b = await puppeteer.launch({ executablePath: '/usr/local/bin/chromium', args: ['--no-sandbox', '--disable-dev-shm-usage'] });
  const page = await b.newPage();
  await page.setViewport({ width: 1400, height: 1100 });
  page.on('requestfailed', r => { if (/pyodide|wasm|py_src/.test(r.url())) console.log('REQFAIL', r.url().slice(-46)); });
  await page.goto('https://george351419-sys.github.io/name/', { waitUntil: 'domcontentloaded', timeout: 120000 });
  let go = false;
  for (let i = 0; i < 80; i++) {
    go = await page.evaluate(() => { const g = document.getElementById('go'); return !!(g && !g.disabled); });
    if (go) { console.log('GO_ENABLED at', i * 6, 's'); break; }
    if (i % 5 === 0) console.log('boot', i * 6, (await page.evaluate(() => (document.getElementById('bootmsg') || {}).textContent || '')).slice(0, 40));
    await new Promise(r => setTimeout(r, 6000));
  }
  await page.evaluate(() => {
    const set = (id, v) => { const el = document.getElementById(id); if (el) { el.value = v; el.dispatchEvent(new Event('input')); el.dispatchEvent(new Event('change')); } };
    set('surname', '林'); set('date', '2026-12-18'); set('time', '08:30'); set('sex', 'male');
    set('fsurname', '陈'); set('msurname', '王');
    document.getElementById('fsurname').scrollIntoView({ block: 'center' });
  });
  await new Promise(r => setTimeout(r, 700));
  await page.screenshot({ path: 'work/p147_form.png' });
  for (let k = 0; k < 4; k++) {
    await page.click('#go').catch(() => {});
    await new Promise(r => setTimeout(r, 25000));
    const n = await page.evaluate(() => document.querySelectorAll('#result tr.row').length);
    console.log('try', k, 'rows', n, 'err', (await page.evaluate(() => (document.getElementById('bazi') || {}).innerText || '')).slice(0, 60));
    if (n > 0) break;
  }
  const rows = await page.evaluate(() => document.querySelectorAll('#result tr.row').length);
  if (!rows) { console.log('FAIL'); await b.close(); return; }
  const bx = await page.evaluate(() => { const r = document.getElementById('result').getBoundingClientRect(); return { y: r.y + scrollY }; });
  await page.screenshot({ path: 'work/p147_result.png', clip: { x: 20, y: Math.max(0, bx.y - 70), width: 1000, height: 1020 } });
  console.log('BANDNOTE', (await page.evaluate(() => document.getElementById('bandnote').innerText)).replace(/\s+/g, ' ').slice(0, 100));
  const share = await page.evaluate(() => { document.getElementById('expShare').click(); return new Promise(r => setTimeout(() => r((document.getElementById('shareUrl') || {}).value || ''), 1500)); });
  console.log('SHARE_LEN', share.length);
  const p2 = await b.newPage();
  await p2.setViewport({ width: 960, height: 1200 });
  await p2.goto(share, { waitUntil: 'networkidle2', timeout: 90000 });
  await new Promise(r => setTimeout(r, 3000));
  const okd = await p2.evaluate(() => { const d = [...document.querySelectorAll('details')].find(x => /拆分三轴/.test(x.textContent)); if (!d) return false; d.open = true; return true; });
  console.log('DETAILS', okd);
  await new Promise(r => setTimeout(r, 700));
  const bb = await p2.evaluate(() => { const d = [...document.querySelectorAll('details')].find(x => /拆分三轴/.test(x.textContent)); const r = d.getBoundingClientRect(); return { y: r.y + scrollY, h: r.height }; });
  await p2.screenshot({ path: 'work/p147_split.png', clip: { x: 10, y: Math.max(0, bb.y - 14), width: 930, height: Math.min(820, bb.h + 40) } });
  console.log('OK share', share.slice(0, 90));
  await b.close();
})();
