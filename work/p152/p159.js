const puppeteer = require('/home/user/pptools/node_modules/puppeteer-core');
(async () => {
  const b = await puppeteer.launch({ executablePath: '/usr/local/bin/chromium', headless: 'new',
    args: ['--no-sandbox', '--disable-dev-shm-usage'], protocolTimeout: 600000 });
  const p = await b.newPage();
  await p.setViewport({ width: 1420, height: 1000, deviceScaleFactor: 1.5 });
  const errs = []; p.on('pageerror', e => errs.push(String(e)));
  await p.goto('http://127.0.0.1:8899/index.html', { waitUntil: 'domcontentloaded' });
  await p.evaluate(() => {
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
  const bar = () => p.evaluate(() => [...document.querySelectorAll('#sumBar > *')].map(x => x.innerText.replace(/\s+/g, ' ')));
  console.log('① 摘要条', JSON.stringify(await bar()));
  console.log('   on列', await p.evaluate(() => [...document.querySelectorAll('#mainTbl th.sortable.on')].map(t => t.innerText.trim()).join(',')));
  // 点地格 chip
  await p.evaluate(() => [...document.querySelectorAll('#sumBar [data-sort-go]')].find(x => x.dataset.sortGo === 'di').click());
  await new Promise(r => setTimeout(r, 400));
  console.log('② 点地格chip后 on列', await p.evaluate(() => [...document.querySelectorAll('#mainTbl th.sortable.on')].map(t => t.innerText.trim()).join(',')),
    '｜首行', await p.evaluate(() => document.querySelector('#mainTb tr.row').children[2].innerText.split('\n')[0]));
  // 点梅花 chip
  await p.evaluate(() => [...document.querySelectorAll('#sumBar [data-sort-go]')].find(x => x.dataset.sortGo === 'pl').click());
  await new Promise(r => setTimeout(r, 400));
  console.log('③ 点梅花chip后 on列', await p.evaluate(() => [...document.querySelectorAll('#mainTbl th.sortable.on')].map(t => t.innerText.trim()).join(',')),
    '｜首行', await p.evaluate(() => document.querySelector('#mainTb tr.row').children[2].innerText.split('\n')[0]));
  await p.evaluate(() => { const t = document.getElementById('mainTbl'); window.scrollTo(0, t.getBoundingClientRect().top + window.scrollY - 250); });
  await new Promise(r => setTimeout(r, 300));
  await p.screenshot({ path: 'work/p159_sum.png' });
  console.log('错误', errs.length ? errs.slice(0, 2) : '无');
  await b.close();
})();
