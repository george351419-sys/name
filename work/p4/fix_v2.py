import json,collections
rec={int(k):v for k,v in json.load(open('work/final_raw.json')).items()}
CH={}
for p,r in rec.items(): CH.setdefault(r['ch'],[]).append(p)
log=[]
def setv(ch,val,gr,cite,why):
    for p in CH[ch]:
        old=(rec[p]['val'],rec[p]['gr'])
        rec[p].update(val=val,gr=gr,cite=cite)
        rec[p]['flag']=(rec[p].get('flag','')+'／' if rec[p].get('flag') else '')+'修订V1.1'
        log.append((p,ch,old[0],old[1],val,gr,why))
# ① P29 谷制五字回填
setv('膳','木','A','《说文》卷四肉部「具食也」·P29①馔食谷制属木（V2.0 回溯：原判无定向）','P29漏改')
setv('羹','木','A','《说文》卷三䰜部「五味盉羹也」·P29①羹为谷制食品属木','P29漏改')
setv('饵','木','A','《说文》卷三䰜部「粉餅也」·P29①饼饵谷制属木','P29漏改')
setv('馔','木','B','汉典跨字头「参考𩜹」·P29①馔为谷制食品属木（B 级：无正篆）','P29漏改')
setv('餐','木','B','《说文》卷五食部「吞也」；常用义饭食·P29①属木（B 级）','P29漏改')
# ② P29 同规则族检索
setv('饭','木','B','《说文》食部；常用义饭食·P29①谷制属木（原「味养属土」为 P29 禁止的入口即土）','P29族检索')
setv('食','木','B','本义饭食（谷制）·P29①属木；不作「泛指食物」处理','P29族检索')
setv('饮','水','B','《说文》「歠也」；饮为液态·P29③液体属水（原「味养属土」为旧口径）','P29族检索')
# ③ D级带值 7 条
setv('隘','无定向','D','性状（狭隘），无物类依托（P1①）','D字段冲突')
setv('茫','无定向','D','状貌，无物类依托（P1①）','D字段冲突')
setv('宪','金','B','通行字书本义为法令、法度·P18 号令法度属金（B 级）','D字段冲突，改给合规等级')
setv('岔','无定向','D','状貌（分岔），无物类依托（P1①）','D字段冲突')
setv('夯','无定向','D','纯动作（击），P1 列无定向类型','D字段冲突')
setv('妫','无定向','D','姓氏（水名为冷僻义），无物类依托（P1）','D字段冲突')
setv('丫','无定向','D','状貌（枝歧），无物类依托（P1①）','D字段冲突')
# ④ 依据清洗：玉石 12 + 绛
for ch in '瑕瑰瑙圭瑞璺琛玛珰玫玮璘':
    for p in CH[ch]:
        rec[p]['cite']=rec[p]['cite'].split('·')[0]+'·P28①玉及玉质宝石（玉质料／美玉／玉光／瑞玉）属金'
for p in CH['绛']:
    rec[p]['cite']='《说文》卷十三糸部「大赤也」·P30②纯色名赤，按五色赤归火（不按丝帛载体）'
# ⑤ P31 隔离 + status
PEND={3147,3238,3348,3434}
for p in rec: rec[p]['status']='approved'
for p in PEND:
    rec[p]['status']='pending'
# ⑥ 膳/羹/饵 etc 的 flag 已有；P28/P30 清洗标记
json.dump({str(p):rec[p] for p in rec},open('work/final2_raw.json','w'),ensure_ascii=False)
json.dump(log,open('work/p4/fixlog.json','w'),ensure_ascii=False)
c=collections.Counter(r['val'] for r in rec.values())
ca=collections.Counter(r['val'] for r in rec.values() if r['status']=='approved')
print('全量',c,'有值',sum(v for k,v in c.items() if k!='无定向'))
print('仅approved',ca,'有值',sum(v for k,v in ca.items() if k!='无定向'))
print('A级',sum(1 for r in rec.values() if r['gr']=='A'))
