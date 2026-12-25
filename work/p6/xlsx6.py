# -*- coding: utf-8 -*-
"""由 V1.2 csv 出 xlsx（00 说明 / 01 主表 / 02 统计 / 03 批6明细）。"""
import csv, collections, json
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

rows = list(csv.DictReader(open('字义路成品表_V1.2_3590字.csv', encoding='utf-8-sig')))
b6 = json.load(open('work/p6/batch6.json'))
NY = ('无定向', '缺据')
wb = Workbook(); thin = Side(style='thin', color='B8C7D9')

def hdr(ws, n):
    for i in range(1, n + 1):
        c = ws.cell(1, i); c.fill = PatternFill('solid', fgColor='133C9A')
        c.font = Font(name='微软雅黑', bold=True, color='FFFFFF', size=11)
        c.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)

def wid(ws, w):
    for i, x in enumerate(w, 1):
        ws.column_dimensions[get_column_letter(i)].width = x

def body(ws, wrap, center):
    for row in ws.iter_rows(min_row=2, max_row=ws.max_row, max_col=ws.max_column):
        for c in row:
            c.font = Font(name='微软雅黑', size=10)
            c.alignment = Alignment(vertical='center', wrap_text=c.column in wrap,
                                    horizontal='center' if c.column in center else 'left')

ap = [r for r in rows if r['status'] == 'approved']
c_all = collections.Counter(r['五行值'] for r in ap)
c_gr = collections.Counter(r['置信档'] for r in ap)
st = collections.Counter(r['status'] for r in rows)
old = [r for r in rows if r['来源批次'].startswith('批6') is False]
c_old = collections.Counter(r['五行值'] for r in old if r['status'] == 'approved')
yval = sum(v for k, v in c_all.items() if k not in NY)

ws = wb.active; ws.title = '00 说明与改动'
L = [
 ['字义路成品表 V1.2（3590 字：底座 3500 ＋ 批6 补标 82）', '', ''],
 ['规范', 'V2.0（P28 玉石／P29 食品三分／P30）＋ P18 窄口径 ＋ P31 待批隔离', 'https://my.feishu.cn/docx/Eoh5d4slvoIxvixXswAcdA4Jnrg'],
 ['本版性质', '在 V1.1（3500 字）上追加“批6 常用名字补标 82 字”，主表结构与位次规则不变：原 1—3500 不动，新字续排 3501—3590', ''],
 ['', '', ''],
 ['一、为什么补标', '', ''],
 ['问题', 'V1.1 底座缺大量常用名字（婉 婷 馨 妍 瑾 霖 昊 琪 芷 蕙 婕 娅 妤 等查无此字），宜名字表停在 1,119 可用', ''],
 ['做法', '从通用规范汉字表常用名用字中挑 82 字，按 P1—P31 逐字取《说文》/康熙书证后落桶，续排进底座', ''],
 ['书证口径', 'A 级 43 条：《说文》卷·部＋训释原文（跨字头如「藄／藼」按 B）；B 级 18 条：康熙引《玉篇》《廣韻》《集韻》《說文》；C 级 3 条：仅常用义可推', ''],
 ['', '', ''],
 ['二、本批读数（82 字）', '', ''],
 ['五行桶', '木 18｜火 18｜土 2｜金 21｜水 5｜无定向 18', '金桶补强最明显（原 301）'],
 ['置信档', 'A 43｜B 18｜C 3｜D 18', 'D＝无定向，符合 V1.1 起「无定向 ⇔ D」硬不变量'],
 ['', '', ''],
 ['三、合并后全表读数（approved %d 条）' % len(ap), '', ''],
 ['木', c_all['木'], ''],
 ['火', c_all['火'], ''],
 ['土', c_all['土'], ''],
 ['金', c_all['金'], ''],
 ['水', c_all['水'], ''],
 ['无定向', c_all['无定向'], ''],
 ['有值合计', yval, '占比 %.1f%%' % (100.0 * yval / len(ap))],
 ['置信档', 'A %d｜B %d｜C %d｜D %d' % (c_gr['A'], c_gr['B'], c_gr['C'], c_gr['D']), ''],
 ['status', 'approved %d｜pending %d（P31：砷 硼 溴 肽）' % (st['approved'], st['pending']), '引擎只读 approved'],
 ['', '', ''],
 ['四、纪律说明', '', ''],
 ['位次', '3500 条原位不动，批6 续排 3501—3590；全表无重字、无缺位', ''],
 ['不改旧判', '本批只追加，不回改 V1.1 已有 3500 条任何取值', ''],
 ['弃权处理', '女部情态（婉 婷 妍 婕 娅 妤 姗 婧 媛 婵 妩）、心部德性（恬 恺 悌 恂 忱 懋）、弓部引申（弘）共 18 字判无定向，不硬凑五行', ''],
]
for r in L:
    ws.append(r)
wid(ws, [30, 92, 60])
body(ws, wrap=(2, 3), center=(1,))
for i in range(1, ws.max_row + 1):
    ws.cell(i, 1).font = Font(name='微软雅黑', size=11, bold=(i == 1))
ws.cell(1, 2).font = Font(name='微软雅黑', size=11, bold=True)

ws = wb.create_sheet('01 主表3590')
ws.append(['位次', '字', '拼音', '五行值', '置信档', '依据', '备值', '口径标记', '来源批次', 'status'])
for r in rows:
    ws.append([int(r['位次']), r['字'], r['拼音'], r['五行值'], r['置信档'], r['依据'], r['备值'], r['口径标记'], r['来源批次'], r['status']])
hdr(ws, 10); wid(ws, [7, 7, 11, 9, 8, 96, 8, 16, 30, 10])
body(ws, wrap=(6,), center=(1, 2, 3, 4, 5, 7, 10))
ws.freeze_panes = 'A2'; ws.auto_filter.ref = 'A1:J%d' % ws.max_row

ws = wb.create_sheet('02 统计')
ws.append(['维度', '取值', '条数', '说明'])
for k in ['木', '火', '土', '金', '水', '无定向']:
    ws.append(['五行值(approved)', k, c_all[k], ''])
ws.append(['五行值(approved)', '有值合计', yval, ''])
for k in ['A', 'B', 'C', 'D']:
    ws.append(['置信档(approved)', k, c_gr[k], ''])
ws.append(['status', 'approved', st['approved'], ''])
ws.append(['status', 'pending', st['pending'], 'P31 待批，引擎不读'])
ws.append(['合计', '全表', len(rows), '底座 3500 ＋ 批6 82'])
ws.append(['', '', '', ''])
ws.append(['批6 五行分桶', '木', 18, ''])
for k, v in [('火', 18), ('土', 2), ('金', 21), ('水', 5), ('无定向', 18)]:
    ws.append(['批6 五行分桶', k, v, ''])
hdr(ws, 4); wid(ws, [24, 18, 10, 40]); body(ws, wrap=(4,), center=(2, 3))

ws = wb.create_sheet('03 批6 补标明细')
ws.append(['序号', '位次', '字', '拼音', '五行值', '置信档', '依据'])
for i, r in enumerate(b6, 1):
    ws.append([i, 3500 + i, r['ch'], r['py'], r['val'], r['gr'], r['cite']])
hdr(ws, 7); wid(ws, [6, 7, 7, 11, 9, 8, 104]); body(ws, wrap=(7,), center=(1, 2, 3, 4, 5, 6))
ws.freeze_panes = 'A2'

out = '字义路成品表_V1.2_3590字.xlsx'
wb.save(out)
print('saved', out, 'rows', ws.max_row - 1, 'approved', len(ap), 'values', yval)
print(dict(c_all), dict(c_gr))
