const puppeteer = require('/home/user/pptools/node_modules/puppeteer-core');
(async () => {
  const b = await puppeteer.launch({ executablePath: '/usr/local/bin/chromium', args: ['--no-sandbox', '--disable-dev-shm-usage'] });
  const page = await b.newPage();
  await page.setViewport({ width: 1400, height: 1100 });
  page.on('pageerror', e => console.log('PAGEERR', String(e.message).slice(0, 120)));
  page.on('requestfailed', r => { if (/pyodide|wasm|py_src/.test(r.url())) console.log('REQFAIL', r.url().slice(-48)); });
  await page.goto('https://george351419-sys.github.io/name/', { waitUntil: 'domcontentloaded', timeout: 120000 });
  await new Promise(r => setTimeout(r, 8000));
  console.log('BOOT', await page.evaluate(() => (document.getElementById('bootmsg') || {}).textContent || ''));
  await page.evaluate(() => {
    const set = (id, v) => { const el = document.getElementById(id); if (el) { el.value = v; el.dispatchEvent(new Event('input')); el.dispatchEvent(new Event('change')); } };
    set('surname', '林'); set('date', '2026-12-18'); set('time', '08:30'); set('sex', 'male');
    set('fsurname', '陈'); set('msurname', '王');
  });
  await page.evaluate(() => document.getElementById('fsurname').scrollIntoView({ block: 'center' }));
  await new Promise(r => setTimeout(r, 600));
  await page.screenshot({ path: 'work/p147_form.png' });
  await page.click('#go');
  let rows = 0;
  for (let i = 0; i < 70; i++) {
    rows = await page.evaluate(() => document.querySelectorAll('#result tr.row').length);
    if (rows > 0) break;
    if (i % 6 === 0) console.log('wait', i * 5, 's', await page.evaluate(() => (document.getElementById('bootmsg') || {}).textContent || ''));
    await new Promise(r => setTimeout(r, 5000));
  }
  console.log('ROWS', rows);
  if (!rows) { console.log('ERRTXT', await page.evaluate(() => (document.getElementById('bazi') || {}).innerText || '')); await b.close(); return; }
  await new Promise(r => setTimeout(r, 1500));
  const bx = await page.evaluate(() => { const r = document.getElementById('result').getBoundingClientRect(); return { y: r.y + scrollY }; });
  await page.screenshot({ path: 'work/p147_result.png', clip: { x: 20, y: Math.max(0, bx.y - 70), width: 1000, height: 1020 } });
  console.log('BANDNOTE', (await page.evaluate(() => document.getElementById('bandnote').innerText)).slice(0, 90));
  const share = await page.evaluate(() => { document.getElementById('expShare').click(); return new Promise(r => setTimeout(() => r((document.getElementById('shareUrl') || {}).value || ''), 1500)); });
  console.log('SHARE', share.slice(0, 80), 'len', share.length);
  const p2 = await b.newPage();
  await p2.setViewport({ width: 960, height: 1200 });
  await p2.goto(share, { waitUntil: 'networkidle2', timeout: 90000 });
  await new Promise(r => setTimeout(r, 3000));
  const okd = await p2.evaluate(() => { const d = [...document.querySelectorAll('details')].find(x => /拆分三轴/.test(x.textContent)); if (!d) return false; d.open = true; return true; });
  console.log('DETAILS', okd);
  const band = await p2.evaluate(() => { const m = String(document.body.innerText).match(/笔画带[\s\S]{0,220}/); return m ? m[0] : ''; });
  console.log('BAND', band.replace(/\n/g, ' ').slice(0, 200));
  await new Promise(r => setTimeout(r, 800));
  const bb = await p2.evaluate(() => { const d = [...document.querySelectorAll('details')].find(x => /拆分三轴/.test(x.textContent)); const r = d.getBoundingClientRect(); return { y: r.y + scrollY, h: r.height, w: r.width }; });
  await p2.screenshot({ path: 'work/p147_split.png', clip: { x: 10, y: Math.max(0, bb.y - 14), width: 930, height: Math.min(800, bb.h + 40) } });
  await b.close();
})();
