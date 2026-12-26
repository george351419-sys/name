const puppeteer = require('/home/user/pptools/node_modules/puppeteer-core');
(async () => {
  const b = await puppeteer.launch({ executablePath: '/usr/local/bin/chromium', headless: 'new', protocolTimeout: 300000,
    args: ['--no-sandbox', '--disable-dev-shm-usage'] });
  const p = await b.newPage();
  await p.setViewport({ width: 1360, height: 1000 });
  p.on('pageerror', e => console.log('  [pageerror]', e.message.slice(0, 160)));
  await p.goto('http://127.0.0.1:8899/index.html', { waitUntil: 'domcontentloaded' });
  await p.evaluate(() => { document.getElementById('surname').value = '林';
    document.getElementById('date').value = '1990-05-12'; document.getElementById('time').value = '10:50'; });
  await p.click('#go');
  await p.waitForFunction('window.KERNEL && window.KERNEL.ready===true', { timeout: 120000 });
  await p.evaluate(() => document.getElementById('go').click());
  await p.waitForFunction('document.querySelectorAll("#result tr.row").length>0', { timeout: 120000 });
  const firstName = await p.evaluate(() => document.querySelector('#result tr.row td[data-l="姓名"]').innerText.trim());
  console.log('第一批头名', firstName, '| 行数', await p.evaluate(() => document.querySelectorAll('#result tr.row').length));
  console.log('勾选框', await p.evaluate(() => document.querySelectorAll('input.ckn').length));
  // 勾两个
  await p.evaluate(() => { const k = document.querySelectorAll('input.ckn'); k[0].click(); k[1].click(); });
  const cmp = await p.evaluate(() => { const b = document.getElementById('cmpBox'); return b ? b.innerText.replace(/\n+/g, ' | ').slice(0, 420) : '(无)'; });
  console.log('对比表：', cmp);
  // 换一批
  await p.click('#btnShuffle');
  await p.waitForFunction(`document.querySelector('#result tr.row td[data-l="姓名"]').innerText.trim() !== ${JSON.stringify(firstName)}`, { timeout: 120000 });
  console.log('换一批后头名', await p.evaluate(() => document.querySelector('#result tr.row td[data-l="姓名"]').innerText.trim()));
  console.log('历史块是否展开：', await p.evaluate(() => { const d = document.querySelector('#result details.cal'); return d ? d.open : 'n/a'; }));
  const t = await p.$('#result'); await t.screenshot({ path: 'work/p154_result.png' });
  await p.evaluate(() => { const d = document.querySelector('#result details.cal'); if (d) d.open = true; });
  const h = await p.$('#result details.cal'); await h.screenshot({ path: 'work/p154_hist.png' });
  await b.close();
})().catch(e => { console.error('ERR', e.message); process.exit(1); });
