# -*- coding: utf-8 -*-
import json, collections, csv as _csv
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

rows=json.load(open('yy_rows.json'))
F=Font(name='微软雅黑',size=10); FB=Font(name='微软雅黑',size=10,bold=True)
TITLE=Font(name='微软雅黑',size=14,bold=True,color='3370FF')
SUB=Font(name='微软雅黑',size=11,bold=True,color='133C9A')
HEAD=PatternFill('solid',fgColor='E1EAFF'); LINE=Side(style='thin',color='B8C7D9')
BD=Border(left=LINE,right=LINE,top=LINE,bottom=LINE); CEN=Alignment(horizontal='center',vertical='center')
wb=Workbook()

c=collections.Counter(r[7] or '待核' for r in rows); ev=collections.Counter(r[8] for r in rows)
tot=len(rows); miss=ev['待核']; cov=tot-miss
jy=sum(1 for r in rows if r[11].startswith('补集韵') or r[11].startswith('集韵多读'))
xs=sum(1 for r in rows if r[11].startswith('形声降级'))

# ---------- 00 ----------
ws=wb.active; ws.title='00 说明与统计'
ws['A1']='8105 字音韵路批量初稿（V2·已补《集韵》）'; ws['A1'].font=TITLE
info=[
 ['口径','按 PRD V2.9.3 §8.2.3：三层取值＋证据等级；high 只由 evidence_type=qieyun 给；j/q/x 子集 633 字沿用 θ 表已核结论'],
 ['本轮新增','①补《集韵》：直接补定 {} 字（qieyun/high，其中 {} 字跨桶转 multi_source）；②对集韵未收者做形声降级 {} 字（post_qieyun/mid）；待核由 931 压到 {}'.format(jy,12,xs,miss)],
 ['集韵取数','《集韵》全文本经 mdict 解析（57,984 条音切）＋汉典康熙字典所引《集韻》反切交叉；反切上字→声母用《廣韻》自身「反切上字→音韻地位声母」映射回推（集韵不标声母）'],
 ['形声判定','IDS（cjkvi-ids）取一级左右/上下分件 → 声符须与本字同声母（优先全同音）→ 声符取《廣韻》反切 → 声符多读跨桶则不降级；仅作 mid，不进 high'],
 ['数据源','《廣韻》nk2028/qieyun-data／《集韵》集韻.mdx（leimaau/dict-store）＋汉典康熙引文／拼音 mozillazg/pinyin-data／繁简 OpenCC STCharacters／异体 Unihan_Variants／结构 cjkvi-ids'],
 ['声母→五行','見溪羣疑＝木（角·牙）；影曉匣云以＝土（宫·喉）；精清從心邪＋莊初崇生俟＋章昌船書禪常＋日＝金（商·齿）；端透定泥知徹澄娘來＝火（徵·舌）；幫滂並明非敷奉微＝水（羽·唇）'],
 ['覆盖','已定性 {}/{}＝{:.2%}；待核 {} 字'.format(cov,tot,cov/tot,miss)],
 ['证据等级分布','qieyun {}（high）／post_qieyun {}（mid）／multi_source {}（mid）／third_source 7（弃权）／待核 {}'.format(ev['qieyun'],ev['post_qieyun'],ev['multi_source'],ev['待核'])],
 ['五行分布','木 {}／火 {}／土 {}／金 {}／水 {}／弃权 7／待核 {}'.format(c['木'],c['火'],c['土'],c['金'],c['水'],miss)],
 ['已知口径冲突','饷（書母·式亮切）仍在 PRD 第三源弃权清单，而 8.2.3 金桶含正齿——两处冲突未裁，本表暂按第三源'],
 ['仍缺','①《廣韻.csv》19,339 字头、《集韵》数字化本 34,823 字头（完整 53,525），两者都偏少，待核里有一部分是"源缺字"而非"判不出"；②多源 349 字主读仍按现代声母近似，未按取名频次复核；③未切一级 3500'],
 ['下一轮','待核 {} 字逐字人工／玉篇补 → 多源主读按取名频次复核 → 切一级 3500 → 交 9.4.2 两百字金标质检'.format(miss)],
]
r=3
for k,v in info:
    ws.cell(r,1,k).font=FB; ws.cell(r,2,v).font=F
    ws.cell(r,2).alignment=Alignment(wrap_text=True,vertical='top')
    ws.merge_cells(start_row=r,start_column=2,end_row=r,end_column=7); r+=1
r+=1
ws.cell(r,1,'统计：按五行×证据等级').font=SUB; r+=1
for j,h in enumerate(['五行','qieyun','post_qieyun','multi_source','third_source','待核','合计'],1):
    cc=ws.cell(r,j,h); cc.font=FB; cc.fill=HEAD; cc.border=BD; cc.alignment=CEN
r+=1
for k in ['木','火','土','金','水','弃权']:
    vals=[k]+[sum(1 for x in rows if (x[7] or '待核')==k and x[8]==e) for e in ['qieyun','post_qieyun','multi_source','third_source','待核']]
    vals.append(sum(vals[1:]))
    for j,v in enumerate(vals,1):
        cc=ws.cell(r,j,v); cc.font=F; cc.border=BD; cc.alignment=CEN
    r+=1
for j,w in enumerate([16,62,14,14,14,14,14],1): ws.column_dimensions[get_column_letter(j)].width=w

# ---------- 01 ----------
w1=wb.create_sheet('01 全量8105')
head=['序号','字','拼音','现代声母','中古声母','反切','韵书来源','五音','五行','证据等级','置信度','source_book','备注']
w1['A1']='8105 字音韵路取值（初稿 V2，待金标质检）'; w1['A1'].font=TITLE
for j,h in enumerate(head,1):
    cc=w1.cell(2,j,h); cc.font=FB; cc.fill=HEAD; cc.border=BD; cc.alignment=CEN
data=sorted(rows,key=lambda x:(x[1] or 'zzz',x[0]))
for i,x in enumerate(data,1):
    vals=[i,x[0],x[1],x[2],x[3],x[4],x[5],x[6],x[7] or '待核',x[8],x[9],x[10],x[11]]
    for j,v in enumerate(vals,1):
        cc=w1.cell(2+i,j,v); cc.font=F; cc.border=BD
        if j in (1,3,4,5,8,9,10,11): cc.alignment=CEN
w1.freeze_panes='C3'
for j,w in enumerate([6,6,12,10,14,30,22,12,8,14,8,10,44],1): w1.column_dimensions[get_column_letter(j)].width=w
w1.auto_filter.ref=f"A2:M{2+len(data)}"

# ---------- 02 ----------
w2=wb.create_sheet('02 待核{}'.format(miss))
h2=['序号','字','拼音','现代声母','待核原因','建议路径']
w2['A1']='待核 {} 字（集韵亦未收或形声链不成立）'.format(miss); w2['A1'].font=TITLE
w2['A2']='三类原因：①集韵未收＋形声声符不可用（声符未收广韵或跨桶）②集韵未收＋非形声结构（会意/包围/独体）③无结构数据。处置：查《玉篇》《类篇》或逐字人工；未定性前禁出分'
w2['A2'].font=Font(name='微软雅黑',size=9,italic=True); w2.merge_cells('A2:F2')
for j,h in enumerate(h2,1):
    cc=w2.cell(3,j,h); cc.font=FB; cc.fill=HEAD; cc.border=BD; cc.alignment=CEN
mt=[x for x in rows if x[8]=='待核']
for i,x in enumerate(sorted(mt,key=lambda y:(y[1] or 'zzz')),1):
    for j,v in enumerate([i,x[0],x[1],x[2],x[11],'①玉篇/类篇 ②人工核形声 ③pending_override'],1):
        cc=w2.cell(3+i,j,v); cc.font=F; cc.border=BD
w2.freeze_panes='A4'
for j,w in enumerate([6,6,12,10,30,36],1): w2.column_dimensions[get_column_letter(j)].width=w

# ---------- 03 ----------
w3=wb.create_sheet('03 多源{}'.format(ev['multi_source']))
h3=['序号','字','拼音','中古声母（各读）','反切','五行（主）','备注']
w3['A1']='多源 {} 字（中古兼两个部位，主读近似选择，待复核）'.format(ev['multi_source']); w3['A1'].font=TITLE
for j,h in enumerate(h3,1):
    cc=w3.cell(2,j,h); cc.font=FB; cc.fill=HEAD; cc.border=BD; cc.alignment=CEN
for i,x in enumerate(sorted([y for y in rows if y[8]=='multi_source'],key=lambda y:(y[1] or 'zzz')),1):
    for j,v in enumerate([i,x[0],x[1],x[3],x[4],x[7],x[11]],1):
        cc=w3.cell(2+i,j,v); cc.font=F; cc.border=BD
w3.freeze_panes='A3'
for j,w in enumerate([6,6,12,22,30,10,44],1): w3.column_dimensions[get_column_letter(j)].width=w

# ---------- 04 ----------
RAD={}
with open('/tmp/unihan/Unihan_IRGSources.txt',encoding='utf-8') as f:
    for line in f:
        if line.startswith('#') or not line.strip(): continue
        cp,key,val=line.rstrip('\n').split('\t')
        if key=='kRSUnicode': RAD[chr(int(cp[2:],16))]=int(val.split('.')[0].rstrip("'"))
G8105=[x[0] for x in rows]; stt={x[0]:x[8] for x in rows}
ITEMS=[('C01','月 / 肉月',[74,130]),('C02','阝左阜 / 阝右邑',[170,163]),('C03','口',[30]),
 ('C04','手（扌）',[64]),('C05','力',[19]),('C06','女',[38]),
 ('C07','宀 / 广 / 厂 / 穴 / 尸',[40,53,27,116,44]),('C08','門 / 戶',[169,63]),
 ('C09','示（礻）',[113]),('C10','馬',[187]),('C11','鳥 / 隹 / 羽',[196,172,124]),
 ('C12','虫',[142]),('C13','車 / 舟',[159,137]),('C20','口（与 C03 同一批字）',[30]),
 ('C21','纯笔画部首（一丨丿乙亅冂厶…）',[1,2,4,5,6,13,28]),
 ('C22','白 / 黑 / 赤 / 青 / 黃',[106,203,155,174,201]),('C23','音',[180]),('C24','玉 / 王',[96])]
w4=wb.create_sheet('04 争议影响面')
w4['A1']='21 条部首争议的影响面（8105 口径，非一级 3500）'; w4['A1'].font=TITLE
for j,h in enumerate(['编号','争议对象','涉及部首号','8105 内字数','其中已定性','其中待核','说明'],1):
    cc=w4.cell(2,j,h); cc.font=FB; cc.fill=HEAD; cc.border=BD; cc.alignment=CEN
rr=3
for code,name,rads in ITEMS:
    hits=[ch for ch in G8105 if RAD.get(ch) in rads]
    ok=sum(1 for ch in hits if stt.get(ch)!='待核')
    for j,v in enumerate([code,name,'/'.join(map(str,rads)),len(hits),ok,len(hits)-ok,'按 Unihan kRSUnicode 部首号统计'],1):
        cc=w4.cell(rr,j,v); cc.font=F; cc.border=BD
        if j in (1,3,4,5,6): cc.alignment=CEN
    rr+=1
rr+=1
w4.cell(rr,1,'声母类争议的影响面（按现代声母统计 8105 字）').font=SUB; rr+=1
for j,h in enumerate(['编号','争议对象','现代声母','8105 内字数','其中已定性','其中待核','说明'],1):
    cc=w4.cell(rr,j,h); cc.font=FB; cc.fill=HEAD; cc.border=BD; cc.alignment=CEN
rr+=1
for code,name,inis in [('C14','f 唇齿音','f'),('C15','n / l','n,l'),('C16','h','h'),('C17','j / q / x','j,q,x'),('C18','r','r')]:
    ss=inis.split(',')
    hits=[x for x in rows if x[2] in ss]
    ok=sum(1 for x in hits if x[8]!='待核')
    for j,v in enumerate([code,name,inis,len(hits),ok,len(hits)-ok,'中古声母分布见 01 页'],1):
        cc=w4.cell(rr,j,v); cc.font=F; cc.border=BD
        if j in (1,3,4,5,6): cc.alignment=CEN
    rr+=1
for j,w in enumerate([8,34,20,14,14,12,34],1): w4.column_dimensions[get_column_letter(j)].width=w

# ---------- 05 本轮补定明细 ----------
w5=wb.create_sheet('05 补集韵与形声')
w5['A1']='本轮补定明细（集韵 {} 字 / 形声降级 {} 字）'.format(jy,xs); w5['A1'].font=TITLE
for j,h in enumerate(['序号','字','拼音','补定路径','中古声母','反切','五行','证据等级','置信度','来源/声符','备注'],1):
    cc=w5.cell(2,j,h); cc.font=FB; cc.fill=HEAD; cc.border=BD; cc.alignment=CEN
add=[x for x in rows if x[11].startswith('补集韵') or x[11].startswith('集韵多读') or x[11].startswith('形声降级')]
for i,x in enumerate(sorted(add,key=lambda y:(y[11][:4],y[1] or 'zzz')),1):
    path='集韵（qieyun）' if x[11].startswith(('补集韵','集韵多读')) else '形声降级（post_qieyun）'
    src='集韵'
    if '（声符' in x[4]:
        try: src=x[4].split('（声符')[1].rstrip('）').split('，')[0]
        except Exception: src='声符'
    for j,v in enumerate([i,x[0],x[1],path,x[3],x[4],x[7],x[8],x[9],src,x[11]],1):
        cc=w5.cell(2+i,j,v); cc.font=F; cc.border=BD
w5.freeze_panes='C3'
for j,w in enumerate([6,6,12,20,14,34,8,14,8,12,44],1): w5.column_dimensions[get_column_letter(j)].width=w

wb.save('字五行_8105字音韵路初稿_V2.xlsx')
print('saved',tot,cov,miss,dict(c),dict(ev),'集韵',jy,'形声',xs)
