const puppeteer = require('/home/user/pptools/node_modules/puppeteer-core');
(async () => {
  const b = await puppeteer.launch({ executablePath: '/usr/local/bin/chromium', headless: 'new', protocolTimeout: 600000,
    args: ['--no-sandbox', '--disable-dev-shm-usage'] });
  const p = await b.newPage(); await p.setViewport({ width: 1360, height: 1000 });
  const t0 = Date.now();
  await p.goto('https://george351419-sys.github.io/name/?v=' + Date.now(), { waitUntil: 'domcontentloaded', timeout: 120000 });
  console.log('DOM', ((Date.now()-t0)/1000).toFixed(1)+'s');
  await p.evaluate(() => { document.getElementById('surname').value='林';
    document.getElementById('date').value='1990-05-12'; document.getElementById('time').value='10:50'; });
  await p.click('#go');
  await p.waitForFunction('window.KERNEL && window.KERNEL.ready===true', { timeout: 600000 });
  console.log('内核', ((Date.now()-t0)/1000).toFixed(1)+'s');
  await p.evaluate(() => document.getElementById('go').click());
  await p.waitForFunction('document.querySelectorAll("#result tr.row").length>0', { timeout: 600000 });
  console.log('生成', ((Date.now()-t0)/1000).toFixed(1)+'s 行数',
    await p.evaluate(() => document.querySelectorAll('#result tr.row').length));
  const pick = await p.evaluate(() => {
    const rows = Array.from(document.querySelectorAll('#result tr.row'));
    const info = rows.map((tr,i) => ({ i, ren: parseInt((tr.querySelector('td[data-l="笔画"]').innerText.trim().match(/\d+/)||['0'])[0],10),
      name: tr.querySelector('td[data-l="姓名"]').innerText.trim() }));
    const a = info[0], b2 = info.find(x => x.ren && x.ren !== a.ren) || info[1];
    const ks = document.querySelectorAll('input.ckn'); ks[a.i].click(); ks[b2.i].click();
    return [a.name, a.ren, b2.name, b2.ren];
  });
  console.log('勾选', pick.join(' | '));
  await new Promise(r => setTimeout(r, 500));
  await p.screenshot({ path: 'work/p155_live.png', fullPage: false });
  await p.evaluate(() => { const el = document.getElementById('cmpBox');
    if (el) el.scrollIntoView({ block: 'center' }); });
  await new Promise(r => setTimeout(r, 400));
  await p.screenshot({ path: 'work/p155_live_cmp.png' });
  const [t] = await Promise.all([ new Promise(res => b.once('targetcreated', res)),
    p.evaluate(() => document.getElementById('cmpCardBtn').click()) ]);
  const card = await t.page(); await new Promise(r => setTimeout(r, 900));
  await card.setViewport({ width: 640, height: 1000 });
  const txt = await card.evaluate(() => document.body.innerText.replace(/\n{2,}/g,'\n'));
  console.log('=== 线上对比卡 ===\n' + txt.slice(0, 800));
  await card.screenshot({ path: 'work/p155_card_live.png', fullPage: true });
  await b.close();
})().catch(e => { console.error('ERR', e.message); process.exit(1); });
