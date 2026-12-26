// P152：本地截图（速览卡 + 生成结果）
const puppeteer = require('/home/user/pptools/node_modules/puppeteer-core');
(async () => {
  const b = await puppeteer.launch({ executablePath: '/usr/local/bin/chromium', headless: 'new',
    args: ['--no-sandbox', '--disable-dev-shm-usage'] });
  const p = await b.newPage();
  await p.setViewport({ width: 1400, height: 1000, deviceScaleFactor: 1 });
  await p.goto('http://127.0.0.1:8899/index.html', { waitUntil: 'load', timeout: 60000 });
  await new Promise(r => setTimeout(r, 4000));
  const info = await p.evaluate(() => {
    const h = document.getElementById('bazi');
    return { shown: h.style.display, txt: h.innerText.replace(/\s+/g, ' ').slice(0, 220) };
  });
  console.log('速览卡：', JSON.stringify(info));
  const el = await p.$('#bazi');
  if (el) await el.screenshot({ path: 'work/p152_quick_card.png' });
  await p.screenshot({ path: 'work/p152_home.png' });
  await b.close();
})().catch(e => { console.error('ERR', e.message); process.exit(1); });
