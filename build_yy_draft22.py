# -*- coding: utf-8 -*-
import json, collections, csv as _csv
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

rows=json.load(open('yy_rows_v22.json'))
F=Font(name='微软雅黑',size=10); FB=Font(name='微软雅黑',size=10,bold=True)
TITLE=Font(name='微软雅黑',size=14,bold=True,color='3370FF')
SUB=Font(name='微软雅黑',size=11,bold=True,color='133C9A')
HEAD=PatternFill('solid',fgColor='E1EAFF'); LINE=Side(style='thin',color='B8C7D9')
BD=Border(left=LINE,right=LINE,top=LINE,bottom=LINE); CEN=Alignment(horizontal='center',vertical='center')
wb=Workbook()

c=collections.Counter(r[7] or '待核' for r in rows); ev=collections.Counter(r[8] for r in rows)
tot=len(rows); miss=ev['待核']; cov=tot-miss
jy=sum(1 for r in rows if r[11].startswith('补集韵') or r[11].startswith('集韵多读'))
det=json.load(open('work/yupian_detail.json'))
bu=sum(1 for d in det if d[3]=='补源')
buA=sum(1 for d in det if d[3]=='补源' and d[7]=='qieyun')
src_miss=sum(1 for d in det if d[9]=='韵书／字书皆无')
src_late=sum(1 for d in det if d[9].startswith('仅明清'))
src_zhi=sum(1 for d in det if d[9]=='仅直音')
xs=sum(1 for r in rows if r[11].startswith('形声降级'))

# ---------- 00 ----------
ws=wb.active; ws.title='00 说明与统计'
ws['A1']='8105 字音韵路批量初稿（V2.2·补《集韵》＋裁定落地＋《玉篇》《类篇》补源）'; ws['A1'].font=TITLE
info=[
 ['口径','按 PRD V2.9.5 §8.2.3／§8.2.4：三层取值＋证据等级；high 只由 evidence_type=qieyun 给；j/q/x 子集 633 字沿用 θ 表已核结论'],
 ['本轮新增','①补《集韵》：直接补定 {} 字（qieyun/high，其中 {} 字跨桶转 multi_source）；②对集韵未收者做形声降级 {} 字（post_qieyun/mid）；待核由 931 压到 {}'.format(jy,12,xs,miss)],
 ['集韵取数','《集韵》全文本经 mdict 解析（57,984 条音切）＋汉典康熙字典所引《集韻》反切交叉；反切上字→声母用《廣韻》自身「反切上字→音韻地位声母」映射回推（集韵不标声母）'],
 ['形声判定','IDS（cjkvi-ids）取一级左右/上下分件 → 声符须与本字同声母（优先全同音）→ 声符取《廣韻》反切 → 声符多读跨桶则不降级；仅作 mid，不进 high'],
 ['数据源','《廣韻》nk2028/qieyun-data／《集韵》集韻.mdx（leimaau/dict-store）＋汉典康熙引文／拼音 mozillazg/pinyin-data／繁简 OpenCC STCharacters／异体 Unihan_Variants／结构 cjkvi-ids'],
 ['声母→五行','見溪羣疑＝木（角·牙）；影曉匣云以＝土（宫·喉）；精清從心邪＋莊初崇生俟＋章昌船書禪常＋日＝金（商·齿）；端透定泥知徹澄娘來＝火（徵·舌）；幫滂並明非敷奉微＝水（羽·唇）'],
 ['覆盖','已定性 {}/{}＝{:.2%}；待核 {} 字'.format(cov,tot,cov/tot,miss)],
 ['证据等级分布','qieyun {}（high）／post_qieyun {}（mid）／multi_source {}（mid）／third_source {}（弃权）／待核 {}'.format(ev['qieyun'],ev['post_qieyun'],ev['multi_source'],ev['third_source'],ev['待核'])],
 ['五行分布','木 {}／火 {}／土 {}／金 {}／水 {}／弃权 {}／待核 {}'.format(c['木'],c['火'],c['土'],c['金'],c['水'],c['弃权'],miss)],
 ['本轮裁定落地（V2.1）','①A1 饷（書母·式亮切）由第三源弃权改判金——書母属正齿章组、商音金，记 qieyun／high；`third_source` 定义删「書」，第三源 7→6、字书实证 5→6（合计仍 36）。②A25 献（心/曉）、碱（清/見）原误按 j/q/x 默认行落木，已按本字中古来源改金（D-82①）。③A26—A28 登记 D-82：形声抽检须覆盖三类风险、补源后 pending 禁出分、源缺与判不出分列。④纤（心/精/溪）经核同桶成立，按用户裁定保留 multi_source 不动'],
 ['本轮补源（A27）','按 D-82③ 跑第二轮：汉典康熙引文抽《玉篇》《類篇》《說文》《唐韻》《廣韻》《集韻》《龍龕》反切 → 上字回推声母。215 字中补定 {} 字（其中 {} 字落 qieyun／high）；仍待核 {} 字按 A28 分列：源缺 {}／仅明清字书有音 {}／仅直音 {}'.format(bu,buA,miss,src_miss,src_late,src_zhi)],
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
w3['A1']='多源 {} 字（中古兼两个部位；主读须按本字中古来源定，禁用声母表默认兜底——D-82①；献/碱 已由木改正为金）'.format(ev['multi_source']); w3['A1'].font=TITLE
for j,h in enumerate(h3,1):
    cc=w3.cell(2,j,h); cc.font=FB; cc.fill=HEAD; cc.border=BD; cc.alignment=CEN
for i,x in enumerate(sorted([y for y in rows if y[8]=='multi_source'],key=lambda y:(y[1] or 'zzz')),1):
    for j,v in enumerate([i,x[0],x[1],x[3],x[4],x[7],x[11]],1):
        cc=w3.cell(2+i,j,v); cc.font=F; cc.border=BD
w3.freeze_panes='A3'
for j,w in enumerate([6,6,12,22,30,10,44],1): w3.column_dimensions[get_column_letter(j)].width=w

# ---------- 04（沿用 V2 已算好的影响面：kRSUnicode 统计与裁定无关，/tmp 已清） ----------
import os
w4=wb.create_sheet('04 争议影响面')
if os.path.exists('/tmp/unihan/Unihan_IRGSources.txt'):
    exec(open('_rad_block.py',encoding='utf-8').read())
else:
    from openpyxl import load_workbook
    src=load_workbook('字五行_8105字音韵路初稿_V2.xlsx')['04 争议影响面']
    for row in src.iter_rows(min_row=1,max_row=src.max_row,max_col=7):
        for cc in row:
            v=cc.value
            if v is None: continue
            n=w4.cell(cc.row,cc.column,v); n.font=FB if cc.row==1 else F
            n.border=BD
            if cc.row==1: n.fill=HEAD; n.alignment=CEN
            elif isinstance(v,(int,float)): n.alignment=CEN
    w4['A1'].font=TITLE
    w4['A1']='21 条部首争议的影响面（8105 口径，非一级 3500）'
    for j,w in enumerate([8,34,20,14,14,12,34],1): w4.column_dimensions[get_column_letter(j)].width=w

# ---------- 06 补源明细 ----------
w6=wb.create_sheet('06 玉篇类篇补源')
w6['A1']='《玉篇》《类篇》补源明细（215 字，补定 {} / 仍待核 {}）'.format(bu,miss); w6['A1'].font=TITLE
for j,h in enumerate(['序号','字','拼音','原待核原因','补源结论','反切','上字声母','五行','证据等级','置信度','仍缺分类'],1):
    cc=w6.cell(2,j,h); cc.font=FB; cc.fill=HEAD; cc.border=BD; cc.alignment=CEN
for i,row in enumerate(det,1):
    for j,v in enumerate([i]+row,1):
        cc=w6.cell(2+i,j,v); cc.font=F; cc.border=BD
w6.freeze_panes='C3'
for j,w in enumerate([6,6,12,30,12,22,10,8,14,8,26],1): w6.column_dimensions[get_column_letter(j)].width=w

# ---------- 07 A26 抽检40 ----------
w7=wb.create_sheet('07 A26抽检40')
w7['A1']='A26 形声降级 40 字分层抽检（347 字中抽 40）'; w7['A1'].font=TITLE
w7['A2']='分层：R1 音译／近代造字 20（总体 54 字，过采样）＋R0 同桶基线 20（总体 293 字，等概随机）。R2 声符跨桶、R3 跨语言链在 347 字内可用样本为 0——准入时已用「声符不跨桶＋声符须有广韵反切」过滤，这两类风险改用反向抽检验证过滤有效性（见 00 页）。seed=20261219'
w7['A2'].font=Font(name='微软雅黑',size=9,italic=True); w7.merge_cells('A2:H2')
for j,h in enumerate(['分层','字','拼音','声符','声符《广韵》反切（声母）','五行','备注','抽检结论'],1):
    cc=w7.cell(3,j,h); cc.font=FB; cc.fill=HEAD; cc.border=BD; cc.alignment=CEN
_a26=json.load(open('work/a26_40.json'))
for i,o in enumerate(_a26,1):
    for j,v in enumerate([o[0],o[1],o[2],o[3],o[4],o[6],o[7],''],1):
        cc=w7.cell(3+i,j,v); cc.font=F; cc.border=BD
w7.freeze_panes='C4'
for j,w in enumerate([8,6,12,8,34,8,26,20],1): w7.column_dimensions[get_column_letter(j)].width=w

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

wb.save('字五行_8105字音韵路初稿_V2.2.xlsx')
print('saved',tot,cov,miss,dict(c),dict(ev),'集韵',jy,'形声',xs)
