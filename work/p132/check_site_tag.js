/* P132：把「线上跑的到底是不是这份代码」变成一条可自证的断言。
   背景：页面里的 CDN 地址钉在 tag 上（index.html / share.html 各一处 @site-N）。
   只要哪次改了 app.js / kernel.js / share.html 却忘了打新 tag，
   线上就会静默跑旧脚本 —— 页面能开、也不报错，只是行为是老的。
   人工看不出来，所以这里做三件事：
     1) 两份页面的 tag 必须一致（否则一半新一半旧）；
     2) 拉 jsDelivr 上该 tag 的 app.js / kernel.js / data.js，与本地逐字节比对；
     3) tag 必须存在于 origin（git ls-remote）。
   用法：node work/p132/check_site_tag.js            （自查）
        node work/p132/check_site_tag.js --strict   （不一致就非 0 退出，用于发布前）
   注意：要联网。不进冒烟（冒烟必须离线可跑）。 */
const fs = require("fs");
const crypto = require("crypto");
const { execSync } = require("child_process");

const REPO = "george351419-sys/name";
const pages = ["web/index.html", "web/share.html"];
const files = ["app.js", "kernel.js", "data.js", "report.js"];

function tagOf(f) {
  const h = fs.readFileSync(f, "utf8");
  const m = h.match(/name@(site-[0-9]+)\//);
  return m ? m[1] : null;
}
function sha(s) {
  return crypto.createHash("sha256").update(s).digest("hex").slice(0, 12);
}
async function fetchText(url) {
  const r = await fetch(url, { redirect: "follow" });
  if (!r.ok) throw new Error("HTTP " + r.status + " " + url);
  return await r.text();
}

(async () => {
  const strict = process.argv.includes("--strict");
  const bad = [];
  const tags = {};
  for (const p of pages) {
    tags[p] = tagOf(p);
    if (!tags[p]) bad.push(p + " 里找不到 name@site-N 的 tag");
  }
  const uniq = [...new Set(Object.values(tags).filter(Boolean))];
  if (uniq.length > 1) bad.push("两份页面的 tag 不一致：" + JSON.stringify(tags));
  const tag = uniq[0];
  console.log("页面 tag：" + JSON.stringify(tags));

  if (tag) {
    // tag 是否真的推上去了
    let remote = "";
    try {
      // 直连远端，不依赖 cwd 里有没有 remote（工程根往往不是 git 仓库）
      remote = execSync("git ls-remote --tags https://github.com/" + REPO + ".git " + tag,
        { timeout: 30000 }).toString().trim();
    } catch (e) {
      remote = "";
    }
    if (!remote) bad.push("origin 上找不到 tag " + tag + "（只在本机打了 tag、没 push）");
    else console.log("origin 有 tag " + tag + " ✓");

    // 本地文件 vs jsDelivr 上该 tag 的文件
    for (const f of files) {
      const local = fs.readFileSync("web/" + f, "utf8");
      let remoteTxt = null;
      try {
        remoteTxt = await fetchText("https://cdn.jsdelivr.net/gh/" + REPO + "@" + tag + "/" + f);
      } catch (e) {
        bad.push(f + " 取不回来：" + e.message);
        continue;
      }
      const a = sha(local), b = sha(remoteTxt);
      if (a !== b) {
        bad.push(f + " 与线上不一致：本地 " + a + " ／ " + tag + " " + b +
          "（改了文件但没打新 tag，或打了没 push）");
      } else {
        console.log(f.padEnd(12) + " 与 " + tag + " 一致 ✓  " + a);
      }
    }

    /* P169：页面本体也要逐字节比。上面的 4 个 js 比完只证明「脚本」是新的；
       页面 HTML 若停在旧版（CSS/结构没跟上），线上点开就是旧界面，而四份脚本全绿。
       上一轮就真的踩到了：仓库里的 web/index.html 自 2.31.6 起没再更新，
       而 gh-pages 用的是另一份拷贝，两边分叉，四文件比对完全看不出来。 */
    for (const p of ["index.html", "share.html"]) {
      const local = fs.readFileSync("web/" + p, "utf8");
      let remoteTxt = null;
      /* 页面用 raw 取（jsDelivr 对 force 更新的 tag 有长缓存，会拿旧内容误报不一致）；
         raw 取不到再退回 jsDelivr。 */
      for (const u of [
        "https://raw.githubusercontent.com/" + REPO + "/" + tag + "/web/" + p,
        "https://cdn.jsdelivr.net/gh/" + REPO + "@" + tag + "/web/" + p,
      ]) {
        try { remoteTxt = await fetchText(u); break; } catch (e) { }
      }
      if (remoteTxt == null) { bad.push("web/" + p + " 取不回来（raw 与 jsDelivr 都不通）"); continue; }
      const a = sha(local), b = sha(remoteTxt);
      if (a !== b) bad.push("web/" + p + " 与 " + tag + " 不一致：本地 " + a + " ／ tag " + b);
      else console.log(("web/" + p).padEnd(12) + " 与 " + tag + " 一致 ✓  " + a);
    }
  }

  if (bad.length) {
    console.log("\n不一致 " + bad.length + " 处：");
    bad.forEach(x => console.log("  ✗ " + x));
    if (strict) process.exit(1);
  } else {
    console.log("\n全部一致：线上跑的就是这份代码。");
  }
})();
