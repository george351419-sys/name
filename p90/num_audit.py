#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""P90 数字审计：界面上出现的每个「像指标的数」，要么在登记表里有出处，要么同屏带出处标记。

为什么要有这一条：P87—P89 三轮反复出现同一类问题——数字在界面、出处在小字、理由在第 80 条。
人力搬运解决不了，只能把「数字与出处必须同屏」做成可执行的检查。

口径（先窄后宽，宁漏不误）：
  · 只看 HTML 的**可见文本**（剥掉 <style>/<script>/标签），不审 CSS 与代码里的数字；
  · 只抓「带单位或带百分号」的数：`人` `年` `倍` `分` `%` `字` `画` `条` `例` `页` `KB` `MB` `GB`；
  · 年份（1900—2099 的整数）、页脚条号、序号类由 SKIP 名单放行；
  · 同屏判定：该数字前后 40 字内出现「出处／来源／官方／实测／见页脚／见第／查／报告／假设／无出处」之一。
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PROV = os.path.join(ROOT, "work", "p90", "prov.json")
FILES = ["web/index.html", "web/caliber.html", "web/caliber_cases.html", "web/cred.html", "web/changelog.html"]
UNIT = r"(?:%|人|年|倍|分|字|画|条|例|份|页|个|KB|MB|GB)"
NUM = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s*" + UNIT)
MARK = ("出处", "来源", "官方", "实测", "见页脚", "见第", "查", "报告", "假设", "无出处", "依据", "推导")


def visible_text(html):
    s = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", html)
    s = re.sub(r"(?s)<[^>]+>", " ", s)
    s = (s.replace("&nbsp;", " ").replace("&amp;", "&").replace("&lt;", "<")
           .replace("&gt;", ">").replace("&quot;", '"'))
    return re.sub(r"\s+", " ", s)


def load_prov():
    if not os.path.exists(PROV):
        return {}
    with open(PROV, encoding="utf-8") as f:
        return json.load(f)


def audit(path, prov):
    txt = visible_text(open(path, encoding="utf-8").read())
    rows, seen = [], set()
    for m in NUM.finditer(txt):
        raw = m.group(1)
        val = raw.replace(",", "")
        # 年份 / 序号放行
        if re.fullmatch(r"(19|20)\d\d", val):
            continue
        if val in seen:
            continue
        ctx = txt[max(0, m.start() - 90):m.end() + 90]
        pre = txt[max(0, m.start() - 4):m.start()]
        # 序号与量词噪音：「第 1 字」「第 2 条」「1 个字的名字」——不是指标
        if "第" in pre:
            continue
        if re.fullmatch(r"[0-9]", val) and re.fullmatch(r"(?:字|个|条|页|份|例)", m.group(0)[len(m.group(1)):].strip().replace(" ", "") or "字"):
            continue
        seen.add(val)
        key = val.rstrip("0").rstrip(".") if "." in val else val
        hit = prov.get(val) or prov.get(key)
        marked = any(k in ctx for k in MARK)
        rows.append({"file": path, "num": raw, "ctx": ctx.strip(), "prov": hit,
                     "ok": bool(hit) or marked})
    return rows


def main():
    prov = load_prov()
    rows = []
    for f in FILES:
        p = os.path.join(ROOT, f)
        if os.path.exists(p):
            rows += audit(p, prov)
    miss = [r for r in rows if not r["ok"]]
    print("扫描 %d 个文件｜带单位的数值 %d 个（去重）｜同屏有出处或已登记 %d｜裸数 %d"
          % (len(FILES), len(rows), len(rows) - len(miss), len(miss)))
    for r in miss[:60]:
        print("  ✗ %-22s %-8s %s" % (r["file"].split("/")[-1], r["num"], r["ctx"][:66]))
    if "--check" in sys.argv and miss:
        sys.exit(1)


if __name__ == "__main__":
    main()
