#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""P90：数字户口本——同一个数出现在多个页面，必须等于引擎现算值。

为什么单独做这一件事：
  P87—P89 三轮里反复踩同一个坑——数字在界面、出处在小字、理由在第 80 条。
  口径页早就有「无主数字」检查（naming/caliber.py），但它只管口径表那一张表；
  index 的胶囊、cred 的表格、报告正文都是手写数字，改数据不改文案就会两张嘴。

口径（宁可漏，不可误）：
  · 每个指标写清「怎么现算」＋「在各文件里的表述锚点」，抓到的数必须全部等于现算值；
  · 某个文件里没这句表述 → 跳过（不要求每页都写）；但整条锚点一个都没命中 → 报错，防止正则悄悄失效；
  · 不在本表里的数字不在这里管——它们的归属由 work/p90/num_audit.py 的裸数清单兜着。

用法：
  PYTHONPATH=. python3 work/p90/consistency.py           # 打印体检结果
  PYTHONPATH=. python3 work/p90/consistency.py --check   # 有差异就非 0 退出（自检用）
  PYTHONPATH=. python3 work/p90/consistency.py --write   # 同时写 work/p90/audit.md 与 web/num_audit.html
"""
import csv
import os
import re
import sys

from naming import caliber as CAL
from naming import duplication as DUP

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WEB = os.path.join(ROOT, "web")
FILES = ["index.html", "caliber.html", "caliber_cases.html", "cred.html", "changelog.html", "app.js", "report.js", "data.js"]


def _rows(name):
    with open(os.path.join(ROOT, "naming", "data", name), encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def _norm(s):
    return s.replace(",", "").strip()


def build():
    st = CAL.stats()
    n_dial = len(_rows("dialect.csv"))
    n_yin = len(_rows("yinyun.csv"))
    dual = _rows("yinyun_dual_check.csv")
    pool = st["pool"]
    items = []

    def add(key, label, val, pats, fmt=None, past=(), pair=False):
        items.append({"key": key, "label": label, "val": val,
                      "want": (fmt or (lambda v: str(v)))(val), "pats": pats,
                      "past": {str(x) for x in past}, "pair": pair})
        return items[-1]

    # past：页脚会写「字库 397 → 1,223」这种改动史，历史值不算错，但要标出来
    add("pool", "名池字数", pool, [r"字库\s*([\d,]+)", r"字库 <b>([\d,]+)</b>"], None, past=[397, 1223, 1286, 1294])
    add("S", "S 精挑层", st["S"], [r"精挑\s*([\d,]+)\s*字", r"精挑 <b>([\d,]+)</b>"], None, past=[374, 408])
    # 页脚改动史里留着 P11 时代的 804（当时 S 池 374），扩池后现算是 860，历史值放行
    add("sa", "S＋A 合计", st["sa"], [r"S＋A\s*([\d,]+)", r"S\+A\s*([\d,]+)"], None, past=[804])
    add("sem", "义类数", st["sem"], [r"([\d,]+)\s*个义类"], None, past=[233])
    add("genEx", "辈分备用表", st["genEx"], [r"辈分备用表\s*([\d,]+)\s*字"], None)
    # P166 补 29 个新字粤拼后是 3,632 行；页脚第 34 条记的是 P42 时代的 3,603，放行为历史值
    add("dialRows", "方言表行数", n_dial, [r"方言表[^。]{0,12}?([\d,]+)\s*行", r"([\d,]+)\s*行[^。]{0,6}方言"], None,
        past=[3603])
    # 页面上写的是「（3,590 → 3,603 行）」这种带箭头的历史写法，所以允许 past
    add("yinRows", "音韵/方言表行数", n_yin, [r"(?:音韵表|方言表)[^。]{0,20}?([\d,]{3,})\s*行"], None, past=[3590, 3603])
    # P166 扩池后新增 9 个多声母字，全查表 88 → 97；页脚第 68/69/82 条记的是当时那批，放行 88
    add("dualN", "双值声母全查数", len(dual), [r"双值声母[^。]{0,10}?([\d,]+)\s*个字", r"全查\s*([\d,]+)\s*个"], None,
        past=[88])
    # 只认「粤语 X／1,223」这种带主语的写法；「中古音韵 1,221／1,223」是另一项，别混进来
    # 分母以前写死 1,223，扩池后必须两个数一起动，否则「1,223／1,223」会一直看着像对
    add("cant", "粤语覆盖字数", pool, [r"粤语\s*([\d,]+)／([\d,]+)"], None,
        past=["1223／1223"], pair=True)
    # 注意：「无证据字上界 0.08%」是**同音缺字**的上界（T3_CAP），与 q 无关，所以锚点必须带 q
    add("qHi", "q 上界", DUP.Q_BAND[1], [r"q[^。]{0,14}?上界\s*(0?\.\d+)", r"上界\s*(0\.\d+)\s*有出处"], lambda v: "%.2f" % v)
    add("qLo", "q 下界", DUP.Q_BAND[0], [r"q[^。]{0,14}?下界\s*(0?\.\d+)", r"下界\s*(0\.\d+)\s*(?:没有|无)出处"], lambda v: "%.2f" % v)
    # P91：方言权重的四个数——默认值、上界、实测候选数、实测撞音数。
    # 它们的「现算」有两个来源：默认/上界读 naming/caliber.py 的常数，后两个读 dial_sens.json。
    from naming import caliber as _CAL
    _ds = _CAL.DIAL_SENS or {}
    add("dialDefault", "方言默认权重", _CAL.W_DEFAULT_DIALECT,
        [r"W_DEFAULT_DIALECT = (0?\.\d+)", r'方言权重 <b id="dwv">(0?\.\d+)</b>'],
        lambda v: "%.2f" % v)
    add("dialMax", "方言权重上界", _CAL.W_MAX_DIALECT,
        [r"W_MAX_DIALECT = (0?\.\d+)", r"打分 0—(0?\.\d+)（方言档"],
        lambda v: "%.2f" % v)
    # P139：字形档和方言档是同一类「用户可调的百分比」，上界/默认都要有户口，
    # 正则靠「（字形档」这个后缀把它们和方言档分开（两条文案前缀完全一样）。
    add("shapeMax", "字形权重上界", _CAL.W_MAX_SHAPE,
        [r"W_MAX_SHAPE = (0?\.\d+)", r"打分 0—(0?\.\d+)（字形档"],
        lambda v: "%.2f" % v)
    add("shapeDefault", "字形默认权重", _CAL.W_DEFAULT_SHAPE,
        [r"W_DEFAULT_SHAPE = (0?\.\d+)", r'字形（五格·梅花）权重 <b id="swv">(0?\.\d+)</b>'],
        lambda v: "%.2f" % v)
    # P174：五行契合也成了可调档，同样要有户口（上界/默认）。
    add("elemMax", "五行权重上界", _CAL.W_MAX_ELEMENT,
        [r"W_MAX_ELEMENT = (0?\.\d+)", r"打分 0—(0?\.\d+)（五行档"],
        lambda v: "%.2f" % v)
    add("elemDefault", "五行默认权重", _CAL.W_DEFAULT_ELEMENT,
        [r"W_DEFAULT_ELEMENT = (0?\.\d+)", r'五行契合权重 <b id="ewv">(0?\.\d+)</b>'],
        lambda v: "%.2f" % v)
    add("dialCand", "方言实测候选数", _ds.get("candAll") or 0,
        [r"([\d,]+) 个候选里只有", r'"candAll":([\d,]+)'], None)
    add("dialHit", "方言实测撞音数", _ds.get("candWithHit") or 0,
        [r"个候选里只有 ([\d,]+) 个撞音", r'"candWithHit":([\d,]+)'], None)
    # P92：后果刻度的两个采样点（滑杆文案由前端插值生成，静态页里只有 data.js 的落盘值可锚）
    _agg = (_ds.get("agg") or {})
    add("dialDrop05", "方言 0.05 档下沉", _agg.get("0.05", {}).get("hitDropAvg") or 0,
        [r'"0\.05":\{"dropAvg":([\d.]+)'], None)
    add("dialDrop20", "方言 0.20 档下沉", _agg.get("0.2", {}).get("hitDropAvg") or 0,
        [r'"0\.20":\{"dropAvg":([\d.]+)'], None)
    # P93：姓氏粤语雷区表的行数。文案里那句「有据可查的姓氏雷区共 N 个」由它生成，
    # 静态页里只在 data.js 落盘（前端现拼），所以锚源头。
    from naming import dialect as _DL
    add("surCantRows", "姓氏雷区表行数", _DL.surname_rows() or 0,
        [r'"surCantRows":(\d+)', r"姓氏雷区共 (\d+) 个"], None)
    return items


def scan(items=None):
    texts = {}
    for f in FILES:
        p = os.path.join(WEB, f)
        if os.path.exists(p):
            texts[f] = open(p, encoding="utf-8").read()
    rows = []
    for it in (items if items is not None else build()):
        hits, bad, past_hits, files_hit = [], [], [], set()
        for f, t in texts.items():
            for pat in it["pats"]:
                for m in re.finditer(pat, t):
                    v = (_norm(m.group(1)) + "／" + _norm(m.group(2))) if it.get("pair") else _norm(m.group(1))
                    hits.append((f, v))
                    files_hit.add(f)
                    if v != _norm(str(it["want"])):
                        if v in it["past"]:
                            past_hits.append((f, v))
                            continue
                        bad.append((f, v, t[max(0, m.start() - 26):m.end() + 26].replace("\n", " ")))
        rows.append({"item": it, "hits": hits, "bad": bad, "past": past_hits, "files": sorted(files_hit)})
    return rows


def main():
    rows = scan()
    n_bad = 0
    print("数字户口本：%d 项指标" % len(rows))
    for r in rows:
        it = r["item"]
        if not r["hits"]:
            print("  ✗ %-16s 锚点一个都没命中（正则失效？）" % it["key"])
            n_bad += 1
        elif r["bad"]:
            n_bad += len(r["bad"])
            for f, v, ctx in r["bad"]:
                print("  ✗ %-16s %-14s 现算 %s，%s 里写的是 %s ｜%s" % (it["key"], it["label"], it["want"], f, v, ctx[:52]))
        else:
            tail = ("，历史值 %s 处已标" % len(r["past"])) if r["past"] else ""
            print("  ✓ %-16s %-14s %-8s 一致性 %d 处（%s）%s"
                  % (it["key"], it["label"], it["want"], len(r["hits"]), "、".join(r["files"]), tail))
    if "--write" in sys.argv:
        write_md(rows)
        write_html(rows)
    if "--check" in sys.argv and n_bad:
        sys.exit(1)


def bare_list():
    """裸数队列：带单位、但上下文 40 字内没有任何出处标记、也没登记的数。
    它们不是「错」，是「还没人认领」——这一页把它们排队，等人一条条判。"""
    sys.path.insert(0, os.path.join(ROOT, "work", "p90"))
    import num_audit as NA
    prov = NA.load_prov()
    out = []
    for f in NA.FILES:
        p = os.path.join(ROOT, f)
        if os.path.exists(p):
            out += NA.audit(p, prov)
    return [r for r in out if not r["ok"]]


def write_html(rows):
    bare = bare_list()
    css = """
body{margin:0;background:#f6f7f9;font:15px/1.75 -apple-system,"PingFang SC","Microsoft YaHei",sans-serif;color:#1b2433}
.wrap{max-width:960px;margin:26px auto 60px;padding:0 18px}
.top{font-size:12px;color:#8b95a6;margin-bottom:6px}
h1{font-size:22px;margin:0 0 10px}
.lead{color:#4c5566;font-size:13.5px;margin:0 0 18px}
.card{background:#fff;border:1px solid #e7eaf0;border-radius:12px;padding:16px 18px;margin:0 0 14px}
h2{font-size:15px;margin:0 0 10px}
table{width:100%;border-collapse:collapse;font-size:12.8px}
th,td{text-align:left;padding:7px 6px;border-bottom:1px solid #eef1f5;vertical-align:top}
th{color:#8b95a6;font-weight:600;font-size:11.5px}
code{background:#f2f4f8;border-radius:4px;padding:1px 5px;font-size:12px}
.ok{color:#1f7a45;font-weight:600}.bad{color:#b42318;font-weight:600}.warn{color:#8a5410}
.note{font-size:12.3px;color:#6b7688;background:#fbfcfe;border-left:3px solid #d7dee9;padding:8px 10px;margin:10px 0 0}
"""
    tr = []
    for r in rows:
        it = r["item"]
        if not r["hits"]:
            st = '<span class="bad">锚点失效</span>'
        elif r["bad"]:
            st = '<span class="bad">%d 处不一致</span>' % len(r["bad"])
        else:
            st = '<span class="ok">一致</span>'
        tr.append("<tr><td><code>%s</code><br><span class='warn'>%s</span></td><td><b>%s</b></td><td>%s</td><td>%s（%d 处）</td></tr>"
                  % (it["key"], it["label"], it["want"], "、".join(r["files"]) or "—", st, len(r["hits"])))
    bl = "".join("<tr><td><code>%s</code></td><td><b>%s</b></td><td>%s</td></tr>"
                 % (x["file"].split("/")[-1], x["num"], x["ctx"][:78]) for x in bare[:40])
    # 用 replace 占位，不用 % 格式化——CSS 里全是 %，一格式化就炸（P83 踩过同一个坑）
    html = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>数字户口本 · 起名引擎</title><style>@CSS@</style></head><body><div class="wrap">
<div class="top">引擎 @VER@ · @NIT@ 项指标 · 裸数 @NB@ 个待判</div>
<h1>数字户口本：每个数都要能回答「它是多少」和「它凭什么」</h1>
<p class="lead">这一页只做两件事：<b>一、</b>同一个数在多个页面出现时，必须等于引擎现算值（表一，硬门槛、有差异就报错）；<b>二、</b>把「带单位但没人认领」的数排队（表二，人工判，不是错误）。</p>
<div class="card"><h2>一、跨页一致（现算对账）</h2>
<table><tr><th>指标</th><th>现算</th><th>出现处</th><th>结论</th></tr>@ROWS@</table>
<div class="note">口径：每个指标写清「怎么现算」＋「在哪些文件里怎么表述」，抓到的数必须全部等于现算值。页脚写「字库 397 → 1,223」这类改动史时，历史值单独放行并标出来，不当作错。</div></div>
<div class="card"><h2>二、裸数队列（待人工认领，前 @NSHOW@ 条）</h2>
<table><tr><th>文件</th><th>数</th><th>上下文</th></tr>@BL@</table>
<div class="note">判定标准：带单位（人/年/倍/分/%/字/画/条/页…），但前后 40 字内没有「出处／来源／官方／实测／见第／假设／依据」这类标记，也没在 <code>work/p90/prov.json</code> 里登记。它们多数是叙述性数字（如「56 份 PDF」「16 个姓」），读上下文就能知道来历；这一列的用途是<b>把它们摊开</b>，而不是声称它们错了。</div></div>
<p class="lead" style="font-size:12.5px;color:#8b95a6">生成器：<code>work/p90/consistency.py --write</code>；自检：<code>--check</code>（有差异非 0 退出）。上一页：<a href="changelog.html">版本对照</a> · <a href="caliber.html">口径表</a> · <a href="cred.html">字段可信度</a></p>
</div></body></html>"""
    ver = re.search(r'__version__ = "([^"]+)"', open(os.path.join(ROOT, "naming", "__init__.py"), encoding="utf-8").read()).group(1)
    for k, v in (("@CSS@", css), ("@VER@", ver), ("@NIT@", str(len(rows))), ("@NB@", str(len(bare))),
                 ("@NSHOW@", str(min(40, len(bare)))), ("@ROWS@", "".join(tr)), ("@BL@", bl)):
        html = html.replace(k, v)
    open(os.path.join(WEB, "num_audit.html"), "w", encoding="utf-8").write(html)
    print("写出 web/num_audit.html（%d 项指标 · 裸数 %d）" % (len(rows), len(bare)))


def write_md(rows):
    lines = ["# 数字户口本（P90）", "",
             "每个数都要能回答两件事：**它是多少**、**它凭什么**。这张表是前一件——同一个数在多个页面出现时，",
             "必须等于引擎现算值；表里抓到的每一处都在下面。", "",
             "| 指标 | 现算 | 出现处 | 结论 |", "|---|---|---|---|"]
    for r in rows:
        it = r["item"]
        if not r["hits"]:
            lines.append("| `%s` %s | %s | — | ✗ 锚点失效 |" % (it["key"], it["label"], it["want"]))
        elif r["bad"]:
            lines.append("| `%s` %s | %s | %s | ✗ %d 处不一致 |" % (it["key"], it["label"], it["want"], "、".join(r["files"]), len(r["bad"])))
        else:
            lines.append("| `%s` %s | %s | %s（%d 处） | ✓ |" % (it["key"], it["label"], it["want"], "、".join(r["files"]), len(r["hits"])))
    lines += ["", "生成器：`work/p90/consistency.py --write`；自检：`--check`（有差异非 0 退出）。", ""]
    open(os.path.join(ROOT, "work", "p90", "audit.md"), "w", encoding="utf-8").write("\n".join(lines))
    print("写出 work/p90/audit.md")


if __name__ == "__main__":
    main()
