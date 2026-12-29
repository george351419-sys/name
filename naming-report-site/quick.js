/* P152 · 排盘速览（纯 JS 历法）
   为什么有这个东西：内核是 13.7MB 的 CPython/WASM，国内网络下要几秒到几分钟。
   但其实「四柱、节气、节后天数、农历」这些只靠历法就能算，14KB 的表 + 一个查询函数即可。
   所以现在一填生日就先把排盘摆出来，喜用仍要等精算内核——两件事分开，谁也不等谁。
   口径：web/bazi_js.js 是 bazi_core/paipan.py 的移植，对账 12,180 例全一致
   （work/p152/ref.json 1,356 例 + work/p152/ref2.json 10,824 例）。
*/
(function (global) {
  const FILES = ["lunar.js", "jieqi_table.js", "lunar_table.js", "bazi_js.js"];
  let state = "idle", pending = null, lastKey = "";

  function base() { return global.__BASE || ""; }
  function inject(src) {
    return new Promise((res, rej) => {
      const s = document.createElement("script");
      s.src = src;
      s.onload = () => res();
      s.onerror = () => rej(new Error("取不到 " + src));
      document.head.appendChild(s);
    });
  }
  function load() {
    if (state === "ok") return Promise.resolve();
    if (pending) return pending;
    state = "loading";
    pending = FILES.reduce((p, f) =>
      p.then(() => inject(base() + f).catch(() => inject(f))),   // CDN 不成退回同源
      Promise.resolve()).then(() => {
        if (!global.BAZIJS) throw new Error("排盘模块没装起来");
        state = "ok";
      }).catch(e => { state = "fail"; pending = null; throw e; });
    return pending;
  }

  function formTime() {
    const d = (document.getElementById("date") || {}).value || "";
    const t = (document.getElementById("time") || {}).value || "";
    if (!/^\d{4}-\d{2}-\d{2}$/.test(d) || !/^\d{2}:\d{2}$/.test(t)) return null;
    const p = d.split("-").map(Number), q = t.split(":").map(Number);
    return { y: p[0], m: p[1], d: p[2], h: q[0], mi: q[1] };
  }

  function cardHTML(r, note) {
    const P = r.pillars, S = r.shishen || [], H = r.hidegan || [], N = r.nayin || [];
    const cols = ["年", "月", "日", "时"];
    let head = '<tr><td data-l="柱"></td>' +
      cols.map(c => '<td data-l="' + c + '"><b>' + c + '柱</b></td>').join("") + "</tr>";
    let row = (label, arr) => '<tr><td data-l="' + label + '"><span class="mini">' + label + "</span></td>" +
      arr.map(x => "<td>" + (x || "—") + "</td>").join("") + "</tr>";
    const jie = r.jie;
    const jieTxt = jie
      ? `「${jie.name}」后第 <b>${jie.day}</b> 天（${jie.time}）` + (jie.curName && jie.curName !== jie.name
        ? `，当前中气「${jie.curName}」` : "")
      : "节气信息不可用";
    return `
      <div class="qkhead">
        <div><b>四柱</b>　<span class="qkpill">${P.join(" ")}</span></div>
        <span class="pill ok">排盘速览 · JS 历法</span>
      </div>
      <div class="mini" style="margin:6px 0 10px">
        ${r.nongli}　·　生肖 ${r.shengxiao}　·　${jieTxt}
        ${r.dst ? "　·　夏令时已回拨 1 小时" : ""}
        ${r.tsMin != null ? "　·　真太阳时 " + r.tsMin + " 分钟" : ""}
      </div>
      <table class="qktbl">
        <thead>${head}</thead>
        <tbody>
          ${row("天干十神", S)}
          ${row("藏干", H.map(a => (a || []).join("") || "—"))}
          ${row("纳音", N)}
        </tbody>
      </table>
      <div class="mini" style="margin-top:8px">${note || "喜用、旺衰、格局仍由精算内核给出；这里是纯历法，秒出、不联网。"}</div>`;
  }

  function render(force) {
    const host = document.getElementById("bazi");
    if (!host) return;
    const f = formTime();
    if (!f) return;
    const key = [f.y, f.m, f.d, f.h, f.mi].join("-");
    if (!force && key === lastKey && host.style.display === "block") return;
    lastKey = key;
    load().then(() => {
      const sex = ((document.getElementById("sex") || {}).value) || "female";
      const r = global.BAZIJS.analyze({ y: f.y, m: f.m, d: f.d, h: f.h, mi: f.mi, sex: sex });
      if (!r.ok) {
        host.className = "card";
        host.style.display = "block";
        host.innerHTML = '<div class="warn err">排盘速览失败：' + r.error + "</div>";
        return;
      }
      host.className = "card";
      host.style.display = "block";
      host.innerHTML = cardHTML(r);
    }).catch(e => {
      host.className = "card";
      host.style.display = "block";
      host.innerHTML = '<div class="mini">排盘速览没装起来（' + e.message +
        "）——不影响精算，等内核就绪后照常生成。</div>";
    });
  }


  global.QUICK = { load: load, render: render, version: "1.0.0-p152" };

  function hook() {
    ["date", "time", "sex"].forEach(id => {
      const el = document.getElementById(id);
      if (el) el.addEventListener("change", () => render(true));
    });
    render(true);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", hook);
  else hook();
})(typeof window !== "undefined" ? window : globalThis);
