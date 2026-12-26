# -*- coding: utf-8 -*-
"""生成"10 例端到端人工复算底稿"工作簿（PRD V2.7 / 14.9 门 2 用）"""
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

OUT = '/home/user/Doubao/chats/38461192043542018/新生儿起名系统_端到端复算底稿_V1.xlsx'
BLUE = '3370FF'
HEAD_FILL = PatternFill('solid', fgColor=BLUE)
SUB_FILL = PatternFill('solid', fgColor='E1EAFF')
THIN = Side(style='thin', color='B8C7D9')
FONT = '微软雅黑'

wb = openpyxl.Workbook()

def style_title(ws, text, ncol):
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=ncol)
    c = ws.cell(row=1, column=1, value=text)
    c.font = Font(name=FONT, bold=True, size=14, color='FFFFFF')
    c.fill = PatternFill('solid', fgColor=BLUE)
    c.alignment = Alignment(horizontal='left', vertical='center')
    ws.row_dimensions[1].height = 28

def style_header(ws, row, ncol):
    for j in range(1, ncol + 1):
        c = ws.cell(row=row, column=j)
        c.font = Font(name=FONT, bold=True, size=10, color='FFFFFF')
        c.fill = HEAD_FILL
        c.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
        b = Border(bottom=THIN)
        c.border = b
    ws.row_dimensions[row].height = 30

def set_widths(ws, widths):
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w

def body(ws, r1, r2, ncol, wrap_cols=()):
    for r in range(r1, r2 + 1):
        for j in range(1, ncol + 1):
            c = ws.cell(row=r, column=j)
            c.font = Font(name=FONT, size=10)
            c.alignment = Alignment(vertical='center',
                                    horizontal='left' if j in wrap_cols else 'center',
                                    wrap_text=(j in wrap_cols))

# ---------------- 00 说明 ----------------
ws = wb.active
ws.title = '00 使用说明'
style_title(ws, '新生儿起名系统 · 端到端人工复算底稿 V1（对应 PRD V2.7 §14.9 门 2 第 2、3 条）', 4)
rows = [
    ('用途', '证明"公式算对了"，而不是"文档自洽"。每例一页底稿：人工纸面算一遍、程序跑一遍、报告展示一遍，三列逐项对齐。'),
    ('为什么必须有', 'PRD 14.9 第 2 条：关键公式的独立手算复核；第 3 条：端到端 10 例复算。两条不过，门 2 不许开，不得对外称"已验证"。'),
    ('与金标的区别', '600 例金标测"单点是否对"（模块级）；本底稿测"串起来是否对"（参数有没有传丢，如 f/m 未进分布、month_branch 未进 S3）。两者不能互相替代。'),
    ('覆盖要求', '10 例必须覆盖：完整/简化 × 双名/单名（四象限各至少 1 例）、随母姓、复姓、不同月令、三种准入模式、无解降级、生肖命中、时间链路（夏令时/子时/节气交界）。台账页已按此排好，不得替换成 10 个同构样本。'),
    ('执行顺序', '① 按台账选例 → ② 人工先用纸/计算器算，填"人工值"列，不许先看程序输出 → ③ 跑程序填"程序值" → ④ 打开报告填"报告值" → ⑤ 看"一致？"列，差异写进差异页 → ⑥ 关掉差异后回填台账结论。'),
    ('判定规则', '三列必须逐项相等才算一致。数值按列示精度比较（分数 0.1、卦气 0.01、分钟 0）；枚举与字符串必须逐字相同（如 weighted 不得写成 majority、percentile 不得写扣后值）。'),
    ('允许的差异', '只允许两类：①文献/口径本身存在两说且已在 PRD 声明（如卦名分级），需在差异页写明依据；②报告展示层的四舍五入。规则计算与程序实现之间的差异一律算缺陷。'),
    ('留档', '每例保存：底稿页 PDF 或截图、人工计算过程照片/扫描、程序输出的 JSON、报告 PDF 命名 E2E-0X_报告.pdf，与本表同目录归档。'),
    ('版本口径', 'PRD rule_version=R-2.7；engine_version（bazixiyong + NameEvaluation 各自）、dictionary_version、tzdata_version 按实际填写，四者缺一该例作废。'),
    ('填写纪律', '空值写"NA"并注明原因，不得留空当作通过；程序未实现写"未实现"，不得填推测值。'),
]
ws.cell(row=3, column=1, value='事项').font = Font(name=FONT, bold=True, size=11)
ws.cell(row=3, column=2, value='说明').font = Font(name=FONT, bold=True, size=11)
ws.cell(row=3, column=1).fill = SUB_FILL
ws.cell(row=3, column=2).fill = SUB_FILL
r = 4
for k, v in rows:
    ws.cell(row=r, column=1, value=k)
    ws.cell(row=r, column=2, value=v)
    r += 1
set_widths(ws, [14, 110])
body(ws, 4, r - 1, 2, wrap_cols=(2,))
for rr in range(4, r):
    ws.row_dimensions[rr].height = 46
    ws.cell(row=rr, column=1).font = Font(name=FONT, size=10, bold=True)
    ws.cell(row=rr, column=1).alignment = Alignment(vertical='center', horizontal='left')

# ---------------- 01 案例台账 ----------------
ws = wb.create_sheet('01 案例台账')
style_title(ws, '01 案例台账：10 例覆盖矩阵（不要改成 10 个同构样本）', 15)
hdr = ['案例号', '名型', '姓氏模式', '姓氏来源', '重点覆盖标签', '出生信息要点',
       '笔画口径', '准入模式', '月支/生肖', '执行人', '执行日期', '状态', '差异条数', '复算结论', '备注']
ws.append([])
ws.append(hdr)
style_header(ws, 2, len(hdr))
cases = [
    ('E2E-01', '双名', '完整', '父姓', '基线例：四象限之"完整+双名"，9 点/15.5',
     '2026-03-12 09:20，东八区 120°E 附近，无夏令时', '简体', '严格', '卯/马', '', '', '未开始', 0, '', ''),
    ('E2E-02', '双名', '完整', '随母姓', 's=m 而 f 仍进财帛宫/事业宫；口径切换（康熙）',
     '2026-06-02 21:40，东八区', '康熙', '严格', '午/马', '', '', '未开始', 0, '', '重点核对 f≠s'),
    ('E2E-03', '双名', '完整', '复姓（欧阳）', '复姓 s=两字和；宽松模式分档 90/80/60',
     '2026-09-18 14:05，东八区', '简体', '宽松', '酉/鸡', '', '', '未开始', 0, '', ''),
    ('E2E-04', '双名', '简化', '仅父姓', '四象限之"简化+双名"，6 点/10.0，三宫停用',
     '2026-01-08 07:30，东八区', '简体', '严格', '丑/羊', '', '', '未开始', 0, '', '核对 points_used=6'),
    ('E2E-05', '单名', '完整', '父姓', '四象限之"完整+单名"，8 点/14.5；只算总卦；单名三档角标',
     '2026-04-25 12:10，东八区', '简体', '严格', '辰/龙', '', '', '未开始', 0, '', 'split 必须为 null'),
    ('E2E-06', '单名', '简化', '仅母姓', '四象限之"简化+单名"，5 点/9.0；单名降级 no_op',
     '2026-11-30 18:55，东八区', '简体', '宽松', '亥/猪', '', '', '未开始', 0, '', '重点核对 5 点专用分布'),
    ('E2E-07', '双名', '完整', '父姓', '自定义模式：用户勾选 3 个五行并排序，分档 100/85/70',
     '2026-07-14 03:15，东八区', '康熙', '自定义（3 个五行）', '未/羊', '', '', '未开始', 0, '', '核对位次即勾选顺序'),
    ('E2E-08', '双名', '完整', '父姓', '无解降级：严格→宽松→仍无解则提示调条件，留痕 relaxation_applied',
     '2026-02-19 23:10，东八区', '简体', '严格（预期无解）', '寅/虎', '', '', '未开始', 0, '', '可人为收紧避讳触发'),
    ('E2E-09', '双名', '完整', '父姓', '生肖命中：字根扣 4/字，核对百分位与最终分两段',
     '2026-05-06 10:45，东八区', '简体', '严格', '巳/蛇', '', '', '未开始', 0, '', '断言：命中后 final 不上升'),
    ('E2E-10', '双名', '完整', '复姓（司马）', '时间链路：23:50 出生（子初换日）+ 1988 夏令时 + 节气交界 ±30 分钟',
     '1988-04-10 23:50，东八区（当年夏令时）', '简体', '严格', '辰/龙', '', '', '未开始', 0, '', '双盘并行，记临界盘'),
]
for c in cases:
    ws.append(list(c))
last = 2 + len(cases)
body(ws, 3, last, len(hdr), wrap_cols=(5, 6, 15))
set_widths(ws, [9, 7, 9, 13, 42, 34, 9, 18, 10, 9, 11, 9, 9, 10, 22])
ws.freeze_panes = 'B3'

# ---------------- 02 复算底稿（长表） ----------------
ws = wb.create_sheet('02 复算底稿')
style_title(ws, '02 复算底稿：46 个检查点 × 三列对齐（人工 / 程序 / 报告），按案例号筛选后打印即单例一页', 10)
hdr2 = ['案例号', '步骤', '阶段', '检查项（字段）', '规则来源', '人工值', '程序值', '报告值', '一致？', '差异说明']
ws.append([])
ws.append(hdr2)
style_header(ws, 2, len(hdr2))

steps = [
    ('S01', '输入', '公历/农历换算结果、闰月标记', '7.1 FR-01'),
    ('S02', '输入', '标准化出生时刻（LCT，分钟）', '8.12.1 步1'),
    ('S03', '输入', '出生地时区 ID 与标准经线', '8.12.1 步3'),
    ('S04', '真太阳时', '夏令时扣除量（分钟）', '8.12.1 步2'),
    ('S05', '真太阳时', '经度修正（分钟，(经度−标准经线)×4）', '8.12.1 步4'),
    ('S06', '真太阳时', '均时差（分钟，NOAA）', '8.12.1 步5'),
    ('S07', '真太阳时', '真太阳时结果（分钟）；是否跨子时', '8.12.1 步6'),
    ('S08', '排盘', '年柱（立春为界）', '6.2 阶段2'),
    ('S09', '排盘', '月柱（节气交接精确时刻）', '6.2 阶段2'),
    ('S10', '排盘', '日柱', '6.2 阶段2'),
    ('S11', '排盘', '时柱（时间未知时记十二时辰交集）', '8.12'),
    ('S12', '排盘', '月支 month_branch、生肖 z', '8.12'),
    ('S13', '喜用', '三派结论：旺衰 / 格局 / 调候', '7.2'),
    ('S14', '喜用', 'Top1/Top2/Top3 五行与 role 原值（主用/辅用/条件用）', '8.2'),
    ('S15', '喜用', 'avoid 列表；confidence', '8.2'),
    ('S16', '准入', 'admission_mode（strict/loose/custom）', '8.2、7.3'),
    ('S17', '准入', '准入五行集合（逐字允许的五行）', '7.3'),
    ('S18', '准入', '是否命中忌神硬禁（应为否）', '8.9'),
    ('S19', '准入', 'relaxation_applied（单名应为 no_op）', '7.3、8.2'),
    ('S20', '字池', '过滤后候选字数；是否触发补位', '6.2 阶段5'),
    ('S21', '理论X', '参数元组 8 项（口径,s,f,m,z,sex,姓氏模式,名型）', '8.5、D-48'),
    ('S22', '理论X', '理论 X 序列前 3（含各 X 得分）', '8.5'),
    ('S23', '可实现X', '可实现 X 序列前 3', '8.5'),
    ('S24', '可实现X', '补位项 theoretical_only 标记', '8.5'),
    ('S25', '拆分', '推荐拆分前 3（取第 1 个核对 a/b）', '8.6、D-45'),
    ('S26', '拆分', 'S2 原始分（按四象限取点）', '8.6、8.3'),
    ('S27', '拆分', 'S3_split 与 S3_total 原始分', '8.7.3'),
    ('S28', '拆分', 'R = 0.75·norm(S2) + 0.25·norm(S3_split)', '8.6'),
    ('S29', '归一化', 'R_S2 参数元组与 normalization_reference_id 前段', '8.6、14.3'),
    ('S30', '归一化', 'norm(S2)（百分位，与扣分无关）', '8.6'),
    ('S31', '归一化', 'R_S3_split / R_S3_total 的 ref id 与归一值', '8.6、8.7.3'),
    ('S32', '生肖', '命中字根 / 支关系；penalty（≤8 双名、≤4 单名）', '8.8.3'),
    ('S33', '笔画分', 'S_笔画_百分位 = norm(S2)', '8.8.3、D-53'),
    ('S34', '笔画分', 'S_笔画_最终 = max(0, 百分位 − penalty)', '8.8.3、D-53'),
    ('S35', '笔画分', 'bihua_status 三档（达标/次优/偏离）', '8.8.2'),
    ('S36', '梅花', 'S_梅花（0.75/0.25；单名只取总卦）', '8.7.3'),
    ('S37', '七维', 'S_八字（按模式分档，见 8.2 表）', '8.2'),
    ('S38', '七维', 'S_音律（逐条扣分项可复算）', '8.8.4'),
    ('S39', '七维', 'S_字义（极向/意象/出处/成词）', '8.8.4'),
    ('S40', '七维', 'S_字形（原始 85 分 ÷0.85）', '8.8.4、D-47'),
    ('S41', '七维', 'S_独特（单字均分 50% + 组合分 50%）', '8.8.4'),
    ('S42', '总分', 'S_名字 加权总分', '8.8、D-11'),
    ('S43', '总分', '加总式七项相加是否等于总分', '8.8.1'),
    ('S44', '三层分', '名字质量 / 命理适配 / 民俗数理', '8.8.5'),
    ('S45', '报告', '报告页展示的 5 个关键数与接口一致', '11.3'),
    ('S46', '版本', 'engine_version / rule_version / dictionary_version / tzdata_version', '6.3、D-56'),
]
r = 3
for c in cases:
    for st in steps:
        ws.cell(row=r, column=1, value=c[0])
        ws.cell(row=r, column=2, value=st[0])
        ws.cell(row=r, column=3, value=st[1])
        ws.cell(row=r, column=4, value=st[2])
        ws.cell(row=r, column=5, value=st[3])
        ws.cell(row=r, column=9, value='=IF(COUNTA(F{0}:H{0})<3,"待填",IF(AND(F{0}=G{0},G{0}=H{0}),"一致","差异"))'.format(r))
        r += 1
lastrow = r - 1
body(ws, 3, lastrow, len(hdr2), wrap_cols=(4, 5))
for rr in range(3, lastrow + 1):
    ws.cell(row=rr, column=9).font = Font(name=FONT, size=10, bold=True)
set_widths(ws, [9, 7, 10, 52, 18, 16, 16, 16, 8, 26])
ws.freeze_panes = 'F3'
ws.auto_filter.ref = 'A2:J{}'.format(lastrow)

# ---------------- 03 差异清单 ----------------
ws = wb.create_sheet('03 差异清单')
style_title(ws, '03 差异清单：一条差异一行，关闭后才可回填台账结论', 11)
hdr3 = ['差异编号', '案例号', '步骤', '检查项', '差异类型', '人工值', '程序值', '报告值', '根因', '影响门槛（14.9）', '关闭状态']
ws.append([])
ws.append(hdr3)
style_header(ws, 2, len(hdr3))
for i in range(1, 21):
    ws.cell(row=2 + i, column=1, value='D-{:02d}'.format(i))
body(ws, 3, 22, len(hdr3), wrap_cols=(4, 9))
set_widths(ws, [9, 9, 7, 30, 12, 14, 14, 14, 40, 16, 10])
ws.freeze_panes = 'C3'

# ---------------- 04 判定汇总 ----------------
ws = wb.create_sheet('04 判定汇总')
style_title(ws, '04 判定汇总：10 例通过与 14.9 六条门槛的对应关系', 6)
ws.append([])
ws.append(['案例号', '覆盖标签', '已填检查点', '一致', '差异', '结论'])
style_header(ws, 2, 6)
r = 3
for c in cases:
    ws.cell(row=r, column=1, value=c[0])
    ws.cell(row=r, column=2, value=c[4])
    ws.cell(row=r, column=3, value='=COUNTIFS(\'02 复算底稿\'!$A:$A,A{0},\'02 复算底稿\'!$I:$I,"<>待填")'.format(r))
    ws.cell(row=r, column=4, value='=COUNTIFS(\'02 复算底稿\'!$A:$A,A{0},\'02 复算底稿\'!$I:$I,"一致")'.format(r))
    ws.cell(row=r, column=5, value='=COUNTIFS(\'02 复算底稿\'!$A:$A,A{0},\'02 复算底稿\'!$I:$I,"差异")'.format(r))
    ws.cell(row=r, column=6, value='=IF(C{0}<46,"未完成",IF(E{0}=0,"通过","有差异"))'.format(r))
    r += 1
body(ws, 3, r - 1, 6, wrap_cols=(2,))
set_widths(ws, [10, 48, 12, 9, 9, 11])
ws.freeze_panes = 'B3'

r += 1
ws.cell(row=r, column=1, value='14.9 门 2 六条门槛 · 本次复算能覆盖哪几条').font = Font(name=FONT, bold=True, size=11)
r += 1
ws.cell(row=r, column=1, value='门槛')
ws.cell(row=r, column=2, value='由谁证明')
ws.cell(row=r, column=3, value='状态')
for j in (1, 2, 3):
    ws.cell(row=r, column=j).fill = SUB_FILL
    ws.cell(row=r, column=j).font = Font(name=FONT, bold=True, size=10)
gates = [
    ('第 1 条：600 例金标全过', '14.7 金标台账（不在本表）', '未完成'),
    ('第 2 条：关键公式独立手算', '本表 S26—S34、S42—S44 的"人工值"列 + 纸面计算留档', '进行中'),
    ('第 3 条：端到端 10 例复算', '本表全部 46 步 × 10 例，差异全部关闭', '进行中'),
    ('第 4 条：双均分 ≥ 4.0', '14.2 专家评分（语言组 3 人 + 命理组 3 人）', '未完成'),
    ('第 5 条：ICC(2,3) ≥ 0.70', '14.2 / 14.5 统计', '未完成'),
    ('第 6 条：无未关闭 P0', '本表差异页 + 需求侧 P0 清单', '未完成'),
]
for g in gates:
    r += 1
    for j, v in enumerate(g, start=1):
        ws.cell(row=r, column=j, value=v)
body(ws, r - 5, r, 3, wrap_cols=(2, 3))
for rr in range(r - 5, r + 1):
    ws.row_dimensions[rr].height = 30

wb.save(OUT)
print('saved', OUT, 'rows', lastrow)
