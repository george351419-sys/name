# -*- coding: utf-8 -*-
"""重抓失败字（降低并发、重试3次）"""
import json,re,time,urllib.request,urllib.parse,os,collections
from concurrent.futures import ThreadPoolExecutor
UA={'User-Agent':'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120 Safari/537.36'}
CACHE='work/jy3_cache.json'; D=json.load(open(CACHE))
def clean(h):
    h=re.sub(r'<script.*?</script>','',h,flags=re.S)
    h=re.sub(r'<span[^>]*style="display:inline-block[^>]*>.*?</span>','',h,flags=re.S)
    h=re.sub(r'<[^>]+>','',h)
    return h.replace('&nbsp;',' ').replace('\n','')
PAIR=re.compile(r'((?:【[^】]{1,6}】\s*)+)([\u4e00-\u9fff])([\u4e00-\u9fff])切')
ZHI=re.compile(r'((?:【[^】]{1,6}】\s*)+)音([\u4e00-\u9fff])')
REF=re.compile(r'请参考「(.)」|請參考「(.)」')
def parse(ch):
    url='https://www.zdic.net/hans/'+urllib.parse.quote(ch)
    req=urllib.request.Request(url,headers=UA)
    t=clean(urllib.request.urlopen(req,timeout=30).read().decode('utf-8','ignore'))
    i=t.find('康熙字典'); seg=t[i:i+4000] if i>=0 else t
    pairs=[]; zhi=[]
    for m in PAIR.finditer(seg):
        for lb in re.findall(r'【([^】]{1,6})】',m.group(1)): pairs.append([lb,m.group(2)])
    for m in ZHI.finditer(seg):
        for lb in re.findall(r'【([^】]{1,6})】',m.group(1)): zhi.append([lb,m.group(2)])
    m2=REF.search(seg); ref=next((g for g in m2.groups() if g),None) if m2 else None
    return {'pairs':pairs,'zhiyin':zhi,'ref':ref,'raw':seg[:300]}
rows=json.load(open('yy_rows.json'))
todo=[r[0] for r in rows if r[8]=='待核']
bad=[c for c in todo if D.get(c,{}).get('err') or (c in D and D[c].get('pairs') is None)]
print('待重抓',len(bad))
def one(ch):
    for k in range(3):
        try:
            rec=parse(ch)
            if rec['ref'] and rec['ref']!=ch and not rec['pairs']:
                rec2=parse(rec['ref']); rec2['via']=rec['ref']; rec=rec2
            D[ch]=rec; return
        except Exception as e:
            time.sleep(1.5*(k+1)); err=str(e)[:50]
    D[ch]={'err':err}
with ThreadPoolExecutor(max_workers=2) as ex:
    for i,_ in enumerate(ex.map(one,bad),1):
        if i%30==0: json.dump(D,open(CACHE,'w'),ensure_ascii=False); print('done',i,flush=True)
json.dump(D,open(CACHE,'w'),ensure_ascii=False)
print('仍有错',sum(1 for c in todo if D.get(c,{}).get('err')))
print('有切',sum(1 for c in todo if D.get(c,{}).get('pairs')))
print(collections.Counter(l for c in todo for l,_ in D.get(c,{}).get('pairs',[])).most_common(12))
