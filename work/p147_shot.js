const puppeteer = require('/home/user/pptools/node_modules/puppeteer-core');
(async () => {
  const b = await puppeteer.launch({ executablePath: '/usr/local/bin/chromium', args: ['--no-sandbox', '--disable-dev-shm-usage'] });
  const page = await b.newPage();
  await page.setViewport({ width: 1400, height: 980, deviceScaleFactor: 1 });
  page.on('pageerror', e => console.log('PAGEERR', e.message));
  await page.goto('http://127.0.0.1:8899/index.html', { waitUntil: 'networkidle2', timeout: 120000 });
  // 等内核
  for (let i = 0; i < 40; i++) {
    const ready = await page.evaluate(() => !!(window.KERNEL && window.KERNEL.ready) || (document.getElementById('bootmsg') || {}).style == null);
    const txt = await page.evaluate(() => (document.getElementById('bootmsg') || {}).textContent || '');
    if (/就绪|好了|可用了|ready/i.test(txt) || await page.evaluate(() => document.getElementById('go') && !document.getElementById('go').disabled)) break;
    await new Promise(r => setTimeout(r, 3000));
  }
  await page.evaluate(() => {
    const set = (id, v) => { const el = document.getElementById(id); if (el) { el.value = v; el.dispatchEvent(new Event('input')); el.dispatchEvent(new Event('change')); } };
    set('surname', '林'); set('date', '2026-12-18'); set('time', '08:30'); set('sex', 'male');
    set('fsurname', '陈'); set('msurname', '王');
    const band = document.getElementById('band'); if (band) { band.value = 'off'; band.dispatchEvent(new Event('change')); }
  });
  const formCard = await page.$('#form-card') || await page.$('form') || await page.$('.card');
  await page.screenshot({ path: 'work/p147_form.png', fullPage: false });
  await page.click('#go');
  for (let i = 0; i < 40; i++) {
    const n = await page.evaluate(() => document.querySelectorAll('#result tr.row').length);
    if (n > 0) break;
    await new Promise(r => setTimeout(r, 3000));
  }
  await new Promise(r => setTimeout(r, 1500));
  const res = await page.$('#result');
  const box = await page.evaluate(() => { const r = document.getElementById('result').getBoundingClientRect(); return { x: r.x + scrollX, y: r.y + scrollY, w: r.width, h: Math.min(r.height, 1150) }; });
  await page.screenshot({ path: 'work/p147_result.png', clip: { x: Math.max(0, box.x - 10), y: Math.max(0, box.y - 10), width: 1000, height: 1000 } });
  // 报告页
  const share = await page.evaluate(() => {
    const el = document.getElementById('expShare'); if (el) el.click();
    return new Promise(r => setTimeout(() => r((document.getElementById('shareUrl') || {}).value || ''), 1200));
  });
  console.log('SHARE', share ? share.slice(0, 60) : 'NONE');
  if (share) {
    const p2 = await b.newPage();
    await p2.setViewport({ width: 900, height: 1000, deviceScaleFactor: 1 });
    await p2.goto(share, { waitUntil: 'networkidle2', timeout: 60000 });
    await new Promise(r => setTimeout(r, 2500));
    const opened = await p2.evaluate(() => { const d = [...document.querySelectorAll('details')].find(x => /拆分三轴/.test(x.textContent)); if (d) { d.open = true; return true; } return false; });
    console.log('DETAILS', opened);
    await new Promise(r => setTimeout(r, 800));
    const b2 = await p2.evaluate(() => { const d = [...document.querySelectorAll('details')].find(x => /拆分三轴/.test(x.textContent)); if (!d) return null; const r = d.getBoundingClientRect(); return { x: r.x + scrollX, y: r.y + scrollY, w: r.width, h: r.height }; });
    if (b2) await p2.screenshot({ path: 'work/p147_split.png', clip: { x: 0, y: Math.max(0, b2.y - 20), width: Math.min(900, b2.w + 40), height: Math.min(760, b2.h + 60) } });
    // 版本条/带子行
    const txt = await p2.evaluate(() => { const m = String(document.body.innerText).match(/笔画带[\s\S]{0,400}/); return m ? m[0] : ''; });
    console.log('BAND', txt.slice(0, 300));
  }
  await b.close();
})();
