const puppeteer = require('/home/user/pptools/node_modules/puppeteer-core');
const LIVE = process.argv[2] === 'live';
(async () => {
  const b = await puppeteer.launch({ executablePath: '/usr/local/bin/chromium', headless: 'new',
    args: ['--no-sandbox', '--disable-dev-shm-usage'], protocolTimeout: 1900000, userDataDir: '/tmp/pp157' });
  const p = await b.newPage();
  await p.setViewport({ width: 1420, height: 1180, deviceScaleFactor: 1.5 });
  const url = LIVE ? 'https://george351419-sys.github.io/name/' : 'http://127.0.0.1:8899/index.html';
  await p.goto(url, { waitUntil: 'domcontentloaded', timeout: 120000 });
  await p.waitForFunction('document.getElementById("surname")', { timeout: 60000 });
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
  await p.waitForFunction('window.KERNEL && window.KERNEL.ready===true', { timeout: 1800000, polling: 1500 });
  await p.evaluate(() => document.getElementById('go').click());
  await p.waitForFunction('document.querySelectorAll("#mainTb tr.row").length>0', { timeout: 600000, polling: 800 });
  await new Promise(r => setTimeout(r, 1200));
  const shot = async (name) => {
    await p.evaluate(() => {
      const t = document.getElementById('mainTbl');
      window.scrollTo(0, t.getBoundingClientRect().top + window.scrollY - 90);
    });
    await new Promise(r => setTimeout(r, 400));
    await p.screenshot({ path: name });
  };
  // 默认（总分）
  await shot('work/p157_total.png');
  // 点地格
  await p.evaluate(() => { [...document.querySelectorAll('#mainTbl th[data-sort]')].find(t => t.dataset.sort === 'di').click(); });
  await new Promise(r => setTimeout(r, 400));
  await shot('work/p157_di.png');
  // 点梅花
  await p.evaluate(() => { [...document.querySelectorAll('#mainTbl th[data-sort]')].find(t => t.dataset.sort === 'pl').click(); });
  await new Promise(r => setTimeout(r, 400));
  await shot('work/p157_pl.png');
  console.log('verpill', await p.evaluate(() => (document.getElementById('verno') || {}).textContent));
  console.log('line', (await p.evaluate(() => document.getElementById('sortLine').innerText)).split('\n')[0]);
  await b.close();
})();
