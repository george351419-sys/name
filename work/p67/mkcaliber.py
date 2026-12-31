# -*- coding: utf-8 -*-
"""P67：把 naming/caliber.py 那张口径总表生成为一页静态网页。

为什么要有这一页：报告里每个名字都有分项分，但拿到报告的人看不出「0.38 这个权重、
×1.35 这个区间、−0.25 这个扣分」是从哪来的。以前靠口头解释，现在给一个链接。

这一页不是手写的：整页由本脚本从 `caliber.ROWS` / `caliber.PROP_PCT` / `caliber.stats()`
直接渲染，页脚的「生成时刻」和「自检结果」是生成当时的真实结果。
代码改了却没重跑本脚本 → `naming.tests` 里那条 `t_caliber_page` 会失败。

用法：
    PYTHONPATH=. python3 work/p67/mkcaliber.py            # 写出 web/caliber.html
    PYTHONPATH=. python3 work/p67/mkcaliber.py --check    # 只比对，不写；不一致退出码 1
"""
import csv
import datetime
import html
import os
import sys
from string import Template

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)

from naming import __version__ as ENGINE_VER                     # noqa: E402
from naming import caliber
from naming import dialect_cover                             # noqa: E402

OUT = os.path.join("web", "caliber.html")

CSS = """
.cov{width:100%;border-collapse:collapse;font-size:12.5px;table-layout:fixed}
.cov th,.cov td{border-bottom:1px solid #e8ecf2;padding:8px 9px;text-align:left;vertical-align:top;line-height:1.7}
.cov th{background:#f7f9fc;color:#3a4353;font-weight:600;font-size:12px}
.cov .cc1{width:15%}.cov .cc2{width:20%}.cov .cc3{width:20%}
.cov .k{font-weight:600;color:#1b2433}
.cov tr.zero td{color:#6b7688}
.cov tr.multi td{background:#fcfaf4}
.ckc{font-size:12px}
.ckc td{padding:5px 9px}
.ckc .v{color:#1b2433}
.ckc .m{color:#8a5410}

*{box-sizing:border-box}
body{margin:0;background:#f6f7f9;color:#1d2430;
     font:15px/1.65 -apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif}
.wrap{max-width:1040px;margin:0 auto;padding:32px 20px 72px}
h1{font-size:23px;margin:0 0 6px;letter-spacing:.3px}
.lead{color:#5b6572;font-size:13.5px;margin-bottom:22px}
.pill{display:inline-block;padding:2px 9px;margin:0 6px 6px 0;border-radius:11px;
      background:#eef1f6;color:#46505f;font-size:12px}
.pill.ok{background:#e7f6ec;color:#1f7a3f}
.pill.warn{background:#fdeee0;color:#9a5313}
.card{background:#fff;border:1px solid #e6e9ef;border-radius:10px;padding:18px 18px 6px;margin:0 0 18px}
.card h2{font-size:16px;margin:0 0 12px;font-weight:600}
table{width:100%;border-collapse:collapse;font-size:12.8px;table-layout:fixed}
col.c1{width:13%}col.c2{width:6.5%}col.c3{width:11.5%}
col.c4{width:16.5%}col.c5{width:18%}col.c6{width:12%}col.c7{width:22.5%}
td,th{word-break:break-word}
th,td{text-align:left;padding:8px 9px;border-bottom:1px solid #eef0f4;vertical-align:top}
th{background:#fafbfc;color:#59626f;font-weight:600;white-space:nowrap}
td.k{font-weight:600;white-space:nowrap}
td.k small{display:block;font-weight:400;color:#8b95a6;font-size:11.5px}
.use{font-variant-numeric:tabular-nums}
.w0{color:#98a1b0}
tr.zero td{background:#fcfcfd}
.bars{display:flex;flex-direction:column;gap:7px;margin:4px 0 14px}
.bar{display:flex;align-items:center;gap:10px;font-size:12.5px}
.bar b{width:92px;flex:none;font-weight:600}
.track{flex:1 1 auto;min-width:60px;height:13px;background:#eef1f6;border-radius:3px;overflow:hidden}
.track i{display:block;height:13px;background:#3b6ef0;border-radius:3px;opacity:.85}
.track i.dl{background:#d08a2a}
.bar s{text-decoration:none;color:#59626f;font-variant-numeric:tabular-nums;white-space:nowrap;
       flex:none;width:158px;text-align:right}
.note{background:#fffbe8;border:1px solid #f2e4b3;border-radius:8px;padding:12px 14px;
      font-size:13px;color:#5b4a12;margin:0 0 18px}
.note b{color:#3f3306}
ul.chk{margin:6px 0 12px;padding-left:20px;font-size:13px;color:#46505f}
ul.chk li{margin:3px 0}
code{background:#f1f3f7;border-radius:4px;padding:1px 5px;font-size:12.5px}
footer{color:#8b95a6;font-size:12px;line-height:1.8;margin-top:26px}
a{color:#3b6ef0;text-decoration:none}
a:hover{text-decoration:underline}
"""


def esc(x) -> str:
    return html.escape(str(x), quote=True)


def weight_bars() -> str:
    rest = 1.0 - caliber.W_DEFAULT_DIALECT
    items = []
    for k, pct in caliber.PROP_PCT.items():
        name = next(r["name"] for r in caliber.ROWS if r["key"] == k)
        w = pct / caliber.PROP_SUM * rest
        items.append((name, pct, w))
    items.sort(key=lambda t: -t[1])
    wmax = max(w for _, _, w in items)                 # 最大那项占满，其余按比例
    out = ['<div class="bars">']
    for name, pct, w in items:
        out.append('<div class="bar"><b>%s</b><span class="track"><i style="width:%.1f%%"></i></span>'
                   '<s>%d／100 → 权重 %.2f</s></div>' % (esc(name), w / wmax * 100, pct, w))
    wd = caliber.W_DEFAULT_DIALECT
    out.append('<div class="bar"><b>方言（粤）</b><span class="track"><i class="dl" style="width:%.1f%%"></i></span>'
               '<s>可调 → 默认 %.2f</s></div>' % (wd / wmax * 100, wd))
    tot = sum(w for _, _, w in items) + wd
    out.append('<div class="bar"><b>合计</b><span class="track"></span>'
               '<s>%.2f（恒 1.00）</s></div>' % tot)
    out.append("</div>")
    return "".join(out)


def rows_table() -> str:
    out = ['<table><colgroup><col class="c1"><col class="c2"><col class="c3"><col class="c4">'
           '<col class="c5"><col class="c6"><col class="c7"></colgroup>'
           '<thead><tr><th>项目</th><th>单位</th><th>这把尺</th>'
           '<th>下界／低分这头</th><th>上界／高分这头</th><th>怎么用</th><th>边界（必读）</th></tr></thead><tbody>']
    for r in caliber.ROWS:
        zero = ("0" == r["use"].strip()[-1:]) or ("权重 0" in r["use"]) or ("不进分" in r["use"])
        out.append(
            '<tr class="%s"><td class="k">%s<small>%s</small></td><td>%s</td><td>%s</td>'
            '<td>%s</td><td>%s</td><td class="use %s">%s</td><td>%s</td></tr>' % (
                "zero" if zero else "", esc(r["name"]), esc(r["key"]), esc(r["unit"]), esc(r["ruler"]),
                esc(r["lo"]), esc(r["hi"]), "w0" if zero else "", esc(r["use"]), esc(r["note"])))
    out.append("</tbody></table>")
    return "".join(out)


def cover_none_rows() -> str:
    out = []
    for x in dialect_cover.stats()["none"]:
        out.append('<tr class="zero"><td class="k">%s</td><td><b>0 字（0%%）</b></td><td>—</td>'
                   '<td>%s——所以这一项在本工具里<b>不参与任何判断</b>，报告里也不会出现相关提示。</td></tr>'
                   % (esc(x["name"]), esc(x["why"])))
    return "".join(out)


def dual_flip():
    """双值字里「第二读会换五行」的那些——这是双值真正的代价，不是理论上的可能性。"""
    import collections
    import csv as _csv
    ddir = os.path.join(os.path.dirname(dialect_cover.__file__), "data")
    yrows = list(_csv.DictReader(open(os.path.join(ddir, "yinyun.csv"), encoding="utf-8-sig")))
    cnt = collections.defaultdict(collections.Counter)
    for r in yrows:
        if r["中古声母"] and "/" not in r["中古声母"] and "·" in r["五音"]:
            cnt[r["中古声母"]][r["五音"].split("·")[0]] += 1
    mp = {k: v.most_common(1)[0][0] for k, v in cnt.items()}
    WX = {"宫": "土", "商": "金", "角": "木", "徵": "火", "羽": "水"}
    by = {r["字"]: r for r in yrows}
    out = []
    for r in dialect_cover.check_dual()["rows"]:
        base = by.get(r["字"], {})
        ours = [x for x in (base.get("中古声母") or "").split("/") if x]
        if len(ours) < 2 or "·" not in (base.get("五音") or ""):
            continue
        cur = base["五音"].split("·")[0]
        for x in ours:
            k = mp.get(x)
            if k and k != cur:
                out.append((r["字"], base["音韵五行"], WX.get(k, "")))
                break
    return out


def dual_rows() -> str:
    out = []
    for r in dialect_cover.check_dual()["anomalies"]:      # 只列异常，正常的只报数
        v = (r.get("结论") or "").strip()
        hot = ("口径差异" in v) or ("录错" in v) or ("单读" in v)
        out.append('<tr%s><td class="k">%s</td><td class="v">%s</td><td class="v">%s</td>'
                   '<td class="%s">%s</td><td>%s</td></tr>'
                   % (' class="multi"' if hot else "", esc(r["字"]), esc(r["本表声母"]),
                      esc(r["汉典声母"] or "—"), "m" if hot else "", esc(v),
                      esc((r.get("本表五音") or "") + "／" + (r.get("本表五行") or ""))))
    return "".join(out)


def check_rows() -> str:
    """P74：把 30 个抽样字逐条摆出来，不挑好看的。"""
    out = []
    allrows = []
    with open(os.path.join(os.path.dirname(os.path.abspath(dialect_cover.__file__)), "data", "cant_check.csv"),
              encoding="utf-8-sig") as f:
        allrows = list(csv.DictReader(f))
    for r in allrows:
        v = (r.get("结论") or "").strip()
        cls = ' class="multi"' if "多音" in v else ""
        out.append('<tr%s><td class="k">%s</td><td class="v">%s</td><td class="v">%s</td>'
                   '<td class="%s">%s</td></tr>'
                   % (cls, esc(r["字"]), esc(r["工具粤拼"] or "—"), esc(r["汉典粤拼"] or "—"),
                      "m" if ("多音" in v or v == "不一致") else "", esc(v)))
    return "".join(out)


def ycheck_rows() -> str:
    yk = dialect_cover.check_yinyun()
    out = []
    for r in yk["rows"]:
        v = (r.get("结论") or "").strip()
        cls = ' class="multi"' if (v.startswith("口径差异") or v == "不一致") else ""
        note = (r.get("备注") or "").strip() or (r.get("汉典中古音全条") or "").strip()
        out.append('<tr%s><td class="k">%s</td><td class="v">%s</td><td class="v">%s</td>'
                   '<td class="%s">%s</td><td>%s</td></tr>'
                   % (cls, esc(r["字"]), esc(r["工具声母"] or "—"), esc(r["汉典声母"] or "—"),
                      "m" if (v.startswith("口径差异") or v == "不一致") else "", esc(v),
                      esc(note[:60] + ("…" if len(note) > 60 else ""))))
    return "".join(out)


def build() -> str:
    st = caliber.stats()
    bad = caliber.check()
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    n_rows = len(caliber.ROWS)
    n_score = sum(1 for r in caliber.ROWS if r["use"].startswith("打分"))
    n_hint = n_rows - n_score

    cv = dialect_cover.stats()
    yin_note = ("缺 " + "、".join(cv["yinyun"]["miss"]) + "（该字未入切韵表，音韵路对它弃权）") if cv["yinyun"]["miss"] else "名池全覆盖"
    _W = caliber.weights(caliber.W_DEFAULT_DIALECT)
    _IMP = {"shape": _W["shape"] * (0.10 / 3.0), "stack": _W["phonetic"] * 0.05}
    _IMP["total"] = _IMP["shape"] + _IMP["stack"]
    chk_html = ("<span class='pill ok'>生成时自检：通过</span>" if not bad
                else "<span class='pill warn'>生成时自检：%d 处不一致</span>" % len(bad))
    chk_list = "".join("<li>%s</li>" % esc(b) for b in bad) if bad else ""

    tpl = Template("""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>口径页 · 每个分怎么来的｜起名助手 · 精算版</title>
<style>$CSS</style></head><body><div class="wrap">

<h1>口径总表：每个分从哪来</h1>
<div class="lead">
  这一页不是手写的。整页由 <code>naming/caliber.py</code> 的那张表直接生成，表里每个数字都钉在代码的常数上；
  代码改了却没重跑生成，自检会失败。引擎 <b>$VER</b>　·　生成于 $NOW
</div>

<div>
  <span class="pill ok">表共 $NROWS 行</span>
  <span class="pill">$NSCORE 行参与打分</span>
  <span class="pill">$NHINT 行只作说明（权重恒 0）</span>
  <span class="pill">名池 $POOL 字（S 精挑 $S 字／A $A／B $B）</span>
  <span class="pill">$SEM 个义类</span>
  $CHK
</div>

<div class="note">
  <b>先说清这张表的性质：</b>它是一个「模型」的说明书，不是一个「标准」。里面的区间、系数、扣分额度，
  都是我们按可复算的规则定下来的，不是从哪本古书里抄的；换一套口径，排序就会变。
  所以每一行都写了「边界」，边界和结论一样重要——只给结论不给边界的命理表，通常是卖东西的。
</div>

<div class="card">
  <h2>八项权重怎么分（合 100，方言是减法）</h2>
  $BARS
  <p style="font-size:12.5px;color:#5b6572;margin:2px 0 14px">
    方言那一份是从八项里「让」出来的：五行契合 38% 是<b>按 100 归一后</b>再乘 (1−方言权重)，
    所以把方言从 0.05 拉到 0.15，不是加分，而是八项一起按比例变小。它只扣分、不加分。
  </p>
</div>

<div class="card">
  <h2>逐行口径（$NROWS 行）</h2>
  $TABLE
</div>

<div class="card">
  <h2>方言覆盖：我们只说得出粤语</h2>
  <p style="font-size:12.5px;color:#3a4253;line-height:1.9;margin:2px 0 10px">
    报告里「方言撞音只扣分」这句话，背后只有<b>一张粤拼表</b>（来自 Unihan 的粤拼字段，不是方言词典）。
    把它覆盖了多少摆出来，读者才知道这句话该信几分：
  </p>
  <table class="cov"><colgroup><col class="cc1"><col class="cc2"><col class="cc3"><col class="cc4"></colgroup>
    <thead><tr><th>方言</th><th>名池覆盖</th><th>语料来源</th><th>这意味着</th></tr></thead>
    <tbody>
      <tr><td class="k">粤语</td><td><b>$CANT_N／$POOL 字（$CANT_PCT%）</b></td><td>$CANT_SRC</td>
          <td>名池每个字都能查粤拼，撞音／近音能逐字判；但语料是<b>字表字段</b>，不是方言词典，多音字与口语变调覆盖不到。</td></tr>
      <tr><td class="k">中古音韵路</td><td><b>$YIN_N／$POOL 字（$YIN_PCT%）</b></td><td>切韵系反切（qieyun）</td>
          <td>$YIN_NOTE</td></tr>
      $NONE_ROWS
    </tbody>
  </table>
  <p style="font-size:12.5px;color:#8a5410;background:#fdf8ef;border-left:3px solid #e0b978;padding:9px 12px;margin:12px 0 2px">
    <b>结论：</b>讲粤语的家庭，这条提示可以当真；讲闽南语、吴语、客家话的家庭，这条<b>等于没有</b>——不是「没查出问题」，
    是「根本没查」。页面里凡是涉及方言的判断，都只对粤语成立。
  </p>

  <h3 style="font-size:14px;margin:20px 0 6px">这张粤拼表本身准不准：抽 $CKN 字去汉典对了一遍</h3>
  <p style="font-size:12.5px;color:#3a4253;line-height:1.9;margin:2px 0 10px">
    上面的 100% 只说明「每个字都有值」，不说明「值是对的」。所以我们定种子 <code>$CKSEED</code>，
    从名池里随机抽 $CKN 个字（不是挑好对的字），逐个去汉典的「广东话」栏取读音比对：
    <b>一致 $CKOK／$CKJUDGE 字（一致率 $CKRATE%）</b>，不一致 $CKBAD 字，取不到 $CKMISS 字。
  </p>
  <table class="cov ckc"><colgroup><col style="width:10%"><col style="width:22%"><col style="width:30%"><col style="width:38%"></colgroup>
    <thead><tr><th>字</th><th>本工具粤拼</th><th>汉典「广东话」</th><th>结论</th></tr></thead>
    <tbody>$CKROWS</tbody>
  </table>
  <p style="font-size:12px;color:#5b6572;line-height:1.85;margin:10px 0 2px">
    <b>这条核对的软处，一并写明：</b>① 判定是「我方读音出现在汉典列出的读音里」，单音字等于全等，
    <b>多音字只要命中其一就算过</b>——$CKMULTI 个字属于这种宽口径（表里浅黄底），换成「必须首读一致」会掉分；
    ② 样本 $CKN 字只占名池 $CKPCT%，100% 是<b>这 30 个字</b>的结论，不是 1,223 个字的结论，
    置信上界约 90%（30 个全对、真实错误率低于 10% 仍可能没抽到）；
    ③ 汉典是二手汇编，它自己也会错、会漏收口语变调与异读；
    ④ 只会影响「方言撞音」这一项（权重 $DW，且是减法），不影响五行与字义判断。
  </p>
</div>

<div class="card">
  <h2>音韵路的中古声母，我们核了 $YKN 个字</h2>
  <p style="font-size:12.5px;color:#3a4253;line-height:1.9;margin:2px 0 10px">
    音韵路（覆盖率见上一节）的<b>唯一输入是中古声母</b>，这个字段错了，整条音韵路都错，而它此前从没被外部核过。
    同样定种子 <code>$YKSEED</code> 从名池抽 $YKN 字，去汉典「中古音」栏（依《廣韻》）比声母：
    <b>完全一致 $YKOK／$YKJUDGE 字（$YKRATE%）</b>，口径差异 $YKDIFF 字，真不一致 $YKBAD 字。
  </p>
  <table class="cov ckc"><colgroup><col style="width:8%"><col style="width:12%"><col style="width:12%"><col style="width:26%"><col style="width:42%"></colgroup>
    <thead><tr><th>字</th><th>本表声母</th><th>汉典</th><th>结论</th><th>汉典原条／备注</th></tr></thead>
    <tbody>$YKROWS</tbody>
  </table>
  <p style="font-size:12px;color:#5b6572;line-height:1.85;margin:10px 0 2px">
    <b>那 2 个「口径差异」摆明说：</b>$YKWHY<br>
    <b>其余软处：</b>① 抽样 $YKN 字占名池 $YKPCT%，$YKN 个里错 0 个只说明<b>这批字</b>没错，置信上界约 78%（12 个全对，
    真实错误率低于 22% 都可能一个字没抽到）；② 汉典是二手汇编；③ 中古一字多读时本表只保留一个声母（如「堰」漢典列影母三次），
    多读声母不同的字会被判成一致或不一致都带着运气；④ 音韵路在总分里的权重 $YINW（$YINUSE），错了影响有限但不为零。
  </p>
</div>

<div class="card">
  <h2>双值声母：$DKN 个字全查完了，不抽样</h2>
  <p style="font-size:12.5px;color:#3a4253;line-height:1.9;margin:2px 0 10px">
    名池里有一批字的声母是<b>两个</b>（<code>匣/見</code> 这种），还有 2 个字声母是空的，合计 $DKN 个字。
    P76 只抽了 15 个，这一轮把这 $DKN 个<b>全部</b>问了一遍汉典「中古音」栏：
    <b>$DKBUCKETS</b>，其中真不一致 $DKBAD 行。下表只列那 $DKANOM 个异常行——正常的 $DKOK 个不占版面，只报数。
  </p>
  <table class="cov ckc"><colgroup><col style="width:8%"><col style="width:14%"><col style="width:18%"><col style="width:24%"><col style="width:36%"></colgroup>
    <thead><tr><th>字</th><th>本表声母</th><th>汉典</th><th>结论</th><th>本表五音／五行</th></tr></thead>
    <tbody>$DKROWS</tbody>
  </table>
  <p style="font-size:12px;color:#5b6572;line-height:1.85;margin:10px 0 2px">
    <b>结论：双值不是错，是「这个字真有两个读」。</b>担心的「录错」，$DKN 个里<b>一条都没有</b>。
    但双值有代价：$DKFLIP 个里两个读分属不同五音（如「港」匣母=宫土、見母=角木），我们把五行<b>按主读取</b>——
    只有当名字实际读的是另一读时才错，而「这个名字读哪个音」机器没有上下文可判。
    <br><b>三类异常，逐一交代：</b>① 3 个「单读」（丰、华、蔷）的第二读在汉典查不到，但都在<b>同一个五音类</b>里，
    所以不影响五行，只说明这 3 行多录了一读；② 4 个「轻唇」是口径差；③ 1 个「我方缺」（暐，汉典给云母＝宫土，已在 P78 按「声母→五音→五行」补上）与
    4 个「汉典无此栏」（柿、瑧、稿、锐）是对方数据不全，<b>不是我们错</b>。
    <br><b>影响上限（算的，不是估的）：</b>音韵五行只经两条路进总分——字义/音韵双路旁证（五格侧 +0.10×同值比，权重 $SHW）
    与同五音堆叠（音韵子分 −0.05，权重 $PHW）。三字名里一个字翻转最多动 <b>$IMPSH ＋ $IMPST ＝ $IMPTOT</b>；
    两个字同时翻才到 $IMPTOT2。这比 0.003 的误差带大一点，远小于「换个名字」的量级。
  </p>
</div>

<div class="card">
  <h2>这一页怎么保证没过期</h2>
  <ul class="chk">
    <li>表里的权重文案（<code>打分 0.38</code> 这类）由 <code>PROP_PCT</code> 生成，写错就自检失败——不是人抄的。</li>
    <li>区间与阈值（×0.75／×1.35／5／200／0.08%）钉在 <code>duplication.py</code> 的常数上。</li>
    <li>顺口、方言、五行的加减分（−0.25／−0.07／+0.16／−0.5 等）钉在 <code>euphony.py</code>、<code>dialect.py</code>、<code>scoring.py</code> 的源码字面量上。</li>
    <li>页面/报告里引用自己规模的字（字库 {POOL}、义类 {SEM}）必须等于现算值，改数据不改文案就报错。</li>
    <li>表里出现的每个数字都必须有出处：要么来自常数，要么在 <code>FREE_NUM</code> 里写清理由。冒出无主数字，单测直接失败。</li>
  </ul>
  $CHKLIST
  <p style="font-size:12.5px;color:#5b6572;margin:2px 0 14px">
    页面里的自检结果是<b>生成那一刻</b>的结果；要验现在，跑 <code>python3 -m naming.caliber</code>。
  </p>
</div>

<footer>
  <a href="./">← 回说明页</a>　·　<a href="cred.html">字段可信度卡：哪些能当真 →</a>　·　<a href="caliber_cases.html">反例集：什么时候这份报告不该当真 →</a>　·　<a href="share.html">看一份示例报告</a>　·　<a href="pits.html">姓氏粤语坑清单 →</a><br>
  这一页是构建时快照：数据来自 <code>naming/caliber.py</code>（$NROWS 行）＋ <code>stats()</code> 现算规模。<br>
  它不含任何出生信息，也不需要 JS——就是一张表，可以直接打印、可以存 PDF、可以发给质疑你的人。
</footer>
</div></body></html>
""")
    return tpl.safe_substitute(
        CSS=CSS, VER=esc(ENGINE_VER), NOW=esc(now), NROWS=n_rows, NSCORE=n_score, NHINT=n_hint,
        POOL="{:,}".format(st["pool"]), S=st["S"], A=st["A"], B=st["B"], SEM=st["sem"],
        CANT_N="{:,}".format(cv["cant"]["n"]), CANT_PCT=cv["cant"]["pct"], CANT_SRC=esc("Unihan（kCantonese 粤拼字段）" if cv["cant"]["src"] == "unihan" else cv["cant"]["src"]),
        YIN_N="{:,}".format(cv["yinyun"]["n"]), YIN_PCT=cv["yinyun"]["pct"], YIN_NOTE=esc(yin_note),
        NONE_ROWS=cover_none_rows(), CKROWS=check_rows(),
        CKN=cv["check"]["n"], CKSEED=cv["check"]["seed"], CKOK=cv["check"]["ok"],
        CKJUDGE=cv["check"]["judgeable"], CKRATE=cv["check"]["rate"],
        CKBAD=len(cv["check"]["bad"]), CKMISS=len(cv["check"]["miss"]),
        CKMULTI=cv["check"]["multi"], DW=caliber.W_DEFAULT_DIALECT,
        YKROWS=ycheck_rows(), YKN=cv["ycheck"]["n"], YKSEED=cv["ycheck"]["seed"],
        YKOK=cv["ycheck"]["ok"], YKJUDGE=cv["ycheck"]["judgeable"], YKRATE=cv["ycheck"]["rate"],
        YKDIFF=len(cv["ycheck"]["diff"]), YKBAD=len(cv["ycheck"]["bad"]),
        YKWHY=cv["ycheck"]["why"], YINW=round(_W["phonetic"], 2),
        YINUSE="名义 0.12，扣掉方言份额后实际这么多",
        DKROWS=dual_rows(), DKN=cv["dualchk"]["n"], DKSEED=cv["dualchk"]["seed"],
        DKBAD=cv["dualchk"]["bad"],
        DKBUCKETS="、".join("%s %d 行" % (k, v) for k, v in cv["dualchk"]["buckets"].items()),
        DKFLIP=len(dual_flip()), SHW=round(_W["shape"], 2), PHW=round(_W["phonetic"], 2),
        DKANOM=len(cv["dualchk"]["anomalies"]),
        DKOK=cv["dualchk"]["buckets"].get("真多读", 0),
        IMPSH="%.4f" % _IMP["shape"], IMPST="%.4f" % _IMP["stack"],
        IMPTOT="%.4f" % _IMP["total"], IMPTOT2="%.4f" % (2 * _IMP["total"]),
        YKPCT=round(100.0 * cv["ycheck"]["n"] / cv["pool"], 1),
        CKPCT=round(100.0 * cv["check"]["n"] / cv["pool"], 1),
        CHK=chk_html, BARS=weight_bars(), TABLE=rows_table(), CHKLIST=chk_list)


def main() -> int:
    page = build()
    if "--check" in sys.argv:
        old = open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else ""
        # 只比结构：生成时刻每次不同，去掉那一行再比
        import re
        strip = lambda s: re.sub(r"生成于 [0-9\-: ]+", "生成于 X", s)
        if strip(old) == strip(page):
            print("口径页与代码一致")
            return 0
        print("口径页已过期：请重跑 python3 work/p67/mkcaliber.py")
        return 1
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(page)
    print("写出 %s（%.1f KB）" % (OUT, len(page.encode()) / 1024))
    bad = caliber.check()
    print("口径自检：%s" % ("通过" if not bad else "%d 处不一致" % len(bad)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
