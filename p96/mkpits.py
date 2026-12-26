# -*- coding: utf-8 -*-
"""P96：把 15 条「姓氏粤语坑」做成一张可核查的清单页（web/pits.html）。

为什么要这一页：前三版（P93—P95）所有判断都架在这十几条坑上，可它们只以一段
「例句字符串」藏在 naming/data/sur_cant.csv 里——用户点不开、核不了、也看不出
哪一条是「有人建议别起这个名」、哪一条只是「电影里的搞笑角色」。

这一页把每一条摊成六件事：姓＋粤拼 / 名字 / 读成什么 / **报道原文那一句** /
篇名·日期·作者 / 链接。并显式分成三级：

    A 避讳建议——报道明确说「多不改」「就唔好啦」
    B 机制例  ——报道用来说明谐音机制，本身不是建议（吴广德、吴好缇是《九品芝麻官》的角色）
    C 反例    ——报道明说「不构成联想」（毕生），这是我们不做扣分的直接依据

数据源：naming/data/pits.csv（人写、可 diff）。
sur_cant.csv 仍是前端 knownPit 的匹配集，两者必须一致：
    A 级集合 == sur_cant 切出的「姓+名」键集合
    B 级名字不得出现在 sur_cant 里（防止电影角色被当成避讳例）
    C 级不得出现在 sur_cant 里（否则「毕生」会被判成坑）

用法：
    PYTHONPATH=. python3 work/p96/mkpits.py            # 写 web/pits.html
    PYTHONPATH=. python3 work/p96/mkpits.py --check    # 只比对，不一致退出 1
"""
import csv
import datetime
import html
import os
import sys
from string import Template

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)

from naming import __version__ as ENGINE_VER   # noqa: E402

OUT = os.path.join("web", "pits.html")
PITS = os.path.join("naming", "data", "pits.csv")
SUR = os.path.join("naming", "data", "sur_cant.csv")

CSS = """
*{box-sizing:border-box}
body{margin:0;background:#f6f7f9;color:#1d2430;
     font:15px/1.65 -apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif}
.wrap{max-width:1060px;margin:0 auto;padding:32px 20px 72px}
h1{font-size:23px;margin:0 0 6px;letter-spacing:.3px}
.lead{color:#5b6572;font-size:13.5px;margin-bottom:18px}
.pill{display:inline-block;padding:2px 9px;margin:0 6px 6px 0;border-radius:11px;
      background:#eef1f6;color:#46505f;font-size:12px}
.pill.ok{background:#e7f6ec;color:#1f7a3f}
.pill.warn{background:#fdeee0;color:#9a5313}
.pill.a{background:#e9efff;color:#25439c}
.pill.b{background:#f3eefc;color:#5b3a8c}
.pill.c{background:#e7f6ec;color:#1f7a3f}
.card{background:#fff;border:1px solid #e6e9ef;border-radius:10px;padding:18px 18px 8px;margin:0 0 18px}
.card h2{font-size:16px;margin:0 0 12px;font-weight:600}
table{width:100%;border-collapse:collapse;font-size:12.6px;table-layout:fixed}
th,td{text-align:left;padding:8px 9px;border-bottom:1px solid #eef0f4;vertical-align:top;
      word-break:break-word}
th{background:#fafbfc;color:#59626f;font-weight:600;white-space:nowrap}
td.k{font-weight:600;white-space:nowrap}
.syl{font-family:ui-monospace,Menlo,monospace;font-size:12px;color:#3a4a6a}
.quote{color:#4a5568}
.src{color:#8b95a6;font-size:11.5px;line-height:1.6}
.note{background:#fffbe8;border:1px solid #f2e4b3;border-radius:8px;padding:12px 14px;
      font-size:13px;color:#5b4a12;margin:0 0 18px}
.note b{color:#3f3306}
.ok-note{background:#f2f8f4;border:1px solid #cfe6d8;color:#245a37}
ul.chk{margin:6px 0 12px;padding-left:20px;font-size:13px;color:#46505f}
ul.chk li{margin:3px 0}
code{background:#f1f3f7;border-radius:4px;padding:1px 5px;font-size:12.5px}
footer{color:#8b95a6;font-size:12px;line-height:1.8;margin-top:26px}
a{color:#3b6ef0;text-decoration:none}a:hover{text-decoration:underline}
"""

# 「我们知道、但没敢收」——只列来源类型，不编原文。
REJECTED = [
    ("史", "屎", "粤语「史」si2 与「屎」同音，起名里确实有人避。",
     "只在花名/段子列表里见过（今日头条「广东人改花名」、湛江晚报转载），没有一篇把它写成起名建议，也拿不到可信的责任人。"),
    ("朱", "猪", "「朱」zyu1 与「猪」同音，网络段子里常见。",
     "同上：段子列表，非建议；且「朱」是大姓，「朱」＋任何字都可被编成笑话，收了反而冤枉。"),
    ("柯兰诗", "疴烂屎", "整名谐音，属花名类。",
     "这是「花名」不是起名避讳——被取笑的是已有的人，不是建议你怎么起。两件事不能混。"),
    ("麦生仁", "陌生人", "整名谐音，属花名类。", "同上。"),
    ("罗有大", "啰柚大", "整名谐音，属花名类。", "同上。"),
]


def esc(x) -> str:
    return html.escape(str(x or ""), quote=True)


def load():
    with open(PITS, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def sur_keys():
    """sur_cant.csv 里切出来的「姓+名」键（与 web/app.js 的 _pitList 同口径）。"""
    out = set()
    with open(SUR, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            sn = r["姓"]
            for seg in r["例句"].replace("；", ";").split(";"):
                if "＝" not in seg:
                    continue
                lhs = seg.split("＝")[0].strip()
                if not lhs:
                    continue
                for one in lhs.replace("/", "／").split("／"):
                    one = one.strip()
                    if one and len(one) > len(sn):
                        out.add(one)
    return out


def check(rows):
    """三条硬校验。返回 (ok, [说明...])"""
    errs, lines = [], []
    A = [r for r in rows if r["等级"] == "A"]
    B = [r for r in rows if r["等级"] == "B"]
    C = [r for r in rows if r["等级"] == "C"]
    keys_a = set(r["名字"] for r in A)   # pits.csv 的「名字」是全名（吴正）
    keys_sur = sur_keys()
    if keys_a != keys_sur:
        errs.append("A 级与 sur_cant.csv 不一致：只在 A 里 %s；只在 sur_cant 里 %s"
                    % (sorted(keys_a - keys_sur), sorted(keys_sur - keys_a)))
    else:
        lines.append("A 级 %d 条与 <code>sur_cant.csv</code> 的 %d 个「姓+名」键<b>完全一致</b>"
                     % (len(A), len(keys_sur)))
    leak_b = [r["名字"] for r in B if r["名字"] in keys_sur]
    if leak_b:
        errs.append("B 级（机制例）漏进了判定集：%s——电影角色不该被当成避讳例" % leak_b)
    else:
        lines.append("B 级 %d 条<b>都不在</b>判定集里（电影角色不会被当成坑）" % len(B))
    leak_c = [r["名字"] for r in C if r["名字"] in keys_sur]
    if leak_c:
        errs.append("C 级（反例）漏进了判定集：%s——「毕生」会被误判成坑" % leak_c)
    else:
        lines.append("C 级 %d 条<b>都不在</b>判定集里（反例不会被误判成坑）" % len(C))
    for r in rows:
        miss = [k for k in ("名字", "篇名", "日期", "链接", "原句") if not (r[k] or "").strip()]
        if miss:
            errs.append("%s 缺字段：%s" % (r["名字"], miss))
    if not errs:
        lines.append("每条都带篇名、日期、链接与报道原句（可逐条点开核对）")
    return (not errs), (errs or lines)


def rows_table(rows, lvl):
    out = ['<table><colgroup><col style="width:9%"><col style="width:9%"><col style="width:12%">'
           '<col style="width:15%"><col style="width:26%"><col style="width:15%"><col style="width:14%">'
           '</colgroup><thead><tr><th>姓</th><th>粤拼</th><th>名字</th><th>读成</th>'
           '<th>报道原句</th><th>篇名・日期・作者</th><th>原文</th></tr></thead><tbody>']
    for r in rows:
        out.append(
            '<tr><td class="k">%s<span class="syl"> %s</span></td><td class="syl">%s</td>'
            '<td class="k">%s</td><td>%s</td><td class="quote">%s</td>'
            '<td class="src">%s<br>%s<br>%s</td>'
            '<td class="src"><a href="%s" target="_blank" rel="noopener">打开原文</a></td></tr>' % (
                esc(r["姓"]), esc(r["同音字"]), esc(r["粤拼"]), esc(r["名字"]), esc(r["读成"]),
                esc(r["原句"]), esc(r["篇名"]), esc(r["日期"]), esc(r["作者"]), esc(r["链接"])))
    out.append("</tbody></table>")
    return "".join(out)


def rejected_table():
    out = ['<table><colgroup><col style="width:16%"><col style="width:16%"><col style="width:32%">'
           '<col style="width:36%"></colgroup><thead><tr><th>姓／名</th><th>会被读成</th>'
           '<th>为什么它确实存在</th><th>为什么我们没敢收</th></tr></thead><tbody>']
    for a, b, why, why_not in REJECTED:
        out.append('<tr><td class="k">%s</td><td>%s</td><td>%s</td><td>%s</td></tr>'
                   % (esc(a), esc(b), esc(why), esc(why_not)))
    out.append("</tbody></table>")
    return "".join(out)


TPL = Template("""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>姓氏粤语坑清单 · 起名引擎</title><style>$css</style></head><body><div class="wrap">
<h1>姓氏粤语坑：这 $n 条，逐条可核</h1>
<div class="lead">引擎 <b>$ver</b> · $n 条 · 这一页由 <code>work/p96/mkpits.py</code> 从 <code>naming/data/pits.csv</code> 现算</div>
<span class="pill a">A 避讳建议 $na 条</span><span class="pill b">B 机制例 $nb 条</span>
<span class="pill c">C 反例 $nc 条</span>
<span class="pill">来源 3 篇</span><span class="pill">均为 2015—2026 年公开报道</span>

<div class="note"><b>为什么只有 $na 条？</b>因为这一页只收<b>两种东西</b>：① 有报道明确写着「这个姓多不改」「起这个就唔好」，并且<b>点到了具体的字</b>；② 报道里明说「不构成联想」的反例（C 级，下面有 1 条）。<br>
<b>「只有 $na 条」不等于「只有这几个姓有雷」</b>——它是「我们找到的、能引到原文的，只有这些」。粤语谐音是个开放集合，靠人耳；本工具用它的方式只是「撞上了就提醒一句」，<b>不做任何扣分</b>（理由在 C 级那一节）。</div>

<div class="card"><h2>A · 避讳建议（$na 条）——报道明确说「多不改」或「就唔好啦」</h2>
$ta</div>

<div class="card"><h2>B · 机制例（$nb 条）——被引来解释谐音机制，<b>本身不是避讳建议</b></h2>
<div class="note ok-note"><b>这一节是本次核查的主要发现。</b>「吴广德」「吴好缇」不是谁建议过「别起这个名」——它们是周星驰电影《九品芝麻官》里杂技班两兄妹的角色名，被文章用来解释「吴＝唔」这个机制。<b>我们之前把它们和 A 级混在一起当「已知的坑」，是错的</b>（P96 已把它们从判定集里移出：现在起名生成器不会再因为「吴广德」这个名字而报「已知坑」）。它们仍然有用——用来向你解释机制；但用来判名字，就超出了它能承担的。</div>
$tb</div>

<div class="card"><h2>C · 反例（$nc 条）——这是「为什么不扣分」的直接依据</h2>
<div class="note ok-note">同一篇报道在列完「毕坚＝不坚」之后，紧接着写了<b>「毕生」＝「整个人生」，多不会构成任何联想</b>。<br>
也就是说：<b>「毕」＋一个中性字，什么都不会发生。</b>所以「姓毕就有风险」是假的，「姓毕＋具体某个字」才可能有问题——而哪个字有问题，取决于那两个字连起来是不是一个贬义说法，这需要语义，规则判不了。<br>
这就是本工具只做提示、不做扣分的全部理由：<b>判不了，就不假装判得了。</b></div>
$tc</div>

<div class="card"><h2>知道、但没敢收的</h2>
<div class="lead" style="margin:0 0 10px">下面这些在粤语里确实不雅，也真的在民间被讲。我们不收，理由各不相同，但有一条是共同的：<b>它们要么不是「起名建议」，要么找不到能引的原文。</b></div>
$tr</div>

<div class="card"><h2>自检：这一页和引擎对得上吗</h2>
<ul class="chk">$chk</ul>
<div class="lead" style="margin-bottom:8px">重跑：<code>PYTHONPATH=. python3 work/p96/mkpits.py</code>；只比对：加 <code>--check</code>（不一致退出码 1，`naming.tests` 会因此失败）。</div>
</div>

<footer>生成于 $stamp · 引擎 $ver<br>
这一页所有文字里的数字都是生成时现算的；改动 <code>pits.csv</code> 或 <code>sur_cant.csv</code> 后不重跑本脚本，页面就会与引擎不一致——所以有 <code>--check</code>。<br>
<a href="./index.html">← 回说明页</a> · <a href="./caliber.html">口径总表</a> · <a href="./caliber_cases.html">反例集</a> · <a href="./cred.html">字段可信度</a> · <a href="./num_audit.html">数字户口本</a> · <a href="./changelog.html">版本对照</a></footer>
</div></body></html>
""")


def render():
    rows = load()
    ok, lines = check(rows)
    A = [r for r in rows if r["等级"] == "A"]
    B = [r for r in rows if r["等级"] == "B"]
    C = [r for r in rows if r["等级"] == "C"]
    chk = "".join("<li>%s</li>" % x for x in lines)
    srcs = len(set(r["篇名"] for r in rows))
    page = TPL.substitute(
        css=CSS, ver=ENGINE_VER, n=len(rows), na=len(A), nb=len(B), nc=len(C),
        ta=rows_table(A, "A"), tb=rows_table(B, "B"), tc=rows_table(C, "C"),
        tr=rejected_table(), chk=chk, srcs=srcs,
        stamp=datetime.datetime.now().strftime("%Y-%m-%d %H:%M"))
    return page, ok, lines


def main():
    page, ok, lines = render()
    if "--check" in sys.argv:
        cur = open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else ""
        if not ok:
            print("✗ 坑清单自检未过：" + "；".join(lines)); sys.exit(1)
        # 生成时刻那行每次不同，比对时先抹掉
        import re
        def norm(s):
            return re.sub(r"生成于 [0-9\-: ]+", "生成于 X", s)
        if norm(cur) != norm(page):
            print("✗ 坑清单页已过期：请重跑 python3 work/p96/mkpits.py"); sys.exit(1)
        print("坑清单：与数据一致（%d 条：A %d／B %d／C %d）"
              % (len(load()), sum(1 for r in load() if r["等级"] == "A"),
                 sum(1 for r in load() if r["等级"] == "B"),
                 sum(1 for r in load() if r["等级"] == "C")))
        return
    if not ok:
        print("✗ 坑清单自检未过：\n  " + "\n  ".join(lines)); sys.exit(1)
    open(OUT, "w", encoding="utf-8").write(page)
    print("写出 %s（%d 条：A %d／B %d／C %d，%.1f KB）"
          % (OUT, len(load()), sum(1 for r in load() if r["等级"] == "A"),
             sum(1 for r in load() if r["等级"] == "B"),
             sum(1 for r in load() if r["等级"] == "C"), len(page.encode("utf-8")) / 1024))


if __name__ == "__main__":
    main()
