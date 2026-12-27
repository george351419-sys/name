const puppeteer = require('/home/user/pptools/node_modules/puppeteer-core');
(async () => {
  const b = await puppeteer.launch({ executablePath: '/usr/local/bin/chromium', headless: 'new', protocolTimeout: 400000,
    args: ['--no-sandbox', '--disable-dev-shm-usage'] });
  const p = await b.newPage(); await p.setViewport({ width: 1400, height: 1100 });
  p.on('pageerror', e => console.log('  [pageerror]', e.message.slice(0, 200)));
  await p.goto('http://127.0.0.1:8899/index.html', { waitUntil: 'domcontentloaded' });
  /* P156 ①：父母姓必填——先不填，看拦不拦 */
  await p.evaluate(() => { document.getElementById('surname').value = '李';
    document.getElementById('date').value = '2026-12-21'; document.getElementById('time').value = '10:00'; });
  await p.click('#go');
  await p.waitForFunction('window.KERNEL && window.KERNEL.ready===true', { timeout: 120000 }).catch(() => {});
  await p.evaluate(() => document.getElementById('go').click());
  await new Promise(r => setTimeout(r, 1200));
  console.log('① 缺父母姓 →', await p.evaluate(() => ({
    rows: document.querySelectorAll('#result tr.row').length,
    msg: (document.getElementById('fsreq') || {}).innerText || '',
    red: document.getElementById('fsurname').style.borderColor })));
  /* 填上再生成 */
  await p.evaluate(() => { document.getElementById('fsurname').value = '陈'; document.getElementById('msurname').value = '王'; });
  await p.evaluate(() => document.getElementById('go').click());
  await p.waitForFunction('document.querySelectorAll("#result tr.row").length>0', { timeout: 180000 });
  console.log('② 表头', await p.evaluate(() => Array.from(document.querySelectorAll('#result table thead th')).map(x => x.innerText.trim()).join(' | ')));
  const row = await p.evaluate(() => Array.from(document.querySelectorAll('#result tr.row'))[0].innerText.replace(/\t/g, ' · '));
  console.log('③ 第一行', row);
  for (const ax of ['x', 'di', 'pl', 'pa']) {
    await p.evaluate(a => { const c = document.querySelector('#result tr.row td[data-axis="' + a + '"]'); c.click(); }, ax);
    await new Promise(r => setTimeout(r, 250));
    const t = await p.evaluate(() => document.getElementById('detail').innerText.replace(/\n{2,}/g, '\n'));
    console.log('── 点开 ' + ax + ' ──\n' + t.slice(0, 700));
  }
  await p.screenshot({ path: 'work/p156_table.png', fullPage: false });
  await b.close();
})().catch(e => { console.error('ERR', e.message); process.exit(1); });
