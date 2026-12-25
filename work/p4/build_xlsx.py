import json
from collections import Counter
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

rows=json.load(open('work/p4/a4_1000.json'))
wb=Workbook()
thin=Side(style='thin',color='B8C7D9')
def style_header(ws,row,ncol):
    for c in range(1,ncol+1):
        cell=ws.cell(row,c)
        cell.fill=PatternFill('solid',fgColor='133C9A')
        cell.font=Font(name='微软雅黑',bold=True,color='FFFFFF',size=11)
        cell.alignment=Alignment(horizontal='center',vertical='center',wrap_text=True)
        cell.border=Border(bottom=thin)
def widths(ws,w):
    for i,x in enumerate(w,1): ws.column_dimensions[get_column_letter(i)].width=x
cnt=Counter(r['val'] for r in rows); gr=Counter(r['gr'] for r in rows)
youzhi=sum(1 for r in rows if r['val'] not in('无定向','缺据'))
ws=wb.active; ws.title='00 说明与读数'
lines=[
 ['第 4 批（2001—3000）字义路甲稿标注','',''],
 ['规范版本','V1.11（P25-b 完整训释句、P26 汉典主源、P27 藏象优先）','https://my.feishu.cn/docx/VujVdlNqwoPcYixBKgrcT5QHnXe'],
 ['字表来源','θ 表 V3.1 子表「04 字表底座3500」按频序第 2001—3000 位','https://my.feishu.cn/sheets/BHE1suO70h502ZtBDQtcECmBnpu'],
 ['书证主源','汉典 zdic（curl -sL 跟 301；按 id="swjz" 解析；卷/部/原文/反切四要素齐）','https://www.zdic.net/'],
 ['本页口径','甲稿为单标注者产出，未与乙稿比对、未仲裁，不计 Kappa',''],
 ['','',''],['一、读数','',''],
 ['条目总数','1000',''],
 ['A 级（《说文》本义直推，书证齐）',str(gr['A']),'全部附完整训释句（≥2 字且以「也」收尾、语义自足）'],
 ['B 级（无可用《说文》，通行字书本义可判）',str(gr['B']),'含 27 条跨字头错配，已降 B 并在 02 页列明'],
 ['C 级（仅常用义可推）','0','本批无'],
 ['D 级（弃权）',str(gr['D']),'全部为「无定向」，无「缺据」'],
 ['有值条目',str(youzhi),f"有值率 {youzhi/10:.1f}%"],
 ['','',''],['二、值分布','',''],
]+[[k,str(v),f"{v/10:.1f}%"] for k,v in cnt.most_common()]+[
 ['','',''],['三、本批执行要点','',''],
 ['1','《说文》取源沿用 P26。本次修正解析偏移：分隔符「部】」为 2 字，原脚本多跳 1 字导致训释首字被吞；1000 条重抓后无残缺句',''],
 ['2','简体无正篆者（驼、搁、铝、钠、氯…）按「未收录请参考」跨读或直接降 B，未拼凑书证',''],
 ['3','跨字头错配 27 条全部人工核出（途→涂、冈→网、陡→斗、榻→闒、於→烏、凳→橙、渣→溠、寝→寖、腑→府…），一律降 B，值改按通行字书本义',''],
 ['4','形躯按 P8、藏象按 P27：脾为「土藏」直书土；腑、膝、肘、肋、腮、腕、肢、颐、臀一律土',''],
 ['5','礼祭乐舞归火（P16）：禅、祠、享、藉、祐、禄、盟、揖、殷、笙、娑',''],
 ['6','动物按 P7 地支：马火（驶/驮/骇/笃/驳/驿）、牛土、羊土、犬土、鼠水、虎木（彪）、兔木、龙土（蛟/螭）、猴金（猿）、龟水',''],
 ['7','器物按 P15 材质：布帛丝麻→木、皮革毛→土、陶瓦→土、金石→金、竹木器→木；舟车弓弩（木体）→木，兵器（矢矛戈盾戣戎）→金',''],
 ['','',''],['四、owner 直裁（20261220，已落表）','',''],
 ['脂 2356','水→土','脂为凝脂，肉质属土；与膏、蜜统一'],
 ['膏 2928','水→土','同上'],
 ['蜜 2835','维持土','甘味属土，口径统一'],
 ['婴 2612','金→木（降 B）','《说文》本义颈饰，按主要通行义「婴儿」主生发属木；非本义直推故降 B'],
 ['碾 2602','无定向→土（升 B）','本义「轢也」为动作，按「碾子石制」判土；无本义书证故记 B'],
 ['渣 2890','维持土（B）','书证跨「溠」，owner 裁维持土、不降 D'],
 ['影响','有值 606／A 504／B 109／D 387','木 185 土 163 金 95 水 91 火 72 无定向 394'],
 ['','',''],['五、下一步','',''],
 ['1','交乙稿独立标注 → 合并比对 → Kappa（门禁 ≥0.80）',''],
 ['2','按 5% 抽检（约 50 条），分层覆盖 A／B／D 与 27 条跨字头',''],
 ['3','第 3 批遗留 6 条 B（潮 舵 戟 灞 剪 杆）与门槛复核 199 条仍未清',''],
]
for r in lines: ws.append(r)
ws['A1'].font=Font(name='微软雅黑',bold=True,size=14,color='133C9A')
for row in ws.iter_rows(min_row=1,max_row=ws.max_row,max_col=3):
    for cell in row:
        cell.alignment=Alignment(vertical='center',wrap_text=True)
        if cell.row>1: cell.font=Font(name='微软雅黑',size=10)
widths(ws,[38,26,88])

ws=wb.create_sheet('01 甲标注1000')
ws.append(['位次','字','拼音','义项','甲值','甲级','依据（《说文》卷·部／原文／条文）'])
style_header(ws,1,7)
for r in rows: ws.append([r['pos'],r['ch'],r['py'],r['yi'],r['val'],r['gr'],r['cite']])
widths(ws,[7,7,10,26,9,7,72]); ws.freeze_panes='A2'
for row in ws.iter_rows(min_row=2,max_row=ws.max_row,max_col=7):
    for cell in row:
        cell.font=Font(name='微软雅黑',size=10)
        cell.alignment=Alignment(vertical='center',wrap_text=cell.column in(4,7),
            horizontal='center' if cell.column in(1,2,5,6) else 'left')

ws=wb.create_sheet('02 跨字头与存疑')
ws.append(['位次','字','拼音','原文所据','甲值','甲级','处置说明'])
style_header(ws,1,7)
for r in [x for x in rows if '跨字头' in x['cite']]:
    src=r['cite'].split('「')[1].split('」')[0] if '「' in r['cite'] else '-'
    ws.append([r['pos'],r['ch'],r['py'],src,r['val'],r['gr'],r['cite']])
widths(ws,[7,7,10,16,9,7,80]); ws.freeze_panes='A2'
for row in ws.iter_rows(min_row=2,max_row=ws.max_row,max_col=7):
    for cell in row:
        cell.font=Font(name='微软雅黑',size=10)
        cell.alignment=Alignment(vertical='center',wrap_text=True,
            horizontal='center' if cell.column in(1,2,5,6) else 'left')

ws=wb.create_sheet('03 判据分布')
ws.append(['判据／部类','条数','说明'])
style_header(ws,1,3)
def cat(r):
    for k in ['P7','P10','P15','P16','P18','P19','P21','P22','P27']:
        if k in r['cite']: return k
    if '形躯P8' in r['cite']: return 'P8'
    return '部首本义／通行字书'
cc=Counter(cat(r) for r in rows)
for k,v in cc.most_common(): ws.append([k,v,''])
ws.append(['合计',sum(cc.values()),''])
widths(ws,[28,10,60])
for row in ws.iter_rows(min_row=2,max_row=ws.max_row,max_col=3):
    for cell in row:
        cell.font=Font(name='微软雅黑',size=10); cell.alignment=Alignment(vertical='center')
out='字五行_第4批甲稿_2001-3000_V2.xlsx'
wb.save(out); print('saved',out)
