const puppeteer = require('/home/user/pptools/node_modules/puppeteer-core');
(async () => {
  const b = await puppeteer.launch({ executablePath: '/usr/local/bin/chromium', headless: 'new',
    args: ['--no-sandbox', '--disable-dev-shm-usage'] });
  const p = await b.newPage();
  await p.setViewport({ width: 1440, height: 1100, deviceScaleFactor: 1.4 });
  const errs = [];
  p.on('pageerror', e => errs.push(String(e)));
  p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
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
  await p.waitForFunction('window.KERNEL && window.KERNEL.ready===true', { timeout: 180000 });
  await p.evaluate(() => document.getElementById('go').click());
  await p.waitForFunction('document.querySelectorAll("#mainTb tr.row").length>0', { timeout: 180000 });
  const snap = () => p.evaluate(() => ({
    order: [...document.querySelectorAll('#mainTb tr.row')].map(r => r.children[2].innerText.split('\n')[0].replace(/^\d+\./, '')),
    nums: [...document.querySelectorAll('#mainTb tr.row')].map(r => r.children[1].innerText.replace(/\n/g, ' ')),
    line: document.getElementById('sortLine').innerText.replace(/\n/g, ' ⏎ '),
    on: [...document.querySelectorAll('#mainTbl th.sortable.on')].map(t => t.innerText.trim())
  }));
  console.log('① 默认', JSON.stringify(await snap(), null, 0).slice(0, 700));
  // 点「地格」表头
  await p.evaluate(() => { [...document.querySelectorAll('#mainTbl th[data-sort]')].find(t => t.dataset.sort === 'di').click(); });
  await new Promise(r => setTimeout(r, 300));
  console.log('② 按地格', JSON.stringify(await snap(), null, 0).slice(0, 700));
  await p.screenshot({ path: 'work/p157_di_sort.png' });
  // 点「梅花」
  await p.evaluate(() => { [...document.querySelectorAll('#mainTbl th[data-sort]')].find(t => t.dataset.sort === 'pl').click(); });
  await new Promise(r => setTimeout(r, 300));
  console.log('③ 按梅花', JSON.stringify(await snap(), null, 0).slice(0, 700));
  await p.screenshot({ path: 'work/p157_pl_sort.png' });
  // 回总分
  await p.evaluate(() => { [...document.querySelectorAll('#mainTbl th[data-sort]')].find(t => t.dataset.sort === 'total').click(); });
  await new Promise(r => setTimeout(r, 300));
  console.log('④ 回总分', JSON.stringify(await snap(), null, 0).slice(0, 500));
  // 点行详情仍按原对象
  await p.evaluate(() => document.querySelector('#mainTb tr.row td[data-l="姓名"]').click());
  await new Promise(r => setTimeout(r, 300));
  console.log('⑤ 点首行详情', await p.evaluate(() => (document.getElementById('detail').innerText || '').slice(0, 60).replace(/\n/g, ' ')));
  console.log('错误', errs.length ? errs.slice(0, 3) : '无');
  await b.close();
})();
