const puppeteer = require('/home/user/pptools/node_modules/puppeteer-core');
(async () => {
  const b = await puppeteer.launch({ executablePath: '/usr/local/bin/chromium', headless: 'new', protocolTimeout: 400000,
    args: ['--no-sandbox', '--disable-dev-shm-usage'] });
  const p = await b.newPage(); await p.setViewport({ width: 1440, height: 1000 });
  await p.goto('http://127.0.0.1:8899/index.html', { waitUntil: 'domcontentloaded' });
  await p.evaluate(() => { document.getElementById('surname').value = '李';
    document.getElementById('date').value = '2026-12-21'; document.getElementById('time').value = '10:00';
    document.getElementById('fsurname').value = '陈'; document.getElementById('msurname').value = '王';
    document.getElementById('msurname').dispatchEvent(new Event('input')); });
  await p.click('#go');
  await p.waitForFunction('window.KERNEL && window.KERNEL.ready===true', { timeout: 180000 });
  await p.evaluate(() => document.getElementById('go').click());
  await p.waitForFunction('document.querySelectorAll("#result tr.row").length>0', { timeout: 180000 });
  await p.evaluate(() => document.getElementById('result').scrollIntoView({ block: 'start' }));
  await new Promise(r => setTimeout(r, 500));
  await p.screenshot({ path: 'work/p156_table.png' });
  /* 点「地格」那格 */
  await p.evaluate(() => document.querySelector('#result tr.row td[data-axis="di"]').click());
  await new Promise(r => setTimeout(r, 400));
  await p.evaluate(() => document.getElementById('detail').scrollIntoView({ block: 'center' }));
  await new Promise(r => setTimeout(r, 300));
  await p.screenshot({ path: 'work/p156_di.png' });
  /* 点「梅花」那格 */
  await p.evaluate(() => document.querySelector('#result tr.row td[data-axis="pl"]').click());
  await new Promise(r => setTimeout(r, 400));
  await p.evaluate(() => document.getElementById('detail').scrollIntoView({ block: 'center' }));
  await new Promise(r => setTimeout(r, 300));
  await p.screenshot({ path: 'work/p156_pl.png' });
  await b.close();
})().catch(e => { console.error('ERR', e.message); process.exit(1); });
