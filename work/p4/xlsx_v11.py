import json,collections,csv
from openpyxl import Workbook
from openpyxl.styles import Font,PatternFill,Alignment,Border,Side
from openpyxl.utils import get_column_letter
rec={int(k):v for k,v in json.load(open('work/final5_raw.json')).items()}
fixlog=json.load(open('work/p4/fixlog.json'))
ST=json.load(open('work/p4/v11stat.json'))
rep={'fixed':ST['fixA'],'down':ST['downA']}
flip=set(json.load(open('work/p4/flip5.json')))
NY=('无定向','缺据')
allc=collections.Counter(r['val'] for r in rec.values())
appr={p:r for p,r in rec.items() if r['status']=='approved'}
apc=collections.Counter(r['val'] for r in appr.values())
yz=sum(v for k,v in apc.items() if k not in NY)
grc=collections.Counter(r['gr'] for r in rec.values())
with open('字义路成品表_3500_V1.1.csv','w',newline='',encoding='utf-8-sig') as f:
    w=csv.writer(f); w.writerow(['位次','字','拼音','五行值','置信档','依据','备值','口径标记','来源批次','status'])
    for p in range(1,3501):
        r=rec[p]; w.writerow([p,r['ch'],r['py'],r['val'],r['gr'],r['cite'],'',r['flag'],r['src'],r['status']])
wb=Workbook(); thin=Side(style='thin',color='B8C7D9')
def hdr(ws,n):
    for i in range(1,n+1):
        c=ws.cell(1,i); c.fill=PatternFill('solid',fgColor='133C9A')
        c.font=Font(name='微软雅黑',bold=True,color='FFFFFF',size=11)
        c.alignment=Alignment(horizontal='center',vertical='center',wrap_text=True); c.border=Border(bottom=thin)
def wid(ws,w):
    for i,x in enumerate(w,1): ws.column_dimensions[get_column_letter(i)].width=x
def body(ws,n,wrap,center):
    for row in ws.iter_rows(min_row=2,max_row=ws.max_row,max_col=n):
        for c in row:
            c.font=Font(name='微软雅黑',size=10)
            c.alignment=Alignment(vertical='center',wrap_text=c.column in wrap,horizontal='center' if c.column in center else 'left')
ws=wb.active; ws.title='00 说明与修订'
L=[['字义路成品表 3500 字 V1.1（修订版，可交付开发）','',''],
['规范','V2.0＋P18 窄口径＋P31 待批隔离（status 字段）','https://my.feishu.cn/docx/Eoh5d4slvoIxvixXswAcdA4Jnrg'],
['本版性质','针对 2026-12-20 审计 8 项问题的修订版；主表结构不变，新增 status 字段',''],
['','',''],['一、审计 8 项的处理结果','',''],
['P0-1 P29 谷制 5 字漏改','已改：膳｜羹｜饵｜馔｜餐 → 木','其中膳羹饵 A 级、馔餐 B 级'],
['P0-1b P29 同族检索','另查出 3 条同族旧口径：饭 土→木、食 土→木、饮 土→水','原依据「味养属土」正是 P29 明令禁止的「入口即土」'],
['P0-2 A 级书证不合规','%d 条重取汉典《说文》：%d 条补齐卷·部·原文并保留 A；%d 条无正篆或跨字头，降 B'%(len(rep['fixed'])+len(rep['down']),len(rep['fixed']),len(rep['down'])),'判定程序：有部＋正篆＋原文则以「卷·部「原文」」重写；否则降 B，绝不留裸「说文：…」'],
['P0-3 D 级却有值 7 条','宪→金 B（法令，P18 有据）；隘 茫 岔 夯 妫 丫 → 无定向 D','不再出现「D＋具体五行值」'],
['P0-4 P31 待批混入','新增 status 列：砷 硼 溴 肽＝pending，其余 approved；统计只算 approved','引擎只读 approved'],
['P1-1 玉石旧依据残留','12 条依据改为「P28①玉及玉质宝石属金」','瑕 瑰 瑙 圭 瑞 璺 琛 玛 珰 玫 玮 璘'],
['P1-2 绛旧依据残留','改为「P30②纯色名赤，按五色赤归火（不按丝帛载体）」',''],
['P1-3 回溯记录补登','03 页补齐 39 条裁决＋P29 五条＋饭食饮＋浦＋P31 四条','原 03 页确实缺 P29 回填记录'],
['P1-4 规范条数','V2.0「23 条」应为 26（玉 17＋谷制 5＋丝织 1＋三字 3），已更正',''],
['','',''],['二、修订后读数（仅 approved）','',''],
['有值',str(yz),f"覆盖率 {yz/35:.1f}%"],
['无定向／其它',str(3500-yz),f"{(3500-yz)/35:.1f}%"],
]+[[k,str(v),f"{v/35:.1f}%"] for k,v in apc.most_common() if k not in NY]+[
['','',''],['三、置信档结构（全表）','',''],
]+[[k,str(v),''] for k,v in grc.most_common()]+[
['','',''],['四、与 V1 的差异（全部可见、可回溯）','',''],
['取值变更','%d 条'%len(fixlog),'变更明细见 06 页'],
['A→B 降级','%d 条'%len(rep['down']),''
],
['依据重写','%d 条'%len(rep['fixed']),'仅换书证写法，取值未动'],
['','',''],['五、仍然存在的限制','',''],
['1','备值全空（P20 未落地），不虚构',''],
['2','一行为一字一主值，多义未拆行',''],
['3','无定向 46% 是「不兜底」的直接结果，补规则才能回填，不能靠降标准提覆盖率',''],
]
for x in L: ws.append(x)
ws['A1'].font=Font(name='微软雅黑',bold=True,size=14,color='133C9A')
for row in ws.iter_rows(min_row=1,max_row=ws.max_row,max_col=3):
    for c in row:
        c.alignment=Alignment(vertical='center',wrap_text=True)
        if c.row>1: c.font=Font(name='微软雅黑',size=10)
wid(ws,[28,66,62])
ws=wb.create_sheet('01 成品表3500')
ws.append(['位次','字','拼音','五行值','置信档','依据','备值','口径标记','来源批次','status'])
hdr(ws,10)
for p in range(1,3501):
    r=rec[p]; ws.append([p,r['ch'],r['py'],r['val'],r['gr'],r['cite'],'',r['flag'],r['src'],r['status']])
wid(ws,[7,7,11,9,7,66,7,22,12,11]); ws.freeze_panes='A2'
body(ws,10,(6,),(1,2,3,4,5,7,9,10))
ws=wb.create_sheet('02 窄口径改判93条')
ws.append(['位次','字','义项','原值','新值','依据／处置'])
hdr(ws,6)
for p in sorted(flip): ws.append([p,rec[p]['ch'],rec[p]['yi'],'金',rec[p]['val'],rec[p]['cite']])
wid(ws,[7,7,20,8,8,90]); ws.freeze_panes='A2'
body(ws,6,(3,6),(1,2,4,5))
ws=wb.create_sheet('03 回溯与特殊项')
ws.append(['类别','位次','字','原值','成品值','依据'])
hdr(ws,6)
R4={2011:'金',2035:'金',2072:'水',2123:'木',2138:'水',2170:'金',2181:'水',2191:'金',2194:'木',2217:'水',2221:'木',2233:'金',2279:'金',2322:'水',2326:'金',2484:'木',2485:'火',2498:'金',2499:'金',2552:'金',2567:'土',2579:'木',2614:'金',2692:'土',2743:'金',2747:'金',2748:'金',2752:'金',2766:'木',2800:'土',2822:'水',2835:'土',2905:'土',2912:'金',2968:'金',2975:'金',2113:'金',2715:'火',2987:'无定向'}
A4={r['pos']:r for r in json.load(open('work/p4/a4_1000.json'))}
for p in sorted(R4): ws.append(['第4批裁决',p,rec[p]['ch'],A4[p]['val'],rec[p]['val'],rec[p]['cite'][:120]])
for p,old in [(2249,'无定向'),(2276,'无定向'),(2346,'无定向'),(2382,'无定向'),(2429,'无定向')]:
    ws.append(['P29回填',p,rec[p]['ch'],old,rec[p]['val'],rec[p]['cite'][:120]])
for ch,old in [('饭','土'),('食','土'),('饮','土')]:
    p=[k for k,v in rec.items() if v['ch']==ch][0]
    ws.append(['P29同族检索',p,ch,old,rec[p]['val'],rec[p]['cite'][:120]])
R5={3010:'火',3067:'土',3092:'土',3265:'土',3451:'金'}
for p in sorted(R5):
    old='木' if p in(3010,3265) else '水'
    ws.append(['第5批裁决',p,rec[p]['ch'],old,rec[p]['val'],rec[p]['cite'][:120]])
ws.append(['双方同错回溯',3065,'浦','水','土',rec[3065]['cite'][:120]])
for p,why in [(3434,'类金属按矿石'),(3348,'非金属按矿石'),(3147,'液态非金属'),(3238,'有机化合物')]:
    ws.append(['P31待批',p,rec[p]['ch'],'—',rec[p]['val'],why+'（status=pending，不进正式统计）'])
for ch,old in [('宪','金(D)'),('隘','土(D)'),('茫','水(D)'),('岔','土(D)'),('夯','土(D)'),('妫','水(D)'),('丫','木(D)')]:
    p=[k for k,v in rec.items() if v['ch']==ch][0]
    ws.append(['D级字段修复',p,ch,old,rec[p]['val']+'('+rec[p]['gr']+')',rec[p]['cite'][:120]])
wid(ws,[14,7,7,9,11,100]); ws.freeze_panes='A2'
body(ws,6,(6,),(1,2,3,4,5))
ws=wb.create_sheet('04 分布与批次对比')
ws.append(['五行值','条数(approved)','占比'])
hdr(ws,3)
for k,v in apc.most_common(): ws.append([k,v,f"{v/3500*100:.1f}%"])
ws.append(['有值合计',yz,f"{yz/3500*100:.1f}%"])
ws.append([]); ws.append(['批次','位次','条数','本批有值率','说明'])
for x in [['第1批','1—500','500','—','早期口径，弃权 320'],['第2批','501—1000','500','—',''],
['第3批','1001—2000','1000','—',''],['第4批','2001—3000','1000','60.6%','39 条裁决后'],
['第5批','3001—3500','500','72.6%','13 条裁决后'],['全表','1—3500','3500',f"{yz/3500*100:.1f}%",'含窄口径 −81、本轮修订']]:
    ws.append(x)
wid(ws,[14,16,14,14,50])
body(ws,3,(),(1,2,3))
ws=wb.create_sheet('05 接口与字段约定')
ws.append(['字段','类型','取值/约束','说明'])
hdr(ws,4)
for x in [['pos','int','1—3500 连续','底座位次，主键'],
['ch','string','单字',''],
['py','string','带调拼音',''],
['wuxing','enum','木|火|土|金|水|无定向','无定向＝无条文可依，不参与打分，不按土兜底'],
['conf','enum','A|B|C|D','A 必须有书名·部·原文；D 必无值'],
['basis','string','判据条文＋《说文》卷部原文','可溯'],
['alt','string','空','备值未启用'],
['flag','string','回溯/窄口径/修订 标记',''],
['batch','string','批1—批5',''],
['status','enum','approved|pending','引擎只读 approved；pending 为待批规则（P31）'],
['','','',''],
['校验规则','','',''],
['R1','conf=D ⇒ wuxing，否则该行不合规','',''],
['R2','conf=A ⇒ basis 含「《说文》卷X·X部「…」」','',''],
['R3','status=pending 的行不进入分布统计','',''],
['R4','conf 权重建议 A=1.0 B=0.8 C=0.5 D=0','','']]:
    ws.append(x)
wid(ws,[12,10,44,60])
body(ws,4,(3,4),(1,2))
ws=wb.create_sheet('06 本轮修订明细')
ws.append(['位次','字','原值','原档','新值','新档','修订原因'])
hdr(ws,7)
pre={int(k):v for k,v in json.load(open('work/final2_raw.json')).items()}
for p in ST['diff']:
    a,b=pre[p],rec[p]
    why='P29/A级书证/依据清洗/档值归一' if p not in {x[0] for x in fixlog} else '规则回填'
    ws.append([p,b['ch'],a['val'],a['gr'],b['val'],b['gr'],why+'｜'+b['cite'][:70]])
ws.append([]); ws.append(['—','A 级书证修复 %d 条（%d 条补齐后保留 A／%d 条降 B）'%(ST['badA'],len(ST['fixA']),len(ST['downA'])),'','','','','降 B 明细：'+'、'.join(rec[p]['ch'] for p in ST['downA'][:80])])
wid(ws,[7,7,8,6,8,6,90])
body(ws,7,(7,),(1,2,3,4,5,6))
out='字义路成品表_3500_V1.1.xlsx'; wb.save(out)
print('saved',out,'有值(approved)',yz,apc,grc)
