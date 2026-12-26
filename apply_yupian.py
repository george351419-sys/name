# -*- coding: utf-8 -*-
"""按证据分层把 215 待核 的补源结果落地：写 yy_rows.json 副本 + 明细表 06。"""
import json,collections,csv
GY={}
with open('work/qy/guangyun.csv',encoding='utf-8') as f:
    for row in csv.DictReader(f):
        fq=(row['反切'] or '').strip()
        if len(fq)<2: continue
        up=fq[0]; sm=(row['音韻地位'] or '')[:1]
        if sm: GY.setdefault(up,collections.Counter())[sm]+=1
UP={k:v.most_common(1)[0][0] for k,v in GY.items()}
NORM={'戶':'户','戸':'户','歴':'歷','郞':'郎','虛':'虚','硏':'研','羣':'群','爲':'為','卽':'即',
      '眞':'真','敎':'教','舩':'船','牀':'床','窻':'窗','鷰':'燕','冐':'冒','煖':'暖','麤':'粗',
      '灬':'火','衤':'衣'}
SUP={'鄔':'影','拖':'透','薄':'並','經':'見','古':'見','居':'見','武':'微','眉':'明','悲':'幫',
     '彌':'明','北':'幫','無':'微','衢':'群','忌':'群','彼':'幫','戸':'匣','戶':'匣','户':'匣','普':'滂'}
def sm_of(up):
    if up in SUP: return SUP[up]
    for k in (up,NORM.get(up,up)):
        if k in UP: return UP[k]
    return None
G={'木':set('見溪群疑'),'土':set('影曉匣云以喻'),
   '金':set('精清從心邪莊初崇生俟章昌船書禅日'),'火':set('端透定泥知徹澄娘來'),
   '水':set('幫滂並明非敷奉微')}
M={p:v for v,s in G.items() for p in s}
A=('廣韻','集韻','玉篇','類篇','說文','唐韻','龍龕')
B=('五音集韻','韻會','正韻','洪武正韻')
rows=json.load(open('yy_rows.json'))
D=json.load(open('work/jy3_cache.json'))
todo=[r for r in rows if r[8]=='待核']
resolved={}; detail=[]
for x in todo:
    ch=x[0]; rec=D.get(ch) or {}
    pairs=rec.get('pairs') or []
    pick=None
    for lb,up in pairs:
        if lb in A: pick=(lb,up,'qieyun','high'); break
    if not pick:
        for lb,up in pairs:
            if lb in B: pick=(lb,up,'post_qieyun','mid'); break
    if pick:
        lb,up,ev,cf=pick; sm=sm_of(up); wx=M.get(sm)
        if wx:
            resolved[ch]={'label':lb,'up':up,'sm':sm,'wx':wx,'ev':ev,'cf':cf,'via':rec.get('via')}
            detail.append([ch,x[1],x[2],'补源',f'{lb}·{up}切',sm or '',wx,ev,cf,''])
            continue
        why='上字未映射'
    else:
        if pairs: why='仅明清字书有音（'+'／'.join(sorted({l for l,_ in pairs}))+'）'
        elif rec.get('zhiyin'): why='仅直音'
        elif rec.get('err'): why='抓取失败'
        else: why='韵书／字书皆无'
    detail.append([ch,x[1],x[2],'仍待核','—','—','—','待核','—',why])
print('补源成功',len(resolved),collections.Counter(v['label'] for v in resolved.values()))
print('仍待核',len(detail)-len(resolved),collections.Counter(d[9] for d in detail if d[3]=='仍待核'))
json.dump(resolved,open('work/yupian_final.json','w'),ensure_ascii=False,indent=0)
json.dump(detail,open('work/yupian_detail.json','w'),ensure_ascii=False)
# 写 yy_rows 副本
new=[]
for r in rows:
    if r[0] in resolved:
        v=resolved[r[0]]; r=r[:]
        r[4]=f"{v['label']}·{v['up']}切"+(f"（异体{v['via']}）" if v.get('via') else '')
        r[5]=v['label']; r[7]=v['wx']; r[8]=v['ev']; r[9]=v['cf']; r[10]=v['label']
        r[11]=f"补玉篇/类篇：{v['label']}反切上字「{v['up']}」→{v['sm']}母→{v['wx']}"
    new.append(r)
json.dump(new,open('yy_rows_v22.json','w'),ensure_ascii=False)
c=collections.Counter(r[7] for r in new); ev=collections.Counter(r[8] for r in new)
print('新分布',dict(c)); print('新证据',dict(ev))
