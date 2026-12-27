const puppeteer = require('/home/user/pptools/node_modules/puppeteer-core');
(async () => {
  const b = await puppeteer.launch({ executablePath: '/usr/local/bin/chromium', headless: 'new',
    args: ['--no-sandbox', '--disable-dev-shm-usage'], protocolTimeout: 600000 });
  const p = await b.newPage();
  await p.setViewport({ width: 1420, height: 1000, deviceScaleFactor: 1.5 });
  const errs = []; p.on('pageerror', e => errs.push(String(e)));
  await p.goto('http://127.0.0.1:8899/index.html', { waitUntil: 'domcontentloaded' });
  await p.evaluate(() => {
    localStorage.removeItem('name_more_open');
    document.getElementById('surname').value = '李';
    document.getElementById('fsurname').value = '陈';
    document.getElementById('msurname').value = '王';
    document.getElementById('date').value = '2026-12-21';
    document.getElementById('time').value = '10:00';
    document.getElementById('sex').value = '女';
    document.querySelectorAll('input,select').forEach(e => e.dispatchEvent(new Event('input', { bubbles: true })));
  });
  await p.click('#go');
  await p.waitForFunction('window.KERNEL && window.KERNEL.ready===true', { timeout: 300000 });
  await p.evaluate(() => document.getElementById('go').click());
  await p.waitForFunction('document.querySelectorAll("#mainTb tr.row").length>0', { timeout: 120000 });
  const st = () => p.evaluate(() => {
    const md = document.getElementById('moreDetail');
    return { exists: !!md, open: md ? md.open : null,
      shuffle: !!document.getElementById('btnShuffle'),
      summary: md ? md.querySelector('summary').innerText.replace(/\s+/g, ' ').slice(0, 90) : '',
      visibleH: md ? Math.round(md.getBoundingClientRect().height) : 0 };
  });
  console.log('① 初次', JSON.stringify(await st()));
  await p.evaluate(() => { const t = document.getElementById('mainTbl'); window.scrollTo(0, t.getBoundingClientRect().top + window.scrollY - 420); });
  await new Promise(r => setTimeout(r, 300));
  await p.screenshot({ path: 'work/p158_folded.png' });
  // 点开
  await p.evaluate(() => document.querySelector('#moreDetail summary').click());
  await new Promise(r => setTimeout(r, 300));
  console.log('② 点开后', JSON.stringify(await st()));
  await p.evaluate(() => { const t = document.getElementById('mainTbl'); window.scrollTo(0, t.getBoundingClientRect().top + window.scrollY - 420); });
  await new Promise(r => setTimeout(r, 300));
  await p.screenshot({ path: 'work/p158_open.png' });
  // 记忆：重生成后应保持打开
  await p.evaluate(() => document.getElementById('go').click());
  await p.waitForFunction('document.querySelectorAll("#mainTb tr.row").length>0', { timeout: 120000 });
  console.log('③ 再生成后（应保持开）', JSON.stringify(await st()));
  console.log('错误', errs.length ? errs.slice(0, 2) : '无');
  await b.close();
})();
