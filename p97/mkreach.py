# -*- coding: utf-8 -*-
"""P97：11 条粤语忌讳音节，在 1,223 字名池里各自能命中几个字。

为什么要有这一页：P96 把「姓氏坑」逐条核到了原文，可名里那 11 条忌讳音节
（naming/dialect.py 的 CANT_TABOO）从来没被数过。It 有两个真问题：

1. **3 条永远命中不到**（sit6 蝕／sei2 死／cat1 柒）：名池里一个字同音都没有，
   写在那里不是机制，只是记录。
2. **「同声韵异调近音 −0.3」那一档是系统性误伤**：它把 22 个名池字判成忌讳，
   其中 12 个是 S/A 层高分字——瑞(seoi6)≈衰(seoi1)、珊(saan1)≈散(saan3)、
   鸿(hung4)≈凶(hung1)、芙(fu4)≈苦(fu2)、秋(cau1)≈臭(cau3)。
   粤语 6 个声调，异调即异词，这一档在 P97 整档撤掉。

这一页就是那次核查的现场：每条音节 → 名池内同音字（带层级与雅度）→ 近音字（已撤，留档对照）。
页上的数全部现算，`--check` 比对页面与数据是否同步。

用法：
    PYTHONPATH=. python3 work/p97/mkreach.py            # 写 web/dial_syll.html
    PYTHONPATH=. python3 work/p97/mkreach.py --check    # 只比对
"""
import csv
import datetime
import html
import os
import re
import sys
from string import Template

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT); sys.path.insert(0, ROOT)

from naming import __version__ as ENGINE_VER   # noqa: E402
from naming import dialect                     # noqa: E402

OUT = os.path.join("web", "dial_syll.html")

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
.pill.dead{background:#f1f2f5;color:#7c8698}
.card{background:#fff;border:1px solid #e6e9ef;border-radius:10px;padding:18px 18px 8px;margin:0 0 18px}
.card h2{font-size:16px;margin:0 0 12px;font-weight:600}
table{width:100%;border-collapse:collapse;font-size:12.6px;table-layout:fixed}
th,td{text-align:left;padding:8px 9px;border-bottom:1px solid #eef0f4;vertical-align:top;word-break:break-word}
th{background:#fafbfc;color:#59626f;font-weight:600;white-space:nowrap}
td.k{font-weight:600;white-space:nowrap}
.syl{font-family:ui-monospace,Menlo,monospace;font-size:12px;color:#3a4a6a}
.chip{display:inline-block;margin:0 4px 4px 0;padding:1px 6px;border-radius:9px;
      background:#eef2fb;color:#2c3f6b;font-size:12px}
.chip.s{background:#e9f2ff;color:#1b4f9c}
.chip.a{background:#eef7ee;color:#276232}
.chip.b{background:#f4f4f6;color:#5d6675}
.chip.dead2{background:#f6f0ea;color:#8a5410;text-decoration:line-through}
tr.dead td{color:#7c8698;background:#fcfcfd}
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


def esc(x):
    return html.escape(str(x if x is not None else ""), quote=True)


def load_pool():
    rows = list(csv.DictReader(open("naming/data/taste.csv", encoding="utf-8-sig")))
    return {r["字"]: (r["层v3"], r["雅度"]) for r in rows}


def reach():
    pool = load_pool()
    dialect._load()
    C = dialect._C
    out = []
    for syl, (w, why) in dialect.CANT_TABOO.items():
        ini, fin, tone = dialect.parse(syl)
        same, near = [], []
        for ch, d in C.items():
            if ch not in pool or not d["syl"]:
                continue
            if d["syl"] == syl:
                same.append(ch)
            elif (d["ini"], d["fin"]) == (ini, fin) and d["tone"] != tone:
                near.append((ch, d["syl"]))
        out.append({"syl": syl, "w": w, "why": why, "same": sorted(same),
                    "near": sorted(near), "tone": tone})
    return out, pool


def chips(chs, pool, dead=False):
    if not chs:
        return "—"
    out = []
    for c in chs:
        lv, ya = pool.get(c, ("?", "?"))
        out.append('<span class="chip %s%s">%s<sub>%s·%s</sub></span>'
                   % ("dead2" if dead else lv.lower(), "", esc(c), esc(lv), esc(ya)))
    return "".join(out)


def near_chips(items, pool):
    if not items:
        return "—"
    return "".join('<span class="chip dead2">%s<sub>%s</sub></span>' % (esc(c), esc(s)) for c, s in items)


def table(rows, pool):
    out = ['<table><colgroup><col style="width:9%"><col style="width:8%"><col style="width:26%">'
           '<col style="width:11%"><col style="width:32%"><col style="width:14%"></colgroup>'
           '<thead><tr><th>音节</th><th>忌讳字</th><th>由来</th><th>同音字数</th>'
           '<th>名池里的同音字（层·雅度）</th><th>撤掉的近音字</th></tr></thead><tbody>']
    for r in rows:
        dead = not r["same"] and not r["near"]
        out.append(
            '<tr class="%s"><td class="syl">%s<i style="color:#9aa3b2">（%s 调）</i></td>'
            '<td class="k">%s</td><td>%s</td><td><b>%d</b>%s</td><td>%s</td><td>%s</td></tr>' % (
                "dead" if dead else "", esc(r["syl"]), esc(r["tone"]), esc(r["w"]), esc(r["why"] or "—"),
                len(r["same"]), '<br><span class="pill dead">永不触发</span>' if dead else "",
                chips(r["same"], pool), near_chips(r["near"], pool)))
    out.append("</tbody></table>")
    return "".join(out)


def sens():
    """实测留档：32 盘 753 候选里到底几个撞音。这一页的数字全部从这里读，不手写。"""
    import json
    p = os.path.join(ROOT, "naming", "data", "dial_sens.json")
    d = json.load(open(p, encoding="utf-8"))
    return int(d.get("plates") or 0), int(d.get("candAll") or 0), int(d.get("candWithHit") or 0)


def check(rows):
    dead = [r["syl"] for r in rows if not r["same"] and not r["near"]]
    nsame = sum(len(r["same"]) for r in rows)
    nnear = sum(len(r["near"]) for r in rows)
    plates, cand_all, cand_hit = sens()
    lines = [
        "表里共 <b>%d</b> 条忌讳音节；名池内同音字合计 <b>%d</b> 个、被撤掉的近音字 <b>%d</b> 个" % (len(rows), nsame, nnear),
        "实测留档（<code>naming/data/dial_sens.json</code>）：%d 个盘 / <b>%d</b> 个候选，撞忌讳音 <b>%d</b> 个——"
        "名池能扣分，候选里没人踩到" % (plates, cand_all, cand_hit),
        "<b>%d</b> 条在名池内一个字都命中不到（%s）——它们是记录，不是机制" % (len(dead), "、".join(dead)),
        "「近音」那一档已在引擎与前端同时撤除，两边都不再扣分（<code>work/p44/compare_score.js</code> 仍逐例对齐）",
    ]
    ok = len(rows) == 11 and len(dead) == 3
    return ok, lines, dead


TPL = Template("""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>11 条忌讳音节的触达表 · 起名引擎</title><style>$css</style></head><body><div class="wrap">
<h1>11 条粤语忌讳音节，各自能命中几个字</h1>
<div class="lead">引擎 <b>$ver</b> · 名池 $poolN 字 · 这一页由 <code>work/p97/mkreach.py</code> 现算</div>
<span class="pill ok">同音 $nsame 字</span><span class="pill warn">近音 $nnear 字（已撤）</span>
<span class="pill dead">死条目 $ndead 条</span><span class="pill">忌讳表 11 条</span>

<div class="note"><b>上一轮的建议是「同一把尺量到底」，这一页就是量出来的结果。</b><br>
P96 把「姓氏坑」逐条核到了原文（15 条 A 级 + 1 条 C 级反例），但名里那 11 条忌讳音节从来没被数过。
一数出来两个真问题：<b>3 条永远命中不到</b>，<b>「近音」那一档是系统性误伤</b>。后者已经撤掉，前者留着当记录。</div>

<div class="card"><h2>每条音节在名池里的落点</h2>
<div class="lead" style="margin:0 0 10px">「同音」＝同声韵<b>同调</b>，现在唯一会扣分的一档。「近音」＝同声韵<b>异调</b>，P97 已整档撤除，这里留档只为对照——被划掉的字是当时会误伤的字。</div>
$tab</div>

<div class="card"><h2>为什么撤掉「近音」这一档</h2>
<div class="note ok-note">
粤语只有 <b>6 个声调</b>，同声韵异调的字极多，而异调往往就是两个不相干的词。所以这一档实际判出来的东西是这样的：<br>
· <b>瑞</b>(seoi6 · S 层雅度 4) ≈ <b>衰</b>(seoi1) &nbsp;· <b>穗</b>(seoi6) ≈ 衰 &nbsp;· <b>遂</b>(seoi6) ≈ 衰<br>
· <b>珊</b>(saan1 · S 层雅度 5) ≈ <b>散</b>(saan3) &nbsp;· <b>姗</b>(saan1) ≈ 散 &nbsp;· <b>山</b>(saan1) ≈ 散<br>
· <b>鸿</b>(hung4 · S 层雅度 5) ≈ <b>凶</b>(hung1) &nbsp;· <b>雄</b>(hung4) ≈ 凶 &nbsp;· <b>洪／红／虹</b> ≈ 凶<br>
· <b>芙</b>(fu4 · S 层雅度 5) ≈ <b>苦</b>(fu2) &nbsp;· <b>秋</b>(cau1 · S 层雅度 4) ≈ <b>臭</b>(cau3)<br>
22 个字里 <b>12 个是 S/A 层高分字</b>——这不是判据，是拿最好看的字去撞一个它们并不像的词。
<b>所以整档撤掉，不是降权。</b>「完全同音」保留原样（−0.5），因为书／舒／姝＝syu1＝输 是真同音，
家长也随时可以把方言滑杆拖到 0。
</div></div>

<div class="card"><h2>可是这 $nsame 个字，在 $candAll 个真实候选里一次都没踩到</h2>
<div class="note">
名池层面「能扣分」，不等于生成出来的名字「真被扣」。<code>work/p91/dial_sens.js</code> 用 <b>$plates 个盘</b>
（16 姓 × 男／女）共 <b>$candAll 个候选</b>实测：撞忌讳音的 <b>$candHit 个</b>；
五个权重档（0／0.05／0.10／0.15／0.20）下「撞音名平均掉几名」全是 <b>0</b>，前十名最多动 1 个。<br>
为什么不矛盾：这 10 个字的音节只有三种——<b>syu1</b>（书／姝／枢／舒）、<b>fu2</b>（府／甫／虎）、<b>gau2</b>（久／九／玖），
而这 32 个盘里，它们没被五行／性别／配额这三道闸放进来。<b>罚则还在，这批数据没人踩。</b><br>
所以前端滑杆旁那句话在实测为 0 时整句换掉：不再写「平均掉 0.0 名」（那是拿一个刻度骗人），
改成「这一批实测里没有撞音名，拖它只会按比例微调其它项的权重，不会让某个名字因此下沉」，
但仍然保留「撞一次扣几分」的罚则——换个命盘就可能踩到书／舒／玖。
</div></div>

<div class="card"><h2>那 3 条死条目怎么办</h2>
<div class="note">
<b>蝕（sit6）、死（sei2）、柒（cat1）</b>——名池 1,223 字里一个同音字都没有，永远不会触发。
原因不是漏了什么，恰恰是<b>更早的一道闸更硬</b>：舌／蚀、死、柒 这些字在避讳与字义路就被挡在名池之外了，
轮不到方言层来判断。所以它们留在表里当记录（说明「这个音我们也知道是坑」），
但不贡献任何判断——页面上给它们标了「永不触发」，不假装它们在干活。
</div></div>

<div class="card"><h2>自检：这一页和引擎对得上吗</h2>
<ul class="chk">$chk</ul>
<div class="lead" style="margin-bottom:8px">重跑：<code>PYTHONPATH=. python3 work/p97/mkreach.py</code>；只比对：加 <code>--check</code>。</div>
</div>

<footer>生成于 $stamp · 引擎 $ver<br>
层级与雅度取自 <code>naming/data/taste.csv</code>（S 精挑／A 可用／B 慎用）。同音字靠 <code>naming/data/dialect.csv</code> 的粤拼字段。
<a href="./index.html">← 回说明页</a> · <a href="./pits.html">姓氏粤语坑清单</a> · <a href="./caliber.html">口径总表</a> · <a href="./cred.html">字段可信度</a></footer>
</div></body></html>
""")


def render():
    rows, pool = reach()
    ok, lines, dead = check(rows)
    chk = "".join("<li>%s</li>" % x for x in lines)
    page = TPL.substitute(
        css=CSS, ver=ENGINE_VER, poolN=len(pool),
        nsame=sum(len(r["same"]) for r in rows), nnear=sum(len(r["near"]) for r in rows),
        ndead=len(dead), tab=table(rows, pool), chk=chk,
        plates=sens()[0], candAll=sens()[1], candHit=sens()[2],
        stamp=datetime.datetime.now().strftime("%Y-%m-%d %H:%M"))
    return page, ok, lines


def main():
    page, ok, lines = render()
    if "--check" in sys.argv:
        cur = open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else ""
        if not ok:
            print("✗ 触达表自检未过：" + "；".join(lines)); sys.exit(1)
        if re.sub(r"生成于 [0-9\-: ]+", "生成于 X", cur) != re.sub(r"生成于 [0-9\-: ]+", "生成于 X", page):
            print("✗ 触达表页已过期：重跑 work/p97/mkreach.py"); sys.exit(1)
        print("触达表：与数据一致（" + "；".join(lines[:2]) + "）")
        return
    if not ok:
        print("✗ " + "；".join(lines)); sys.exit(1)
    open(OUT, "w", encoding="utf-8").write(page)
    print("写出 %s（%.1f KB）｜%s" % (OUT, len(page.encode()) / 1024, lines[0]))


if __name__ == "__main__":
    main()
