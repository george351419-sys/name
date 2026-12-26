# -*- coding: utf-8 -*-
"""字五行判定 遗留裁定单 V1 构建器（数据与排版同源，27 行判断项）"""
import math
from copy import copy

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

OUT = "/home/user/Doubao/chats/38461192043542018/字五行判定_遗留裁定单_V1.xlsx"

PAL = {"title": "3370FF", "sub": "133C9A", "head": "E1EAFF", "line": "B8C7D9", "note": "F5F7FA"}
LINE = Side(style="thin", color=PAL["line"])
OK_FILL = PatternFill("solid", fgColor="E9F7EF")

HDR = ["编号", "对象", "争议点", "方案 A（本表建议）", "方案 B", "两案真正的分歧（体系）",
       "联动", "影响范围", "我的裁定", "裁定备注", "裁定后动作"]
WIDTH = [8, 20, 34, 34, 30, 28, 22, 20, 11, 26, 42]

ROWS_01 = [
    ("C01", "月 / 肉月",
     "“胜、服、肥、肖”这类肉月旁，随真“月”判水，还是随“肉”判土",
     "拆两条：肉月判土，真月（朗、望、朋）判水",
     "统一按“月”判水",
     "形体来源能否拆：肉＝月的变形，还是同一个“月”",
     "G6 记录粒度（同 C02）", "一级约 60 字",
     "在 01 表新增“肉”行、改“月”行；重标约 60 字；8.2.1 补“同居一形、来源不同”的处理"),

    ("C02", "阝左（阜）/ 阝右（邑）",
     "同一字形两个来源，是否分两条记录",
     "左阝＝阜＝土，右阝＝邑＝土；结论同为土但分两条留来源链",
     "合并为一条",
     "记录粒度：结论相同是否仍拆两条",
     "G6 记录粒度（同 C01）", "一级约 80 字",
     "01 表拆两行；报告可输出“阜＝山崖／邑＝城邑”的依据"),

    ("C03", "口",
     "口部归木还是归土",
     "木（口为出纳之门，传统字表多归木）",
     "土（口为脾之窍，藏象归土）",
     "传统字表体系 vs 藏象体系（两套不能混用）",
     "G1 藏象组（C03/C04/C05）", "一级约 120 字，本组影响最大",
     "改 01 表口部全部行并重标约 120 字；若翻土必须连 C04/C05 一起翻；未裁前字形路整体不可信"),

    ("C04", "手（扌）",
     "手归金还是归木",
     "金（传统字表）",
     "木（肝主筋、手为肢节）",
     "同上的体系之争：传统 vs 藏象",
     "G1 藏象组", "一级约 150 字",
     "改手部全部行并重标；必须与 C03 同体系，不能一条传统一条藏象"),

    ("C05", "力",
     "力归火还是归木",
     "火（传统）",
     "木（力生于筋）",
     "同上的体系之争：传统 vs 藏象",
     "G1 藏象组", "一级约 40 字",
     "随 C04 的体系走；影响“勤、勇、功”等高频取名字"),

    ("C06", "女",
     "女归土还是归水",
     "土（传统）",
     "水（阴柔之象）",
     "部首本义 vs 象义",
     "—", "一级约 90 字",
     "改女部行并重标"),

    ("C07", "宀 / 广 / 厂 / 穴 / 尸",
     "屋宇类是否一律归土",
     "一律归土（宅为土）",
     "按材质归木（木构）",
     "功能本质（庇护与承载）vs 材质（木构）",
     "G2 屋宇门户（C07/C08）", "一级约 70 字",
     "五部统一改；必须与 C08 一起定，否则“门属木、屋属土”讲不清"),

    ("C08", "门 / 户",
     "门是木还是土",
     "木（木构，有开合）",
     "土（与宀同类）",
     "与屋宇同类 vs 门自身开合之性",
     "G2 屋宇门户", "一级约 30 字",
     "改门、户两行；与 C07 拉开区分"),

    ("C09", "示（礻）",
     "祭祀类归土还是归金",
     "土（社稷、土地）",
     "金（礼器）",
     "祭祀对象（土地）vs 器物材质（礼器）",
     "与 C23、C22 共同影响金/土占比", "一级约 40 字",
     "改示部行；若归金须复核“言＝金”叠加后金占比是否失衡"),

    ("C10", "马",
     "马归火还是归土",
     "火（午马属火）",
     "土（畜牧属土）",
     "地支取象 vs 产业分类",
     "—", "一级约 35 字",
     "改马部行；“骏、驰”等高频字随之变"),

    ("C11", "鸟 / 隹（连羽）",
     "飞禽归火还是归金",
     "火（飞禽属火）",
     "金（羽属金）",
     "族内一致性：羽、鸟、隹必须同一结论",
     "G3 飞禽组（与 01 表“羽＝金”已冲突）", "一级约 45 字",
     "鸟、隹、羽三处一次改完；只改一处会出现同字不同部首不同结论"),

    ("C12", "虫",
     "虫归火还是归土",
     "火（传统）",
     "土（虫生于土）",
     "传统 vs 生境",
     "—", "一级约 30 字",
     "改虫部行"),

    ("C13", "车 / 舟",
     "交通工具按材质判还是按功能判",
     "车＝金、舟＝木（按材质）",
     "都按“运输”归水",
     "材质 vs 功能",
     "G4 交通组", "一级约 25 字",
     "改车、舟两行；选 B 会让“转、航”整批入水"),

    ("C14", "f",
     "唇齿音归羽（水）还是归宫（土）",
     "水（与 b/p/m 唇音体系一致）",
     "土（宫）",
     "声母族内一致 vs 单列一档",
     "G5 声母体系（C14—C19）", "f 声母约 60 字",
     "改 02 声母表 f 行"),

    ("C15", "n / l",
     "鼻音、边音归舌（火）还是归土",
     "火（随 d/t 舌音体系）",
     "土（鼻音近喉）",
     "发音部位 vs 听感",
     "G5 声母体系", "约 120 字",
     "改 02 表 n、l 行"),

    ("C16", "h",
     "归喉（土）还是归牙（木）",
     "土（现代 h 在喉部发音）",
     "木（随 g/k）",
     "现代发音部位 vs 与 g/k 合并",
     "G5 声母体系", "约 70 字",
     "改 02 表 h 行"),

    ("C17", "j / q / x",
     "腭化音归齿（金）、牙（木），还是单独一档",
     "金（归齿）",
     "木（视为 g/k/h 的腭化）",
     "「嘉、俊、静、欣」等极高频字全靠这一条，选错整批偏色",
     "G5；与 02 表 J03 联动", "约 200 字，优先级最高",
     "建议先做 50 字对照实验（见 02 表 J03）；直接裁则改 02 表 j/q/x 行并重标约 200 字"),

    ("C18", "r",
     "日母归齿（金）还是归舌（火）",
     "金（与 zh/ch/sh 同体系）",
     "火（古“半齿半舌”之说）",
     "古音归类 vs 与翘舌合并",
     "G5 声母体系", "约 25 字",
     "改 02 表 r 行"),

    ("C19", "y / w / 零声母",
     "归喉（土）还是随韵母四呼分别归类",
     "土（最简单、可复现）",
     "按韵母四呼分别归类",
     "一字一票 vs 同一字因韵母不同而五行不同",
     "G5 声母体系", "约 300 字，覆盖面最大",
     "选 B 会破坏“一票一个五行”，须同时改 8.2.1 投票结构，不只是改表"),

    ("C20", "口部高频字（和、品、嘉）",
     "是否给口部高频字开例外表",
     "不开例外，口部一律随 C03 结论",
     "开例外表，按字义另判",
     "可批量生成 vs 个案更准",
     "依赖 C03 结论", "本身不增字数；选 B 影响约 120 字",
     "选 B 需新增例外表结构与人工维护工时，会破坏批量生成"),

    ("C21", "纯笔画部首（一、丨、丿、乙…）",
     "是否真的作废",
     "作废（字形路为空，票权 60/40 转移）",
     "给默认五行（如土）",
     "允许废票 vs 不许空值",
     "—", "约 20 个部首，覆盖约 200 字",
     "选 B 等于把常量噪声写进 3500 字；需在 9.3 增默认值字段方可追溯"),

    ("C22", "白 / 黑 / 赤 / 青 / 黄",
     "五色是否按五行本色判",
     "按本色（白金、黑水、赤火、青木、黄土）",
     "按物象另判",
     "五行本色 vs 物象",
     "与 C09、C23 共同影响色/礼制类", "一级约 25 字",
     "改五色相关行；本表建议不动"),

    ("C23", "音",
     "音归土（五音宫土）还是归金（声）",
     "土",
     "金",
     "五音之总 vs 声",
     "与 C09“言＝金”相关", "一级约 10 字",
     "改“音”行"),

    ("C24", "玉 / 王",
     "玉归金还是归土",
     "金（玉石之美者，传统归金）",
     "土（石之美者）",
     "传统“金玉”一档 vs 石类归类",
     "与“山、石＝土”相关", "一级约 60 字",
     "改玉、王两行；“琳、瑞、瑶”等高频名用字随之变"),
]

ROWS_02 = [
    ("J01", "214 部首过审顺序",
     "顾问按什么顺序过完 214 个部首",
     "按一级 3500 字覆盖量降序（先过前 60 个高覆盖部首）",
     "按康熙 214 原序",
     "过审效率 vs 体系完整性",
     "影响顾问约 1 天工时", "不改变任何五行结论",
     "选 A 需先跑一次覆盖量统计；选 B 则按原表逐部过"),

    ("J02", "3500 字初稿体检",
     "标注开工前，是否先跑一版批量初稿看五行分布",
     "先跑（约 0.5 人日；某一行占比 >40% 即判映射偏）",
     "不跑，直接按 214 条人工过审",
     "先验分布 vs 先定规则",
     "能提前抓出 C03 这类系统性偏差", "省一轮全量重标（11—13 人周的量级）",
     "选 A 需先写出批量映射脚本；产出只作体检，不作为定稿"),

    ("J03", "j/q/x 对照实验",
     "C17 是否先做 50 字对照实验再裁",
     "先做实验（约 2 人日，覆盖约 200 字）",
     "按 A 案直接归齿（金）当场裁",
     "实验定案 vs 直接裁",
     "与 01 表 C17 联动", "影响约 200 字",
     "选 B 则 C17 立即生效，实验取消"),
]


def style_header(ws, row, ncol):
    for c in range(1, ncol + 1):
        cell = ws.cell(row=row, column=c)
        cell.fill = PatternFill("solid", fgColor=PAL["head"])
        cell.font = Font(name="微软雅黑", bold=True, color=PAL["sub"], size=10)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        b = copy(cell.border)
        b.bottom = LINE
        cell.border = b


def disp_w(v):
    s = str(v or "")
    return sum(2 if ord(ch) > 127 else 1 for ch in s)


def build_judge_sheet(wb, name, title, subtitle, rows, first=True):
    ws = wb.active if first else wb.create_sheet()
    ws.title = name
    ncol = len(HDR)
    last = get_column_letter(ncol)

    ws.merge_cells(f"A1:{last}1")
    t = ws["A1"]
    t.value = title
    t.fill = PatternFill("solid", fgColor=PAL["title"])
    t.font = Font(name="微软雅黑", bold=True, color="FFFFFF", size=13)
    t.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[1].height = 30

    ws.merge_cells(f"A2:{last}2")
    s = ws["A2"]
    s.value = subtitle
    s.font = Font(name="微软雅黑", color="6B7280", size=9)
    s.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True, indent=1)
    ws.row_dimensions[2].height = 20

    for i, h in enumerate(HDR, start=1):
        ws.cell(row=3, column=i, value=h)
    style_header(ws, 3, ncol)
    ws.row_dimensions[3].height = 34

    for r, rec in enumerate(rows, start=4):
        # rec = 编号..影响范围(8) + 裁定后动作(1)；裁定/备注两列留空待填
        vals = list(rec[:8]) + ["", ""] + [rec[8]]
        for c, v in enumerate(vals[:ncol], start=1):
            cell = ws.cell(row=r, column=c, value=v)
            cell.font = Font(name="微软雅黑", size=10)
            cell.alignment = Alignment(
                horizontal="center" if c in (1, 9) else "left",
                vertical="center", wrap_text=True)
            if c == 9:
                cell.fill = PatternFill("solid", fgColor="FFF9E6")
        # 估算行高
        lines = 1
        for c in range(1, ncol + 1):
            v = ws.cell(row=r, column=c).value
            if v:
                lines = max(lines, math.ceil(disp_w(v) / max(WIDTH[c - 1] - 1, 6)))
        ws.row_dimensions[r].height = min(max(20, lines * 14 + 8), 130)

    for i, w in enumerate(WIDTH, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w

    dv = DataValidation(type="list", formula1='"A,B,改判,暂缓"', allow_blank=True,
                        showDropDown=False)
    dv.error = "只能选 A / B / 改判 / 暂缓"
    dv.prompt = "A＝采纳方案A，B＝采纳方案B，改判＝两案之外，暂缓＝先不定（视同A）"
    ws.add_data_validation(dv)
    dv.add(f"I4:I{3 + len(rows)}")

    ws.freeze_panes = "D4"
    return ws


wb = Workbook()

# ---------- 00 使用说明 ----------
ws0 = wb.active
ws0.title = "00 使用说明"
ws0.column_dimensions["A"].width = 30
ws0.column_dimensions["B"].width = 118

ws0.merge_cells("A1:B1")
c = ws0["A1"]
c.value = "字五行判定 · 遗留裁定单 V1"
c.fill = PatternFill("solid", fgColor=PAL["title"])
c.font = Font(name="微软雅黑", bold=True, color="FFFFFF", size=14)
c.alignment = Alignment(horizontal="left", vertical="center", indent=1)
ws0.row_dimensions[1].height = 34

ws0.merge_cells("A2:B2")
c = ws0["A2"]
c.value = ("这是裁定单，不是规则表。24 条部首/声母争议 + 3 条方法选择，共 27 项；"
           "在「我的裁定」列选完，我按结果改 01 部首表、02 声母表并重标受影响字。")
c.font = Font(name="微软雅黑", color="6B7280", size=9)
c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True, indent=1)
ws0.row_dimensions[2].height = 22

BLOCKS = [
    ("怎么填",
     "「我的裁定」是下拉：A＝采纳方案 A；B＝采纳方案 B；改判＝两案之外（在备注写明你要的结论）；"
     "暂缓＝先不定，视同 A 但不作数（缺判据留待专家）。理由写「裁定备注」。" ),
    ("默认规则",
     "规则表 v0 现在是按「方案 A」生成的，所以哪条不填，就等于按 A 跑。要改的只有你想推翻的那些行。" ),
    ("必须同批裁的五组",
     "G1 藏象组 C03/C04/C05：一条走藏象、一条走传统，同一字会出现两种五行，比错判更麻烦。\n"
     "G2 屋宇门户 C07/C08：两者要能区分开，否则报告说不出「门属木、屋属土」的理由。\n"
     "G3 飞禽组 C11 + 羽/鸟/隹：01 表现在写「羽＝金」，C11 建议鸟＝火，已冲突，必须一起定。\n"
     "G4 交通组 C13：车金/舟木 与 都归水，二选一，不能混。\n"
     "G5 声母体系 C14—C19：六条是同一套发音部位逻辑，单改一条会让体系自相矛盾。\n"
     "G6 记录粒度 C01/C02：都是「结论相同要不要拆两条」，一次定死，别一条拆一条不拆。"),
    ("一个要先知道的风险",
     "若 G1 整体翻成藏象（口土、手木、力木），字形路（30%）就与字义路（50%）同源了——"
     "两路不再是独立观测，5:3:2 的票权会失真。走藏象必须同时请专家复核票权，不能只改映射表。"),
    ("裁完之后的链条",
     "24 条 + 3 条 → 改 01 部首表 / 02 声母表 → 3500 字标注（11—13 人周）→ 625 例金标（含 VR 25 例）"
     "→ 10 例端到端复算。前两步不裁完，后面全部动不了。" ),
]

r = 4
for head, body in BLOCKS:
    a = ws0.cell(row=r, column=1, value=head)
    a.font = Font(name="微软雅黑", bold=True, size=10, color=PAL["sub"])
    a.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True, indent=1)
    a.fill = PatternFill("solid", fgColor=PAL["note"])
    b = ws0.cell(row=r, column=2, value=body)
    b.font = Font(name="微软雅黑", size=10)
    b.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True, indent=1)
    b.fill = PatternFill("solid", fgColor=PAL["note"])
    lines = sum(max(1, math.ceil(disp_w(x) / 112)) for x in str(body).split("\n"))
    ws0.row_dimensions[r].height = max(20, lines * 14 + 10)
    r += 1

r += 1
ws0.cell(row=r, column=1, value="裁定进度").font = Font(name="微软雅黑", bold=True, size=11, color=PAL["sub"])
r += 1
prog = [
    ("部首争议 已裁 / 24",
     "=COUNTIF('01 待裁定·部首五行'!$I$4:$I$27,\"A\")+COUNTIF('01 待裁定·部首五行'!$I$4:$I$27,\"B\")"
     "+COUNTIF('01 待裁定·部首五行'!$I$4:$I$27,\"改判\")"),
    ("方法选择 已裁 / 3",
     "=COUNTIF('02 待裁定·方法与节奏'!$I$4:$I$6,\"A\")+COUNTIF('02 待裁定·方法与节奏'!$I$4:$I$6,\"B\")"
     "+COUNTIF('02 待裁定·方法与节奏'!$I$4:$I$6,\"改判\")"),
]
for label, f in prog:
    a = ws0.cell(row=r, column=1, value=label)
    a.font = Font(name="微软雅黑", size=10)
    a.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    b = ws0.cell(row=r, column=2, value=f)
    b.font = Font(name="微软雅黑", bold=True, size=11, color=PAL["sub"])
    b.fill = OK_FILL
    b.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    r += 1

ws0.cell(row=r + 1, column=1, value="注").font = Font(name="微软雅黑", bold=True, size=9, color="9CA3AF")
ws0.cell(row=r + 1, column=2,
         value="24 / 3 是分母；达到即全部裁完。「暂缓」不计入已裁。").font = Font(
    name="微软雅黑", size=9, color="9CA3AF")

# ---------- 01 / 02 ----------
build_judge_sheet(
    wb, "01 待裁定·部首五行",
    "01｜部首与声母争议 24 条（字形 30% 路的判据根基）",
    "来源：字五行判定规则表 v0 · 03 争议裁定记录。I 列下拉选择；「方案 A」为规则表现行口径。",
    ROWS_01, first=False)

build_judge_sheet(
    wb, "02 待裁定·方法与节奏",
    "02｜方法与节奏 3 条（不裁也能开工，但会多返工）",
    "这 3 条影响标注怎么排、要不要先做实验，不改变五行结论本身。",
    ROWS_02, first=False)

wb.save(OUT)
print("saved", OUT)
print("rows01", len(ROWS_01), "rows02", len(ROWS_02))
