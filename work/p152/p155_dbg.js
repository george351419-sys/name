const puppeteer = require('/home/user/pptools/node_modules/puppeteer-core');
(async () => {
  const b = await puppeteer.launch({ executablePath: '/usr/local/bin/chromium', headless: 'new', protocolTimeout: 600000,
    args: ['--no-sandbox','--disable-dev-shm-usage'] });
  const p = await b.newPage(); await p.setViewport({ width: 1360, height: 1000 });
  p.on('console', m => { const t = m.text(); if (/内核|kernel|pyodide|镜像|源/.test(t)) console.log('[c]', t.slice(0,150)); });
  p.on('requestfailed', r => { const u = r.url(); if (/pyodide|\.zip|\.whl|\.wasm/.test(u)) console.log('[x]', u.slice(0,110), r.failure() && r.failure().errorText); });
  p.on('response', r => { const u = r.url(); if (/pyodide|\.zip|\.whl|\.wasm/.test(u)) console.log('[r]', r.status(), u.slice(0,110)); });
  await p.goto('https://george351419-sys.github.io/name/?src=cdn1&v=' + Date.now(), { waitUntil: 'domcontentloaded', timeout: 120000 });
  await p.evaluate(() => { document.getElementById('surname').value='林';
    document.getElementById('date').value='1990-05-12'; document.getElementById('time').value='10:50'; });
  await p.click('#go');
  for (let i = 0; i < 12; i++) {
    await new Promise(r => setTimeout(r, 15000));
    const st = await p.evaluate(() => ({ msg: (document.getElementById('bootmsg')||{}).innerText || '',
      rows: document.querySelectorAll('#result tr.row').length,
      ready: !!(window.KERNEL && window.KERNEL.ready) }));
    console.log(i*15+15+'s', JSON.stringify(st).slice(0,200));
    if (st.rows > 0) break;
  }
  await b.close();
})().catch(e => { console.error('ERR', e.message); process.exit(1); });
