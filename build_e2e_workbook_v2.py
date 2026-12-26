# -*- coding: utf-8 -*-
"""端到端复算底稿 V2（PRD V2.8 口径确认后）：人工侧只留 6 处手算，其余为口径判断"""
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

OUT = '/home/user/Doubao/chats/38461192043542018/新生儿起名系统_端到端复算底稿_V2.xlsx'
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
        c.border = Border(bottom=THIN)
    ws.row_dimensions[row].height = 34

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

# ================= 00 说明 =================
ws = wb.active
ws.title = '00 使用说明'
style_title(ws, '新生儿起名系统 · 端到端复算底稿 V2（PRD V2.8 §14.9 门 2 第 2、3 条）', 4)
rows = [
    ('V2 改了什么', '14 项边界口径已于 2026-12-19 拍板（PRD 1.10，D-58—D-71）。原来 46 步都要人算，现在只剩 6 步要手算，其余 42 步是“口径判断”：看一眼程序值是否符合已定口径即可，不需求解。'),
    ('要手算的 6 步', 'S26（S2 原始分）、S33（笔画百分位）、S34（笔画最终分）、S42（总分）、S43（加总核对）、S44（三层分）。一例约 10 分钟，纸加计算器即可。'),
    ('要判断的 42 步', '每步都写明依据（章节号或 D 编号）。判断只有三种：符合口径 ✓、不符合 ✗、本步不适用 NA。不需要会算，只需要会对比。'),
    ('为什么不能代替金标', '600 例金标测“单点算得对不对”（模块级）；本底稿测“参数有没有在链路里传丢”（端到端），例如 f/m 未进分布、month_branch 未进 S3、关闭真太阳时后仍按校正值排盘。'),
    ('覆盖要求', '10 例必须覆盖四象限（完整/简化 × 双名/单名）、随母姓、复姓、不同月令、三种准入、无解降级、生肖命中、时间链路（夏令时/子时/节气交界）。台账已排好，不得替换成 10 个同构样本。'),
    ('执行顺序', '①按台账选例 → ②先自己做完 6 步手算填“人工/口径值” → ③跑程序填“程序值” → ④打开报告填“报告值” → ⑤看“一致？”列 → ⑥差异进 03 页 → ⑦关闭后回填台账结论。'),
    ('判定规则', '三列逐项相同才算一致。数值按列示精度比（内部 4 位、展示 1 位，见 D-71）；枚举与字符串逐字相同（weighted 不得写成 majority，percentile 不得写扣后值）。'),
    ('允许的差异', '只有两类：①文献或口径本身两说且 PRD 已声明；②展示层四舍五入。规则与实现之间的差异一律算缺陷。'),
    ('口径一致性红线', '门槛 1—3 的样本一律用真太阳时开启态（D-62）；人工指定笔画（stroke_source=manual）的字不入样本（D-67）；这两类样本只能做体验回归。'),
    ('留档', '每例保存：底稿页 PDF／截图、手算过程照片、程序输出 JSON、报告 PDF，命名 E2E-0X_报告.pdf，与本表同目录归档。'),
    ('版本口径', 'rule_version 不因 V2.8 升级（规则未变，只补边界与展示）；engine_version、字典版本、tzdata_version 按实测填，缺一该例作废。'),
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
set_widths(ws, [16, 118])
body(ws, 4, r - 1, 2, wrap_cols=(2,))
for rr in range(4, r):
    ws.row_dimensions[rr].height = 48
    ws.cell(row=rr, column=1).font = Font(name=FONT, size=10, bold=True)
    ws.cell(row=rr, column=1).alignment = Alignment(vertical='center', horizontal='left')

# ================= 01 台账 =================
ws = wb.create_sheet('01 案例台账')
style_title(ws, '01 案例台账：10 例覆盖矩阵 + 本例重点核哪条口径', 16)
hdr = ['案例号', '名型', '姓氏模式', '姓氏来源', '覆盖标签', '本例重点核的口径', '出生信息要点',
       '笔画口径', '准入模式', '月支/生肖', '执行人', '执行日期', '状态', '差异条数', '复算结论', '备注']
ws.append([])
ws.append(hdr)
style_header(ws, 2, len(hdr))
cases = [
    ('E2E-01', '双名', '完整', '父姓', '基线：完整+双名，9 点/15.5', 'D-71 展示精度、D-70 时间双列',
     '2026-03-12 09:20，东八区，无夏令时', '简体', '严格', '卯/马', '', '', '未开始', 0, '', ''),
    ('E2E-02', '双名', '完整', '随母姓', 's=m，f 仍进财帛/事业；康熙口径', 'D-67（遇缺笔画字时）',
     '2026-06-02 21:40，东八区', '康熙', '严格', '午/马', '', '', '未开始', 0, '', '重点核 f≠s'),
    ('E2E-03', '双名', '完整', '复姓（欧阳）', '复姓 s=两字和；宽松分档 90/80/60', 'D-69 补位不得进推荐',
     '2026-09-18 14:05，东八区', '简体', '宽松', '酉/鸡', '', '', '未开始', 0, '', ''),
    ('E2E-04', '双名', '简化', '仅父姓', '简化+双名，6 点/10.0，三宫停用', '简化模式专用分布不外溢',
     '2026-01-08 07:30，东八区', '简体', '严格', '丑/羊', '', '', '未开始', 0, '', '核对 points_used=6'),
    ('E2E-05', '单名', '完整', '父姓', '完整+单名，8 点/14.5，只算总卦', 'D-68 单名角标阈值',
     '2026-04-25 12:10，东八区', '简体', '严格', '辰/龙', '', '', '未开始', 0, '', 'split 必须为 null'),
    ('E2E-06', '单名', '简化', '仅母姓', '简化+单名，5 点/9.0；降级 no_op', 'D-60 只出 Top1、D-68',
     '2026-11-30 18:55，东八区', '简体', '宽松', '亥/猪', '', '', '未开始', 0, '', '重点核 5 点专用分布'),
    ('E2E-07', '双名', '完整', '父姓', '自定义 3 个五行，分档 100/85/70', '自查自定义不进自动降级链',
     '2026-07-14 03:15，东八区', '康熙', '自定义（3 个）', '未/羊', '', '', '未开始', 0, '', '核对位次即勾选顺序'),
    ('E2E-08', '双名', '完整', '父姓', '无解降级：严格→宽松→提示调条件', 'D-66 避讳同音可制造无解',
     '2026-02-19 23:10，东八区', '简体', '严格（预期无解）', '寅/虎', '', '', '未开始', 0, '', '收紧避讳触发'),
    ('E2E-09', '双名', '完整', '父姓', '生肖命中：每字扣 4，两段分差', 'D-53 两段分、D-66 同音避讳',
     '2026-05-06 10:45，东八区', '简体', '严格', '巳/蛇', '', '', '未开始', 0, '', 'final 不得高于 percentile'),
    ('E2E-10', '双名', '完整', '复姓（司马）', '23:50 出生（晚子时）+1988 夏令时+节气交界', 'D-58 晚子时、D-63 LCT、D-61 双盘空交集',
     '1988-04-10 23:50，东八区（当年夏令时）', '简体', '严格', '辰/龙', '', '', '未开始', 0, '', '双盘并行，记临界盘'),
]
for c in cases:
    ws.append(list(c))
last = 2 + len(cases)
body(ws, 3, last, len(hdr), wrap_cols=(5, 6, 7, 16))
set_widths(ws, [9, 7, 9, 12, 34, 30, 30, 9, 16, 9, 9, 11, 9, 9, 10, 20])
ws.freeze_panes = 'B3'

# ================= 02 复算底稿 =================
ws = wb.create_sheet('02 复算底稿')
style_title(ws, '02 复算底稿：48 个检查点 × 10 例；只有 6 步要手算（标“手算”），其余按口径判断', 11)
hdr2 = ['案例号', '步骤', '阶段', '检查项（字段）', '依据', '核对方式', '人工/口径值', '程序值', '报告值', '一致？', '差异说明']
ws.append([])
ws.append(hdr2)
style_header(ws, 2, len(hdr2))

steps = [
    ('S01', '输入', '公历/农历换算结果、闰月标记', '7.1 FR-01', '口径判断'),
    ('S02', '输入', '标准化出生时刻（LCT）；时间粒度与 coverage_count', 'D-63／D-65', '口径判断'),
    ('S03', '输入', '出生地时区是否在开放范围；标准经线', 'D-64', '口径判断'),
    ('S04', '真太阳时', '夏令时扣除量（分钟，tzdata 自动）', '8.12.1 步2', '口径判断'),
    ('S05', '真太阳时', '经度修正（分钟）', '8.12.1 步4', '口径判断'),
    ('S06', '真太阳时', '均时差（分钟，NOAA，当地民用日期）', '8.12.1 步5', '口径判断'),
    ('S07', '真太阳时', '真太阳时结果；是否跨子时、是否标晚子时', 'D-58', '口径判断'),
    ('S08', '排盘', '年柱（立春为界）', '6.2 阶段2', '口径判断'),
    ('S09', '排盘', '月柱（交节精确时刻；临界是否双盘）', 'D-61', '口径判断'),
    ('S10', '排盘', '日柱（23:00 后是否换日）', 'D-58', '口径判断'),
    ('S11', '排盘', '时柱（未知时间记十二时辰交集）', '8.12、D-65', '口径判断'),
    ('S12', '排盘', '月支 month_branch、生肖 z（立春为界）', '8.12', '口径判断'),
    ('S13', '喜用', '三派结论：旺衰／格局／调候', '7.2', '口径判断'),
    ('S14', '喜用', 'Top1—Top3 与 role 原值（主用/辅用/条件用）', '8.2', '口径判断'),
    ('S15', '喜用', 'avoid 列表、confidence；平局是否已要求人工指定', 'D-59', '口径判断'),
    ('S16', '准入', 'admission_mode 与是否发生自动降级', '7.3、8.2', '口径判断'),
    ('S17', '准入', '准入五行集合', '7.3', '口径判断'),
    ('S18', '准入', '是否命中忌神硬禁（必须为否）', '8.9、D-07', '口径判断'),
    ('S19', '准入', 'relaxation_applied（单名应为 no_op）', 'D-60', '口径判断'),
    ('S20', '字池', '过滤后候选字数；避讳是否含同音否决；人工笔画字是否标 manual', 'D-66／D-67', '口径判断'),
    ('S21', '理论X', '参数元组 8 项', '8.5、D-48', '口径判断'),
    ('S22', '理论X', '理论 X 序列前 3', '8.5', '口径判断'),
    ('S23', '可实现X', '可实现 X 序列前 3', '8.5', '口径判断'),
    ('S24', '可实现X', '补位项 theoretical_only；是否只出现在诊断面板', 'D-69', '口径判断'),
    ('S25', '拆分', '推荐拆分前 3（单名只 1 个）', 'D-60', '口径判断'),
    ('S26', '拆分', 'S2 原始分', '8.6、8.3', '手算'),
    ('S27', '拆分', 'S3_split 与 S3_total 原始分', '8.7.3', '口径判断'),
    ('S28', '拆分', 'R = 0.75·norm(S2) + 0.25·norm(S3_split)', '8.6', '口径判断'),
    ('S29', '归一化', 'R_S2 参数元组与 ref id', '8.6、14.3', '口径判断'),
    ('S30', '归一化', 'norm(S2)（百分位，与扣分无关）', '8.6', '口径判断'),
    ('S31', '归一化', 'R_S3_split／R_S3_total 的 ref id 与归一值', '8.6', '口径判断'),
    ('S32', '生肖', '命中字根、penalty（≤8 双名／≤4 单名）', '8.8.3', '口径判断'),
    ('S33', '笔画分', 'S_笔画_百分位 = norm(S2)', 'D-53', '手算'),
    ('S34', '笔画分', 'S_笔画_最终 = max(0, 百分位 − penalty)', 'D-53', '手算'),
    ('S35', '笔画分', 'bihua_status 三档（单名是否用单名专用阈值）', 'D-68', '口径判断'),
    ('S36', '梅花', 'S_梅花（0.75/0.25；单名只总卦）', '8.7.3', '口径判断'),
    ('S37', '七维', 'S_八字（按模式分档）', '8.2', '口径判断'),
    ('S38', '七维', 'S_音律（逐条扣分可复算）', '8.8.4', '口径判断'),
    ('S39', '七维', 'S_字义', '8.8.4', '口径判断'),
    ('S40', '七维', 'S_字形（85 分 ÷0.85）', 'D-47', '口径判断'),
    ('S41', '七维', 'S_独特（单字均分 50% + 组合 50%）', '8.8.4', '口径判断'),
    ('S42', '总分', 'S_名字 加权总分', '8.8、D-11', '手算'),
    ('S43', '总分', '七项相加是否等于总分', '8.8.1', '手算'),
    ('S44', '三层分', '名字质量／命理适配／民俗数理', '8.8.5', '手算'),
    ('S45', '报告', '时间是否只并排 LCT 与真太阳时；中间量是否折叠', 'D-70', '口径判断'),
    ('S46', '报告', '分数是否一位小数；同分排序链是否可复现', 'D-71', '口径判断'),
    ('S47', '开关', '真太阳时开关状态与“未校正”标注', 'D-62', '口径判断'),
    ('S48', '版本', 'engine／rule／dictionary／tzdata 四版本字段', '6.3、D-56', '口径判断'),
]
r = 3
for c in cases:
    for st in steps:
        ws.cell(row=r, column=1, value=c[0])
        ws.cell(row=r, column=2, value=st[0])
        ws.cell(row=r, column=3, value=st[1])
        ws.cell(row=r, column=4, value=st[2])
        ws.cell(row=r, column=5, value=st[3])
        ws.cell(row=r, column=6, value=st[4])
        ws.cell(row=r, column=10, value='=IF(COUNTA(G{0}:I{0})<3,"待填",IF(AND(G{0}=H{0},H{0}=I{0}),"一致","差异"))'.format(r))
        r += 1
lastrow = r - 1
body(ws, 3, lastrow, len(hdr2), wrap_cols=(4, 5))
for rr in range(3, lastrow + 1):
    ws.cell(row=rr, column=10).font = Font(name=FONT, size=10, bold=True)
    if ws.cell(row=rr, column=6).value == '手算':
        ws.cell(row=rr, column=6).font = Font(name=FONT, size=10, bold=True, color='C00000')
set_widths(ws, [9, 7, 9, 46, 22, 11, 15, 15, 15, 8, 24])
ws.freeze_panes = 'G3'
ws.auto_filter.ref = 'A2:K{}'.format(lastrow)

# ================= 03 差异清单 =================
ws = wb.create_sheet('03 差异清单')
style_title(ws, '03 差异清单：一条差异一行；关闭后才能回填台账结论', 11)
hdr3 = ['差异编号', '案例号', '步骤', '检查项', '差异类型', '人工/口径值', '程序值', '报告值', '根因', '影响门槛（14.9）', '关闭状态']
ws.append([])
ws.append(hdr3)
style_header(ws, 2, len(hdr3))
for i in range(1, 21):
    ws.cell(row=2 + i, column=1, value='D-{:02d}'.format(i))
body(ws, 3, 22, len(hdr3), wrap_cols=(4, 9))
set_widths(ws, [9, 9, 7, 30, 14, 14, 14, 14, 38, 16, 10])
ws.freeze_panes = 'C3'

# ================= 04 判定汇总 =================
ws = wb.create_sheet('04 判定汇总')
style_title(ws, '04 判定汇总：10 例通过与 14.9 六条门槛的对应', 6)
ws.append([])
ws.append(['案例号', '覆盖标签', '已填检查点', '一致', '差异', '结论'])
style_header(ws, 2, 6)
r = 3
for c in cases:
    ws.cell(row=r, column=1, value=c[0])
    ws.cell(row=r, column=2, value=c[4])
    ws.cell(row=r, column=3, value="=COUNTIFS('02 复算底稿'!$A:$A,A{0},'02 复算底稿'!$J:$J,\"<>待填\")".format(r))
    ws.cell(row=r, column=4, value="=COUNTIFS('02 复算底稿'!$A:$A,A{0},'02 复算底稿'!$J:$J,\"一致\")".format(r))
    ws.cell(row=r, column=5, value="=COUNTIFS('02 复算底稿'!$A:$A,A{0},'02 复算底稿'!$J:$J,\"差异\")".format(r))
    ws.cell(row=r, column=6, value='=IF(C{0}<48,"未完成",IF(E{0}=0,"通过","有差异"))'.format(r))
    r += 1
body(ws, 3, r - 1, 6, wrap_cols=(2,))
set_widths(ws, [10, 44, 12, 9, 9, 11])
ws.freeze_panes = 'B3'

r += 1
ws.cell(row=r, column=1, value='14.9 门 2 六条门槛 · 本表能覆盖哪几条').font = Font(name=FONT, bold=True, size=11)
r += 1
for j, v in enumerate(['门槛', '由谁证明', '状态'], start=1):
    c = ws.cell(row=r, column=j, value=v)
    c.fill = SUB_FILL
    c.font = Font(name=FONT, bold=True, size=10)
gates = [
    ('第 1 条：600 例金标全过', '14.7 金标台账（真太阳时开启态，D-62）', '未完成'),
    ('第 2 条：关键公式独立手算', '本表 S26／S33／S34／S42—S44 手算列 + 纸面留档', '进行中'),
    ('第 3 条：端到端 10 例复算', '本表 48 步 × 10 例，差异全部关闭', '进行中'),
    ('第 4 条：双均分 ≥ 4.0', '14.2 专家评分（语言 3 人 + 命理 3 人）', '未完成'),
    ('第 5 条：ICC(2,3) ≥ 0.70', '14.2／14.5 统计', '未完成'),
    ('第 6 条：无未关闭 P0', '本表差异页 + 需求侧 P0 清单', '未完成'),
]
for g in gates:
    r += 1
    for j, v in enumerate(g, start=1):
        ws.cell(row=r, column=j, value=v)
body(ws, r - 6, r, 3, wrap_cols=(2, 3))
for rr in range(r - 6, r + 1):
    ws.row_dimensions[rr].height = 30

# ================= 05 口径确认单 =================
ws = wb.create_sheet('05 口径确认单')
style_title(ws, '05 口径确认单：14 项边界已定稿（PRD V2.8 §1.10），现场只需核对程序是否照此执行', 6)
ws.append([])
ws.append(['编号', '边界问题', '定稿口径（2026-12-19）', '决策号', '本表哪几步受影响', '程序是否照此实现'])
style_header(ws, 2, 6)
conf = [
    ('Q01', '晚子时（23:00—23:59）算哪天', '子初换日，日柱时柱同换，报告标“晚子时”', 'D-58', 'S07、S10、S11', ''),
    ('Q02', '缺时辰枚举众数平局', '列并列五行、confidence 0.2、必须人工指定，未定不出候选', 'D-59', 'S15', ''),
    ('Q03', '单名推荐数量', '只出 Top1', 'D-60', 'S19、S25', ''),
    ('Q04', '临界双盘喜用交集为空', '取更近一盘为主盘，另一盘标“临界对照盘”，confidence 降一档', 'D-61', 'S09、S14', ''),
    ('Q05', '真太阳时能否关', '可关，标“未校正”，不得与开启态同榜', 'D-62', 'S02—S07、S47', ''),
    ('Q06', '时间是否可能非钟表时间', '不设勾选，一律按 LCT，夏令时由 tzdata 扣', 'D-63', 'S02、S04', ''),
    ('Q07', '国外出生', '只开中国大陆与港澳台，其他提示不支持', 'D-64', 'S03', ''),
    ('Q08', '只知上午／下午／夜里', '六段枚举，记 coverage_count，≥4 时辰强制提示', 'D-65', 'S02、S11', ''),
    ('Q09', '避讳范围', '同字 + 同音（声母韵母均同）否决，可逐个豁免', 'D-66', 'S20', ''),
    ('Q10', '字库查不到笔画', '可手填并标“人工指定”，不入金标与复算', 'D-67', 'S20、S48', ''),
    ('Q11', '单名三档角标线', '按单名 23 组分布分位点单独标定，数值待盲测锁定', 'D-68', 'S35', ''),
    ('Q12', '补位名能否进推荐', '不能，只进诊断面板', 'D-69', 'S24', ''),
    ('Q13', '报告时间展示', '只并排 LCT 与真太阳时，中间量折叠', 'D-70', 'S45', ''),
    ('Q14', '分数精度', '内部 4 位、展示 1 位；同分按内部值→总笔画→拼音', 'D-71', 'S46', ''),
]
for c in conf:
    ws.append(list(c))
body(ws, 3, 2 + len(conf), 6, wrap_cols=(2, 3))
set_widths(ws, [7, 30, 56, 9, 20, 20])
ws.freeze_panes = 'B3'

wb.save(OUT)
print('saved', OUT, 'last', lastrow)
