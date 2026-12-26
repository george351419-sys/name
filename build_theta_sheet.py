# -*- coding: utf-8 -*-
"""jqx 尖团 θ 测算表 V1 —— 数据来自 payload.json"""
import json, math
from copy import copy
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

P = json.load(open('/tmp/payload.json'))
OUT = "/home/user/Doubao/chats/38461192043542018/字五行_jqx尖团θ测算_V1.xlsx"

PAL = {"title": "3370FF", "sub": "133C9A", "head": "E1EAFF", "line": "B8C7D9", "note": "F5F7FA"}
LINE = Side(style="thin", color=PAL["line"])
OK = PatternFill("solid", fgColor="E9F7EF")
WARN = PatternFill("solid", fgColor="FFF2CC")


def head(ws, row, cols, widths):
    for i, h in enumerate(cols, 1):
        c = ws.cell(row=row, column=i, value=h)
        c.fill = PatternFill("solid", fgColor=PAL["head"])
        c.font = Font(name="微软雅黑", bold=True, color=PAL["sub"], size=10)
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        b = copy(c.border); b.bottom = LINE; c.border = b
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w


def banner(ws, title, sub, ncol, h2=True):
    last = get_column_letter(ncol)
    ws.merge_cells(f"A1:{last}1")
    c = ws["A1"]
    c.value = title
    c.fill = PatternFill("solid", fgColor=PAL["title"])
    c.font = Font(name="微软雅黑", bold=True, color="FFFFFF", size=13)
    c.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[1].height = 30
    if h2 and sub:
        ws.merge_cells(f"A2:{last}2")
        s = ws["A2"]
        s.value = sub
        s.font = Font(name="微软雅黑", color="6B7280", size=9)
        s.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True, indent=1)
        ws.row_dimensions[2].height = 20


wb = Workbook()

# ---------------- 00 结论 ----------------
ws = wb.active
ws.title = "00 结论"
ws.column_dimensions["A"].width = 30
ws.column_dimensions["B"].width = 16
ws.column_dimensions["C"].width = 16
ws.column_dimensions["D"].width = 16
ws.column_dimensions["E"].width = 46
banner(ws, "j/q/x 尖团 θ 测算 · 结论页", "θ＝j/q/x 字里「牙源（团音）」所占比例；θ>15% 才值得拆两套 initial。数据见 02/03/04 页。", 5)

r = 4
ws.cell(r, 1, "一、θ 的两个口径（常用 3500 字表）").font = Font(name="微软雅黑", bold=True, size=11, color=PAL["sub"])
r += 1
head(ws, r, ["口径", "牙源", "齿源", "θ", "说明"], [30, 16, 16, 16, 46])
r += 1
base = r
rows = [
    ("按字数（等权）", "=COUNTIF('02 jqx子集633'!E:E,\"牙（团）\")", "=COUNTIF('02 jqx子集633'!E:E,\"齿（尖）\")",
     "每个字一票，生僻字与「嘉、欣」同权"),
    ("按取名用字频次", "=SUMIF('02 jqx子集633'!E:E,\"牙（团）\",'02 jqx子集633'!F:F)",
     "=SUMIF('02 jqx子集633'!E:E,\"齿（尖）\",'02 jqx子集633'!F:F)", "用 jieba 单字词频加权，贴近实际偏色风险"),
]
for name, a, b, note in rows:
    ws.cell(r, 1, name).font = Font(name="微软雅黑", size=10)
    ws.cell(r, 1).alignment = Alignment(vertical="center", indent=1)
    for col, f in ((2, a), (3, b)):
        c = ws.cell(r, col, f); c.font = Font(name="微软雅黑", size=10)
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.number_format = '#,##0'
    c = ws.cell(r, 4, f"=B{r}/(B{r}+C{r})")
    c.font = Font(name="微软雅黑", bold=True, size=11, color=PAL["sub"])
    c.alignment = Alignment(horizontal="center", vertical="center")
    c.number_format = '0.0%'; c.fill = OK
    n = ws.cell(r, 5, note); n.font = Font(name="微软雅黑", size=9, color="6B7280")
    n.alignment = Alignment(vertical="center", wrap_text=True, indent=1)
    ws.row_dimensions[r].height = 26
    r += 1

r += 1
ws.cell(r, 1, "二、结论").font = Font(name="微软雅黑", bold=True, size=11, color=PAL["sub"])
r += 1
concl = [
    ("θ 保守值（取两者较大）", f"=MAX(D{base},D{base+1})", "0.0%", "按用户口径：两个都算、取保守"),
    ("阈值", 0.15, "0.0%", "C17 暂缓时定的门槛"),
    ("判定", "=IF(B10>B11,\"拆：j/q/x 按字覆盖\",\"不拆：统一归齿（金）\")", None, "θ 是阈值的 4 倍以上，不靠边界争"),
]
for label, val, fmt, note in concl:
    a = ws.cell(r, 1, label); a.font = Font(name="微软雅黑", size=10, bold=label.startswith("判定"))
    a.alignment = Alignment(vertical="center", indent=1)
    b = ws.cell(r, 2, val); b.font = Font(name="微软雅黑", bold=True, size=11, color=PAL["sub"])
    b.alignment = Alignment(horizontal="center", vertical="center")
    if fmt: b.number_format = fmt
    b.fill = OK if label.startswith("判定") else PatternFill("solid", fgColor="E1EAFF")
    n = ws.cell(r, 4 if label.startswith("判定") else 3, note)
    n.font = Font(name="微软雅黑", size=9, color="6B7280")
    n.alignment = Alignment(vertical="center", wrap_text=True, indent=1)
    ws.row_dimensions[r].height = 24
    r += 1

r += 1
ws.cell(r, 1, "三、稳定性（换个母体也一样）").font = Font(name="微软雅黑", bold=True, size=11, color=PAL["sub"])
r += 1
head(ws, r, ["母体", "jqx 字数", "θ 字数", "θ 频次", "区间"], [30, 16, 16, 16, 46])
r += 1
stab = [
    ("常用 3500 字表（本表主口径）", 633, 0.6432, 0.5720, "61.7% — 66.0%（未匹配全判齿／全判牙）"),
    ("《通用规范汉字表》8105 全表", 1506, 0.6646, 0.5731, "58.8% — 70.5%"),
]
for name, n, tz, tp, rng in stab:
    ws.cell(r, 1, name).font = Font(name="微软雅黑", size=10)
    ws.cell(r, 1).alignment = Alignment(vertical="center", wrap_text=True, indent=1)
    ws.cell(r, 2, n).alignment = Alignment(horizontal="center", vertical="center")
    for col, v in ((3, tz), (4, tp)):
        c = ws.cell(r, col, v); c.number_format = '0.0%'
        c.alignment = Alignment(horizontal="center", vertical="center")
    c = ws.cell(r, 5, rng); c.font = Font(name="微软雅黑", size=9, color="6B7280")
    c.alignment = Alignment(vertical="center", wrap_text=True, indent=1)
    ws.row_dimensions[r].height = 26
    r += 1

r += 1
notes = [
    ("四、拆的具体形态",
     "齿 213 ＋ 牙 384 = 597 字，占 94.3%，二分法够用。剩 36 字（5.7%）是三类："
     "多源 4（献、碱、嵌、纤，中古兼精组与见组）、其他源 7（雄、熊、铅、捐、娟、捡、饷，jqx 是次读音）、"
     "未匹配 25（广韵字头用了异体，机器没接上）。这 36 字需要一条 fallback 规则，建议归入声母表默认值（齿·金），"
     "并逐字标 override——不要为 5.7% 的字再造第三套体系。"),
    ("五、数据来源（可复现）",
     "中古声母：nk2028/qieyun-data《廣韻.csv》，25,336 条、18,490 字头，取「音韻地位」首字为声母；"
     "拼音：《通用规范汉字表》8105 字读音表（mozillazg/pinyin-data）；"
     "频次：jieba 词典单字词频；繁简对应：OpenCC STCharacters。脚本 build_theta_sheet.py 与中间数据同目录留存。"),
    ("六、三处不确定，已量化而非掩盖",
     "① 未匹配 25 字没有硬填声母，全部计入区间两端；②「常用 3500」用 jieba 词频取前 3500（已先与 8105 表取交集剔除异体字），"
     "不是教育部一级字表原文，但换 8105 全表重算 θ 只差 2 个百分点；③ 频次口径用通用语料，不是取名语料——改名语料后 θ 会变，公式会自动重算。"),
    ("七、这对 C17 意味着什么",
     "θ≈64% 说明：若统一归金，约六成 jqx 字会被判成与其中古来源相反的方向。这不是 200 个字的小偏差，"
     "而是 jqx 整片偏色。所以 C17 应当从「暂缓」改为「按字覆盖」，02 声母表的 j/q/x 行降为默认值。"),
]
for h, body in notes:
    a = ws.cell(r, 1, h); a.font = Font(name="微软雅黑", bold=True, size=10, color=PAL["sub"])
    a.alignment = Alignment(vertical="top", wrap_text=True, indent=1)
    a.fill = PatternFill("solid", fgColor=PAL["note"])
    ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=5)
    b = ws.cell(r, 2, body); b.font = Font(name="微软雅黑", size=10)
    b.alignment = Alignment(vertical="top", wrap_text=True, indent=1)
    b.fill = PatternFill("solid", fgColor=PAL["note"])
    lines = max(1, math.ceil(sum(2 if ord(ch) > 127 else 1 for ch in body) / 96))
    ws.row_dimensions[r].height = max(24, lines * 14 + 12)
    r += 1

# ---------------- 01 θ计算 ----------------
ws1 = wb.create_sheet("01 θ计算")
banner(ws1, "01｜θ 逐项拆解（可逐格核对）",
       "牙/齿两列由 02 页 COUNTIF 得出，θ 为公式；「区间」两列是未匹配 25 字全部判齿／全部判牙的两端。", 6)
head(ws1, 3, ["项目", "数值", "占比", "", "", "说明"], [26, 14, 14, 8, 8, 52])
r = 4
items = [
    ("jqx 子集字数", "=COUNTA('02 jqx子集633'!A4:A636)", None, "常用 3500 字表里拼音首字母为 j/q/x 的字"),
    ("牙源（团音）", "=COUNTIF('02 jqx子集633'!E:E,\"牙（团）\")", "=B5/B4", "见、溪、群、晓、匣"),
    ("齿源（尖音）", "=COUNTIF('02 jqx子集633'!E:E,\"齿（尖）\")", "=B6/B4", "精、清、从、心、邪"),
    ("多源", "=COUNTIF('02 jqx子集633'!E:E,\"多源\")", "=B7/B4", "中古兼两源，不能单判"),
    ("其他源", "=COUNTIF('02 jqx子集633'!E:E,\"其他源\")", "=B8/B4", "jqx 是次读音（云/以/影/来/书母）"),
    ("未匹配", "=COUNTIF('02 jqx子集633'!E:E,\"未匹配\")", "=B9/B4", "广韵字头是异体，机器未接上"),
    ("θ 按字数", "=B5/(B5+B6)", None, "只取可判的两类"),
    ("θ 按频次", "=SUMIF('02 jqx子集633'!E:E,\"牙（团）\",'02 jqx子集633'!F:F)/"
                "(SUMIF('02 jqx子集633'!E:E,\"牙（团）\",'02 jqx子集633'!F:F)+SUMIF('02 jqx子集633'!E:E,\"齿（尖）\",'02 jqx子集633'!F:F))",
     None, "jieba 单字词频加权"),
    ("θ 下界（未匹配全判齿）", "=B5/(B5+B6+B9)", None, "最不利于「拆」的假设"),
    ("θ 上界（多源＋未匹配全判牙）", "=(B5+B7+B9)/(B5+B7+B9+B6)", None, "最有利于「拆」的假设"),
    ("阈值", 0.15, None, "C17 定的 15%"),
    ("判定", "=IF(B10>B14,\"拆\",\"不拆\")", None, "θ 按字数对阈值"),
]
for label, v, pct, note in items:
    a = ws1.cell(r, 1, label); a.font = Font(name="微软雅黑", size=10, bold=label.startswith("判定"))
    a.alignment = Alignment(vertical="center", wrap_text=True, indent=1)
    b = ws1.cell(r, 2, v)
    b.font = Font(name="微软雅黑", size=10, bold=label.startswith(("θ", "判定")))
    b.alignment = Alignment(horizontal="center", vertical="center")
    b.number_format = '0.0%' if (label.startswith("θ") or label == "阈值") else '#,##0'
    if label.startswith("θ") or label == "判定":
        b.fill = OK
    if pct:
        c = ws1.cell(r, 3, pct); c.number_format = '0.0%'
        c.alignment = Alignment(horizontal="center", vertical="center")
    n = ws1.cell(r, 6, note); n.font = Font(name="微软雅黑", size=9, color="6B7280")
    n.alignment = Alignment(vertical="center", wrap_text=True, indent=1)
    ws1.row_dimensions[r].height = 24
    r += 1

# ---------------- 02 jqx 子集 ----------------
ws2 = wb.create_sheet("02 jqx子集633")
banner(ws2, "02｜j/q/x 子集 633 字（θ 的分子分母）",
       "中古声母取《廣韻》「音韻地位」首字；尖团归属按 精组=齿（金）／见晓组=牙（木）判定。空声母＝未匹配。", 6, h2=False)
head(ws2, 3, ["字", "拼音", "声母", "中古声母", "尖团归属", "词频"], [8, 12, 8, 16, 12, 12])
r = 4
for ch, py, ini, sms, b, f in P["rows"]:
    ws2.cell(r, 1, ch).alignment = Alignment(horizontal="center", vertical="center")
    ws2.cell(r, 2, py).alignment = Alignment(horizontal="center", vertical="center")
    ws2.cell(r, 3, ini).alignment = Alignment(horizontal="center", vertical="center")
    c = ws2.cell(r, 4, sms or "—"); c.alignment = Alignment(horizontal="center", vertical="center")
    c = ws2.cell(r, 5, b); c.alignment = Alignment(horizontal="center", vertical="center")
    c.fill = PatternFill("solid", fgColor="FDE9E9") if b in ("未匹配", "其他源", "多源") else PatternFill()
    c = ws2.cell(r, 6, f); c.number_format = '#,##0'
    c.alignment = Alignment(horizontal="right", vertical="center")
    r += 1
ws2.freeze_panes = "A4"
ws2.auto_filter.ref = f"A3:F{r-1}"

# ---------------- 03 待判 ----------------
ws3 = wb.create_sheet("03 待判32字")
banner(ws3, "03｜待定的 32 字（5.1%）",
       "不进 θ 计算，但拆方案落地时必须给它们一条规则。建议统一归声母表默认（齿·金），再逐字标 override。", 6, h2=False)
head(ws3, 3, ["字", "拼音", "声母", "中古声母", "当前归属", "待定原因"], [8, 12, 8, 16, 12, 40])
r = 4
for ch, py, ini, sms, b in P["todo"]:
    ws3.cell(r, 1, ch).alignment = Alignment(horizontal="center", vertical="center")
    ws3.cell(r, 2, py).alignment = Alignment(horizontal="center", vertical="center")
    ws3.cell(r, 3, ini).alignment = Alignment(horizontal="center", vertical="center")
    c = ws3.cell(r, 4, sms or "—"); c.alignment = Alignment(horizontal="center", vertical="center")
    c = ws3.cell(r, 5, b); c.alignment = Alignment(horizontal="center", vertical="center")
    c.fill = WARN
    reason = "广韵字头为异体，需人工补声母" if b == "未匹配" else "jqx 为次读音，主读音非 jqx，需人工判是否参与音韵路"
    ws3.cell(r, 6, reason).font = Font(name="微软雅黑", size=9)
    ws3.cell(r, 6).alignment = Alignment(vertical="center", wrap_text=True, indent=1)
    ws3.row_dimensions[r].height = 24
    r += 1

# ---------------- 04 字表底座 ----------------
ws4 = wb.create_sheet("04 字表底座3500")
banner(ws4, "04｜3500 常用字表底座（标注用）",
       "「是否jqx」为是者即 02 页成员；声母与尖团已机器回填，未匹配留空待标。这是 11—13 人周标注的清单底。", 6, h2=False)
head(ws4, 3, ["字", "拼音", "声母", "是否jqx", "中古声母", "尖团归属"], [8, 12, 8, 10, 16, 12])
r = 4
for ch, py, ini, isj, sms, b in P["full"]:
    ws4.cell(r, 1, ch).alignment = Alignment(horizontal="center")
    ws4.cell(r, 2, py).alignment = Alignment(horizontal="center")
    ws4.cell(r, 3, ini).alignment = Alignment(horizontal="center")
    c = ws4.cell(r, 4, isj); c.alignment = Alignment(horizontal="center")
    if isj:
        c.fill = PatternFill("solid", fgColor="E1EAFF")
    ws4.cell(r, 5, sms).alignment = Alignment(horizontal="center")
    ws4.cell(r, 6, b).alignment = Alignment(horizontal="center")
    r += 1
ws4.freeze_panes = "A4"
ws4.auto_filter.ref = f"A3:F{r-1}"

wb.save(OUT)
print("saved", OUT, "rows", r - 4)
