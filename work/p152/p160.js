/**
 * P160：地格大凶硬筛的交互验收（本地）。
 * 三重断言：① 不筛时摘要条说「地格大凶 N 个」且表里真的数得出 N 个；
 * ② 点「拦掉 ▸」后表里地格大凶 = 0、摘要条变「已清 N 个」、说明行点名「原本第几名」；
 * ③ 点「关掉这一条」后回到原样（N 个又回来）。
 * 用法：node work/p152/p160.js
 */
const puppeteer = require('/home/user/pptools/node_modules/puppeteer-core');

const tidy = s => (s || '').replace(/\s+/g, ' ').trim();

(async () => {
  const b = await puppeteer.launch({ executablePath: '/usr/local/bin/chromium', headless: 'new',
    args: ['--no-sandbox', '--disable-dev-shm-usage'], protocolTimeout: 900000 });
  const p = await b.newPage();
  await p.setViewport({ width: 1420, height: 1000, deviceScaleFactor: 1.5 });
  const errs = []; p.on('pageerror', e => errs.push(String(e)));
  await p.goto('http://127.0.0.1:8899/index.html', { waitUntil: 'domcontentloaded' });
  await p.evaluate(() => { try { localStorage.removeItem('name_dibad'); } catch (e) {} });
  await p.reload({ waitUntil: 'domcontentloaded' });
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
  await p.waitForFunction('window.KERNEL && window.KERNEL.ready===true', { timeout: 300000 });
  await p.evaluate(() => document.getElementById('go').click());
  await p.waitForFunction('document.querySelectorAll("#mainTb tr.row").length>0', { timeout: 120000 });

  const diCount = () => p.evaluate(() => {
    let n = 0;
    document.querySelectorAll('#mainTb tr.row').forEach(tr => {
      const td = tr.querySelector('td[data-l="地格"]');
      if (td && /大凶/.test(td.innerText)) n++;
    });
    return n;
  });
  const bar = () => p.evaluate(() => [...document.querySelectorAll('#sumBar > *')].map(x => x.innerText.replace(/\s+/g, ' ').trim()));
  const names = () => p.evaluate(() => [...document.querySelectorAll('#mainTb tr.row')].map(tr => tr.children[2].innerText.split('\n').pop().trim()));
  const warn = () => p.evaluate(() => { const e = document.getElementById('diWarn'); return e ? e.innerText.replace(/\s+/g, ' ').trim() : '(无)'; });

  console.log('① 未筛：摘要条', JSON.stringify(await bar()));
  console.log('   表里地格大凶行数 =', await diCount(), '｜名单', (await names()).join('、'));
  const off_names = await names();
  // 不筛那一批也导一份（含 4 个地格大凶），给 Python 复算做同口径证据
  require('fs').writeFileSync('work/p152/p160_names_off.json', JSON.stringify({ surname: '李',
    rows: await p.evaluate(() => [...document.querySelectorAll('#mainTb tr.row')].map(tr => ({
      given: tr.children[2].innerText.split('\n').pop().trim().slice(1),
      di: (tr.querySelector('td[data-l="地格"]') || {}).innerText || '' }))) }, null, 1));

  // 点「拦掉 ▸」
  await p.evaluate(() => { const e = document.querySelector('#sumBar [data-di-on]'); if (e) e.click(); else throw new Error('没有「拦掉 ▸」'); });
  await new Promise(r => setTimeout(r, 600));
  await p.waitForFunction('!document.getElementById("sumBar").innerText.includes("拦掉")', { timeout: 120000 });
  await new Promise(r => setTimeout(r, 500));
  console.log('② 已筛：摘要条', JSON.stringify(await bar()));
  console.log('   表里地格大凶行数 =', await diCount(), '｜名单', (await names()).join('、'));
  console.log('   说明行：', await warn());
  console.log('   勾选态 dibad =', await p.evaluate(() => document.getElementById('dibad').checked),
    '｜localStorage =', await p.evaluate(() => localStorage.getItem('name_dibad')));

  // 看被拦名单
  await p.evaluate(() => document.getElementById('diListBtn').click());
  await new Promise(r => setTimeout(r, 300));
  console.log('③ 被拦名单：', tidy(await p.evaluate(() => document.getElementById('diBox').innerText)).slice(0, 260));

  await p.evaluate(() => { const e = document.getElementById('sumBar'); window.scrollTo(0, e.getBoundingClientRect().top + window.scrollY - 210); });
  await new Promise(r => setTimeout(r, 400));
  await p.screenshot({ path: 'work/p152/p160_on.png' });

  // 关掉这一条：必须回到最初那一批（旗鼓相当、名单一个不差）
  await p.evaluate(() => { const e = document.getElementById('diOffBtn'); if (e) e.click(); });
  await new Promise(r => setTimeout(r, 1500));
  await p.waitForFunction('document.querySelectorAll("#mainTb tr.row").length>0', { timeout: 120000 });
  const back = await p.evaluate(() => [...document.querySelectorAll('#mainTb tr.row')].map(tr => tr.children[2].innerText.split('\n').pop().trim()));
  console.log('④ 关掉后：地格大凶 =', await diCount(), '｜勾选态 =', await p.evaluate(() => document.getElementById('dibad').checked),
    '｜摘要条', JSON.stringify(await bar()));
  console.log('   名单与最初一致 =', JSON.stringify(back) === JSON.stringify(off_names));
  await p.evaluate(() => { const e = document.getElementById('sumBar'); window.scrollTo(0, e.getBoundingClientRect().top + window.scrollY - 210); });
  await new Promise(r => setTimeout(r, 400));
  await p.screenshot({ path: 'work/p152/p160_off.png' });

  // 再勾上 + 换一批：筛选态要跟着换一批走
  await p.evaluate(() => { const e = document.querySelector('#sumBar [data-di-on]'); if (e) e.click(); });
  await new Promise(r => setTimeout(r, 1500));
  await p.evaluate(() => document.getElementById('btnShuffle').click());
  await new Promise(r => setTimeout(r, 2500));
  await p.waitForFunction('document.querySelectorAll("#mainTb tr.row").length>0', { timeout: 120000 });
  console.log('⑤ 换一批（筛态）：地格大凶 =', await diCount(), '｜勾选态 =', await p.evaluate(() => document.getElementById('dibad').checked),
    '｜摘要条', JSON.stringify(await bar()));

  // 把这一批的名字与页面上写的吉凶导出去，交给 Python 复算（同口径证据）
  const dump = await p.evaluate(() => [...document.querySelectorAll('#mainTb tr.row')].map(tr => ({
    given: tr.children[2].innerText.split('\n').pop().trim().slice(1),
    di: (tr.querySelector('td[data-l="地格"]') || {}).innerText || '' })));
  require('fs').writeFileSync('work/p152/p160_names.json', JSON.stringify({ surname: '李', rows: dump }, null, 1));
  console.log('错误', errs.length ? errs.slice(0, 3) : '无');
  await b.close();
})();
