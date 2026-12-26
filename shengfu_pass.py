# -*- coding: utf-8 -*-
import csv,json,collections,re
QY='/tmp/qy/韻書/廣韻.csv'
qy=collections.defaultdict(list)
with open(QY,encoding='utf-8-sig') as f:
    for r in csv.DictReader(f):
        dw=(r['音韻地位'] or '').strip(); fq=(r['反切'] or '').strip(); z=(r['字頭'] or '').strip()
        if not dw: continue
        for chx in z.replace('〈',' ').replace('〉',' ').split():
            if len(chx)==1: qy[chx].append((dw[0],fq))
G={'木':set('見溪羣群疑'),'土':set('影曉晓匣云以喻'),
   '金':set('精清從从心邪莊初崇生俟章昌船書书禅禪常日'),'火':set('端透定泥知徹彻澄娘孃來来'),
   '水':set('幫滂並并明非敷奉微')}
M={p:v for v,s in G.items() for p in s}
JIAO={'木':'角·牙','土':'宫·喉','金':'商·齿','火':'徵·舌','水':'羽·唇'}
DEF={'b':'水','p':'水','m':'水','f':'土','d':'火','t':'火','n':'土','l':'火','g':'木','k':'木','h':'土',
     'j':'木','q':'木','x':'木','zh':'金','ch':'金','sh':'金','r':'金','z':'金','c':'金','s':'金','y':'土','w':'土','':'土'}
def ini(p):
    p=p.strip().lower().replace('ü','v')
    for k in ('zh','ch','sh'):
        if p.startswith(k): return k
    return p[0] if p and p[0].isalpha() else ''
ids={}
for line in open('/tmp/ids.txt',encoding='utf-8'):
    if line.startswith('#') or '\t' not in line: continue
    parts=line.rstrip('\n').split('\t')
    if len(parts)>=3: ids[parts[1]]=parts[2]
COMP=re.compile(r'^[⿰⿱⿲⿳](.)(.)$')
PYW=json.load(open('py_all.json'))
ST={}
for line in open('/tmp/oc/data/dictionary/STCharacters.txt',encoding='utf-8'):
    if line.startswith('#') or not line.strip(): continue
    k,v=line.rstrip('\n').split('\t'); ST[k]=v.split()
VAR={}
for line in open('/tmp/unihan/Unihan_Variants.txt',encoding='utf-8'):
    if line.startswith('#') or not line.strip(): continue
    cp,key,val=line.rstrip('\n').split('\t')
    if key in ('kSemanticVariant','kZVariant'):
        VAR.setdefault(chr(int(cp[2:],16)),[]).extend(t.split('<')[0] for t in val.split() if not t.startswith('U+'))
def look(c):
    for x in [c]+ST.get(c,[])+VAR.get(c,[]):
        if x in qy: return x
    return None
rows=json.load(open('yy_rows.json'))
for r in rows:
    if r[8]=='post_qieyun' and r[11].startswith('形声降级'):
        r[3]='';r[4]='';r[5]='';r[6]='—';r[7]='待核';r[8]='待核';r[9]='—';r[10]='';r[11]='韵书未收'
stat=collections.Counter(); n=0
for r in rows:
    if r[8]!='待核': continue
    ch=r[0]; s=ids.get(ch)
    if not s: stat['无IDS']+=1; continue
    m=COMP.match(s)
    if not m: stat['IDS非左右上下']+=1; continue
    cands=[c for c in m.groups() if len(c)==1 and '\u4e00'<=c<='\u9fff']
    if len(cands)<1: stat['分件不可用']+=1; continue
    ci=ini(r[1]); cpy=r[1]
    best=None; conflict=set()
    for c in cands:
        cq=look(c)
        if not cq: continue
        cp=PYW.get(c) or PYW.get(cq)
        if not cp: continue
        cp=cp.replace('ü','v')
        # 严格：声符与本字同声母（优先全同音）
        if cp==cpy: rank=2
        elif ini(cp)==ci: rank=1
        else: continue
        sms=sorted({x[0] for x in qy[cq] if M.get(x[0])})
        if not sms: continue
        ks=[]
        for s0 in sms:
            v=M[s0]
            if v not in ks: ks.append(v)
        if len(ks)>1:
            conflict.add('/'.join(ks)); continue
        fqs='/'.join(sorted({x[1] for x in qy[cq] if x[1]}))
        if best is None or rank>best[5]: best=(cq,sms[0],ks[0],fqs,cp,rank)
    if best and not conflict:
        c,sm,k,fqs,cp,rank=best
        r[3]=sm; r[4]=fqs+'（'+sm+'，声符'+c+'）'; r[5]='广韵（声符）'; r[6]=JIAO[k]; r[7]=k
        r[8]='post_qieyun'; r[9]='mid'; r[10]='广韵'
        r[11]='形声降级：声符'+c+'（广韵反切'+fqs+'）与字音同声母类，声符不跨桶'
        n+=1; stat['形声补齐']+=1
    elif best and conflict:
        stat['声符跨桶/歧义']+=1
    else: stat['声符不可用']+=1
json.dump(rows,open('yy_rows.json','w'),ensure_ascii=False)
for k,v in stat.most_common(): print(k,v)
print('新增',n)
