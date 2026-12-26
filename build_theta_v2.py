# -*- coding: utf-8 -*-
"""jqx 尖团 θ 测算表 V2 —— 36 字四组裁定后重算；三值（木/土/金）形态"""
import json, math, collections
from copy import copy
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from w36 import G as FREEZE

OUT = "/home/user/Doubao/chats/38461192043542018/字五行_jqx尖团θ测算_V2.xlsx"
OLD = "/home/user/Doubao/chats/38461192043542018/字五行_jqx尖团θ测算_V1.xlsx"
PAL = {"title": "3370FF", "sub": "133C9A", "head": "E1EAFF", "line": "B8C7D9", "note": "F5F7FA"}
LINE = Side(style="thin", color=PAL["line"])
OK = PatternFill("solid", fgColor="E9F7EF")
WARN = PatternFill("solid", fgColor="FFF2CC")
GREY = PatternFill("solid", fgColor="F5F7FA")

ROWS = json.load(open('theta_rows.json'))['rows']
C = json.load(open('theta_v2_calc.json'))
FREE = {g[0]: (None if g[6] == '弃权' else g[6]) for g in FREEZE}
EVID = {g[0]: g[4] for g in FREEZE}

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
    ws.merge_cells(f"A1:{last}1"); c = ws["A1"]; c.value = title
    c.fill = PatternFill("solid", fgColor=PAL["title"])
    c.font = Font(name="微软雅黑", bold=True, color="FFFFFF", size=13)
    c.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[1].height = 30
    if h2 and sub:
        ws.merge_cells(f"A2:{last}2"); s = ws["A2"]; s.value = sub
        s.font = Font(name="微软雅黑", color="6B7280", size=9)
        s.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True, indent=1)
        ws.row_dimensions[2].height = 20

def sec(ws, r, text):
    c = ws.cell(r, 1, text); c.font = Font(name="微软雅黑", bold=True, size=11, color=PAL["sub"])
    return r + 1

def para(ws, r, title, body, ncol=6, width=96):
    a = ws.cell(r, 1, title); a.font = Font(name="微软雅黑", bold=True, size=10, color=PAL["sub"])
    a.alignment = Alignment(vertical="top", wrap_text=True, indent=1); a.fill = GREY
    ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=ncol)
    b = ws.cell(r, 2, body); b.font = Font(name="微软雅黑", size=10)
    b.alignment = Alignment(vertical="top", wrap_text=True, indent=1); b.fill = GREY
    lines = max(1, math.ceil(sum(2 if ord(ch) > 127 else 1 for ch in body) / width))
    ws.row_dimensions[r].height = max(24, lines * 14 + 14)
    return r + 1

wb = Workbook()
cnt, wt, den, denw = C['cnt'], C['wt'], C['den'], C['denw']
pc = lambda k: cnt.get(k, 0) / den
pw = lambda k: wt.get(k, 0) / denw

# ================= 00 =================
ws = wb.active; ws.title = "00 结论"
for col, w in zip("ABCDEF", [26, 14, 14, 14, 14, 40]):
    ws.column_dimensions[col].width = w
banner(ws, "j/q/x 尖团 θ 测算 V2 · 结论页",
       "相对 V1 的改动：① 36 字全部归位（不再留 25 个「未匹配」）② 默认值方向重算 ③ 拆的形态从「两值」改为「三值」", 6)
r = 4
r = sec(ws, r, "一、θ = 默认归金的错判率（两口径，36 字归位后）")
head(ws, r, ["口径", "木（牙）", "土（喉）", "金（齿）", "多源", "非金率 = 默认金的错判率"], [26, 14, 14, 14, 14, 40]); r += 1
for name, f, key in (("按字数（等权）", pc, "#"), ("按取名用字频次", pw, "#,##0")):
    ws.cell(r, 1, name).font = Font(name="微软雅黑", size=10)
    ws.cell(r, 1).alignment = Alignment(vertical="center", indent=1)
    for col, k in ((2, "木"), (3, "土"), (4, "金"), (5, "多源")):
        c = ws.cell(r, col, round(f(k), 4)); c.number_format = '0.0%'
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.font = Font(name="微软雅黑", size=10)
    c = ws.cell(r, 6, round(1 - f("金"), 4)); c.number_format = '0.0%'
    c.font = Font(name="微软雅黑", bold=True, size=11, color=PAL["sub"])
    c.alignment = Alignment(horizontal="center", vertical="center"); c.fill = OK
    ws.row_dimensions[r].height = 26; r += 1
ws.cell(r, 1, "分母 626 字 / 加权 3,343,258；7 个第三源字已从分母剔除（弃权）").font = Font(name="微软雅黑", size=9, color="6B7280")
ws.cell(r, 1).alignment = Alignment(indent=1); ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=6); r += 2

r = sec(ws, r, "二、θ 的稳健性：36 字回填前后几乎不动")
head(ws, r, ["版本", "θ 字数", "θ 频次", "差异", "", "说明"], [26, 14, 14, 14, 4, 40]); r += 1
for name, a, b, d, note in (("V1（25 字未归属，分母 597）", 0.6432, 0.5720, "—", "未匹配两端取区间，最保守 61.7%"),
                            ("V2（36 字全部归位，分母 626）", round(1 - pw("金"), 4) if False else round(1 - pc("金"), 4), round(1 - pw("金"), 4), "+0.1pp / +0.6pp", "36 字里 8 木／5 土／16 金／7 弃权，正负抵消")):
    ws.cell(r, 1, name).font = Font(name="微软雅黑", size=10); ws.cell(r, 1).alignment = Alignment(vertical="center", wrap_text=True, indent=1)
    for col, v in ((2, a), (3, b)):
        c = ws.cell(r, col, v); c.number_format = '0.0%'; c.alignment = Alignment(horizontal="center", vertical="center")
    ws.cell(r, 4, d).font = Font(name="微软雅黑", size=9, color="6B7280")
    ws.cell(r, 6, note).font = Font(name="微软雅黑", size=9, color="6B7280")
    ws.cell(r, 6).alignment = Alignment(wrap_text=True, vertical="center", indent=1)
    ws.row_dimensions[r].height = 28; r += 1
r += 1

r = sec(ws, r, "三、默认值不该靠猜——三种默认的错判率")
head(ws, r, ["默认值", "错判率（字数）", "错判率（频次）", "结论", "", "说明"], [26, 16, 16, 14, 4, 40]); r += 1
for name, a, b, verdict, note in (
    ("默认金（齿）", 1 - pc("金"), 1 - pw("金"), "最差", "V1 的方案"),
    ("默认木（牙）", 1 - pc("木"), 1 - pw("木"), "字数口径最优", "按字数木 43.9% 最多，但频次口径金 42.2% 反超"),
    ("按字覆盖（626 字全标）", 0, 0, "唯一可用", "默认值 0 次触发；多源 5.8% 逐字定主")):
    ws.cell(r, 1, name).font = Font(name="微软雅黑", size=10); ws.cell(r, 1).alignment = Alignment(vertical="center", indent=1)
    for col, v in ((2, round(a, 4)), (3, round(b, 4))):
        c = ws.cell(r, col, v); c.number_format = '0.0%'; c.alignment = Alignment(horizontal="center", vertical="center")
    c = ws.cell(r, 4, verdict); c.font = Font(name="微软雅黑", bold=True, size=10); c.alignment = Alignment(horizontal="center", vertical="center")
    c.fill = OK if name.startswith("按字覆盖") else WARN
    n = ws.cell(r, 6, note); n.font = Font(name="微软雅黑", size=9, color="6B7280")
    n.alignment = Alignment(wrap_text=True, vertical="center", indent=1)
    ws.row_dimensions[r].height = 28; r += 1
r += 1

r = sec(ws, r, "四、拆的形态：三值，不是两套 initial")
body4 = ("可判 626 字按五音落到三个值：木 43.9%（見溪群）、土 14.7%（曉匣）、金 35.6%（精组＋正齿）。"
         "所以「拆」不是把 j/q/x 劈成两套声母表，而是声母表 j/q/x 行降为默认值、由字表逐字承载木/土/金三值。"
         "V1 把曉匣并进「牙→木」，会让 92 个字被写成木，实际按声母表 h 属喉·土（备选木，置信度中）——这是 V1 的归类口径瑕疵，V2 已分开。")
r = para(ws, r, "形态", body4, 6)
body5 = ("多源 36 字（5.8%，中古兼两个部位）：主读音对应的中古来源定 primary，另一读进 wuxing_secondary，只展示不投票。"
         "第三源 7 字（雄熊铅捐娟捡饷）：中古属云/以/影/來/書，按五音会落土、火、金三种不同结果，强行指定任一种是编造——"
         "故音韵路 abstain，由字义 50 : 字形 30 归一化（62.5 : 37.5）投票，复用 8.2.1 既有的「某路作废按剩余两路原始权重分配」规则，不新增机制。")
r = para(ws, r, "残余", body5, 6)
r += 1

r = sec(ws, r, "五、36 字四组统计")
head(ws, r, ["组别", "字数", "木", "土", "金", "处置 / 覆盖量"], [26, 10, 10, 10, 10, 46]); r += 1
grp = collections.Counter(); gw = collections.defaultdict(collections.Counter)
for g in FREEZE:
    grp[g[2]] += 1; gw[g[2]][g[6]] += 1
for name, note in (("异体（广韵有字头，繁简/异体没映射）", "人工补字头，广韵实证，进 override"),
                   ("后起（宋代韵书未收的化学/工业/口语字）", "按形声偏旁判，打 post_qieyun 标记，降级口径"),
                   ("第三源（中古非尖非团）", "音韵路 abstain，字义/字形 62.5:37.5"),
                   ("多源（中古兼两源）", "主读音定 primary，另一读进 secondary")):
    ws.cell(r, 1, name).font = Font(name="微软雅黑", size=10)
    ws.cell(r, 1).alignment = Alignment(vertical="center", wrap_text=True, indent=1)
    ws.cell(r, 2, grp[name.split("（")[0]]).alignment = Alignment(horizontal="center", vertical="center")
    for col, k in ((3, "木"), (4, "土"), (5, "金")):
        v = gw[name.split("（")[0]].get(k, 0)
        ws.cell(r, col, v if v else "—").alignment = Alignment(horizontal="center", vertical="center")
    n = ws.cell(r, 6, note); n.font = Font(name="微软雅黑", size=9, color="6B7280")
    n.alignment = Alignment(wrap_text=True, vertical="center", indent=1)
    ws.row_dimensions[r].height = 28; r += 1
r += 1

r = sec(ws, r, "六、诚实边界")
for t, b in (("① 反切实证 vs 形声推定",
              "间剑棋裙胸享嗅夐漩觑 10 字的反切是广韵实证，高把握。后起 15 字是「形声偏旁→中古声母」的降级推定，"
              "不是广韵实证，已打 post_qieyun 标记；其中溴（臭声·昌）、踅（折声·章）属正齿，不是精组。"),
             ("② 我存疑的两字",
              "瞧（焦声→精）、踅（折声→章）标 low，建议人工复核后再落库；其余 13 个后起字为中/高。"),
             ("③ 频次口径",
              "仍用 jieba 通用语料，不是取名语料。V2 有一个新发现：按频次金 42.2% 反超木 39.8%，与按字数方向相反——"
              "两口径差距都在 4pp 内，说明「没有稳健的多数默认」，这本身是「必须按字覆盖」的算术理由，而不是反对拆。"),
             ("④ 晓匣归类口径已改",
              "V1 把曉匣并入牙→木，V2 单列土（依声母表 h→宫喉·土）。若你坚持按尖团把曉匣算木，木会变成 58.6%、土归零，θ 不变。")):
    r = para(ws, r, t, b, 6)

# ================= 01 =================
ws1 = wb.create_sheet("01 θ计算")
for col, w in zip("ABC", [26, 16, 16]):
    ws1.column_dimensions[col].width = w
ws1.column_dimensions["F"].width = 52
banner(ws1, "01｜θ 逐项（36 字归位后，可逐格核对）", "牙＝木＋土（尖团口径合计），齿＝金。分母 626，7 个第三源弃权。", 6)
head(ws1, 3, ["项目", "字数", "占比", "", "", "说明"], [26, 16, 16, 8, 8, 52])
r = 4
items = [("jqx 子集总数", 633, None, "常用 3500 字表内拼音主读音首字母为 j/q/x 的字"),
         ("可判（分母）", den, f"={den}/633", "剔除 7 个第三源弃权字"),
         ("木（見溪群）", cnt["木"], pc("木"), "角音·牙，五行木"),
         ("土（曉匣）", cnt["土"], pc("土"), "宫音·喉，声母表 h→土（备选木）"),
         ("金（精组＋正齿）", cnt["金"], pc("金"), "商音·齿，含莊初崇生俟章昌船書禅"),
         ("多源（中古兼两部位）", cnt["多源"], pc("多源"), "主读音定 primary，另一读进 secondary"),
         ("第三源（弃权）", cnt["未匹配"], f"={cnt['未匹配']}/633", "云/以/影/來/書，音韵路 abstain"),
         ("θ 非金率（字数）", round(1 - pc("金"), 4), None, "＝默认归金的错判率"),
         ("θ 非金率（频次）", round(1 - pw("金"), 4), None, "jieba 单字词频加权")]
for label, v, pct, note in items:
    a = ws1.cell(r, 1, label); a.font = Font(name="微软雅黑", size=10, bold=label.startswith("θ"))
    a.alignment = Alignment(vertical="center", wrap_text=True, indent=1)
    b = ws1.cell(r, 2, v); b.font = Font(name="微软雅黑", bold=label.startswith("θ"), size=10)
    b.alignment = Alignment(horizontal="center", vertical="center")
    b.number_format = '0.0%' if isinstance(v, float) else '#,##0'
    if label.startswith("θ"):
        b.fill = OK
    if pct:
        c = ws1.cell(r, 3, pct); c.number_format = '0.0%'; c.alignment = Alignment(horizontal="center", vertical="center")
    n = ws1.cell(r, 6, note); n.font = Font(name="微软雅黑", size=9, color="6B7280")
    n.alignment = Alignment(wrap_text=True, vertical="center", indent=1)
    ws1.row_dimensions[r].height = 24; r += 1

# ================= 02 =================
ws2 = wb.create_sheet("02 jqx子集633")
banner(ws2, "02｜j/q/x 子集 633 字（原始证据 + 36 字裁定后归属）",
       "E 列＝V1 原归属（保留原样不动，便于追溯）；G 列＝36 字裁定后的归属。F 列＝jieba 单字词频。", 7)
head(ws2, 3, ["字", "拼音", "声母", "中古声母", "V1 原归属", "词频", "36 字裁定后归属"], [8, 12, 8, 12, 14, 12, 16])
r = 4
for x in ROWS:
    ws2.cell(r, 1, x['z']).alignment = Alignment(horizontal="center")
    ws2.cell(r, 2, x['py']).alignment = Alignment(horizontal="center")
    ws2.cell(r, 3, x['ini']).alignment = Alignment(horizontal="center")
    ws2.cell(r, 4, x['sm']).alignment = Alignment(horizontal="center")
    ws2.cell(r, 5, x['e']).alignment = Alignment(horizontal="center")
    c = ws2.cell(r, 6, x['f']); c.number_format = '#,##0'; c.alignment = Alignment(horizontal="right")
    if x['z'] in FREE:
        v = FREE[x['z']] or '弃权'
        g = ws2.cell(r, 7, v); g.alignment = Alignment(horizontal="center")
        g.fill = OK if v != '弃权' else WARN
    r += 1

# ================= 03 =================
ws3 = wb.create_sheet("03 36字裁定")
banner(ws3, "03｜36 字四组处置（原「32 字待判」口径作废）",
       "V1 这里只列了 32 字、漏了 4 个多源字（献碱嵌纤）；V1 标题写的 32 字 / 5.1% 一并作废，统一到 36 字 / 5.7%。", 9)
head(ws3, 3, ["字", "拼音", "组别", "中古声母", "证据类型", "置信度", "修正归属", "词频", "处置"],
     [8, 12, 10, 18, 22, 8, 12, 10, 22])
freq = {x['z']: x['f'] for x in ROWS}
r = 4
for g in FREEZE:
    ws3.cell(r, 1, g[0]).alignment = Alignment(horizontal="center")
    ws3.cell(r, 2, g[1]).alignment = Alignment(horizontal="center")
    ws3.cell(r, 3, g[2]).alignment = Alignment(horizontal="center")
    ws3.cell(r, 4, g[3]).alignment = Alignment(horizontal="left", indent=1)
    ws3.cell(r, 5, g[4]).alignment = Alignment(horizontal="left", indent=1)
    c = ws3.cell(r, 6, g[5]); c.alignment = Alignment(horizontal="center")
    if g[5] == "低":
        c.fill = WARN
    v = ws3.cell(r, 7, g[6]); v.alignment = Alignment(horizontal="center")
    v.fill = OK if g[6] != "弃权" else WARN
    fq = ws3.cell(r, 8, freq.get(g[0], 0)); fq.number_format = '#,##0'; fq.alignment = Alignment(horizontal="right")
    ws3.cell(r, 9, g[7]).font = Font(name="微软雅黑", size=9, color="6B7280")
    ws3.cell(r, 9).alignment = Alignment(horizontal="left", indent=1)
    r += 1
r += 1
ws3.cell(r, 1, "小计：异体 10（木4 土4 金2）／后起 15（木1 土1 金13）／第三源 7（全部弃权）／多源 4（木3 金1）；合计 木8 土5 金16 弃权7").font = Font(name="微软雅黑", size=9, color="6B7280")
ws3.merge_cells(start_row=r, start_column=1, end_row=r, end_column=9)
ws3.cell(r, 1).alignment = Alignment(indent=1, wrap_text=True)

# ================= 04 底座 =================
old = load_workbook(OLD)['04 字表底座3500']
ws4 = wb.create_sheet("04 字表底座3500")
banner(ws4, "04｜3500 常用字表底座（标注用）", "全量标注的输入底表；jqx 标记为是的行即 02 页 633 字的来源。", 6)
head(ws4, 3, ["字", "拼音", "声母", "是否jqx", "中古声母", "尖团归属"], [8, 12, 8, 10, 12, 14])
r = 4
for row in old.iter_rows(min_row=4, max_row=old.max_row, max_col=6, values_only=True):
    if not row[0]:
        continue
    for c, v in enumerate(row, 1):
        cell = ws4.cell(r, c, v)
        cell.alignment = Alignment(horizontal="center" if c != 2 else "left")
    r += 1

for ws_ in wb:
    ws_.sheet_view.showGridLines = False
wb.save(OUT)
print("saved", OUT)
