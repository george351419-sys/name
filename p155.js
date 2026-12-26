const puppeteer = require('/home/user/pptools/node_modules/puppeteer-core');
(async () => {
  const b = await puppeteer.launch({ executablePath: '/usr/local/bin/chromium', headless: 'new', protocolTimeout: 400000,
    args: ['--no-sandbox', '--disable-dev-shm-usage'] });
  const p = await b.newPage(); await p.setViewport({ width: 1360, height: 1000 });
  p.on('pageerror', e => console.log('  [pageerror]', e.message.slice(0, 160)));
  await p.goto('http://127.0.0.1:8899/index.html', { waitUntil: 'domcontentloaded' });
  await p.evaluate(() => { document.getElementById('surname').value='林';
    document.getElementById('date').value='1990-05-12'; document.getElementById('time').value='10:50'; });
  await p.click('#go');
  await p.waitForFunction('window.KERNEL && window.KERNEL.ready===true', { timeout: 120000 });
  await p.evaluate(() => document.getElementById('go').click());
  await p.waitForFunction('document.querySelectorAll("#result tr.row").length>0', { timeout: 120000 });
  // 找出两个「总笔画」不同的名字：用 shapeNE 人格值区分
  const idx = await p.evaluate(() => {
    const rows = Array.from(document.querySelectorAll('#result tr.row'));
    return rows.map((tr, i) => ({ i, name: tr.querySelector('td[data-l="姓名"]').innerText.trim() }));
  });
  console.log('候选', idx.map(x => x.name).join(' '));
  const pick = await p.evaluate(() => {
    /* 挑「总笔画（人格）不同」的两个，才能真正看出差别 */
    const rows = Array.from(document.querySelectorAll('#result tr.row'));
    const info = rows.map((tr, i) => {
      const t = tr.querySelector('td[data-l="笔画"]').innerText.trim();
      return { i, ren: parseInt((t.match(/\d+/) || ['0'])[0], 10), name: tr.querySelector('td[data-l="姓名"]').innerText.trim() };
    });
    const a = info[0]; const b2 = info.find(x => x.ren && x.ren !== a.ren) || info[1];
    const ks = document.querySelectorAll('input.ckn'); ks[a.i].click(); ks[b2.i].click();
    return [a, b2];
  });
  console.log('挑的是', JSON.stringify(pick));
  await p.evaluate(() => document.getElementById('cmpBox').scrollIntoView({ block: 'center' }));
  await new Promise(r => setTimeout(r, 500));
  await p.screenshot({ path: 'work/p155_cmp.png' });
  const [target] = await Promise.all([
    new Promise(res => b.once('targetcreated', res)),
    p.evaluate(() => document.getElementById('cmpCardBtn').click()),
  ]);
  const card = await target.page();
  await new Promise(r => setTimeout(r, 800));
  await card.setViewport({ width: 640, height: 1000 });
  await new Promise(r => setTimeout(r, 600));
  const txt = await card.evaluate(() => document.body.innerText.replace(/\n{2,}/g, '\n'));
  console.log('=== 对比卡正文 ===');
  console.log(txt.slice(0, 900));
  await card.screenshot({ path: 'work/p155_card.png', fullPage: true });
  await b.close();
})().catch(e => { console.error('ERR', e.message); process.exit(1); });
