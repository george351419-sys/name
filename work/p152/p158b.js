const puppeteer = require('/home/user/pptools/node_modules/puppeteer-core');
(async () => {
  const b = await puppeteer.launch({ executablePath: '/usr/local/bin/chromium', headless: 'new',
    args: ['--no-sandbox', '--disable-dev-shm-usage'], protocolTimeout: 600000 });
  for (const [tag, w, h, dsf] of [['mobile', 390, 900, 2], ['desk', 1420, 1000, 1.5]]) {
    const p = await b.newPage();
    await p.setViewport({ width: w, height: h, deviceScaleFactor: dsf });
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
    await p.evaluate(() => { const sb = document.getElementById('sumBar') || document.getElementById('moreDetail'); window.scrollTo(0, sb.getBoundingClientRect().top + window.scrollY - 70); });
    await new Promise(r => setTimeout(r, 400));
    await p.screenshot({ path: 'work/p158_' + tag + '.png' });
    console.log(tag, await p.evaluate(() => document.querySelector('#moreDetail summary').innerText.replace(/\s+/g, ' ')));
    await p.close();
  }
  await b.close();
})();
