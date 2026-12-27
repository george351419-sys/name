/**
 * P160：桌面 + 手机的「地格硬筛」两态截图（未筛＝红＋拦掉 ▸／已筛＝绿＋常显说明行）。
 * 用法：node work/p152/p160b.js
 */
const puppeteer = require('/home/user/pptools/node_modules/puppeteer-core');
(async () => {
  const b = await puppeteer.launch({ executablePath: '/usr/local/bin/chromium', headless: 'new',
    args: ['--no-sandbox', '--disable-dev-shm-usage'], protocolTimeout: 600000 });
  for (const [tag, w, h, dsf] of [['mobile', 390, 900, 2], ['desk', 1420, 1000, 1.5]]) {
    const p = await b.newPage();
    await p.setViewport({ width: w, height: h, deviceScaleFactor: dsf });
    /* 每个视口都要从「没勾」开始：上一次循环把 name_dibad 写进 localStorage 了，
       不先清就会拍出两张一模一样的「已筛」图（之前就是这么撞的）。 */
    await p.evaluateOnNewDocument(() => { try { localStorage.removeItem('name_dibad'); localStorage.removeItem('name_more_open'); } catch (e) {} });
    await p.goto('http://127.0.0.1:8899/index.html', { waitUntil: 'domcontentloaded' });
    await p.evaluate(() => {
      try { localStorage.removeItem('name_dibad'); localStorage.removeItem('name_more_open'); } catch (e) {}
      document.getElementById('surname').value = '李';
      document.getElementById('fsurname').value = '陈';
      document.getElementById('msurname').value = '王';
      document.getElementById('date').value = '2026-12-21';
      document.getElementById('time').value = '10:00';
      document.getElementById('sex').value = '女';
      document.querySelectorAll('input,select').forEach(e => e.dispatchEvent(new Event('input', { bubbles: true })));
    });
    await p.click('#go');
    await p.waitForFunction('window.KERNEL && window.KERNEL.ready===true', { timeout: 300000 });
    await p.evaluate(() => document.getElementById('go').click());
    await p.waitForFunction('document.querySelectorAll("#mainTb tr.row").length>0', { timeout: 120000 });
    const toBar = () => p.evaluate(() => { const sb = document.getElementById('sumBar'); window.scrollTo(0, sb.getBoundingClientRect().top + window.scrollY - 70); });
    await toBar(); await new Promise(r => setTimeout(r, 400));
    await p.screenshot({ path: 'work/p152/p160_' + tag + '_off.png' });
    // 栏宽检查：宽屏/窄屏都不许横向溢出
    const over = await p.evaluate(() => document.documentElement.scrollWidth);
    // 勾上
    await p.evaluate(() => { const e = document.querySelector('#sumBar [data-di-on]'); if (e) e.click(); });
    await new Promise(r => setTimeout(r, 1600));
    await p.waitForFunction('!document.getElementById("sumBar").innerText.includes("拦掉")', { timeout: 120000 });
    await new Promise(r => setTimeout(r, 500));
    await toBar(); await new Promise(r => setTimeout(r, 400));
    await p.screenshot({ path: 'work/p152/p160_' + tag + '_on.png' });
    console.log(tag, 'scrollWidth=' + over, '| 摘要条', await p.evaluate(() => document.getElementById('sumBar').innerText.replace(/\s+/g, ' ')));
    if (tag === 'desk') {
      // 再来一张：按地格排（吉到凶）+ 被拦名单展开——两个新东西同框
      await p.evaluate(() => { const e = document.getElementById('diListBtn'); if (e) e.click(); });
      await new Promise(r => setTimeout(r, 250));
      await p.evaluate(() => { const e = document.querySelector('#mainTbl th[data-sort="di"]'); if (e) e.click(); });
      await new Promise(r => setTimeout(r, 350));
      await toBar(); await new Promise(r => setTimeout(r, 350));
      await p.screenshot({ path: 'work/p152/p160_desk_list.png' });
      console.log('   按地格排首行', await p.evaluate(() => document.querySelector('#mainTb tr.row').children[2].innerText.split('\n')[0]),
        '| 排序行', (await p.evaluate(() => document.getElementById('sortLine').innerText)).split('\n')[0]);
    }
    await p.close();
  }
  await b.close();
})();
