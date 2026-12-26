const puppeteer = require('/home/user/pptools/node_modules/puppeteer-core');
(async () => {
  const b = await puppeteer.launch({ executablePath: '/usr/local/bin/chromium', headless: 'new',
    protocolTimeout: 400000, args: ['--no-sandbox', '--disable-dev-shm-usage'] });
  const p = await b.newPage();
  p.on('console', m => console.log('  [c]', m.text().slice(0, 160)));
  p.on('pageerror', e => console.log('  [pageerror]', e.message.slice(0, 200)));
  p.on('requestfailed', r => console.log('  [fail]', r.url().slice(0, 100), r.failure() && r.failure().errorText));
  p.on('response', r => { const u = r.url(); if (/pyodide|wasm|stdlib|\.whl/.test(u)) console.log('  [res]', r.status(), u.replace(/^https:\/\//, '').slice(0, 90)); });
  await p.goto('http://127.0.0.1:8899/index.html?src=cdn1', { waitUntil: 'domcontentloaded', timeout: 60000 });
  await new Promise(r => setTimeout(r, 45000));
  console.log('bootmsg:', await p.evaluate(() => (document.getElementById('bootmsg') || {}).innerText || '(空)'));
  console.log('ready:', await p.evaluate(() => window.KERNEL && window.KERNEL.ready));
  await b.close();
})().catch(e => { console.error('ERR', e.message); process.exit(1); });
