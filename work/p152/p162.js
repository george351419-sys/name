/**
 * P162：结果表四件事的验收（本地真页面）。
 *  ① 梅花列只留一个数（不再出现「（兑为→泽火→天风）」），点数字弹出三卦卡：卦名/体用/生克/吉凶/解读/分；
 *  ② 「同名/年（区间）」表头有星标，点开是口径卡（6 档 + 边界）；
 *  ③ 新增「五行」列：姓＋名每个字的五行都在，且带「按哪一路取」的 title；
 *  ④ 父母生肖：不填不出现、填了出现「父母生肖 × 你的喜用」，且断言它不进分（分数与不填时逐名一致）。
 * 用法：node work/p152/p162.js
 */
const puppeteer = require('/home/user/pptools/node_modules/puppeteer-core');
const fs = require('fs');
const tidy = s => (s || '').replace(/\s+/g, ' ').trim();

(async () => {
  const b = await puppeteer.launch({ executablePath: '/usr/local/bin/chromium', headless: 'new',
    args: ['--no-sandbox', '--disable-dev-shm-usage'], protocolTimeout: 900000 });
  const p = await b.newPage();
  await p.setViewport({ width: 1420, height: 1180, deviceScaleFactor: 1.5 });
  const errs = []; p.on('pageerror', e => errs.push(String(e)));
  await p.goto('http://127.0.0.1:8899/index.html', { waitUntil: 'domcontentloaded' });
  await p.evaluate(() => { try { localStorage.removeItem('name_dibad'); } catch (e) {} });
  await p.reload({ waitUntil: 'domcontentloaded' });

  const fill = zods => p.evaluate(z => {
    document.getElementById('surname').value = '陶';
    document.getElementById('fsurname').value = '陈';
    document.getElementById('msurname').value = '王';
    document.getElementById('date').value = '2026-12-21';
    document.getElementById('time').value = '10:00';
    document.getElementById('sex').value = '女';
    document.getElementById('fzod').value = z.f || '';
    document.getElementById('mzod').value = z.m || '';
    document.querySelectorAll('input,select').forEach(e => e.dispatchEvent(new Event('input', { bubbles: true })));
  }, zods);
  const rows = () => p.evaluate(() => [...document.querySelectorAll('#mainTb tr.row')].map(tr => ({
    name: (tr.querySelector('td[data-l="姓名"]').innerText.match(/[^\s.]+/g) || []).pop(),
    pl: (tr.querySelector('td[data-l="梅花"]') || {}).innerText || '',
    wx: (tr.querySelector('td[data-l="五行"]') || {}).innerText || '',
    wxTitles: [...(tr.querySelectorAll('td[data-l="五行"] span[title]') || [])].map(x => x.title),
    score: tr.querySelector('td[data-l="分"]').innerText.trim() })));

  const r = {};
  // ---- 不填生肖 ----
  await fill({ f: '', m: '' });
  await p.click('#go');
  await p.waitForFunction('window.KERNEL && window.KERNEL.ready===true', { timeout: 300000 });
  await p.evaluate(() => document.getElementById('go').click());
  await p.waitForFunction('document.querySelectorAll("#mainTb tr.row").length>0', { timeout: 120000 });
  const rowsA = await rows();
  r['①梅花列'] = { 首个梅花格: rowsA[0].pl, 无卦名: !/（.*→.*）/.test(rowsA[0].pl), 全部只有数字: rowsA.every(x => /^\d\.\d\d/.test(x.pl.replace(/\s/g, ''))) };
  r['③五行列'] = { 首行: rowsA[0].wx, titles: rowsA[0].wxTitles };
  r['④不填生肖'] = { pzNote: await p.evaluate(() => !!document.getElementById('pzNote')) };
  const scoresA = rowsA.map(x => x.score);

  // 点梅花
  await p.evaluate(() => document.querySelector('#mainTb [data-pl]').click());
  await p.waitForFunction('!document.getElementById("moMask").hidden', { timeout: 20000 });
  r['①梅花弹窗'] = { title: await p.evaluate(() => document.getElementById('moTitle').innerText),
    体: tidy(await p.evaluate(() => document.getElementById('moBody').innerText)).slice(0, 520),
    有难卦标注: await p.evaluate(() => /难卦/.test(document.getElementById('moBody').innerText)),
    行数: await p.evaluate(() => document.querySelectorAll('#moBody table tbody tr').length) };
  await p.screenshot({ path: 'work/p162_plum.png' });
  await p.evaluate(() => document.getElementById('moX').click());

  // 星标
  await p.evaluate(() => document.getElementById('dupStar').click());
  await p.waitForFunction('!document.getElementById("moMask").hidden', { timeout: 20000 });
  r['②星标'] = { title: await p.evaluate(() => document.getElementById('moTitle').innerText),
    字: tidy(await p.evaluate(() => document.getElementById('moBody').innerText)).slice(0, 300),
    档数: await p.evaluate(() => document.querySelectorAll('#moBody table tbody tr').length) };
  await p.screenshot({ path: 'work/p162_dup.png' });
  await p.evaluate(() => document.getElementById('moX').click());

  // ---- 填生肖 ----
  await fill({ f: '马', m: '鼠' });
  await p.evaluate(() => document.getElementById('go').click());
  await p.waitForFunction('document.querySelectorAll("#mainTb tr.row").length>0 && document.getElementById("pzNote")', { timeout: 120000 });
  const rowsB = await rows();
  r['④填生肖'] = { 段: tidy(await p.evaluate(() => document.getElementById('pzNote').innerText)),
    分数与不填一致: JSON.stringify(rowsA.map(x => x.score)) === JSON.stringify(rowsB.map(x => x.score)),
    名单一致: JSON.stringify(rowsA.map(x => x.name)) === JSON.stringify(rowsB.map(x => x.name)) };
  await p.evaluate(() => { const t = document.getElementById('pzNote'); window.scrollTo(0, t.getBoundingClientRect().top + window.scrollY - 210); });
  await new Promise(r2 => setTimeout(r2, 350));
  await p.screenshot({ path: 'work/p162_pz.png' });

  r.errs = errs;
  r.溢出 = await p.evaluate(() => ({ sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth }));
  fs.writeFileSync('work/p152/p162_result.json', JSON.stringify(r, null, 1));
  console.log(JSON.stringify(r, null, 1));
  const ok = r['①梅花列'].无卦名 && r['①梅花列'].全部只有数字 && r['①梅花弹窗'].行数 === 3
    && /本卦|互卦|变卦/.test(r['①梅花弹窗'].体) && /体|用/.test(r['①梅花弹窗'].体)
    && r['②星标'].档数 === 6 && /同名/.test(r['②星标'].title)
    && /[金木水火土]·[金木水火土]·[金木水火土]/.test(r['③五行列'].首行.replace(/\s/g, ''))
    && r['③五行列'].titles.length === 3 && !r['④不填生肖'].pzNote
    && /父/.test(r['④填生肖'].段) && /母/.test(r['④填生肖'].段) && r['④填生肖'].分数与不填一致 && r['④填生肖'].名单一致
    && r.errs.length === 0 && r.溢出.sw === r.溢出.cw;
  console.log(ok ? '\n✅ P162 断言全过' : '\n❌ 有断言没过');
  await b.close();
  process.exit(ok ? 0 : 1);
})();
