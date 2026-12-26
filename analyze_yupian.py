# -*- coding: utf-8 -*-
"""把 jy3_cache 的玉篇/類篇/說文/唐韻/韻會/正韻 反切映射成声母→五行，分类 215 字补源结果。"""
import json,collections,csv
GY={}
with open('work/qy/guangyun.csv',encoding='utf-8') as f:
    for row in csv.DictReader(f):
        fq=(row['反切'] or '').strip()
        if len(fq)<2: continue
        up=fq[0]; sm=(row['音韻地位'] or '')[:1]
        if not sm: continue
        GY.setdefault(up,collections.Counter())[sm]+=1
UP={k:v.most_common(1)[0][0] for k,v in GY.items()}
# 上字异体归一
NORM={'戶':'户','戸':'户','歴':'歷','郞':'郎','虛':'虚','硏':'研','羣':'群','爲':'為','卽':'即',
      '眞':'真','敎':'教','舩':'船','牀':'床','窻':'窗','鷰':'燕','冐':'冒','煖':'暖','麤':'粗'}
def sm_of(up):
    for k in (up,NORM.get(up,up)):
        if k in UP: return UP[k]
    return None
G={'木':set('見溪群疑'),'土':set('影曉匣云以喻'),
   '金':set('精清從心邪莊初崇生俟章昌船書禅日'),'火':set('端透定泥知徹澄娘來')}
M={p:v for v,s in G.items() for p in s}
MID=('玉篇','類篇','說文','唐韻','廣韻','集韻','五音集韻')
LATE=('韻會','正韻','洪武正韻')
rows=json.load(open('yy_rows.json'))
D=json.load(open('work/jy3_cache.json'))
todo=[r for r in rows if r[8]=='待核']
res={}; stat=collections.Counter()
for x in todo:
    ch=x[0]; rec=D.get(ch) or {}
    pairs=rec.get('pairs') or []
    pick=None
    for lb,up in pairs:
        if lb in MID: pick=(lb,up,'qieyun'); break
    if not pick:
        for lb,up in pairs:
            if lb in LATE: pick=(lb,up,'post_qieyun'); break
    if pick:
        lb,up,ev=pick; sm=sm_of(up); wx=M.get(sm)
        if wx:
            res[ch]={'label':lb,'up':up,'sm':sm,'wx':wx,'ev':ev,'via':rec.get('via')}
            stat['补源成功|'+lb]+=1
        else:
            res[ch]={'label':lb,'up':up,'sm':None,'wx':None,'ev':ev,'via':rec.get('via')}
            stat['上字未映射']+=1
    else:
        if rec.get('zhiyin'): stat['仅直音']+=1
        elif rec.get('err'): stat['抓取失败']+=1
        else: stat['无']+=1
ok={k:v for k,v in res.items() if v['wx']}
print('215 中补源成功', len(ok))
for k,v in sorted(ok.items()): print(k, v)
print(dict(stat))
json.dump(res,open('work/yupian_result.json','w'),ensure_ascii=False,indent=0)
