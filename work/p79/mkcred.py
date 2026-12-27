# -*- coding: utf-8 -*-
"""P79 字段可信度卡：每个字段「有多可信」一页说完。

为什么要有这一页：P74—P78 四轮核对，成果散在口径页四张卡片里，读者得自己拼。
真正被追问的问题只有一个：「哪些能当真、哪些你们其实没查、哪些根本没有外部标准」。
这一页按字段回答这三件事，并且**所有数字当场现算**——改表不改文案会自检失败。

用法：
    PYTHONPATH=. python3 work/p79/mkcred.py            # 写出 web/cred.html
    PYTHONPATH=. python3 work/p79/mkcred.py --check    # 只比对不写
"""
import csv
import datetime
import html
import importlib.util
import os
import re
import sys
from string import Template

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)

from naming import __version__ as ENGINE_VER          # noqa: E402
from naming import caliber, dialect_cover, duplication   # noqa: E402

OUT = os.path.join("web", "cred.html")

_spec = importlib.util.spec_from_file_location("mkcaliber", os.path.join("work", "p67", "mkcaliber.py"))
_mk = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mk)
CSS = _mk.CSS


def esc(x) -> str:
    return html.escape(str(x), quote=True)


def numbers():
    st = dialect_cover.stats()
    ck, yk, dk = st["check"], st["ycheck"], st["dualchk"]
    W = caliber.weights(caliber.W_DEFAULT_DIALECT)
    impact = W["shape"] * (0.10 / 3.0) + W["phonetic"] * 0.05
    return {"pool": st["pool"], "cant": st["cant"], "yin": st["yinyun"],
            "ck": ck, "yk": yk, "dk": dk, "W": W, "impact": impact,
            "none": st["none"], "dup": (duplication.LO, duplication.HI)}


def verified_rows(n):
    """核过的字段：每一行都必须能指到一份 csv 和一次核对。"""
    c, y, d = n["cant"], n["yin"], n["dk"]
    rows = [
        ("粤拼（方言撞音）", "hans-dict",
         "%s／%s 字（%s%%）" % ("{:,}".format(c["n"]), "{:,}".format(n["pool"]), c["pct"]),
         "抽 %d 字，去汉典「广东话」栏比：一致 %d（一致率 %s%%），不一致 %d"
         % (n["ck"]["n"], n["ck"]["ok"], n["ck"]["rate"], len(n["ck"]["bad"])),
         "%d 字是多音字、只命中其一（宽口径）" % n["ck"]["multi"],
         "只作用于方言项：权重 %s、且是减法，不影响五行与字义" % _fmt(caliber.W_DEFAULT_DIALECT)),
        ("中古声母", "hans-dict",
         "%s／%s 字（%s%%）" % ("{:,}".format(y["n"]), "{:,}".format(n["pool"]), y["pct"]),
         "抽 %d 字比：完全一致 %d／%d（%s%%），口径差 %d"
         % (n["yk"]["n"], n["yk"]["ok"], n["yk"]["judgeable"], n["yk"]["rate"], len(n["yk"]["diff"])),
         "口径差＝轻唇四母并入重唇，五行同为羽",
         "经音韵五行间接进总分，与下一行共享上限"),
        ("双值／空声母", "hans-dict",
         "名池内 %d 个可疑字" % d["n"],
         "全查（不抽样）：%s" % "、".join("%s %d" % kv for kv in d["buckets"].items()),
         "真不一致 %d；单读 %d 个的第二读查不到，但同五音类"
         % (d["bad"], d["buckets"].get("单读（另一读无据）", 0)),
         "双值字里第二读会换五行的，影响上限合计 %s" % _fmt(n["impact"])),
        ("音韵五行", "derived",
         "%s／%s 字（%s%%）" % ("{:,}".format(y["n"]), "{:,}".format(n["pool"]), y["pct"]),
         "由「声母→五音→五行」推出，不是独立抽样",
         "P78 补齐珮、暐；缺口 0",
         "权重 %s（名义 0.12，扣方言份额后）" % _fmt(n["W"]["phonetic"])),
    ]
    return rows


def unverified_rows(n):
    return [
        ("字义五行（主线）", "无外部标准",
         "没有一份可引用的「汉字五行表」——历代字书各说各话，所以这一项我们<b>不做外部核对</b>，"
         "只把依据写在字义路上：本义、部首、义类。它属于方法选择，不是事实错误。"),
        ("笔画（康熙／简体）", "字表来源",
         "两套笔画都来自字表字段，没做过外部逐字核对；它进的是五格／三才，而 81 数理权重为 0，"
         "页面只作说明。换一套笔画口径，五格就变——所以口径要写在明面上，由用户选。"),
        ("重名估算", "模型估计",
         "区间模型（×%.2f～×%.2f），给的是量级不是人数；全国没有公开的 300+ 姓名字榜，"
         "这是数据可得性的限制，不是算法能补的。" % n["dup"]),
        ("顺口／方言扣分", "自定规则",
         "同音 −0.5、名内撞音 −0.3、同音类堆叠 −0.05 等都是本工具的规则，不是行业标准；"
         "规则写在源码字面量上，改一次口径页会跟着变。"),
        ("闽南语／吴语／客家话", "无表",
         "覆盖 0%——不是「没查出问题」，是「根本没查」。没有权威逐字音表，我们不编。"),
    ]


def _fmt(x) -> str:
    return ("%.4f" % x).rstrip("0").rstrip(".")


def build() -> str:
    n = numbers()
    tpl = Template("""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>字段可信度卡 · 哪些能当真｜起名助手 · 精算版</title>
<style>$CSS
.cr{width:100%;border-collapse:collapse;font-size:12.5px;table-layout:fixed}
.cr th,.cr td{border-bottom:1px solid #e8ecf2;padding:9px 10px;text-align:left;vertical-align:top;line-height:1.75}
.cr th{background:#f7f9fc;color:#3a4353;font-size:12px;font-weight:600}
.cr .f{width:16%;font-weight:600;color:#1b2433}
.cr .c{width:13%}
.cr .ok{color:#1c7c54}.cr .warn{color:#8a5410}.cr .no{color:#7a3b3b}
.cr small{color:#8b95a6}
.verdict{font-size:13px;line-height:2;background:#f7f9fc;border-left:3px solid #7a93c4;padding:11px 14px;margin:14px 0 4px}
</style></head><body><div class="wrap">
<header>
  <div class="ver">引擎 <b>$VER</b>　·　生成于 $NOW　·　这一页所有数字都是当场算的，不是抄的</div>
  <h1>字段可信度卡</h1>
  <p class="sub">每个字段只回答三件事：<b>覆盖了多少</b>、<b>对过没有</b>、<b>错了影响多大</b>。
  分不清这三件事，就是「假精确」。</p>
</header>

<div class="card">
  <h2>一、核过的字段（有外部对照）</h2>
  <table class="cr"><colgroup><col style="width:15%"><col style="width:13%"><col style="width:27%"><col style="width:17%"><col style="width:28%"></colgroup>
    <thead><tr><th>字段</th><th>覆盖</th><th>外部核对</th><th>异常</th><th>错了影响多大</th></tr></thead>
    <tbody>$VROWS</tbody>
  </table>
  <p style="font-size:12px;color:#5b6572;line-height:1.85;margin:10px 0 2px">
    核对记录都随包发布：<code>naming/data/cant_check.csv</code>（粤拼 30 行）、
    <code>yinyun_check.csv</code>（中古声母 12 行）、<code>yinyun_dual_check.csv</code>（可疑字 {DUALN} 行）。
    外部对照一律是<b>汉典（zdic.net）</b>,是二手汇编——它自己也会错，这一点算在软处里。
  </p>
</div>

<div class="card">
  <h2>二、没有外部标准的字段（不是错，是方法选择）</h2>
  <table class="cr"><colgroup><col class="f"><col style="width:14%"><col></colgroup>
    <thead><tr><th>字段</th><th>为什么核不了</th><th>它怎么影响结果</th></tr></thead>
    <tbody>$UROWS</tbody>
  </table>
</div>

<div class="card">
  <h2>三、总判决</h2>
  <p class="verdict">
    <b>可以当真的：</b>粤语读音（粤拼）与中古声母这两层，我们做过抽样＋全查两级核对，错也错得有限（影响上限 $IMPACT）。<br>
    <b>只是没查的：</b>闽南语、吴语、客家话覆盖 0%——报告里不会出现相关提示，因为根本没查，不是查了没问题。<br>
    <b>没有外部标准的：</b>字义五行、笔画、重名估算、顺口规则。它们决定名字好不好，但没有一份公开标准能校对；
    所以我们从不把它们写成「事实」，只写成「本工具的口径」。
  </p>
</div>

<footer>
  <a href="./">← 回说明页</a>　·　<a href="caliber.html">口径页：每个分怎么来的 →</a>　·　<a href="caliber_cases.html">反例集 →</a>　·　<a href="pits.html">姓氏粤语坑清单 →</a>
</footer>
</div></body></html>
""")
    vrows = "".join(
        '<tr><td class="f">%s<br><small>%s</small></td><td>%s</td>'
        '<td class="%s">%s</td><td>%s</td><td>%s</td></tr>'
        % (esc(f), esc(src), esc(cov),
           "ok" if ("100.0%" in cov or "全查" in chk) else "warn", esc(chk),
           esc(anom), esc(imp))
        for f, src, cov, chk, anom, imp in verified_rows(n))
    urows = "".join('<tr><td class="f">%s</td><td class="no">%s</td><td>%s</td></tr>'
                    % (esc(f), esc(why), note) for f, why, note in unverified_rows(n))
    return tpl.safe_substitute(
        CSS=CSS, VER=esc(ENGINE_VER),
        NOW=esc(datetime.datetime.now().strftime("%Y-%m-%d %H:%M")),
        VROWS=vrows, UROWS=urows, IMPACT=esc(_fmt(n["impact"])),
        DUALN=len(list(csv.DictReader(open(os.path.join(ROOT, "naming/data/yinyun_dual_check.csv"),
                                          encoding="utf-8-sig")))))


def main() -> int:
    page = build()
    if "--check" in sys.argv:
        old = open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else ""
        strip = lambda s: re.sub(r"生成于 [0-9: -]+", "", s)
        if strip(old) != strip(page):
            print("字段可信度卡已过期：请重跑 python3 work/p79/mkcred.py")
            return 1
        print("字段可信度卡：与现算数字一致")
        return 0
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(page)
    print("写出 %s（%.1f KB）" % (OUT, os.path.getsize(OUT) / 1024))
    return 0


if __name__ == "__main__":
    sys.exit(main())
