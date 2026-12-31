# -*- coding: utf-8 -*-
"""P68：口径页配一份「反例集」——什么情况下这份报告不该当真。

为什么要有这一页：口径页讲的是「每个分怎么算」，但真正会被追问的是「那它什么时候算错」。
这一页挑 6 个具体情况，每个都用**引擎现算的真实数字**（不是举例说明、不是编的），
并写清「如果你家是这种情况，该怎么看这份报告」。

和口径页一样，它不是手写的：整页由本脚本渲染，数字全部当场算出来。
改引擎不重跑本脚本 → `naming.tests` 的 `t_caliber_cases` 会失败。

用法：
    PYTHONPATH=. python3 work/p68/mkcases.py            # 写出 web/caliber_cases.html
    PYTHONPATH=. python3 work/p68/mkcases.py --check    # 只比对，不写；不一致退出码 1
"""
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
from naming import dialect, duplication, service, shuli81   # noqa: E402

OUT = os.path.join("web", "caliber_cases.html")

# 与口径页共用同一份 CSS，不手抄第二份样式
_spec = importlib.util.spec_from_file_location("mkcaliber", os.path.join("work", "p67", "mkcaliber.py"))
_mk = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mk)
CSS = _mk.CSS

# P44 实测：Python 与前端 JS 两套实现对同一批 24 例区间的最大相对偏差。
# 这个数不是估的，是 work/p44/compare_iv.js 跑出来的结论行；改动任一侧都要重测。
IV_DEV_TXT = "0.268%"
IV_DEV_SRC = "work/p44/compare_iv.js（24 例金标，Python ↔ 前端 JS 两侧对同一批名字的区间）"


def esc(x) -> str:
    return html.escape(str(x), quote=True)


def _y(n: float) -> str:
    """人/年 的显示：小于 10 给一位小数，大于 10 给两位有效整数感觉。"""
    if n < 1:
        return "%.2f" % n
    if n < 10:
        return "%.1f" % n
    return "{:,.0f}".format(n)


def case_old_name():
    """老名字：全龄口径与同龄口径差了两个数量级。"""
    a = duplication.estimate("王秀英", "王")
    b = duplication.estimate("张伟", "张")
    return {
        "no": 1, "key": "old_name",
        "title": "老名字会被「同龄口径」严重低估",
        "rows": [
            # 注意：all_age 已经按姓氏占比折算成「同姓」量，不是全国总量，文案不能说成全国
            ("王秀英", "全龄同姓（王）约 %s 人" % "{:,.0f}".format(a["all_age"]),
             "同龄口径 %s 人/年　·　全国双字名第 1" % _y(a["per_year"])),
            ("张伟", "全龄同姓（张）约 %s 人" % "{:,.0f}".format(b["all_age"]),
             "同龄口径 %s 人/年　·　全国单字名第 1" % _y(b["per_year"])),
        ],
        "why": "「同龄口径」只数 2020 年前后出生的孩子，老名字那一代人早生完了；"
               "全龄口径数的是各年龄段加总。两者单位都不同：一个是人/年，一个是人（总量）。",
        "read": "如果你家在意的名字属于上一代（建国、秀英、伟、芳这种），报告里「同名／年」那一列会偏低，"
                "不要当成「这名字没人用」；请改看「全国同名（全龄）」那一行。系统不会把两者相加，也不会换算。",
        "cal": "dup_char / dup_all 两行",
    }


def case_sound_span():
    """同音上界：族越不完整，上界越宽。"""
    a = duplication.sound_prob_iv("子涵")
    b = duplication.sound_prob_iv("仁馥")
    return {
        "no": 2, "key": "sound_span",
        "title": "同音区间有多宽，取决于那个音在名池里收得全不全",
        "rows": [
            ("子涵", "上界／下界 = ×%.2f" % a["ratio"], "音节 zi／han 在池内各有 %d／%d 字" %
             (a["per"][0]["pool"], a["per"][1]["pool"])),
            ("仁馥", "上界／下界 = ×%.2f" % b["ratio"], "音节 ren／fu 在池内只有 %d／%d 字" %
             (b["per"][0]["pool"], b["per"][1]["pool"])),
        ],
        "why": "同音人数 = 名池里同音节所有字的用字占比求和，再加「池外还可能有字」的那一份。"
               "池内收得越全，池外可能漏的越少，区间就越窄；收得少，上界只能放宽到规则上限。",
        "read": "看到「同音 12.8—67.2 人/年」这种宽口径，意思不是「估计 67」，而是「最多可能 67」。"
                "子涵这种常见音区间窄、可信；仁馥这种冷音区间宽、只够判断「很少」这一个量级。",
        "cal": "dup_sound 一行",
    }


def case_stroke():
    """双口径：同一个名字，换一套笔画，五格整组变。"""
    kx = shuli81.numbers("陈", "琬仁", "kx")
    cn = shuli81.numbers("陈", "琬仁", "cn")
    formula = {"天格": "姓＋1", "人格": "姓＋名1", "地格": "名1＋名2",
               "外格": "名末＋1（本例两口径恰好都是 5）", "总格": "三字笔画合计"}
    rows = [(k, "%d → %d" % (kx[k], cn[k]), formula.get(k, "")) for k in kx]
    return {
        "no": 3, "key": "stroke",
        "title": "同一名字换一套笔画口径，五格数整组变成另一套",
        "rows": rows,
        "why": "五格 = 姓与名的笔画相加。康熙笔画数的是繁体字形笔画，现代简体数的是今天写的字形笔画；"
               "两者对同一个字常常差 1—3 画。民间的 81 数表只吃笔画，所以它会给出两套不同的结论。",
        "read": "如果你看到某个网站在说「这个名字五格大凶／大吉」，第一句该问：他用的是哪套笔画？"
                "换一套，结论就可能反过来——这正是本系统<b>不输出吉凶、也不因吉数加分</b>的原因"
                "（五格与数理在口径表里权重恒 0，只作说明）。",
        "cal": "wuge 一行（权重 0）",
    }


def case_dialect():
    """粤语：只扣分、不加分。"""
    lib = service.get_lib()
    a = dialect.scan([lib.by_ch["李"], lib.by_ch["思"], lib.by_ch["书"]])
    b = dialect.scan([lib.by_ch["李"], lib.by_ch["思"], lib.by_ch["诗"]])
    return {
        "no": 4, "key": "dialect",
        "title": "粤语这一项只扣分，而且只在粤语区该开",
        "rows": [
            ("李思书", "方言分 %.1f" % a["score"], a["note"]),
            ("李思诗", "方言分 %.1f" % b["score"], b["note"]),
        ],
        "why": "粤语读音下，「书」（syu1）与「输」同音、「诗」与「思」同音节，读起来会被起外号。"
               "这一项按权重（默认 0.05）从八项里让出预算，且只扣不加——没撞音就是满分 1，不会因为「粤语好听」加分。",
        "read": "家里说粤语、孩子在粤／港／澳长大，把权重调到 0.10—0.15 有意义；"
                "普通话环境调到 0，这一项就完全不参与——没有「不填就吃亏」的问题，因为它是减法。",
        "cal": "dialect 一行",
    }


def case_tie():
    """差 0.001 = 并列：差得比模型自己的分辨率还小。"""
    # P144：默认值改成「带筛选开／双主用放开／字形 5%」之后，原来那对并列会被这三项推开，
    # 所以这一例固定关掉它们，只看「分数分辨率」这件事本身（并列是分辨率问题，不是参数问题）。
    # P195：默认档改 S＋A 后，这一例固定用 S 档——案例页印的那一对并列必须仍能复现。
    p, c = service.run("李", birth="2026-12-21 10:00", sex="female", top=3,
                       band="off", dual="off", shape_w=0.0, pool_mode="s")
    a, b = c[0], c[1]
    gap = a.score - b.score
    return {
        "no": 5, "key": "tie",
        "title": "差 0.001 分不是「略好」，是并列",
        "rows": [
            (a.name, "综合分 %.4f" % a.score, "第 1 名"),
            (b.name, "综合分 %.4f" % b.score, "第 2 名，差 %.4f" % gap),
        ],
        "why": "同一个名字的同名区间，换 Python 引擎算还是换浏览器里那套 JS 算，结果最多差 %s（实测）；"
               "换算成分数就是千分之几。差 0.001 这种量级，落在模型自己的误差里。" % IV_DEV_TXT,
        "read": "前两名差在 0.003 以内时，别按名次选。这一版报告会说「实际等于并列」，"
                "你可以按读音、按字义、按家里人的偏好定，而不是按那 0.001。",
        "cal": "dup_char 一行 + 报告「差一条」的容差说明",
    }


def case_quota():
    """放宽配额换不到更好的名字，只换掉几个。"""
    p1, a = service.run("陈", birth="2026-12-21 10:00", sex="female", top=10)
    p2, b = service.run("陈", birth="2026-12-21 10:00", sex="female", top=10, rad_q=5, sem_q=5)
    A = [x.name for x in a]
    B = [x.name for x in b]
    keep = len(set(A) & set(B))
    out = [n for n in A if n not in B]
    inn = [n for n in B if n not in A]
    return {
        "no": 6, "key": "quota",
        "title": "把配额放宽，买不到更好的名字，只换掉几个",
        "rows": [
            ("默认（部首 ≤4／义类 ≤3）", "前 10 名", "、".join(A[:5]) + " …"),
            ("放宽（部首 ≤5／义类 ≤5）", "前 10 名", "、".join(B[:5]) + " …"),
        ],
        "why": "配额不是「门槛」，是「同一个部首／义类最多进几个」。放宽它不会让被拦下的名字变好，"
               "只会让原来排在后面的同部首名字挤进来。同一副命盘实测：前 10 名里 %d 个重合，"
               "换掉的是 %s，进来的是 %s。" % (keep, "、".join(out) or "无", "、".join(inn) or "无"),
        "read": "「为什么没有我喜欢的那个字」十有八九不是门槛问题，是那个字本身在这一盘里分不够，"
                "或者和已有的字撞了部首／义类配额。放宽只能换来「更挤」，换不来「更好」。",
        "cal": "配额不进口径表（它是筛子，不是分项）；报告里有「每道闸拦掉多少」",
    }


CASES = [case_old_name, case_sound_span, case_stroke, case_dialect, case_tie, case_quota]


def cards() -> str:
    out = []
    for fn in CASES:
        c = fn()
        rows = "".join(
            '<tr><td class="k">%s</td><td class="v">%s</td><td class="n">%s</td></tr>' % (esc(a), b if fn is not case_stroke else esc(b), esc(t))
            for a, b, t in c["rows"])
        out.append("""
<div class="case">
  <div class="ct"><span class="num">%d</span>%s</div>
  <table class="mini-t"><tbody>%s</tbody></table>
  <p class="lab">为什么是这样</p><p>%s</p>
  <p class="lab">如果你家是这种情况，怎么看这份报告</p><p class="read">%s</p>
  <p class="calref">对应口径表：%s</p>
</div>""" % (c["no"], esc(c["title"]), rows, c["why"], c["read"], esc(c["cal"])))
    return "".join(out)


EXTRA_CSS = """
.case{background:#fff;border:1px solid #e6e9ef;border-radius:10px;padding:18px 18px 14px;margin:0 0 16px}
.ct{font-size:16.5px;font-weight:600;margin:0 0 10px;line-height:1.5}
.num{display:inline-block;min-width:24px;height:24px;line-height:24px;text-align:center;border-radius:6px;
     background:#133c9a;color:#fff;font-size:13px;margin-right:9px;vertical-align:2px}
table.mini-t{width:100%;border-collapse:collapse;font-size:13px;margin:2px 0 6px}
table.mini-t td{padding:7px 9px;border-bottom:1px solid #eef0f4;vertical-align:top}
/* 第 6 例的标签是「默认（部首 ≤4／义类 ≤3）」这种长句，第一版用 nowrap + 96px 会压到下一列上 */
td.k{font-weight:600;white-space:normal;width:37%;padding-right:14px}
td.v{font-variant-numeric:tabular-nums;width:auto}
td.n{color:#5b6572}
.lab{font-size:12px;color:#133c9a;font-weight:600;letter-spacing:.04em;margin:12px 0 3px}
.case p{margin:0 0 4px;font-size:13.5px;line-height:1.75;color:#2a3341}
.case p.read{color:#1d2430;background:#f5f8ff;border-left:3px solid #133c9a;padding:8px 11px;border-radius:0 6px 6px 0}
.calref{font-size:12px;color:#8b95a6;margin-top:10px}
"""


def build() -> str:
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    tpl = Template("""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>反例集 · 这份报告什么时候不该当真｜起名助手 · 精算版</title>
<style>$CSS $EXTRA</style></head><body><div class="wrap">

<h1>反例集：什么时候这份报告不该当真</h1>
<div class="lead">
  口径页讲的是「每个分怎么算」，这一页讲「它什么时候会算错」。六个情况全部用引擎<b>现算</b>的真实数字，
  不是举例说明。引擎 <b>$VER</b>　·　生成于 $NOW
</div>

<div class="note">
  <b>先说清这一页的立场：</b>一个工具说自己「在什么情况下不可靠」，比说自己「有多准」更值得信。
  下面六条，每一条都可能让报告给出的排序不值得照抄——我把它们写在最前面，而不是藏在页脚。
</div>

$CARDS

<div class="case" style="border-color:#f2e4b3;background:#fffbe8">
  <div class="ct"><span class="num" style="background:#9a5313">✓</span>这六条的共同点</div>
  <p>它们都不是「代码有 bug」，而是<b>模型的分辨率边界</b>：老名字的量级、同音族的完整度、
  笔画口径的选择、方言是否适用、分数差是否小于误差、配额是筛子不是门槛。
  代码可以越写越准，但这六条永远存在——所以报告里每一处都写了边界，而不是只给一个排名。</p>
</div>

<footer>
  <a href="./">← 回说明页</a>　·　<a href="caliber.html">口径页：每个分怎么算 →</a>　·　<a href="share.html">看一份示例报告</a>　·　<a href="pits.html">姓氏粤语坑清单 →</a><br>
  页面由 <code>work/p68/mkcases.py</code> 生成，数字当场算；改引擎不重跑本脚本，测试会失败。<br>
  区间两端口径误差来源：$IVSRC。<br>
  这一页不含任何出生信息，也不需要 JS——可以打印、存 PDF、直接发给家人。
</footer>
</div></body></html>
""")
    return tpl.safe_substitute(CSS=CSS, EXTRA=EXTRA_CSS, VER=esc(ENGINE_VER), NOW=esc(now),
                               CARDS=cards(), IVSRC=esc(IV_DEV_SRC))


def main() -> int:
    page = build()
    if "--check" in sys.argv:
        old = open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else ""
        strip = lambda s: re.sub(r"生成于 [0-9\-: ]+", "生成于 X", s)
        if strip(old) == strip(page):
            print("反例集与引擎一致")
            return 0
        print("反例集已过期：请重跑 python3 work/p68/mkcases.py")
        return 1
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(page)
    print("写出 %s（%.1f KB，%d 例）" % (OUT, len(page.encode()) / 1024, len(CASES)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
