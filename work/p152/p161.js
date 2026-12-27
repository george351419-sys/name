/**
 * P161：地格硬筛的「第二档 + 先算代价」交互验收（本地）。
 * 六重断言：
 *  ① 未筛态：摘要条说「地格大凶 N 个 · 小凶 M」；
 *  ② 点「拦掉 ▸」**不立刻开筛**，而是弹出「先看代价」，两行分别是两档的实跑结果（不是估算）；
 *  ③ 点第二行「用这一档（大凶＋小凶）」→ select 值 badwarn、表里不吉 = 0、说明行写明档位；
 *  ④ 说明行里的「只拦大凶」能当场降一档重跑（大凶 0、小凶 >0）；
 *  ⑤ localStorage 存的是档位串（不是 "1"），刷新后保持；
 *  ⑥ 「关掉这一条」回到不筛，名单与最早那批逐名一致。
 * 用法：node work/p152/p161.js
 */
const puppeteer = require('/home/user/pptools/node_modules/puppeteer-core');
const fs = require('fs');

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

  const countF = grade => p.evaluate(g => {
    let n = 0;
    document.querySelectorAll('#mainTb tr.row').forEach(tr => {
      const td = tr.querySelector('td[data-l="地格"]');
      if (td && td.innerText.indexOf(g) >= 0) n++;
    });
    return n;
  }, grade);
  const bad = () => countF('大凶');
  const warnN = () => countF('小凶');
  const bar = () => p.evaluate(() => [...document.querySelectorAll('#sumBar > *')].map(x => x.innerText.replace(/\s+/g, ' ').trim()));
  const names = () => p.evaluate(() => [...document.querySelectorAll('#mainTb tr.row')].map(tr => tr.innerText.match(/(李[\u4e00-\u9fa5]{1,2})/)[1].slice(1)));
  const ask = () => p.evaluate(() => { const e = document.getElementById('diAsk'); return e ? e.innerText.replace(/\s+/g, ' ').trim() : '(无)'; });
  const sel = () => p.evaluate(() => (document.getElementById('dibad') || {}).value);
  const warnTxt = () => p.evaluate(() => { const e = document.getElementById('diWarn'); return e ? e.innerText.replace(/\s+/g, ' ').trim() : '(无)'; });

  const r = {};
  r['①未筛'] = { bar: await bar(), diBad: await bad(), diWarn: await warnN() };
  const names0 = await names();
  fs.writeFileSync('work/p152/p161_names_off.json', JSON.stringify({ surname: '李', rows: await p.evaluate(() =>
    [...document.querySelectorAll('#mainTb tr.row')].map(tr => ({
      name: tr.innerText.match(/(李[\u4e00-\u9fa5]{1,2})/)[1],
      di: (tr.querySelector('td[data-l="地格"]') || {}).innerText || '',
      score: (tr.querySelector('td[data-l="分"]') || {}).innerText || '' }))) }, null, 1));
  console.log('① 未筛：', JSON.stringify(r['①未筛']));
  console.log('   名单', names0.join('、'));

  // ② 点「拦掉 ▸」→ 应该是「先看代价」，不是立刻开筛
  await p.evaluate(() => { const e = document.querySelector('#sumBar [data-di-on]'); if (!e) throw new Error('没有「拦掉 ▸」'); e.click(); });
  const t0 = Date.now();
  await p.waitForFunction('(document.getElementById("diAskRows")||{}).innerText && !/正在算/.test(document.getElementById("diAskRows").innerText)', { timeout: 180000 });
  const dt = Date.now() - t0;
  const stillOff = (await sel()) === "" && (await bad()) === r['①未筛'].diBad;
  r['②代价块'] = { ask: tidy(await ask()), 未自动开筛: stillOff, 耗时ms: dt };
  console.log('② 代价块（', dt, 'ms）：', r['②代价块'].ask);
  console.log('   点完没自动开筛 =', stillOff, '｜select =', JSON.stringify(await sel()));

  // ③ 点第二档「用这一档」
  await p.evaluate(() => {
    const bs = [...document.querySelectorAll('#diAsk [data-di-mode]')];
    const t = bs.find(x => x.dataset.diMode === 'badwarn'); if (!t) throw new Error('没有 badwarn 那一行'); t.click();
  });
  await p.waitForFunction('document.querySelectorAll("#mainTb tr.row").length>0 && !document.getElementById("diAsk")', { timeout: 180000 });
  await new Promise(r => setTimeout(r, 400));
  r['③大凶＋小凶'] = { sel: await sel(), diBad: await bad(), diWarn: await warnN(), bar: await bar(), warn: tidy(await warnTxt()), names: await names() };
  console.log('③ 大凶＋小凶：select=', JSON.stringify(r['③大凶＋小凶'].sel), '｜大凶', r['③大凶＋小凶'].diBad, '｜小凶', r['③大凶＋小凶'].diWarn);
  console.log('   说明行：', r['③大凶＋小凶'].warn.slice(0, 200));
  console.log('   名单', r['③大凶＋小凶'].names.join('、'));

  // ④ 说明行里的「只拦大凶」
  await p.evaluate(() => { const e = document.getElementById('diOnlyBad'); if (!e) throw new Error('没有换档按钮'); e.click(); });
  await p.waitForFunction('document.getElementById("diWarn") && /只拦大凶\)/.test(document.getElementById("diWarn").innerText)===false', { timeout: 180000 }).catch(() => {});
  await new Promise(r => setTimeout(r, 800));
  r['④降回只拦大凶'] = { sel: await sel(), diBad: await bad(), diWarn: await warnN(), warn: tidy(await warnTxt()).slice(0, 160), names: await names() };
  console.log('④ 降回只拦大凶：select=', JSON.stringify(r['④降回只拦大凶'].sel), '｜大凶', r['④降回只拦大凶'].diBad, '｜小凶', r['④降回只拦大凶'].diWarn);

  // ⑤ localStorage 与刷新保持
  const ls = await p.evaluate(() => { try { return localStorage.getItem('name_dibad'); } catch (e) { return 'ERR'; } });
  await p.reload({ waitUntil: 'domcontentloaded' });
  await new Promise(r => setTimeout(r, 600));
  r['⑤刷新后'] = { ls, sel: await sel() };
  console.log('⑤ localStorage =', JSON.stringify(ls), '｜刷新后 select =', JSON.stringify(r['⑤刷新后'].sel));

  // ⑥ 关掉这一条 → 回到不筛且名单一致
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
  await p.waitForFunction('document.querySelectorAll("#mainTb tr.row").length>0', { timeout: 180000 });
  await new Promise(r => setTimeout(r, 500));
  await p.evaluate(() => { const e = document.getElementById('diOffBtn'); if (!e) throw new Error('没有「关掉这一条」'); e.click(); });
  await new Promise(r => setTimeout(r, 1200));
  const namesBack = await names();
  r['⑥关掉'] = { sel: await sel(), diBad: await bad(), same: JSON.stringify(namesBack) === JSON.stringify(names0) };
  console.log('⑥ 关掉后：select=', JSON.stringify(r['⑥关掉'].sel), '｜大凶', r['⑥关掉'].diBad, '｜名单与最早一致 =', r['⑥关掉'].same);

  r.errs = errs;
  fs.writeFileSync('work/p152/p161_result.json', JSON.stringify(r, null, 1));
  const ok = r['①未筛'].diBad > 0 && r['②代价块'].未自动开筛 && /用这一档/.test(r['②代价块'].ask)
    && r['③大凶＋小凶'].sel === 'badwarn' && r['③大凶＋小凶'].diBad === 0 && r['③大凶＋小凶'].diWarn === 0
    && r['④降回只拦大凶'].sel === 'bad' && r['④降回只拦大凶'].diBad === 0 && r['④降回只拦大凶'].diWarn > 0
    && r['⑤刷新后'].ls === 'bad' && r['⑤刷新后'].sel === 'bad' && r['⑥关掉'].same && r['⑥关掉'].diBad > 0 && errs.length === 0;
  console.log(ok ? '\n✅ P161 六重断言全过' : '\n❌ 有断言没过，见 work/p152/p161_result.json');
  await b.close();
  process.exit(ok ? 0 : 1);
})();
