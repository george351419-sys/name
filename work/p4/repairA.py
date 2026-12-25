import json,re,os,collections
if not os.path.exists('work/p4/zd_A.json'): raise SystemExit('no zd_A yet')
zd={r['pos']:r for r in json.load(open('work/p4/zd_A.json'))}
rec={int(k):v for k,v in json.load(open('work/final2_raw.json')).items()}
bad=json.load(open('work/p4/badA.json'))
def gloss(s):
    s=re.sub(r'^[「」]','',s or '')
    m=re.split('[。]',s)
    g=[x for x in m if x.strip()][0] if m else ''
    return g[:24]
fixed=[];down=[]
for p in bad:
    r=rec[p]; z=zd.get(p,{})
    old=r['cite']
    rule=old.split('；')[-1] if '；' in old else ''
    if not rule or '属' not in rule:
        parts=[x for x in re.split('[；·]',old) if ('属' in x or re.search(r'P\d',x))]
        rule=parts[-1] if parts else '本义类属'
    rule=re.sub(r'^《说文》[^·]*·','',rule).strip()
    if z.get('bu') and z.get('swjz') and not z.get('head'):
        g=gloss(z['swjz'])
        r['cite']=f"《说文》{z.get('juan') or '卷'}·{z['bu']}「{g}」·{rule}"
        fixed.append((p,r['ch'],z['bu'],g))
    elif z.get('head'):
        r['gr']='B'; r['cite']=f"汉典跨字头（参考「{z['head']}」）·{rule}；A 降 B（P25 无正篆原文）"; down.append((p,r['ch'],'跨字头'))
    else:
        r['gr']='B'; r['cite']=f"{old}；A 降 B（P25 无书名·卷部·原文三要素）" ; down.append((p,r['ch'],'无正篆'))
for p in rec:
    if rec[p]['gr']=='A' and '《说文》' not in rec[p]['cite']:
        rec[p]['gr']='B'; rec[p]['cite']+='；A 降 B（缺书名卷部）'
json.dump({str(p):rec[p] for p in rec},open('work/final3_raw.json','w'),ensure_ascii=False)
json.dump({'fixed':fixed,'down':down},open('work/p4/repairlog.json','w'),ensure_ascii=False)
print('修复',len(fixed),'降级',len(down),'A级剩余',sum(1 for r in rec.values() if r['gr']=='A'))
print(collections.Counter(r['gr'] for r in rec.values()))
