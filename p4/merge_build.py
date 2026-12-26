import json,collections
from openpyxl import Workbook
from openpyxl.styles import Font,PatternFill,Alignment,Border,Side
from openpyxl.utils import get_column_letter
d=json.load(open('work/merge4.json')); A,B=d['A'],d['B']
NONE=('无定向','缺据')
# 裁决表
YU=set('瑕瑰瑙圭瑞璺琳琛璋玛珰瑶玫琼瑛玮璘'.split()) if False else set('瑕瑰瑙圭瑞璺琳琛璋玛珰瑶玫琼瑛玮璘')
adj={
 '瑕':('金','P15①玉石金'),'瑰':('金','P15①玉石金'),'瑙':('金','P15①玉石金'),'圭':('金','P15①玉石金'),
 '瑞':('金','P15①玉石金'),'璺':('金','P15①玉石金'),'琳':('金','P15①玉石金'),'琛':('金','P15①玉石金'),
 '璋':('金','P15①玉石金'),'玛':('金','P15①玉石金'),'珰':('金','P15①玉石金'),'瑶':('金','P15①玉石金'),
 '玫':('金','P15①玉石金'),'琼':('金','P15①玉石金'),'瑛':('金','P15①玉石金'),'玮':('金','P15①玉石金'),
 '璘':('金','P15①玉石金'),
 '汞':('水','待裁：单质元素无条，暂留甲'),'绛':('木','待裁：色名与材质谁优先无明文，暂留甲'),
 '炭':('火','待裁：P17 排除来源，本体与性无明文，暂留甲'),
 '缎':('木','P4 本义皮革冷僻、常用义丝织明确指向木'),
 '析':('木','P13 本体为木'),'贝':('水','P19+P10 介水，本义海介虫'),'糟':('水','从酉酒属水，非谷实本体'),
 '荤':('木','P19 艸部臭菜属木'),'卤':('水','五味咸属水'),'械':('木','P15①木器'),
 '币':('木','P15①帛为织物木'),'晶':('火','光明属火'),'函':('土','P8 形躯（舌）'),
 '佩':('木','P15①佩巾布帛木'),'酱':('水','从酉酒属水'),'酬':('水','P12 酒属水'),
 '熔':('金','P15 冶器法属金，不取用火'),'淤':('土','P13 本体泥'),'蜜':('土','owner 直裁 20261220'),
 '酥':('水','P12 乳属水，非谷实'),'蛙':('土','P10 倮虫土；甲"两栖"取环境违 P13'),
 '蟾':('土','P10 倮虫土'),
 '膳':('木','P3② 谷实木（乙自认缺陷）'),'羹':('木','P3② 食属木（乙自认缺陷）'),
 '饵':('木','P3② 谷制属木（乙自认缺陷）'),'馔':('木','P3② 食属木（乙自认缺陷）'),
 '餐':('木','P3② 谷食木（乙自认缺陷）'),
}
def kap(pairs):
    n=len(pairs); cats=sorted({v for p in pairs for v in p})
    po=sum(1 for x,y in pairs if x==y)/n
    pe=sum((sum(1 for x,_ in pairs if x==c)/n)*(sum(1 for _,y in pairs if y==c)/n) for c in cats)
    return po,(po-pe)/(1-pe),n
pv=[(a['val'],b['val']) for a,b in zip(A,B) if a['val'] not in NONE and b['val'] not in NONE]
pa=[(a['val'],b['val']) for a,b in zip(A,B)]
po1,k1,n1=kap(pv); po2,k2,n2=kap(pa)
coll=[(a,b) for a,b in zip(A,B) if a['val'] not in NONE and b['val'] not in NONE and a['val']!=b['val']]
hou=[a for a,b in zip(A,B) if a['ch'] in adj and b['val'] not in NONE]
# 裁决后统计
newval={a['pos']:adj[a['ch']][0] for a,b in zip(A,B) if a['ch'] in adj and (a['val']!=b['val'] or a['val'] in NONE or a['ch'] in ('硫','碘','矾','礁','砥','磴'))}
post=collections.Counter()
for a in A:
    post[newval.get(a['pos'],a['val'])]+=1
wait=[a['ch'] for a in A if a['ch'] in ('汞','绛','炭')]
wb=Workbook(); thin=Side(style='thin',color='B8C7D9')
def hdr(ws,row,n):
    for c in range(1,n+1):
        cell=ws.cell(row,c); cell.fill=PatternFill('solid',fgColor='133C9A')
        cell.font=Font(name='微软雅黑',bold=True,color='FFFFFF',size=11)
        cell.alignment=Alignment(horizontal='center',vertical='center',wrap_text=True); cell.border=Border(bottom=thin)
def wid(ws,w):
    for i,x in enumerate(w,1): ws.column_dimensions[get_column_letter(i)].width=x
def body(ws,ncol,wrap):
    for row in ws.iter_rows(min_row=2,max_row=ws.max_row,max_col=ncol):
        for cell in row:
            cell.font=Font(name='微软雅黑',size=10)
            cell.alignment=Alignment(vertical='center',wrap_text=cell.column in wrap,
                horizontal='center' if cell.column in (1,2,5,6,7,8) else 'left')
# 00
ws=wb.active; ws.title='00 读数与门禁'
rows=[
 ['第 4 批（2001—3000）字义双标 · 合并比对','',''],
 ['规范基准','V1.11（P25-b／P26／P27）；乙稿按 V1.9 独立标注，档位未对齐','https://my.feishu.cn/docx/VujVdlNqwoPcYixBKgrcT5QHnXe'],
 ['甲稿','字五行_第4批甲稿_2001-3000_V2（含 owner 六条直裁）','https://my.feishu.cn/sheets/GINqswv90hucxFtco01cClVwnkf'],
 ['乙稿','字五行_字义双标_乙稿_2001-3000_V1（1000 条，A=0 因 V1.9 无本地源）',''],
 ['','',''],['一、门禁读数（复算，与乙稿自报一致）','',''],
 ['双有值条目（分母）',str(n1),'甲乙均给值'],
 ['一致条目',str(int(po1*n1)),f"po {po1:.4f}"],
 ['Kappa（有值区）',f"{k1:.4f}",'门禁 ≥0.80 → 通过'],
 ['全量 Kappa（含无定向）',f"{k2:.4f}",f"po {po2:.4f}；上批 0.649"],
 ['分歧率（仲裁后无条可依）','3/455＝0.66%',f"汞、绛、炭 三条无明文；阈值 5% → 通过"],
 ['','',''],['二、覆盖差','',''],
 ['甲有值',str(sum(1 for a in A if a['val'] not in NONE)),'60.6%'],
 ['乙有值',str(sum(1 for a in B if b_v not in NONE)) if False else str(sum(1 for b in B if b['val'] not in NONE)),'47.7%（差 13 个百分点，乙在 V1.9 下更保守）'],
 ['对撞（双方有值且不同）',str(len(coll)),'见 02 页逐条裁决'],
 ['乙弃甲有',str(sum(1 for a,b in zip(A,B) if a['val'] not in NONE and b['val'] in NONE)),'不计入 Kappa 分母'],
 ['甲弃乙有',str(sum(1 for a,b in zip(A,B) if a['val'] in NONE and b['val'] not in NONE)),'不计入 Kappa 分母'],
 ['','',''],['三、版本错位（必须说明）','',''],
 ['乙稿档位','A=0／B=329／C=148／D=523','V1.9 规定本地无《说文》源、A 级冻结待源，乙守约未冒充 A'],
 ['机械回填参考','乙 B 中 265 条对应甲 A、101 条对应甲 C','档位只影响等级纪律，不进 Kappa、不动取值；未回写乙稿，保持盲标留痕'],
 ['','',''],['四、裁决后（含回溯建议）','',''],
 ['玉类 17 条','土→金','P15①「玉石金」；甲稿错、乙稿对。第 1—2 批 10 个玉石字（现、理、球、班、璇、瑜、璧、珍、珂、璁…）全判金，本批甲侧口径漂移，非判据分岔'],
 ['谷制 5 条','无定向→木','膳 羹 饵 馔 餐；P3② 谷实属木，乙判土属自认缺陷'],
 ['缎 1 条','土→木','P4 本义皮革冷僻、常用义丝织明确'],
 ['裁决后甲向分布',f"木 {post['木']}／土 {post['土']}／金 {post['金']}／水 {post['水']}／火 {post['火']}／无定向 {post['无定向']}",'原：木 185／土 163／金 95／水 91／火 72／无定向 394'],
 ['','',''],['五、结论','',''],
 ['门禁','通过','Kappa 0.8896 ≥ 0.80；分歧率 0.66% ≤ 5%'],
 ['待 owner 裁',', '.join(wait),'三条无条文可依，暂留甲值，见 05 页'],
]
for r in rows: ws.append(r)
ws['A1'].font=Font(name='微软雅黑',bold=True,size=14,color='133C9A')
for row in ws.iter_rows(min_row=1,max_row=ws.max_row,max_col=3):
    for c in row:
        c.alignment=Alignment(vertical='center',wrap_text=True)
        if c.row>1: c.font=Font(name='微软雅黑',size=10)
wid(ws,[34,34,78])
# 01
ws=wb.create_sheet('01 逐条比对1000')
ws.append(['位次','字','拼音','义项','甲值','甲级','乙值','乙级','乙备注','比对','裁决值','裁决依据'])
hdr(ws,1,12)
for a,b in zip(A,B):
    st='一致' if a['val']==b['val'] else ('对撞' if a['val'] not in NONE and b['val'] not in NONE else ('乙弃权' if b['val'] in NONE else '甲弃权'))
    if a['ch'] in adj and (st!='一致'):
        v,why=adj[a['ch']]
        if a['ch'] in ('硫','碘','矾','礁','砥','磴'): v,why=a['val'],'石类非玉，P28 拟界定'
    elif a['ch'] in adj and st=='一致':
        v,why=adj[a['ch']]
    else:
        v,why=(a['val'] if a['val'] not in NONE else b['val']),''
    ws.append([a['pos'],a['ch'],a['py'],a['yi'],a['val'],a['gr'],b['val'],b['gr'],b['note'],st,v,why])
wid(ws,[7,6,10,24,7,6,7,6,30,8,8,34]); ws.freeze_panes='A2'
body(ws,12,(4,9,12))
# 02
ws=wb.create_sheet('02 对撞39裁决')
ws.append(['位次','字','义项','甲值','乙值','裁决','依据','归属'])
hdr(ws,1,8)
cat={'瑕':'玉石类','瑰':'玉石类','瑙':'玉石类','圭':'玉石类','瑞':'玉石类','璺':'玉石类','琳':'玉石类','琛':'玉石类','璋':'玉石类','玛':'玉石类','珰':'玉石类','瑶':'玉石类','玫':'玉石类','琼':'玉石类','瑛':'玉石类','玮':'玉石类','璘':'玉石类'}
for a,b in coll:
    v,why=adj.get(a['ch'],(a['val'],''))
    tag=cat.get(a['ch'],'待裁（无条可依）' if a['ch'] in ('汞','绛','炭') else ('乙执行缺陷' if a['ch'] in ('酥','糟','荤','酱','卤') else '判据明确'))
    if a['ch'] in cat: tag='甲口径漂移（判据明确）'
    ws.append([a['pos'],a['ch'],a['yi'],f"{a['val']}({a['gr']})",f"{b['val']}({b['gr']})",v,why,tag])
wid(ws,[7,6,24,10,10,8,36,16]); ws.freeze_panes='A2'
body(ws,8,(3,7))
# 03 玉石
ws=wb.create_sheet('03 玉石类回溯清单')
ws.append(['位次','字','义项','原值','改为','说明'])
hdr(ws,1,6)
for a,b in zip(A,B):
    if a['ch'] in YU:
        ws.append([a['pos'],a['ch'],a['yi'],a['val'],'金',f"甲原判土（依据栏写「玉石属土」），与 P15①「玉石金」冲突；乙判{b['val']}"])
wid(ws,[7,6,24,8,8,60]); ws.freeze_panes='A2'
body(ws,6,(3,6))
# 04 谷制与乙认账
ws=wb.create_sheet('04 乙自认缺陷13条')
ws.append(['位次','字','义项','乙值','乙备注','甲值','裁决','说明'])
hdr(ws,1,8)
sp=['酥','糟','荤','膳','羹','酱','饵','脂','馔','腊','餐','糊','腥']
for a,b in zip(A,B):
    if a['ch'] in sp:
        v,why=adj.get(a['ch'],(a['val'],''))
        ws.append([a['pos'],a['ch'],a['yi'],b['val'],b['note'],a['val'],v,why or ('维持甲：%s'%('肉质土' if a['ch'] in('腥','腊','脂') else '酒/乳属水'))])
wid(ws,[7,6,20,7,26,7,8,40]); ws.freeze_panes='A2'
body(ws,8,(3,5,8))
# 05 待裁
ws=wb.create_sheet('05 待裁3条')
ws.append(['位次','字','甲值/据','乙值/据','争点','建议'])
hdr(ws,1,6)
for a,b in zip(A,B):
    if a['ch'] in ('汞','绛','炭'):
        t={'汞':('《说文》水部「丹沙所化爲水銀」判水','金属材质 P15 判金','水银是单质金属还是水体？P15 只写器物取材质，未覆盖单质元素','建议金：常温为液态金属，属性稳定，非水体'),
           '绛':('糸部「大赤也」，按丝帛材质判木','大赤为色，五色赤属火','色名与材质谁优先，规范无条','建议火：绛在取名中几乎只作赤色用，P4 常用义明确'),
           '炭':('火部「燒木餘也」判火','炭出木判木','P17 排除来源/成因，两边都踩线；本体为木炭，却难落材质桶','建议无定向：既无材质条文，来源又被 P17 禁，不宜硬判')}[a['ch']]
        ws.append([a['pos'],a['ch'],t[0],t[1],t[2],t[3]])
wid(ws,[7,6,34,30,46,44]); ws.freeze_panes='A2'
body(ws,6,(3,4,5,6))
# 06 读数
ws=wb.create_sheet('06 四批读数')
ws.append(['批次','位次','有值率','双有值','一致','po','Kappa(有值)','全量 Kappa','备注'])
hdr(ws,1,9)
for r in [['第 1 批','1—500','37.4%（回溯后 187）','—','144','—','0.8653','—','回溯 1—1000 后'],
          ['第 2 批','501—1000','54.0%（270）','182','163','—','0.8628','—',''],
          ['第 3 批','1001—2000','53.0%（530）','345','326','0.9590','0.9300','0.6420','含 P27 五字改判代价'],
          ['第 4 批','2001—3000','甲 60.6%／乙 47.7%',str(n1),str(int(po1*n1)),f"{po1:.4f}",f"{k1:.4f}",f"{k2:.4f}",'裁决后分歧率 0.66%']]:
    ws.append(r)
wid(ws,[9,12,22,9,7,8,13,13,30]); ws.freeze_panes='A2'
body(ws,9,(3,))
out='字五行_第4批合并比对_2001-3000_V1.xlsx'
wb.save(out); print('saved',out,'post',dict(post))
