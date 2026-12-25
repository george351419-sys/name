import json,collections
from openpyxl import Workbook
from openpyxl.styles import Font,PatternFill,Alignment,Border,Side
from openpyxl.utils import get_column_letter
rows=json.load(open('work/p4/a5_500.json'))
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
            cell.alignment=Alignment(vertical='center',wrap_text=cell.column in wrap,
                horizontal='center' if cell.column in center else 'left')
gr=collections.Counter(r['gr'] for r in rows); cnt=collections.Counter(r['val'] for r in rows)
yz=sum(1 for r in rows if r['val'] not in('无定向','缺据'))
ws=wb.active; ws.title='00 说明与读数'
L=[['第 5 批（3001—3500）字义路甲稿标注','',''],
['规范版本','V2.0（P28 玉石界定／P29 食品三分／P30 三字补裁）','https://my.feishu.cn/docx/Eoh5d4slvoIxvixXswAcdA4Jnrg'],
['字表来源','θ 表 V3.1 子表「04 字表底座3500」第 3001—3500 位（底座最后一批）','https://my.feishu.cn/sheets/BHE1suO70h502ZtBDQtcECmBnpu'],
['书证主源','汉典 zdic（-L 跟 301，id="swjz" 解析，卷/部/原文/反切四要素齐）','https://www.zdic.net/'],
['口径','单标注者产出，未与乙稿比对、未仲裁，不计 Kappa',''],
['','',''],['一、读数','',''],
['条目总数','500',''],
['A 级（《说文》本义直推，书证四要素齐）',str(gr['A']),'本批部首类属与原文一致率高，A 占比高于前批'],
['B 级（无可用《说文》，通行字书本义可判）',str(gr['B']),'含 3 条跨字头（柑→甘、扼→鬲、嗦→琐）'],
['D 级（弃权，全为无定向）',str(gr['D']),'结构见下'],
['有值条目',str(yz),f"有值率 {yz/5:.1f}%"],
['','',''],['二、值分布','','']]+[[k,str(v),f"{v/5:.1f}%"] for k,v in cnt.most_common()]+[
['','',''],['三、无定向 142 条的结构（这批的主要损耗）','',''],
['动作／性状／象声',"80",'P3① 按对象定，无对象者弃权；此类多为低频动作字'],
['情志心理',"17",'恃 恳 愧 欣 怜 恍 惶 恁 耻 悦 惰 媚 愉 敦 忆 悍 嫉——**五志未立项，全批一律无定向**，等 owner 裁'],
['化学／译音／姓氏',"9",'胺 氦 醛 酚 烃 泵 噶 佟 妫'],
['其他',"36",'方位、次第、身份、器物泛称（P15②）等'],
['','',''],['四、本批判据执行要点','',''],
['1','部首→类属直接用，例外逐条改：漠（北方流沙）水→土、秤（衡器木铜皆可）→无定向、宵／暇／晌（时段）→无定向、炬→火、萍（水草本体）→木'],
['2','色名按 P30② 一律归火：绌、绯、缇、缙（皆「帛赤色」类），不按丝帛材质归木',''],
['3','声／号按 P18 归金：啸、嘤、吠、啼、嚎，不归火（区别于 P16 礼乐）',''],
['4','肉制按 P29② 归土：炙、肽；体液按 P12 归水：胚、泣、瘀、脓',''],
['5','姓名用字（佟、妫、郝、邬、邱、郃）按地／姓无物类者记无定向，不为取名便利硬给值',''],
['','',''],['五、下一步（给开发的时间表）','',''],
['1','3500 底座到此全部标完：4 批甲稿 3500 条 + 1 批待乙稿',''],
['2','建议：第 5 批乙稿与开发并行，不再串行等待；开发先用「甲稿＋裁决表」出字义路成品表',''],
['3','乙稿只补 5% 抽检与 Kappa，不阻塞接口联调',''],
]
for r in L: ws.append(r)
ws['A1'].font=Font(name='微软雅黑',bold=True,size=14,color='133C9A')
for row in ws.iter_rows(min_row=1,max_row=ws.max_row,max_col=3):
    for c in row:
        c.alignment=Alignment(vertical='center',wrap_text=True)
        if c.row>1: c.font=Font(name='微软雅黑',size=10)
wid(ws,[34,22,84])
ws=wb.create_sheet('01 甲标注500')
ws.append(['位次','字','拼音','义项','甲值','甲级','依据（《说文》卷·部／原文／条文）'])
hdr(ws,1,7)
for r in rows: ws.append([r['pos'],r['ch'],r['py'],r['yi'],r['val'],r['gr'],r['cite']])
wid(ws,[7,7,10,24,9,7,74]); ws.freeze_panes='A2'
body(ws,7,(4,7),(1,2,5,6))
ws=wb.create_sheet('02 无定向142条')
ws.append(['位次','字','义项','依据／原因'])
hdr(ws,1,4)
for r in rows:
    if r['val']=='无定向': ws.append([r['pos'],r['ch'],r['yi'],r['cite']])
wid(ws,[7,7,20,80]); ws.freeze_panes='A2'
body(ws,4,(3,4),(1,2))
ws=wb.create_sheet('03 判据分布')
ws.append(['判据','条数','说明'])
hdr(ws,1,3)
cc=collections.Counter()
for r in rows:
    c=r['cite']
    k=next((k for k in ['P30②','P29①','P29②','P28','P21','P18','P16','P13','P12','P10','P8','P15②','P15③','P3①','P3②','P3④'] if k in c),'部首类属')
    cc[k]+=1
for k,v in cc.most_common(): ws.append([k,v,''])
ws.append(['合计',sum(cc.values()),''])
wid(ws,[16,10,60])
body(ws,3,(),(2,))
out='字五行_第5批甲稿_3001-3500_V1.xlsx'
wb.save(out); print('saved',out,gr,cnt)
