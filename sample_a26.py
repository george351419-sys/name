# -*- coding: utf-8 -*-
"""A26：对 347 个形声降级字做 40 字分层抽检（三类风险＋基线）。"""
import json,csv,re,collections,random
# 廣韻 字頭 → 声母集合
Z={}
with open('work/qy/guangyun.csv',encoding='utf-8') as f:
    for row in csv.DictReader(f):
        sm=(row['音韻地位'] or '')[:1]; t=(row['字頭'] or '').strip()
        if not sm or not t: continue
        for ch in re.sub(r'[〈〉()]','',t):
            Z.setdefault(ch,set()).add(sm)
G={'木':set('見溪群疑'),'土':set('影曉匣云以喻'),
   '金':set('精清從心邪莊初崇生俟章昌船書禅日'),'火':set('端透定泥知徹澄娘來'),'水':set('幫滂並明非敷奉微')}
M={p:v for v,s in G.items() for p in s}
ELEM=set('氢氦锂铍硼碳氮氧氟氖钠镁铝硅磷硫氯氩钾钙钪钛钒铬锰铁钴镍铜锌镓锗砷硒溴氪铷锶钇锆铌钼锝钌铑钯银镉铟锡锑碲碘氙铯钡镧铈镨钕钷钐铕钆铽镝钬铒铥镱镥铪钽钨铼锇铱铂汞铊铅铋钋砹氡钫镭锕钍镤铀镎钚镅锔锫锎锿镄钔锘铹'
 '烃烷烯炔酐醛酮酚醚酯胺腈肟肼胂膦砜卟吩嘧啶嘌呤呋喃吡咯咪唑噻唑')
KOKUJI=set('働込峠畑辻榊凪雫咲噺鰯鱇麿粂杣枠栃匂塀塁畠嶋'
 '腺膵膝鳩')
rows=json.load(open('yy_rows_v22.json'))
xs=[r for r in rows if r[11].startswith('形声降级')]
def bucket(sset): return {M[s] for s in sset if s in M}
cls=collections.defaultdict(list)
for r in xs:
    ch=r[0]; m=re.search(r'声符([^\s（）]+)',r[4]+r[11])
    sf=m.group(1) if m else None
    sset=Z.get(sf,set()) if sf else set()
    bs=bucket(sset)
    if ch in ELEM: cls['R1'].append((ch,sf,'元素/近代造字'))
    elif ch in KOKUJI: cls['R3'].append((ch,sf,'和制汉字'))
    elif not sset: cls['R3'].append((ch,sf,'声符廣韻未收·链不可验'))
    elif len(bs)>=2: cls['R2'].append((ch,sf,'声符跨桶：'+'/'.join(sorted(bs))))
    else: cls['R0'].append((ch,sf,'同桶基线'))
print({k:len(v) for k,v in cls.items()})
# 抽检配额
QUOTA={'R1':10,'R2':14,'R3':8,'R0':8}
random.seed(20261219)
pick=[]
for k,q in QUOTA.items():
    pool=sorted(cls[k]); random.shuffle(pool); pick+= [(k,)+p for p in pool[:q]]
while len(pick)<40:  # 不足时用 R0 补
    extra=[p for p in sorted(cls['R0']) if p not in [(x[1],x[2],x[3]) for x in pick]]
    if not extra: break
    random.shuffle(extra); pick.append(('R0',)+extra[0])
json.dump(pick,open('work/a26_sample.json','w'),ensure_ascii=False)
for p in pick: print(p)
