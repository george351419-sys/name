const puppeteer = require('/home/user/pptools/node_modules/puppeteer-core');
(async () => {
  const b = await puppeteer.launch({ executablePath: '/usr/local/bin/chromium', headless: 'new',
    protocolTimeout: 400000, args: ['--no-sandbox', '--disable-dev-shm-usage'] });
  const p = await b.newPage();
  p.on('console', m => { const t = m.text(); if (/内核|镜像|发送|取不到|kernel/i.test(t)) console.log('  [console]', t.slice(0,120)); });
  const t0 = Date.now();
  await p.goto('http://127.0.0.1:8899/index.html?src=cdn1', { waitUntil: 'domcontentloaded', timeout: 60000 });
  await p.evaluate(() => document.getElementById('go').click());   // 懒加载：点一次才拉内核
  await p.waitForFunction('window.KERNEL && window.KERNEL.ready===true', { timeout: 240000 });
  console.log('镜像源内核就绪', Math.round((Date.now() - t0) / 1000) + 's', '| src=', await p.evaluate(() => window.KERNEL.src || ''));
  await p.evaluate(() => document.getElementById('go').click());
  await p.waitForFunction('document.querySelectorAll("#result tbody tr").length>0', { timeout: 120000 });
  console.log('生成完成', Math.round((Date.now() - t0) / 1000) + 's 行数', await p.evaluate(() => document.querySelectorAll('#result tbody tr').length));
  console.log('计算结果', await p.evaluate(() => (document.querySelector('#bazi')||{}).innerText ? document.querySelector('#bazi').innerText.replace(/\n+/g,' | ').slice(0,200) : '(无盘)'));
  await b.close();
})().catch(e => { console.error('ERR', e.message); process.exit(1); });
