# -*- coding: utf-8 -*-
"""P101：生成 web/wx_basis.html——一个字为什么算这个五行（全库三路分布）。

数据全部从 web/data.js 现算，不抄第二份；--check 校验关键数字与 grab 的字一致。
"""
import json, re, sys, collections, os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def load():
    s = open(os.path.join(ROOT, "web/data.js"), encoding="utf-8").read()
    d = json.loads(s[s.index("=") + 1:].rstrip().rstrip(";"))
    return d


def base(p):
    return re.sub(r"[1-5āáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜ]", "", p or "")


def stats(d):
    C = d["chars"]
    def trip(x):
        a = x["w"] if x["w"] != "无定向" else None
        b, c = x.get("mw") or None, x.get("vw") or None
        st = {y for y in (a, b, c) if y}
        if a is None:
            return "弃权"
        return {1: "全同", 2: "两同一异", 3: "三个都不同"}.get(len(st), "空")
    cnt = collections.Counter(trip(x) for x in C)
    conf = collections.Counter(x["g"] for x in C)
    wt = collections.defaultdict(set)
    for x in C:
        wt[x["kx"] % 10].add(x["mw"])
    g = collections.defaultdict(list)
    for x in C:
        g[base(x["p"])].append(x["vw"])
    tot = sum(len(v) for v in g.values())
    cov = sum(collections.Counter(v).most_common(1)[0][1] for v in g.values() if v)
    multi = sum(1 for v in g.values() if len({y for y in v if y}) > 1)
    none_else = sum(1 for x in C if "无定向" in (x.get("mw") or "", x.get("mn") or "", x.get("vw") or ""))
    doubt = sum(1 for x in C if ("?" in x["b"] or "？" in x["b"] or "存疑" in x["b"]))
    return dict(n=len(C), trip=cnt, conf=conf, wt={k: sorted(v) for k, v in wt.items()},
                syl=len(g), sylMulti=multi, sylCov=round(100 * cov / tot, 1), noneElse=none_else,
                doubt=doubt, diffMY=sum(1 for x in C if x["w"] != "无定向" and x.get("mw") and x["w"] != x["mw"]),
                diffYY=sum(1 for x in C if x["w"] != "无定向" and x.get("vw") and x["w"] != x["vw"]))


def page(d, S):
    ver = d["meta"]["engine"]
    samp = []
    for gv in ("A", "B", "C", "D"):
        samp += [x for x in d["chars"] if x["g"] == gv][:2]
    rows = "".join(
        '<tr><td><b>%s</b> <span class="mini">%s</span></td><td><b>%s</b> <span class="mini">置信 %s</span></td>'
        '<td class="mini">%s</td><td class="mini">%s</td><td class="mini">%s</td><td class="mini">%s</td></tr>'
        % (x["c"], x["p"], x["w"], x["g"], (x.get("mw") or "—") + "（%s 画）" % x["kx"],
           (x.get("mn") or "—") + "（%s 画）" % x["cn"], (x.get("vw") or "—") + ("（%s）" % x["v"] if x.get("v") else ""), x["b"])
        for x in samp)
    wtrows = "".join('<tr><td>%d</td><td><b>%s</b></td><td>%d</td></tr>' % (k, "/".join(v), sum(1 for x in d["chars"] if x["kx"] % 10 == k))
                     for k, v in sorted(S["wt"].items()))
    t = S["trip"]
    return """<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>一个字为什么算这个五行 · v%s</title>
<style>
body{margin:0;background:#f6f7f9;color:#1f2430;font:15px/1.75 -apple-system,"PingFang SC","Microsoft YaHei",sans-serif}
.wrap{max-width:980px;margin:0 auto;padding:28px 20px 60px}
h1{font-size:23px;margin:0 0 4px}.sub{color:#6b7688;font-size:13px;margin-bottom:18px}
h2{font-size:17px;margin:26px 0 8px;padding-left:9px;border-left:3px solid #2b6cf6}
.card{background:#fff;border:1px solid #e6e9ef;border-radius:10px;padding:14px 16px;margin:10px 0}
table{width:100%%;border-collapse:collapse;font-size:13px}
th,td{text-align:left;padding:6px 8px;border-bottom:1px solid #eef0f4;vertical-align:top}
th{color:#6b7688;font-weight:600;font-size:12px;background:#fafbfc}
.mini{color:#8b95a6;font-size:12px}
b{color:#111}
.k{display:inline-block;min-width:96px;color:#6b7688;font-size:13px}
a{color:#2b6cf6;text-decoration:none}
.big{font-size:26px;font-weight:700;color:#111}
.note{background:#fffbe8;border:1px solid #f2e2b0;border-radius:8px;padding:10px 12px;font-size:13px;color:#6b5a1f;margin:10px 0}
</style></head><body><div class="wrap">
<h1>一个字为什么算这个五行</h1>
<div class="sub">引擎 %s · 这一页由 <code>work/p101/mkwx.py</code> 从 <code>web/data.js</code> 现算 · 名池 %d 字</div>

<div class="card"><b>一句话：</b>同一个字，三条路常常给出三个不同的五行。名字的五行打分只认<b>字义路</b>，
不是因为偏好，而是因为另外两条路根本不看字是什么意思——这一页把三条路都摊开，你自己判断。</div>

<h2>一、三条路各给什么（全库）</h2>
<div class="card"><table><thead><tr><th>三条路的关系</th><th>字数</th><th>占比</th></tr></thead><tbody>
<tr><td>三路给出<b>三个都不同</b>的五行</td><td class="big">%d</td><td>%.1f%%</td></tr>
<tr><td>恰有两条相同、一条不同</td><td>%d</td><td>%.1f%%</td></tr>
<tr><td>三条路完全一致</td><td>%d</td><td>%.1f%%</td></tr>
<tr><td>字义路<b>弃权</b>（标「无定向」）</td><td>%d</td><td>%.1f%%</td></tr>
</tbody></table>
<div class="mini" style="margin-top:8px">三条路＝字义路（<code>五行值</code>，计分用）／字形路（数理五行，取康熙口径）／音韵路（中古五音五行）。
只算三条路都在场、且字义路没弃权的 %d 字，其中三路全同只有 <b>%d 字（%.1f%%）</b>——所以上面 2.5%% 与这里 3.1%% 都是真的，分母不同。
另外：字义路与字形路不同的有 %d 字，与音韵路不同的有 %d 字。</div></div>

<h2>二、字形路（数理五行）为什么不能当依据</h2>
<div class="card"><table><thead><tr><th>康熙笔画尾数</th><th>数理五行</th><th>名池字数</th></tr></thead><tbody>%s</tbody></table>
<div class="mini" style="margin-top:8px">规则是「笔画尾数 → 五行」（1/2 木、3/4 火、5/6 土、7/8 金、9/0 水）。
<b>名池 %d 字按尾数只落进 10 组，每组五行恒定、无一例外</b>——它不会算错，因为它根本没看字义。
同一个道理也是本系统把 81 数理权重设为 0 的原因：8 画的字必属金，「和」「雨」「明」在它眼里是同一个五行。</div></div>

<h2>三、音韵路为什么只作旁证</h2>
<div class="card">名池里共 <b>%d</b> 个读音（去声调），其中 <b>%d</b> 个读音组内音韵五行不唯一——同一个读音的字互相不一致。
组内众数只覆盖 <b>%.1f%%</b> 的字。
<div class="mini" style="margin-top:8px">它按中古五音（宫商角徵羽）配五行，比数理路强，但仍不是「看字定五行」。所以系统里它只在
「音韵五行与字义五行同值」时加 0.10×同值率，绝不用它覆盖字义取值。</div></div>

<h2>四、字义路凭什么算</h2>
<div class="card">每字一条可复核依据（出自《说文》等字书的人工判读），并给置信档：
<b>A %d</b>／<b>B %d</b>／<b>C %d</b>／<b>D %d</b>。D 档 %d 字全部是「无定向」，没有一个是「有定向但不确定」。
<div class="mini" style="margin-top:8px">最能说明问题的一条：<b>只有字义路会说「不知道」</b>——%d 字标了「无定向」，按中性 0.15 计、不占喜用额度。
另外两路对全部 %d 字都给了确定值，<b>一个「不知道」都没有</b>（实测：两路里出现「无定向」的字数＝%d）。
全给答案的那两路，是过度自信，不是更可靠。
<br>还有 %d 条依据自己就带「？」或「存疑」——这些留在表里没抹掉，因为抹掉才是假的。</div></div>

<h2>五、抽样对照（四档各两字）</h2>
<div class="card"><table><thead><tr><th>字</th><th>字义路（计分用）</th><th>字形·康熙</th><th>字形·简体</th><th>音韵路</th><th>字义依据</th></tr></thead><tbody>%s</tbody></table></div>

<div class="note"><b>边界（这一页也不替这一路背书）：</b>
① 换一本字典、换一个流派，个别字会改判；这一路给的是<b>可复核的取舍</b>，不是「唯一正解」。
② 依据是人工判读，不是机器可验的定理；置信 A 也不等于 100%%。
③ 康熙／简体两套笔画本身就有分歧（同一个字康熙 11 画、简体 8 画），所以界面上两个口径都留着、由你选。
④ 名字的五行只是打分的一个维度，喜用权重 1.0／0.8／0.7 指的是「贴合程度」，不是「补多少」。</div>

<div class="mini" style="margin-top:22px"><a href="./">← 回生成页</a>　·　<a href="caliber.html">口径与边界</a>　·　<a href="pits.html">已知坑</a>　·　<a href="changelog.html">版本对照</a></div>
</div></body></html>
""" % (ver, ver, S["n"],
       t.get("三个都不同", 0), 100.0 * t.get("三个都不同", 0) / S["n"],
       t.get("两同一异", 0), 100.0 * t.get("两同一异", 0) / S["n"],
       t.get("全同", 0), 100.0 * t.get("全同", 0) / S["n"],
       t.get("弃权", 0), 100.0 * t.get("弃权", 0) / S["n"],
       S["n"] - t.get("弃权", 0), t.get("全同", 0), 100.0 * t.get("全同", 0) / (S["n"] - t.get("弃权", 0)),
       S["diffMY"], S["diffYY"],
       wtrows, S["n"],
       S["syl"], S["sylMulti"], S["sylCov"],
       S["conf"].get("A", 0), S["conf"].get("B", 0), S["conf"].get("C", 0), S["conf"].get("D", 0), S["conf"].get("D", 0),
       t.get("弃权", 0), S["n"], S["noneElse"], S["doubt"],
       rows)


CHECK = {"n": 1223, "三路都不同": 474, "全同": 31, "弃权": 229, "尾数组": 10,
         "读音组": None, "D全部无定向": True}

if __name__ == "__main__":
    d = load()
    S = stats(d)
    if "--check" in sys.argv:
        bad = []
        if S["n"] != CHECK["n"]:
            bad.append("名池 %d≠%d" % (S["n"], CHECK["n"]))
        if S["trip"].get("三个都不同") != CHECK["三路都不同"]:
            bad.append("三路都不同 %d≠%d" % (S["trip"].get("三个都不同"), CHECK["三路都不同"]))
        if S["trip"].get("全同") != CHECK["全同"]:
            bad.append("全同 %d≠%d" % (S["trip"].get("全同"), CHECK["全同"]))
        if any(len(v) > 1 for v in S["wt"].values()):
            bad.append("字形路尾数组内不唯一")
        if len(S["wt"]) != 10:
            bad.append("尾数组 %d≠10" % len(S["wt"]))
        if S["noneElse"] != 0:
            bad.append("另两路出现「无定向」%d 处（文案说 0）" % S["noneElse"])
        p = os.path.join(ROOT, "web/wx_basis.html")
        if not os.path.exists(p):
            bad.append("缺 wx_basis.html")
        else:
            h = open(p, encoding="utf-8").read()
            for k in ("三个都不同", "%.1f%%" % (100.0 * S["trip"].get("三个都不同", 0) / S["n"]),
                      "%.1f%%" % S["sylCov"], S["conf"].__getitem__("A").__str__()):
                if k not in h:
                    bad.append("页面缺 %r" % k)
            if d["meta"]["engine"] not in h:
                bad.append("页面版本不是 %s" % d["meta"]["engine"])
        print("wx_basis 自检：%s" % ("通过" if not bad else "；".join(bad)))
        sys.exit(0 if not bad else 1)
    open(os.path.join(ROOT, "web/wx_basis.html"), "w", encoding="utf-8").write(page(d, S))
    print("写出 web/wx_basis.html（%.1f KB）｜三路都不同 %d／全同 %d／弃权 %d｜音韵组 %d 其中不唯一 %d｜众数覆盖 %.1f%%"
          % (os.path.getsize(os.path.join(ROOT, "web/wx_basis.html")) / 1024.0,
             S["trip"].get("三个都不同", 0), S["trip"].get("全同", 0), S["trip"].get("弃权", 0),
             S["syl"], S["sylMulti"], S["sylCov"]))
