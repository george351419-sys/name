# -*- coding: utf-8 -*-
"""P19：辈分字备用表（名池 1,223 字之外、但传统上常作辈分的字）。

只收「人工点名」的经典辈分字，不做字频自动筛选——自动筛出来的是 刀/狗/酒/炸 这类。
字五行/证据/笔画/拼音一律回取成品表 V1.4，不另立口径。
"""
import csv, os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TAB = os.path.join(ROOT, "字义路成品表_V1.4_3590字.csv")
TASTE = os.path.join(ROOT, "naming/data/taste.csv")
OUT = os.path.join(ROOT, "naming/data/gen_extra.csv")

CURATED = (
    "文民超斌世传述训兴庸至中"          # 无定向（中立）但极常见的辈分字
    "禄贵宗祖乾坤显才"                  # 有明确五行
    "克启恒继嗣延绵奕基业绪统"          # 承续类
    "维纲纪经纬"                        # 秩序类
    "光宗耀祖"                          # 宗族类（重复的自动去重）
)

taste = {r["字"] for r in csv.DictReader(open(TASTE, encoding="utf-8-sig"))}
rows = {r["字"]: r for r in csv.DictReader(open(TAB, encoding="utf-8-sig"))}

out, skipped = [], []
for ch in dict.fromkeys(CURATED):
    if ch in taste:
        continue                        # 已在名池，无需备用
    r = rows.get(ch)
    if not r or r.get("status", "approved") != "approved":
        skipped.append(ch); continue
    out.append(r)

with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["字", "拼音", "五行值", "置信档", "依据", "康熙笔画", "简体笔画",
                                     "音韵五行", "五音", "粤拼", "字频", "频次名次", "稀缺度"])
    w.writeheader()
    for r in out:
        w.writerow({k: r.get(k, "") for k in w.fieldnames})
print("辈分备用字", len(out), "：", "".join(r["字"] for r in out))
print("跳过", "".join(skipped) or "无")
