# -*- coding: utf-8 -*-
"""P82 版本对照页：把页脚那 73 条抽成可检索的一页，并给每条标「现在还算不算数」。

为什么要有这一页：页脚是这产品最硬的资产——每一条都是一个被证伪过的假设或一次真 bug。
但它长在页面最底下、越写越长，只有作者读得懂顺序；新接手的人看不到「这条为什么现在不适用了」。

数据来源拆成两半，各归其位：
  · 正文（序号／标题／内容）—— 从 web/index.html 的页脚解析，不抄第二份；
  · 状态与依据 —— work/p82/status.csv，人工判定（成立／已被覆盖／仅历史）。

改页脚不重跑本脚本 → naming.tests 的 t_changelog_page 会失败。

用法：
    PYTHONPATH=. python3 work/p82/mkchangelog.py            # 写出 web/changelog.html
    PYTHONPATH=. python3 work/p82/mkchangelog.py --check    # 只比对不写
"""
import csv
import html
import importlib.util
import os
import re
import sys
from string import Template

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)

from naming import __version__ as ENGINE_VER          # noqa: E402

OUT = os.path.join("web", "changelog.html")
STATUS_CSV = os.path.join("work", "p82", "status.csv")
ANCHOR = "这一版和上一版的区别"
STATUSES = ("成立", "已被覆盖", "仅历史")

_spec = importlib.util.spec_from_file_location("mkcaliber", os.path.join("work", "p67", "mkcaliber.py"))
_mk = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mk)
CSS = _mk.CSS


def esc(x) -> str:
    return html.escape(str(x if x is not None else ""), quote=True)


def parse_footer():
    """从 web/index.html 页脚解析条目。两种历史写法都要认：

    A) `N. <b>标题</b>：正文……`
    B) `<span class="mini">N. 标题：正文……</span>`
    C) `\n  <b>N. 标题。</b><span class="mini">正文……</span>`
    只接受序号连续（1,2,3…）的标记——否则正文里出现的「3.」会被当成条目。
    """
    s = open("web/index.html", encoding="utf-8").read()
    i = s.find(ANCHOR)
    assert i > 0, "页脚锚点不见了：%s" % ANCHOR
    seg = s[i:]
    pat = re.compile(r'(?m)(?:^\s*|<span class="mini">)(?:<b>)?(\d+)\.\s*')
    seq, exp = [], 1
    for m in pat.finditer(seg):
        if int(m.group(1)) == exp:
            seq.append((exp, m.start(), m.end()))
            exp += 1
    assert seq, "页脚一条都没解析出来"
    out = []
    def cut(from_pos, limit):
        """一条正文到哪里为止：先看最近的 </span> 或 <br>，都没有才落到下一条。
        P85 修的坑：最后一条后面紧跟着整段内联脚本，旧写法一路吃到文件尾，
        于是「第 76 条」把页面脚本当正文吞了进去。"""
        cands = [x for x in (seg.find("</span>", from_pos), seg.find("<br>", from_pos)) if 0 <= x < limit]
        return min(cands) if cands else limit

    for k, (n, st, en) in enumerate(seq):
        nxt = seq[k + 1][1] if k + 1 < len(seq) else len(seg)
        end = cut(en, nxt)
        body = re.sub(r"<[^>]+>", "", seg[en:end]).strip()
        body = re.sub(r"\s+", " ", body)
        # 标题切分：优先「（第一句短）＋：」，否则用第一个句号前的短句。
        # 历史上有两种写法（`标题：正文` 与 `标题。正文`），按长度判、别写死一种。
        head = body.split("：")[0].strip() if "：" in body else ""
        if head and len(head) <= 50:
            title = head
        else:
            first = body.split("。")[0].strip()
            title = first if len(first) <= 50 else body[:36].rstrip() + "…"
        rest = body[len(title):].lstrip("：。").strip()
        out.append({"n": n, "title": title.rstrip("。"), "body": rest})
    return out


def read_status(items):
    rows = list(csv.DictReader(open(STATUS_CSV, encoding="utf-8")))
    got = {int(r["序号"]): r for r in rows}
    nums = [it["n"] for it in items]
    missing = [n for n in nums if n not in got]
    extra = [n for n in got if n not in nums]
    assert not missing, "status.csv 缺这几条：%s" % missing
    assert not extra, "status.csv 多了这几条（页脚里没有）：%s" % extra
    for n, r in got.items():
        assert r["状态"] in STATUSES, "第 %d 条状态不认识：%s" % (n, r["状态"])
        if r["状态"] != "成立":
            assert (r["依据"] or "").strip(), "第 %d 条说%s，却没写依据" % (n, r["状态"])
    for it in items:
        r = got[it["n"]]
        it["status"], it["why"] = r["状态"], (r["依据"] or "").strip()
    return items


def build() -> str:
    items = read_status(parse_footer())
    cnt = {k: sum(1 for it in items if it["status"] == k) for k in STATUSES}
    tpl = Template("""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>版本对照 · $N 条改动的现状｜起名助手 · 精算版</title>
<style>$CSS
.cl-bar{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:12px 0 6px}
.cl-bar input{font:inherit;font-size:13px;padding:7px 10px;border:1px solid #cfd8e6;border-radius:8px;min-width:220px}
.cl-bar button{font:inherit;font-size:12.5px;padding:6px 12px;border-radius:999px;border:1px solid #cfd8e6;background:#fff;color:#3a4353;cursor:pointer}
.cl-bar button.on{background:#1b2433;color:#fff;border-color:#1b2433}
.cl-bar .hint{font-size:12px;color:#8b95a6}
.cl-item{border-bottom:1px solid #eceff5;padding:12px 2px}
.cl-item .h{display:flex;gap:8px;align-items:baseline;flex-wrap:wrap}
.cl-item .no{font-variant-numeric:tabular-nums;color:#9aa4b4;font-size:12px;min-width:20px}
.cl-item .t{font-weight:600;font-size:13.5px;color:#1b2433}
.cl-item .b{margin:5px 0 0 28px;font-size:12.5px;line-height:1.85;color:#4c5566}
.cl-item .w{margin:4px 0 0 28px;font-size:12px;color:#8a5410}
.chip{font-size:11px;padding:2px 8px;border-radius:999px;white-space:nowrap}
.s-ok{background:#e8f5ee;color:#1c7c54}
.s-old{background:#fdf3e6;color:#8a5410}
.s-hist{background:#eef1f6;color:#5b6572}
.tw{max-height:none}
</style></head><body><div class="wrap">
<header>
  <div class="ver">引擎 <b>$VER</b>　·　$N 条　·　这一页由 <code>work/p82/mkchangelog.py</code> 现算</div>
  <h1>版本对照：$N 条改动，现在还算不算数</h1>
  <p class="sub">页脚每一条都是一次「被证伪」或一个真 bug。<b>但写在页脚里，它只说「当时是这样」，不说「现在还这样」</b>——
  这一页就是补上后半句。内容从页脚解析、不抄第二份；状态与依据在 <code>work/p82/status.csv</code>，人工判定、可核对。</p>
</header>

<div class="card">
  <div class="cl-bar">
    <input id="q" placeholder="搜：方言 / 区间 / bug / 配额…">
    <button data-k="全部" class="on">全部 $N</button>
    <button data-k="成立">成立 $N_OK</button>
    <button data-k="已被覆盖">已被覆盖 $N_OLD</button>
    <button data-k="仅历史">仅历史 $N_HIST</button>
    <span class="hint" id="cnt"></span>
  </div>
  <div class="mini" style="line-height:1.9;margin-bottom:8px">
    <b>成立</b>＝现在仍然这样；<b>已被覆盖</b>＝当时的说法被后来的版本换掉了（依据里写清被哪条换掉）；
    <b>仅历史</b>＝过程记录（体检、走查、验收），本身不是行为承诺，别拿它当现在的规格。
  </div>
  <div id="list">$ITEMS</div>
</div>

<footer>
  <a href="./">← 回说明页</a>　·　<a href="caliber.html">口径页：每个分怎么来的 →</a>　·　<a href="cred.html">字段可信度卡 →</a>　·　<a href="caliber_cases.html">反例集 →</a>　·　<a href="pits.html">姓氏粤语坑清单 →</a>
</footer>
</div>
<script>
(function(){
  var q = document.getElementById('q'), cnt = document.getElementById('cnt');
  var items = [].slice.call(document.querySelectorAll('.cl-item'));
  var btns = [].slice.call(document.querySelectorAll('.cl-bar button'));
  var mode = '全部';
  function apply(){
    var k = (q.value || '').trim(), n = 0;
    items.forEach(function(el){
      var hit = (mode === '全部' || el.getAttribute('data-s') === mode) &&
                (!k || el.textContent.indexOf(k) >= 0);
      el.style.display = hit ? '' : 'none';
      if (hit) n++;
    });
    cnt.textContent = '显示 ' + n + ' 条' + (mode === '全部' ? '' : '（' + mode + '）');
  }
  btns.forEach(function(b){ b.addEventListener('click', function(){
    mode = b.getAttribute('data-k');
    btns.forEach(function(x){ x.classList.toggle('on', x === b); });
    apply();
  }); });
  q.addEventListener('input', apply);
  apply();
})();
</script>
</body></html>
""")
    rows = []
    for it in items:
        cls = {"成立": "s-ok", "已被覆盖": "s-old", "仅历史": "s-hist"}[it["status"]]
        rows.append(
            '<div class="cl-item" data-s="%s"><div class="h"><span class="no">%d</span>'
            '<span class="t">%s</span><span class="chip %s">%s</span></div>'
            '<div class="b">%s</div>%s</div>'
            % (esc(it["status"]), it["n"], esc(it["title"]), cls, esc(it["status"]),
               esc(it["body"]),
               ('<div class="w">依据：%s</div>' % esc(it["why"])) if it["why"] else ""))
    return tpl.safe_substitute(CSS=CSS, VER=esc(ENGINE_VER), N=len(items),
                               N_OK=cnt["成立"], N_OLD=cnt["已被覆盖"], N_HIST=cnt["仅历史"],
                               ITEMS="".join(rows))


def main() -> int:
    page = build()
    if "--check" in sys.argv:
        old = open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else ""
        if old != page:
            print("版本对照页已过期：请重跑 python3 work/p82/mkchangelog.py")
            return 1
        print("版本对照页：与页脚 + status.csv 一致")
        return 0
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(page)
    print("写出 %s（%.1f KB）" % (OUT, os.path.getsize(OUT) / 1024))
    return 0


if __name__ == "__main__":
    sys.exit(main())
