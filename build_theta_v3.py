# -*- coding: utf-8 -*-
import json, math, collections
from copy import copy
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
import gen_v2_fix as g

OUT="/home/user/Doubao/chats/38461192043542018/字五行_jqx尖团θ测算_V3.xlsx"
OLD="/home/user/Doubao/chats/38461192043542018/字五行_jqx尖团θ测算_V1.xlsx"
PAL={"title":"3370FF","sub":"133C9A","head":"E1EAFF","line":"B8C7D9","note":"F5F7FA"}
LINE=Side(style="thin",color=PAL["line"])
OK=PatternFill("solid",fgColor="E9F7EF"); WARN=PatternFill("solid",fgColor="FFF2CC"); GREY=PatternFill("solid",fgColor="F5F7FA")
F="微软雅黑"

def head(ws,row,cols,widths):
    for i,h in enumerate(cols,1):
        c=ws.cell(row,i,h); c.fill=PatternFill("solid",fgColor=PAL["head"])
        c.font=Font(name=F,bold=True,color=PAL["sub"],size=10)
        c.alignment=Alignment(horizontal="center",vertical="center",wrap_text=True)
        b=copy(c.border); b.bottom=LINE; c.border=b
    for i,wd in enumerate(widths,1):
        ws.column_dimensions[get_column_letter(i)].width=wd

def banner(ws,title,sub,ncol):
    last=get_column_letter(ncol); ws.merge_cells(f"A1:{last}1")
    c=ws["A1"]; c.value=title; c.fill=PatternFill("solid",fgColor=PAL["title"])
    c.font=Font(name=F,bold=True,color="FFFFFF",size=13)
    c.alignment=Alignment(horizontal="left",vertical="center",indent=1); ws.row_dimensions[1].height=30
    if sub:
        ws.merge_cells(f"A2:{last}2"); s=ws["A2"]; s.value=sub
        s.font=Font(name=F,color="6B7280",size=9)
        s.alignment=Alignment(horizontal="left",vertical="center",wrap_text=True,indent=1)
        ws.row_dimensions[2].height=20

wb=Workbook()
# ===== 00 =====
ws=wb.active; ws.title="00 结论"
for col,wd in zip("ABCDEF",[34,12,12,12,12,44]): ws.column_dimensions[col].width=wd
banner(ws,"j/q/x 尖团 θ 测算 V3 · 结论页","相对 V2：溴按读音归土、踅／瞧升为反切实证、多源单列不再整组计入非金、疑母归木；θ 改为严格／上界两值。",6)
r=4
SEC=("一、","二、","三、","四、","五、","六、")
HDR=("口径","版本","做法","组别")
r=4
for row in g.r00:
    if not any(str(x).strip() for x in row):
        r+=1; continue
    a=row[0]
    if str(a).startswith(SEC):
        c=ws.cell(r,1,a); c.font=Font(name=F,bold=True,size=11,color=PAL["sub"]); r+=1; continue
    if str(a) in HDR:
        head(ws,r,[str(x) for x in row],[34,12,12,12,12,44]); r+=1; continue
    if str(a).startswith("合计") or row[1]=="" and len(str(a))>40:
        ws.merge_cells(start_row=r,start_column=1,end_row=r,end_column=6)
        c=ws.cell(r,1,a); c.font=Font(name=F,size=9,color="6B7280")
        c.alignment=Alignment(vertical="center",wrap_text=True,indent=1)
        ws.row_dimensions[r].height=max(20,math.ceil(len(str(a))/62)*14+10); r+=1; continue
    if len(str(a))<=12 and row[2]=="" and len(str(row[1]))>30:
        a1=ws.cell(r,1,a); a1.font=Font(name=F,bold=True,size=10,color=PAL["sub"])
        a1.alignment=Alignment(vertical="top",wrap_text=True,indent=1); a1.fill=GREY
        ws.merge_cells(start_row=r,start_column=2,end_row=r,end_column=6)
        b=ws.cell(r,2,row[1]); b.font=Font(name=F,size=10)
        b.alignment=Alignment(vertical="top",wrap_text=True,indent=1); b.fill=GREY
        ws.row_dimensions[r].height=max(28,math.ceil(len(str(row[1]))/82)*15+12); r+=1; continue
    # 普通数据行
    for i,v in enumerate(row[:6],1):
        c=ws.cell(r,i,v if v!="" else None)
        c.font=Font(name=F,size=10,bold=(i==1))
        if isinstance(v,float): c.number_format='0.0%'
        c.alignment=Alignment(horizontal="center" if i>1 else "left",vertical="center",wrap_text=True,indent=0 if i>1 else 1)
    if row[0].startswith("按字覆盖"):
        for i in range(1,7): ws.cell(r,i).fill=OK
    ws.row_dimensions[r].height=24; r+=1

# ===== 01 =====
w1=wb.create_sheet("01 θ计算")
head(w1,3,["项目","数值","说明","",""], [24,14,60,6,6])
banner(w1,"01｜θ 逐项（36 字归位后）","严格值只算单源木土火；上界把 32 个多源字全算非金。",5)
r=4
for row in g.r01:
    a=w1.cell(r,1,row[0]); a.font=Font(name=F,size=10,bold=row[0].startswith("θ"))
    a.alignment=Alignment(vertical="center",indent=1)
    b=w1.cell(r,2,row[1]); b.font=Font(name=F,size=10,bold=row[0].startswith("θ"))
    b.alignment=Alignment(horizontal="center",vertical="center")
    b.number_format='0.0%' if isinstance(row[1],float) else '#,##0'
    if row[0].startswith("θ"): b.fill=OK
    w1.merge_cells(start_row=r,start_column=3,end_row=r,end_column=5)
    n=w1.cell(r,3,row[2]); n.font=Font(name=F,size=9,color="6B7280")
    n.alignment=Alignment(vertical="center",wrap_text=True,indent=1)
    w1.row_dimensions[r].height=24; r+=1

# ===== 02 =====
w2=wb.create_sheet("02 jqx子集633")
banner(w2,"02｜j/q/x 子集 633 字（原始证据 + 36 字裁定后归属）","E 列＝V1 原归属（原样保留便于追溯）；G 列＝36 字归位后的值。F 列＝jieba 单字词频。",7)
head(w2,3,["字","拼音","声母","中古声母","V1 原归属","词频","裁定后归属"],[8,12,8,14,12,12,14])
r=4
for x in g.R:
    for i,v in enumerate([x['z'],x['py'],x['ini'],x['sm'],x['e'],x['f']],1):
        c=w2.cell(r,i,v); c.font=Font(name=F,size=10)
        c.alignment=Alignment(horizontal="right" if i==6 else "center")
        if i==6: c.number_format='#,##0'
    if x['z'] in g.FREE:
        v=g.FREE[x['z']] or "弃权"
        c=w2.cell(r,7,v); c.font=Font(name=F,size=10,bold=True)
        c.alignment=Alignment(horizontal="center"); c.fill=OK if v!="弃权" else WARN
    r+=1

# ===== 03 =====
w3=wb.create_sheet("03 36字裁定")
banner(w3,"03｜36 字四组处置（V3：踅／瞧升等，溴归土）","V1 的「32 字」口径作废。异体 10＋后起 13＋字书实证 2＋第三源 7＋多源 4＝36。",9)
head(w3,3,["字","拼音","组别","中古声母","证据类型","置信度","归属","词频","处置"],[8,12,10,30,30,8,10,10,20])
r=4
for row in g.r03:
    if str(row[0]).startswith("小计"):
        w3.merge_cells(start_row=r,start_column=1,end_row=r,end_column=9)
        c=w3.cell(r,1,row[0]); c.font=Font(name=F,size=9,color="6B7280")
        c.alignment=Alignment(vertical="center",wrap_text=True,indent=1); w3.row_dimensions[r].height=30; r+=1; continue
    for i,v in enumerate(row,1):
        c=w3.cell(r,i,v); c.font=Font(name=F,size=10)
        c.alignment=Alignment(horizontal="right" if i==8 else ("left" if i in (4,5,9) else "center"),wrap_text=True,
                              indent=1 if i in (4,5,9) else 0)
        if i==8: c.number_format='#,##0'
    if row[5]=="低": w3.cell(r,6).fill=WARN
    c=w3.cell(r,7); c.fill=OK if row[6]!="弃权" else WARN
    r+=1

# ===== 04 =====
old=load_workbook(OLD)["04 字表底座3500"]
w4=wb.create_sheet("04 字表底座3500")
banner(w4,"04｜3500 常用字表底座（标注用）","全量标注的输入底表；jqx 标记为是的行即 02 页 633 字的来源。",6)
head(w4,3,["字","拼音","声母","是否jqx","中古声母","尖团归属"],[8,12,8,10,12,14])
r=4
for row in old.iter_rows(min_row=4,max_row=old.max_row,max_col=6,values_only=True):
    if not row[0]: continue
    for i,v in enumerate(row,1):
        c=w4.cell(r,i,v); c.font=Font(name=F,size=10)
        c.alignment=Alignment(horizontal="center")
    r+=1
for s in wb: s.sheet_view.showGridLines=False
wb.save(OUT); print("saved",OUT)
