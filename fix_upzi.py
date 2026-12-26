# -*- coding: utf-8 -*-
import csv,json,collections
QY='/tmp/qy/韻書/廣韻.csv'
UP=collections.defaultdict(collections.Counter)
ZI=collections.defaultdict(collections.Counter)
with open(QY,encoding='utf-8-sig') as f:
    for r in csv.DictReader(f):
        dw=(r['音韻地位'] or '').strip(); fq=(r['反切'] or '').strip()
        if not dw: continue
        if fq: UP[fq[0]][dw[0]]+=1
        z=(r['字頭'] or '').strip()
        for chx in z.replace('〈',' ').replace('〉',' ').split():
            if len(chx)==1: ZI[chx][dw[0]]+=1
G={'木':set('見溪羣群疑'),'土':set('影曉晓匣云以喻'),
   '金':set('精清從从心邪莊初崇生俟章昌船書书禅禪常日'),'火':set('端透定泥知徹彻澄娘孃來来'),
   '水':set('幫滂並并明非敷奉微')}
M={p:v for v,s in G.items() for p in s}
JIAO={'木':'角·牙','土':'宫·喉','金':'商·齿','火':'徵·舌','水':'羽·唇'}
rows=json.load(open('yy_rows.json'))
n=0; fail=[]
for r in rows:
    if r[8]!='待核' or not r[11].startswith('集韵有反切但上字无从判定'): continue
    fq=r[11].split('：',1)[1].split('/')[0]
    up=fq[0]
    sm=None
    if up in UP: sm=UP[up].most_common(1)[0][0]
    elif up in ZI: sm=ZI[up].most_common(1)[0][0]
    if not sm: fail.append((r[0],fq)); continue
    v=M.get(sm)
    if not v: fail.append((r[0],fq,sm)); continue
    r[3]=sm; r[4]=fq+'（'+sm+'）'; r[5]='集韵'; r[6]=JIAO[v]; r[7]=v
    r[8]='qieyun'; r[9]='high'; r[10]='集韵'
    r[11]='补集韵（上字经广韵字头回查）'
    n+=1
json.dump(rows,open('yy_rows.json','w'),ensure_ascii=False)
print('回查补齐',n,'仍失败',len(fail),fail[:10])
