const puppeteer = require('/home/user/pptools/node_modules/puppeteer-core');
(async () => {
  const b = await puppeteer.launch({ executablePath: '/usr/local/bin/chromium', headless: 'new', protocolTimeout: 300000,
    args: ['--no-sandbox', '--disable-dev-shm-usage'] });
  const p = await b.newPage(); await p.setViewport({ width: 1360, height: 1000 });
  p.on('pageerror', e => console.log('  [pageerror]', e.message.slice(0, 160)));
  await p.goto('http://127.0.0.1:8899/index.html', { waitUntil: 'domcontentloaded' });
  await p.evaluate(() => { document.getElementById('surname').value='林';
    document.getElementById('date').value='2026-12-18'; document.getElementById('time').value='08:30'; document.getElementById('sex').value='male'; });
  await p.click('#go');
  await p.waitForFunction('window.KERNEL && window.KERNEL.ready===true', { timeout: 120000 });
  await p.evaluate(() => document.getElementById('go').click());
  await p.waitForFunction('document.querySelectorAll("#result tr.row").length>0', { timeout: 120000 });
  const bi = await p.evaluate(() => { const c = window.__CURRENT_DEBUG; return null; });
  console.log('行数', await p.evaluate(() => document.querySelectorAll('#result tr.row').length));
  console.log('带子提示：', await p.evaluate(() => (document.getElementById('bandnote')||{}).innerText || '(无)'));
  console.log('名单', await p.evaluate(() => Array.from(document.querySelectorAll('#result tr.row td[data-l="姓名"]')).map(x=>x.innerText.trim()).join(' ')));
  await b.close();
})().catch(e => { console.error('ERR', e.message); process.exit(1); });
