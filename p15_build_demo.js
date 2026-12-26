// P15：用已有分享链接里的 ctx 重建示例报告页（含「同名/年」列）
// 用法：node work/p15_build_demo.js /tmp/share_url.txt
const fs = require("fs");
const zlib = require("zlib");
global.window = global;

// report.js 里若用 DecompressionStream，这里用 zlib 兜底
if (!global.DecompressionStream) {
  global.DecompressionStream = class {
    constructor(fmt) { this.fmt = fmt; this._chunks = []; }
    get readable() {
      const self = this;
      return new ReadableStream({
        start(c) { self._c = c; },
        write: undefined,
      });
    }
    // 简化：直接提供 transform 语义给 report.js 的 await 流程
    async _inflate(u8) {
      return new Uint8Array(zlib.inflateRawSync(Buffer.from(u8)));
    }
  };
}

eval(fs.readFileSync(__dirname + "/../web/report.js", "utf8"));
const R = global.REPORT;

const src = process.argv[2] || "/tmp/share_url.txt";
const outName = process.argv[3] || "示例报告_李仁馥.html";
(async () => {
  const url = fs.readFileSync(src, "utf8").trim();
  const hash = (url.match(/#r=\S+$/) || [])[0];
  if (!hash) throw new Error("no #r= in " + src);
  const ctx = await R.decode(hash);
  global.APP = { MAP: ctx.MAP };   // 与 share.html 一致：body() 从 global.APP.MAP 取字表
  fs.writeFileSync(__dirname + "/../" + outName, R.build(ctx), "utf8");
  fs.writeFileSync(__dirname + "/../naming-report-site/reports/demo.html", R.build(ctx), "utf8");
  fs.writeFileSync(
    __dirname + "/../naming-report-site/reports/demo_share.html",
    `<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><title>示例报告（分享链接版）</title>`
    + `<meta http-equiv="refresh" content="0;url=../share.html${hash}">`
    + `<meta name="viewport" content="width=device-width,initial-scale=1">`
    + `<style>body{font:14px/1.8 -apple-system,"PingFang SC",sans-serif;color:#2b3442;margin:40px auto;max-width:640px;padding:0 20px}a{color:#1d4ed8}</style>`
    + `</head><body><p>正在打开分享报告…若没有自动跳转，请点这里：<a href="../share.html${hash}">示例报告（分享链接版）</a></p></body></html>`,
    "utf8"
  );
  console.log("ok", hash.length, "chars; cands", (ctx.list || []).length);
})();
