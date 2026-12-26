const puppeteer = require('/home/user/pptools/node_modules/puppeteer-core');
(async () => {
  const b = await puppeteer.launch({ executablePath: '/usr/local/bin/chromium', args: ['--no-sandbox'] });
  const p = await b.newPage();
  await p.setViewport({ width: 1200, height: 940, deviceScaleFactor: 1 });
  p.on('pageerror', e => console.log('ERR', e.message.slice(0, 120)));
  await p.goto('http://127.0.0.1:8899/index.html', { waitUntil: 'domcontentloaded', timeout: 60000 });
  for (let i = 0; i < 60; i++) { const g = await p.evaluate(() => { const x = document.getElementById('go'); return !!(x && !x.disabled); }); if (g) break; await new Promise(r => setTimeout(r, 3000)); }
  await new Promise(r => setTimeout(r, 800));
  // 1) 收起状态（基础四项 + 高级条）
  await p.screenshot({ path: 'work/p148_collapsed.png' });
  console.log('SUM1', await p.evaluate(() => document.getElementById('advsum').textContent));
  // 2) 展开高级
  await p.evaluate(() => { document.getElementById('advbox').open = true; });
  await new Promise(r => setTimeout(r, 400));
  await p.screenshot({ path: 'work/p148_expanded.png' });
  // 3) 填盘生成
  await p.evaluate(() => {
    const set = (id, v) => { const el = document.getElementById(id); if (el) { el.value = v; el.dispatchEvent(new Event('input')); el.dispatchEvent(new Event('change')); } };
    set('surname', '林'); set('date', '2026-12-18'); set('time', '08:30'); set('sex', 'male');
    set('fsurname', '陈'); set('msurname', '王');
    document.getElementById('advbox').open = false;
  });
  await new Promise(r => setTimeout(r, 500));
  console.log('SUM2', await p.evaluate(() => document.getElementById('advsum').textContent));
  await p.click('#go');
  for (let i = 0; i < 40; i++) { const n = await p.evaluate(() => document.querySelectorAll('#result tr.row').length); if (n > 0) break; await new Promise(r => setTimeout(r, 3000)); }
  await new Promise(r => setTimeout(r, 1200));
  const box = await p.evaluate(() => { const r = document.getElementById('result').getBoundingClientRect(); return { y: r.y + scrollY }; });
  await p.screenshot({ path: 'work/p148_result.png', clip: { x: 0, y: Math.max(0, box.y - 16), width: 1200, height: 760 } });
  // 4) 预览：改 band → 看 bandnote 是否变
  const before = await p.evaluate(() => document.getElementById('bandnote').textContent.slice(0, 60));
  await p.evaluate(() => { const el = document.getElementById('band'); el.value = 'prefer'; el.dispatchEvent(new Event('change')); });
  await new Promise(r => setTimeout(r, 900));
  const after = await p.evaluate(() => document.getElementById('bandnote').textContent.slice(0, 80));
  console.log('PREVIEW_BEFORE', before);
  console.log('PREVIEW_AFTER ', after);
  await b.close();
})();
