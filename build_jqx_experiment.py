# -*- coding: utf-8 -*-
"""j/q/x 尖团 50 字分层实验表 V1"""
import math
from copy import copy

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

OUT = "/home/user/Doubao/chats/38461192043542018/字五行_jqx尖团50字实验_V1.xlsx"

PAL = {"title": "3370FF", "sub": "133C9A", "head": "E1EAFF", "line": "B8C7D9", "note": "F5F7FA"}
LINE = Side(style="thin", color=PAL["line"])
INPUT_FILL = PatternFill("solid", fgColor="FFF9E6")

HDR = ["序号", "字", "拼音", "中古声母", "声母组", "尖团", "现方案五音",
       "统一归金是否错判", "权重（默认1·口径待定）", "加权错判", "标注置信度", "专家复核", "复核备注"]
WIDTH = [6, 7, 11, 11, 11, 8, 13, 15, 19, 10, 11, 12, 34]

# (字, 拼音, 中古声母, 声母组, 尖团, 现方案五音, 置信度, 备注)
CHI = [
    ("静", "jìng", "从", "精组", "尖音", "金（齿）", "高", "疾郢切，浊上；同音靖、净"),
    ("靖", "jìng", "从", "精组", "尖音", "金（齿）", "高", "与静同切，高频男名用字"),
    ("晴", "qíng", "从", "精组", "尖音", "金（齿）", "高", "疾盈切；与情同切"),
    ("情", "qíng", "从", "精组", "尖音", "金（齿）", "高", "疾盈切"),
    ("齐", "qí", "从", "精组", "尖音", "金（齿）", "中", "徂奚切；另有又音，需按主切"),
    ("全", "quán", "从", "精组", "尖音", "金（齿）", "高", "疾缘切"),
    ("清", "qīng", "清", "精组", "尖音", "金（齿）", "高", "七情切；清母本字"),
    ("千", "qiān", "清", "精组", "尖音", "金（齿）", "高", "苍先切"),
    ("请", "qǐng", "清", "精组", "尖音", "金（齿）", "高", "七静切"),
    ("秋", "qiū", "清", "精组", "尖音", "金（齿）", "高", "七由切"),
    ("精", "jīng", "精", "精组", "尖音", "金（齿）", "高", "子盈切；精母本字"),
    ("俊", "jùn", "精", "精组", "尖音", "金（齿）", "高", "子峻切；易被误当团音"),
    ("骏", "jùn", "精", "精组", "尖音", "金（齿）", "高", "子峻切；与俊同切"),
    ("晋", "jìn", "精", "精组", "尖音", "金（齿）", "高", "即刃切"),
    ("晶", "jīng", "精", "精组", "尖音", "金（齿）", "高", "子盈切；与精同切"),
    ("新", "xīn", "心", "精组", "尖音", "金（齿）", "高", "息邻切"),
    ("心", "xīn", "心", "精组", "尖音", "金（齿）", "高", "息林切；心母本字"),
    ("星", "xīng", "心", "精组", "尖音", "金（齿）", "高", "桑经切"),
    ("秀", "xiù", "心", "精组", "尖音", "金（齿）", "高", "息救切"),
    ("笑", "xiào", "心", "精组", "尖音", "金（齿）", "高", "私妙切"),
    ("宣", "xuān", "心", "精组", "尖音", "金（齿）", "高", "须缘切"),
    ("雪", "xuě", "心", "精组", "尖音", "金（齿）", "高", "相绝切"),
    ("祥", "xiáng", "邪", "精组", "尖音", "金（齿）", "高", "似羊切；邪母清化"),
    ("席", "xí", "邪", "精组", "尖音", "金（齿）", "中", "祥易切；入声，需确认取读"),
    ("徐", "xú", "邪", "精组", "尖音", "金（齿）", "高", "似鱼切"),
]

YA = [
    ("嘉", "jiā", "见", "见晓组", "团音", "木（牙）", "高", "古牙切"),
    ("佳", "jiā", "见", "见晓组", "团音", "木（牙）", "高", "古膎切"),
    ("家", "jiā", "见", "见晓组", "团音", "木（牙）", "高", "古牙切"),
    ("君", "jūn", "见", "见晓组", "团音", "木（牙）", "高", "举云切"),
    ("京", "jīng", "见", "见晓组", "团音", "木（牙）", "高", "举卿切"),
    ("景", "jǐng", "见", "见晓组", "团音", "木（牙）", "中", "居影切；与精、晶同音不同源，是本样本关键对照"),
    ("坚", "jiān", "见", "见晓组", "团音", "木（牙）", "高", "古贤切"),
    ("金", "jīn", "见", "见晓组", "团音", "木（牙）", "高", "居吟切；与钦（溪母）同韵异声，是本样本关键对照"),
    ("钦", "qīn", "溪", "见晓组", "团音", "木（牙）", "高", "去金切"),
    ("卿", "qīng", "溪", "见晓组", "团音", "木（牙）", "高", "去京切"),
    ("庆", "qìng", "溪", "见晓组", "团音", "木（牙）", "高", "丘敬切"),
    ("启", "qǐ", "溪", "见晓组", "团音", "木（牙）", "高", "康礼切"),
    ("杰", "jié", "群", "见晓组", "团音", "木（牙）", "高", "渠列切；与捷同音不同源"),
    ("琪", "qí", "群", "见晓组", "团音", "木（牙）", "高", "渠之切"),
    ("琴", "qín", "群", "见晓组", "团音", "木（牙）", "高", "巨金切"),
    ("勤", "qín", "群", "见晓组", "团音", "木（牙）", "高", "巨斤切"),
    ("强", "qiáng", "群", "见晓组", "团音", "木（牙）", "中", "巨良切；有又音，需按主切"),
    ("乔", "qiáo", "群", "见晓组", "团音", "木（牙）", "高", "巨娇切"),
    ("琼", "qióng", "群", "见晓组", "团音", "木（牙）", "高", "渠营切"),
    ("欣", "xīn", "晓", "见晓组", "团音", "木（牙）", "高", "许斤切；与心、新同音不同源"),
    ("熙", "xī", "晓", "见晓组", "团音", "木（牙）", "高", "许其切"),
    ("馨", "xīn", "晓", "见晓组", "团音", "木（牙）", "高", "呼形切"),
    ("晓", "xiǎo", "晓", "见晓组", "团音", "木（牙）", "高", "呼鸟切；晓母本字"),
    ("萱", "xuān", "晓", "见晓组", "团音", "木（牙）", "高", "况袁切；与宣同音不同源"),
    ("贤", "xián", "匣", "见晓组", "团音", "木（牙）", "高", "胡田切"),
]

TRAP = [
    ("捷", "jié", "从", "精组", "尖音", "金（齿）", "中", "高频易错：与杰、洁同音，但为从母尖音，误判率预计最高"),
    ("婕", "jié", "精", "精组", "尖音", "金（齿）", "中", "高频易错：女名常用，形声偏旁误导为见组"),
    ("绚", "xuàn", "晓", "见晓组", "团音", "木（牙）", "中", "高频易错：与宣、萱同音，声母却是晓母而非心母"),
    ("娟", "juān", "影", "其他源", "不分尖团", "不作两源判", "低", "现代 j 但中古影母细音，既非牙也非齿，须单列第三类"),
]


def disp_w(v):
    return sum(2 if ord(ch) > 127 else 1 for ch in str(v or ""))


def style_header(ws, row, ncol):
    for c in range(1, ncol + 1):
        cell = ws.cell(row=row, column=c)
        cell.fill = PatternFill("solid", fgColor=PAL["head"])
        cell.font = Font(name="微软雅黑", bold=True, color=PAL["sub"], size=10)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        b = copy(cell.border)
        b.bottom = LINE
        cell.border = b


def sheet_frame(ws, title, subtitle, ncol):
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
    ws.row_dimensions[3].height = 40
    for i, w in enumerate(WIDTH, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w


def fill_rows(ws, rows, start_row=4):
    for r, rec in enumerate(rows, start=start_row):
        seq = r - start_row + 1
        char, py, sm, grp, jian, wuxing, conf, note = rec
        vals = [seq, char, py, sm, grp, jian, wuxing]
        for c, v in enumerate(vals, start=1):
            cell = ws.cell(row=r, column=c, value=v)
            cell.font = Font(name="微软雅黑", size=10)
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        for col, v in ((8, f'=IF(F{r}="团音",1,0)'), (9, 1), (10, f"=H{r}*I{r}"),
                       (11, conf), (12, None), (13, note)):
            cell = ws.cell(row=r, column=col, value=v)
            cell.font = Font(name="微软雅黑", size=10)
            cell.alignment = Alignment(horizontal="center" if col in (8, 9, 10, 11, 12) else "left",
                                       vertical="center", wrap_text=True)
            if col in (9, 12):
                cell.fill = INPUT_FILL
        ws.row_dimensions[r].height = 28

    return start_row + len(rows) - 1


wb = Workbook()

# ---------------- 00 说明 ----------------
ws0 = wb.active
ws0.title = "00 说明"
ws0.column_dimensions["A"].width = 26
ws0.column_dimensions["B"].width = 112

ws0.merge_cells("A1:B1")
c = ws0["A1"]
c.value = "j / q / x 尖团分层实验 · 50 字清单 V1"
c.fill = PatternFill("solid", fgColor=PAL["title"])
c.font = Font(name="微软雅黑", bold=True, color="FFFFFF", size=14)
c.alignment = Alignment(horizontal="left", vertical="center", indent=1)
ws0.row_dimensions[1].height = 34

BLOCKS = [
    ("这次要定的是什么",
     "C17 暂缓的唯一缺口：j/q/x 这三个声母，按「齿（金）」统一落库，还是按字拆成「齿金／牙木」两套。"
     "本表给的是判据所需的样本与算法，不是结论。"),
    ("样本怎么选的",
     "25 齿源＋25 牙源，全部取自高频取名字；两个方向各覆盖精、清、从、心、邪（齿）与见、溪、群、晓、匣（牙）五个声母，"
     "避免只抽到一个声母就下结论。每字只给中古声母，不给反切——反切易抄错，声母才是本次要用的字段。"),
    ("⚠ 一个必须先认的结构性限制",
     "25/25 分层意味着：等权错判率必然等于 50%，这个数字由抽样比例决定，不是字库真实占比 θ。"
     "所以本表的错判率只能用于「权重口径定好之后」的比较，不能直接拿去对 15% 阈值。"
     "真实的 θ（3500 字 jqx 子集里牙源字占多少）必须在全字表上数，本表不产出。"),
    ("那 15% 到底挂在哪",
     "建议挂两处、各管一件事：\n"
     "① 标注争议率（专家复核判「存疑／改判」的比例）—— 判「这批标注能不能外包」。>15% 说明规则没写清，先修标注手册再谈全量。\n"
     "② θ（全字表牙源占比）—— 判「拆不拆两套」。θ>15% 才值得拆，否则统一归金更省。\n"
     "两个 15% 用同一个数只是巧合，别混成一个判据。"),
    ("权重列为什么留空口径",
     "权重默认 1，但等权会让「嘉、欣」和生僻字同权。正式算之前要定三选一：等权 / 取名语料字频 / 公安部 top50 命中加倍。"
     "权重一改，03 页的加权错判率自动重算，不用改表。"),
    ("怎么用这张表",
     "① 让顾问只做一件事：核「中古声母」列，判 认可／存疑／改判，写进 L 列（下拉）。其余列不用动。\n"
     "② 04 页有 4 个陷阱字，专门测「他是不是按声母判而不是按语感判」——这 4 个不进两源统计。\n"
     "③ 复核完成后看 03 页：争议率决定进不进全量，θ 决定拆不拆。"),
    ("本表的证据边界",
     "中古声母为逐字查《广韵》声母所得，共性明确的标「高」，有又音或取读需确认的标「中」，"
     "现代声母与中古来源不符的标「低」。没有把握的字没有硬塞进来——50 字里没有一个是靠猜填的。"),
]
r = 3
for head, body in BLOCKS:
    a = ws0.cell(row=r, column=1, value=head)
    a.font = Font(name="微软雅黑", bold=True, size=10, color=PAL["sub"])
    a.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True, indent=1)
    a.fill = PatternFill("solid", fgColor=PAL["note"])
    b = ws0.cell(row=r, column=2, value=body)
    b.font = Font(name="微软雅黑", size=10)
    b.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True, indent=1)
    b.fill = PatternFill("solid", fgColor=PAL["note"])
    lines = sum(max(1, math.ceil(disp_w(x) / 106)) for x in str(body).split("\n"))
    ws0.row_dimensions[r].height = max(20, lines * 14 + 10)
    r += 1

# ---------------- 01 / 02 ----------------
ws1 = wb.create_sheet("01 齿源25字")
sheet_frame(ws1, "01｜齿源（尖音）25 字 · 精组 · 现方案判金",
            "只需核 D 列中古声母，L 列选认可／存疑／改判；H、J 两列是公式，别覆盖。", len(HDR))
last1 = fill_rows(ws1, CHI)
ws1.freeze_panes = "C4"

ws2 = wb.create_sheet("02 牙源25字")
sheet_frame(ws2, "02｜牙源（团音）25 字 · 见晓组 · 现方案判木",
            "与 01 页同结构；本页 H 列应为 1（统一归金即错判），可用于自查公式是否生效。", len(HDR))
last2 = fill_rows(ws2, YA)
ws2.freeze_panes = "C4"

for ws, last in ((ws1, last1), (ws2, last2)):
    dv = DataValidation(type="list", formula1='"认可,存疑,改判"', allow_blank=True,
                        showDropDown=False)
    dv.prompt = "按中古声母核：认可／存疑／改判"
    ws.add_data_validation(dv)
    dv.add(f"L4:L{last}")

# ---------------- 03 判据计算 ----------------
ws3 = wb.create_sheet("03 判据计算")
ws3.column_dimensions["A"].width = 30
ws3.column_dimensions["B"].width = 22
ws3.column_dimensions["C"].width = 66

ws3.merge_cells("A1:C1")
c = ws3["A1"]
c.value = "03｜判据计算（改权重、填复核后自动重算）"
c.fill = PatternFill("solid", fgColor=PAL["title"])
c.font = Font(name="微软雅黑", bold=True, color="FFFFFF", size=13)
c.alignment = Alignment(horizontal="left", vertical="center", indent=1)
ws3.row_dimensions[1].height = 30

q1 = "'01 齿源25字'!L4:L%d" % last1
q2 = "'02 牙源25字'!L4:L%d" % last2
DQ = chr(34)
DISPUTE = ("=IF(COUNTA(%s)+COUNTA(%s)=0,%s%s," % (q1, q2, DQ, DQ)
           + "(COUNTIF(%s,%s存疑%s)+COUNTIF(%s,%s改判%s)+COUNTIF(%s,%s存疑%s)+COUNTIF(%s,%s改判%s))" % (q1,DQ,DQ,q1,DQ,DQ,q2,DQ,DQ,q2,DQ,DQ)
           + "/(COUNTA(%s)+COUNTA(%s)))" % (q1, q2))

rows3 = [
    ("样本量（齿＋牙）",
     f"=COUNTA('01 齿源25字'!B4:B{last1})+COUNTA('02 牙源25字'!B4:B{last2})", None, "不含 04 页陷阱字"),
    ("齿源字数", f"=COUNTA('01 齿源25字'!B4:B{last1})", None, "精组：精/清/从/心/邪"),
    ("牙源字数", f"=COUNTA('02 牙源25字'!B4:B{last2})", None, "见晓组：见/溪/群/晓/匣"),
    ("权重合计",
     f"=SUM('01 齿源25字'!I4:I{last1})+SUM('02 牙源25字'!I4:I{last2})", None, "权重口径未定时全部为 1"),
    ("加权错判合计",
     f"=SUM('01 齿源25字'!J4:J{last1})+SUM('02 牙源25字'!J4:J{last2})", None, "「统一归金」下被误判为金的加权字数"),
    ("错判率（本样本）", "=IF(B6=0,\"\",B7/B6)", "0.0%",
     "25/25 分层下恒为 50%，不能当 θ 用"),
    ("标注争议率", DISPUTE, "0.0%", "已复核者中判「存疑／改判」的比例；复核数为 0 时留空"),
    ("阈值（两处共用数值）", 0.15, "0.0%", "你定的 15%；含义不同，见 00 页"),
    ("结论① 标注是否合格",
     "=IF(B9=\"\",\"待复核\",IF(B9>B10,\"先修标注手册，不进全量\",\"标注可外包，进全量\"))",
     None, "争议率 ≤15% 才进全量"),
    ("θ 真实牙源占比（全字表）", None, "0.0%",
     "空着是因为没跑：需在 3500 字 jqx 子集上逐字数中古声母，约 0.5 人日；本表不产出"),
    ("结论② 拆不拆两套 initial",
     "=IF(B12=\"\",\"待 θ 统计\",IF(B12>B10,\"拆：j/q/x 按字覆盖，声母表降为默认值\",\"不拆：统一归齿（金）\"))",
     None, "θ>15% 才拆"),
]
r = 3
for label, val, fmt, note in rows3:
    a = ws3.cell(row=r, column=1, value=label)
    a.font = Font(name="微软雅黑", size=10, bold=(label.startswith("结论")))
    a.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True, indent=1)
    b = ws3.cell(row=r, column=2, value=val)
    b.font = Font(name="微软雅黑", size=11, bold=True, color=PAL["sub"])
    b.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    if fmt:
        b.number_format = fmt
    b.fill = PatternFill("solid", fgColor="E9F7EF")
    if r == 12:
        b.fill = INPUT_FILL
    note_c = ws3.cell(row=r, column=3, value=note)
    note_c.font = Font(name="微软雅黑", size=9, color="6B7280")
    note_c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
    ws3.row_dimensions[r].height = 26
    r += 1

# ---------------- 04 陷阱字 ----------------
ws4 = wb.create_sheet("04 陷阱字")
sheet_frame(ws4, "04｜陷阱字 4 个 · 不进两源统计",
            "用途：测标注者是按中古声母判，还是按现代读音的语感判。这四个若判错，说明标注手册必须先补「同音不同源」一节。",
            len(HDR))
last4 = fill_rows(ws4, TRAP)
ws4.freeze_panes = "C4"

wb.save(OUT)
print("saved", OUT)
print("齿", len(CHI), "牙", len(YA), "陷阱", len(TRAP))
