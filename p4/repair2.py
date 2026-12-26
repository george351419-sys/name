import json,re,os,collections
zd={}
for f in ['work/p4/zd_A.json','work/p4/zd_A2.json']:
    if not os.path.exists(f): continue
    for r in json.load(open(f)):
        p=r['pos']
        if r.get('bu'): zd[p]=r
        elif p not in zd: zd[p]=r
rec={int(k):v for k,v in json.load(open('work/final2_raw.json')).items()}
bad=json.load(open('work/p4/badA.json'))
def gloss(s):
    s=s or ''
    m=[x for x in re.split('。',s) if x.strip()]
    return m[0][:24] if m else ''
fixed=[];down=[]
for p in bad:
    r=rec[p]; z=zd.get(p,{}) or {}
    old=r['cite']
    parts=[x for x in re.split('[；·]',old) if ('属' in x or re.search(r'P\d',x))]
    rule=(parts[-1] if parts else '本义类属').strip()
    rule=re.sub(r'^《说文》[^·]*','',rule).strip() or '本义类属'
    if z.get('bu') and z.get('swjz') and not z.get('head'):
        g=gloss(z['swjz'])
        r['cite']=f"《说文》{z.get('juan') or '卷'}·{z['bu']}「{g}」·{rule}"
        r['gr']='A'; fixed.append((p,r['ch'],z['bu'],g))
    else:
        r['gr']='B'; r['cite']=f"{old}；A 降 B（汉典三次未取到《说文》正篆，P25 缺书名·部·原文）"; down.append((p,r['ch'],'跨字头' if z.get('head') else '未取到'))
for p in rec:
    if rec[p]['gr']=='A' and '《说文》' not in rec[p]['cite']:
        rec[p]['gr']='B'; rec[p]['cite']+='；A 降 B（缺书名卷部）'; down.append((p,rec[p]['ch'],'缺书名卷部'))
json.dump({str(p):rec[p] for p in rec},open('work/final3_raw.json','w'),ensure_ascii=False)
json.dump({'fixed':fixed,'down':down},open('work/p4/repairlog.json','w'),ensure_ascii=False)
print('A修复',len(fixed),'降级',len(down),'剩A',sum(1 for r in rec.values() if r['gr']=='A'))
print(collections.Counter(r['gr'] for r in rec.values()))
