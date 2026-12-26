# -*- coding: utf-8 -*-
import re,json,collections
from mdict_utils.base.readmdict import MDX
m=MDX('/tmp/jiyun.mdx')
FQ=re.compile(r'反切：</span>([\u4e00-\u9fff]{1,2})')
HEAD=re.compile(r'【([^】]{1,4})】')
D=collections.defaultdict(list)
bad=0
for k,v in m.items():
    kk=k.decode('utf-8','ignore')
    try: vv=v.decode('utf-8','ignore')
    except Exception: bad+=1; continue
    h=HEAD.search(vv)
    head=h.group(1) if h else kk
    if head=='□' or '□' in head: head=kk
    f=FQ.search(vv)
    fq=f.group(1) if f else None
    if not fq:
        f2=re.search(r'([\u4e00-\u9fff]{1,2})切',vv)
        fq=f2.group(1) if f2 else None
    D[head].append(fq)
print('字头数',len(D),'总条',sum(len(v) for v in D.values()))
json.dump({k:v for k,v in D.items()},open('jy_mdx.json','w'),ensure_ascii=False)
rows=json.load(open('yy_rows.json'))
todo=[r[0] for r in rows if r[8]=='待核']
hit=[c for c in todo if c in D]
print('待核931中集韵有字头:',len(hit))
multi=[c for c in hit if len([x for x in D[c] if x])>1]
print('其中多读:',len(multi))
for c in todo[:15]:
    print(c, D.get(c))
