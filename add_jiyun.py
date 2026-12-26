# -*- coding: utf-8 -*-
import csv,json,collections
QY='/tmp/qy/韻書/廣韻.csv'
# 广韵：反切上字→声母
UP=collections.defaultdict(collections.Counter)
with open(QY,encoding='utf-8-sig') as f:
    for r in csv.DictReader(f):
        dw=(r['音韻地位'] or '').strip(); fq=(r['反切'] or '').strip()
        if not dw or len(dw)<1 or not fq: continue
        up=fq[0]
        if len(fq)>=2: UP[up][dw[0]]+=1
G={'木':set('見溪羣群疑'),'土':set('影曉晓匣云以喻'),
   '金':set('精清從从心邪莊初崇生俟章昌船書书禅禪常日'),'火':set('端透定泥知徹彻澄娘孃來来'),
   '水':set('幫滂並并明非敷奉微')}
M={p:v for v,s in G.items() for p in s}
JIAO={'木':'角·牙','土':'宫·喉','金':'商·齿','火':'徵·舌','水':'羽·唇'}

mdx=json.load(open('jy_mdx.json'))
kc=json.load(open('jy_cache.json'))
kb=json.load(open('jy_cache2.json'))
fqmap=collections.defaultdict(list)   # ch -> [(反切, 来源)]
for ch,v in mdx.items():
    for fq in v:
        if fq: fqmap[ch].append((fq.replace('切','')[:2] if len(fq)>=2 else fq,'集韵'))
for src in (kc,kb):
    for ch,v in src.items():
        fq=v.get('fq')
        if fq: fqmap[ch].append((fq,'集韵（康熙引）'))

rows=json.load(open('yy_rows.json'))
stat=collections.Counter(); changed=0; details=collections.Counter()
for r in rows:
    if r[8]!='待核': continue
    ch=r[0]
    cands=fqmap.get(ch)
    if not cands: stat['集韵无字头']+=1; continue
    sms=[]; used=[]; miss=[]
    for fq,src in cands:
        up=fq[0]
        if up in UP:
            sm=UP[up].most_common(1)[0][0]
            if sm not in sms: sms.append(sm)
            used.append((fq,sm,src))
        else:
            miss.append((fq,src))
    if not sms:
        stat['上字无映射']+=1; r[11]='集韵有反切但上字无从判定：'+'/'.join(x[0] for x in miss); continue
    ks=[]
    for s0 in sms:
        v=M.get(s0)
        if v and v not in ks: ks.append(v)
    if not ks: stat['声母未入表']+=1; continue
    fqs='/'.join(sorted({f'{u[0]}（{u[1]}）' for u in used}))
    if len(ks)==1:
        k=ks[0]
        r[3]='/'.join(sms); r[4]=fqs; r[5]='集韵'; r[6]=JIAO[k]; r[7]=k
        r[8]='qieyun'; r[9]='high'; r[10]='集韵'
        r[11]='补集韵：'+('；'.join(sorted({u[2] for u in used})))+('；另有无从判定反切'+str(len(miss)) if miss else '')
        stat['集韵补齐-单值']+=1; changed+=1
    else:
        # 多读跨桶：保守给 multi_source/mid，主取按同 V1 口径
        DEF={'b':'水','p':'水','m':'水','f':'土','d':'火','t':'火','n':'土','l':'火','g':'木','k':'木','h':'土',
             'j':'木','q':'木','x':'木','zh':'金','ch':'金','sh':'金','r':'金','z':'金','c':'金','s':'金','y':'土','w':'土','':'土'}
        d=DEF.get(r[2],'土'); prim=d if d in ks else ks[0]
        r[3]='/'.join(sms); r[4]=fqs; r[5]='集韵'; r[6]=JIAO[prim]; r[7]=prim
        r[8]='multi_source'; r[9]='mid'; r[10]='集韵'
        r[11]='集韵多读跨桶：'+'+'.join(ks)+'；主取'+prim+'（按现代声母近似，待复核）'
        stat['集韵补齐-多源']+=1; changed+=1
json.dump(rows,open('yy_rows.json','w'),ensure_ascii=False)
for k,v in stat.most_common(): print(k,v)
print('本轮新定',changed)
