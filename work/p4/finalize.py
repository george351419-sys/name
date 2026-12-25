import json,re,collections
rec={int(k):v for k,v in json.load(open('work/final3_raw.json')).items()}
for p,r in rec.items():
    if r['val']=='无定向': r['gr']='D'
    elif r['gr']=='D': r['val']='无定向'
    r.setdefault('flag','')
PAT=re.compile(r'《说文》卷[一二三四五六七八九十百]+·?[^「]{1,6}部「(.{2,})」')
zd={}
for f in ['work/p4/zd_A.json','work/p4/zd_A2.json']:
    for r in json.load(open(f)):
        if r.get('bu') and not zd.get(r['pos'],{}).get('bu'): zd[r['pos']]=r
        zd.setdefault(r['pos'],r)
k1=0
for p,r in rec.items():
    if r['gr']=='B' and '；A 降 B' in r['cite']:
        base=r['cite'].split('；A 降 B')[0]
        if PAT.search(base): r['cite']=base; r['gr']='A'; k1+=1
k2=k3=0
for p,r in rec.items():
    if r['gr']!='A' or PAT.search(r['cite']): continue
    z=zd.get(p,{}); s=(z.get('swjz') or '')
    old=re.search(r'「[^」]*」',r['cite'])
    if z.get('bu') and not z.get('head') and len(s)>=2 and old:
        r['cite']=r['cite'].replace(old.group(0),'「%s」'%s[:16]); k2+=1
    else:
        r['gr']='B'; r['cite']+='；A 降 B（《说文》训释不足 2 字，P25-b 不成立）'; k3+=1
json.dump({str(p):rec[p] for p in rec},open('work/final5_raw.json','w'),ensure_ascii=False)
bad=[p for p,r in rec.items() if r['gr']=='A' and not PAT.search(r['cite'])]
print('恢复A',k1,'补引文',k2,'降B',k3,'不合规',len(bad),collections.Counter(r['gr'] for r in rec.values()))
c=collections.Counter(r['val'] for r in rec.values())
ca=collections.Counter(r['val'] for r in rec.values() if r['status']=='approved')
print('全量',c,'approved',ca,'有值',sum(v for k,v in ca.items() if k!='无定向'))
