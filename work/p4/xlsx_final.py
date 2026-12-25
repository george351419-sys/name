import json,collections,csv
from openpyxl import Workbook
from openpyxl.styles import Font,PatternFill,Alignment,Border,Side
from openpyxl.utils import get_column_letter
rec={int(k):v for k,v in json.load(open('work/final_raw.json')).items()}
flip=set(json.load(open('work/p4/flip5.json')))
EXC_KEEP={2319,3199,2535,3324,1910,2001}; EXC_OTHER={201,527,132,256,998,759}
NY=('无定向','缺据')
c=collections.Counter(r['val'] for r in rec.values()); yz=sum(v for k,v in c.items() if k not in NY)
# 口径标记
for p,r in rec.items():
    tag=[]
    if r['src']=='批4+裁决': tag.append('第4批回溯裁决')
    if p in (2113,2715,2987): tag.append('P30定稿')
    if p==3065: tag.append('浦·回溯')
    if p in (3434,3348,3147,3238): tag.append('P31待批')
    if p in flip:
        tag.append('窄口径·保金' if p in EXC_KEEP else '窄口径·改判')
    r['flag']='／'.join(tag)
# CSV（工程用）
with open('字义路成品表_3500.csv','w',newline='',encoding='utf-8-sig') as f:
    w=csv.writer(f); w.writerow(['位次','字','拼音','五行值','置信档','依据','备值','口径标记','来源批次'])
    for p in range(1,3501):
        r=rec[p]; w.writerow([p,r['ch'],r['py'],r['val'],r['gr'],r['cite'],'',r['flag'],r['src']])
wb=Workbook(); thin=Side(style='thin',color='B8C7D9')
def hdr(ws,n):
    for i in range(1,n+1):
        cell=ws.cell(1,i); cell.fill=PatternFill('solid',fgColor='133C9A')
        cell.font=Font(name='微软雅黑',bold=True,color='FFFFFF',size=11)
        cell.alignment=Alignment(horizontal='center',vertical='center',wrap_text=True); cell.border=Border(bottom=thin)
def wid(ws,w):
    for i,x in enumerate(w,1): ws.column_dimensions[get_column_letter(i)].width=x
def body(ws,n,wrap,center):
    for row in ws.iter_rows(min_row=2,max_row=ws.max_row,max_col=n):
        for cell in row:
            cell.font=Font(name='微软雅黑',size=10)
            cell.alignment=Alignment(vertical='center',wrap_text=cell.column in wrap,horizontal='center' if cell.column in center else 'left')
ws=wb.active; ws.title='00 说明与读数'
L=[['字义路成品表 3500 字（可交付开发）','',''],
['规范版本','V2.0 ＋ 本轮两条口径决策（言部窄口径、P31 化学待批）','https://my.feishu.cn/docx/Eoh5d4slvoIxvixXswAcdA4Jnrg'],
['数据来源','第 1—2 批（1—1000）＋第 3 批（1001—2000）＋第 4 批（2001—3000，含 39 条裁决＋P30）＋第 5 批（3001—3500，含 13 条裁决）',''],
['引擎用途','新生儿起名系统·字义路：字 → 五行值。字段与校验见「05 接口与字段约定」',''],
['','',''],['一、总读数','',''],
['条目','3500',''],
['有值',f"{yz}",f"覆盖率 {yz/35:.1f}%"],
['无定向',f"{c['无定向']}",f"{(c['无定向'])/35:.1f}%"],
]+[[k,str(v),f"{v/35:.1f}%"] for k,v in c.most_common() if k not in NY]+[
['','',''],['二、本轮两条口径决策（由 owner 拍板/待批）','',''],
['1 言部窄口径（已拍板）','P18 只覆盖号令、法度、刑名（含诉讼、契券、度量、政令、职司）；纯言语、谈论、问答、诵读、文辞、声音一律不取金','影响 93 条：81 条改无定向、6 条保金、6 条改判为其他值（口/嘴→土、较→木、声→无定向、歌/唱→火）'],
['2 P31 化学落点（待批）','金属单质→金；固态非金属／类金属按矿石→土；液态气态单质与有机化合物→无定向','本表已按建议落值：砷 硼→土、溴 肽→无定向，标记「P31待批」，批准后无需改动'],
['','',''],['三、本表执行过的全部回溯（甲稿原件一律未动）','',''],
['第 4 批 39 条对撞裁决','含 17 条玉石→金、谷制→木、乳酿→水、肉类→土，及 P30 定稿 汞→金／绛→火／炭→无定向','明细见 03 页'],
['第 5 批 13 条对撞裁决','箫→火、渚／汀→土、麓→土、剐→金；胚/骡/濒/皓/猇/衍/骆/炙 维持甲值','明细见 03 页'],
['浦（3065）','甲乙两稿同判水，与本批汀/渚同型，按「水中之陆本体属土」翻土','双方同值但同错，单列'],
['','',''],['四、已知限制','',''],
['1','置信档 A 级未逐条回填《说文》原文（第 1—3 批部分为 B 级推定）；开发侧只按「档」而非「原文」使用',''],
['2','备值列全表为空：P20 备值机制尚未在标注中落地，本表不虚构',''],
['3','同一字的多义未拆行：一行为一字一主值，多义只取「本义优先、常用义兜底」，字段设计留了「依据」可溯',''],
['4','覆盖率 53.3%，剩余 46.7% 为无定向——这是窄口径＋不兜底的直接结果，不是数据缺失；后续补规则可逐条回填',''],
]
for x in L: ws.append(x)
ws['A1'].font=Font(name='微软雅黑',bold=True,size=14,color='133C9A')
for row in ws.iter_rows(min_row=1,max_row=ws.max_row,max_col=3):
    for cell in row:
        cell.alignment=Alignment(vertical='center',wrap_text=True)
        if cell.row>1: cell.font=Font(name='微软雅黑',size=10)
wid(ws,[30,68,62])
ws=wb.create_sheet('01 成品表3500')
ws.append(['位次','字','拼音','五行值','置信档','依据','备值','口径标记','来源批次'])
hdr(ws,9)
for p in range(1,3501):
    r=rec[p]; ws.append([p,r['ch'],r['py'],r['val'],r['gr'],r['cite'],'',r['flag'],r['src']])
wid(ws,[7,7,11,9,7,62,7,20,12]); ws.freeze_panes='A2'
body(ws,9,(6,),(1,2,3,4,5,7,9))
ws=wb.create_sheet('02 窄口径改判93条')
ws.append(['位次','字','义项','原值','新值','依据／处置'])
hdr(ws,6)
for p in sorted(flip):
    r=rec[p]
    orig='金'
    ws.append([p,r['ch'],r['yi'],orig,r['val'],r['cite']])
wid(ws,[7,7,20,8,8,86]); ws.freeze_panes='A2'
body(ws,6,(3,6),(1,2,4,5))
ws=wb.create_sheet('03 回溯与特殊项')
ws.append(['类别','位次','字','原值','成品值','依据'])
hdr(ws,6)
R4={2011:'金',2035:'金',2072:'水',2123:'木',2138:'水',2170:'金',2181:'水',2191:'金',2194:'木',2217:'水',2221:'木',2233:'金',2279:'金',2322:'水',2326:'金',2484:'木',2485:'火',2498:'金',2499:'金',2552:'金',2567:'土',2579:'木',2614:'金',2692:'土',2743:'金',2747:'金',2748:'金',2752:'金',2766:'木',2800:'土',2822:'水',2835:'土',2905:'土',2912:'金',2968:'金',2975:'金',2113:'金',2715:'火',2987:'无定向'}
A4={r['pos']:r for r in json.load(open('work/p4/a4_1000.json'))}
for p in sorted(R4):
    r=rec[p]; ws.append(['第4批裁决',p,r['ch'],A4[p]['val'],r['val'],r['cite'][:120]])
R5={3010:'火',3067:'土',3092:'土',3265:'土',3451:'金'}
for p in sorted(R5):
    r=rec[p]; ws.append(['第5批裁决',p,r['ch'],'木' if p in(3010,3265) else ('水' if p in(3067,3092) else '土'),r['val'],r['cite'][:120]])
ws.append(['双方同错回溯',3065,'浦','水','土',rec[3065]['cite'][:120]])
for p,why in [(3434,'类金属按矿石'),(3348,'非金属按矿石'),(3147,'液态非金属'),(3238,'有机化合物')]:
    ws.append(['P31待批',p,rec[p]['ch'],'—',rec[p]['val'],why+'（P31 建议，批准后无需改动）'])
wid(ws,[14,7,7,8,9,96]); ws.freeze_panes='A2'
body(ws,6,(6,),(1,2,3,4,5))
ws=wb.create_sheet('04 分布与批次对比')
ws.append(['五行值','条数','占比'])
hdr(ws,3)
for k,v in c.most_common(): ws.append([k,v,f"{v/3500*100:.1f}%"])
ws.append(['有值合计',yz,f"{yz/3500*100:.1f}%"])
ws.append([]); ws.append(['批次','位次','条数','本批有值率','说明'])
for x in [['第1批','1—500','500','—','早期口径，弃权 320 条'],['第2批','501—1000','500','—',''],
['第3批','1001—2000','1000','—',''],['第4批','2001—3000','1000','60.6%','裁决后 45.4%？见 03 页明细'],
['第5批','3001—3500','500','71.6%','裁决后 72.6%'],['全表','1—3500','3500',f"{yz/3500*100:.1f}%",'已施加言部窄口径（−81 条）']]:
    ws.append(x)
wid(ws,[14,14,10,14,52])
body(ws,3,(),(1,2,3))
ws=wb.create_sheet('05 接口与字段约定')
ws.append(['字段','类型','取值/约束','说明'])
hdr(ws,4)
for x in [['pos','int','1—3500 连续','底座位次，主键'],
['ch','string','单字','字表字符'],
['py','string','带调拼音','与底座一致'],
['wuxing','enum','木|火|土|金|水|无定向','五行值；无定向表示无条文可依，不参与打分'],
['conf','enum','A|B|C|D','A《说文》本义明确／B 通行字书本义明确／C 仅常用义可推／D 弃权'],
['basis','string','判据条文＋《说文》卷部原文','可溯，供人工复核'],
['alt','string','空','备值（P20），本版未启用'],
['flag','string','回溯/窄口径/P31 标记','见 03 页'],
['batch','string','批1—批5','来源批次']]:
    ws.append(x)
ws.append([]); ws.append(['使用约定','','',''])
for x in [['1','无定向不参与五行打分，也不按土兜底（P6）'],
['2','置信档权重建议：A=1.0、B=0.8、C=0.5、D=0（仅内部排序用，勿写进对外话术）'],
['3','同一字若后续拆多义，新增行而非改值，主键改 pos+义项序号'],
['4','每次规则变更只改 basis 与 wuxing，不删行，保留 flag 便于回溯']]:
    ws.append(x)
wid(ws,[12,10,34,66])
body(ws,4,(3,4),(1,2))
out='字义路成品表_3500_V1.xlsx'; wb.save(out); print('saved',out,yz,c)
