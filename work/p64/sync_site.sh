#!/bin/sh
# P64/P65：往只读站（naming-report-site）同步文件的唯一正确姿势。
# 教训一（P64）：手动 `cp web/index.html naming-report-site/` 会把站点根的「说明页」覆盖成生成页，
#                而线上没有 Pyodide → 根地址又变回转圈页。index.html 只从 web/_landing.html 来。
# 教训二（P65）：版本号不许手写。这里把 naming/__init__.py 的 __version__ 填进说明页页脚，
#                填完还会回念一次，没填上就直接报错退出。
set -e
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"

VER=$(python3 -c "import re;print(re.search(r'__version__ = \"([^\"]+)\"', open('naming/__init__.py').read()).group(1))")
[ -n "$VER" ] || { echo "读不到 naming.__version__"; exit 1; }

cp web/report.js web/app.js web/data.js web/share.html web/caliber.html web/caliber_cases.html web/cred.html web/changelog.html web/num_audit.html web/pits.html web/dial_syll.html web/wx_basis.html web/read_shape.html web/tie.html web/qr.js web/qr_tables.js naming-report-site/
python3 - "$VER" <<'PY'
import sys
ver = sys.argv[1]
src = open("web/_landing.html", encoding="utf-8").read()
out = src.replace("__ENGINE_VER__", ver)
if "__ENGINE_VER__" in out:
    raise SystemExit("说明页里还剩未替换的 __ENGINE_VER__ 占位")
open("naming-report-site/index.html", "w", encoding="utf-8").write(out)
print("说明页版本号已填：", ver)

# P70 教训三：share.html 里写死了 <script src="report.js?v=31">，缓存键永远是 31，
# 于是 Pages 上文件更新了、浏览器还是拿旧 JS，报告看着「没改」。
# 以后每次同步都把脚本的 ?v= 换成当前引擎版本，缓存键跟着版本走。
import re
for fn in ("share.html", "index.html"):
    path = "naming-report-site/" + fn
    h = open(path, encoding="utf-8").read()
    h2 = re.sub(r'(src|href)="(report|app|data)\.js(\?v=[^"]*)?"',
                lambda m: '%s="%s.js?v=%s"' % (m.group(1), m.group(2), ver), h)
    if h2 != h:
        open(path, "w", encoding="utf-8").write(h2)
        print("脚本缓存键已更新：", fn)
PY

# 回念：脚本引用必须带当前版本号（否则又是「文件更新了、浏览器看旧的」）
grep -q "report.js?v=$VER" naming-report-site/share.html || { echo "share.html 的 report.js 没带版本 $VER"; exit 1; }

# 回念：站点根页必须写着这个版本，且写着「只读报告站」
grep -q "engine-placeholder-never" naming-report-site/index.html && true
grep -q "$VER" naming-report-site/index.html || { echo "站点根页里找不到版本 $VER"; exit 1; }
grep -q "只读报告站" naming-report-site/index.html || { echo "站点根页不像说明页（可能又被生成页覆盖）"; exit 1; }

# P66：站里只该有「一个说明页 + 一个只读页」。早期 demo 快照冻结在旧口径、又没人链，
# 被人翻到会当成现在的产品——已整体删除。这里设个守卫，谁再往里放就直接报错。
[ -d naming-report-site/reports ] && { echo "站点里又出现 reports/ 目录：那批孤儿 demo 页已按 P66 删除，别再放回来"; exit 1; }
EXTRA=$(ls naming-report-site | grep -v -E '^(index\.html|share\.html|caliber\.html|caliber_cases\.html|cred\.html|changelog\.html|num_audit\.html|pits\.html|dial_syll\.html|wx_basis\.html|read_shape\.html|tie\.html|qr\.js|qr_tables\.js|report\.js|app\.js|data\.js|kernel\.js|README\.md)$' || true)
[ -n "$EXTRA" ] && { echo "站点根目录出现预期外文件：$EXTRA"; exit 1; }

# 站内引用的本地文件必须真实存在（防止某个脚本被改名后线上 404）
for f in $(grep -oh -E '(src|href)="[^"#:?]+"' naming-report-site/index.html naming-report-site/share.html \
           | sed -E 's/.*="//; s/"$//' | sort -u); do
  # 用 -e 不用 -f：说明页有个 href="./" 指向站点根（目录），用 -f 会把目录判成缺失。
  [ -e "naming-report-site/$f" ] || { echo "站内引用了不存在的文件：$f"; exit 1; }
done

echo "同步完成：report.js app.js data.js share.html caliber.html caliber_cases.html cred.html changelog.html num_audit.html pits.html dial_syll.html wx_basis.html read_shape.html tie.html qr.js qr_tables.js + 说明页(index.html, v$VER)"
echo "生成器 web/index.html 未同步（它不该出现在线上）。"
