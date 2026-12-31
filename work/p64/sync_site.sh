#!/bin/sh
# P64/P65：往只读站（naming-report-site）同步文件的唯一正确姿势。
# 教训一（P64）：手动 `cp web/index.html naming-report-site/` 会把站点根的「说明页」覆盖成生成页，
#                而线上没有 Pyodide → 根地址又变回转圈页。index.html 只从 web/_landing.html 来。
# 教训四（P138）：kernel.js 一度漏在 cp 列表外，站上留着一份 3 KB 旧薄壳，
#                两端比对时永远差一个 sha。它必须和 app.js/data.js 一起同步。
# 教训二（P65）：版本号不许手写。这里把 naming/__init__.py 的 __version__ 填进说明页页脚，
#                填完还会回念一次，没填上就直接报错退出。
set -e
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"

VER=$(python3 -c "import re;print(re.search(r'__version__ = \"([^\"]+)\"', open('naming/__init__.py').read()).group(1))")
[ -n "$VER" ] || { echo "读不到 naming.__version__"; exit 1; }

# P151 教训五：py_src.json（970KB 的 Python 源码包）曾经不在这一行里，于是站点和 tag 里都没有它，
#             线上 fetch 它拿到 jsDelivr 的「Couldn't find the requested file」，前端 .json() 直接炸，
#             页面报「内核已下载，但装源码这一步失败」。它是运行必需件，必须跟着 kernel.js 一起同步。
cp web/py_src.json naming-report-site/
# P152：排盘速览（纯 JS 历法）四件套 + 入口
cp web/lunar.js web/jieqi_table.js web/lunar_table.js web/bazi_js.js web/quick.js naming-report-site/
for f in lunar.js jieqi_table.js lunar_table.js bazi_js.js quick.js; do
  [ -s "naming-report-site/$f" ] || { echo "站点缺少 $f"; exit 1; }
done
cp web/index.html web/report.js web/app.js web/data.js web/kernel.js web/nameeval.js web/share.html web/caliber.html web/caliber_cases.html web/cred.html web/changelog.html web/num_audit.html web/pits.html web/dial_syll.html web/wx_basis.html web/read_shape.html web/tie.html web/qr.js web/qr_tables.js web/ya_names.js naming-report-site/
# P180：内核的两个小文件（python_stdlib.zip 2.29MB + tzdata.whl 0.65MB）随站点同源发出。
#       线上原先只有公网镜像一条路，npmmirror 的 .zip 已被 CORS 拒，冷缓存访客会长时间转圈。
mkdir -p naming-report-site/pyhost
cp -f web/pyhost/python_stdlib.zip web/pyhost/tzdata-2024.1-py2.py3-none-any.whl naming-report-site/pyhost/
# P180 第二刀：pyhost 要能当 indexURL 用，所以除了 stdlib/whl，还得有核心四件
cp -f web/lib/pyodide/pyodide.js web/lib/pyodide/pyodide.asm.js web/lib/pyodide/pyodide.asm.wasm web/lib/pyodide/pyodide-lock.json naming-report-site/pyhost/
for f in pyodide.js pyodide.asm.js pyodide.asm.wasm pyodide-lock.json; do
  [ -s "naming-report-site/pyhost/$f" ] || { echo "pyhost 缺 $f（站内内核起不来）"; exit 1; }
done

[ -s naming-report-site/pyhost/python_stdlib.zip ] || { echo "pyhost 缺 python_stdlib.zip"; exit 1; }
[ -s naming-report-site/pyhost/tzdata-2024.1-py2.py3-none-any.whl ] || { echo "pyhost 缺 tzdata whl"; exit 1; }

python3 - "$VER" <<'PY'
import sys
ver = sys.argv[1]
src = open("web/_landing.html", encoding="utf-8").read()
out = src.replace("__ENGINE_VER__", ver)
if "__ENGINE_VER__" in out:
    raise SystemExit("说明页里还剩未替换的 __ENGINE_VER__ 占位")
# P145：根 index.html 从此是**生成器**（用户要能在线填姓氏就生成），
# 说明页挪到 about.html，并且它自己的「回首页」链接指向 ./ 。
open("naming-report-site/about.html", "w", encoding="utf-8").write(out)
print("说明页已写入 about.html（生成器占根）：", ver)

# P70 教训三：share.html 里写死了 <script src="report.js?v=31">，缓存键永远是 31，
# 于是 Pages 上文件更新了、浏览器还是拿旧 JS，报告看着「没改」。
# 以后每次同步都把脚本的 ?v= 换成当前引擎版本，缓存键跟着版本走。
import re
for fn in ("share.html", "index.html", "about.html"):
    path = "naming-report-site/" + fn
    h = open(path, encoding="utf-8").read()
    h2 = re.sub(r'(src|href)="(report|app|data)\.js(\?v=[^"]*)?"',
                lambda m: '%s="%s.js?v=%s"' % (m.group(1), m.group(2), ver), h)
    # P131：share.html/index.html 改成「加载器 + 缓存键」写法后，版本号在字符串里，
    # 不是 src="..." 的形式，上面那条正则抓不到。这里单独把 report.js?v= 换成当前版本，
    # 否则缓存键永远停在上一次的号上（P70 踩过）。
    # P183：缓存键扩到全部 7 个脚本（quick/data/nameeval/ya_names/app/report/kernel），
    # 漏掉的 ya_names.js 曾被边缘缓存钉在上一版，桌面 313、手机 305。
    h2 = re.sub(r'(quick|data|nameeval|ya_names|app|report|kernel)\.js\?v=[0-9.]+',
                lambda m: '%s.js?v=%s' % (m.group(1), ver), h2)
    if h2 != h:
        open(path, "w", encoding="utf-8").write(h2)
        print("脚本缓存键已更新：", fn)
PY

# P183：源文件也一起改 —— 否则 web/share.html 的 ?v= 停在旧号，check_site_tag 永远报「本地与 tag 不一致」
python3 - "$VER" <<'PY2'
import re, sys
ver = sys.argv[1]
for fn in ("web/share.html", "web/index.html"):
    h = open(fn, encoding="utf-8").read()
    h2 = re.sub(r'(quick|data|nameeval|ya_names|app|report|kernel)\.js\?v=[0-9.]+',
                lambda m: '%s.js?v=%s' % (m.group(1), ver), h)
    if h2 != h:
        open(fn, "w", encoding="utf-8").write(h2)
        print("源文件缓存键已更新：", fn)
PY2

# 回念：脚本引用必须带当前版本号（否则又是「文件更新了、浏览器看旧的」）
[ -s naming-report-site/py_src.json ] || { echo "py_src.json 没进站点（线上会报装源码失败）"; exit 1; }
[ -s naming-report-site/ya_names.js ] || { echo "ya_names.js 没同步到站点（雅名库在线上会整个失效）"; exit 1; }
grep -q "report.js?v=$VER" naming-report-site/share.html || { echo "share.html 的 report.js 没带版本 $VER"; exit 1; }

# 回念：站点根页必须写着这个版本，且写着「只读报告站」
# 生成器的版本号是运行时从 data.js 的 meta.engine 读进 #verno 的，静态 HTML 里本就没有版本串，
# 所以这里查 data.js（构建时由 naming.__version__ 写入）——查 index.html 永远过不了。
grep -q "$VER" naming-report-site/data.js || { echo "data.js 里找不到版本 $VER（先跑 p11/export_web2.py）"; exit 1; }
# P145：根页必须是生成器（有姓氏输入框和生成按钮），不是说明页
grep -q 'id="surname"' naming-report-site/index.html || { echo "站点根页不是生成器（缺 #surname）"; exit 1; }
grep -q '按位定向五行' naming-report-site/index.html || { echo "站点根页不是新生成器（缺定向五行控件）"; exit 1; }
grep -q "关于这个站" naming-report-site/about.html || { echo "about.html 不像说明页"; exit 1; }
grep -q "$VER" naming-report-site/about.html || { echo "about.html 里找不到版本 $VER"; exit 1; }

# P66：站里只该有「一个说明页 + 一个只读页」。早期 demo 快照冻结在旧口径、又没人链，
# 被人翻到会当成现在的产品——已整体删除。这里设个守卫，谁再往里放就直接报错。
[ -d naming-report-site/reports ] && { echo "站点里又出现 reports/ 目录：那批孤儿 demo 页已按 P66 删除，别再放回来"; exit 1; }
EXTRA=$(ls naming-report-site | grep -v -E '^(index\.html|about\.html|share\.html|caliber\.html|caliber_cases\.html|cred\.html|changelog\.html|num_audit\.html|pits\.html|dial_syll\.html|wx_basis\.html|read_shape\.html|tie\.html|qr\.js|qr_tables\.js|ya_names\.js|report\.js|app\.js|data\.js|nameeval\.js|kernel\.js|py_src\.json|lunar\.js|jieqi_table\.js|lunar_table\.js|bazi_js\.js|quick\.js|pyhost|README\.md)$' || true)
[ -n "$EXTRA" ] && { echo "站点根目录出现预期外文件：$EXTRA"; exit 1; }

# 站内引用的本地文件必须真实存在（防止某个脚本被改名后线上 404）
# P131：页面改成「document.write 拼 script 标签」后，grep 会把拼标签的片段
# （src="' + B + f + '"）当成一个叫 ' 的文件。这里改用 python 解析：
# 只检查像文件名的引用，含引号/加号/空格的一律当作 JS 字符串跳过。
python3 - <<'PY2'
import os, re, sys
bad = []
for fn in ("index.html", "share.html", "about.html"):
    h = open("naming-report-site/" + fn, encoding="utf-8").read()
    for m in re.finditer(r'(?:src|href)="([^"]*)"', h):
        f = m.group(1)
        if not f or f.startswith(("http", "//", "#", ":=", "data:", "blob:", "mailto:")):
            continue
        if "${" in f or "{" in f:
            continue          # 模板字符串拼的 URL，不是真引用
        if re.search(r"['\"+<> ]", f):
            continue          # 拼出来的字符串，不是真引用
        path = f.split("#")[0].split("?")[0]
        if not path:
            continue
        if not os.path.exists("naming-report-site/" + path):
            bad.append((fn, f))
if bad:
    print("站内引用了不存在的文件：", bad)
    sys.exit(1)
PY2


# 回念：自托管那份必须与 lock 里的 sha256 对得上（对不上就是「下错了一个包」）
python3 - <<'PY3'
import hashlib
want = "ba5912f62fbfede2437bc535a3d48dd4a28eee190b988d2efa34da96b1020813"
got = hashlib.sha256(open("naming-report-site/pyhost/tzdata-2024.1-py2.py3-none-any.whl", "rb").read()).hexdigest()
if got != want:
    raise SystemExit("tzdata whl 的 sha256 对不上：%s != %s" % (got, want))
n = len(open("naming-report-site/pyhost/python_stdlib.zip", "rb").read())
if n != 2341872:
    raise SystemExit("python_stdlib.zip 大小不对：%d != 2341872" % n)
print("自托管内核文件校验通过：tzdata sha256 一致、stdlib 2,341,872 字节")
PY3

echo "同步完成：report.js app.js data.js share.html caliber.html caliber_cases.html cred.html changelog.html num_audit.html pits.html dial_syll.html wx_basis.html read_shape.html tie.html qr.js qr_tables.js ya_names.js + 说明页(index.html, v$VER)"
echo "站点根 index.html = 生成器（web/index.html 原样同步）；说明页 = about.html。"
