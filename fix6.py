# -*- coding: utf-8 -*-
import csv,json,collections
QY='/tmp/qy/韻書/廣韻.csv'
ZA=collections.defaultdict(collections.Counter)
with open(QY,encoding='utf-8-sig') as f:
    for r in csv.DictReader(f):
        dw=(r['音韻地位'] or '').strip(); z=(r['字頭'] or '').strip()
        if not dw: continue
        for chx in z.replace('〈',' ').replace('〉',' ').split():
            if len(chx)==1: ZA[chx][dw[0]]+=1
VAR={'歴':'歷','郞':'郎','虚':'虛','硏':'研'}
G={'木':set('見溪羣群疑'),'土':set('影曉晓匣云以喻'),
   '金':set('精清從从心邪莊初崇生俟章昌船書书禅禪常日'),'火':set('端透定泥知徹彻澄娘孃來来'),
   '水':set('幫滂並并明非敷奉微')}
M={p:v for v,s in G.items() for p in s}
JIAO={'木':'角·牙','土':'宫·喉','金':'商·齿','火':'徵·舌','水':'羽·唇'}
rows=json.load(open('yy_rows.json')); n=0
for r in rows:
    if r[8]!='待核' or not r[11].startswith('集韵有反切但上字无从判定'): continue
    fq=r[11].split('：',1)[1].split('/')[0]
    up=VAR.get(fq[0],fq[0])
    if up not in ZA: continue
    sm=ZA[up].most_common(1)[0][0]; v=M.get(sm)
    if not v: continue
    r[3]=sm; r[4]=fq+'（'+sm+'）'; r[5]='集韵'; r[6]=JIAO[v]; r[7]=v
    r[8]='qieyun'; r[9]='high'; r[10]='集韵'
    r[11]='补集韵（上字异体'+fq[0]+'→'+up+'回查）'
    n+=1
json.dump(rows,open('yy_rows.json','w'),ensure_ascii=False)
st=collections.Counter(r[8] for r in rows)
print('补',n, dict(st))
