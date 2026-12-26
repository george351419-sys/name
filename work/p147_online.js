const puppeteer = require('/home/user/pptools/node_modules/puppeteer-core');
const URL = 'https://george351419-sys.github.io/name/';
(async () => {
  const b = await puppeteer.launch({ executablePath: '/usr/local/bin/chromium', args: ['--no-sandbox', '--disable-dev-shm-usage'] });
  const page = await b.newPage();
  await page.setViewport({ width: 1400, height: 1100, deviceScaleFactor: 1 });
  page.on('requestfailed', r => { const u = r.url(); if (/pyodide|wasm|py_src/.test(u)) console.log('FAIL', u.slice(-40)); });
  await page.goto(URL, { waitUntil: 'domcontentloaded', timeout: 120000 });
  let ready = false;
  for (let i = 0; i < 60; i++) {
    ready = await page.evaluate(() => { const g = document.getElementById('go'); return !!(g && !g.disabled && document.getElementById('bootmsg') && /就绪|可用|ready/i.test(document.getElementById('bootmsg').textContent)); });
    if (ready) break;
    await new Promise(r => setTimeout(r, 5000));
  }
  console.log('READY', ready);
  await new Promise(r => setTimeout(r, 2000));
  await page.evaluate(() => {
    const set = (id, v) => { const el = document.getElementById(id); if (el) { el.value = v; el.dispatchEvent(new Event('input')); el.dispatchEvent(new Event('change')); } };
    set('surname', '林'); set('date', '2026-12-18'); set('time', '08:30'); set('sex', 'male');
    set('fsurname', '陈'); set('msurname', '王');
  });
  await page.evaluate(() => { const el = document.getElementById('fsurname'); el.scrollIntoView({ block: 'center' }); });
  await new Promise(r => setTimeout(r, 800));
  await page.screenshot({ path: 'work/p147_form.png' });
  console.log('FORM', await page.evaluate(() => { const r = document.getElementById('fsurname').getBoundingClientRect(); return [Math.round(r.x), Math.round(r.y)]; }));
  await page.click('#go');
  for (let i = 0; i < 60; i++) {
    const n = await page.evaluate(() => document.querySelectorAll('#result tr.row').length);
    if (n > 0) { console.log('ROWS', n); break; }
    await new Promise(r => setTimeout(r, 4000));
  }
  await new Promise(r => setTimeout(r, 2000));
  const bx = await page.evaluate(() => { const r = document.getElementById('result').getBoundingClientRect(); const t = document.getElementById('bandnote'); return { y: r.y + scrollY, h: r.height, band: (t ? t.innerText : '').slice(0, 200) }; });
  console.log('BANDNOTE', bx.band.slice(0, 180));
  await page.screenshot({ path: 'work/p147_result.png', clip: { x: 20, y: Math.max(0, bx.y - 60), width: 1000, height: 1050 } });
  const share = await page.evaluate(() => { const el = document.getElementById('expShare'); if (el) el.click(); return new Promise(r => setTimeout(() => r((document.getElementById('shareUrl') || {}).value || ''), 1500)); });
  console.log('SHARE', share);
  if (share) {
    const p2 = await b.newPage();
    await p2.setViewport({ width: 940, height: 1100, deviceScaleFactor: 1 });
    await p2.goto(share, { waitUntil: 'networkidle2', timeout: 90000 });
    await new Promise(r => setTimeout(r, 3000));
    const okd = await p2.evaluate(() => { const d = [...document.querySelectorAll('details')].find(x => /拆分三轴/.test(x.textContent)); if (!d) return false; d.open = true; return true; });
    console.log('DETAILS', okd);
    const band = await p2.evaluate(() => { const m = String(document.body.innerText).match(/笔画带[\s\S]{0,320}/); return m ? m[0] : ''; });
    console.log('BAND', band.slice(0, 300));
    console.log('AV', await p2.evaluate(() => { const m = String(document.body.innerText).match(/v2\.2[0-9]\.[0-9]/); return m ? m[0] : 'none'; }));
    await new Promise(r => setTimeout(r, 800));
    const bb = await p2.evaluate(() => { const d = [...document.querySelectorAll('details')].find(x => /拆分三轴/.test(x.textContent)); if (!d) return null; const r = d.getBoundingClientRect(); return { y: r.y + scrollY, h: r.height, w: r.width }; });
    if (bb) await p2.screenshot({ path: 'work/p147_split.png', clip: { x: 10, y: Math.max(0, bb.y - 16), width: Math.min(920, Math.max(700, bb.w + 30)), height: Math.min(780, bb.h + 50) } });
  }
  await b.close();
})();
