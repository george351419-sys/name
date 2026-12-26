#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""P135 · 发版前一键自检。

为什么有这个东西：这些校验的正确顺序原来只存在人的脑子里。P132 我按顺序跑 14 条，
scan.py 因为缺前置产物失败过一次；P134 我改错文件、被 sync_site.sh 冲掉说明页一次。
两次都不是代码 bug，是「流程记忆」的 bug。

用法：
    python3 work/p135/release.py            # 全量（含联网的 tag 核对）
    python3 work/p135/release.py --offline  # 断网也能跑（跳过 tag 核对）
    python3 work/p135/release.py --quick    # 跳过四套打印（最快的一次约 3 分钟）

它只读不改：所有步骤都是 --check 形态。唯一会写盘的是 print_handoff → work/p109/out/
（那是中间产物，scan 要拿它去扫二维码，重跑会覆盖，不影响交付）。
"""
import os
import re
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)

# 顺序不能乱：print_handoff 要把 PDF 写进 work/p109/out/，scan 才扫得到；
# gold 写 /tmp/gold.json，cmp 读它。
STEPS = [
    ("01 引擎自检",        ["python3", "-m", "naming.tests"],                        "全部自检通过"),
    ("02 冒烟",            ["node", "work/p30/smoke.js"],                            "通过"),
    ("03 一致性",          ["python3", "work/p90/consistency.py", "--check"],        "一致性"),
    ("04 前后端等价·交集", ["node", "work/p44/compare_iv.js"],                       "0.268"),
    ("05 前后端等价·总分", ["node", "work/p44/compare_score.js"],                    "差 +0.000"),
    ("06 方言灵敏度",      ["node", "work/p91/dial_sens.js", "--check"],             "与留档一致"),
    ("07 前缀判定",        ["node", "work/p95/prefix_check.js", "--check"],          "与留档一致"),
    ("08 页面·三路五行",   ["python3", "work/p101/mkwx.py", "--check"],              "通过"),
    ("09 页面·读音字形",   ["node", "work/p102/mkpage.js", "--check"],               "通过"),
    ("10 页面·交接纸",     ["python3", "work/p107/mktie.py", "--check"],             "通过"),
    ("11 交接纸渲染",      ["node", "work/p109/print_handoff.js"],                   "1 页"),
    ("12 二维码回读",      ["python3", "work/p110/scan.py"],                         "55/55"),
    ("13 二维码金标",      ["python3", "work/p109/gold.py"],                         "例"),
    ("14 金标逐格比对",    ["node", "work/p109/cmp.js"],                             "全"),
]

PRINT_STEPS = [
    ("15 打印·报告 19 页", ["node", "work/p83/print_check.js"],   "页"),
    ("16 打印·字盘 128",   ["node", "work/p84/print_plates.js"],  "✓"),
    ("17 打印·单字 56",    ["node", "work/p85/print_single.js"],  "1 页"),
    ("18 打印·卡片 64",    ["node", "work/p105/print_card.js"],   "1 页"),
]

TAG_STEP = ("19 tag 与线上一致", ["node", "work/p132/check_site_tag.js", "--strict"], "一致")


def bad(out: str) -> bool:
    """崩了或者断言红了。注意：num_audit 的 ✗ 是「待人工判队列」，不在这套步骤里。"""
    return ("Traceback (most recent call last)" in out) or ("✗" in out) or ("未通过" in out)


def last_line(out: str, maxlen: int = 54) -> str:
    lines = [l.strip() for l in out.splitlines() if l.strip()]
    if not lines:
        return "（无输出）"
    # 优先取「结论行」：很多自检最后一行是在回显某段源码（比如 mktie 打的是正则），
    # 那行对判断没帮助。先找带通过/一致/✓ 的行，找不到再退回最后一行。
    picked = None
    for l in reversed(lines):
        if ("通过" in l) or ("一致" in l) or ("✓" in l):
            picked = l
            break
    s = picked or lines[-1]
    s = re.sub(r"\s+", " ", s)
    return s if len(s) <= maxlen else s[:maxlen - 1] + "…"


def run(name, cmd, must, results):
    t0 = time.time()
    env = os.environ.copy()
    env["PYTHONPATH"] = ROOT + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=900, env=env)
        out = (p.stdout or "") + (p.stderr or "")
        rc = p.returncode
    except subprocess.TimeoutExpired:
        out, rc = "超时（900 秒）", 124
    except FileNotFoundError as e:
        out, rc = "命令不存在：%s" % e, 127
    dt = time.time() - t0
    ok = (rc == 0) and (not bad(out)) and (must in out)
    results.append((ok, name, dt, last_line(out), " ".join(cmd)))
    return ok


def main():
    offline = "--offline" in sys.argv
    quick = "--quick" in sys.argv

    ver = "?"
    try:
        m = re.search(r'__version__ = "([^"]+)"', open("naming/__init__.py", encoding="utf-8").read())
        ver = m.group(1) if m else "?"
    except Exception:
        pass
    tag = "?"
    try:
        m = re.search(r"name@(site-\d+)/", open("web/index.html", encoding="utf-8").read())
        tag = m.group(1) if m else "?"
    except Exception:
        pass

    print("=" * 74)
    print("起名助手 · 发版自检　　引擎 %s　　前端 tag %s" % (ver, tag))
    print("=" * 74)

    # 11—14 是重活（渲染 55 份纸 + 300dpi 扫二维码，实测约 460 秒），--quick 跳过。
    steps = list(STEPS[:10] if quick else STEPS)
    if not quick:
        steps += PRINT_STEPS
    if not offline:
        steps += [TAG_STEP]

    results = []
    for name, cmd, must in steps:
        tty = sys.stdout.isatty()
        if tty:
            sys.stdout.write("  … %-22s" % name)
            sys.stdout.flush()
        ok = run(name, cmd, must, results)
        ok, name, dt, tail, line = results[-1]
        mark = ("\033[32m✔\033[0m" if ok else "\033[31m✘\033[0m") if tty else ("✔" if ok else "✘")
        sys.stdout.write(("\r" if tty else "") + "  " + mark +
                         " %-22s %6.1fs  %s\n" % (name, dt, tail))
        sys.stdout.flush()

    fails = [r for r in results if not r[0]]
    print("-" * 74)
    if not fails:
        print("结论：可以发。%d 项全过，共 %.0f 秒。" %
              (len(results), sum(r[2] for r in results)))
        if offline:
            print("  （本次 --offline，未核对线上 tag；发版前再跑一次不带参数的）")
        if quick:
            print("  （本次 --quick，未跑四套打印；正式发版前跑全量）")
        return 0

    print("结论：不能发。%d 项未过：" % len(fails))
    for ok, name, dt, tail, line in fails:
        print("  ✘ %-22s %s" % (name, tail))
        print("     重跑：%s" % line)
    return 1


if __name__ == "__main__":
    sys.exit(main())
