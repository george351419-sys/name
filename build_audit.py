# -*- coding: utf-8 -*-
import json, collections, random
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
rows=json.load(open('yy_rows.json'))
PYW=json.load(open('py_all.json'))
STV={}; TSB={}
for line in open('/tmp/oc/data/dictionary/STCharacters.txt',encoding='utf-8'):
    if line.startswith('#') or not line.strip(): continue
    k,v=line.rstrip('\n').split('\t'); STV[k]=v.split()
    for t in v.split(): TSB.setdefault(t,k)
F=Font(name='微软雅黑',size=10); FB=Font(name='微软雅黑',size=10,bold=True)
TITLE=Font(name='微软雅黑',size=14,bold=True,color='3370FF')
SUB=Font(name='微软雅黑',size=11,bold=True,color='133C9A')
HEAD=PatternFill('solid',fgColor='E1EAFF'); WARN=PatternFill('solid',fgColor='FFF1CC')
GOOD=PatternFill('solid',fgColor='E8F5E9')
LINE=Side(style='thin',color='B8C7D9')
BD=Border(left=LINE,right=LINE,top=LINE,bottom=LINE); CEN=Alignment(horizontal='center',vertical='center')
WRAP=Alignment(wrap_text=True,vertical='top')
G={'木':set('見溪羣群疑'),'土':set('影曉晓匣云以喻'),
   '金':set('精清從从心邪莊初崇生俟章昌船書书禅禪常日'),'火':set('端透定泥知徹彻澄娘孃來来'),
   '水':set('幫滂並并明非敷奉微')}
M={p:v for v,s in G.items() for p in s}
wb=Workbook()

# ============ 00 ============
ws=wb.active; ws.title='00 说明'
ws['A1']='字五行系统 · 人工审核单（一次过完）'; ws['A1'].font=TITLE
ws['A2']='配套：PRD V2.9.4（8.2.3／8.2.4、D-80／D-81）· 8105 音韵路初稿 V2 · 裁定单 V1 · 规则表 v0.2'; ws['A2'].font=Font(name='微软雅黑',size=9,color='666666')
info=[
 ['怎么用','只有 01 页要你「做决定」；02—04 页是批量确认，默认值已填好，你只改要改的行；05 页是排期确认，不涉技术判断'],
 ['填写位置','每页最后一列「你的裁定／你的处置」留空＝按「建议」执行；要改就在该行写你的选择或改后结论，不必全部填'],
 ['为什么只有 01 页必答','01 页每条都会反向改一批字的五行（最少 1 字、最多 1508 字），且改完要重跑、重标、重写 PRD；02—04 页只在字表内改单字，不动规则'],
 ['优先级建议','先答 A1（饷，1 字但卡金桶定义）→ A25—A28（四条口径，决定 215＋349＋347 共 911 字怎么落地）→ 21 条部首（决定字义／字形路）'],
 ['已裁不必再看','C11（飞禽归火）、C17（jqx 按字覆盖）、J03（50 字实验）三条已有裁定，不在本单重复'],
]
r=4
for k,v in info:
    ws.cell(r,1,k).font=FB; ws.cell(r,2,v).font=F
    ws.cell(r,2).alignment=WRAP; ws.merge_cells(start_row=r,start_column=2,end_row=r,end_column=8); r+=1
r+=1
ws.cell(r,1,'本单规模').font=SUB; r+=1
for a,b in [('A 类·规则决策','29 条（22 条部首／声母未签 ＋ 2 条 J 项 ＋ 5 条系统级新增，含饷）'),
            ('B 类·批量确认','911 字（待核 215 ＋ 多源 349 ＋ 形声降级 347）'),
            ('C 类·排期确认','4 项标注工作量（3500 字义双标／200 字金标／625 例金标／C11 重标）')]:
    ws.cell(r,1,a).font=FB; ws.cell(r,2,b).font=F
    ws.merge_cells(start_row=r,start_column=2,end_row=r,end_column=8); r+=1
for j,w in enumerate([18,26,18,40,40,26,14,12,18,30],1): ws.column_dimensions[get_column_letter(j)].width=w

# ============ 01 A 类 ============
w=wb.create_sheet('01 A类·规则决策')
w['A1']='A 类：只做决定、不需逐字核（29 条）'; w['A1'].font=TITLE
w['A2']='「建议」＝本表推荐，留空即采纳。影响面为 8105 全量口径实数（裁定单里写的是一级 3500 口径，两者差 2—3 倍，以本列为准）'; w['A2'].font=Font(name='微软雅黑',size=9,italic=True)
hdr=['编号','类别','对象','争议点（一句话）','建议（方案 A）','方案 B','影响面（8105 字）','联动','你的裁定','裁定备注']
for j,h in enumerate(hdr,1):
    c=w.cell(3,j,h); c.font=FB; c.fill=HEAD; c.border=BD; c.alignment=CEN
A=[
 ('A1','音韵·阻断项','饷（書母·式亮切）','8.2.3 金桶含正齿（章昌船書禪），但第三源清单又列「書」，同一字两处冲突','归金桶：書母按正齿入金，饷＝金，第三源 7→6','归第三源：書母出金桶、8.2.3 金桶枚举删「書」，饷维持弃权','1 字（但牵动 θ 分母与金桶枚举）','36 字表第三源组、θ 严格值、8.2.4 D-81.3','',''),
 ('C01','部首','月 / 肉月','胜、服、肥、肖 这类肉月旁，随真月判水还是随肉判土','拆两条：肉月判土、真月（朗望朋）判水','统一按月判水','174','G6 记录粒度（同 C02）','',''),
 ('C02','部首','阝左阜 / 阝右邑','同一字形两个来源，是否分两条记录','左阜＝土、右邑＝土，结论同但分两条留来源链','合并一条','164','G6（同 C01）','',''),
 ('C03','部首','口','口部归木还是归土','木（口为出纳之门，传统字表多归木）','土（口为脾之窍，藏象归土）','363','G1 藏象组（C03/C04/C05 必须同体系）','',''),
 ('C04','部首','手（扌）','手归金还是归木','金（传统字表）','木（肝主筋、手为肢节）','300','G1 藏象组','',''),
 ('C05','部首','力','力归火还是归木','火（传统）','木（力生于筋）','36','G1 藏象组，随 C04 体系走','',''),
 ('C06','部首','女','女归土还是归水','土（传统）','水（阴柔之象）','167','—','',''),
 ('C07','部首','宀 / 广 / 厂 / 穴 / 尸','屋宇类是否一律归土','一律归土（宅为土）','按材质归木（木构）','192','G2 屋宇门户（C07/C08 同定）','',''),
 ('C08','部首','门 / 户','门是木还是土','木（木构、有开合）','土（与宀同类）','65','G2','',''),
 ('C09','部首','示（礻）','祭祀类归土还是归金','土（社稷、土地）','金（礼器）','54','与 C22/C23 共同影响金土占比','',''),
 ('C10','部首','马','马归火还是归土','火（午马属火）','土（畜牧属土）','74','—','',''),
 ('C12','部首','虫','虫归火还是归土','火（传统）','土（虫生于土）','173','—','',''),
 ('C13','部首','车 / 舟','交通工具按材质判还是按功能判','车＝金、舟＝木（按材质）','都按运输归水','93','G4 交通组','',''),
 ('C14','声母','f','唇齿音归羽（水）还是归宫（土）','水（与 b/p/m 唇音体系一致）','土（宫）','236','G5 声母体系（C14—C19）','',''),
 ('C15','声母','n / l','鼻音、边音归舌（火）还是归土','火（随 d/t 舌音体系）','土（鼻音近喉）','758','G5','',''),
 ('C16','声母','h','归喉（土）还是归牙（木）','土（现代 h 在喉部发音）','木（随 g/k）','408','G5','',''),
 ('C18','声母','r','日母归齿（金）还是归舌（火）','金（与 zh/ch/sh 同体系）','火（古「半齿半舌」之说）','115','G5','',''),
 ('C19','声母','y / w / 零声母','归喉（土）还是随韵母四呼分别归类','土（最简单、可复现）','按韵母四呼分（会破坏「一票一个五行」）','967','G5，覆盖面最大','',''),
 ('C20','部首','口部高频字（和、品、嘉）','是否给口部高频字开例外表','不开例外，随 C03 结论','开例外表按字义另判','363（与 C03 同一批）','依赖 C03；开例外需新增表结构与维护工时','',''),
 ('C21','部首','纯笔画部首（一丨丿乙…）','是否真的作废','作废（字形路为空、票权 60/40 转移）','给默认五行（如土），需 9.3 增默认值字段','85','—','',''),
 ('C22','部首','白 / 黑 / 赤 / 青 / 黄','五色是否按五行本色判','按本色（白金、黑水、赤火、青木、黄土）','按物象另判','51','与 C09/C23 共同影响色与礼制类','',''),
 ('C23','部首','音','归土（五音宫土）还是归金（声）','土','金','5','与 C09「言＝金」相关','',''),
 ('C24','部首','玉 / 王','玉归金还是归土','金（玉石之美者，传统归金）','土（石之美者）','177','与山、石＝土相关','',''),
 ('J01','方法','214 部首过审顺序','顾问按什么顺序过完 214 个部首','按一级 3500 覆盖量降序（先过前 60 个高覆盖部）','按康熙 214 原序','不改结论，只影响约 1 天工时','—','',''),
 ('J02','方法','3500 字初稿体检','标注开工前是否先跑一版批量初稿看分布','先跑（约 0.5 人日；某行 >40% 即判映射偏）','不跑，直接人工过 214 条','可省一轮全量重标（11—13 人周量级）','能提前抓出 C03 这类系统性偏差','',''),
 ('A25','系统·新增','多源 349 字的主读选择','现行按「与声母表默认同类」近似取主读，未按取名频次复核','接受近似口径，349 字标 multi_source／mid 照常入库','按取名频次重排主读（增 1—2 人日），或一律 pending 不出分','349','9.1.1 wuxing_primary／secondary','',''),
 ('A26','系统·新增','形声降级 347 字的验收方式','要不要逐字核声符，还是抽检即采信','抽检 40 字（按五行分层）通过即批量采信 full mid','只采信「全同音」子集（约 60 字）其余降 low；或逐字全核（347 字、约 5 人日）','347','8.2.4 D-81.2 形声三条件','',''),
 ('A27','系统·新增','待核 215 字怎么收口','维持待核（覆盖率留 97.35%）／再补源／人工逐字','补《玉篇》《类篇》再跑一轮（约 2 人日，预估再压 80—120 字）','人工逐字核（215 字、约 6—8 人日）；或就地冻结待核','215','覆盖率 97.35%、M0 入口','',''),
 ('A28','系统·新增','口径书写的精度要求','「源缺字」与「判不出」是否必须分列统计','必须分列（8.2.4 D-81.1 已写），并向你报两个数','合并报一个「待核 215」即可','影响 215 字的可信度归因','8.2.4、交付说明','',''),
]
r=4
for row in A:
    for j,v in enumerate(row,1):
        c=w.cell(r,j,v); c.font=F; c.border=BD
        if j in (1,2,7): c.alignment=CEN
        else: c.alignment=WRAP
    if row[0]=='A1':
        for j in range(1,11): w.cell(r,j).fill=WARN
    r+=1
w.freeze_panes='D4'
for j,wd in enumerate([8,12,22,34,38,38,16,26,10,26],1): w.column_dimensions[get_column_letter(j)].width=wd

# ============ 02 待核 ============
w2=wb.create_sheet('02 B类·待核215')
w2['A1']='B 类：待核 215 字（逐字确认，默认按「建议处置」执行）'; w2['A1'].font=TITLE
w2['A2']='原因只有两类真实：①声符未收广韵或声符跨桶 → 现有数据判不出；②会意／包围／独体 → 形声链不成立。建议处置：全部标 pending_override（禁出分），或逐字人工补反切'; w2['A2'].font=Font(name='微软雅黑',size=9,italic=True)
for j,h in enumerate(['序号','字','拼音','现代声母','待核原因','建议处置','你的处置','备注'],1):
    c=w2.cell(3,j,h); c.font=FB; c.fill=HEAD; c.border=BD; c.alignment=CEN
mt=sorted([x for x in rows if x[8]=='待核'],key=lambda y:(y[11],y[1] or 'zzz'))
for i,x in enumerate(mt,1):
    sug='pending_override（禁出分）' if '形声' in x[11] else '人工补反切／按会意定'
    for j,v in enumerate([i,x[0],x[1],x[2],x[11],sug,'',''],1):
        c=w2.cell(3+i,j,v); c.font=F; c.border=BD
        if j in (1,3,4): c.alignment=CEN
w2.freeze_panes='C4'
for j,wd in enumerate([6,6,12,10,30,26,14,20],1): w2.column_dimensions[get_column_letter(j)].width=wd

# ============ 03 多源 ============
w3=wb.create_sheet('03 B类·多源349')
w3['A1']='B 类：多源 349 字（中古兼两个部位，主读需人看一眼）'; w3['A1'].font=TITLE
w3['A2']='「各读五行」按每个中古声母单独落五行；「建议主取」是现行近似口径的结果。要改就写目标五行，其余留空'; w3['A2'].font=Font(name='微软雅黑',size=9,italic=True)
for j,h in enumerate(['序号','字','拼音','各读中古声母','各读对应五行','建议主取','是否同桶','你的裁定','备注'],1):
    c=w3.cell(3,j,h); c.font=FB; c.fill=HEAD; c.border=BD; c.alignment=CEN
ms=sorted([x for x in rows if x[8]=='multi_source'],key=lambda y:(y[7],y[1] or 'zzz'))
for i,x in enumerate(ms,1):
    sms=[s for s in x[3].split('/') if s]
    ks=[M.get(s,'?') for s in sms]
    bucket='否（跨桶）' if len(set(ks))>1 else '是（同桶，可升 high）'
    for j,v in enumerate([i,x[0],x[1],'/'.join(sms),'/'.join(ks),x[7],bucket,'',''],1):
        c=w3.cell(3+i,j,v); c.font=F; c.border=BD
        if j in (1,3,6,7): c.alignment=CEN
        if j==7 and '是' in str(v): c.fill=GOOD
w3.freeze_panes='C4'
for j,wd in enumerate([6,6,12,24,22,10,18,12,22],1): w3.column_dimensions[get_column_letter(j)].width=wd

# ============ 04 形声 ============
w4=wb.create_sheet('04 B类·形声347')
w4['A1']='B 类：形声降级 347 字（声符判定 + 抽检）'; w4['A1'].font=TITLE
w4['A2']='「建议抽检」标记 40 字分层样本（每行 8 字），你只需核这 40 字；其余留空即按声符结论采信。声符与本字均为全同音时标「同音」，仅同声母标「近音」'; w4['A2'].font=Font(name='微软雅黑',size=9,italic=True)
for j,h in enumerate(['序号','字','拼音','声符','声符广韵反切','声符声母','五行','音对应','建议抽检','你的处置'],1):
    c=w4.cell(3,j,h); c.font=FB; c.fill=HEAD; c.border=BD; c.alignment=CEN
xs=sorted([x for x in rows if x[11].startswith('形声降级')],key=lambda y:(y[7],y[1] or 'zzz'))
random.seed(20261219)
picks=set()
by=collections.defaultdict(list)
for x in xs: by[x[7]].append(x[0])
for k,v in by.items():
    random.shuffle(v); picks.update(v[:8])
for i,x in enumerate(xs,1):
    import re as _re
    m=_re.search(r'声符(.+?)（广韵反切(.+?)）',x[11])
    sf=m.group(1) if m else ''
    fq=m.group(2) if m else ''
    sm=x[3].split('/')[0]
    kind=''
    if sf:
        sp=PYW.get(sf) or PYW.get(TSB.get(sf,'')) or next((PYW.get(v) for v in STV.get(sf,[]) if PYW.get(v)),None)
        if sp and (x[1] or ''):
            a=sp.replace('v','ü'); b=(x[1] or '').replace('v','ü')
            kind='同音' if a==b else ('近音' if a[:2]==b[:2] or a[0]==b[0] else '异读（仅同声母类）')
        else: kind='声符无现代音'
    # 判定：声符拼音与本字拼音完全一致→同音
    try:
        import json as _j
    except Exception: pass
    for j,v in enumerate([i,x[0],x[1],sf,fq,sm,x[7],kind,('★' if x[0] in picks else ''),''],1):
        c=w4.cell(3+i,j,v); c.font=F; c.border=BD
        if j in (1,3,4,7,8,9): c.alignment=CEN
        if j==9 and v=='★': c.fill=WARN
w4.freeze_panes='C4'
for j,wd in enumerate([6,6,12,8,22,10,8,8,10,18],1): w4.column_dimensions[get_column_letter(j)].width=wd

# ============ 05 C 类 ============
w5=wb.create_sheet('05 C类·标注排期')
w5['A1']='C 类：不是审核，是排期确认（要不要现在启动）'; w5['A1'].font=TITLE
w5['A2']='这四项是 14.9 六条门槛的前置数据，缺一项则门槛过不了；本页只需你定「谁做／何时做」'; w5['A2'].font=Font(name='微软雅黑',size=9,italic=True)
for j,h in enumerate(['编号','项目','内容','规模','预估工时','前置依赖','建议','你的决定'],1):
    c=w5.cell(3,j,h); c.font=FB; c.fill=HEAD; c.border=BD; c.alignment=CEN
C=[('C-1','字义路 3500 全量双标','两个字义标注员独立标、第三人仲裁','3500 字','约 6—8 人周','字义条目化（8.2.2）已定','外包，先从高频 1000 字起步',''),
   ('C-2','200 字字级金标','字级五行结论的人工金标准，验音韵＋字义＋字形合成','200 字','约 1—1.5 人周','C-1 部分完成','先做，是 14.9 门 2 的入口',''),
   ('C-3','625 例名级金标','整名结论的人工金标准，验合名与评分','625 例','约 2—3 人周','C-2 完成','跟 C-2 并行启动',''),
   ('C-4','C11 重标（鸟/隹/羽改火）','v0.2 已改部首行，字表需按新部首重标','153 字（8105 口径，原估 45 字是最低一级口径）','约 0.5 人日','无','脚本可做，只需你点头',''),]
r=4
for row in C:
    for j,v in enumerate(row,1):
        c=w5.cell(r,j,v); c.font=F; c.border=BD
        if j in (1,4,5): c.alignment=CEN
        else: c.alignment=WRAP
    r+=1
for j,wd in enumerate([8,26,44,22,16,26,26,20],1): w5.column_dimensions[get_column_letter(j)].width=wd

wb.save('字五行_人工审核单.xlsx')
print('ok', len(A), len(mt), len(ms), len(xs), '抽检', len(picks))
