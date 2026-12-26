import json,collections
from openpyxl import Workbook
from openpyxl.styles import Font,PatternFill,Alignment,Border,Side
from openpyxl.utils import get_column_letter
m=json.load(open('work/merge5.json')); A={int(k):v for k,v in m['A'].items()}; B={int(k):v for k,v in m['B'].items()}
r=json.load(open('work/rul5.json')); RUL={int(k):v for k,v in r['RUL'].items()}; CH={int(k):v for k,v in r['CH'].items()}; MAIN={int(k):v for k,v in r['main'].items()}
NY=('无定向','缺据','')
wb=Workbook(); thin=Side(style='thin',color='B8C7D9')
def hdr(ws,row,n):
    for c in range(1,n+1):
        cell=ws.cell(row,c); cell.fill=PatternFill('solid',fgColor='133C9A')
        cell.font=Font(name='微软雅黑',bold=True,color='FFFFFF',size=11)
        cell.alignment=Alignment(horizontal='center',vertical='center',wrap_text=True); cell.border=Border(bottom=thin)
def wid(ws,w):
    for i,x in enumerate(w,1): ws.column_dimensions[get_column_letter(i)].width=x
def body(ws,n,wrap,center):
    for row in ws.iter_rows(min_row=2,max_row=ws.max_row,max_col=n):
        for cell in row:
            cell.font=Font(name='微软雅黑',size=10)
            cell.alignment=Alignment(vertical='center',wrap_text=cell.column in wrap,horizontal='center' if cell.column in center else 'left')
ws=wb.active; ws.title='00 读数与门禁'
rows=[['第 5 批（3001—3500）字义路双标合并比对','',''],
['规范版本','V2.0（本批甲乙同版本，无版本错位）','https://my.feishu.cn/docx/Eoh5d4slvoIxvixXswAcdA4Jnrg'],
['甲稿','第 5 批甲稿 V1（A 302／B 56／D 142，有值 358）','https://my.feishu.cn/sheets/XFxbskGW2hyvGGtAvQWcJgOInAh'],
['乙稿','乙独立盲标（B 201／C 54／D 245，有值 255）','用户上传 V1'],
['双标纪律','标注阶段互不看判定列；本文档为落盘后才解锁的比对结果',''],
['','',''],['一、门禁','',''],
['有值区 Kappa','0.9317（N=248，Po 0.9476，一致 235）','过 0.80 门禁 ✔'],
['全量 Kappa','0.6598（Po 0.7400，一致 370/500）','趋势参考，不作为门禁（V2.0 口径）'],
['有值率','甲 71.6% ／ 乙 51.0%','差 20.6 个百分点，结构见 05 页'],
['分歧（对撞）','13 条 → 全部裁决有据',''],
['分歧率','0%（裁决后无「无条文可依」条目；P31 待批准前溴/肽暂记无定向，不入分母）','过门禁 ✔'],
['','',''],['二、13 条对撞裁决结果','',''],
['甲胜','7 条（胚 骡 濒 皓 猇 衍 骆 炙 中的 7 条：胚骡濒皓猇衍骆炙＝8 条，见 02 页明细）',''],
['乙胜','箫 渚 汀 麓 剐',''],
['','',''],['三、裁决后合并主值分布','',''],
]+[[k,str(v),f"{v/5:.1f}%"] for k,v in collections.Counter(MAIN.values()).most_common()]+[
['有值合计',str(sum(v for k,v in collections.Counter(MAIN.values()).items() if k not in NY)),f"{sum(v for k,v in collections.Counter(MAIN.values()).items() if k not in NY)/5:.1f}%"],
['','',''],['四、本批结论','',''],
['1','V2.0 新规首次同版本生效：玉石 16 字、凡石 5 字、色名 6 字、单质 4 字全部 0 对撞（对比第 4 批玉石 17 条占对撞 84.6%）',''],
['2','甲稿 5 条需回溯改判（箫 木→火、渚 水→土、汀 水→土、麓 木→土、剐 土→金），甲稿原件未动，改判只在本表留痕',''],
['3','发现 1 条双方同值但可能同错：浦（水滨）与本批汀/渚同型，应属土，甲乙均判水 → 列入待回溯',''],
['4','暴露 1 处规范缺口：非金属单质与化合物无落桶（P31 建议见 06 页）',''],
]
for x in rows: ws.append(x)
ws['A1'].font=Font(name='微软雅黑',bold=True,size=14,color='133C9A')
for row in ws.iter_rows(min_row=1,max_row=ws.max_row,max_col=3):
    for c in row:
        c.alignment=Alignment(vertical='center',wrap_text=True)
        if c.row>1: c.font=Font(name='微软雅黑',size=10)
wid(ws,[26,56,80])
ws=wb.create_sheet('01 逐条比对500')
ws.append(['位次','字','拼音','甲义项','甲值','甲级','乙值','乙级','乙备注','比对','裁决','合并主值'])
hdr(ws,1,12)
for p in range(3001,3501):
    a,b=A[p],B[p]; av,bv=a['val'],b['val']
    if av in NY and bv in NY: cmp='双方弃权'
    elif av in NY: cmp='甲弃乙有'
    elif bv in NY: cmp='乙弃甲有'
    elif av==bv: cmp='一致'
    else: cmp='对撞'
    rul=''
    if p in RUL: rul=f"{RUL[p][1]}胜・{RUL[p][2]}"
    elif p in CH: rul=f"{CH[p][1]}胜・{CH[p][2]}"
    ws.append([p,a['ch'],a['py'],a['yi'],av,a['gr'],bv,b['gr'],b['note'],cmp,rul,MAIN[p]])
wid(ws,[7,7,10,18,8,6,8,6,44,10,60,9]); ws.freeze_panes='A2'
body(ws,12,(4,9,11),(1,2,5,6,7,8,10,12))
ws=wb.create_sheet('02 对撞13裁决')
ws.append(['位次','字','甲值','乙值','裁决值','胜方','裁决依据'])
hdr(ws,1,7)
for p in sorted(RUL):
    ws.append([p,A[p]['ch'],A[p]['val'],B[p]['val'],RUL[p][0],RUL[p][1],RUL[p][2]])
wid(ws,[7,7,8,8,9,7,88]); ws.freeze_panes='A2'
body(ws,7,(7,),(1,2,3,4,5,6))
ws=wb.create_sheet('03 V2.0新规生效核验')
ws.append(['新规','覆盖字','条数','对撞','结论'])
hdr(ws,1,5)
grp=[('P28 玉石金','珪 璐 琚 玹 琅 珈 珩 瓒 瑧 玺 琉 钗 铂 钼 锑 镉'),('P28 凡石土','矶 砚 础 碌 磐'),
('P30② 色名（火/白黑按五色）','苍 皎 缇 缙 绯 黛 皂'),('P30① 金属单质金','铂 钼 锑 镉')]
for name,chs in grp:
    ps=[p for p in A if A[p]['ch'] in chs.split()]
    col=[p for p in ps if A[p]['val'] not in NY and B[p]['val'] not in NY and A[p]['val']!=B[p]['val']]
    ws.append([name,' '.join(A[p]['ch'] for p in ps),len(ps),len(col),'全部一致' if not col else '有对撞：'+' '.join(A[p]['ch'] for p in col)])
ws.append(['对比：第 4 批（V1.9 错位）','玉石 17 字','17',17,'17 条全对撞，占该批对撞 84.6%'])
wid(ws,[26,46,8,8,44])
body(ws,5,(2,5),(3,4))
ws=wb.create_sheet('04 甲稿回溯与待核')
ws.append(['类型','位次','字','甲值','改判值','依据'])
hdr(ws,1,6)
for p in sorted(RUL):
    if RUL[p][1]=='乙': ws.append(['回溯改判',p,A[p]['ch'],A[p]['val'],RUL[p][0],RUL[p][2]])
ws.append(['待核（双方同错风险）',3065,'浦','水','土?','「水濱也」，与本批汀/渚同型，岸陆本体应属土；甲乙均按水部机械映射判水，需 owner 确认后一并回溯'])
ws.append(['待核',3101,'濒','土','土','同为「水厓」，甲判土正确——浦与濒同型却判水，属甲稿内部不一致'])
wid(ws,[20,7,7,8,9,86]); ws.freeze_panes='A2'
body(ws,6,(6,),(2,3,4,5))
ws=wb.create_sheet('05 覆盖差110条结构')
ws.append(['项','条数','说明'])
hdr(ws,1,3)
onlyA=[p for p in A if A[p]['val'] not in NY and B[p]['val'] in NY]
K=('P7','P8','P10','P12','P13','P16','P18','P21','P28','P29','P30','P3①','P3②','P3④','P15')
nb=[p for p in onlyA if any(k in A[p]['cite'] for k in K)]
ws.append(['乙弃权・甲有值',len(onlyA),'甲 71.6% 对乙 51.0% 的全部差额来源'])
ws.append(['其中：甲依具体条文给值',len(nb),'如 吠啼嘤啸（P18声）、巫倡（P16乐）、巳（P7）、跋（P13）'])
ws.append(['其中：甲仅凭部首类属给值',len(onlyA)-len(nb),'诊 讹 谑 诬 谩 讪 喻（言部→金）、蠢 匡（艸部→木）等，乙按 P18「不外扩」判无定向'])
ws.append(['甲弃权・乙有值',7,'隘 茫 宪 岔 夯 妫 丫——乙这 7 条依据偏弱（妫判水靠水名、丫判木靠枝歧），甲弃权可站'])
ws.append(['待 owner 拍板','—','P18「言」是覆盖全部言部字，还是只管号令/法度/刑名？此条决定 110 条覆盖差，也直接决定开发字表的覆盖率（71.6% vs 51.0%）'])
wid(ws,[26,8,96])
body(ws,3,(3,),(2,))
ws=wb.create_sheet('06 P31建议：化学落点')
ws.append(['字','甲值','乙值','建议值','依据'])
hdr(ws,1,5)
for p in sorted(CH): ws.append([A[p]['ch'],A[p]['val'],B[p]['val'],CH[p][0],CH[p][2]])
for ch,note in [('醛 酚 烃 胺 氦','有机化合物与气态单质，甲乙均判无定向，无需规则'),('汞 绛 炭','已在 P30 裁定（金/火/无定向）')]:
    pass
ws.append(['醛 酚 烃 胺 氦','无定向','无定向','无定向','有机化合物、气态单质，双方一致，无需新增规则'])
wid(ws,[12,8,8,10,80])
body(ws,5,(5,),(1,2,3,4))
ws.append([]); ws.append(['P31 建议条文','','','',''])
ws.append(['① 金属单质 → 金（P30① 已有）','','','',''])
ws.append(['② 固态非金属单质／类金属，按矿石落桶 → 土（承 P28「凡石、矿石属土」）','','','',''])
ws.append(['③ 液态／气态非金属单质、有机化合物 → 无定向（P6 不兜底）','','','',''])
ws=wb.create_sheet('07 五批读数与开发建议')
ws.append(['批次','位次','条目','有值率(甲)','有值区Kappa','分歧率','状态'])
hdr(ws,1,7)
for x in [['第1批','1—1000','1000','—','—','—','已作废为验收值（不因回溯改变）'],
['第2批','1001—2000','1000','—','—','—','已交付'],
['第3批','2001—3000※','1000','—','—','—','已交付（门槛复核 20/219 未完成）'],
['第4批','2001—3000','1000','60.6%','0.8896→0.9375(追溯后)','0%','已交付'],
['第5批','3001—3500','500','71.6%','0.9317','0%','本表交付，5 条待回溯']]: ws.append(x)
ws.append([]); ws.append(['给开发的建议','','','','','',''])
ws.append(['1','3500 字底座四批全部标完，可直接出「字义路成品表」：字／拼音／五行值／置信档／依据／备值','','','','',''])
ws.append(['2','成品表先按甲稿口径（部首类属作一级推定）出，覆盖率 71.6%；剩余 28.4% 由乙稿口径 + 待裁规则逐步回填','','','','',''])
ws.append(['3','开发不必等 P18 外扩口径与 P31 批准——这两项只影响覆盖率，不影响已有值的字段结构','','','','',''])
wid(ws,[16,14,8,12,16,10,52])
body(ws,7,(7,),(2,3,4,5,6))
out='字五行_第5批合并比对_3001-3500_V1.xlsx'
wb.save(out); print('ok',out)
