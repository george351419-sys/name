# -*- coding: utf-8 -*-
"""V1.4 xlsx：主表 21 列（字义＋康熙/简体笔画＋音韵并表＋字频）。"""
import csv, json, collections, os
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
rows = list(csv.DictReader(open(os.path.join(ROOT, "字义路成品表_V1.4_3590字.csv"), encoding="utf-8-sig")))
NY = ("无定向", "缺据")
wb = Workbook(); thin = Side(style="thin", color="B8C7D9")


def hdr(ws, n):
    for i in range(1, n + 1):
        c = ws.cell(1, i); c.fill = PatternFill("solid", fgColor="133C9A")
        c.font = Font(name="微软雅黑", bold=True, color="FFFFFF", size=11)
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def wid(ws, w):
    for i, x in enumerate(w, 1):
        ws.column_dimensions[get_column_letter(i)].width = x


def body(ws, wrap, center):
    for row in ws.iter_rows(min_row=2, max_row=ws.max_row, max_col=ws.max_column):
        for c in row:
            c.font = Font(name="微软雅黑", size=10)
            c.alignment = Alignment(vertical="center", wrap_text=c.column in wrap,
                                    horizontal="center" if c.column in center else "left")


ap = [r for r in rows if r["status"] == "approved"]
c_wx = collections.Counter(r["五行值"] for r in ap)
yval = sum(v for k, v in c_wx.items() if k not in NY)
kx_diff = sum(1 for r in rows if r["康熙笔画"] and r["简体笔画"] and r["康熙笔画"] != r["简体笔画"])
sl_diff = sum(1 for r in rows if r["数理五行康熙"] and r["数理五行简体"] and r["数理五行康熙"] != r["数理五行简体"])
yy_n = sum(1 for r in rows if r["音韵五行"])
yy_same = sum(1 for r in rows if r["音韵五行"] and r["音韵五行"] == r["五行值"])
yy_gr = collections.Counter(r["音韵证据等级"] for r in rows if r["音韵五行"])
no_freq = sum(1 for r in rows if r["字频"] in ("", "0"))

ws = wb.active; ws.title = "00 说明与改动"
L = [
 ["字义路成品表 V1.4（3590 字 · 字义＋音韵并表＋双口径笔画）", "", ""],
 ["规范", "V2.0（P28—P30）＋ P18 窄口径 ＋ P31 status 隔离", "https://my.feishu.cn/docx/Eoh5d4slvoIxvixXswAcdA4Jnrg"],
 ["本版性质", "在 V1.2 的 3,590 行上横向补 11 列，不改任何已有取值、不动位次", ""],
 ["", "", ""],
 ["一、新增列", "", ""],
 ["康熙笔画", "康熙字典口径：部首笔画＋残笔；简体字取繁体字身（为→爲 12、说→說 14）", "抽样 27 字与汉典「康熙笔画」逐字一致"],
 ["简体笔画", "现代规范笔画（Unihan kTotalStrokes）", "写字、签名、笔画输入的直观口径"],
 ["数理五行康熙 / 简体", "尾数法：1/2 木、3/4 火、5/6 土、7/8 金、9/0 水", "两列同时给出，供五格计算切换"],
 ["音韵五行 / 五音 / 中古声母 / 音韵证据等级", "并自《字五行_8105字音韵路 V2.2》01 全量8105", "只作旁证与音韵辅助，不覆盖字义路取值"],
 ["字频 / 频次名次 / 稀缺度", "rime-essay 语料字频（44 万词条按频次排序）", "代理指标，非出生登记姓名频次"],
 ["粤拼 / 粤声母 / 粤韵母 / 粤声调", "Unihan 15.0.0 kCantonese（Jyutping），广州话口音", "全表 3,590 字覆盖 100%；香港 n/l 混读不作细分"],
 ["方言来源 / 在名池", "unihan＝有粤拼；在名池＝属 1,200 宜名池", "闽南语、吴语（含台州话）无权威开放单字音表，未接，属数据缺口"],
 ["", "", ""],
 ["二、读数", "", ""],
 ["覆盖", "音韵并表 %d/3590（%.1f%%）；字频可用 %d/3590" % (yy_n, 100.0 * yy_n / len(rows), len(rows) - no_freq), ""],
 ["两口径差异", "笔画不同 %d 字；数理五行不同 %d 字" % (kx_diff, sl_diff), "这是必须让用户选口径的直接原因"],
 ["双路同值", "音韵五行与字义五行同值 %d 字（%.1f%%）" % (yy_same, 100.0 * yy_same / yy_n), "两路体系不同，同值属巧合，不作一致性验收"],
 ["音韵证据", "｜".join("%s %d" % (k, v) for k, v in yy_gr.most_common()), ""],
 ["字义五行(approved %d)" % len(ap), "木 %d｜火 %d｜土 %d｜金 %d｜水 %d｜无定向 %d｜有值 %d（%.1f%%）"
  % (c_wx["木"], c_wx["火"], c_wx["土"], c_wx["金"], c_wx["水"], c_wx["无定向"], yval, 100.0 * yval / len(ap)), ""],
 ["", "", ""],
 ["三、口径与纪律", "", ""],
 ["不改旧判", "V1.2 的 3,590 条逐字保留，本版只加列", ""],
 ["康熙缺字", "垱、嶅、潵 三字 Unihan 无部首笔画，暂以简体笔画代替并标记", ""],
 ["音韵待核", "音韵路 37 条证据等级为「待核」，并表时保留该标记，引擎按低权重使用", ""],
 ["81 数理吉凶", "不设列、不落吉凶判定；只在报告里作附属说明，权重 0", "理由见引擎 README「为什么不采用」"],
]
for r in L:
    ws.append(r)
wid(ws, [34, 96, 52]); body(ws, wrap=(2, 3), center=(1,))
for i in range(1, ws.max_row + 1):
    ws.cell(i, 1).font = Font(name="微软雅黑", size=11, bold=(i == 1))

ws = wb.create_sheet("01 主表3590")
hdr_row = ["位次", "字", "拼音", "五行值", "置信档", "依据", "备值", "口径标记", "来源批次", "status",
           "康熙笔画", "简体笔画", "数理五行康熙", "数理五行简体", "音韵五行", "五音", "中古声母",
           "音韵证据等级", "字频", "频次名次", "稀缺度",
           "粤拼", "粤声母", "粤韵母", "粤声调", "方言来源", "在名池"]
ws.append(hdr_row)
for r in rows:
    ws.append([int(r["位次"]), r["字"], r["拼音"], r["五行值"], r["置信档"], r["依据"], r["备值"],
               r["口径标记"], r["来源批次"], r["status"],
               int(r["康熙笔画"]) if r["康熙笔画"] else None,
               int(r["简体笔画"]) if r["简体笔画"] else None,
               r["数理五行康熙"], r["数理五行简体"], r["音韵五行"], r["五音"], r["中古声母"],
               r["音韵证据等级"],
               int(r["字频"]) if r["字频"] else 0,
               int(r["频次名次"]) if r["频次名次"] else None,
               float(r["稀缺度"]) if r["稀缺度"] else None,
               r["粤拼"], r["粤声母"], r["粤韵母"], r["粤声调"], r["方言来源"],
               "是" if r["在名池"] == "1" else ""])
hdr(ws, 27)
wid(ws, [7, 7, 11, 9, 8, 88, 8, 14, 28, 10, 10, 10, 12, 12, 10, 10, 12, 12, 10, 10, 10,
         10, 9, 9, 8, 11, 8])
body(ws, wrap=(6,), center=tuple(range(1, 6)) + tuple(range(7, 28)))
ws.freeze_panes = "C2"; ws.auto_filter.ref = "A1:AA%d" % ws.max_row

ws = wb.create_sheet("02 双口径抽样")
ws.append(["字", "康熙笔画", "简体笔画", "差", "数理五行康熙", "数理五行简体", "数理是否变化"])
cnt = 0
for r in rows:
    if r["康熙笔画"] and r["简体笔画"] and r["康熙笔画"] != r["简体笔画"]:
        ws.append([r["字"], int(r["康熙笔画"]), int(r["简体笔画"]),
                   int(r["康熙笔画"]) - int(r["简体笔画"]), r["数理五行康熙"], r["数理五行简体"],
                   "是" if r["数理五行康熙"] != r["数理五行简体"] else "否"])
        cnt += 1
        if cnt >= 300:
            break
hdr(ws, 7); wid(ws, [8, 11, 11, 7, 14, 14, 14]); body(ws, wrap=(), center=(1, 2, 3, 4, 5, 6, 7))
ws.freeze_panes = "A2"

ws = wb.create_sheet("03 音韵并表覆盖")
ws.append(["项目", "数值", "说明"])
for k, v, note in [
    ("并表字数", yy_n, "自音韵路 V2.2 01 全量8105 匹配"),
    ("覆盖率", "%.1f%%" % (100.0 * yy_n / len(rows)), ""),
    ("与字义五行同值", yy_same, "两路体系不同，不作验收口径"),
    ("证据 qieyun", yy_gr.get("qieyun", 0), "切韵/广韵系，最高"),
    ("证据 multi_source", yy_gr.get("multi_source", 0), ""),
    ("证据 third_source", yy_gr.get("third_source", 0), ""),
    ("证据 post_qieyun", yy_gr.get("post_qieyun", 0), ""),
    ("证据 待核", yy_gr.get("待核", 0), "引擎按低权重使用"),
]:
    ws.append([k, v, note])
hdr(ws, 3); wid(ws, [22, 12, 44]); body(ws, wrap=(3,), center=(2,))

ws = wb.create_sheet("04 字频分布")
ws.append(["稀缺度区间", "字数", "含义"])
bins = [("0.90—1.00", 0.90, 1.01, "极稀，重名压力最小"),
        ("0.75—0.90", 0.75, 0.90, "偏稀"),
        ("0.50—0.75", 0.50, 0.75, "中性"),
        ("0.30—0.50", 0.30, 0.50, "偏常用"),
        ("0.00—0.30", 0.00, 0.30, "极常用，重名压力大")]
for name, lo, hi, note in bins:
    n = sum(1 for r in rows if r["稀缺度"] and lo <= float(r["稀缺度"]) < hi)
    ws.append([name, n, note])
hdr(ws, 3); wid(ws, [14, 10, 34]); body(ws, wrap=(3,), center=(2,))

out = os.path.join(ROOT, "字义路成品表_V1.4_3590字.xlsx")
wb.save(out)
print("saved", out, "| 主表", ws.max_row, "| 笔画差", kx_diff, "数理差", sl_diff, "音韵", yy_n, "同值", yy_same)
